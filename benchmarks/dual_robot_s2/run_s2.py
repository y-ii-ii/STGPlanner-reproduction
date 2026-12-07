#!/usr/bin/env python3
"""One of at most four authorized S2 attempts; baseline and all S1 results are immutable."""
import argparse, copy, csv, fcntl, json, math, os, signal, subprocess, sys, threading, time, traceback
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from s2_common import ROOT,BASE,CODE,DELIVERY,OWNER,LIMITS,LOCK,OVERLAY,dump,sha,assert_idle,runtime,verify_baseline
p=argparse.ArgumentParser();p.add_argument('--index',type=int,required=True,choices=[1,2,3,4]);a=p.parse_args()
out=ROOT/'benchmarks/results'/('dual_stgp_20261029_s2_%02d'%a.index)
manifest=json.loads((out/'manifest.json').read_text())
for name,expected in manifest['frozen_sha256'].items():assert sha(out/name)==expected,name
for info in json.loads((out/'frozen/executables.json').read_text()).values():assert sha(Path(info['path']))==info['sha256']
assert_idle()
with (ROOT/'codex/DUAL_ROBOT_S2_ATTEMPT_MUTEX').open('w') as mutex:
    fcntl.flock(mutex,fcntl.LOCK_EX)
    limits=json.loads(LIMITS.read_text())
    assert limits['owner_thread']==OWNER and limits['max_attempts']==4 and not limits['next_stage_authorized']
    assert len(limits['attempts'])<4 and len(limits['attempts'])+1==a.index,'No retry or out-of-order launch permitted'
    assert not any(x['index']==a.index for x in limits['attempts'])
    attempt={'index':a.index,'case':manifest['case'],'trial':out.name,'reserved_unix':time.time(),'state':'reserved'}
    limits['attempts'].append(attempt);dump(LIMITS,limits)
token='dual_s2_'+out.name
implementation=out/'implementation';implementation.mkdir(exist_ok=False)
for path in CODE.rglob('*'):
    if path.is_file() and '__pycache__' not in str(path):
        dest=implementation/path.relative_to(CODE);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
dump(out/'implementation_sha256.json',{p.name:sha(p) for p in implementation.iterdir() if p.is_file()})
os.environ['STGPLANNER_S2_TOKEN']=token
os.environ['ROS_LOG_DIR']=str(out/'ros');(out/'ros').mkdir()
t0=time.monotonic();wall_end=t0+240;children=[];handles=[];done=threading.Event();data_lock=threading.RLock()
event_file=(out/'events.jsonl').open('w')
metrics_file=(out/'metrics.jsonl').open('w')
result={'trial':out.name,'case':manifest['case'],'index':a.index,'robot_count':manifest['robot_count'],'authorized_cap':4,'wall_limit_s':240,'sim_limit_s':240,
        'stage':'S2','coverage_success_claimed':False,'checks':[],'errors':[],'phase':'startup','finish_reason':None,'stop_ack':{},'planner_probes':{},'runtime_token':token}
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
            if ('STGPLANNER_S2_TOKEN='+token).encode()+b'\0' in (pr/'environ').read_bytes():
                found.append(int(pr.name))
        except OSError:pass
    return found
def kill_owned(sig):
    for pid in owned():
        try:os.kill(pid,sig)
        except ProcessLookupError:pass
def hard_watchdog():
    while not done.wait(.05):
        if time.monotonic()-t0>=232:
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
    if time.monotonic()-t0>210:raise TimeoutError('startup_and_test_wall_budget_210_s')
    if clock_s()>0 and clock_s()-world_clock_origin>220:raise TimeoutError('simulation_budget_220_s')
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
    lock.update(state=state_name,runtime_active=active,trial=out.name,method='dual_stgp',phase='dual_robot_S2',robot_ids=robots,
                used_s2_attempts=a.index,result_path=str(out),supervisor_pid=os.getpid(),s2_next_stage_authorized=False)
    lock['limits_by_scope']['dual_robot_S2'].update(used=a.index,blocked=a.index>=4)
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
    rospy.init_node('dual_s2_supervisor',disable_signals=True)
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
    launch('mapping',out/'frozen/mapping.launch')
    wait_sim(2.)
    # After settling, parking is tested against this stable physical reference.
    initial_physical={r:tuple(state[r]['physical']) for r in robots}
    result['initial_physical']=initial_physical
    result['phase']='parked_observation'
    event('ready',sim_s=clock_s(),wall_s_from_launch=time.monotonic()-t0)
    for r in robots:
        for key,expected in {'cloud':r+'/velodyne/VLP_16','local_odom':r+'/map','base_odom':'world','sensor_odom':'world','registered':'world','terrain':'world','local_path':r+'/base_link'}.items():
            check(r+'_'+key+'_frame',state[r]['frames'].get(key)==expected,actual=state[r]['frames'].get(key),expected=expected)
    system=rosgraph.Master('/dual_s2_supervisor').getSystemState()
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
    if a.index==4:
        for r in robots:
            own_node='/'+r+'/topo_planner_node'
            subscribers_by_topic=dict(system[1])
            check(r+'_native_planner_own_filtered_mapping_stream',all(own_node in subscribers_by_topic.get('/'+r+'/s2/'+topic,[]) for topic in ['cloud','odom']))
            check(r+'_local_safety_uses_raw_registered_cloud',all('/'+r+'/'+node in subscribers_by_topic.get('/'+r+'/registered_point_cloud',[]) for node in ['localPlanner','terrainAnalysis']))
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
    wait_sim(12.)
    wait(lambda:all((out/r/'s2_native/native_insert.tsv').exists() for r in robots),15,'native mapping insertion')
    if a.index==4:
        from std_srvs.srv import Trigger
        rospy.wait_for_service('/team_s2/checkpoint',timeout=10)
        checkpoint=rospy.ServiceProxy('/team_s2/checkpoint',Trigger)
        wait(lambda:checkpoint().success,20,'pre-motion map checkpoint')
        sequence=['robot_2']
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
    result['phase']='mapping_finalize'
    from std_srvs.srv import Trigger
    from map_core import Fusion,peer_keep
    import numpy as np
    rospy.wait_for_service('/team_s2/freeze',timeout=10)
    freeze=rospy.ServiceProxy('/team_s2/freeze',Trigger)()
    check('mapping_keyframes_frozen',freeze.success)
    wait_sim(4.)
    finish_pubs=[]
    for r in robots:
        for name in ['s2_native','s2_reference']+(['s2_shadow'] if a.index==4 and r=='robot_1' else []):
            pub=rospy.Publisher('/'+r+'/'+name+'/finish',Bool,queue_size=1,latch=True);finish_pubs.append(pub)
    wait(lambda:all(p.get_num_connections()>0 for p in finish_pubs),10,'mapping finish subscribers')
    for pub in finish_pubs:pub.publish(Bool(True))
    wait(lambda:all((out/r/'s2_native/snapshot.json').is_file() and (out/r/'s2_reference/known_plane_cells.csv').is_file() for r in robots),20,'native final maps')
    save=rospy.ServiceProxy('/team_s2/save',Trigger)
    saved=[None]
    def save_ready():
        saved[0]=save();return saved[0].success
    wait(save_ready,15,'team map final snapshots')
    metrics=json.loads((out/'team/final_metrics.json').read_text());stats=json.loads((out/'team/bridge_stats.json').read_text())
    snapshots={r:json.loads((out/r/'s2_native/snapshot.json').read_text()) for r in robots}
    references={}
    for r in robots:
        with (out/r/'s2_reference/known_plane_cells.csv').open() as f:
            references[r]={(int(math.floor(float(row['x'])/.4)),int(math.floor(float(row['y'])/.4))) for row in csv.DictReader(f)}
        cells={tuple(v[:2]) for v in snapshots[r]['cells'] if v[2]==0}
        inserts=[line for line in (out/r/'s2_reference/coverage_insert.tsv').read_text().splitlines() if line.strip()]
        reference_insertions=len(inserts)
        check(r+'_two_native_maps_same_input_exact_plane_set',cells==references[r],native_cells=len(cells),reference_cells=len(references[r]),symmetric_difference=len(cells^references[r]))
        check(r+'_native_insertions_match_reference',snapshots[r]['insertions']==reference_insertions,native=snapshots[r]['insertions'],reference=reference_insertions,keyframes=stats[r]['keyframes'])
        check(r+'_mapping_nonempty',len(cells)>100 and snapshots[r]['insertions']>=8,plane_cells=len(cells),insertions=snapshots[r]['insertions'])
        check(r+'_native_full_map_saved',(out/r/'s2_native/native.ufo').stat().st_size>1000,bytes=(out/r/'s2_native/native.ufo').stat().st_size)
        check(r+'_registered_cloud_known_transform',stats[r]['geometry_matches']>=5 and stats[r]['max_geometry_error_m']<.002,matched=stats[r]['geometry_matches'],max_error_m=stats[r]['max_geometry_error_m'])
    union=references['robot_1']|references['robot_2'];intersection=references['robot_1']&references['robot_2']
    check('coverage_union_matches_independent_original_scorers',metrics['union_cells']==len(union) and abs(metrics['union_area_m2']-len(union)*.16)<1e-8,cells=len(union),area_m2=metrics['union_area_m2'])
    check('nontrivial_partial_overlap',0<len(intersection)<min(map(len,references.values())),intersection=len(intersection),source_counts={r:len(v) for r,v in references.items()})
    check('overlap_counted_once',abs(metrics['naive_sum_area_m2']-metrics['union_area_m2']-len(intersection)*.16)<1e-8,overcount_prevented_m2=len(intersection)*.16)
    check('live_duplicate_stale_bad_frame_injection_invariant',all(metrics['transport_checks'].values()),checks=metrics['transport_checks'])
    independent=Fusion()
    for r,m in snapshots.items():assert independent.ingest(m)=='accepted'
    fused=independent.fused()
    with (out/'team/fused_cells.csv').open() as f:actual={tuple(int(row[k]) for k in ['ix','iy','iz']):(int(row['state']),int(row['conflict'])) for row in csv.DictReader(f)}
    check('fused_3d_grid_exact_offline_recomputation',actual==fused,cells=len(fused),conflicts=metrics['conflict_cells'])
    check('peer_filter_observed_body_hits',all(stats[r]['removed_points']>0 for r in robots),removed_points={r:stats[r]['removed_points'] for r in robots},fresh_frames={r:stats[r]['fresh_peer_frames'] for r in robots})
    if a.index==3:
        q=stats['robot_2']['first_pose'][3:];yaw=math.atan2(2*(q[3]*q[2]+q[0]*q[1]),1-2*(q[1]*q[1]+q[2]*q[2]))
        check('robot2_known_90_degree_initial_yaw',abs(yaw-math.pi/2)<.02,yaw_rad=yaw)
    if a.index==4:
        wait(lambda:(out/'robot_1/s2_shadow/snapshot.json').is_file(),15,'shadow map')
        shadow=json.loads((out/'robot_1/s2_shadow/snapshot.json').read_text())
        check('unmasked_shadow_same_keyframe_count',shadow['insertions']==snapshots['robot_1']['insertions'],raw=shadow['insertions'],masked=snapshots['robot_1']['insertions'])
        before=json.loads((out/'team/pre_motion.json').read_text());peer=before['peer']['robot_2']
        def body_occupied(m):
            occupied=np.array([v[:3] for v in m['cells'] if v[3]==2],dtype=float).reshape((-1,3))
            centers=(occupied+.5)*.4;keep,_=peer_keep(centers,peer,peer['stamp']);above=centers[:,2]>peer['position'][2]+.1
            return {tuple(int(x) for x in v) for v in occupied[(~keep)&above]}
        raw_before=body_occupied(before['raw_shadow']);masked_before=body_occupied(before['masked']['robot_1']);masked_after=body_occupied(snapshots['robot_1']);extras=raw_before-masked_before
        check('peer_body_positive_unmasked_control',len(extras)>0,unmasked_before=len(raw_before),masked_before=len(masked_before),raw_extra_voxels=len(extras))
        check('no_permanent_peer_wall_in_departed_body_volume',not masked_before and not masked_after,occupied_before=len(masked_before),occupied_after=len(masked_after))
        result['shadow_control']={'raw_before_body_occupied':len(raw_before),'masked_before_body_occupied':len(masked_before),'masked_after_old_body_occupied':len(masked_after),'raw_extra_body_voxels':len(extras),'raw_shadow_after_old_body_occupied':len(body_occupied(shadow)),'peer_reference':peer,'scope':'this short known-pose motion only'}
    for r in robots:
        sample=out/'team'/(r+'_filter_sample')
        if sample.exists():
            meta=json.loads((sample/'metadata.json').read_text());raw=np.frombuffer((sample/'raw_records.bin').read_bytes(),dtype=np.dtype('V'+str(meta['point_step'])));indices=np.load(sample/'kept_indices.npy')
            check(r+'_filter_output_exact_original_record_subset',raw[indices].tobytes()==(sample/'kept_records.bin').read_bytes() and len(indices)<len(raw),raw_points=len(raw),kept_points=len(indices),added_points=0)
    result['mapping_metrics']=metrics;result['bridge_stats']=stats
    check('no_unprefixed_or_cross_robot_TF',not tf_bad,violations=tf_bad[:10])
    result['finish_reason']='completed_S2_case'
    result['sim_elapsed_s']=clock_s()-sim0
    snapshot('final')
except BaseException as exc:
    result['finish_reason']='failed_S2_case'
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
    check('runtime_wall_under_240_s',result['runtime_wall_s']<=240,wall_s=result['runtime_wall_s'])
    check('simulation_under_240_s',result['total_sim_elapsed_s'] is not None and result['total_sim_elapsed_s']<=240,sim_s=result['total_sim_elapsed_s'])
    check('all_owned_runtime_cleaned',not result['remaining_owned_pids'],remaining=result['remaining_owned_pids'])
    dump(out/'tf_audit.json',{'parents':{k:sorted(v) for k,v in tf_parents.items()},'publishers':{k:sorted(v) for k,v in tf_authorities.items()},'violations':tf_bad})
    baseline=verify_baseline();dump(out/'baseline_preservation.json',baseline);check('single_robot_baseline_files_preserved',baseline['all_preserved'],changed=baseline['changed_files'])
    result['passed']=result['finish_reason']=='completed_S2_case' and all(c['passed'] for c in result['checks'])
    dump(out/'result.json',result)
    limits=json.loads(LIMITS.read_text());limits['attempts'][-1].update(state='complete',passed=result['passed'],finish_reason=result['finish_reason'],runtime_wall_s=result['runtime_wall_s'],sim_elapsed_s=result.get('total_sim_elapsed_s'))
    if len(limits['attempts'])==4:limits['new_attempts_blocked']=True
    dump(LIMITS,limits)
    sync_lock('s2_between_trials' if a.index<4 else 's2_complete',False)
    event('result',passed=result['passed'],checks=len(result['checks']),wall_s=result['runtime_wall_s'],sim_s=result.get('sim_elapsed_s'))
    event_file.close();metrics_file.close()
    for f in handles:f.close()
sys.exit(0 if result['passed'] else 2)

