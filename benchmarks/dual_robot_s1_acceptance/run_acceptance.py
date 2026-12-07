#!/usr/bin/env python3
"""One of two explicitly authorized supplemental S1 attempts; no old results are modified."""
import argparse, copy, csv, fcntl, json, math, os, signal, subprocess, sys, threading, time, traceback
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from acceptance_common import ROOT,BASE,CODE,DELIVERY,OWNER,LIMITS,LOCK,OVERLAY,dump,sha,assert_idle,runtime,verify_baseline
p=argparse.ArgumentParser();p.add_argument('--index',type=int,required=True,choices=[1,2]);a=p.parse_args()
out=ROOT/'benchmarks/results'/('dual_stgp_20261029_s1_acceptance_%02d'%(a.index+4))
manifest=json.loads((out/'manifest.json').read_text())
for name,expected in manifest['frozen_sha256'].items():assert sha(out/name)==expected,name
for info in json.loads((out/'frozen/executables.json').read_text()).values():assert sha(Path(info['path']))==info['sha256']
assert_idle()
with (ROOT/'codex/DUAL_ROBOT_S1_ACCEPTANCE_ATTEMPT_MUTEX').open('w') as mutex:
    fcntl.flock(mutex,fcntl.LOCK_EX)
    limits=json.loads(LIMITS.read_text())
    assert limits['owner_thread']==OWNER and limits['max_attempts']==2 and not limits['next_stage_authorized']
    assert len(limits['attempts'])<2 and len(limits['attempts'])+1==a.index,'No retry or out-of-order launch permitted'
    assert not any(x['index']==a.index for x in limits['attempts'])
    attempt={'index':a.index,'case':manifest['case'],'trial':out.name,'reserved_unix':time.time(),'state':'reserved'}
    limits['attempts'].append(attempt);dump(LIMITS,limits)
token='dual_s1_'+out.name
implementation=out/'implementation';implementation.mkdir(exist_ok=False)
for path in CODE.glob('*'):
    if path.is_file():shutil.copy2(path,implementation/path.name)
dump(out/'implementation_sha256.json',{p.name:sha(p) for p in implementation.iterdir() if p.is_file()})
os.environ['STGPLANNER_S1_TOKEN']=token
os.environ['ROS_LOG_DIR']=str(out/'ros');(out/'ros').mkdir()
t0=time.monotonic();wall_end=t0+180;children=[];handles=[];done=threading.Event();data_lock=threading.RLock()
event_file=(out/'events.jsonl').open('w')
metrics_file=(out/'metrics.jsonl').open('w')
result={'trial':out.name,'case':manifest['case'],'index':a.index,'robot_count':manifest['robot_count'],'authorized_cap':2,'wall_limit_s':180,'sim_limit_s':180,
        'stage':'S1_supplemental_acceptance','coverage_success_claimed':False,'checks':[],'errors':[],'phase':'startup','finish_reason':None,'stop_ack':{},'planner_probes':{},'runtime_token':token}
saved_time=ET.parse(str(BASE/'stgp_planner/exploration_manager/worlds/Scene4.world')).findtext('world/state/sim_time','0 0').split()
world_clock_origin=float(saved_time[0])+float(saved_time[1])*1e-9
result['world_clock_origin_s']=world_clock_origin
robots=['robot_'+str(i) for i in range(1,manifest['robot_count']+1)]
state={r:{'counts':{},'frames':{},'pose':None,'physical':None,'cmd':0.,'max_cmd':0.,'parked_max_cmd':0.,'last_odom_wall':0.,'last_cloud_wall':0.} for r in robots}
tf_parents={};tf_authorities={};tf_bad=[];subscribers=[];initial_physical={};active_robot=None;move_origin={};sim0=None
pause_pubs={};motions={};stops={};inits={};listener=None;rospy=None
last_sample=0.
latest_model_names=[];stationary_refs={};stationary_max={r:0. for r in robots}
def event(kind,**kw):
    row={'wall_s':round(time.monotonic()-t0,4),'unix':time.time(),'kind':kind,**kw}
    with data_lock:event_file.write(json.dumps(row)+'\n');event_file.flush()
    print(json.dumps(row),flush=True)
def check(name,ok,**evidence):
    row={'name':name,'passed':bool(ok),**evidence};result['checks'].append(row);event('check',**row)
    return bool(ok)
def owned():
    found=[]
    for pr in Path('/proc').iterdir():
        if not pr.name.isdigit() or int(pr.name)==os.getpid():continue
        try:
            if ('STGPLANNER_S1_TOKEN='+token).encode()+b'\0' in (pr/'environ').read_bytes():
                found.append(int(pr.name))
        except OSError:pass
    return found
def kill_owned(sig):
    for pid in owned():
        try:os.kill(pid,sig)
        except ProcessLookupError:pass
def hard_watchdog():
    while not done.wait(.05):
        if time.monotonic()-t0>=174:
            event('hard_wall_watchdog')
            kill_owned(signal.SIGTERM)
            if not done.wait(3):kill_owned(signal.SIGKILL)
            return
threading.Thread(target=hard_watchdog,daemon=True).start()
def launch(name,path):
    f=(out/(name+'.log')).open('w');handles.append(f)
    proc=subprocess.Popen(['roslaunch',str(path)],stdout=f,stderr=subprocess.STDOUT,start_new_session=True,env=os.environ.copy())
    children.append((name,proc));event('launch',label=name,pid=proc.pid)
    return proc
def clock_s():
    return rospy.get_time() if rospy and rospy.core.is_initialized() else 0.
def guard():
    global last_sample
    for robot,reference in stationary_refs.items():
        if state[robot]['physical']:
            position=state[robot]['physical']
            stationary_max[robot]=max(stationary_max[robot],math.hypot(position[0]-reference[0],position[1]-reference[1]))
    if time.monotonic()-last_sample>.2:
        sample();last_sample=time.monotonic()
    if time.monotonic()-t0>158:raise TimeoutError('startup_and_test_wall_budget_158_s')
    if clock_s()>0 and clock_s()-world_clock_origin>165:raise TimeoutError('simulation_budget_165_s')
    exited=[(name,p.poll()) for name,p in children if p.poll() is not None]
    if exited:raise RuntimeError('launch exited '+str(exited))
    if tf_bad:raise RuntimeError('TF namespace violation '+str(tf_bad[:3]))
    if initial_physical:
        for r in robots:
            if r==active_robot or not state[r]['physical']:continue
            x,y=state[r]['physical'][:2];x0,y0=initial_physical[r][:2]
            if math.hypot(x-x0,y-y0)>.12:raise RuntimeError('Unexpected parked peer movement '+r)
    if len(robots)==2 and all(state[r]['physical'] for r in robots):
        p1,p2=[state[r]['physical'] for r in robots]
        if math.hypot(p1[0]-p2[0],p1[1]-p2[1])<1.2:raise RuntimeError('minimum robot separation violated')
def wait(predicate,seconds,label):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        guard()
        if predicate():return True
        time.sleep(.05)
    raise TimeoutError(label)
def wait_sim(seconds):
    start=clock_s()
    wait(lambda:clock_s()-start>=seconds,max(5.,seconds*5.),'simulation wait')
def snapshot(label):
    snap={}
    for r in robots:
        s=state[r]
        snap[r]={'counts':dict(s['counts']),'frames':dict(s['frames']),'pose':s['pose'],'physical':s['physical'],'max_cmd':s['max_cmd'],'parked_max_cmd':s['parked_max_cmd']}
    event('snapshot',label=label,robots=snap)
    return snap
def sync_lock(state_name,active):
    lock=json.loads(LOCK.read_text())
    assert lock['owner_thread']==OWNER
    lock.update(state=state_name,runtime_active=active,trial=out.name,method='dual_stgp',phase='dual_robot_s1_acceptance',robot_ids=robots,
                used_s1_acceptance_attempts=a.index,result_path=str(out),supervisor_pid=os.getpid(),s1_next_stage_authorized=False)
    dump(LOCK,lock)
def sample():
    snap={'wall_s':round(time.monotonic()-t0,3),'sim_s':clock_s(),'phase':result['phase'],'robots':{}}
    for r in robots:snap['robots'][r]={'pose':state[r]['pose'],'physical':state[r]['physical'],'cmd':state[r]['cmd'],'counts':dict(state[r]['counts'])}
    metrics_file.write(json.dumps(snap)+'\n');metrics_file.flush()
def clean():
    event('cleanup_begin',owned_pids=owned())
    for name,proc in reversed(children):
        if proc.poll() is None:
            try:os.killpg(proc.pid,signal.SIGINT)
            except ProcessLookupError:pass
    until=min(wall_end-4,time.monotonic()+5)
    while owned() and time.monotonic()<until:time.sleep(.1)
    if owned():
        kill_owned(signal.SIGTERM)
        until=min(wall_end-2,time.monotonic()+2)
        while owned() and time.monotonic()<until:time.sleep(.1)
    if owned():kill_owned(signal.SIGKILL)
    for _,proc in children:
        try:proc.wait(timeout=.4)
        except subprocess.TimeoutExpired:pass
    time.sleep(.15)
    result['runtime_wall_s']=time.monotonic()-t0
    result['remaining_owned_pids']=owned()
try:
    import actionlib, rosgraph, rosnode, rospy as ros, tf
    from actionlib.action_client import ActionClient,CommState
    from std_msgs.msg import Bool,Float64
    from nav_msgs.msg import Odometry,Path as NavPath
    from sensor_msgs.msg import PointCloud2
    from geometry_msgs.msg import Pose,Twist
    from gazebo_msgs.msg import ModelStates
    from tf2_msgs.msg import TFMessage
    from control_planner_interface.msg import VehicleExecuteAction,VehicleExecuteGoal,ExplorerPlannerAction,ExplorerPlannerGoal,Path as PlannerPath
    rospy=ros
    class Client:
        def __init__(self,ns,spec):self.client=ActionClient(ns,spec);self.handle=None
        def send(self,goal):self.handle=self.client.send_goal(goal)
        def ready(self):return self.client.wait_for_server(rospy.Duration(.03))
        def terminal(self):return self.handle and self.handle.get_comm_state()==CommState.DONE
        def status(self):return self.handle.get_goal_status() if self.handle else None
        def cancel(self):self.client.cancel_all_goals()
    sync_lock('running',True)
    launch('simulation',out/'frozen/simulation.launch')
    wait(rosgraph.is_master_online,45,'ROS master')
    rospy.set_param('/use_sim_time',True)
    rospy.init_node('dual_s1_supervisor',disable_signals=True)
    def model_cb(msg):
        global latest_model_names
        latest_model_names=list(msg.name)
        for r in robots:
            if r in msg.name:
                p=msg.pose[msg.name.index(r)].position
                state[r]['physical']=(p.x,p.y,p.z)
    subscribers.append(rospy.Subscriber('/gazebo/model_states',ModelStates,model_cb,queue_size=1))
    def tf_cb(msg):
        caller=msg._connection_header.get('callerid','')
        for t in msg.transforms:
            child=t.child_frame_id.lstrip('/');parent=t.header.frame_id.lstrip('/')
            tf_parents.setdefault(child,set()).add(parent);tf_authorities.setdefault(child,set()).add(caller)
            owner=next((r for r in robots if child.startswith(r+'/')),None)
            if not owner:tf_bad.append((child,parent,caller))
            elif parent!='world' and not parent.startswith(owner+'/'):tf_bad.append((child,parent,caller))
    subscribers.extend([rospy.Subscriber('/tf',TFMessage,tf_cb,queue_size=100),rospy.Subscriber('/tf_static',TFMessage,tf_cb,queue_size=100)])
    listener=tf.TransformListener()
    wait(lambda:clock_s()>0 and all(state[r]['physical'] for r in robots),50,'models and clock')
    sim0=clock_s();result['first_model_sim_s']=sim0
    wait_sim(3.)
    def topic_cb(r,key,msg):
        s=state[r];s['counts'][key]=s['counts'].get(key,0)+1
        if hasattr(msg,'header'):s['frames'][key]=msg.header.frame_id
        if key=='cloud':s['last_cloud_wall']=time.monotonic()
        if key=='base_odom':
            p=msg.pose.pose.position;q=msg.pose.pose.orientation
            s['pose']=(p.x,p.y,p.z,q.x,q.y,q.z,q.w);s['last_odom_wall']=time.monotonic()
        if key=='cmd':
            s['cmd']=max(abs(msg.linear.x),abs(msg.angular.z));s['max_cmd']=max(s['max_cmd'],s['cmd'])
            if result['phase'] in ('parked_observation','controlled_motion','planner_probe','post_stop') and r!=active_robot:s['parked_max_cmd']=max(s['parked_max_cmd'],s['cmd'])
    for r in robots:
        topics={'cloud':('/'+r+'/velodyne/velodyne_points',PointCloud2),'base_odom':('/'+r+'/base_link/odometry',Odometry),
                'sensor_odom':('/'+r+'/sensor_to_world/odometry',Odometry),'local_odom':('/'+r+'/laser_odom_init',Odometry),
                'registered':('/'+r+'/registered_point_cloud',PointCloud2),'terrain':('/'+r+'/terrain_map',PointCloud2),
                'local_path':('/'+r+'/path',NavPath),'cmd':('/'+r+'/cmd_vel',Twist),'raw_gt':('/'+r+'/velodyne/gazebo_gt/odometry',Odometry)}
        for key,(topic,typ) in topics.items():
            subscribers.append(rospy.Subscriber(topic,typ,lambda msg,r=r,key=key:topic_cb(r,key,msg),queue_size=1,buff_size=4*1024*1024))
        pause_pubs[r]=rospy.Publisher('/'+r+'/path_execution_node/stop_move',Bool,queue_size=1,latch=True)
        inits[r]=rospy.Publisher('/'+r+'/explorer_node/explorer_inited',Float64,queue_size=1,latch=True)
        motions[r]=Client('/'+r+'/path_execution_node/vehicle_execute',VehicleExecuteAction)
        stops[r]=Client('/'+r+'/path_execution_node/vehicle_stop',VehicleExecuteAction)
    launch('stack',out/'frozen/stack.launch')
    wait(lambda:all(state[r]['counts'].get('base_odom',0)>10 and state[r]['counts'].get('terrain',0)>2 and state[r]['counts'].get('registered',0)>2 for r in robots),45,'per-robot sensor stack')
    wait(lambda:all(motions[r].ready() and stops[r].ready() for r in robots),15,'vehicle action endpoints')
    for r in robots:
        pause_pubs[r].publish(Bool(True));stops[r].send(VehicleExecuteGoal())
    wait(lambda:all(stops[r].terminal() for r in robots),10,'initial stop acknowledgements')
    for r in robots:
        check(r+'_initial_stop_ack',stops[r].status()==3,state=stops[r].status())
        probe=Client('/'+r+'/topo_planner_node/topo_planner',ExplorerPlannerAction)
        wait(probe.ready,10,r+' planner action server')
        result['planner_probes'][r]={'server_ready':True}
        inits[r].publish(Float64(time.time()))
    wait_sim(2.)
    # After settling, parking is tested against this stable physical reference.
    initial_physical={r:tuple(state[r]['physical']) for r in robots}
    result['initial_physical']=initial_physical
    result['phase']='parked_observation'
    event('ready',sim_s=clock_s(),wall_s_from_launch=time.monotonic()-t0)
    for r in robots:
        for key,expected in {'cloud':r+'/velodyne/VLP_16','local_odom':r+'/map','base_odom':'world','sensor_odom':'world','registered':'world','terrain':'world','local_path':r+'/base_link'}.items():
            check(r+'_'+key+'_frame',state[r]['frames'].get(key)==expected,actual=state[r]['frames'].get(key),expected=expected)
    system=rosgraph.Master('/dual_s1_supervisor').getSystemState()
    dump(out/'ros_graph.json',{'publishers':system[0],'subscribers':system[1],'services':system[2]})
    violations=[]
    for section in system[:2]:
        for topic,nodes in section:
            for node in nodes:
                for r in robots:
                    if node.startswith('/'+r+'/') and not topic.startswith('/'+r+'/') and topic not in ['/tf','/tf_static','/clock','/rosout','/rosout_agg']:
                        violations.append({'node':node,'topic':topic})
    check('no_cross_robot_or_unscoped_topics',not violations,violations=violations)
    for r in robots:
        pubs=next((ns for topic,ns in system[0] if topic=='/'+r+'/cmd_vel'),[])
        check(r+'_one_command_publisher',pubs==['/'+r+'/pathFollower'],publishers=pubs)
        transform=listener.lookupTransform('world',r+'/base_link',rospy.Time(0))
        check(r+'_world_to_base_tf',all(math.isfinite(v) for v in transform[0]),translation=list(transform[0]))
    actual_robots=sorted(n for n in latest_model_names if n.startswith('robot_'))
    check('exact_expected_models_only',actual_robots==robots,actual=actual_robots,expected=robots)
    if a.index==1:
        foreign=[node for section in system for _,nodes in section for node in nodes if node.startswith('/robot_2/')]
        check('independent_single_instance_no_peer_nodes',not foreign,nodes=sorted(set(foreign)))
    check('TF_unique_parents',all(len(v)==1 for v in tf_parents.values()))
    check('TF_unique_publishers',all(len(v)==1 for v in tf_authorities.values()))
    runtime_fingerprints=[]
    for pid in owned():
        try:
            proc=Path('/proc')/str(pid);exe=(proc/'exe').resolve(strict=True)
            args=[v.decode(errors='replace') for v in (proc/'cmdline').read_bytes().split(b'\0') if v]
            runtime_fingerprints.append({'pid':pid,'executable':str(exe),'sha256':sha(exe),'args':args})
        except OSError:pass
    dump(out/'runtime_fingerprints.json',runtime_fingerprints)
    check('expected_real_native_planners_loaded',sum(Path(x['executable']).name=='topo_planner_node' for x in runtime_fingerprints)==len(robots))
    if not all(c['passed'] for c in result['checks']):raise RuntimeError('Pre-motion isolation checks failed')
    snapshot('before_command')
    wait_sim(3.)
    if a.index!=2:
        sequence=['robot_1']
        result['controlled_motions']=[]
        for commanded_robot in sequence:
            active_robot=commanded_robot
            emergency=False
            result['phase']='controlled_motion';event('command_start',robot=active_robot,emergency_test=emergency)
            s=state[active_robot]['pose'];move_origin={r:tuple(state[r]['physical']) for r in robots}
            goal=VehicleExecuteGoal();goal.header.frame_id='world';goal.header.stamp=rospy.Time.now()
            path=PlannerPath();target_distance=1.5 if emergency else 3.0
            for step in range(21):
                pose=Pose();pose.position.x=s[0]+target_distance*step/20.;pose.position.y=s[1];pose.position.z=s[2]
                pose.orientation.w=1.;path.path.append(pose)
            goal.paths=[path]
            pause_pubs[active_robot].publish(Bool(False));motions[active_robot].send(goal)
            def moved_or_done():
                if emergency:
                    current=state[active_robot]['physical'];origin=move_origin[active_robot]
                    return math.hypot(current[0]-origin[0],current[1]-origin[1])>.7 and state[active_robot]['cmd']>.05
                return motions[active_robot].terminal()
            wait(moved_or_done,35,'short motion action')
            status=motions[active_robot].status()
            current=state[active_robot]['physical'];origin=move_origin[active_robot]
            displacement=math.hypot(current[0]-origin[0],current[1]-origin[1])
            check(active_robot+'_addressed_robot_moved',displacement>(.6 if emergency else 2.) and displacement<3.4,robot=active_robot,displacement_m=displacement)
            if emergency:
                result['emergency_stop_trigger']={'robot':active_robot,'action_status':status,'nonzero_command':state[active_robot]['cmd'],'displacement_m':displacement}
                check('emergency_stop_requested_during_motion',status in [0,1,6,7] and state[active_robot]['cmd']>.05,state=status,command=state[active_robot]['cmd'])
            else:check(active_robot+'_motion_action_succeeded',status==3,state=status)
            result['controlled_motions'].append({'robot':active_robot,'displacement_m':displacement,'emergency_test':emergency})
            for r in robots:
                if r!=active_robot:
                    pos=state[r]['physical'];orig=move_origin[r]
                    drift=math.hypot(pos[0]-orig[0],pos[1]-orig[1])
                    check(r+'_unaddressed_peer_remained_parked',drift<.08 and state[r]['parked_max_cmd']<.01,robot=r,drift_m=drift,max_cmd=state[r]['parked_max_cmd'])
            result['phase']='stopping';stop_trigger_wall=time.monotonic()
            trigger_position=tuple(state[active_robot]['physical'])
            for r in robots:
                pause_pubs[r].publish(Bool(True));motions[r].cancel();stops[r].send(VehicleExecuteGoal())
            wait(lambda:all(stops[r].terminal() for r in robots),10,'inter-command team stop')
            for r in robots:check(r+'_intercommand_stop_ack',stops[r].status()==3)
            if emergency:result['emergency_stop_ack_wall_s']=time.monotonic()-stop_trigger_wall
            wait_sim(1.)
            if emergency:
                pos=state[active_robot]['physical'];extra=math.hypot(pos[0]-trigger_position[0],pos[1]-trigger_position[1])
                check('emergency_braking_extra_distance',extra<.35,extra_distance_m=extra)
            initial_physical={r:tuple(state[r]['physical']) for r in robots}
            active_robot=None;result['phase']='parked_observation'
            for r in robots:state[r]['parked_max_cmd']=0.
            wait_sim(1.)
        # Exercise the real native planner after controlled initialization; never execute its exploration path.
        result['phase']='planner_probe'
        probe=Client('/robot_1/topo_planner_node/topo_planner',ExplorerPlannerAction);wait(probe.ready,5,'native planner ready')
        probe.send(ExplorerPlannerGoal(iteration_id=1));wait(probe.terminal,15,'native planner response')
        response=probe.handle.get_result()
        paths=len(response.paths) if response else 0
        result['planner_probes']['robot_1'].update(action_status=probe.status(),path_segments=paths)
        check('real_STGPlanner_action_response',probe.status()==3 and paths>0,state=probe.status(),path_segments=paths)
    else:
        result['phase']='parked_observation'
        stationary_refs={r:tuple(state[r]['physical']) for r in robots}
        stationary_start=clock_s()
        event('stationary_window_begin',reference=stationary_refs)
        wait_sim(8.)
        result['stationary_observation_sim_s']=clock_s()-stationary_start
        check('independent_stationary_window_at_least_8_sim_s',result['stationary_observation_sim_s']>=8,sim_s=result['stationary_observation_sim_s'])
        for r in robots:
            check(r+'_whole_stationary_window_drift',stationary_max[r]<.08,max_displacement_m=stationary_max[r])
            check(r+'_whole_stationary_window_zero_command',state[r]['parked_max_cmd']<.01,max_cmd=state[r]['parked_max_cmd'])
        stationary_refs={}
        event('stationary_window_end',sim_s=result['stationary_observation_sim_s'],max_displacement_m=stationary_max)
    result['phase']='stopping'
    for r in robots:
        pause_pubs[r].publish(Bool(True));motions[r].cancel();stops[r].send(VehicleExecuteGoal())
    wait(lambda:all(stops[r].terminal() for r in robots),10,'team stop acknowledgements')
    for r in robots:result['stop_ack'][r]=stops[r].status()==3
    stop_physical={r:tuple(state[r]['physical']) for r in robots}
    # Keep former active robot exempt only while braking. Rebaseline after 1 simulated second.
    wait_sim(1.)
    initial_physical={r:tuple(state[r]['physical']) for r in robots}
    active_robot=None;result['phase']='post_stop'
    for r in robots:state[r]['parked_max_cmd']=0.
    wait_sim(3.)
    for r in robots:
        pos=state[r]['physical'];ref=initial_physical[r]
        drift=math.hypot(pos[0]-ref[0],pos[1]-ref[1])
        check(r+'_final_stop_ack',result['stop_ack'][r])
        check(r+'_parked_command_zero',state[r]['parked_max_cmd']<.01,max_cmd=state[r]['parked_max_cmd'])
        check(r+'_parked_drift',drift<.08,drift_m=drift)
        check(r+'_sensor_health',time.monotonic()-state[r]['last_cloud_wall']<5 and time.monotonic()-state[r]['last_odom_wall']<3,counts=state[r]['counts'])
        diagnostic=out/r/'diagnostics/exploration_data'
        check(r+'_planner_output_isolated',len(list(diagnostic.glob('*.txt')))>3,files=[x.name for x in diagnostic.glob('*.txt')])
    check('no_unprefixed_or_cross_robot_TF',not tf_bad,violations=tf_bad[:10])
    result['finish_reason']='completed_S1_case'
    result['sim_elapsed_s']=clock_s()-sim0
    snapshot('final')
except BaseException as exc:
    result['finish_reason']='failed_S1_case'
    result['errors'].append({'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()})
    event('failure',error=str(exc))
    if rospy and rospy.core.is_initialized():
        try:
            from std_msgs.msg import Bool
            for pub in pause_pubs.values():pub.publish(Bool(True))
            for client in motions.values():client.cancel()
        except Exception:pass
    if sim0 is not None:result['sim_elapsed_s']=clock_s()-sim0
finally:
    if rospy and rospy.core.is_initialized():
        result['final_clock_s']=clock_s()
        try:dump(out/'rosparams.json',rospy.get_param('/'))
        except Exception:pass
    clean();done.set()
    result['last_clock_s_after_cleanup']=clock_s()
    result['total_sim_elapsed_s']=max(0.,result['last_clock_s_after_cleanup']-world_clock_origin) if result['last_clock_s_after_cleanup'] else None
    check('runtime_wall_under_180_s',result['runtime_wall_s']<=180,wall_s=result['runtime_wall_s'])
    check('simulation_under_180_s',result['total_sim_elapsed_s'] is not None and result['total_sim_elapsed_s']<=180,sim_s=result['total_sim_elapsed_s'])
    check('all_owned_runtime_cleaned',not result['remaining_owned_pids'],remaining=result['remaining_owned_pids'])
    dump(out/'tf_audit.json',{'parents':{k:sorted(v) for k,v in tf_parents.items()},'publishers':{k:sorted(v) for k,v in tf_authorities.items()},'violations':tf_bad})
    baseline=verify_baseline();dump(out/'baseline_preservation.json',baseline);check('single_robot_baseline_files_preserved',baseline['all_preserved'],changed=baseline['changed_files'])
    result['passed']=result['finish_reason']=='completed_S1_case' and all(c['passed'] for c in result['checks'])
    dump(out/'result.json',result)
    limits=json.loads(LIMITS.read_text());limits['attempts'][-1].update(state='complete',passed=result['passed'],finish_reason=result['finish_reason'],runtime_wall_s=result['runtime_wall_s'],sim_elapsed_s=result.get('total_sim_elapsed_s'))
    if len(limits['attempts'])==2:limits['new_attempts_blocked']=True
    dump(LIMITS,limits)
    sync_lock('s1_between_trials' if a.index<2 else 's1_complete',False)
    event('result',passed=result['passed'],checks=len(result['checks']),wall_s=result['runtime_wall_s'],sim_s=result.get('sim_elapsed_s'))
    event_file.close();metrics_file.close()
    for f in handles:f.close()
sys.exit(0 if result['passed'] else 2)

