#!/usr/bin/env python3
"""A bounded, freshly counted native Scene4 single/team exploration attempt."""
import argparse,copy,csv,queue,fcntl,json,math,os,signal,subprocess,sys,threading,time,traceback,shutil,datetime
from pathlib import Path
sys.setswitchinterval(.001) # Bound GIL handoff latency for the command gate under ROS callback load.
from wall_common import *
from core import *
from traffic import TrafficController,rectangle as body_rectangle,clearance as body_clearance
from progress import ProgressTracker,route_remaining
from free_memory import ObservedFreeMemory
from static_guard import StaticObstacleGuard
from recovery import RecoverySupervisor
from kinematics import Kinematics
from safety_recorder import SafetyRecorder
from event_writer import EventWriter
import faulthandler
from region_allocator import LeaderSupportAllocator,TILE,OX,OY,WIDTH,HEIGHT
allocator=LeaderSupportAllocator();catalogs={};last_catalog_stamps={};last_rescue=None;last_rescue_robot=None
p=argparse.ArgumentParser();p.add_argument('--index',type=int,required=True);p.add_argument('--arm',choices=['single','dual'],required=True);a=p.parse_args()
out=ROOT/'benchmarks/results'/('wall_recovery_scene4_20261105_%02d_%s'%(a.index,a.arm));manifest=json.loads((out/'manifest.json').read_text())
verified_native=manifest.get('coordination_policy')=='verified_old_dual02_native_preference'
if verified_native:
 from native_preference import NativePreferenceAllocator
 import core as native_core
 allocator=NativePreferenceAllocator();TILE,OX,OY,WIDTH,HEIGHT=native_core.TILE,native_core.OX,native_core.OY,native_core.WIDTH,native_core.HEIGHT
idle()
assert json.loads((out/'offline_preflight.json').read_text())['all_passed'] and sha(out/'offline_preflight.json')==manifest['offline_preflight_sha256']
for rel,h in manifest['frozen_sha256'].items():assert sha(out/rel)==h,rel
for item in manifest['executables'].values():assert sha(item['path'])==item['sha256'],item
for rel,h in manifest['implementation_sha256'].items():assert sha(CODE/rel)==h,rel
with (ROOT/'codex/WALL_RECOVERY_ATTEMPT_MUTEX').open('w') as f:
 fcntl.flock(f,fcntl.LOCK_EX);l=json.loads(LIMITS.read_text());assert l['offline_preflight_passed'] and not l['new_attempts_blocked']
 assert len(l['attempts'])<4 and len(l['attempts'])+1==a.index
 assert a.arm=='dual','This finite scope is dual validation only'
 assert all(reference_checks(out).values()),'Frozen single04 reference mismatch'
 l['attempts'].append(dict(index=a.index,arm=a.arm,trial=out.name,state='reserved',unix=time.time()));dump(LIMITS,l)
t0=time.monotonic();token=out.name;os.environ['STGPLANNER_NATIVE_TEAM_TOKEN']=token;os.environ['ROS_LOG_DIR']=str(out/'ros')
children=[];handles=[];done=threading.Event();stopping=threading.Event();active=False;rospy=None;mutex=threading.RLock();start_sim=None;start_wall=None;end_sim=None;contact_monitor=None;gate_thread=None
robots=['robot_'+str(i+1) for i in range(manifest['robot_count'])];ids=[int(r[-1]) for r in robots]
events=(out/'events.jsonl').open('w');metrics=(out/'metrics.jsonl').open('w');assignment_log=(out/'assignments.jsonl').open('w');planlog=(out/'native_plans.jsonl').open('w');startup_trace=(out/'startup_trace.jsonl').open('w');cataloglog=(out/'catalogs.jsonl').open('w');regionlog=(out/'regions.jsonl').open('w')
eventwriter=EventWriter(events)
result=dict(trial=out.name,index=a.index,arm=a.arm,robot_count=len(robots),finish_reason=None,checks={},errors=[],T95_sim_s=None,T95_wall_s=None,min_footprint_clearance_m=None,stop_ack={},parking_drift_m={},max_parked_command={},native_plan_counts={r:0 for r in robots},empty_plan_counts={r:0 for r in robots},blocked_targets={r:[] for r in robots},source_frames={},distance_m={r:0. for r in robots},speed_limit_m_s=2.,traffic_margin_m=.35,retreat_min_clearance_m=.24)
state={r:dict(pose=None,physical=None,yaw=0.,raw=None,raw_wall=0.,cmd=0.,cloud_wall=0.,odom_wall=0.,plan={},goal=None,permission=False,allow_wall=0.,distance=0.,last_pose=None) for r in robots}
sources={r:set() for r in robots};score_stamps={};bids={};bidwall={};owners={};leases={};epoch=0;last_assign=0.;pubs={};motions={};stops={};planners={};pauses={};inits={};score_finish={};subs=[];syncs=[];mapping_last={};mapping_stats={r:dict(frames=0,removed=0) for r in robots};errors_async=[];park_refs={};park_started=None;execution_grids={};traffic_state={r:dict(mode='NONE',held=False) for r in robots};feedback_counts={r:0 for r in robots};repair_snapshots=set();traffic_controller=TrafficController(margin=.35);traffic_grids={};free_memory={r:ObservedFreeMemory() for r in robots};local_filter_stats={r:dict(frames=0,removed=0) for r in robots};retreat_queue=queue.Queue();retreat_evidence_count=0;static_guard=StaticObstacleGuard();mobility={r:RecoverySupervisor() for r in robots};kinematics={r:Kinematics() for r in robots};recorder=SafetyRecorder(out/'safety_inputs.jsonl.gz');recovery_windows={r:0 for r in robots};static_queue=queue.Queue();static_evidence_count=0
def event(kind,**kw):
 row=dict(kind=kind,wall_s=time.monotonic()-t0,sim_s=(rospy.get_time()-start_sim) if rospy and start_sim is not None else None,**kw)
 eventwriter.put(row)
def flush_retreat_evidence():
 global retreat_evidence_count
 while not retreat_queue.empty():
  evidence=retreat_queue.get_nowait();retreat_evidence_count+=1;dump(out/'traffic_recovery'/('retreat_%03d.json'%retreat_evidence_count),evidence)
def flush_static_evidence():
 global static_evidence_count
 while not static_queue.empty():
  item=static_queue.get_nowait();static_evidence_count+=1;dump(out/'static_guard'/('rejection_%03d.json'%static_evidence_count),item)
def owned():
 found=[]
 for pr in Path('/proc').iterdir():
  if not pr.name.isdigit() or int(pr.name)==os.getpid():continue
  try:
   if ('STGPLANNER_NATIVE_TEAM_TOKEN='+token).encode()+b'\0' in (pr/'environ').read_bytes():found.append(int(pr.name))
  except OSError:pass
 return found
def kill_owned(sig):
 for pid in owned():
  try:os.kill(pid,sig)
  except ProcessLookupError:pass
def watchdog():
 if not done.wait(2375):
  errors_async.append('hard_wall_watchdog');stopping.set();kill_owned(signal.SIGTERM)
  if not done.wait(5):kill_owned(signal.SIGKILL)
signal.signal(signal.SIGINT,lambda *_:errors_async.append('external_interrupt'))
signal.signal(signal.SIGUSR1,lambda *_:errors_async.append('diagnostic_abort'))
threading.Thread(target=watchdog,daemon=True).start()
shutil.copytree(CODE,out/'implementation',ignore=shutil.ignore_patterns('__pycache__','bin'))
dump(out/'implementation_sha256.json',{str(p.relative_to(out/'implementation')):sha(p) for p in (out/'implementation').rglob('*') if p.is_file()})
archive=out/'executed_binaries';archive.mkdir()
header_metadata=json.loads((DELIVERY/'native_header_snapshot.json').read_text());shutil.copy2(DELIVERY/'native_header_snapshot.json',out/'native_header_snapshot.json')
for header,item in header_metadata['files'].items():
 assert sha(header)==item['sha256'];target=out/'executed_headers'/Path(header).relative_to('/opt/stgplanner/dual_robot_runtime_repair_headers');target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(header,target)
shutil.copy2(DELIVERY/'native_build_receipt.json',out/'native_build_receipt.json')
for k,v in manifest['executables'].items():
 shutil.copy2(v['path'],archive/k);assert sha(archive/k)==v['sha256'],k
def lock_state(s,active_runtime):
 l=json.loads(LOCK.read_text());assert l['owner_thread']==OWNER;l.update(state=s,runtime_active=active_runtime,phase='dual_robot_wall_recovery',trial=out.name,result_path=str(out),supervisor_pid=os.getpid(),updated_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat())
 l['limits_by_scope']['dual_robot_wall_recovery'].update(used=a.index,blocked=a.index>=4);dump(LOCK,l)
def launch(name):
 f=(out/(name+'.log')).open('w');handles.append(f);child=subprocess.Popen(['roslaunch',str(out/'frozen'/(name+'.launch'))],stdout=f,stderr=subprocess.STDOUT,start_new_session=True);children.append((name,child));event('launch',name=name,pid=child.pid)
def guard():
 if recorder.error:raise RuntimeError(recorder.error)
 if eventwriter.error:raise RuntimeError(eventwriter.error)
 if active and time.monotonic()-result.get('gate_heartbeat_wall',time.monotonic())>1.5:
  with (out/'supervisor_timeout_threads.log').open('w') as fp:faulthandler.dump_traceback(file=fp,all_threads=True)
  raise RuntimeError('command_gate_heartbeat_lost')
 if errors_async:raise RuntimeError(errors_async[0])
 if gate_thread is not None and not gate_thread.is_alive():raise RuntimeError('traffic_gate_thread_failed')
 if any(state[r].get('physical_wall') and time.monotonic()-state[r]['physical_wall']>.65 for r in robots):raise RuntimeError('independent_physical_observer_stale')
 if contact_monitor and contact_monitor.non_ground:raise RuntimeError('Gazebo_non_ground_contact')
 if time.monotonic()-t0>2300:raise TimeoutError('wall_budget_including_startup')
 if rospy and rospy.core.is_initialized() and rospy.get_time()-manifest['world_clock_origin_s']>2320:raise TimeoutError('sim_budget_including_startup')
 dead=[(n,c.poll()) for n,c in children if c.poll() is not None]
 if dead:raise RuntimeError('launch_exit:'+str(dead))
def wait(pred,seconds,label):
 until=time.monotonic()+seconds
 while time.monotonic()<until:
  guard()
  if pred():return
  time.sleep(.03)
 raise TimeoutError(label)
try:
 import rospy,rosgraph,rosnode,message_filters,numpy as np,tf
 from actionlib.action_client import ActionClient,CommState
 from std_msgs.msg import Bool,Float64,String,Int32MultiArray,Float64MultiArray
 from nav_msgs.msg import Odometry,OccupancyGrid
 from geometry_msgs.msg import Pose,Twist,PoseArray
 from sensor_msgs.msg import PointCloud2,JointState
 from gazebo_msgs.msg import ModelStates
 from control_planner_interface.msg import VehicleExecuteAction,VehicleExecuteGoal,ExplorerPlannerAction,ExplorerPlannerGoal,Path as PlannerPath,PlannerMsgs
 sys.path.insert(0,str(CODE.parent/'dual_robot_s2'));from map_core import transform,peer_keep
 sys.path.insert(0,str(CODE.parent/'dual_robot_s4_acceptance'));from core4 import footprint,polygon_clearance
 class Client:
  def __init__(self,ns,spec):self.client=ActionClient(ns,spec);self.handle=None
  def ready(self):return self.client.wait_for_server(rospy.Duration(.02))
  def send(self,g):self.handle=self.client.send_goal(g)
  def get_state(self):
   if self.handle is None:return 9
   s=self.handle.get_goal_status()
   return 1 if self.handle.get_comm_state()!=CommState.DONE and s in [2,3,4,5,8,9] else s
  def get_result(self):return self.handle.get_result() if self.handle else None
  def cancel(self):self.client.cancel_all_goals()
 lock_state('running',True);launch('simulation');wait(rosgraph.is_master_online,55,'master unavailable')
 rospy.set_param('/use_sim_time',True);rospy.init_node('native_team_supervisor',disable_signals=True)
 def physical_state_callback(m):
  for r in robots:
   if r in m.name:
    p=m.pose[m.name.index(r)];q=p.orientation;state[r]['physical']=[p.position.x,p.position.y,p.position.z];state[r]['yaw']=math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z));state[r]['physical_wall']=time.monotonic()
 last_physical_decode=[-1e9]
 def physical_wire(m):
  now=time.monotonic()
  if now-last_physical_decode[0]<.02:return
  last_physical_decode[0]=now
  try:
   decoded=ModelStates();decoded.deserialize(m._buff);physical_state_callback(decoded)
  except Exception as e:errors_async.append('physical_observer_error:'+str(e))
 subs.append(rospy.Subscriber('/gazebo/model_states',rospy.AnyMsg,physical_wire,queue_size=1,buff_size=4*1024*1024))
 wait(lambda:all(state[r]['physical'] for r in robots),60,'Gazebo models missing')
 from contacts import ContactMonitor
 contact_monitor=ContactMonitor(out)
 def base(m,r):
  s=state[r];p=m.pose.pose;xyz=[p.position.x,p.position.y,p.position.z];s['pose']=copy.deepcopy(p);s['odom_wall']=time.monotonic()
  q=p.orientation;yaw=math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z));stamp=m.header.stamp.to_sec();previous=s.get('kinematic')
  s['measured_v'],s['measured_w']=kinematics[r].update(stamp,(xyz[0],xyz[1],yaw))
  s['odom_stamp']=stamp
  s['kinematic']=(stamp,xyz[0],xyz[1],yaw)
  if active and s['last_pose']:result['distance_m'][r]+=math.hypot(xyz[0]-s['last_pose'][0],xyz[1]-s['last_pose'][1])
  s['last_pose']=xyz
 def raw(m,r):state[r].update(raw=m,raw_wall=time.monotonic())
 def command(m,r):
  state[r]['cmd']=max(abs(m.linear.x),abs(m.angular.z))
  if park_started is not None:result['max_parked_command'][r]=max(result['max_parked_command'].get(r,0.),state[r]['cmd'])
 def actuator(m,r):state[r]['actuator_command']=[m.linear.x,m.angular.z,time.monotonic()]
 def joints(m,r):state[r]['wheel_velocities']={n:v for n,v in zip(m.name,m.velocity) if 'wheel' in n}
 def cell_cb(m,r):
  values=m.data
  with mutex:sources[r]=set(zip(values[::2],values[1::2]));score_stamps[r]=rospy.get_time()
 def bid_cb(m,r):
  b=json.loads(m.data)
  if b['robot']!=int(r[-1]):errors_async.append('native_bid_source_mismatch');return
  rid=int(r[-1]);b['_received_wall']=time.monotonic()
  with mutex:
   bids[rid]=b['bids'];bidwall[rid]=time.monotonic();catalogs[rid]=b
   if last_catalog_stamps.get(rid)!=b.get('stamp'):
    cataloglog.write(json.dumps(b)+'\n');cataloglog.flush();last_catalog_stamps[rid]=b.get('stamp')
 def plan_cb(m,r):
  parsed=json.loads(m.data);state[r]['plan']=parsed
  with mutex:planlog.write(json.dumps(dict(robot=r,stamp=rospy.get_time(),**parsed))+'\n');planlog.flush()
 def scanned_cb(m,r):state[r]['scanned_iteration']=m.current_goal_id if m.is_current_goal_scanned else -1
 def execution_grid_cb(m,r):
  if m.header.frame_id!='world' or m.info.resolution<=0 or len(m.data)!=m.info.width*m.info.height:return
  g=dict(frame=m.header.frame_id,stamp=m.header.stamp.to_sec(),received_wall=time.monotonic(),resolution=m.info.resolution,origin=[m.info.origin.position.x,m.info.origin.position.y],width=m.info.width,height=m.info.height,data=list(m.data));state[r]['grid_sequence']=state[r].get('grid_sequence',0)+1;key='%s:%d'%(r,state[r]['grid_sequence']);g['evidence_id']=key;execution_grids[r]=g
  p=state[r]['pose'];traffic=free_memory[r].update(g,[p.position.x,p.position.y] if p else None)
  traffic['evidence_id']=key;traffic_grids[r]=traffic
  fields=['frame','stamp','resolution','origin','width','height','data']
  recorder.put('grids',robot=r,key=key,raw={k:g[k] for k in fields},traffic={k:traffic[k] for k in fields})
 def feedback(r,meta,reason):
  repair=meta.get('execution_repair',{});raw_goal=repair.get('raw_goal',[meta.get('x',0),meta.get('y',0)]);evidence=[meta.get('evidence_x',raw_goal[0]),meta.get('evidence_y',raw_goal[1])]
  allocator.report_blocked(int(r[-1]),int(meta.get('task',-1)),rospy.get_time(),reason)
  feedback_counts[r]+=1;pubs[r]['feedback'].publish(Float64MultiArray(data=list(raw_goal)+evidence+[rospy.get_time(),2. if reason=='TRAFFIC_WAIT' else 1.]))
  g=execution_grids.get(r)
  if g:dump(out/'recovery_grids'/('%s_%03d.json'%(r,feedback_counts[r])),g)
  event('native_execution_feedback',robot=r,reason=reason,raw_goal=raw_goal,evidence=evidence,count=feedback_counts[r])
 def registered_cb(cloud,r):
  if cloud.header.frame_id.lstrip('/')!='world':errors_async.append('registered_cloud_not_world');return
  if any(state[peer]['pose'] is None for peer in robots):return
  offsets={f.name:f.offset for f in cloud.fields};endian='>' if cloud.is_bigendian else '<'
  dtype=np.dtype(dict(names=['x','y','z'],formats=[endian+'f4']*3,offsets=[offsets[k] for k in ['x','y','z']],itemsize=cloud.point_step))
  points=np.ndarray((cloud.height,cloud.width),dtype=dtype,buffer=cloud.data,strides=(cloud.row_step,cloud.point_step));xyz=np.column_stack([points[k].ravel() for k in ['x','y','z']]);keep=np.ones(len(xyz),dtype=bool)
  for peer in robots:
   if peer==r:continue
   po=state[peer]['pose'];q=po.orientation;yaw=math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))
   k,_=peer_keep(xyz,dict(stamp=rospy.get_time(),position=[po.position.x,po.position.y,po.position.z],yaw=yaw),cloud.header.stamp.to_sec(),max_age=.75);keep &= k
  own=state[r]['pose'];q=own.orientation;own_yaw=math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))
  stamp=cloud.header.stamp.to_sec()
  if -.05<=rospy.get_time()-stamp<=.8:
   layer=static_guard.observe_cloud(int(r[-1])-1,xyz[keep],stamp,(own.position.x,own.position.y,own.position.z,own_yaw));state[r]['collision_cloud_wall']=time.monotonic();state[r]['collision_cloud_stamp']=stamp;recorder.put('collision_cloud',robot=r,**layer)
  records=np.ndarray((cloud.height,cloud.width),dtype=np.dtype('V'+str(cloud.point_step)),buffer=cloud.data,strides=(cloud.row_step,cloud.point_step)).ravel()
  masked=copy.copy(cloud);masked.height=1;masked.width=int(keep.sum());masked.row_step=masked.width*cloud.point_step;masked.data=records[keep].tobytes();pubs[r]['registered'].publish(masked);local_filter_stats[r]['frames']+=1;local_filter_stats[r]['removed']+=int((~keep).sum())
 def cloud_cb(cloud,odom,r):
  stamp=cloud.header.stamp.to_sec();state[r]['cloud_wall']=time.monotonic()
  offsets={f.name:f.offset for f in cloud.fields};endian='>' if cloud.is_bigendian else '<'
  dtype=np.dtype(dict(names=['x','y','z'],formats=[endian+'f4']*3,offsets=[offsets[k] for k in ['x','y','z']],itemsize=cloud.point_step))
  pts=np.ndarray((cloud.height,cloud.width),dtype=dtype,buffer=cloud.data,strides=(cloud.row_step,cloud.point_step));xyz=np.column_stack([pts[k].ravel() for k in ['x','y','z']])
  p=odom.pose.pose.position;q=odom.pose.pose.orientation;world=transform(xyz,[p.x,p.y,p.z],[q.x,q.y,q.z,q.w]);keep=np.ones(len(xyz),dtype=bool)
  for peer in robots:
   if peer==r or state[peer]['pose'] is None:continue
   po=state[peer]['pose'];pq=po.orientation;yaw=math.atan2(2*(pq.w*pq.z+pq.x*pq.y),1-2*(pq.y*pq.y+pq.z*pq.z))
   peerdata=dict(stamp=rospy.get_time(),position=[po.position.x,po.position.y,po.position.z],yaw=yaw)
   k,_=peer_keep(world,peerdata,stamp,max_age=.75);keep &= k
  records=np.ndarray((cloud.height,cloud.width),dtype=np.dtype('V'+str(cloud.point_step)),buffer=cloud.data,strides=(cloud.row_step,cloud.point_step)).ravel()
  masked=copy.copy(cloud);masked.height=1;masked.width=int(keep.sum());masked.row_step=masked.width*cloud.point_step;masked.data=records[keep].tobytes();matched=copy.deepcopy(odom);matched.header.stamp=cloud.header.stamp
  pubs[r]['odom'].publish(matched);pubs[r]['cloud'].publish(masked);mapping_last[r]=stamp;mapping_stats[r]['frames']+=1;mapping_stats[r]['removed']+=int((~keep).sum());result['source_frames'][r]=dict(cloud=cloud.header.frame_id,origin=odom.child_frame_id)
 for r in robots:
  subs.append(rospy.Subscriber('/'+r+'/jackal_velocity_controller/cmd_vel',Twist,lambda m,r=r:actuator(m,r),queue_size=1))
  subs.append(rospy.Subscriber('/'+r+'/joint_states',JointState,lambda m,r=r:joints(m,r),queue_size=1))
  pubs[r]={k:rospy.Publisher('/'+r+'/team/'+k,t,queue_size=4) for k,t in [('cloud',PointCloud2),('odom',Odometry)]};pubs[r]['cmd']=rospy.Publisher('/'+r+'/cmd_vel',Twist,queue_size=1)
  pubs[r]['registered']=rospy.Publisher('/'+r+'/team/registered_point_cloud',PointCloud2,queue_size=1)
  subs.append(rospy.Subscriber('/'+r+'/registered_point_cloud',PointCloud2,lambda m,r=r:registered_cb(m,r),queue_size=1,buff_size=8*1024*1024))
  pauses[r]=rospy.Publisher('/'+r+'/path_execution_node/stop_move',Bool,queue_size=1,latch=True);inits[r]=rospy.Publisher('/'+r+'/explorer_node/explorer_inited',Float64,queue_size=1,latch=True);score_finish[r]=rospy.Publisher('/'+r+'/team_score/finish',Bool,queue_size=1,latch=True)
  pubs[r]['feedback']=rospy.Publisher('/'+r+'/topo_planner_node/execution_feedback',Float64MultiArray,queue_size=5)
  motions[r]=Client('/'+r+'/path_execution_node/vehicle_execute',VehicleExecuteAction);stops[r]=Client('/'+r+'/path_execution_node/vehicle_stop',VehicleExecuteAction);planners[r]=Client('/'+r+'/topo_planner_node/topo_planner',ExplorerPlannerAction)
  for topic,typ,cb in [('base_link/odometry',Odometry,base),('s3/raw_cmd_vel',Twist,raw),('cmd_vel',Twist,command),('team_score/plane_cells',Int32MultiArray,cell_cb),('topo_planner_node/native_catalog',String,bid_cb),('topo_planner_node/native_status',String,plan_cb),('topo_planner_node/topo_planner_msgs',PlannerMsgs,scanned_cb),('topo_planner_node/native_execution_grid',OccupancyGrid,execution_grid_cb)]:subs.append(rospy.Subscriber('/'+r+'/'+topic,typ,lambda m,r=r,cb=cb:cb(m,r),queue_size=1,buff_size=8*1024*1024))
  c=message_filters.Subscriber('/'+r+'/velodyne/velodyne_points',PointCloud2,queue_size=3,buff_size=4*1024*1024);o=message_filters.Subscriber('/'+r+'/sensor_to_world/odometry',Odometry,queue_size=30);sync=message_filters.ApproximateTimeSynchronizer([c,o],30,.03);sync.registerCallback(lambda c,o,r=r:cloud_cb(c,o,r));syncs.append(sync);subs.extend([c,o])
 taskpub=rospy.Publisher('/team/native_ownership',OccupancyGrid,queue_size=1,latch=True)
 sourcepub=rospy.Publisher('/team/region_candidates',PoseArray,queue_size=1,latch=True)
 def command_gate():
  last_trace=0.;last_mode=None;last_traffic_log=0.;last_static=[False]*len(robots);static_since=[None]*len(robots)
  while not done.wait(.04):
   now=time.monotonic();result['gate_heartbeat_wall']=now;static_guard.begin_frame();commands=[];poses=[];pose_stamps=[];allowed=[];safety_live=[];clear=None;info=dict(mode='SINGLE',winner=0)
   for r in robots:
    st=state[r];ok=st['permission'] and now-st['odom_wall']<.65 and now-st['allow_wall']<.65 and now-st['raw_wall']<.65 and not stopping.is_set() and not errors_async
    if active and st['goal'] and st['goal'].get('intent')=='OWNED_REGION':ok=ok and allocator.can_execute(int(r[-1]),st['goal']['tile'],rospy.get_time())
    if active and st['goal'] and st['goal'].get('intent')=='NATIVE_LEADER' and owners.get(st['goal']['tile'])==2:ok=False
    safety_live.append(active and now-st['odom_wall']<.65 and not stopping.is_set() and not errors_async)
    if active and (now-st.get('collision_cloud_wall',0)>.65 or rospy.get_time()-st.get('collision_cloud_stamp',0)>.5):ok=False;safety_live[-1]=False
    allowed.append(ok);cmd=copy.deepcopy(st['raw']) if ok and st['raw'] else Twist()
    cap=2. if active else .6
    if not active and st['pose'] and st['goal']:
     pos=st['pose'].position;d=math.hypot(pos.x-st['goal']['target'][0],pos.y-st['goal']['target'][1]);cap=min(cap,max(.025,.5*(d-.30)))
    cmd.linear.x=max(-cap,min(cap,cmd.linear.x));commands.append(cmd)
    p=st['pose']
    if p:
     q=p.orientation;poses.append((p.position.x,p.position.y,math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))));pose_stamps.append(st.get('odom_stamp'))
   if len(robots)==2 and all(state[r]['physical'] for r in robots):
    shapes=[footprint((state[r]['physical'][0],state[r]['physical'][1],state[r]['yaw'])) for r in robots];clear=polygon_clearance(*shapes);result['min_footprint_clearance_m']=min(result['min_footprint_clearance_m'] if result['min_footprint_clearance_m'] is not None else 1e6,clear)
    if clear<.18:errors_async.append('independent_footprint_safety_stop')
   if len(robots)==2 and len(poses)==2 and not stopping.is_set() and not errors_async:
    grids=[]
    for r in robots:
     g=traffic_grids.get(r);g=dict(g,fresh=safety_live[len(grids)] and now-g['received_wall']<2. and rospy.get_time()-g['stamp']<2.) if g else None;grids.append(g)
    static_grids=[dict(execution_grids[r],fresh=safety_live[i] and now-execution_grids[r]['received_wall']<2. and rospy.get_time()-execution_grids[r]['stamp']<2.) if r in execution_grids else None for i,r in enumerate(robots)]
    goals=[state[r]['goal']['target'] if state[r]['goal'] else None for r in robots] if not active else None
    proposed=[(c.linear.x,c.angular.z) for c in commands];measured=[(state[r].get('measured_v',0),state[r].get('measured_w',0)) for r in robots]
    phase_times={'inputs_wall_s':time.monotonic()-now}
    static_bad=[active and not static_guard.safe(i,poses[i],proposed[i],static_grids[i],measured[i]) for i in range(len(robots))]
    validator=(lambda candidate:all(static_guard.safe(i,poses[i],candidate[i],static_grids[i],measured[i]) for i in range(len(robots)))) if active else None
    static_commands=[static_guard.choose(i,poses[i],proposed[i],static_grids[i],measured[i]) for i in range(len(robots))] if active else proposed
    phase_times['static_wall_s']=time.monotonic()-now
    recovery_override=[False]*len(robots)
    if active:
     for i,r in enumerate(robots):
      intended=state[r]['goal'] is not None or mobility[r].active
      recovering=mobility[r].observe(rospy.get_time(),poses[i],intended,traffic_state[r].get('held',False))
      state[r]['recovery_active']=recovering;recovery_override[i]=recovering and safety_live[i]
      if recovering:static_commands[i]=mobility[r].proposal(rospy.get_time(),i,poses[i],static_guard,static_grids[i],measured[i])
      for row in mobility[r].drain():
       row['recovery_event']=row.pop('kind');event('physical_recovery',robot=r,**row)
      recovery_windows[r]=mobility[r].windows
    phase_times['recovery_wall_s']=time.monotonic()-now
    admitted,info=traffic_controller.select(rospy.get_time(),poses,static_commands,grids=grids,goals=goals,current=measured,admissible=validator)
    phase_times['peer_wall_s']=time.monotonic()-now
    for i,r in enumerate(robots):
     if static_bad[i] and not last_static[i] and static_evidence_count+static_queue.qsize()<20:static_queue.put(dict(stamp=rospy.get_time(),robot=r,pose=poses[i],proposed=proposed[i],admitted=admitted[i],measured=measured[i],grid=static_grids[i],traffic_grid=grids[i],collision_cloud=static_guard.clouds.get(i)[1:2] if i in static_guard.clouds else None,diagnosis=static_guard.last.get(i),goal=state[r]['goal']))
     last_static[i]=static_bad[i]
     waiting=static_bad[i] and sum(abs(v) for v in admitted[i])<1e-5
     if waiting and static_since[i] is None:static_since[i]=rospy.get_time()
     if not waiting:static_since[i]=None
    for i,r in enumerate(robots):
     commands[i].linear.x,commands[i].angular.z=admitted[i];traffic_state[r]=dict(mode=info['mode'],wait_sim_s=info.get('wait_sim_s',0),held=info['mode']!='BOTH' and not static_bad[i] and (abs(admitted[i][0])<1e-5 or info['mode']=='RETREAT'),static_blocked=static_bad[i],static_wait_sim_s=rospy.get_time()-static_since[i] if static_since[i] is not None else 0)
    if info['mode']=='RETREAT' and last_mode!='RETREAT':retreat_queue.put(dict(stamp=rospy.get_time(),poses=poses,commands=admitted,grids=grids,raw_grids={r:execution_grids.get(r) for r in robots},execution_permissions=allowed))
    if info['mode']!=last_mode or now-last_traffic_log>2.:
     event('traffic_admission',commands=admitted,poses=poses,static_blocked=static_bad,execution_permissions=allowed,safety_live=safety_live,active=active,**info);last_mode=info['mode'];last_traffic_log=now
   for i,r in enumerate(robots):
    retreat=safety_live[i] and info.get('mode')=='RETREAT' and commands[i].linear.x<0
    recovering=active and state[r].get('recovery_active',False) and safety_live[i]
    if (not allowed[i] and not retreat and not recovering) or stopping.is_set() or errors_async:commands[i]=Twist()
    try:
     decision_age=time.monotonic()-now
     if active and (decision_age>.15 or not static_guard.safe(i,poses[i],(commands[i].linear.x,commands[i].angular.z),static_grids[i],measured[i])):commands[i]=Twist()
     decision_age=time.monotonic()-now
     if active and decision_age>.15:commands[i]=Twist()
     state[r]['admitted_command']=[commands[i].linear.x,commands[i].angular.z];pubs[r]['cmd'].publish(commands[i])
     if active:
      if i==0:result['gate_cycles']=result.get('gate_cycles',0)+1;result['gate_deadline_misses']=result.get('gate_deadline_misses',0)+(decision_age>.15)
      result['max_gate_decision_age_wall_s']=max(result.get('max_gate_decision_age_wall_s',0),decision_age)
     if active:recorder.put('admission',robot=r,clock=rospy.get_time(),odom_stamp=pose_stamps[i],pose=list(poses[i]),raw=list(proposed[i]),admitted=state[r]['admitted_command'],measured=list(measured[i]),decision_age_wall_s=decision_age,phase_times=phase_times,recovery=mobility[r].mode,raw_grid=static_grids[i].get('evidence_id') if static_grids[i] else None,cloud_sequence=static_guard.cache[i][0][-1] if i in static_guard.cache else None,static_diagnosis=static_guard.last.get(i))
    except Exception:pass
   static_guard.end_frame()
   if not active and now-last_trace>.2:
    last_trace=now;row=dict(wall_s=now-t0,clock=rospy.get_time(),traffic=info,robots={r:dict(physical=state[r]['physical'],pose=[state[r]['pose'].position.x,state[r]['pose'].position.y] if state[r]['pose'] else None,permission=state[r]['permission'],goal=state[r]['goal'],motion_state=motions[r].get_state(),stop_state=stops[r].get_state(),actuator_command=state[r].get('actuator_command'),wheel_velocities=state[r].get('wheel_velocities'),measured_v=state[r].get('measured_v'),measured_w=state[r].get('measured_w')) for r in robots});startup_trace.write(json.dumps(row)+'\n');startup_trace.flush()
 gate_thread=threading.Thread(target=command_gate,daemon=True);gate_thread.start()
 launch('execution');launch('stack');launch('mapping')
 wait(lambda:all(state[r]['pose'] and state[r]['cloud_wall'] and sources[r] for r in robots),100,'mapping streams unavailable')
 wait(lambda:all(motions[r].ready() and stops[r].ready() and planners[r].ready() for r in robots),35,'native action endpoints unavailable')
 mapping_ready=rospy.get_time();wait(lambda:rospy.get_time()-mapping_ready>=5.,35,'five-second initialization mapping')
 for r in robots:
  wheels=[r+'/'+a+'_wheel' for a in ['front_left','front_right','rear_left','rear_right']]
  gains={w:rospy.get_param('/'+r+'/gazebo_ros_control/pid_gains/'+w,{}) for w in wheels};limits={w:rospy.get_param('/'+r+'/joint_limits/'+w,{}) for w in wheels}
  event('wheel_actuation_configuration',robot=r,gains=gains,limits=limits)
 # Same explicit initialization for both arms; no score reset afterwards.
 for r in robots:
  pose=state[r]['pose'];physical=state[r]['physical']
  if math.hypot(pose.position.x-physical[0],pose.position.y-physical[1])>.15:raise RuntimeError('initial_world_pose_mismatch_'+r)
  pauses[r].publish(Bool(False));pose=copy.deepcopy(state[r]['pose']);pts=[]
  endpoint=manifest['initialization_targets'][r]
  for j in range(16):
   target=copy.deepcopy(pose);target.position.x=pose.position.x+(endpoint[0]-pose.position.x)*j/15.;target.position.y=pose.position.y+(endpoint[1]-pose.position.y)*j/15.;target.orientation.x=0.;target.orientation.y=0.;target.orientation.z=0.;target.orientation.w=1.;pts.append(target)
  state[r]['goal']=dict(target=endpoint,tile=None,epoch=0);event('initialization_goal',robot=r,target=endpoint)
  path=PlannerPath(path=pts);g=VehicleExecuteGoal();g.header.frame_id='world';g.header.stamp=rospy.Time.now();g.paths=[path];motions[r].send(g);state[r]['permission']=True
 wait_init=time.monotonic();init_states={};init_stopping=set()
 while len(init_states)<len(robots) or any(stops[r].get_state() in [0,1,6,7] for r in init_stopping):
  guard()
  for r in robots:
   state[r]['allow_wall']=time.monotonic()
   if r not in init_states and motions[r].get_state() not in [0,1,6,7]:
    init_states[r]=motions[r].get_state();state[r]['permission']=False;pauses[r].publish(Bool(True));stops[r].send(VehicleExecuteGoal());init_stopping.add(r);event('initialization_motion_terminal',robot=r,status=init_states[r],physical=state[r]['physical'])
  if time.monotonic()-wait_init>65:raise TimeoutError('initialization_motion')
  time.sleep(.03)
 result['checks']['initialization_actions_successful']=all(init_states.get(r)==3 and stops[r].get_state()==3 for r in robots)
 if not result['checks']['initialization_actions_successful']:raise RuntimeError('initialization_failed')
 settle_origin=rospy.get_time();wait(lambda:rospy.get_time()-settle_origin>=3.,25,'initialization parking settle')
 result['initialization_speed_limit_m_s']=.6;result['initialization_stop_ack']={r:stops[r].get_state()==3 for r in robots}
 for r in robots:state[r]['permission']=False;state[r]['goal']=None;inits[r].publish(Float64(time.time()))
 # Snapshot actual executables and loaded shared objects before exploration.
 runtime_info=[]
 for pid in owned():
  try:
   pr=Path('/proc')/str(pid);exe=(pr/'exe').resolve(strict=True);libs=sorted(set(line.split()[-1] for line in (pr/'maps').read_text().splitlines() if '.so' in line and line.split()[-1].startswith('/')))
   runtime_info.append(dict(pid=pid,exe=str(exe),sha256=sha(exe),libraries={v:sha(v) for v in libs if any(k in v for k in ['topo_planner','ufo','path_execution'])}))
  except OSError:pass
 dump(out/'runtime_fingerprints.json',runtime_info)
 result['checks']['real_native_planner_count']=sum(Path(x['exe']).name=='topo_planner_node' for x in runtime_info)==len(robots)
 result['checks']['native_planners_load_isolated_library']=all(any('/dual_robot_runtime_repair_ws/' in p and 'libtopo_planner.so' in p for p in x['libraries']) for x in runtime_info if Path(x['exe']).name=='topo_planner_node')
 result['checks']['score_observers_load_original_library']=all(any('/catkin_ws/' in p and 'libtopo_planner.so' in p for p in x['libraries']) and not any('/dual_robot_runtime_repair_ws/' in p for p in x['libraries']) for x in runtime_info if Path(x['exe']).name=='team_score')
 if not result['checks']['real_native_planner_count']:raise RuntimeError('native_planner_binary_missing')
 for r in robots:
  physical=state[r]['physical'];pose=state[r]['pose'];error=math.hypot(physical[0]-pose.position.x,physical[1]-pose.position.y);result['checks'][r+'_world_pose_error_under_015']=error<.15
  system=rospy.get_master().getSystemState()[2];publishers=dict(system[0]);subscribers=dict(system[1]);native='/'+r+'/topo_planner_node'
  dump(out/('startup_graph_'+r+'.json'),dict(publishers=publishers,subscribers=subscribers,services=dict(system[2]),registered_filter_stats=local_filter_stats))
  result['checks'][r+'_filtered_registered_unique_publisher']=publishers.get('/'+r+'/team/registered_point_cloud')==['/native_team_supervisor']
  result['checks'][r+'_local_registered_filter_active']=local_filter_stats[r]['frames']>0 and all('/'+r+'/'+name in subscribers.get('/'+r+'/team/registered_point_cloud',[]) for name in ['topo_planner_node','terrainAnalysis','localPlanner'])
  result['checks'][r+'_single_command_publisher']=publishers.get('/'+r+'/cmd_vel')==['/native_team_supervisor']
  result['checks'][r+'_native_own_odometry']=native in subscribers.get('/'+r+'/base_link/odometry',[])
  result['checks'][r+'_native_own_source_mapping']=all(native in subscribers.get('/'+r+'/team/'+t,[]) for t in ['cloud','odom'])
  result['checks'][r+'_native_remote_mapping_matches_config']=all((native in subscribers.get('/'+src+'/team/'+t,[]))==manifest.get('native_shared_map',False) for src in robots if src!=r for t in ['cloud','odom'])
 if not all(result['checks'].values()):raise RuntimeError('runtime_isolation_or_pose_acceptance_failed')
 start_sim=rospy.get_time();start_wall=time.monotonic();active=True;result['initial_poses']={r:[state[r]['pose'].position.x,state[r]['pose'].position.y] for r in robots};event('exploration_start',clock=start_sim)
 def driver(r):
  i=0;last_plan=-1e9;tracker=ProgressTracker();last_traffic_feedback=-1e9;last_static_feedback=-1e9;empty_owned_since=None;recovery_paused=False
  try:
   while not stopping.is_set():
    now=rospy.get_time();state[r]['allow_wall']=time.monotonic()
    if state[r].get('recovery_active',False):
     if not recovery_paused:
      motions[r].cancel();pauses[r].publish(Bool(True));state[r]['permission']=False
      feedback(r,copy.deepcopy(state[r]['plan']),'PHYSICAL_STALL');recovery_paused=True
    elif recovery_paused:recovery_paused=False;state[r]['goal']=None;last_plan=-1e9;tracker=ProgressTracker()
    if state[r]['goal'] and motions[r].get_state()==3:
     event('motion_goal_reached',robot=r,goal=state[r]['goal']);state[r]['goal']=None;state[r]['permission']=False;last_plan=-1e9
    # Original Explorer triggers after0.1 WALL seconds since followThePath,
    # or immediately for its current scanned/reached goal; empty plans retry.
    cadence=1. if state[r]['plan'].get('intent')=='REGION_STANDBY' or (allocator.rescue and allocator.rescue_robot!=int(r[-1])) else manifest['plan_cadence_wall_s']
    if time.monotonic()-last_plan<cadence:time.sleep(.005);continue
    i+=1;planners[r].send(ExplorerPlannerGoal(iteration_id=i));until=time.monotonic()+45
    while not stopping.is_set() and planners[r].get_state() in [0,1,6,7] and time.monotonic()<until:state[r]['allow_wall']=time.monotonic();time.sleep(.005)
    if stopping.is_set():return
    if planners[r].get_state() in [0,1,6,7]:raise TimeoutError(r+'_native_plan_timeout')
    last_plan=time.monotonic()
    native=planners[r].get_result();paths=native.paths if native and planners[r].get_state()==3 else []
    pts=[p for path in paths for p in path.path]
    if not pts:
     result['empty_plan_counts'][r]+=1;until_empty=time.monotonic()+.3
     while state[r]['plan'].get('iteration')!=i and time.monotonic()<until_empty:time.sleep(.005)
     meta=state[r]['plan']
     task=int(meta.get('task',-1))
     if task>=0 and owners.get(task)==int(r[-1]):
      if empty_owned_since is None:empty_owned_since=now
      if now-empty_owned_since>10:allocator.report_blocked(int(r[-1]),task,now,'NO_EXECUTABLE_VIEW');empty_owned_since=now
     else:empty_owned_since=None
     if meta.get('iteration')==i and (meta.get('execution_repair',{}).get('status')=='REJECTED' or meta.get('intent')=='REGION_STANDBY'):
      state[r]['permission']=False;state[r]['goal']=None;motions[r].cancel();pauses[r].publish(Bool(True));event('region_standby' if meta.get('intent')=='REGION_STANDBY' else 'native_repair_rejected',robot=r,meta=meta)
     continue
    empty_owned_since=None
    end=pts[-1].position;meta=copy.deepcopy(state[r]['plan']);until_meta=time.monotonic()+.3
    while time.monotonic()<until_meta and meta.get('iteration')!=i:
     time.sleep(.005);meta=copy.deepcopy(state[r]['plan'])
    if meta.get('iteration')!=i or abs(meta.get('x',1e9)-end.x)>.05 or abs(meta.get('y',1e9)-end.y)>.05:
     event('native_metadata_identity_rejected',robot=r,iteration=i,meta=meta,target=[end.x,end.y]);continue
    if state[r].get('recovery_active',False):continue
    current=state[r]['pose'];gap=math.hypot(pts[0].position.x-current.position.x,pts[0].position.y-current.position.y)
    if gap>2.:
     state[r]['permission']=False;motions[r].cancel();event('native_disconnected_path_paused',robot=r,gap=gap);continue
    points=[(p.position.x,p.position.y) for p in pts];repair=meta.get('execution_repair',{});native_target=repair.get('raw_goal',[end.x,end.y])
    remaining=route_remaining((current.position.x,current.position.y),points);reason=tracker.update(now,native_target,remaining,traffic_hold=traffic_state[r]['held'])
    if traffic_state[r]['held'] and traffic_state[r].get('wait_sim_s',0)>8 and now-last_traffic_feedback>8:reason='TRAFFIC_WAIT';last_traffic_feedback=now
    if traffic_state[r].get('static_wait_sim_s',0)>4 and now-last_static_feedback>8:reason='STATIC_OBSTACLE';last_static_feedback=now
    if reason:
     state[r]['permission']=False;state[r]['goal']=None;motions[r].cancel();pauses[r].publish(Bool(True));feedback(r,meta,reason);last_plan=-1e9;continue
    if repair.get('status')=='APPROACH':
     key=(r,round(native_target[0],1),round(native_target[1],1))
     if key not in repair_snapshots:
      repair_snapshots.add(key);g=execution_grids.get(r)
      if g:dump(out/'recovery_grids'/('%s_approach_%03d.json'%(r,len(repair_snapshots))),g)
      event('native_safe_approach',robot=r,raw_goal=native_target,approach=[end.x,end.y],remaining_m=remaining)
    intent=meta['intent'];task=meta['task']
    if intent=='NATIVE_LEADER' and (owners.get(task)==2 or meta.get('owner')==2):
     state[r]['permission']=False;state[r]['goal']=None;motions[r].cancel();pauses[r].publish(Bool(True))
     event('leader_yield_to_lower_cost_bid',robot=r,task=task);continue
    if (intent=='OWNED_REGION' and (owners.get(task)!=int(r[-1]) or not allocator.can_execute(int(r[-1]),task,now))) or (intent=='NATIVE_RESCUE' and (not allocator.rescue or allocator.rescue_robot!=int(r[-1]))):
     state[r]['permission']=False;state[r]['goal']=None;motions[r].cancel();pauses[r].publish(Bool(True));event('region_permission_rejected',robot=r,task=task,intent=intent);continue
    # Preserve original segment boundaries, headings and heights. Only the
    # native planner may construct these paths; coordinator never issues one.
    goal=VehicleExecuteGoal();goal.header.frame_id='world';goal.header.stamp=rospy.Time.now();goal.paths=copy.deepcopy(paths);last_plan=time.monotonic();motions[r].send(goal);pauses[r].publish(Bool(False));state[r]['permission']=True
    prefix=[];length=0.
    for j,pt in enumerate(points):
     if j:length+=math.dist(points[j-1],pt)
     if not prefix or math.dist(prefix[-1],pt)>=.8:prefix.append(pt)
     if length>=20:break
    state[r]['goal']=dict(route_prefix=prefix,remaining_m=remaining,target=[end.x,end.y],tile=task,epoch=epoch,intent=intent,iteration=i,mode=meta['mode'],native_target=native_target,execution_repair=repair.get('status'));result['native_plan_counts'][r]+=1
    result.setdefault('intent_counts',{}).setdefault(r,{});result['intent_counts'][r][intent]=result['intent_counts'][r].get(intent,0)+1
  except Exception as exc:errors_async.append(str(exc));event('driver_error',robot=r,error=str(exc))
 for r in robots:threading.Thread(target=driver,args=(r,),daemon=True).start()
 last_metric=0;last_gain_sim=start_sim;last_gain_area=score_sets(sources)['area_m2']
 while True:
  guard();flush_retreat_evidence();flush_static_evidence();now=rospy.get_time();wall=time.monotonic()
  if wall-last_assign>.4:
   with mutex:catalog_snapshot=copy.deepcopy(catalogs)
   new=allocator.step(catalog_snapshot,now,{int(r[-1]):[state[r]['pose'].position.x,state[r]['pose'].position.y] for r in robots},{int(r[-1]):result['distance_m'][r] for r in robots},{int(r[-1]):state[r]['goal'] for r in robots})
   rescue=allocator.rescue
   if new!=owners or rescue!=last_rescue or allocator.rescue_robot!=last_rescue_robot:
    owners=new;last_rescue=rescue;last_rescue_robot=allocator.rescue_robot;epoch+=1
    assignment_log.write(json.dumps(dict(stamp=now,epoch=epoch,owners=owners,rescue=rescue,rescue_robot=allocator.rescue_robot))+'\n');assignment_log.flush()
   for row in allocator.drain_events():regionlog.write(json.dumps(row)+'\n')
   regionlog.flush()
   grid=OccupancyGrid();grid.header.frame_id='world';grid.header.stamp=rospy.Time.now();grid.info.map_load_time=rospy.Time(epoch,0 if verified_native else 2);grid.info.resolution=TILE;grid.info.width=WIDTH;grid.info.height=HEIGHT;grid.info.origin.position.x=OX;grid.info.origin.position.y=OY;grid.info.origin.orientation.w=1.;grid.data=[owners.get(t,0 if verified_native else 1) for t in range(WIDTH*HEIGHT)];taskpub.publish(grid)
   shared=PoseArray();shared.header.frame_id='world';shared.header.stamp=rospy.Time.now()
   for x,y in allocator.source_points():
    p=Pose();p.position.x=x;p.position.y=y;p.orientation.w=1.;shared.poses.append(p)
   sourcepub.publish(shared);last_assign=wall
   for r in robots:
    goal=state[r]['goal']
    if verified_native and goal and goal['intent']=='OWNED_NATIVE_WORK' and owners.get(goal['tile'])!=int(r[-1]):
     goal['intent']='NATIVE_FALLBACK';event('ownership_changed_native_fallback',robot=r,tile=goal['tile'])
    if goal and ((goal['intent']=='OWNED_REGION' and owners.get(goal['tile'])!=int(r[-1])) or (goal['intent']=='NATIVE_RESCUE' and (not rescue or allocator.rescue_robot!=int(r[-1])))):
     state[r]['permission']=False;state[r]['goal']=None;motions[r].cancel();pauses[r].publish(Bool(True));event('region_ownership_released',robot=r,tile=goal['tile'],intent=goal['intent'])
  with mutex:score=score_sets(sources)
  if score['area_m2']>last_gain_area+1.:last_gain_area=score['area_m2'];last_gain_sim=now
  if wall-last_metric>1.:
   last_metric=wall;row=dict(sim_s=now-start_sim,wall_s=wall-start_wall,runtime_wall_s=wall-t0,gate_diagnostics={k:result.get(k) for k in ['gate_cycles','gate_deadline_misses','max_gate_decision_age_wall_s']},**score,robots={r:dict(x=state[r]['pose'].position.x,y=state[r]['pose'].position.y,cmd=state[r]['cmd'],admitted_command=state[r].get('admitted_command'),measured_v=state[r].get('measured_v'),permission=state[r]['permission'],plans=result['native_plan_counts'][r],empty=result['empty_plan_counts'][r],goal=state[r]['goal'],distance_m=result['distance_m'][r],traffic=traffic_state[r]) for r in robots});metrics.write(json.dumps(row)+'\n');metrics.flush();dump(out/'status.json',row)
  if score['area_m2']>=7400.5:
   result['T95_sim_s']=now-start_sim;result['T95_wall_s']=wall-start_wall;result['threshold_crossing_score']=score;result['finish_reason']='coverage_threshold';break
  if any(wall-state[r]['cloud_wall']>15 or wall-state[r]['odom_wall']>10 for r in robots):raise RuntimeError('sensor_stream_stalled')
  if now-start_sim>15 and any(r not in execution_grids or wall-execution_grids[r]['received_wall']>5 or now-execution_grids[r]['stamp']>3 for r in robots):raise RuntimeError('native_execution_grid_unavailable_or_stalled')
  if now-start_sim>2250:result['finish_reason']='sim_time_limit';break
  if now-last_gain_sim>120:
   event('coverage_stagnation_notice_native_backtracking_allowed',stagnation_sim_s=now-last_gain_sim,area_m2=score['area_m2']);last_gain_sim=now
  time.sleep(.03)
except Exception as exc:
 result['finish_reason']=str(exc);result['errors'].append(traceback.format_exc());event('exception',error=str(exc))
finally:
 active=False;stopping.set();end_sim=rospy.get_time() if rospy and rospy.core.is_initialized() else None
 result['exploration_sim_s']=end_sim-start_sim if start_sim is not None else None;result['exploration_wall_s']=time.monotonic()-start_wall if start_wall is not None else None
 try:
  if manifest.get('post_run_stack_exit_stop_probe'):
   for name,child in children:
    if name=='stack':
     already_dead=child.poll() is not None
     if not already_dead:os.killpg(child.pid,signal.SIGINT)
     until=time.monotonic()+5
     while child.poll() is None and time.monotonic()<until:time.sleep(.05)
     result['stack_exit_stop_probe']=dict(stack_already_exited=already_dead,stack_exit_code=child.poll(),execution_launch_still_running=next(c.poll() is None for n,c in children if n=='execution'))
     event('stack_exit_stop_probe',**result['stack_exit_stop_probe'])
  for r in robots:
   state[r]['permission']=False;motions[r].cancel();planners[r].cancel();pauses[r].publish(Bool(True));stops[r].send(VehicleExecuteGoal());score_finish[r].publish(Bool(True))
  until=min(t0+2345,time.monotonic()+12)
  while time.monotonic()<until and any(stops[r].get_state() in [0,1,6,7] for r in robots):time.sleep(.05)
  result['stop_ack']={r:stops[r].get_state()==3 for r in robots};time.sleep(1.)
  park_refs={r:list(state[r]['physical']) for r in robots if state[r]['physical']};park_started=time.monotonic();result['max_parked_command']={r:0. for r in robots}
  until=min(t0+2355,time.monotonic()+3)
  while time.monotonic()<until:
   for r in park_refs:
    p=state[r]['physical'];d=math.hypot(p[0]-park_refs[r][0],p[1]-park_refs[r][1]);result['parking_drift_m'][r]=max(result['parking_drift_m'].get(r,0.),d)
   time.sleep(.05)
 except Exception as exc:result['errors'].append('stop:'+str(exc))
 for r,g in execution_grids.items():dump(out/('final_execution_grid_'+r+'.json'),g)
 result['final_actuation']={r:dict(actuator_command=state[r].get('actuator_command'),wheel_velocities=state[r].get('wheel_velocities'),measured_v=state[r].get('measured_v'),measured_w=state[r].get('measured_w')) for r in robots}
 flush_retreat_evidence();flush_static_evidence();result['static_admission_stats']=static_guard.stats;result['bounded_static_recovery_windows']=recovery_windows;result['static_evidence_windows']=static_evidence_count;result['retreat_evidence_windows']=retreat_evidence_count;result['local_peer_filter_stats']=local_filter_stats;result['traffic_free_memory_stats']={r:m.stats for r,m in free_memory.items()};
 for r,g in traffic_grids.items():dump(out/('final_traffic_grid_'+r+'.json'),g)
 result['region_allocator']=allocator.snapshot();result['execution_feedback_counts']=feedback_counts;result['safe_approach_tasks']=len(repair_snapshots)
 result.update(score_sets(sources));result['mapping_stats']=mapping_stats;result['ownership_epochs']=epoch;result['contacts']=contact_monitor.result() if contact_monitor else None
 result['final_poses']={r:dict(physical=state[r]['physical'],goal=state[r]['goal']) for r in robots}
 with (out/'union_plane_cells.csv').open('w') as f:
  f.write('ix,iy\n');f.writelines('%d,%d\n'%k for k in sorted(set().union(*sources.values())))
 result['checks']['independent_native_score_csvs_match']={}
 for r in robots:
  path=out/r/'score/known_plane_cells.csv'
  result['checks']['independent_native_score_csvs_match'][r]=path.exists() and {(int(row['ix']),int(row['iy'])) for row in csv.DictReader(path.open())}==sources[r]
 dump(out/'result.json',result)
 for name,c in reversed(children):
  if c.poll() is None:
   try:os.killpg(c.pid,signal.SIGINT)
   except ProcessLookupError:pass
 until=min(t0+2385,time.monotonic()+7)
 while owned() and time.monotonic()<until:time.sleep(.1)
 if owned():kill_owned(signal.SIGTERM);time.sleep(.5)
 if owned():kill_owned(signal.SIGKILL)
 done.set()
 if gate_thread:gate_thread.join(.5)
 result['safety_recorder']=recorder.close();result['checks']['event_writer_drained']=eventwriter.flush();result['checks']['safety_recorder_drained']=result['safety_recorder']['finished'] and result['safety_recorder']['error'] is None;result['physical_recovery_stats']={r:dict(windows=m.windows,successes=m.successes,failures=m.failures) for r,m in mobility.items()};result['collision_cloud_sequences']={r:static_guard.cloud_seq.get(i,0) for i,r in enumerate(robots)}
 result['runtime_wall_s']=time.monotonic()-t0;result['remaining_owned_pids']=owned();result['post_cleanup_runtime']=runtime();result['checks']['runtime_idle']=not result['post_cleanup_runtime']['processes'] and not any(result['post_cleanup_runtime']['ports_in_use'].values());result['checks']['within_2400_wall']=result['runtime_wall_s']<=2400
 dump(out/'result.json',result);l=json.loads(LIMITS.read_text());l['attempts'][-1].update(state='complete',finish_reason=result['finish_reason'],runtime_wall_s=result['runtime_wall_s'],T95_sim_s=result['T95_sim_s'],area_m2=result['area_m2']);l['new_attempts_blocked']=len(l['attempts'])>=4;dump(LIMITS,l);lock_state('idle',False);done.set()
 if gate_thread:gate_thread.join(.3)
 event('complete',reason=result['finish_reason'],area_m2=result['area_m2'],T95_sim_s=result['T95_sim_s'],wall_s_total=result['runtime_wall_s']);eventwriter.close();events.close();metrics.close();assignment_log.close();planlog.close();startup_trace.close();cataloglog.close();regionlog.close()
