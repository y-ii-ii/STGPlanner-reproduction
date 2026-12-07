#!/usr/bin/env python3
"""Read-only runtime/baseline acceptance and metadata closure. No new experiment."""
import json,time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from prepare_s1 import ROOT,BASE,CODE,DELIVERY,LIMITS,LOCK,OWNER,assert_idle,runtime,verify_baseline,primary_git,dump,sha

idle=assert_idle();baseline=verify_baseline()
assert baseline['all_preserved'],baseline
limits=json.loads(LIMITS.read_text())
assert len(limits['attempts'])==limits['max_attempts']==4
assert all(x['state']=='complete' for x in limits['attempts'])
results=[];frozen=[]
for i in range(1,5):
    out=ROOT/'benchmarks/results'/('dual_stgp_20261029_s1_%02d'%i)
    result=json.loads((out/'result.json').read_text())
    results.append(result)
    manifest=json.loads((out/'manifest.json').read_text())
    for name,expected in manifest['frozen_sha256'].items():
        assert sha(out/name)==expected,(i,name)
    frozen.append({'index':i,'result_sha256':sha(out/'result.json'),'frozen_files_verified':len(manifest['frozen_sha256'])})
assert results[-1]['passed'] and len(results[-1]['checks'])==51
limits.update(stage_state='closed_at_user_cap',new_attempts_blocked=True,next_stage_authorized=False,closed_unix=time.time())
limits['attempts'][0]['measurement_note']='Stored sim_elapsed_s is only first-model-to-failure interval, not total runtime. Original absolute-clock check was invalid; see outputs/dual_robot_s1_20261029/trial01_clock_audit.json. Failed attempt remains counted.'
dump(LIMITS,limits)
lock=json.loads(LOCK.read_text());assert lock['owner_thread']==OWNER
lock.update(state='idle',runtime_active=False,phase='dual_robot_s1_closed_at_cap',used_s1_attempts=4,max_s1_attempts=4,s1_new_attempts_blocked=True,
            s1_next_stage_authorized=False,supervisor_pid=None,benchmark_pid=None,observer_pid=None,
            final_s1_composite_passed=True,all_s1_planned_cases_passed=False,
            note='S1 cap 4/4 reached; attempts 01-03 failed and retained; final composite attempt 04 passed 51 checks. No S2 or GBP2 experiments. Runtime idle verified.',
            updated_at_unix=time.time(),updated_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
            finish_reason='completed_S1_case_and_closed_at_four_attempt_cap',returncode=0,
            limits_by_scope={'GBP2':{'max':3,'used':3,'blocked':True},'dual_robot_S1':{'max':4,'used':4,'blocked':True,'next_stage_authorized':False}})
dump(LOCK,lock)
acceptance={'stage':'S1','closed':True,'used':4,'limit':4,'no_next_stage_authorized':True,'no_new_simulation_in_this_audit':True,
            'runtime':runtime(),'baseline':baseline,'primary_head':primary_git('rev-parse','HEAD'),'frozen_evidence':frozen,
            'final_composite_passed':True,'final_check_count':51,'all_four_cases_passed':False,
            'worktree':'D:/STGPlanner/codex/worktrees/dual-jackal-s1','overlay':'/opt/stgplanner/dual_robot_s1_ws',
            'source_sha256':{str(p.relative_to(CODE)):sha(p) for p in CODE.rglob('*') if p.is_file() and '__pycache__' not in p.parts}}
assert not acceptance['runtime']['processes'] and not any(acceptance['runtime']['ports_in_use'].values())
dump(DELIVERY/'final_acceptance.json',acceptance)
print(json.dumps({'closed':True,'used':'4/4','final_checks':51,'baseline_preserved':baseline['all_preserved'],'runtime_idle':True}))
