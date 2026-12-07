import sys,json,hashlib,os,subprocess
from pathlib import Path
ROOT=Path('/mnt/d/STGPlanner');CODE=Path(__file__).resolve().parent
WORK=ROOT/'codex/work/dual_robot_scene4_validation_20261102';DELIVERY=ROOT/'codex/outputs/dual_robot_scene4_validation_20261102'
OWNER='01a18661-03d1-7722-b65f-e6257e8ab382';LOCK=ROOT/'codex/SIMULATION_LOCK.json';LIMITS=ROOT/'codex/DUAL_ROBOT_SCENE4_VALIDATION_LIMITS_20261102.json'
def dump(p,v):p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2,ensure_ascii=False))
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def runtime():
 # Reuse the existing /proc+port audit without executing its old launch paths.
 sys.path.insert(0,str(CODE.parent/'dual_robot_s4_acceptance'));import common4a
 sys.path.remove(str(CODE.parent/'dual_robot_s4_acceptance'));sys.path.insert(0,str(CODE))
 return common4a.runtime()
def idle():
 r=runtime();l=json.loads(LOCK.read_text());assert not r['processes'] and not any(r['ports_in_use'].values()),r
 assert not l.get('runtime_active') and l['owner_thread']==OWNER,l
 return r
REF=ROOT/'benchmarks/results/exec_stg_scene4_20261102_04_single'
def preserved():
 sys.path.insert(0,str(CODE.parent/'dual_robot_exec_repair'));import repair_common as prior
 b=prior.preserved();sys.path.insert(0,str(CODE));m=json.loads((DELIVERY/'preservation_before.json').read_text());changed=[p for p,h in m['files'].items() if not Path(p).is_file() or sha(p)!=h]
 b['all_preserved'] &= not changed;b['changed_files']+=changed;b['last_execution_repair_files_checked']=len(m['files']);return b

def reference_checks(out=None):
 import xml.etree.ElementTree as E
 ref=json.loads((REF/'manifest.json').read_text());rr=json.loads((REF/'result.json').read_text());checks={'single04_reached95':rr['T95_sim_s']==805.116,'native_binaries_identical_to_single04':all(sha(v['path'])==v['sha256'] for v in ref['executables'].values()),'algorithm_modules_identical_to_single04':all(sha(CODE/p)==ref['implementation_sha256'][p] for p in ['core.py','progress.py'])}
 expected=(REF/'implementation/traffic.py').read_text().replace('# Conservative8m/s2 and10rad/s2 are below the configured20/25 limits.','# Team-only admission reserve: 2m/s2 and2rad/s2; the prior8/10 assumptions were optimistic against recorded stopping.').replace('**2/16.','**2/4.').replace('**2/20.','**2/4.')
 checks['traffic_diff_is_only_documented_dual_braking_reserve']=(CODE/'traffic.py').read_text()==expected
 def normalize(s,new):
  if new:s=s.replace('validation_common','repair_common').replace('dual_validate_scene4_20261102_%02d_%s','exec_stg_scene4_20261102_%02d_%s').replace('VALIDATION_ATTEMPT_MUTEX','EXEC_REPAIR_ATTEMPT_MUTEX').replace("['dual_robot_scene4_validation']","['dual_robot_exec_repair']").replace("phase='dual_robot_scene4_validation'","phase='dual_robot_exec_repair'")
  begin=s.index('with (ROOT/');end=s.index('t0=time.monotonic();token=')
  return s[:begin]+s[end:]
 checks['all_control_and_scoring_code_matches_single04']=normalize((CODE/'run.py').read_text(),True)==normalize((REF/'implementation/run.py').read_text(),False)
 if out is not None:
  out=Path(out);cur=json.loads((out/'manifest.json').read_text());checks['same_world_speed_score']=all(cur[k]==ref[k] for k in ['world_sha256','speed_m_s','score_resolution_m','range_m','denominator_m2','threshold_m2'])
  checks['robot1_physical_map_controller_config_matches_single04']=all(sha(out/'frozen'/p)==sha(REF/'frozen'/p) for p in ['robot_1.urdf','robot_1_controllers.yaml','robot_1_planner.yaml'])
  a=E.parse(out/'frozen/stack.launch').getroot().find('group[@ns="robot_1"]');b=E.parse(REF/'frozen/stack.launch').getroot().find('group[@ns="robot_1"]')
  def params(g,n):return {p.get('name'):p.get('value') for p in g.find('node[@name="'+n+'"]').findall('param')}
  checks['robot1_terrain_path_and_local_control_params_match_single04']=all(params(a,n)==params(b,n) for n in ['terrainAnalysis','path_execution_node','localPlanner','pathFollower'])
 return checks
