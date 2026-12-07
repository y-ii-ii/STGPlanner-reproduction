import json,subprocess,py_compile,xml.etree.ElementTree as E
from common4 import *
assert_idle();checks=[]
def check(name,ok,**v):checks.append(dict(name=name,passed=bool(ok),**v));assert ok,(name,v)
for p in CODE.rglob('*.py'):py_compile.compile(str(p),doraise=True)
tests=json.loads((DELIVERY/'offline_checks.json').read_text());check('18_protocol_local_agent_large_flow_and_monitor_checks',tests['passed'] and tests['tests']==18)
check('core_matches_passed_S3',sha(CODE/'core4.py')==sha(PRIOR/'core_a.py'))
check('gate_matches_passed_S3',sha(CODE/'scripts/safety_gate4.py')==sha(PRIOR/'scripts/safety_gate_a.py'))
mapper=(CODE/'scripts/mapping4.py').read_text();check('mapping_peer_pose_only_from_shaped_endpoint',"root+'/s4/peer_state',String,self.peer_cb" in mapper and "root+'/base_link/odometry',Odometry,self.peer_cb" not in mapper)
runtime_source=(CODE/'runtime4.py').read_text();check('allocator_pose_only_from_delivered_status',"poses={r:net.coordinator_status[r]['pose']" in runtime_source and "ctx['state']" not in runtime_source)
check('bounded_body_return_filter_age',"stamp,max_age=.75" in mapper)
check('bridge_input_is_not_planner_input',"team.native_map(r,parsed)" in (CODE/'run4.py').read_text() and ":latest_maps[r]=parsed" not in (CODE/'run4.py').read_text())
check('bounded_log_flush',"self.now-self.last_log_flush>=1." in (CODE/'team4.py').read_text())
for i in range(1,5):
    out=ROOT/'benchmarks/results'/('dual_stgp_20261029_s4_%02d'%i);m=json.loads((out/'manifest.json').read_text());f=out/'frozen';check(str(i)+'_frozen_hashes',all(sha(out/p)==h for p,h in m['frozen_sha256'].items()))
    check(str(i)+'_same_world_geometry',sha(f/'two_branch.world')==sha(ROOT/'benchmarks/results/dual_stgp_20261029_s3_acceptance_07/frozen/two_branch.world'))
    for name,info in json.loads((f/'executables.json').read_text()).items():check(str(i)+'_'+name,sha(Path(info['path']))==info['sha256'])
    t=E.parse(f/'mapping.launch')
    for r in ['robot_1','robot_2']:
        g=t.find('group[@ns="'+r+'"]');check(str(i)+r+'_boot_identity',all(n.find('param[@name="boot"]').get('value')==out.name for n in g.findall('node')))
    check(str(i)+'_C1_parameters',m['communication']['bytes_per_second']==(10000000 if i==1 else 125000) and m['communication']['loss_probability']==(0 if i==1 else .05))
    if i>=3:check(str(i)+'_bounded_chunk_window',m['communication']['map_chunk_tile_m']==2. and m['communication']['chunk_request_window']==8 and m['communication']['chunk_retry_wall_s']==1.6)
check('S4_package_found',subprocess.check_output(['rospack','find','team_communication_s4'],text=True).strip()==str(CODE))
b=verify_baseline();check('all_old_evidence_preserved',b['all_preserved'])
dump(DELIVERY/'offline_preflight.json',dict(passed=True,checks=checks,new_simulations_started=0,preservation=b))
l=json.loads(LIMITS.read_text());assert len(l['attempts'])<4 and all(a['state']=='complete' for a in l['attempts']);l.update(offline_preflight_passed=True,offline_preflight_sha256=sha(DELIVERY/'offline_preflight.json'));dump(LIMITS,l)
lock=json.loads(LOCK.read_text());lock.update(state='s4_ready',note='S4 offline protocol/local-agent and four frozen configurations passed; 0/4 simulations.');dump(LOCK,lock)
print(json.dumps(dict(passed=True,checks=len(checks),new_simulations_started=0)))
