import json,py_compile,subprocess,xml.etree.ElementTree as E
from common_a import *
assert_idle();checks=[]
def check(name,ok,**e):
    checks.append(dict(name=name,passed=bool(ok),**e));assert ok,(name,e)
for p in CODE.rglob('*.py'):py_compile.compile(str(p),doraise=True)
tests=json.loads((DELIVERY/'offline_checks.json').read_text());check('offline_repairs_passed',tests['passed'] and tests['tests']>=14)
for i in range(1,5):
    out=ROOT/'benchmarks/results'/('dual_stgp_20261029_s3_acceptance_%02d'%(i+6));m=json.loads((out/'manifest.json').read_text());f=out/'frozen'
    check(str(i)+'_frozen_hashes',all(sha(out/p)==h for p,h in m['frozen_sha256'].items()))
    stack=E.parse(f/'stack.launch');mapping=E.parse(f/'mapping.launch')
    for r in ['robot_1','robot_2']:
        group=stack.find('group[@ns="'+r+'"]')
        check(str(i)+r+'_execution_tolerance',group.find('node[@pkg="path_execution"]/param[@name="reach_dist_thres"]').get('value')=='.5')
        check(str(i)+r+'_own_planner_sandbox',str(out/r/'sandbox/stgp_planner') in group.find('node[@name="topo_planner_node"]/env[@name="ROS_PACKAGE_PATH"]').get('value'))
        mg=mapping.find('group[@ns="'+r+'"]');fine=mg.find('node[@name="s3a_planning"]');coarse=mg.find('node[@name="s2_native"]')
        check(str(i)+r+'_separate_fine_coarse',fine.find('param[@name="UFOMap/resolution"]').get('value')=='.1' and coarse.find('param[@name="planning_xy"]').get('value')=='false')
        check(str(i)+r+'_boot_identity',all(n.find('param[@name="boot"]').get('value')==out.name for n in mg.findall('node')))
    binaries=json.loads((f/'executables.json').read_text())
    for name,info in binaries.items():check(str(i)+'_'+name+'_hash',sha(Path(info['path']))==info['sha256'])
resolved=subprocess.check_output(['rospack','find','path_execution'],text=True).strip()
check('isolated_execution_package',resolved=='/opt/stgplanner/dual_robot_s3_acceptance_ws/src/path_execution',resolved=resolved)
check('s3a_package_found',subprocess.check_output(['rospack','find','team_s3_acceptance'],text=True).strip()==str(CODE))
b=verify_baseline();check('all_previous_results_preserved',b['all_preserved'],checked_S3=b['S3_files_checked'])
dump(DELIVERY/'offline_preflight.json',dict(passed=True,checks=checks,new_Gazebo_trials=0,preservation=b,baseline_head=primary_git('rev-parse','HEAD')))
l=json.loads(LIMITS.read_text());assert not l['attempts'];l.update(offline_preflight_passed=True,offline_preflight_sha256=sha(DELIVERY/'offline_preflight.json'));dump(LIMITS,l)
lock=json.loads(LOCK.read_text());lock.update(state='s3a_ready',note='Offline repairs/build/config checks passed; four explicit finite S3 supplemental trials ready.');dump(LOCK,lock)
print(json.dumps(dict(passed=True,checks=len(checks),new_Gazebo_trials=0)))
