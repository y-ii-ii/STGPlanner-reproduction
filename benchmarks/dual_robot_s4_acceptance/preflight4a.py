import json,subprocess,py_compile,xml.etree.ElementTree as E
from common4a import *
assert_idle();checks=[]
def check(n,ok,**v):checks.append(dict(name=n,passed=bool(ok),**v));assert ok,(n,v)
for p in CODE.rglob('*.py'):py_compile.compile(str(p),doraise=True)
check('18_offline_checks',json.loads((DELIVERY/'offline_checks.json').read_text())['passed'] and json.loads((DELIVERY/'offline_checks.json').read_text())['tests']==18)
ref=ROOT/'benchmarks/results/dual_stgp_20261029_s4_04/implementation';files=['core4.py','transport4.py','team4.py','runtime4.py','flow_fixture4.py','scripts/mapping4.py','scripts/safety_gate4.py']
for p in files:check('unchanged_passed_algorithm_'+p,sha(CODE/p)==sha(ref/p))
import team4,transport4,runtime4,core4
for module in [team4,transport4,runtime4,core4]:check('isolated_module_'+module.__name__,Path(module.__file__).parent==CODE,path=module.__file__)
for i in range(1,3):
    out=ROOT/'benchmarks/results'/('dual_stgp_20261029_s4_acceptance_%02d'%(i+4));m=json.loads((out/'manifest.json').read_text());f=out/'frozen';profile=m['communication']
    check(str(i)+'_frozen_hashes',all(sha(out/p)==h for p,h in m['frozen_sha256'].items()))
    check(str(i)+'_same_world',sha(f/'two_branch.world')==sha(ROOT/'benchmarks/results/dual_stgp_20261029_s4_04/frozen/two_branch.world'))
    check(str(i)+'_C0_C1_parameters',profile['bytes_per_second']==(10000000 if i==1 else 125000) and profile['one_way_latency_s']==(0 if i==1 else .1) and profile['loss_probability']==(0 if i==1 else .05) and profile['seed']==4100+i and profile['range_m'] is None and profile['blackout_wall_s']==0)
    check(str(i)+'_fixed_repaired_flow',profile['map_chunk_tile_m']==2. and profile['chunk_request_window']==8 and profile['chunk_retry_wall_s']==1.6)
    for name,info in json.loads((f/'executables.json').read_text()).items():check(str(i)+'_'+name,sha(Path(info['path']))==info['sha256'])
    tree=E.parse(f/'mapping.launch')
    for r in ['robot_1','robot_2']:
        g=tree.find('group[@ns="'+r+'"]');check(str(i)+r+'_new_boot',all(n.find('param[@name="boot"]').get('value')==out.name for n in g.findall('node')))
check('new_ROS_package',subprocess.check_output(['rospack','find','team_communication_s4_acceptance'],text=True).strip()==str(CODE))
b=verify_baseline();check('all_previous_results_preserved',b['all_preserved'])
dump(DELIVERY/'offline_preflight.json',dict(passed=True,checks=checks,algorithm_files=files,preservation=b,new_simulations_started=0))
l=json.loads(LIMITS.read_text());assert not l['attempts'];l.update(offline_preflight_passed=True,offline_preflight_sha256=sha(DELIVERY/'offline_preflight.json'));dump(LIMITS,l)
lock=json.loads(LOCK.read_text());lock.update(state='s4a_ready',note='Two C0/C1 supplemental configurations and unchanged passed algorithm verified; 0/2 new trials.');dump(LOCK,lock)
print(json.dumps(dict(passed=True,checks=len(checks),new_simulations_started=0)))
