import os,shutil,json,subprocess,xml.etree.ElementTree as E
from wall_common import *
from launch_layout import split_execution
REF=ROOT/'benchmarks/results/dual_stgp_20261029_s4_acceptance_05'
def param(node,name,value):
 p=node.find('param[@name="'+name+'"]')
 if p is None:p=E.SubElement(node,'param',name=name)
 p.set('value',str(value).lower() if isinstance(value,bool) else str(value));p.attrib.pop('type',None)
def sandbox(folder):
 (folder/'diagnostics/exploration_data').mkdir(parents=True);(folder/'diagnostics/vis2').mkdir()
 (folder/'ros_home').mkdir();p=folder/'sandbox/stgp_planner/planner';p.mkdir(parents=True)
 shutil.copy2(REF/'robot_1/sandbox/stgp_planner/planner/package.xml',p/'package.xml');(folder/'sandbox/files').symlink_to(folder/'diagnostics',target_is_directory=True)
 return str(p.parent)+':'+os.environ['ROS_PACKAGE_PATH']
def prepare(index,arm,coordination='verified_native'):
 assert coordination in ['regions','verified_native'];verified_native=coordination=='verified_native'
 idle();out=ROOT/'benchmarks/results'/('wall_recovery_scene4_20261105_%02d_%s'%(index,arm));out.mkdir(exist_ok=False);f=out/'frozen';f.mkdir()
 count=1 if arm=='single' else 2;robots=['robot_'+str(i+1) for i in range(count)]
 for r in robots:
  for suffix in ['.urdf','_controllers.yaml']:shutil.copy2(REF/'frozen'/(r+suffix),f/(r+suffix))
  import yaml
  controller=f/(r+'_controllers.yaml');c=yaml.safe_load(controller.read_text());c['jackal_velocity_controller']['linear']['x']['max_velocity']=2.
  controller.write_text(yaml.safe_dump(c))
 world=ROOT/'catkin_ws/src/STGPlanner/stgp_planner/exploration_manager/worlds/Scene4.world';shutil.copy2(world,f/'Scene4.world')
 # Byte-identical Scene4 world, including saved clock; all elapsed times are relative.
 sim=E.fromstring((REF/'frozen/simulation.launch').read_text().replace(str(REF),str(out)))
 sim.find('include/arg[@name="world_name"]').set('value',str(f/'Scene4.world'))
 starts={'robot_1':(0.,0.,0.),'robot_2':(-1.8,0.,0.)}
 for g in list(sim.findall('group')):
  r=g.get('ns')
  if r not in robots:sim.remove(g);continue
  x,y,yaw=starts[r];g.find('node[@name="spawn"]').set('args','-urdf -model '+r+' -param robot_description -x %s -y %s -z .2 -Y %s'%(x,y,yaw))
 stack=E.fromstring((REF/'frozen/stack.launch').read_text().replace(str(REF),str(out)))
 for n in list(stack.findall('node')):stack.remove(n) # command gate lives in owned supervisor
 for g in list(stack.findall('group')):
  r=g.get('ns')
  if r not in robots:stack.remove(g);continue
  x,y,yaw=starts[r];g.find('node[@name="map_to_world"]').set('args','%s %s .456 %s 0 0 world %s/map 10'%(x,y,yaw,r))
  for n in g.findall('node'):
   if n.get('name')=='topo_planner_node':
    for v in list(n):n.remove(v)
    E.SubElement(n,'rosparam',command='load',file=str(f/(r+'_planner.yaml')))
    for a,b in [('odometry','/'+r+'/base_link/odometry'),('/odometry','/'+r+'/base_link/odometry'),('/base_odometry','/'+r+'/base_link/odometry'),('/explorer_inited','/'+r+'/explorer_node/explorer_inited'),('point_cloud','/'+r+'/team/cloud'),('sensor_odometry','/'+r+'/team/odom')]:E.SubElement(n,'remap',{'from':a,'to':b})
    for a,b in [('explorer_inited','/'+r+'/explorer_node/explorer_inited'),('base_odometry','/'+r+'/base_link/odometry'),('terrain_map','/'+r+'/traversability_analysis_node/terrain_map')]:E.SubElement(n,'remap',{'from':a,'to':b})
    if count==2:
     for a,b in [('remote_point_cloud','/robot_'+('2' if r=='robot_1' else '1')+'/team/cloud'),('remote_sensor_odometry','/robot_'+('2' if r=='robot_1' else '1')+'/team/odom')]:E.SubElement(n,'remap',{'from':a,'to':b})
    param(n,'execution_repair/enabled',True)
    param(n,'execution_repair/cmu_terrain_input',True)
    for a,b in [('terrain_point_cloud','/'+r+'/terrain_map'),('voxelized_local_point_cloud','/'+r+'/registered_point_cloud')]:E.SubElement(n,'remap',{'from':a,'to':b})
    param(n,'team/regions_enabled',count==2 and not verified_native);param(n,'team/shared_sensor_mapping',count==2);param(n,'team/remote_map_period_s',.2)
    param(n,'team/enabled',count==2);param(n,'team/robot_id',int(r[-1]));param(n,'team/robot_count',count)
    E.SubElement(n,'env',name='ROS_PACKAGE_PATH',value=sandbox(out/r/'planner'));E.SubElement(n,'env',name='ROS_HOME',value=str(out/r/'planner/ros_home'))
   if n.get('name')=='path_execution_node':param(n,'reach_dist_thres',.35)
   if n.get('name') in ['localPlanner','pathFollower']:
    param(n,'maxSpeed',2.);param(n,'autonomySpeed',2.)
   if n.get('name')=='localPlanner':
    param(n,'vehicleLength',.7);param(n,'vehicleWidth',.6)
    param(n,'checkRotObstacle',True);param(n,'minPathScale',1.)
  for n in g.findall('node'):
   if n.get('name') in ['topo_planner_node','terrainAnalysis','localPlanner','pathFollower']:
    for remap in n.findall('remap'):
     if remap.get('to')=='/'+r+'/registered_point_cloud':remap.set('to','/'+r+'/team/registered_point_cloud')
  config=ROOT/'catkin_ws/src/STGPlanner/stgp_planner/planner/resource/topo_planner_Scene4.yaml'
  import yaml
  cfg=yaml.safe_load(config.read_text());cfg['robot_base_frame_id']=r+'/base_link';cfg['UFOMap']['robot_base_frame_id']=r+'/base_link';cfg['UFOMap']['pub_rate']=0
  (f/(r+'_planner.yaml')).write_text(yaml.safe_dump(cfg))
 execution=split_execution(stack)
 mapping=E.Element('launch')
 for r in robots:
  folder=out/r/'score';folder.mkdir(parents=True);g=E.SubElement(mapping,'group',ns=r)
  n=E.SubElement(g,'node',pkg='team_wall_recovery',type='team_score',name='team_score',output='log',required='true')
  E.SubElement(n,'rosparam',command='load',file=str(f/(r+'_planner.yaml')));param(n,'output_directory',str(folder))
  for a,b in [('point_cloud','/'+r+'/team/cloud'),('sensor_odometry','/'+r+'/team/odom')]:E.SubElement(n,'remap',{'from':a,'to':b})
  E.SubElement(n,'env',name='ROS_PACKAGE_PATH',value=sandbox(folder/'private'));E.SubElement(n,'env',name='ROS_HOME',value=str(folder/'private/ros_home'))
  # Explicit old ABI and original scorer mapping implementation.
  E.SubElement(n,'env',name='LD_LIBRARY_PATH',value='/opt/stgplanner/catkin_ws/devel/lib:/opt/ros/noetic/lib')
 for name,t in [('simulation',sim),('execution',execution),('stack',stack),('mapping',mapping)]:
  p=f/(name+'.launch');p.write_text(E.tostring(t,encoding='unicode'))
  for flag in ['--nodes','--dump-params']:
   c=subprocess.run(['roslaunch',flag,str(p)],capture_output=True,text=True,timeout=60);(f/(name+flag+'.txt')).write_text(c.stdout+'\n'+c.stderr);assert c.returncode==0,c.stderr
 bins={'planner':'/opt/stgplanner/dual_robot_runtime_repair_ws/devel/lib/planner/topo_planner_node','planner_library':'/opt/stgplanner/dual_robot_runtime_repair_ws/devel/lib/libtopo_planner.so','score':str(CODE/'bin/team_score'),'score_library':'/opt/stgplanner/catkin_ws/devel/lib/libtopo_planner.so','controller':'/opt/stgplanner/catkin_ws/devel/lib/path_execution/path_execution_node'}
 manifest=dict(index=index,arm=arm,robot_count=count,starts=starts,speed_m_s=2.,score_resolution_m=.4,range_m=12.,denominator_m2=7790.,threshold_m2=7400.5,world_sha256=sha(world),world_clock_origin_s=15228.482,communication='perfect native branch catalog and ownership plus source-separated native map synchronization; independent source score union',plan_cadence_sim_s=None,plan_cadence_wall_s=.25,standby_cadence_wall_s=1.,plan_trigger="reached or0.25wall active region;1wall standby",max_wall_s=2400,max_sim_s=2400,implementation_sha256={str(p.relative_to(CODE)):sha(p) for p in CODE.rglob('*') if p.is_file() and '__pycache__' not in str(p) and 'bin/' not in str(p.relative_to(CODE))},executables={k:dict(path=v,sha256=sha(v)) for k,v in bins.items()},frozen_sha256={str(p.relative_to(out)):sha(p) for p in f.iterdir() if p.is_file()})
 manifest['region_guidance_enabled']=count==2 and not verified_native;manifest['coordination_policy']='verified_old_dual02_native_preference' if verified_native else 'native_leader_complementary_native_ufo_backfill_reachable_bids_quorum_completion';manifest['plan_cadence_wall_s']=.1 if verified_native else .25;manifest['execution_repair_enabled']=True;manifest['traffic_policy']='oriented_footprint_admission_priority_yield_observed_grid_retreat';manifest['native_shared_map']=count==2;manifest['remote_map_period_s']=.2;manifest['initialization_targets']={'robot_1':[3.5,0.],'robot_2':[1.2,0.]};manifest['native_sensor_throttle_s']=0.;manifest['native_paths_preserved']=True;manifest['controller_speed_limit_m_s']=2.;manifest['initialization_speed_limit_m_s']=.6
 manifest['independent_execution_launch']=True;manifest['post_run_stack_exit_stop_probe']=index==1;manifest['plan_trigger']='reached or0.1wall native preference with explicit fallback' if verified_native else 'reached or0.25wall active region;1wall standby';manifest['local_peer_cloud_filter']=True;manifest['retreat_observed_free_memory_s']=300.;manifest['retreat_memory_micro_resolution_m']=.1
 manifest['wall_recovery_policy']='physical stationarity8sim -> brake0.6 -> bounded8sim escape,0.55m displacement; same static/peer admission; real native feedback';manifest['static_map_input']='raw own execution grid, separate from traffic free-history';manifest['collision_layer']='own peer-filtered registered points .075m XY, base_z+0.08..0.65m,15sim memory';manifest['safety_inputs_archive']='safety_inputs.jsonl.gz';manifest['native_library_reused_unchanged']=True
 manifest['wheel_velocity_feedback']='original inherited actuation; trial03 feedback experiment withdrawn after worse drift'
 manifest['initialization_deceleration']='min(0.6,max(0.025,0.5*(distance_to_initialization_target-0.30)))'
 dump(out/'manifest.json',manifest);print(out)
if __name__=='__main__':prepare(int(sys.argv[1]),sys.argv[2],sys.argv[3] if len(sys.argv)>3 else 'verified_native')
