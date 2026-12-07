"""P0 frontier dispatch consumes only shaped coordinator replicas; local agents own native execution."""
import copy,json,math,time
from core4 import *
from transport4 import digest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'dual_robot_s3_acceptance'))
from runtime_a import ContactMonitor

def run(ctx):
    net=ctx['team'];robots=ctx['robots'];out=ctx['out'];check=ctx['check'];result=ctx['result'];maps=ctx['latest_maps'];case=ctx['manifest']['case']
    def wait(pred,seconds,label):
        def guarded():
            if net.error:raise RuntimeError(net.error)
            with net.lock:return pred()
        return ctx['wait'](guarded,seconds,label)
    result['phase']='communication_map_warmup'
    wait(lambda:len(maps)==2 and all(m['insertions']>=8 for m in maps.values()) and all(len(net.stores[r].maps)==2 for r in robots) and all(r in net.coordinator_status and net.now-net.coordinator_status[r]['_received_wall']<1. for r in robots),100,'shaped maps, peer replicas and coordinator states')
    contacts=ContactMonitor(out);ctx['contact_monitor']=contacts
    result.update(task_mode='p0',tasks_completed={r:[] for r in robots},path_intents=[],assignment_records=[],wait_events=0,max_parallel_active=0)
    g=ObservedGraph(copy.deepcopy(maps),ctx['manifest']['bounds']);poses={r:net.coordinator_status[r]['pose'] for r in robots};tasks=g.tasks([],list(poses.values()));costs={};graphs={}
    for r in robots:
        graphs[r]=copy.copy(g);graphs[r].free={k for k in g.free if all(distance(point(k),poses[p])>1.1 for p in robots if p!=r)};costs[r]=graphs[r].dijkstra(poses[r])[0]
    owners=allocate(tasks,costs,'p0');table={};planning=out/'planning_inputs';planning.mkdir()
    for r in robots:
        candidates=[t for t in tasks if owners[t['id']]==r and abs(t['gateway'][0])>=6 and t['gateway'][1]>-3 and math.isfinite(costs[r].get(tuple(t['key']),math.inf))]
        if not candidates:raise RuntimeError('no P0 frontier branch candidate '+r)
        t=max(candidates,key=lambda t:(abs(t['gateway'][0])+.15*t['gateway'][1]+.01*t['expected_gain']-.03*costs[r][tuple(t['key'])],t['id']))
        path,cost=graphs[r].path(poses[r],t['gateway']);path=controller_route(poses[r],path,graphs[r].free)
        if not path:raise RuntimeError('no observed execution route')
        record=dict(robot=r,task=t['id'],epoch=1,task_gateway=t['gateway'],execution_gateway=path[-1],gateway_revalidation_shift_m=distance(t['gateway'],path[-1]),path=path,cost_m=cost,map_epochs=g.epoch,observed_only=True)
        result['path_intents'].append(record);(planning/('%03d_%s.json'%(len(table)+1,r))).write_text(json.dumps(dict(assignment=record,source_snapshots=g.snapshots,free_grid=sorted(graphs[r].free))))
        result['assignment_records'].append(dict(task=t,owner=r,epoch=1,map_epochs=g.epoch,costs={p:costs[p].get(tuple(t['key'])) for p in robots},mode='p0'))
        table[t['id']]=dict(id=t['id'],owner=r,epoch=1,state='COMMITTED',resume_generation=0,path=path,start_pose=poses[r],map_epochs=g.epoch,gateway=path[-1])
    check('P0_two_distinct_branch_jobs',len(table)==2 and len({t['owner'] for t in table.values()})==2 and min(t['gateway'][0] for t in table.values())<-6 and max(t['gateway'][0] for t in table.values())>6)
    paths=[t['path'] for t in table.values()];safe=not paths_conflict(*paths)
    check('committed_paths_and_reverse_prefixes_nonconflicting',safe)
    if not safe:raise RuntimeError('conflicting initial intents cannot activate together under this S4 fixture')
    net.set_table(table,'COMMIT');wait(lambda:all(net.coordinator_status[r]['phase']=='READY' and net.coordinator_status[r]['revision']==net.revision and net.coordinator_status[r]['table_hash']==digest(net.table) for r in robots),40,'two replicas ACK committed table before activation')
    for t in table.values():t['state']='ACTIVE'
    net.set_table(table,'ACTIVATE');result['phase']='cooperative_tasks';wait(lambda:all(net.coordinator_status[r]['phase']=='ACTIVE' for r in robots),20,'two local executors activated over shaped channel')
    begin=time.monotonic();armed=False;resumed=False;completed=set();terminal=False;sync_targets=None
    task_events=(out/'task_events.jsonl').open('w')
    def record(kind,**v):
        row=dict(event=kind,wall_s=time.monotonic()-ctx['t0'],sim_s=ctx['clock_s'](),**v);task_events.write(json.dumps(row)+'\n');task_events.flush();ctx['event']('task',**row)
    record('SHAPED_ACTIVATION_ACK',revision=net.revision,owners={k:t['owner'] for k,t in table.items()})
    while not terminal:
        ctx['guard']()
        if net.error:raise RuntimeError(net.error)
        with net.lock:status=copy.deepcopy(net.coordinator_status);fresh=all(net.now-status[r]['_received_wall']<1. for r in robots)
        result['max_parallel_active']=max(result['max_parallel_active'],sum(v['phase']=='ACTIVE' for v in status.values()))
        if case in ['C2_range_reunion','C3_blackout_30s'] and not armed and all(distance(status[r]['pose'],poses[r])>=.65 for r in robots):net.arm();armed=True;record('FAULT_ARMED_AFTER_PHYSICAL_PROGRESS')
        if case=='C3_blackout_30s' and net.fault_end is not None and not resumed and fresh and all(status[r]['phase']=='PAUSED' for r in robots):
            if sync_targets is None:sync_targets={r:status[r]['map_versions'][r] for r in robots};record('RECOVERY_MAP_TARGETS',versions=sync_targets)
            with net.lock:ready=all(net.stores[e].maps.get(r,{}).get('seq',0)>=seq for e in net.stores for r,seq in sync_targets.items())
            if ready:
                for t in table.values():t['resume_generation']+=1
                net.set_table(table,'RESUME_AFTER_MAP_SYNC');resumed=True;record('RESUME_SAME_OWNER_EPOCH_AFTER_SYNC',owners={k:[t['owner'],t['epoch']] for k,t in table.items()})
        if case=='C2_range_reunion':
            if net.fault_end is not None and fresh and all(status[r]['phase']=='RECOVERED' for r in robots):
                for t in table.values():t['state']='CANCELLED'
                net.set_table(table,'CANCEL_AFTER_VERIFIED_REUNION');terminal=True;record('PRECOMMITTED_RETURN_AND_REUNION',exploration_jobs_completed=False)
        else:
            for r in robots:
                if fresh and status[r]['phase']=='DONE' and r not in completed:
                    t=next(t for t in table.values() if t['owner']==r);error=distance(status[r]['pose'],t['gateway']);ok=status[r]['stop_info'].get('stop_status')==3 and status[r]['park_drift']<.08 and error<.85
                    check(r+'_delivered_native_goal_stop_and_park',ok,status=status[r]['stop_info'],target_error_m=error)
                    if not ok:raise RuntimeError('bad delivered task completion')
                    completed.add(r);t['state']='DONE';result['tasks_completed'][r].append(dict(task=t['id'],gateway=t['gateway'],target_error_m=error));net.set_table(table,'DONE');record('DONE',robot=r,task=t['id'],epoch=t['epoch'])
            terminal=len(completed)==2
        if time.monotonic()-begin>330:raise TimeoutError('S4 functional horizon 330 wall seconds')
        time.sleep(.05)
    wait(lambda:all(net.coordinator_status[r]['revision']==net.revision and net.coordinator_status[r]['table_hash']==digest(net.table) for r in robots),40,'final task table hashes and revision agree')
    check('both_task_replicas_match_authority',all(a.replica.hash==digest(net.table) and a.replica.revision==net.revision for a in net.agents.values()))
    check('owner_epoch_never_changed_during_partition',all(t['epoch']==1 and t['owner']==next(j['owner'] for j in result['assignment_records'] if j['task']['id']==ident) for ident,t in table.items()))
    if case in ['C2_range_reunion','C3_blackout_30s']:
        check('real_team_link_outage_and_recovery',armed and net.fault_start is not None and net.fault_end is not None and not net.down,windows=net.outage_windows)
        check('both_agents_local_stop_on_expired_team_heartbeat',all(any(e['event']=='HEARTBEAT_EXPIRED' for e in a.events) and any(e['event']=='LOCAL_PARK_VERIFIED' and e['purpose']=='link_timeout' for e in a.events) for a in net.agents.values()))
        check('local_maps_progress_while_coordinator_maps_stale',all(net.post_outage['local_sequences'][r]>net.pre_outage['local_sequences'][r] and net.post_outage['coordinator_sequences'][r]==net.pre_outage['coordinator_sequences'][r] for r in robots),before=net.pre_outage,after=net.post_outage)
    if case=='C3_blackout_30s':check('blackout_30s_then_fenced_resume',resumed and 30<=net.fault_end-net.fault_start<30.3,duration_wall_s=net.fault_end-net.fault_start)
    if case=='C2_range_reunion':check('both_precommitted_returns_stopped_before_cancel',all(status[r]['stop_info'].get('stop_status')==3 and status[r]['park_drift']<.08 for r in robots))
    result['task_functional_target_met']=True;result['controlled_frontier_exploration']=case!='C2_range_reunion';result['authority_history']=net.history;task_events.close()

def finish(ctx):
    net=ctx['team'];expected={r:json.loads((ctx['out']/r/'s3a_planning/snapshot.json').read_text()) for r in ctx['robots']}
    ctx['wait'](lambda:net.error or net.converged(expected),70,'atomic final map convergence over constrained team links')
    if net.error:raise RuntimeError(net.error)
    data=net.save();ctx['result']['communication']=data
    ctx['check']('all_endpoint_final_maps_exact_native_snapshot_hash',net.converged(expected),endpoints=data['map_endpoints'])
    ctx['check']('final_task_table_three_replicas_identical',all(v['hash']==data['authority_hash'] and v['revision']==data['authority_revision'] for v in data['task_replicas'].values()))
    if ctx['manifest']['case']!='C0_normal':ctx['check']('seeded_link_loss_and_chunk_retransmission_exercised',sum(s['lost_frames'] for s in data['stats'].values())>0 and data['chunk_resends']>0,lost=sum(s['lost_frames'] for s in data['stats'].values()),retransmitted_requests=data['chunk_resends'])
