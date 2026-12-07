import sys,json,os,time
from pathlib import Path
CODE=Path(__file__).resolve().parent;ROOT=Path('/mnt/d/STGPlanner');BASE=ROOT/'catkin_ws/src/STGPlanner'
WORK=ROOT/'codex/work/dual_robot_s3_acceptance_20261029';DELIVERY=ROOT/'codex/outputs/dual_robot_s3_acceptance_20261029'
OWNER='01a18661-03d1-7722-b65f-e6257e8ab382';LOCK=ROOT/'codex/SIMULATION_LOCK.json';LIMITS=ROOT/'codex/DUAL_ROBOT_S3_ACCEPTANCE_LIMITS_20261029.json'
S3=CODE.parent/'dual_robot_s3';sys.path.insert(0,str(S3));import common as old
dump=old.dump;sha=old.sha;primary_git=old.primary_git
def runtime():
    result=old.runtime();seen={p['pid'] for p in result['processes']}
    for p in Path('/proc').iterdir():
        if not p.name.isdigit() or int(p.name) in seen:continue
        try:
            args=[a.decode(errors='replace') for a in (p/'cmdline').read_bytes().split(b'\0') if a]
            if {Path(a).name for a in args}&{'s3a_native_map','mapping_a.py','safety_gate_a.py'}:result['processes'].append(dict(pid=int(p.name),args=args))
        except OSError:pass
    return result
def assert_idle():
    r=runtime();assert not r['processes'] and not any(r['ports_in_use'].values()),r
    l=json.loads(LOCK.read_text());assert not l.get('runtime_active'),l
    assert l['state'] in ['idle','preparing','s3a_ready','s3a_between_trials','s3a_complete'],l
    if l['state']!='idle':assert l['owner_thread']==OWNER
    return r
def verify_baseline():
    b=old.verify_baseline();m=json.loads((DELIVERY/'preservation_before.json').read_text());changed=[p for p,h in m['files'].items() if not Path(p).is_file() or sha(Path(p))!=h]
    b['all_preserved']=b['all_preserved'] and not changed;b['changed_files']+=changed;b['S3_files_checked']=len(m['files']);return b
def bootstrap():
    idle=assert_idle();assert not LIMITS.exists(),'Never reset acceptance ledger'
    paths=[]
    for folder in list((ROOT/'benchmarks/results').glob('dual_stgp_20261029_s3_*'))+[ROOT/'codex/outputs/dual_robot_s3_20261029',S3]:
        paths += [p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in str(p)]
    paths+=list((ROOT/'codex/outputs').glob('Jackal双机器人S3任务*.*'))+[ROOT/'codex/DUAL_ROBOT_S3_LIMITS_20261029.json']
    dump(DELIVERY/'preservation_before.json',dict(files={str(p):sha(p) for p in sorted(set(paths))}));b=verify_baseline();assert b['all_preserved'],b
    dump(DELIVERY/'lock_before.json',json.loads(LOCK.read_text()))
    dump(LIMITS,dict(scope='S3 supplemental acceptance only',owner_thread=OWNER,user_authorization='先补齐S3剩余验收，先离线定位并修复窄道地图断连和执行停滞，再使用修复配置新增最多4次试验：静态分区2次、互换起点交接1次、窄道通行1次，每次不超过600秒。保留原单机基线及全部S1、S2、S3结果，完成后汇报，暂不进入S4。',max_attempts=4,max_sim_seconds=600,max_wall_seconds_including_startup=600,attempts=[],new_attempts_blocked=False,next_stage_authorized=False,offline_preflight_passed=False,case_order=['static_nominal','static_swapped','swapped_active_handoff','narrow_passage']))
    l=json.loads(LOCK.read_text());l.update(owner_thread=OWNER,state='preparing',runtime_active=False,phase='dual_robot_S3_supplemental',s3_acceptance_authority=str(LIMITS),max_s3_acceptance_attempts=4,used_s3_acceptance_attempts=0,s3_acceptance_next_stage_authorized=False,note='New explicit four-attempt S3 supplemental authorization; all old ledgers unchanged.')
    l['limits_by_scope']['dual_robot_S3_acceptance']=dict(max=4,used=0,blocked=False,next_stage_authorized=False);dump(LOCK,l)
    dump(DELIVERY/'bootstrap.json',dict(runtime=idle,preservation=b,new_simulations_started=0));print(json.dumps(dict(S3_files_preserved=len(set(paths)),baseline_preserved=True,max_attempts=4)))
if __name__=='__main__':
    if sys.argv[1]=='bootstrap':bootstrap()
    elif sys.argv[1]=='idle':print(json.dumps(assert_idle()))
    else:print(json.dumps(verify_baseline()))
