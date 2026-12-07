import sys,json,hashlib,os,subprocess
from pathlib import Path
ROOT=Path('/mnt/d/STGPlanner');CODE=Path(__file__).resolve().parent
WORK=ROOT/'codex/work/dual_robot_stg_restore_20261030';DELIVERY=ROOT/'codex/outputs/dual_robot_stg_restore_20261030'
OWNER='01a18661-03d1-7722-b65f-e6257e8ab382';LOCK=ROOT/'codex/SIMULATION_LOCK.json';LIMITS=ROOT/'codex/DUAL_ROBOT_STG_RESTORE_LIMITS_20261030.json'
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
def preserved():
 sys.path.insert(0,str(CODE.parent/'dual_robot_native_scene4'));import common_native as prior
 b=prior.preserved();sys.path.insert(0,str(CODE));m=json.loads((DELIVERY/'preservation_before.json').read_text());changed=[p for p,h in m['files'].items() if not Path(p).is_file() or sha(p)!=h]
 b['all_preserved'] &= not changed;b['changed_files']+=changed;b['last_native_scope_files_checked']=len(m['files']);return b
