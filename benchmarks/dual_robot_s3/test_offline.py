import unittest,math,json
from pathlib import Path
from core import *
def message(cells):return {'seq':1,'cells':cells}
class Tests(unittest.TestCase):
    def test_unknown_not_route(self):
        g=ObservedGraph({'r':message([[x,0,0,1] for x in [0,1,2,6,7]])},[-10,10,-10,10]);p,c=g.path(point((0,0)),point((7,0)));self.assertEqual(p,[]);self.assertEqual(c,math.inf)
    def test_obstacle_inflation(self):
        g=ObservedGraph({'r':message([[x,y,0,1] for x in range(-5,6) for y in range(-5,6)]+[[0,0,1,2]])},[-10,10,-10,10]);self.assertNotIn((0,0),g.free);self.assertNotIn((1,1),g.free);self.assertIn((3,0),g.free)
    def test_graph_cost_around_wall(self):
        cells=[[x,y,0,1] for x in range(10) for y in range(10) if not (x==5 and y<8)]
        g=ObservedGraph({'r':message(cells)},[-10,10,-10,10]);p,c=g.path(point((2,2)),point((8,2)));self.assertGreater(c,distance(p[0],p[-1])+1);self.assertTrue(all(key(v) in g.free for v in p))
    def test_no_diagonal_corner_cut(self):
        g=ObservedGraph({'r':message([[0,0,0,1],[1,1,0,1]])},[-10,10,-10,10]);p,c=g.path(point((0,0)),point((1,1)));self.assertEqual(p,[])
    def test_graph_voronoi_tie_and_unreachable(self):
        tasks=[dict(id='a',key=(1,1),gateway=(-1,0)),dict(id='b',key=(2,2),gateway=(1,0))];costs={'robot_1':{(1,1):4},'robot_2':{(1,1):4,(2,2):8}}
        self.assertEqual(allocate(tasks,costs),{'a':'robot_1','b':'robot_2'});self.assertEqual(allocate(tasks,costs,'static')['a'],'robot_1')
    def test_hysteresis(self):
        task=dict(id='a',key=(0,0),gateway=(0,0));self.assertEqual(allocate([task],{'robot_1':{(0,0):4},'robot_2':{(0,0):4.5}},sticky={'a':'robot_2'})['a'],'robot_2')
    def test_lost_release_ack_no_double_commit(self):
        p=Ownership();e=p.assign(dict(id='a'),'robot_1');p.activate('a','robot_1',e);p.release('a','robot_1',e)
        with self.assertRaises(ValueError):p.assign(dict(id='a'),'robot_2')
        with self.assertRaises(ValueError):p.ack_stop('a','robot_1',e,False)
        p.ack_stop('a','robot_1',e,True);new=p.assign(dict(id='a'),'robot_2');self.assertGreater(new,e);p.activate('a','robot_2',new)
        with self.assertRaises(ValueError):p.activate('a','robot_1',e)
    def test_tombstone_blocks_old_task(self):
        p=Ownership();e=p.assign(dict(id='a'),'robot_1');p.activate('a','robot_1',e);p.complete('a','robot_1',e);p.split('a',['b','c'])
        with self.assertRaises(ValueError):p.assign(dict(id='a'),'robot_2')
    def test_passage_release_requires_evidence(self):
        t=PassageToken();self.assertTrue(t.request('robot_1'));self.assertFalse(t.request('robot_2'))
        with self.assertRaises(ValueError):t.release('robot_1',False)
        t.release('robot_1',True);self.assertTrue(t.request('robot_2'))
    def test_footprints_rotated(self):
        self.assertEqual(polygon_clearance(footprint((0,0,0)),footprint((.2,0,1.57))),0);self.assertAlmostEqual(polygon_clearance(footprint((0,0,0)),footprint((2,0,0))),1.3)
    def test_intent_conflict(self):
        self.assertTrue(paths_conflict([(-2,0),(0,0),(2,0)],[(2,0),(0,0),(-2,0)]));self.assertFalse(paths_conflict([(-2,0),(2,0)],[(-2,3),(2,3)]))
    def test_continuous_pose_connector_no_tiny_reversal(self):
        start=(-1.2,-6.);path=[(-1.4,-5.8),(-1.,-5.8),(-.6,-5.8),(-.2,-5.8)]
        free={key((start[0]+(path[1][0]-start[0])*i/100,start[1]+(path[1][1]-start[1])*i/100)) for i in range(101)}
        self.assertEqual(controller_route(start,path,free),path[1:]);self.assertEqual(controller_route(start,path,set()),path)
if __name__=='__main__':
    import sys
    name='offline_checks_connector_revision.json' if '--revision' in sys.argv else 'offline_checks.json'
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests));Path('/mnt/d/STGPlanner/codex/outputs/dual_robot_s3_20261029',name).write_text(json.dumps(dict(passed=r.wasSuccessful(),tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),new_simulations_started=0),indent=2));raise SystemExit(0 if r.wasSuccessful() else 1)
