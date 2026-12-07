"""S3 functional tasks: observed-frontier gateways, graph Voronoi and conservative path reservations."""
import json,math,time,copy,threading,subprocess,re
from pathlib import Path
from core import *
class ContactMonitor:
    def __init__(self,out):
        self.ground=0;self.non_ground=[];self.pairs=0;self.out=out;self.first=None
        self.proc=subprocess.Popen(['gz','topic','-e','/gazebo/default/physics/contacts'],stdout=subprocess.PIPE,stderr=(out/'contact_transport.stderr').open('w'),text=True,bufsize=1,start_new_session=True)
        threading.Thread(target=self.read,daemon=True).start()
    def read(self):
        collision1=None
        for line in self.proc.stdout:
            m=re.search(r'collision1:\s*"([^"]+)"',line)
            if m:collision1=m.group(1)
            m=re.search(r'collision2:\s*"([^"]+)"',line)
            if m and collision1:
                pair=[collision1,m.group(1)];self.pairs+=1
                if any('robot_' in v for v in pair):
                    if any('ground_plane' in v for v in pair):self.ground+=1
                    else:
                        if len(self.non_ground)<100:self.non_ground.append(pair)
                collision1=None
    def result(self):return dict(contact_pairs=self.pairs,robot_ground_pairs=self.ground,robot_non_ground_pairs=self.non_ground,source='/gazebo/default/physics/contacts',transport_alive=self.proc.poll() is None)

def run(ctx):
    import rospy
    from std_msgs.msg import Bool
    from geometry_msgs.msg import Pose
    from control_planner_interface.msg import VehicleExecuteGoal,Path as PlannerPath
    out=ctx['out'];robots=ctx['robots'];state=ctx['state'];maps=ctx['latest_maps'];check=ctx['check'];guard=ctx['guard'];event=ctx['event'];manifest=ctx['manifest'];result=ctx['result'];permissions=ctx['permissions']
    result['phase']='observed_map_warmup';ctx['wait'](lambda:len(maps)==2 and all(m['insertions']>=8 for m in maps.values()),45,'eight mapping keyframes per robot')
    contacts=ContactMonitor(out);ctx['contact_monitor']=contacts
    ledger=Ownership();token=PassageToken();active={};queued={};visited=[];completed={r:[] for r in robots};wait_log=set();assignment_seq=0;handoff_done=False;last_progress=time.monotonic();wall_start=time.monotonic()
    task_log=(out/'task_events.jsonl').open('w');safety_log=(out/'safety_events.jsonl').open('w');graph_dir=out/'planning_inputs';graph_dir.mkdir()
    result.update(task_mode=manifest['mode'],tasks_completed=completed,path_intents=[],assignment_records=[],wait_events=0,max_parallel_active=0)
    def record(kind,**kw):
        row=dict(event=kind,sim_s=ctx['clock_s'](),wall_s=time.monotonic()-ctx['t0'],**kw);task_log.write(json.dumps(row)+'\n');task_log.flush();event('task',**row)
    def pose(r):return state[r]['pose'][:2]
    def graph(r=None):return ObservedGraph(copy.deepcopy(maps),manifest['bounds'],[pose(p) for p in robots if p!=r] if r else [])
    def make_goal(path,r):
        goal=VehicleExecuteGoal();goal.header.frame_id='world';goal.header.stamp=rospy.Time.now();p=PlannerPath()
        points=[tuple(pose(r))]+[tuple(v) for v in path]
        for i,(x,y) in enumerate(points):
            q=Pose();q.position.x=x;q.position.y=y;q.position.z=state[r]['pose'][2]
            dx,dy=(points[min(i+1,len(points)-1)][0]-x,points[min(i+1,len(points)-1)][1]-y)
            yaw=math.atan2(dy,dx) if abs(dx)+abs(dy)>1e-6 else 0.;q.orientation.z=math.sin(yaw/2);q.orientation.w=math.cos(yaw/2);p.path.append(q)
        goal.paths=[p];return goal
    def start(r,item):
        nonlocal last_progress
        g=graph(r);path,cost=g.path(pose(r),item['task']['gateway'])
        if not path:record('DEFERRED_NO_OBSERVED_ROUTE',robot=r,task=item['task']['id']);return False
        original_nodes=len(path);path=controller_route(pose(r),path,g.free)
        execution_gateway=path[-1]
        remaining=[]
        for peer,a in active.items():
            index=min(range(len(a['path'])),key=lambda i:distance(a['path'][i],pose(peer)));remaining.append(a['path'][index:])
        conflict=any(paths_conflict(path,p) for p in remaining)
        if manifest['index']>=5 and active:conflict=True
        if conflict:
            if r not in wait_log:
                wait_log.add(r);result['wait_events']+=1;record('WAIT_PEER_INTENT',robot=r,task=item['task']['id']);safety_log.write(json.dumps(dict(event='RESERVATION_WAIT',robot=r,sim_s=ctx['clock_s']()))+'\n');safety_log.flush()
            permissions[r]=False;return False
        if manifest['index']==6 and not token.request(r):permissions[r]=False;return False
        ident=item['task']['id'];epoch=item['epoch'];ledger.activate(ident,r,epoch)
        assignment=dict(robot=r,task=ident,epoch=epoch,task_gateway=item['task']['gateway'],execution_gateway=execution_gateway,gateway_revalidation_shift_m=distance(execution_gateway,item['task']['gateway']),path=path,cost_m=cost,map_epochs=g.epoch,observed_only=True,initial_grid_connector_trimmed=len(path)<original_nodes)
        result['path_intents'].append(assignment);file=graph_dir/('%03d_%s.json'%(len(result['path_intents']),r))
        file.write_text(json.dumps(dict(assignment=assignment,source_snapshots=g.snapshots,free_grid=sorted(g.free))))
        ctx['pause_pubs'][r].publish(Bool(False));ctx['motions'][r].send(make_goal(path,r));permissions[r]=True
        item.update(path=path,execution_gateway=execution_gateway,start_sim=ctx['clock_s'](),start_wall=time.monotonic(),start_pose=tuple(pose(r)),best_dist=distance(pose(r),execution_gateway),last_progress_wall=time.monotonic());active[r]=item;queued.pop(r,None);record('EXECUTE',**assignment);last_progress=time.monotonic();return True
    def enqueue(r,task,costs=None):
        nonlocal assignment_seq
        assignment_seq+=1;task=copy.deepcopy(task)
        # Canonical region task identity persists while owned; a completed view uses a new version.
        epoch=ledger.assign(task,r);queued[r]=dict(task=task,epoch=epoch)
        row=dict(task=task,owner=r,epoch=epoch,map_epochs=graph().epoch,costs=costs or {},mode=manifest['mode']);result['assignment_records'].append(row);record('COMMIT',**row)
    def stop_robot(r):
        permissions[r]=False;ctx['pause_pubs'][r].publish(Bool(True));ctx['stops'][r].send(VehicleExecuteGoal())
        ctx['wait'](lambda:ctx['stops'][r].terminal(),10,'per-task stop ack '+r)
        if ctx['stops'][r].status()!=3:raise RuntimeError('task stop failed '+r)
    if manifest['index']>=5:
        result['phase']='directed_safety_tasks'
        targets={'robot_1':[6.,1.4],'robot_2':[-6.,1.4 if manifest['index']==5 else -1.4]}
        for r in robots:
            g=graph(r);path,cost=g.path(pose(r),targets[r]);check(r+'_directed_goal_observed_reachable',bool(path),cost_m=cost)
            if not path:raise RuntimeError('directed goal not yet observed')
            enqueue(r,dict(id='directed_'+r,version=1,gateway=path[-1],key=key(path[-1]),frontier_cells=0,kind='explicit_safety_probe'))
        a,b=[graph(r).path(pose(r),queued[r]['task']['gateway'])[0] for r in robots]
        check('directed_paths_require_conflict_or_passage_arbitration',paths_conflict(a,b) or manifest['index']==6)
        if manifest['index']==6:
            token.request('robot_1');check('peer_token_request_waits',not token.request('robot_2'))
    result['phase']='cooperative_tasks'
    while True:
        guard();result['max_parallel_active']=max(result['max_parallel_active'],len(active))
        if contacts.non_ground:raise RuntimeError('Gazebo non-ground robot contact '+str(contacts.non_ground[:2]))
        for r,item in list(active.items()):
            d=distance(pose(r),item.get('execution_gateway',item['task']['gateway']))
            if d<item['best_dist']-.2:item['best_dist']=d;item['last_progress_wall']=time.monotonic();last_progress=time.monotonic()
            client=ctx['motions'][r]
            if client.terminal():
                status=client.status();check(r+'_task_%s_terminal_success'%item['task']['id'],status==3 and d<.85,status=status,target_error_m=d)
                if status!=3 or d>=.85:raise RuntimeError('assigned path did not reach gateway '+r)
                stop_robot(r);ledger.complete(item['task']['id'],r,item['epoch']);visited.append(item.get('execution_gateway',item['task']['gateway']));completed[r].append(dict(task=item['task']['id'],gateway=item.get('execution_gateway',item['task']['gateway']),original_gateway=item['task']['gateway'],target_error_m=d,elapsed_sim_s=ctx['clock_s']()-item['start_sim']))
                record('DONE',robot=r,task=item['task']['id'],epoch=item['epoch'],target_error_m=d);del active[r];last_progress=time.monotonic();wait_log.discard(r)
                if manifest['index']==6:
                    clear=abs(pose(r)[0])>3.8;check(r+'_passage_exit_before_release',clear,pose=pose(r));token.release(r,clear);record('PASSAGE_RELEASE',robot=r)
            elif time.monotonic()-item['last_progress_wall']>35:raise TimeoutError('no physical task progress for 35 wall s '+r)
        if manifest['index']>=5:
            if all(completed[r] for r in robots):break
        else:
            branch_flags={r:any(abs(v['gateway'][0])>=6 and v['gateway'][1]>-3 for v in completed[r]) for r in robots}
            completed_x=[v['gateway'][0] for jobs in completed.values() for v in jobs]
            if all(branch_flags.values()) and min(completed_x)<-6 and max(completed_x)>6:break
            idle=[r for r in robots if r not in active and r not in queued and not branch_flags[r]]
            if idle:
                g=graph();positions=[pose(r) for r in robots];tasks=g.tasks(visited,positions);costs={};parents={}
                for r in robots:
                    try:costs[r],parents[r]=graph(r).dijkstra(pose(r))
                    except ValueError:costs[r]={}
                ownership=allocate(tasks,costs,manifest['mode'])
                for r in idle:
                    candidates=[t for t in tasks if ownership[t['id']]==r and distance(t['gateway'],pose(r))>2. and t['gateway'][1]>-3.5 and (t['id'] not in ledger.tasks or ledger.tasks[t['id']]['state']=='DONE') and all(distance(t['gateway'],pose(p))>1.5 for p in robots if p!=r)]
                    if not candidates:continue
                    task=max(candidates,key=lambda t:(abs(t['gateway'][0])+.15*t['gateway'][1]+.01*t['expected_gain']-.03*costs[r].get(tuple(t['key']),math.inf),t['id']))
                    selected_costs={p:costs[p].get(tuple(task['key']),math.inf) for p in robots}
                    enqueue(r,task,selected_costs)
                    if manifest['index']==4 and not handoff_done and not active:
                        # Mechanism probe: a committed but unstarted task is released only after a real stop ACK.
                        item=queued.pop(r);ledger.release(task['id'],r,item['epoch']);stop_robot(r);ledger.ack_stop(task['id'],r,item['epoch'],state[r]['cmd']<.01)
                        peer=next(p for p in robots if p!=r)
                        if peer in queued:raise RuntimeError('handoff receiver already committed')
                        enqueue(peer,task,selected_costs);handoff_done=True;record('VERIFIED_HANDOFF',task=task['id'],old_owner=r,new_owner=peer,old_epoch=item['epoch'],new_epoch=queued[peer]['epoch']);break
        for r,item in list(queued.items()):start(r,item)
        if time.monotonic()-last_progress>65:
            for r in robots:(out/('stalled_'+r+'_map.json')).write_text(json.dumps(copy.deepcopy(maps.get(r,{}))))
            raise TimeoutError('no allocatable observed frontier or executed task progress for 65 wall s')
        if time.monotonic()-wall_start>430:raise TimeoutError('S3 task functional horizon 430 wall s')
        time.sleep(.05)
    for r in robots:stop_robot(r)
    check('both_robots_completed_executable_tasks',all(completed[r] for r in robots),counts={r:len(v) for r,v in completed.items()})
    check('actual_task_ownership_single_authority',all(t['state']=='DONE' for t in ledger.tasks.values()),states=ledger.tasks)
    if manifest['index']<=4:check('both_robots_observed_frontier_and_branch_progress',all(completed[r] and any(abs(v['gateway'][0])>=6 for v in completed[r]) for r in robots))
    if manifest['index']==4:check('live_release_ack_before_new_owner',handoff_done,history=ledger.history)
    if manifest['index']>=5:check('conflicting_intent_caused_verified_yield',result['wait_events']>0,wait_events=result['wait_events'])
    if manifest['index']==6:check('passage_token_released_and_both_crossed',token.owner is None and sum(v['event']=='GRANT' for v in token.history)>=2,history=token.history)
    result.update(ownership_history=ledger.history,token_history=token.history,task_functional_target_met=True,contact_audit=contacts.result(),controlled_frontier_exploration=True if manifest['index']<=4 else False)
    (out/'ownership_history.json').write_text(json.dumps(ledger.history,indent=2));(out/'token_history.json').write_text(json.dumps(token.history,indent=2));task_log.close();safety_log.close()
