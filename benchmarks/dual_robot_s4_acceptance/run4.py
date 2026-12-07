#!/usr/bin/env python3
"""One of two authorized S4 C0/C1 supplemental attempts; all earlier results immutable."""
import argparse, copy, csv, fcntl, json, math, os, signal, subprocess, sys, threading, time, traceback
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from common4a import ROOT,BASE,CODE,DELIVERY,OWNER,LIMITS,LOCK,dump,sha,assert_idle,runtime,verify_baseline
from core4 import footprint,polygon_clearance,distance
p=argparse.ArgumentParser();p.add_argument('--index',type=int,required=True,choices=[1,2]);a=p.parse_args()
out=ROOT/'benchmarks/results'/('dual_stgp_20261029_s4_acceptance_%02d'%(a.index+4))
manifest=json.loads((out/'manifest.json').read_text())
for name,expected in manifest['frozen_sha256'].items():assert sha(out/name)==expected,name
for info in json.loads((out/'frozen/executables.json').read_text()).values():assert sha(Path(info['path']))==info['sha256']
assert_idle()
with (ROOT/'codex/DUAL_ROBOT_S4_ACCEPTANCE_ATTEMPT_MUTEX').open('w') as mutex:
    fcntl.flock(mutex,fcntl.LOCK_EX)
    limits=json.loads(LIMITS.read_text())
    assert limits['offline_preflight_passed'],'offline repairs and config preflight required'
    assert sha(DELIVERY/'offline_preflight.json')==limits['offline_preflight_sha256']
    assert limits['owner_thread']==OWNER and limits['max_attempts']==2 and not limits['next_stage_authorized']
    assert len(limits['attempts'])<2 and len(limits['attempts'])+1==a.index,'No retry or out-of-order launch permitted'
    assert not any(x['index']==a.index for x in limits['attempts'])
    attempt={'index':a.index,'case':manifest['case'],'trial':out.name,'reserved_unix':time.time(),'state':'reserved'}
    limits['attempts'].append(attempt);dump(LIMITS,limits)
token='dual_s4a_'+out.name
implementation=out/'implementation';implementation.mkdir(exist_ok=False)
for path in CODE.rglob('*'):
    if path.is_file() and '__pycache__' not in str(path):
        dest=implementation/path.relative_to(CODE);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
dump(out/'implementation_sha256.json',{str(p.relative_to(implementation)):sha(p) for p in implementation.rglob('*') if p.is_file()})
os.environ['STGPLANNER_S4A_TOKEN']=token
os.environ['ROS_LOG_DIR']=str(out/'ros');(out/'ros').mkdir()
t0=time.monotonic();wall_end=t0+600;children=[];handles=[];done=threading.Event();data_lock=threading.RLock()
event_file=(out/'events.jsonl').open('w')
metrics_file=(out/'metrics.jsonl').open('w')
result={'trial':out.name,'case':manifest['case'],'index':a.index,'robot_count':manifest['robot_count'],'authorized_cap':2,'wall_limit_s':600,'sim_limit_s':600,
        'stage':'S4_supplemental','coverage_success_claimed':False,'checks':[],'errors':[],'phase':'startup','finish_reason':None,'stop_ack':{},'planner_probes':{},'runtime_token':token}
world_clock_origin=0.
result['world_clock_origin_s']=world_clock_origin
robots=['robot_'+str(i) for i in range(1,manifest['robot_count']+1)]
state={r:{'counts':{},'frames':{},'pose':None,'physical':None,'cmd':0.,'max_cmd':0.,'parked_max_cmd':0.,'last_odom_wall':0.,'last_cloud_wall':0.} for r in robots}
tf_parents={};tf_authorities={};tf_bad=[];subscribers=[];initial_physical={};active_robot=None;move_origin={};sim0=None
pause_pubs={};motions={};stops={};inits={};listener=None;rospy=None
last_sample=0.
latest_model_names=[];stationary_refs={};stationary_max={r:0. for r in robots}
team=None
latest_maps={};permissions={r:False for r in robots};permission_pubs={};contact_monitor=None
result.update(min_center_separation_m=1e9,min_footprint_clearance_m=1e9,held_nonzero_command_samples=0,narrow_simultaneous_occupancy_samples=0)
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
            if ('STGPLANNER_S4A_TOKEN='+token).encode()+b'\0' in (pr/'environ').read_bytes():
                found.append(int(pr.name))
        except OSError:pass
    return found
def kill_owned(sig):
    for pid in owned():
        try:os.kill(pid,sig)
        except ProcessLookupError:pass
def hard_watchdog():
    while not done.wait(.05):
        if time.monotonic()-t0>=590:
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
    if async_safety_error:raise RuntimeError(async_safety_error[0])
    if team and team.error:raise RuntimeError(team.error)
    for robot,reference in stationary_refs.items():
        if state[robot]['physical']:
            position=state[robot]['physical']
            stationary_max[robot]=max(stationary_max[robot],math.hypot(position[0]-reference[0],position[1]-reference[1]))
    if time.monotonic()-last_sample>.2:
        sample_metrics();last_sample=time.monotonic()
    if time.monotonic()-t0>560:raise TimeoutError('startup_and_test_wall_budget_560_s')
    if clock_s()>0 and clock_s()-world_clock_origin>575:raise TimeoutError('simulation_budget_575_s')
    exited=[(name,p.poll()) for name,p in children if p.poll() is not None]
    if exited:raise RuntimeError('launch exited '+str(exited))
    if tf_bad:raise RuntimeError('TF namespace violation '+str(tf_bad[:3]))
    if rospy and rospy.core.is_initialized():
        from std_msgs.msg import Bool
        for r,pub in permission_pubs.items():pub.publish(Bool(permissions[r]))
    if len(robots)==2 and all(state[r]['physical'] for r in robots):
        p1,p2=[state[r]['physical'] for r in robots];center=distance(p1,p2)
        shapes=[footprint((state[r]['physical'][0],state[r]['physical'][1],state[r].get('physical_yaw',0))) for r in robots]
        clearance=polygon_clearance(*shapes);result['min_center_separation_m']=min(result['min_center_separation_m'],center);result['min_footprint_clearance_m']=min(result['min_footprint_clearance_m'],clearance)
        if clearance<.18:
            for r in robots:permissions[r]=False
            for pub in permission_pubs.values():pub.publish(Bool(False))
            raise RuntimeError('independent footprint safety stop: clearance '+str(clearance))
        if manifest['scenario']=='narrow_passage':
            inside=[r for r in robots if abs(state[r]['physical'][0])<3.5 and abs(state[r]['physical'][1])<1.2]
            if len(inside)>1:result['narrow_simultaneous_occupancy_samples']+=1;raise RuntimeError('two footprints in reserved narrow passage')
    if contact_monitor and contact_monitor.non_ground:raise RuntimeError('Gazebo non-ground collision')

async_safety_error=[]
def safety_heartbeat():
    while not done.wait(.05):
        if not rospy or not rospy.core.is_initialized():continue
        try:
            from std_msgs.msg import Bool
            if all(state[r]['physical'] for r in robots):
                shapes=[footprint((state[r]['physical'][0],state[r]['physical'][1],state[r].get('physical_yaw',0))) for r in robots]
                clearance=polygon_clearance(*shapes)
                result['min_footprint_clearance_m']=min(result['min_footprint_clearance_m'],clearance)
                if clearance<.18:async_safety_error[:]=['independent asynchronous footprint safety stop']
                if manifest['scenario']=='narrow_passage' and sum(abs(state[r]['physical'][0])<3.5 and abs(state[r]['physical'][1])<1.2 for r in robots)>1:
                    result['narrow_simultaneous_occupancy_samples']+=1;async_safety_error[:]=['asynchronous dual narrow occupancy safety stop']
            if contact_monitor and contact_monitor.non_ground:async_safety_error[:]=['asynchronous non-ground robot contact']
            if async_safety_error:
                for r in robots:permissions[r]=False
            for r,pub in list(permission_pubs.items()):pub.publish(Bool(bool(permissions[r]) and not async_safety_error))
        except Exception as exc:
            if not rospy.is_shutdown():async_safety_error[:]=['safety heartbeat error '+str(exc)]
threading.Thread(target=safety_heartbeat,daemon=True).start()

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
    lock.update(state=state_name,runtime_active=active,trial=out.name,method='dual_stgp',phase='dual_robot_S4_supplemental',robot_ids=robots,
                used_s4_acceptance_attempts=a.index,result_path=str(out),supervisor_pid=os.getpid(),s4_acceptance_next_stage_authorized=False)
    lock['limits_by_scope']['dual_robot_S4_acceptance'].update(used=a.index,blocked=a.index>=2)
    dump(LOCK,lock)
def sample_metrics():
    snap={'wall_s':round(time.monotonic()-t0,3),'sim_s':clock_s(),'phase':result['phase'],'robots':{}}
    for r in robots:snap['robots'][r]={'pose':state[r]['pose'],'physical':state[r]['physical'],'physical_yaw':state[r].get('physical_yaw',0.),'cmd':state[r]['cmd'],'permission':permissions[r],'counts':dict(state[r]['counts'])}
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
    from std_msgs.msg import Bool,Float64,String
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
    rospy.init_node('dual_s4_supervisor',disable_signals=True)
    def model_cb(msg):
        global latest_model_names
        latest_model_names=list(msg.name)
        for r in robots:
            if r in msg.name:
                p=msg.pose[msg.name.index(r)].position
                state[r]['physical']=(p.x,p.y,p.z)
                q=msg.pose[msg.name.index(r)].orientation;state[r]['physical_yaw']=math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))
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
    from team4 import Team
    team=Team(globals())
    def native_map_cb(msg,r):
        parsed=json.loads(msg.data)
        if parsed['source']==r and parsed.get('schema')==2 and parsed.get('resolution')==.1 and parsed.get('state_method')=='actual_leaf_iterator':team.native_map(r,parsed)
    for r in robots:
        permission_pubs[r]=rospy.Publisher('/'+r+'/s3/motion_permission',Bool,queue_size=1,latch=True)
        subscribers.append(rospy.Subscriber('/'+r+'/s3a_planning/snapshot',String,lambda msg,r=r:native_map_cb(msg,r),queue_size=2,buff_size=16*1024*1024))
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
    system=rosgraph.Master('/dual_s3_supervisor').getSystemState()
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
        check(r+'_one_command_publisher',pubs==['/s3_safety_gate'],publishers=pubs)
        transform=listener.lookupTransform('world',r+'/base_link',rospy.Time(0))
        check(r+'_world_to_base_tf',all(math.isfinite(v) for v in transform[0]),translation=list(transform[0]))
    actual_robots=sorted(n for n in latest_model_names if n.startswith('robot_'))
    check('exact_expected_models_only',actual_robots==robots,actual=actual_robots,expected=robots)
    if True:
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
    snapshot('before_tasks')
    from runtime4 import run as run_tasks
    module_evidence={module_name:{'path':str(Path(sys.modules[module_name].__file__).resolve()),'sha256':sha(Path(sys.modules[module_name].__file__))} for module_name in ['core4','transport4','team4','runtime4']}
    assert all(Path(info['path']).parent==CODE for info in module_evidence.values()),module_evidence
    dump(out/'python_modules.json',module_evidence)
    run_tasks(globals())
    for r in robots:permissions[r]=False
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
        for name in ['s2_native','s2_reference','s3a_planning']:
            pub=rospy.Publisher('/'+r+'/'+name+'/finish',Bool,queue_size=1,latch=True);finish_pubs.append(pub)
    wait(lambda:all(p.get_num_connections()>0 for p in finish_pubs),10,'mapping finish subscribers')
    for pub in finish_pubs:pub.publish(Bool(True))
    wait(lambda:all((out/r/'s2_native/snapshot.json').is_file() and (out/r/'s2_reference/known_plane_cells.csv').is_file() and (out/r/'s3a_planning/snapshot.json').is_file() for r in robots),20,'native final maps')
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
    check('nonempty_mapping_union',len(union)>0,intersection=len(intersection),source_counts={r:len(v) for r,v in references.items()})
    check('overlap_counted_once',abs(metrics['naive_sum_area_m2']-metrics['union_area_m2']-len(intersection)*.16)<1e-8,overcount_prevented_m2=len(intersection)*.16)
    check('live_duplicate_stale_bad_frame_injection_invariant',all(metrics['transport_checks'].values()),checks=metrics['transport_checks'])
    independent=Fusion()
    for r,m in snapshots.items():assert independent.ingest(m)=='accepted'
    fused=independent.fused()
    with (out/'team/fused_cells.csv').open() as f:actual={tuple(int(row[k]) for k in ['ix','iy','iz']):(int(row['state']),int(row['conflict'])) for row in csv.DictReader(f)}
    check('fused_3d_grid_exact_offline_recomputation',actual==fused,cells=len(fused),conflicts=metrics['conflict_cells'])
    result['peer_mask_removed_points']={r:stats[r]['removed_points'] for r in robots}
    for r in robots:
        sample=out/'team'/(r+'_filter_sample')
        if sample.exists():
            meta=json.loads((sample/'metadata.json').read_text());raw=np.frombuffer((sample/'raw_records.bin').read_bytes(),dtype=np.dtype('V'+str(meta['point_step'])));indices=np.load(sample/'kept_indices.npy')
            check(r+'_filter_output_exact_original_record_subset',raw[indices].tobytes()==(sample/'kept_records.bin').read_bytes() and len(indices)<=len(raw),raw_points=len(raw),kept_points=len(indices),added_points=0)
    result['mapping_metrics']=metrics;result['bridge_stats']=stats
    check('no_unprefixed_or_cross_robot_TF',not tf_bad,violations=tf_bad[:10])
    if contact_monitor:
        result['contact_audit']=contact_monitor.result()
        check('Gazebo_contact_transport_positive_ground_control',contact_monitor.ground>0,ground_pairs=contact_monitor.ground)
        check('no_robot_wall_or_peer_contacts',not contact_monitor.non_ground,contacts=contact_monitor.non_ground)
    check('minimum_inflated_footprint_margin',result['min_footprint_clearance_m']>=.18,clearance_m=result['min_footprint_clearance_m'])
    if manifest['scenario']=='narrow_passage':check('no_simultaneous_passage_occupancy',result['narrow_simultaneous_occupancy_samples']==0)
    result['planning_maps']={r:json.loads((out/r/'s3a_planning/snapshot.json').read_text()) for r in robots}
    check('fine_planning_maps_actual_leaves',all(m['schema']==2 and m['resolution']==.1 and m['state_method']=='actual_leaf_iterator' for m in result['planning_maps'].values()))
    result['planning_maps']={r:{k:v for k,v in m.items() if k!='cells'} for r,m in result['planning_maps'].items()}
    from runtime4 import finish as finish_communication
    finish_communication(globals())
    result['finish_reason']='completed_S4_case'
    result['sim_elapsed_s']=clock_s()-sim0
    snapshot('final')
except BaseException as exc:
    result['finish_reason']='failed_S4_case'
    result['errors'].append({'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()})
    for r in robots:permissions[r]=False
    if latest_maps:dump(out/'last_live_maps.json',latest_maps)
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
    for r in robots:permissions[r]=False
    if contact_monitor:result['contact_audit']=contact_monitor.result()
    if team:
        team.close()
        result['communication']=json.loads((out/'communication_final.json').read_text())
    clean();done.set()
    result['last_clock_s_after_cleanup']=clock_s()
    result['total_sim_elapsed_s']=max(0.,result['last_clock_s_after_cleanup']-world_clock_origin) if result['last_clock_s_after_cleanup'] else None
    check('runtime_wall_under_600_s',result['runtime_wall_s']<=600,wall_s=result['runtime_wall_s'])
    check('simulation_under_600_s',result['total_sim_elapsed_s'] is not None and result['total_sim_elapsed_s']<=600,sim_s=result['total_sim_elapsed_s'])
    check('all_owned_runtime_cleaned',not result['remaining_owned_pids'],remaining=result['remaining_owned_pids'])
    dump(out/'tf_audit.json',{'parents':{k:sorted(v) for k,v in tf_parents.items()},'publishers':{k:sorted(v) for k,v in tf_authorities.items()},'violations':tf_bad})
    baseline=verify_baseline();dump(out/'baseline_preservation.json',baseline);check('single_robot_baseline_files_preserved',baseline['all_preserved'],changed=baseline['changed_files'])
    result['passed']=result['finish_reason']=='completed_S4_case' and all(c['passed'] for c in result['checks'])
    dump(out/'result.json',result)
    limits=json.loads(LIMITS.read_text());limits['attempts'][-1].update(state='complete',passed=result['passed'],finish_reason=result['finish_reason'],runtime_wall_s=result['runtime_wall_s'],sim_elapsed_s=result.get('total_sim_elapsed_s'))
    if len(limits['attempts'])==2:limits['new_attempts_blocked']=True
    dump(LIMITS,limits)
    sync_lock('s4a_between_trials' if a.index<2 else 's4a_complete',False)
    event('result',passed=result['passed'],checks=len(result['checks']),wall_s=result['runtime_wall_s'],sim_s=result.get('sim_elapsed_s'))
    event_file.close();metrics_file.close()
    for f in handles:f.close()
sys.exit(0 if result['passed'] else 2)

