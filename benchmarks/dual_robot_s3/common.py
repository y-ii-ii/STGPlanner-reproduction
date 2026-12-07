import sys,json,os,time,subprocess
from pathlib import Path
CODE=Path(__file__).resolve().parent;ROOT=Path('/mnt/d/STGPlanner');BASE=ROOT/'catkin_ws/src/STGPlanner'
WORK=ROOT/'codex/work/dual_robot_s3_20261029';DELIVERY=ROOT/'codex/outputs/dual_robot_s3_20261029'
OWNER='01a18661-03d1-7722-b65f-e6257e8ab382';LOCK=ROOT/'codex/SIMULATION_LOCK.json';LIMITS=ROOT/'codex/DUAL_ROBOT_S3_LIMITS_20261029.json'
S2=CODE.parent/'dual_robot_s2';sys.path.insert(0,str(S2));import s2_common as prior
dump=prior.dump;sha=prior.sha;primary_git=prior.primary_git
def runtime():
    result=prior.runtime();seen={p['pid'] for p in result['processes']}
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit() or int(proc.name) in seen:continue
        try:
            args=[a.decode(errors='replace') for a in (proc/'cmdline').read_bytes().split(b'\0') if a]
            if {Path(a).name for a in args}&{'s3_safety_gate.py','mapping_s3.py'}:result['processes'].append({'pid':int(proc.name),'args':args})
        except OSError:pass
    return result
def assert_idle():
    actual=runtime();assert not actual['processes'] and not any(actual['ports_in_use'].values()),actual
    lock=json.loads(LOCK.read_text());assert not lock.get('runtime_active'),lock
    assert lock.get('state') in ['idle','preparing','s3_ready','s3_between_trials','s3_complete'],lock
    if lock.get('state')!='idle':assert lock['owner_thread']==OWNER
    return actual
def verify_baseline():
    result=prior.verify_baseline();m=json.loads((DELIVERY/'preservation_before.json').read_text());changed=[p for p,h in m['files'].items() if not Path(p).is_file() or sha(Path(p))!=h]
    result['all_preserved']=result['all_preserved'] and not changed;result['changed_files']+=changed;result['S2_files_checked']=len(m['files']);return result
def bootstrap():
    actual=assert_idle();assert not LIMITS.exists(),'Never reset a ledger';assert json.loads((DELIVERY/'offline_checks.json').read_text())['passed']
    paths=[]
    for folder in list((ROOT/'benchmarks/results').glob('dual_stgp_20261029_s2_*'))+[ROOT/'codex/outputs/dual_robot_s2_20261029',S2]:
        paths += [p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in str(p)]
    paths+=list((ROOT/'codex/outputs').glob('Jackal双机器人S2*.*'))+[ROOT/'codex/DUAL_ROBOT_S2_LIMITS_20261029.json',Path('/opt/stgplanner/dual_robot_s2/bin/s2_native_map')]
    dump(DELIVERY/'preservation_before.json',{'files':{str(p):sha(p) for p in sorted(set(paths))}})
    baseline=verify_baseline();assert baseline['all_preserved'],baseline;dump(DELIVERY/'lock_before.json',json.loads(LOCK.read_text()))
    dump(LIMITS,dict(scope='S3 two-branch task allocation, path execution and safe yielding only',owner_thread=OWNER,user_authorization='按报告进入S3，先在简单双分支场景验证双机器人任务分配、路径执行和安全避让。最多新增6次试验，每次不超过600秒，保留原单机基线及全部S1、S2结果，完成后汇报，暂不进入S4。',max_attempts=6,max_sim_seconds=600,max_wall_seconds_including_startup=600,attempts=[],new_attempts_blocked=False,next_stage_authorized=False,case_order=['static_nominal','static_swapped','p0_nominal','p0_swapped_handoff','directed_encounter','narrow_passage_token']))
    lock=json.loads(LOCK.read_text());lock.update(owner_thread=OWNER,state='preparing',runtime_active=False,phase='dual_robot_S3',s3_authority=str(LIMITS),max_s3_attempts=6,used_s3_attempts=0,s3_next_stage_authorized=False)
    lock.setdefault('limits_by_scope',{})['dual_robot_S3']={'max':6,'used':0,'blocked':False,'next_stage_authorized':False};dump(LOCK,lock)
    dump(DELIVERY/'bootstrap.json',dict(runtime=actual,preservation=baseline,new_simulations_started=0));print(json.dumps(dict(prior_S2_files=len(set(paths)),baseline_preserved=True,max_attempts=6)))
if __name__=='__main__':
    if sys.argv[1]=='bootstrap':bootstrap()
    elif sys.argv[1]=='idle':print(json.dumps(assert_idle()))
    else:print(json.dumps(verify_baseline()))
