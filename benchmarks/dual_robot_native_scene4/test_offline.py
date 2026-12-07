import unittest,math
from core import *
class Test(unittest.TestCase):
 def test_prediction_stops_at_endpoint(self):
  v=predicted_velocity((.4,0),0,.6,(1.2,0));self.assertAlmostEqual(v[0],.32)
  self.assertGreaterEqual(closest_approach((3.,0),(.4,0),(0,0),v),1.8-1e-9)
 def test_endpoint_braking(self):
  self.assertEqual(endpoint_speed(0),0.);self.assertEqual(endpoint_speed(100),2.)
  self.assertLess(endpoint_speed(.5),.5);self.assertGreater(endpoint_speed(2),endpoint_speed(1))
 def test_predicted_encounter(self):
  self.assertAlmostEqual(closest_approach((0,0),(5,0),(2,0),(-2,0)),0.)
  self.assertAlmostEqual(closest_approach((0,0),(5,0),(-2,0),(2,0)),5.)
  self.assertAlmostEqual(closest_approach((0,0),(1,1),(0,0),(0,0)),math.sqrt(2))
  self.assertAlmostEqual(closest_approach((-2,0),(0,-2),(2,0),(0,2)),0.)
 def test_union(self):
  r=score_sets({'a':{(0,0),(1,0)},'b':{(1,0),(2,0)}});self.assertAlmostEqual(r['area_m2'],.48);self.assertAlmostEqual(r['overlap_m2'],.16)
 def test_threshold(self):
  self.assertLess(46253*.16,7400.5);self.assertGreaterEqual(46254*.16,7400.5)
 def test_distinct(self):
  b={1:[[0,0,0,1,1],[1,8,0,2,1]],2:[[0,0,0,1,1],[1,8,0,3,1]]};r=assignment(b,{},0,{},[1,2]);self.assertEqual(set(r.values()),{1,2});self.assertEqual(len(r),2)
 def test_unreachable_not_allocated(self):
  b={1:[[0,0,0,2,1]],2:[[1,8,0,3,1]]};self.assertEqual(assignment(b,{},0,{},[1,2]),{0:1,1:2})
 def test_single_all(self):
  self.assertEqual(assignment({1:[[0,0,0,2,1],[1,8,0,3,1]]},{},0,{},[1]),{0:1,1:1})
 def test_rediscovery(self):
  self.assertEqual(assignment({1:[],2:[]},{0:1},10,{0:100},[1,2]),{})
  self.assertEqual(assignment({1:[],2:[[0,0,0,2,1]]},{0:1},20,{0:100},[1,2]),{0:2})
 def test_expiring_hysteresis(self):
  b={1:[[0,0,0,3,1]],2:[[0,0,0,1,1]]};self.assertEqual(assignment(b,{0:1},0,{0:8},[1,2]),{0:1});self.assertEqual(assignment(b,{0:1},9,{0:8},[1,2]),{0:2})
if __name__=='__main__':unittest.main()
