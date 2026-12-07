import sys,json,time,datetime
from pathlib import Path
CODE=Path(__file__).resolve().parent;ROOT=Path('/mnt/d/STGPlanner');BASE=ROOT/'catkin_ws/src/STGPlanner'
WORK=ROOT/'codex/work/dual_robot_s4_acceptance_20261029';DELIVERY=ROOT/'codex/outputs/dual_robot_s4_acceptance_20261029'
OWNER='01a18661-03d1-7722-b65f-e6257e8ab382';LOCK=ROOT/'codex/SIMULATION_LOCK.json';LIMITS=ROOT/'codex/DUAL_ROBOT_S4_ACCEPTANCE_LIMITS_20261029.json'
PRIOR=CODE.parent/'dual_robot_s4';sys.path.insert(0,str(PRIOR));import common4 as old
sys.path.insert(0,str(CODE))
dump=old.dump;sha=old.sha;primary_git=old.primary_git;runtime=old.runtime
def assert_idle():
    r=runtime();assert not r['processes'] and not any(r['ports_in_use'].values()),r
    l=json.loads(LOCK.read_text());assert not l.get('runtime_active')
    assert l['state'] in ['idle','preparing','s4a_ready','s4a_between_trials','s4a_complete']
    if l['state']!='idle':assert l['owner_thread']==OWNER
    return r
def verify_baseline():
    b=old.verify_baseline();m=json.loads((DELIVERY/'preservation_before.json').read_text());changed=[p for p,h in m['files'].items() if not Path(p).is_file() or sha(Path(p))!=h]
    b['all_preserved'] &= not changed;b['changed_files']+=changed;b['S4_files_checked']=len(m['files']);return b
def bootstrap():
    idle=assert_idle();assert not LIMITS.exists(),'Never reset a finite ledger';WORK.mkdir(parents=True,exist_ok=True);DELIVERY.mkdir(parents=True,exist_ok=True)
    paths=[]
    for folder in list((ROOT/'benchmarks/results').glob('dual_stgp_20261029_s4_*'))+[ROOT/'codex/outputs/dual_robot_s4_20261029',PRIOR]:paths += [p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in str(p)]
    paths+=list((ROOT/'codex/outputs').glob('Jackal双机器人S4受限*.*'))+[ROOT/'codex/DUAL_ROBOT_S4_LIMITS_20261029.json']
    dump(DELIVERY/'preservation_before.json',dict(files={str(p):sha(p) for p in sorted(set(paths))}));b=verify_baseline();assert b['all_preserved'],b
    dump(DELIVERY/'bootstrap.json',dict(runtime=idle,preservation=b,new_simulations_started=0));dump(DELIVERY/'lock_before.json',json.loads(LOCK.read_text()))
    dump(LIMITS,dict(scope='S4 supplemental C0 and C1 acceptance only',owner_thread=OWNER,user_authorization='先补齐S4剩余验收，使用修复后的配置新增最多2次试验，分别复测C0正常通信和C1受限通信，每次不超过600秒。保留原单机基线及全部S1、S2、S3、S4结果，完成后汇报，暂不进入下一阶段。',max_attempts=2,max_sim_seconds=600,max_wall_seconds_including_startup=600,attempts=[],offline_preflight_passed=False,new_attempts_blocked=False,next_stage_authorized=False,case_order=['C0_normal','C1_limited']))
    l=json.loads(LOCK.read_text());l.update(state='preparing',runtime_active=False,owner_thread=OWNER,phase='dual_robot_S4_supplemental',s4_acceptance_authority=str(LIMITS),updated_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),note='New explicit S4 C0/C1 two-attempt authorization; original four-result ledger remains closed.');l['limits_by_scope']['dual_robot_S4_acceptance']=dict(max=2,used=0,blocked=False,next_stage_authorized=False);dump(LOCK,l)
    status=ROOT/'codex/STATUS.md';history=ROOT/'codex/history/STATUS_before_S4_acceptance_20261029.md';assert not history.exists();history.write_text(status.read_text())
    status.write_text('# STGPlanner 最新交接状态\n\n更新时间：2026-10-29（S4 C0/C1补验准备）。\n\n用户明确授权使用修复配置新增最多2次，分别C0正常与C1受限通信，每次wall/sim≤600秒，不进入下一阶段。新权威DUAL_ROBOT_S4_ACCEPTANCE_LIMITS_20261029.json，当前0/2。原S4四次及单机/S1/S2/S3结果和旧限额保持，原C0/C1失败不改写。\n\n复用原S4-04通过版本的分配、通信、映射与安全实现，2m块、8块在途、1.6秒重试、缓冲日志；不继续修改算法或重编译。代码隔离benchmarks/dual_robot_s4_acceptance，新结果使用dual_stgp_20261029_s4_acceptance_05/06。锁preparing，实际进程/端口空闲，控制会话'+OWNER+'。\n\n[S4原批次状态](history/STATUS_before_S4_acceptance_20261029.md)。GBP2三次上限继续有效，TARE/FAEL不重跑。\n')
    print(json.dumps(dict(S4_files_preserved=len(set(paths)),all_old_preserved=True,new_attempts=0)))
if __name__=='__main__':
    if sys.argv[1]=='bootstrap':bootstrap()
    elif sys.argv[1]=='idle':print(json.dumps(assert_idle()))
    else:print(json.dumps(verify_baseline()))
