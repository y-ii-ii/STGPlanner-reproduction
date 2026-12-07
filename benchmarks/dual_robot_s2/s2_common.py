import importlib.util,json,os,time
from pathlib import Path
CODE=Path(__file__).resolve().parent
ROOT=Path('/mnt/d/STGPlanner');BASE=ROOT/'catkin_ws/src/STGPlanner'
DELIVERY=ROOT/'codex/outputs/dual_robot_s2_20261029';WORK=ROOT/'codex/work/dual_robot_s2_20261029'
OWNER='01a18661-03d1-7722-b65f-e6257e8ab382';LOCK=ROOT/'codex/SIMULATION_LOCK.json';LIMITS=ROOT/'codex/DUAL_ROBOT_S2_LIMITS_20261029.json';OVERLAY=Path('/opt/stgplanner/dual_robot_s1_ws')
prior=CODE.parent/'dual_robot_s1_acceptance';__import__('sys').path.insert(0,str(prior))
import acceptance_common as old
dump=old.dump;sha=old.sha;primary_git=old.primary_git
def runtime():
    result=old.runtime();seen={p['pid'] for p in result['processes']}
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit() or int(proc.name) in seen:continue
        try:
            args=[a.decode(errors='replace') for a in (proc/'cmdline').read_bytes().split(b'\0') if a]
            if {Path(a).name for a in args}&{'s2_native_map','benchmark_coverage','team_s2.py'}:result['processes'].append({'pid':int(proc.name),'args':args})
        except OSError:pass
    return result
def assert_idle():
    actual=runtime();assert not actual['processes'] and not any(actual['ports_in_use'].values()),actual
    lock=json.loads(LOCK.read_text());assert not lock.get('runtime_active'),lock
    assert lock.get('state') in ['idle','preparing','s2_ready','s2_between_trials','s2_complete'],lock
    if lock.get('state')!='idle':assert lock['owner_thread']==OWNER
    return actual
def verify_baseline():
    result=old.verify_baseline();manifest=json.loads((DELIVERY/'preservation_before.json').read_text())
    changed=[p for p,h in manifest['files'].items() if not Path(p).is_file() or sha(Path(p))!=h]
    result['all_preserved']=result['all_preserved'] and not changed;result['changed_files']+=changed;result['all_S1_files_checked']=len(manifest['files']);return result
def bootstrap():
    actual=assert_idle();assert not LIMITS.exists(),'Never reset ledger'
    assert json.loads((DELIVERY/'offline_checks.json').read_text())['passed']
    paths=[]
    for folder in sorted((ROOT/'benchmarks/results').glob('dual_stgp_20261029_s1*')):
        paths.extend(p for p in folder.rglob('*') if p.is_file())
    for folder in [ROOT/'codex/outputs/dual_robot_s1_20261029',ROOT/'codex/outputs/dual_robot_s1_acceptance_20261029']:
        paths.extend(p for p in folder.rglob('*') if p.is_file())
    paths.extend((ROOT/'codex/outputs').glob('Jackal双机器人S1*.*'))
    paths.extend([ROOT/'codex'/n for n in ['GBP2_EXPERIMENT_LIMITS.json','DUAL_ROBOT_S1_LIMITS.json','DUAL_ROBOT_S1_ACCEPTANCE_LIMITS_20261029.json']])
    paths.append(Path('/opt/stgplanner/benchmarks/bin/benchmark_coverage'))
    dump(DELIVERY/'preservation_before.json',{'files':{str(p):sha(p) for p in sorted(set(paths))}})
    baseline=verify_baseline();assert baseline['all_preserved'],baseline
    dump(DELIVERY/'lock_before.json',json.loads(LOCK.read_text()))
    dump(LIMITS,dict(scope='S2 mapping, known-pose stitching, coverage union only',owner_thread=OWNER,
        user_authorization='按报告进入S2，先完成离线合成检查，再验证双机建图、地图拼接和覆盖并集计分。最多新增4次试验，每次不超过240秒，保留原单机基线和全部S1结果，完成后汇报，暂不进入S3。',
        max_attempts=4,max_sim_seconds=240,max_wall_seconds_including_startup=240,attempts=[],new_attempts_blocked=False,next_stage_authorized=False,
        case_order=['dual_static_overlap','live_snapshot_idempotence','known_yaw90_stitch','controlled_motion_peer_mask']))
    lock=json.loads(LOCK.read_text());lock.update(owner_thread=OWNER,state='preparing',phase='dual_robot_S2',runtime_active=False,s2_authority=str(LIMITS),max_s2_attempts=4,used_s2_attempts=0,s2_next_stage_authorized=False)
    lock.setdefault('limits_by_scope',{})['dual_robot_S2']={'max':4,'used':0,'blocked':False,'next_stage_authorized':False};dump(LOCK,lock)
    dump(DELIVERY/'bootstrap.json',dict(runtime=actual,baseline=baseline,new_simulations_started=0));print(json.dumps(dict(baseline_preserved=True,prior_files=len(set(paths)),authorized_attempts=4)))
if __name__=='__main__':
    import sys
    if sys.argv[1]=='bootstrap':bootstrap()
    elif sys.argv[1]=='idle':print(json.dumps(assert_idle()))
    else:print(json.dumps(verify_baseline()))
