#!/usr/bin/env python3
"""Close the two-attempt acceptance batch and preserve all prior evidence."""
import json,time
from datetime import datetime,timezone,timedelta
from acceptance_common import *
def close():
    idle=assert_idle()
    limits=json.loads(LIMITS.read_text())
    assert len(limits['attempts'])==limits['max_attempts']==2
    assert all(a['state']=='complete' for a in limits['attempts'])
    preservation=verify_baseline();assert preservation['all_preserved'],preservation
    results=[];inputs=[];source_config=[]
    reference=ROOT/'benchmarks/results/dual_stgp_20261029_s1_04'
    for index in (1,2):
        directory=ROOT/'benchmarks/results'/('dual_stgp_20261029_s1_acceptance_%02d'%(index+4))
        result=json.loads((directory/'result.json').read_text())
        results.append(result)
        manifest=json.loads((directory/'manifest.json').read_text())
        for name,h in manifest['frozen_sha256'].items():assert sha(directory/name)==h
        for robot in range(1,manifest['robot_count']+1):
            for suffix in ['.urdf','_planner.yaml','_controllers.yaml']:
                name='robot_'+str(robot)+suffix
                assert sha(directory/'frozen'/name)==sha(reference/'frozen'/name)
                source_config.append({'attempt':index+4,'file':name,'sha256':sha(directory/'frozen'/name)})
        binaries=json.loads((directory/'frozen/executables.json').read_text())
        for meta in binaries.values():assert sha(Path(meta['path']))==meta['sha256']
        inputs.append({'trial':directory.name,'result_sha256':sha(directory/'result.json'),'input_files':len(manifest['frozen_sha256'])})
    old=json.loads((reference/'result.json').read_text())
    complete=old['passed'] and all(r['passed'] for r in results)
    limits.update(new_attempts_blocked=True,stage_state='closed_at_user_cap',next_stage_authorized=False,
                  acceptance_items_complete=complete,closed_unix=time.time())
    dump(LIMITS,limits)
    lock=json.loads(LOCK.read_text());assert lock['owner_thread']==OWNER
    lock.update(state='idle',runtime_active=False,phase='dual_robot_s1_acceptance_closed',supervisor_pid=None,benchmark_pid=None,observer_pid=None,
                used_s1_acceptance_attempts=2,max_s1_acceptance_attempts=2,s1_acceptance_new_attempts_blocked=True,
                s1_scope_acceptance_complete=complete,s1_next_stage_authorized=False,
                updated_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),updated_at_unix=time.time(),
                finish_reason='S1_supplemental_two_attempt_batch_complete',returncode=0 if complete else 2,
                note='Supplemental S1 2/2 attempts consumed. Previous four attempts and baseline preserved. No S2 authorization.')
    scopes=lock.setdefault('limits_by_scope',{})
    scopes['dual_robot_S1_acceptance']={'max':2,'used':2,'blocked':True,'next_stage_authorized':False}
    dump(LOCK,lock)
    evidence={'closed':True,'new_attempts_used':2,'new_cap':2,'previous_attempt_count_unchanged':4,'combined_simulation_attempts':6,
              'acceptance_items_complete':complete,'all_six_attempts_passed':False,'no_S2_started':True,
              'configuration_reused_from_tested_04':source_config,'no_new_compilation':True,'runtime':runtime(),
              'preservation':preservation,'inputs':inputs,'primary_head':primary_git('rev-parse','HEAD'),
              'legacy_helper_sha256':sha(LEGACY/'prepare_s1.py'),
              'coverage_claim':'No multi-robot exploration or 95% performance claim; interface/isolation acceptance only'}
    assert not evidence['runtime']['processes'] and not any(evidence['runtime']['ports_in_use'].values())
    dump(DELIVERY/'final_acceptance.json',evidence)
    print(json.dumps({'new_used':'2/2','S1_acceptance_items_complete':complete,'history_and_baseline_preserved':True,'runtime_idle':True}))
if __name__=='__main__':close()

