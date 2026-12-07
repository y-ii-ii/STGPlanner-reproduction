import sys,json,time,datetime
from pathlib import Path
CODE=Path(__file__).resolve().parent;ROOT=Path('/mnt/d/STGPlanner');BASE=ROOT/'catkin_ws/src/STGPlanner'
WORK=ROOT/'codex/work/dual_robot_s4_20261029';DELIVERY=ROOT/'codex/outputs/dual_robot_s4_20261029'
OWNER='01a18661-03d1-7722-b65f-e6257e8ab382';LOCK=ROOT/'codex/SIMULATION_LOCK.json';LIMITS=ROOT/'codex/DUAL_ROBOT_S4_LIMITS_20261029.json'
PRIOR=CODE.parent/'dual_robot_s3_acceptance';sys.path.insert(0,str(PRIOR));import common_a as old
dump=old.dump;sha=old.sha;primary_git=old.primary_git
def runtime():
    r=old.runtime();seen={p['pid'] for p in r['processes']}
    for pr in Path('/proc').iterdir():
        if not pr.name.isdigit() or int(pr.name) in seen:continue
        try:
            args=[v.decode(errors='replace') for v in (pr/'cmdline').read_bytes().split(b'\0') if v]
            if {Path(v).name for v in args}&{'mapping4.py','safety_gate4.py'}:r['processes'].append(dict(pid=int(pr.name),args=args))
        except OSError:pass
    return r
def assert_idle():
    r=runtime();assert not r['processes'] and not any(r['ports_in_use'].values()),r
    l=json.loads(LOCK.read_text());assert not l.get('runtime_active')
    assert l['state'] in ['idle','preparing','s4_ready','s4_between_trials','s4_complete']
    if l['state']!='idle':assert l['owner_thread']==OWNER
    return r
def verify_baseline():
    r=old.verify_baseline();m=json.loads((DELIVERY/'preservation_before.json').read_text());changed=[p for p,h in m['files'].items() if not Path(p).is_file() or sha(Path(p))!=h]
    r['all_preserved'] &= not changed;r['changed_files']+=changed;r['S3_supplement_files_checked']=len(m['files']);return r
def bootstrap():
    idle=assert_idle();assert not LIMITS.exists(),'Never reset a finite ledger';WORK.mkdir(parents=True,exist_ok=True);DELIVERY.mkdir(parents=True,exist_ok=True)
    paths=[]
    for folder in list((ROOT/'benchmarks/results').glob('dual_stgp_20261029_s3_acceptance_*'))+[ROOT/'codex/outputs/dual_robot_s3_acceptance_20261029',PRIOR]:paths += [p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in str(p)]
    paths+=list((ROOT/'codex/outputs').glob('Jackal双机器人S3补验*.*'))+[ROOT/'codex/DUAL_ROBOT_S3_ACCEPTANCE_LIMITS_20261029.json']
    for p in [Path('/opt/stgplanner/dual_robot_s3_acceptance/bin/s3a_native_map'),Path('/opt/stgplanner/dual_robot_s3_acceptance_ws/devel/lib/libpath_execution.so'),Path('/opt/stgplanner/dual_robot_s3_acceptance_ws/devel/lib/path_execution/path_execution_node')]:paths.append(p)
    dump(DELIVERY/'preservation_before.json',dict(files={str(p):sha(p) for p in sorted(set(paths))}));b=verify_baseline();assert b['all_preserved'],b;dump(DELIVERY/'bootstrap.json',dict(runtime=idle,preservation=b,new_simulations_started=0));dump(DELIVERY/'lock_before.json',json.loads(LOCK.read_text()))
    dump(LIMITS,dict(scope='S4 application-layer team communication, map recovery and task ownership only',owner_thread=OWNER,user_authorization='按报告进入S4，先验证受限通信、断联恢复后的地图同步和任务归属一致性。最多新增4次试验，每次不超过600秒，保留原单机基线及全部S1、S2、S3结果，完成后汇报，暂不进入下一阶段。',max_attempts=4,max_sim_seconds=600,max_wall_seconds_including_startup=600,attempts=[],offline_preflight_passed=False,new_attempts_blocked=False,next_stage_authorized=False,case_order=['C0_normal','C1_limited','C2_range_reunion','C3_blackout_30s']))
    l=json.loads(LOCK.read_text());l.update(state='preparing',runtime_active=False,owner_thread=OWNER,phase='dual_robot_S4',s4_authority=str(LIMITS),updated_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),note='New explicit finite S4 authorization; old scope caps remain closed.');l['limits_by_scope']['dual_robot_S4']=dict(max=4,used=0,blocked=False,next_stage_authorized=False);dump(LOCK,l)
    status=ROOT/'codex/STATUS.md';history=ROOT/'codex/history/STATUS_before_S4_20261029.md';assert not history.exists();history.write_text(status.read_text())
    status.write_text('# STGPlanner 最新交接状态\n\n更新时间：2026-10-29（S4准备）。\n\n用户已明确授权S4最多新增4次，每次wall/sim≤600秒，C0正常、C1限流延迟丢包、C2距离断联重逢、C3完全断联30秒恢复。新权威DUAL_ROBOT_S4_LIMITS_20261029.json，当前0/4；不进入下一阶段。旧单机、S1/S2及全部10次S3与旧限额保留。当前仅离线实现/测试协议，未启动新仿真。目标是为后续双机相对单机的同协议效率/覆盖对照建立可靠基础，本轮不作速度或面积提升结论。\n\n控制会话'+OWNER+'，锁preparing且实际进程/端口空闲。代码独立benchmarks/dual_robot_s4，不改旧原生库、执行库、评分器或旧结果。\n\n[S3结项状态与原始历史](history/STATUS_before_S4_20261029.md)。GBP2三次上限继续有效；TARE原版/FAEL成功结果保持，不自动重跑。\n')
    print(json.dumps(dict(preserved_S3_supplement_files=len(set(paths)),all_old_preserved=True,new_attempts=0)))
if __name__=='__main__':
    if sys.argv[1]=='bootstrap':bootstrap()
    elif sys.argv[1]=='idle':print(json.dumps(assert_idle()))
    else:print(json.dumps(verify_baseline()))
