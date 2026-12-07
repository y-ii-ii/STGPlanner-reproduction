#!/usr/bin/env python3
"""Metadata and preservation checks for the separately authorized two S1 acceptance attempts."""
import importlib.util,json,os,subprocess,time
from pathlib import Path
ROOT=Path('/mnt/d/STGPlanner')
BASE=ROOT/'catkin_ws/src/STGPlanner'
CODE=Path(__file__).resolve().parent
WORK=ROOT/'codex/work/dual_robot_s1_acceptance_20261029'
DELIVERY=ROOT/'codex/outputs/dual_robot_s1_acceptance_20261029'
OWNER='01a18661-03d1-7722-b65f-e6257e8ab382'
OVERLAY=Path('/opt/stgplanner/dual_robot_s1_ws')
LIMITS=ROOT/'codex/DUAL_ROBOT_S1_ACCEPTANCE_LIMITS_20261029.json'
OLD_LIMITS=ROOT/'codex/DUAL_ROBOT_S1_LIMITS.json'
LOCK=ROOT/'codex/SIMULATION_LOCK.json'
LEGACY=ROOT/'codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_s1'
spec=importlib.util.spec_from_file_location('s1_preserved_helpers',LEGACY/'prepare_s1.py')
legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
dump=legacy.dump;sha=legacy.sha;runtime=legacy.runtime;assert_idle=legacy.assert_idle
def primary_git(*args):return legacy.primary_git(*args)
def verify_baseline():
    baseline=legacy.verify_baseline()
    preserved=json.loads((DELIVERY/'preservation_before.json').read_text())
    changed=[str(p) for p,h in preserved['files'].items() if not Path(p).is_file() or sha(Path(p))!=h]
    return {'all_preserved':baseline['all_preserved'] and not changed,
            'changed_files':baseline['changed_files']+changed,'single_robot_baseline':baseline,
            'prior_s1_files_checked':len(preserved['files'])}
def bootstrap():
    idle=assert_idle()
    assert not LIMITS.exists(),'Never reset an existing acceptance ledger'
    old=json.loads(OLD_LIMITS.read_text())
    assert len(old['attempts'])==4 and old['new_attempts_blocked']
    paths=[OLD_LIMITS,ROOT/'codex/GBP2_EXPERIMENT_LIMITS.json']
    for i in range(1,5):
        paths += [p for p in (ROOT/'benchmarks/results'/('dual_stgp_20261029_s1_%02d'%i)).rglob('*') if p.is_file()]
    paths += [ROOT/'codex/outputs/Jackal双机器人S1隔离检查报告.md',ROOT/'codex/outputs/Jackal双机器人S1隔离检查报告.html']
    paths += [p for p in (ROOT/'codex/outputs/dual_robot_s1_20261029').rglob('*') if p.is_file()]
    DELIVERY.mkdir(parents=True,exist_ok=True);WORK.mkdir(parents=True,exist_ok=True)
    dump(DELIVERY/'preservation_before.json',{'files':{str(p):sha(p) for p in sorted(set(paths))},'primary_head':primary_git('rev-parse','HEAD')})
    baseline=verify_baseline();assert baseline['all_preserved'],baseline
    dump(DELIVERY/'lock_before.json',json.loads(LOCK.read_text()))
    dump(LIMITS,{'scope':'S1 repaired-configuration supplemental acceptance only','set_by':'explicit_user_request_2026-10-29_supplemental_two_attempts',
                 'user_authorization':'先补齐S1剩余验收，使用修复后的配置，新增最多2次试验，分别做独立单机回归和双机静止检查，每次不超过180秒。保留之前4次结果和原单机基线，完成后汇报，暂不进入S2。',
                 'owner_thread':OWNER,'max_attempts':2,'max_sim_seconds':180,'max_wall_seconds_including_startup':180,
                 'attempts':[],'case_order':['independent_single_regression','dual_stationary'],'next_stage_authorized':False,
                 'previous_four_attempt_ledger_unchanged':str(OLD_LIMITS),'new_attempts_blocked':False})
    lock=json.loads(LOCK.read_text())
    lock.update(owner_thread=OWNER,state='preparing',runtime_active=False,phase='dual_robot_s1_acceptance',
                s1_acceptance_authority=str(LIMITS),max_s1_acceptance_attempts=2,used_s1_acceptance_attempts=0,s1_next_stage_authorized=False)
    dump(LOCK,lock)
    dump(DELIVERY/'bootstrap.json',{'runtime':idle,'baseline':baseline,'new_simulations_started':0})
    print(json.dumps({'authorized_new_attempts':2,'previous_four_preserved_files':len(paths),'baseline_preserved':True}),flush=True)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['bootstrap','idle','verify']);a=p.parse_args()
    if a.mode=='bootstrap':bootstrap()
    elif a.mode=='idle':print(json.dumps(assert_idle(),indent=2))
    else:print(json.dumps(verify_baseline(),indent=2))

