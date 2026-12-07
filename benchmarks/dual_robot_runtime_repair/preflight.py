import json,subprocess,sys,shutil,xml.etree.ElementTree as E
from runtime_common import *
def run(index,arm,full_preservation=False):
 idle();out=ROOT/'benchmarks/results'/('runtime_repair_scene4_20261104_%02d_%s'%(index,arm));m=json.loads((out/'manifest.json').read_text());l=json.loads(LIMITS.read_text());assert not any(a['index']==index for a in l['attempts'])
 checks={};tests=subprocess.run(['bash',str(CODE/'offline.sh')],capture_output=True,text=True,timeout=60);(out/'offline_tests.log').write_text(tests.stdout+tests.stderr);checks['native_and_python_contracts']=tests.returncode==0
 for f in ['simulation','execution','stack','mapping']:
  for flag in ['--nodes','--dump-params']:
   c=subprocess.run(['roslaunch',flag,str(out/'frozen'/(f+'.launch'))],capture_output=True,text=True,timeout=60);checks[f+flag]=c.returncode==0
   (out/'frozen'/(f+flag+'.txt')).write_text(c.stdout+'\n'+c.stderr)
 checks['world_identical_to_original_scene4']=m['world_sha256']==sha(ROOT/'catkin_ws/src/STGPlanner/stgp_planner/exploration_manager/worlds/Scene4.world')==sha(out/'frozen/Scene4.world')
 checks['no_sensor_throttle_and_original_paths']=m['native_sensor_throttle_s']==0 and m['native_paths_preserved'] and m['plan_cadence_sim_s'] is None and m['plan_cadence_wall_s']==(.1 if m.get('coordination_policy')=='verified_old_dual02_native_preference' else .25) and m['standby_cadence_wall_s']==1.
 import roslib.packages
 resolved={p:roslib.packages.find_node(p,t) for p,t in [('planner','topo_planner_node'),('path_execution','path_execution_node'),('local_planner','localPlanner')]}
 checks['resolved_restored_native_planner']=any('/dual_robot_runtime_repair_ws/' in v for v in resolved['planner'])
 checks['resolved_original_path_executor']=all('/catkin_ws/' in v and '/dual_robot_s3_acceptance_ws/' not in v for v in resolved['path_execution']) and bool(resolved['path_execution'])
 checks['resolved_S1_frame_fixed_local_planner']=any('/dual_robot_s1_ws/' in v for v in resolved['local_planner'])
 from preflight_geometry import check as check_geometry
 geometry=check_geometry(out/'frozen/Scene4.world',m['starts'],m['initialization_targets'],['robot_'+str(i+1) for i in range(m['robot_count'])]);dump(out/'initialization_geometry.json',geometry);checks['offline_initialization_geometry']=geometry['passed']
 from launch_layout import merged_stack
 stack=merged_stack(out)
 for g in stack.findall('group'):
  r=g.get('ns');n=g.find('node[@name="topo_planner_node"]');remaps={p.get('from'):p.get('to') for p in n.findall('remap')}
  checks[r+'_observed_execution_map_connected']=remaps.get('terrain_point_cloud')=='/'+r+'/terrain_map' and remaps.get('voxelized_local_point_cloud')=='/'+r+'/team/registered_point_cloud' and n.find('param[@name="execution_repair/cmu_terrain_input"]').get('value')=='true'
  checks[r+'_registered_peer_filter_consumers']=all(any(x.get('to')=='/'+r+'/team/registered_point_cloud' for x in g.find('node[@name="'+name+'"]').findall('remap')) for name in ['terrainAnalysis','localPlanner','pathFollower'])
  checks[r+'_original_registered_publisher_retained']=any(x.get('to')=='/'+r+'/registered_point_cloud' for x in g.find('node[@name="registered_cloud_to_world"]').findall('remap'))
  import yaml
  checks[r+'_bottom_controller_speed2']=float(yaml.safe_load((out/'frozen'/(r+'_controllers.yaml')).read_text())['jackal_velocity_controller']['linear']['x']['max_velocity'])==2.
  cfg=yaml.safe_load((out/'frozen'/(r+'_controllers.yaml')).read_text())
  checks[r+'_original_wheel_actuation_restored']='gazebo_ros_control' not in cfg and 'joint_limits' not in cfg
  checks[r+'_regions_enabled']=g.find('node[@name="topo_planner_node"]').find('param[@name="team/regions_enabled"]').get('value')==('true' if m.get('region_guidance_enabled') else 'false')
  checks[r+'_own_odometry']=remaps['odometry']=='/'+r+'/base_link/odometry';checks[r+'_own_source_map']=remaps['point_cloud']=='/'+r+'/team/cloud';checks[r+'_remote_source_map']=remaps.get('remote_point_cloud')=='/robot_'+('2' if r=='robot_1' else '1')+'/team/cloud' if m.get('native_shared_map') else 'remote_point_cloud' not in remaps
  for name in ['localPlanner','pathFollower']:
   n=g.find('node[@name="'+name+'"]');checks[r+'_'+name+'_speed2']=all(float(n.find('param[@name="'+p+'"]').get('value'))==2. for p in ['maxSpeed','autonomySpeed'])
  n=g.find('node[@name="localPlanner"]');checks[r+'_rotation_and_physical_scale_guard']=n.find('param[@name="checkRotObstacle"]').get('value')=='true' and float(n.find('param[@name="minPathScale"]').get('value'))>=1.
 # The isolated deployed source must match every delivered source file.
 ws=Path('/opt/stgplanner/dual_robot_runtime_repair_ws/src/planner');changes=[]
 for p in (CODE/'overlay_src/planner').rglob('*'):
  if p.is_file() and (not (ws/p.relative_to(CODE/'overlay_src/planner')).is_file() or sha(p)!=sha(ws/p.relative_to(CODE/'overlay_src/planner'))):changes.append(str(p))
 checks['compiled_source_tree_matches_delivery']=not changes
 if full_preservation:
  b=preserved();dump(DELIVERY/'preservation_preflight.json',b);checks['all_old_results_and_baseline_preserved']=b['all_preserved']
 checks.update(reference_checks(out))

 from hashlib import sha256
 native_text=(CODE/'overlay_src/planner/src/perception/global_topo_manager.cpp').read_text();begin=native_text.index('void GlobalTopoManager::updateNodesRecursion(');end=native_text.index('{',begin)+1;depth=1
 while depth:depth+=(native_text[end]=='{')-(native_text[end]=='}');end+=1
 uaf=json.loads((DELIVERY/'topology_uaf_regression.json').read_text());bounds=json.loads((DELIVERY/'path_matrix_regression.json').read_text())
 checks['offline_actual_topology_uaf_fixed']=uaf['before']['use_after_free'] and uaf['after']['exit_code']==0 and uaf['after']['function_sha256']==sha256(native_text[begin:end].encode()).hexdigest()
 checks['offline_actual_path_bounds_fixed']=bounds['before']['sanitizer_error'] and bounds['after']['exit_code']==0 and bounds['after']['empty_path_exit_code']==0
 checks['stop_endpoints_independent_of_planning_launch']=all(g.find('node[@name="path_execution_node"]') is None for g in E.parse(out/'frozen/stack.launch').getroot().findall('group')) and all(g.find('node[@name="path_execution_node"]') is not None for g in E.parse(out/'frozen/execution.launch').getroot().findall('group'))
 checks['score_node_resolves_new_package']=bool(roslib.packages.find_node('team_runtime_repair','team_score'))
 checks['finite_ledger_unchanged']=l['max_attempts']==4 and not l['single_regression_first'] and l['single_control'].startswith('frozen successful single04') and l['max_sim_seconds_including_startup']==2400 and l['max_wall_seconds_including_startup']==2400 and not l['next_stage_authorized']
 receipt=json.loads((DELIVERY/'native_build_receipt.json').read_text()) if (DELIVERY/'native_build_receipt.json').exists() else None
 headers=json.loads((DELIVERY/'native_header_snapshot.json').read_text());checks['identical_local_header_snapshot']=receipt is not None and receipt.get('header_snapshot_sha256')==sha(DELIVERY/'native_header_snapshot.json') and all(sha(p)==v['sha256'] and sha(v['source'])==v['sha256'] for p,v in headers['files'].items())
 checks['final_native_build_succeeded']=receipt is not None and all(sha(p)==h for p,h in receipt['binary_sha256'].items()) and all(sha(CODE/'overlay_src/planner'/p)==h for p,h in receipt['source_sha256'].items())
 check=dict(checks=checks,all_passed=all(checks.values()),source_differences=changes,resolved_executables=resolved,runtime=idle(),new_simulations_started_by_preflight=0)
 dump(out/'offline_preflight.json',check);assert check['all_passed'],check
 # Finalize only the unattempted manifest; retain its earlier preparation copy.
 backup=out/'manifest_before_preflight.json'
 if not backup.exists():shutil.copy2(out/'manifest.json',backup)
 m['executables']={k:dict(path=v['path'],sha256=sha(v['path'])) for k,v in m['executables'].items()}
 m['implementation_sha256']={str(p.relative_to(CODE)):sha(p) for p in CODE.rglob('*') if p.is_file() and '__pycache__' not in str(p) and 'bin/' not in str(p.relative_to(CODE))}
 m['frozen_sha256']={str(p.relative_to(out)):sha(p) for p in (out/'frozen').iterdir() if p.is_file()};m['offline_preflight_sha256']=sha(out/'offline_preflight.json');dump(out/'manifest.json',m)
 l['offline_preflight_passed']=True;l['last_preflight_path']=str(out/'offline_preflight.json');dump(LIMITS,l);print(json.dumps(check),flush=True)
if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2],len(sys.argv)>3 and sys.argv[3]=='full')
