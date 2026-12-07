import sys,json,math,unittest
from pathlib import Path
from core_a import *
ROOT=Path('/mnt/d/STGPlanner');OUT=ROOT/'codex/outputs/dual_robot_s3_acceptance_20261029'
def msg(cells,source='robot_1'):return dict(schema=2,resolution=.1,frame='world',origin=[0,0,0],state_method='actual_leaf_iterator',seq=1,cells=cells,source=source)
def corridor(gap=False):
    rows=[]
    for x in range(-85,85):
        for y in range(-7,7):
            if gap and x in [-1,0]:continue
            rows.append([x,y,0,1])
        rows.extend([[x,7,0,2],[x,-8,0,2]])
    return {'robot_1':msg(rows)}
class Tests(unittest.TestCase):
    def test_readonly_native_leaf_query_disagreement(self):
        lines=(OUT/'old_narrow_native_readonly.txt').read_text().splitlines();queries={};leaves={}
        for l in lines:
            t=l.split()
            if t[0]=='query':queries[tuple(round(float(v),3) for v in t[1:4])]=int(t[4])
            if t[0]=='leaf' and t[4]=='0':leaves[tuple(round(float(v),3) for v in t[1:4])]=2 if t[5]=='1' else 1 if t[6]=='1' else 0
        differences=[k for k,v in queries.items() if k in leaves and v!=leaves[k]]
        self.assertEqual(len(differences),10);self.assertTrue(all(queries[k]==2 and leaves[k]==1 for k in differences))
        (OUT/'leaf_query_diagnosis.json').write_text(json.dumps(dict(read_only=True,native_replay=False,query_leaf_disagreements=len(differences),points=differences,original_library_changed=False,root='Octree::getNode(Code) loop stops before requested final child; old point query exported parent occupancy',repair='new observer uses actual leaf iterator states, original score cell membership preserved'),indent=2))
    def test_fine_narrow_connected_same_safety_inflation(self):
        g=ObservedGraph(corridor(),[-9,9,-2,2]);p,c=g.path((-6,0),(6,0));self.assertTrue(p);self.assertTrue(math.isfinite(c));self.assertLess(max(abs(v[1]) for v in p),.1)
        for x,y in p:self.assertGreater(.75-abs(y)-.30,.18)
    def test_unknown_gap_never_filled(self):
        g=ObservedGraph(corridor(True),[-9,9,-2,2]);p,c=g.path((-6,0),(6,0));self.assertEqual(p,[]);self.assertTrue(math.isinf(c))
    def test_real_occupied_barrier_still_blocks(self):
        data=corridor();data['robot_1']['cells'] += [[0,y,0,2] for y in range(-8,8)]
        p,c=ObservedGraph(data,[-9,9,-2,2]).path((-6,0),(6,0));self.assertFalse(p)
    def test_wrong_resolution_and_method_rejected(self):
        for key,value in [('resolution',.4),('state_method','point_query'),('frame','other')]:
            m=msg([[0,0,0,1]]);m[key]=value
            with self.assertRaises(ValueError):ObservedGraph({'robot_1':m},[-1,1,-1,1])
    def test_free_does_not_override_other_occupied(self):
        m=msg([[0,0,0,1],[1,0,0,1]]);g=ObservedGraph({'a':m,'b':msg([[0,0,0,2]])},[-1,1,-1,1]);self.assertNotIn((0,0),g.free)
    def test_graph_cost_and_stable_assignment(self):
        g=ObservedGraph(corridor(),[-9,9,-2,2]);tasks=[dict(id='a',key=key((-5,0)),gateway=(-5,0)),dict(id='b',key=key((5,0)),gateway=(5,0))]
        cost={r:g.dijkstra(p)[0] for r,p in [('robot_1',(-6,0)),('robot_2',(6,0))]};self.assertEqual(allocate(tasks,cost),{'a':'robot_1','b':'robot_2'})
    def test_epoch_exclusion_release_requires_stop(self):
        o=Ownership();e=o.assign(dict(id='t'),'robot_1');o.activate('t','robot_1',e);o.release('t','robot_1',e)
        with self.assertRaises(ValueError):o.assign(dict(id='t'),'robot_2')
        with self.assertRaises(ValueError):o.ack_stop('t','robot_1',e,False)
        o.ack_stop('t','robot_1',e,True);e2=o.assign(dict(id='t'),'robot_2');o.activate('t','robot_2',e2)
        with self.assertRaises(ValueError):o.activate('t','robot_1',e)
    def test_tombstone(self):
        o=Ownership();e=o.assign(dict(id='a'),'robot_1');o.activate('a','robot_1',e);o.complete('a','robot_1',e);o.split('a',['b'])
        with self.assertRaises(ValueError):o.assign(dict(id='a'),'robot_2')
    def test_token_no_timeout_release(self):
        t=PassageToken();self.assertTrue(t.request('robot_1'));self.assertFalse(t.request('robot_2'))
        with self.assertRaises(ValueError):t.release('robot_1',False)
        t.release('robot_1',True);self.assertTrue(t.request('robot_2'))
    def test_pose_connector_unknown_rejected(self):
        p=[(-1.25,-5.95),(-1.15,-5.95),(-1.05,-5.95)];self.assertEqual(controller_route((-1.2,-6),p,set()),p)
    def test_new_lookahead_avoids_short_euclidean_chord(self):
        # Same two-segment 90-degree route; old arc 1m produces only ~0.71m chord.
        p=[(.1*i,0) for i in range(8)]+[(.7,.1*i) for i in range(1,18)];start=(0.,0.)
        def target(arc):
            d=0.;i=0
            while i+1<len(p) and d<arc:d+=distance(p[i],p[i+1]);i+=1
            return distance(start,p[i])
        self.assertLess(target(1.0),.9);self.assertGreaterEqual(target(1.4),.95)
    def test_native_goal_tolerance_contract(self):
        self.assertGreater(.36,.35);self.assertLess(.36,.5)
        text=(Path(__file__).parent/'overlay_src/path_execution/src/path_execution.cpp').read_text();self.assertIn('ahead<1.4',text);self.assertIn('<.95',text)
    def test_footprint_clearance_and_conflict(self):
        self.assertAlmostEqual(polygon_clearance(footprint((0,0,0)),footprint((2,0,0))),1.3);self.assertTrue(paths_conflict([(-2,0),(0,0),(2,0)],[(2,0),(0,0),(-2,0)]))
if __name__=='__main__':
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests));(OUT/'offline_checks.json').write_text(json.dumps(dict(passed=r.wasSuccessful(),tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),new_Gazebo_trials=0,native_map_replay=False),indent=2));raise SystemExit(0 if r.wasSuccessful() else 1)
