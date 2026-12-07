import sys,json,hashlib,os,subprocess
from pathlib import Path
ROOT=Path('/mnt/d/STGPlanner');CODE=Path(__file__).resolve().parent
WORK=ROOT/'codex/work/dual_robot_runtime_repair_20261104';DELIVERY=ROOT/'codex/outputs/dual_robot_runtime_repair_20261104'
OWNER='01a18661-03d1-7722-b65f-e6257e8ab382';LOCK=ROOT/'codex/SIMULATION_LOCK.json';LIMITS=ROOT/'codex/DUAL_ROBOT_RUNTIME_REPAIR_LIMITS_20261104.json'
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
 sys.path.insert(0,str(CODE.parent/'dual_robot_region_followup'));import followup_common as prior
 b=prior.preserved();sys.path.insert(0,str(CODE));m=json.loads((DELIVERY/'preservation_before.json').read_text());changed=[p for p,h in m['files'].items() if not Path(p).is_file() or sha(p)!=h]
 b['all_preserved'] &= not changed;b['changed_files']+=changed;b['region_followup_scope_files_checked']=len(m['files']);return b

def reference_checks(out=None):
 import xml.etree.ElementTree as E
 ref=json.loads((REF/'manifest.json').read_text());old=CODE.parent/'dual_robot_scene4_validation';checks={'single04_reference95':json.loads((REF/'result.json').read_text())['T95_sim_s']==805.116,'progress_unchanged_from_verified_dual':sha(CODE/'progress.py')==sha(old/'progress.py'),'traffic_geometry_braking_unchanged_explicit_margin_extension':(CODE/'traffic.py').read_text().replace('current=None,admissible=None','current=None').replace('  def predicted(proposal,limits=None):\n   if admissible is not None and not admissible(proposal):return -1.\n   return ','  def predicted(proposal,limits=None):return ').replace('def __init__(self,margin=.24):self.margin=margin;','def __init__(self):').replace('margin=self.margin;','margin=.24;').replace('gap>=min(margin,.24) and grids','gap>=margin and grids')==(old/'traffic.py').read_text(),'scorer_binary_unchanged':sha(CODE/'bin/team_score')==ref['executables']['score']['sha256']}
 if out is not None:
  out=Path(out);cur=json.loads((out/'manifest.json').read_text());checks['same_world_speed_score']=all(cur[k]==ref[k] for k in ['world_sha256','speed_m_s','score_resolution_m','range_m','denominator_m2','threshold_m2']);checks['robot1_model_controller_planner_yaml_unchanged']=all(sha(out/'frozen'/p)==sha(REF/'frozen'/p) for p in ['robot_1.urdf','robot_1_controllers.yaml','robot_1_planner.yaml'])
  a=__import__('launch_layout').merged_stack(out).find('group[@ns="robot_1"]');b=E.parse(REF/'frozen/stack.launch').getroot().find('group[@ns="robot_1"]')
  def params(g,n):return {p.get('name'):p.get('value') for p in g.find('node[@name="'+n+'"]').findall('param')}
  checks['terrain_and_local_execution_params_unchanged']=all(params(a,n)==params(b,n) for n in ['terrainAnalysis','path_execution_node','localPlanner','pathFollower'])
 return checks


def first_retest_checks():
 import ast
 old=CODE.parent/'dual_robot_region_opt';checks={}
 checks['native_cpp_sources_identical_to_latest']=all(sha(p)==sha(old/'overlay_src/planner'/p.relative_to(CODE/'overlay_src/planner')) for p in (CODE/'overlay_src/planner').rglob('*') if p.is_file())
 for name in ['core.py','traffic.py','progress.py','region_allocator.py','free_memory.py','contacts.py']:
  checks[name+'_identical']=sha(CODE/name)==sha(old/name)
 def function(path,name):
  tree=ast.parse(path.read_text());return ast.dump(next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==name),include_attributes=False)
 for name in ['driver','command_gate','cloud_cb','registered_cb','execution_grid_cb','feedback','guard']:
  checks[name+'_navigation_body_identical']=function(CODE/'run.py',name)==function(old/'run.py',name)
 dump(DELIVERY/'first_retest_configuration_contract.json',dict(checks=checks,all_passed=all(checks.values()),library_rebuild=False))
 return checks
