import copy,json,random,unittest,time,types,ast
from pathlib import Path
from transport4 import *
OUT=Path('/mnt/d/STGPlanner/codex/outputs/dual_robot_s4_acceptance_20261029')
def message(seq=1):return dict(schema=2,source='robot_1',boot='trial',seq=seq,frame='world',origin=[0,0,0],resolution=.1,state_method='actual_leaf_iterator',pose_epoch=1,insertions=seq,final=False,cells=[[x,y,0,1] for x in range(-50,51) for y in range(-4,5)])
class Tests(unittest.TestCase):
    def test_large_map_windowed_flow_with_30s_blackout(self):
        from flow_fixture4 import exercise
        result=exercise();self.assertTrue(result['converged'],result);self.assertLess(result['max_queue'],256,result);self.assertGreater(result['lost_frames'],0)
        (OUT/'large_synthetic_flow_check.json').write_text(json.dumps(result,indent=2))
    def test_supervisor_callbacks_not_shadowed_by_global_data(self):
        tree=ast.parse((Path(__file__).parent/'run4.py').read_text());functions={n.name for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))};assigned=set()
        def visit(n):
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Lambda)):return
            if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store):assigned.add(n.id)
            for c in ast.iter_child_nodes(n):visit(c)
        visit(tree);self.assertFalse(functions&assigned,functions&assigned);self.assertIn('sample_metrics',functions)
    def test_wire_is_serialized_and_latency_bounded(self):
        rx=[];logs=[];w=Wire(125000,.1,0,7,lambda s,d,m:rx.append((w.now,m)),lambda **v:logs.append(v));m=dict(kind='test',v=list(range(1000)));w.send('a','b',m)
        m['v'][0]=999
        for i in range(800):w.tick(i*.002)
        self.assertEqual(len(rx),1);self.assertEqual(rx[0][1]['v'][0],0);self.assertGreaterEqual(rx[0][0],.1)
        tx=[v for v in logs if v['event']=='TX'];self.assertTrue(all(b['wall']+1e-9>=a['serialization_end'] for a,b in zip(tx,tx[1:])));self.assertEqual(sum(v['bytes'] for v in tx),w.stats['a->b']['wire_bytes'])
    def test_blackout_delivers_nothing_and_recovers(self):
        rx=[];w=Wire(125000,.1,0,7,lambda *v:rx.append(v));w.send('a','b',dict(kind='x'));w.tick(0);w.set_down(True)
        for i in range(1,30):w.tick(i*.1);w.send('a','b',dict(kind='x'))
        self.assertFalse(rx);w.set_down(False);w.send('a','b',dict(kind='recovered'))
        for i in range(30,40):w.tick(i*.1)
        self.assertTrue(any(v[2]['kind']=='recovered' for v in rx));self.assertGreater(w.stats['a->b']['outage_frames'],0)
    def test_loss_seed_reproducible(self):
        def run():
            rx=[];w=Wire(125000,.1,.05,12,lambda *m:rx.append(m))
            for j in range(100):w.send('a','b',dict(kind='x',j=j))
            for j in range(5000):w.tick(j*.002)
            return rx,dict(w.stats)
        a,b=run(),run();self.assertEqual(a,b);self.assertGreater(a[1]['a->b']['lost_frames'],0)
    def test_atomic_missing_chunk_does_not_clear(self):
        a=MapStore('trial');b=MapStore('trial');old=message();d=a.local(old);b.receive_manifest('a',d);self.assertFalse(b.maps)
        for h,rows in a.cas.items():b.receive_chunk(h,rows)
        self.assertEqual(digest(b.maps['robot_1']),digest(old));new=message(2);new['cells'].append([99,99,0,2]);d=a.local(new);b.receive_manifest('a',d)
        self.assertEqual(b.maps['robot_1']['seq'],1)
        for h,rows in a.cas.items():b.receive_chunk(h,rows)
        self.assertEqual(digest(b.maps['robot_1']),digest(new))
    def test_duplicate_stale_and_wrong_boot(self):
        a=MapStore('trial');b=MapStore('trial');d=a.local(message(2));b.receive_manifest('a',d)
        for h,rows in a.cas.items():b.receive_chunk(h,rows)
        before=digest(b.maps);b.receive_manifest('a',d);b.receive_manifest('a',a.local(message(1)));bad=copy.deepcopy(d);bad['meta']['boot']='old';b.receive_manifest('a',bad)
        self.assertEqual(before,digest(b.maps));self.assertGreater(b.counts['invalid_identity'],0)
    def test_corrupt_chunk_rejected(self):
        b=MapStore('trial');b.receive_chunk('wrong',[[0,0,0,1]]);self.assertFalse(b.cas);self.assertEqual(b.counts['bad_hash'],1)
    def test_source_frame_resolution_rejected(self):
        for key,val in [('frame','bad'),('resolution',.4),('source','robot_3'),('state_method','point_query')]:
            a=MapStore('trial');m=message();m[key]=val
            with self.assertRaises(ValueError):a.local(m)
    def test_unchanged_map_reuses_chunks(self):
        a=MapStore('trial');d=a.local(message());hashes=set(d['tiles'].values());d2=a.local(message(2));self.assertEqual(hashes,set(d2['tiles'].values()))
    def test_new_manifest_does_not_starve_pending(self):
        a=MapStore('trial');b=MapStore('trial');d1=a.local(message());b.receive_manifest('a',d1);d2=a.local(message(2));b.receive_manifest('a',d2)
        for h,rows in list(a.cas.items()):b.receive_chunk(h,rows)
        self.assertEqual(b.maps['robot_1']['seq'],2)
    def test_task_owner_change_requires_release_proof(self):
        r=TaskReplica('trial');t=dict(owner='robot_1',epoch=1,state='ACTIVE');self.assertTrue(r.apply(dict(boot='trial',revision=1,table={'t':t})))
        other=dict(owner='robot_2',epoch=2,state='COMMITTED');self.assertFalse(r.apply(dict(boot='trial',revision=2,table={'t':other})))
        other.update(release_ack_epoch=1,previous_owner_stopped=True);self.assertTrue(r.apply(dict(boot='trial',revision=2,table={'t':other})))
    def test_old_epoch_and_same_revision_conflict_rejected(self):
        r=TaskReplica('trial');r.apply(dict(boot='trial',revision=4,table={'t':dict(owner='robot_2',epoch=2,state='ACTIVE')}))
        self.assertFalse(r.apply(dict(boot='trial',revision=4,table={})));self.assertFalse(r.apply(dict(boot='trial',revision=5,table={'t':dict(owner='robot_1',epoch=1,state='ACTIVE')})))
    def test_terminal_tombstone_survives_empty_table(self):
        r=TaskReplica('trial');r.apply(dict(boot='trial',revision=1,table={'t':dict(owner='robot_1',epoch=1,state='DONE')}));r.apply(dict(boot='trial',revision=2,table={}))
        self.assertFalse(r.apply(dict(boot='trial',revision=3,table={'t':dict(owner='robot_1',epoch=1,state='ACTIVE')})))
    def test_two_hop_map_loss_recovery_exact(self):
        stores={};last={};now=[0.];w=None
        def need(receiver,sender,hashes):
            missing=[]
            for h in hashes:
                k=(receiver,sender,h)
                if now[0]-last.get(k,-99)>.7:last[k]=now[0];missing.append(h)
            if missing:w.send(receiver,sender,dict(kind='NEED',hashes=missing),1)
        for e in ['C','robot_1','robot_2']:stores[e]=MapStore('trial',request=lambda sender,hs,e=e:need(e,sender,hs))
        def receive(src,dst,m):
            if m['kind']=='DIGEST':stores[dst].receive_manifest(src,m['manifest'])
            elif m['kind']=='NEED':
                for h in m['hashes']:
                    if h in stores[dst].cas:w.send(dst,src,dict(kind='CHUNK',hash=h,rows=stores[dst].cas[h]),3)
            else:stores[dst].receive_chunk(m['hash'],m['rows'])
        w=Wire(125000,.1,.05,91,receive)
        m=message();stores['robot_1'].local(m)
        for i in range(12000):
            now[0]=i*.005
            if i%160==0:
                w.send('robot_1','C',dict(kind='DIGEST',manifest=stores['robot_1'].manifests['robot_1']),2)
                if 'robot_1' in stores['C'].maps:w.send('C','robot_2',dict(kind='DIGEST',manifest=stores['C'].manifests['robot_1']),2)
                for e in stores:
                    for source in list(stores[e].pending):stores[e].try_apply(source)
            w.tick(now[0])
        self.assertEqual(digest(stores['robot_2'].maps['robot_1']),digest(m));self.assertGreater(sum(v['lost_frames'] for v in w.stats.values()),0)
    def test_control_priority_precedes_map_backlog(self):
        rx=[];w=Wire(125000,0,0,2,lambda s,d,m:rx.append(m));w.send('a','b',dict(kind='map',cells=list(range(10000))),3);w.send('a','b',dict(kind='heartbeat'),0)
        for i in range(1000):w.tick(i*.002)
        self.assertEqual(rx[0]['kind'],'heartbeat')
    def local_agent(self,case):
        from team4 import Agent
        class Client:
            def __init__(self):self.done=False;self.code=2
            def terminal(self):return self.done
            def status(self):return self.code
        class Local(Agent):
            def goal(self,path):self.sent=path;self.permit(True)
            def stop(self,purpose):
                self.permit(False);self.phase='STOPPING';self.stop_purpose=purpose;self.stop_started=self.team.now;self.ctx['motions'][self.r].done=True;self.ctx['stops'][self.r].done=True
        clock=[0.];c=Client();s=Client();s.code=3
        ctx=dict(state={'robot_1':dict(pose=(1.,0,0,0,0,0,1),last_odom_wall=time.monotonic(),last_cloud_wall=time.monotonic())},permissions={'robot_1':True},motions={'robot_1':c},stops={'robot_1':s},clock_s=lambda:clock[0])
        net=types.SimpleNamespace(ctx=ctx,boot='trial',now=0.,case=case,log=lambda **v:None,stores={'robot_1':types.SimpleNamespace(maps={'robot_1':dict(seq=1),'robot_2':dict(seq=1)})})
        a=Local(net,'robot_1');a.task=dict(id='t',owner='robot_1',state='ACTIVE',epoch=1,path=[(0.,0),(1.,0),(2.,0)],start_pose=(0.,0),resume_generation=0,map_epochs=[['robot_1',1],['robot_2',1]])
        a.phase='ACTIVE';a.progress_goal=(2,0);a.best_distance=1;a.progress_wall=0;a.last_hb=0;net.now=3;a.step();a.step();clock[0]=3;a.step();return a,net
    def test_expired_heartbeat_stop_then_generation_fence(self):
        a,net=self.local_agent('C3_blackout_30s');self.assertEqual(a.phase,'PAUSED');self.assertFalse(a.ctx['permissions'][a.r]);a.last_hb=net.now
        t=copy.deepcopy(a.task);a.replica.apply(dict(boot='trial',revision=1,table={'t':t}));a.step();self.assertEqual(a.phase,'PAUSED')
        t['resume_generation']=1;a.replica.apply(dict(boot='trial',revision=2,table={'t':t}));a.step();self.assertEqual(a.phase,'ACTIVE');self.assertTrue(a.ctx['permissions'][a.r])
    def test_range_recovery_only_uses_precommitted_reverse(self):
        a,net=self.local_agent('C2_range_reunion');self.assertEqual(a.phase,'RETURN_READY');a.step();self.assertEqual(a.phase,'RETURNING');self.assertEqual(tuple(a.sent[-1]),(0.,0));self.assertTrue(all(tuple(p) in [(0.,0),(1.,0)] for p in a.sent))
if __name__=='__main__':
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests));OUT.mkdir(exist_ok=True,parents=True);(OUT/'offline_checks.json').write_text(json.dumps(dict(passed=r.wasSuccessful(),tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),new_simulations_started=0,native_map_replay=False),indent=2));raise SystemExit(0 if r.wasSuccessful() else 1)
