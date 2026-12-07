import unittest,json,math,time
from pathlib import Path
from traffic import *
from progress import *
class Recovery(unittest.TestCase):
 def test_recorded29_mutual_hold_samples_unlock(self):
  f=Path('/mnt/d/STGPlanner/codex/outputs/dual_robot_stg_restore_20261030/trial_04_readonly_hold_observation.json');data=json.loads(f.read_text())
  for row in data['samples']:
   states=list(row['robots'].values());poses=[(s['position'][0],s['position'][1],s['yaw']) for s in states];cmd=[tuple(s['raw']) for s in states]
   admitted,info=TrafficController().select(0,poses,cmd)
   self.assertTrue(any(abs(v)>.1 for v,w in admitted));self.assertGreaterEqual(info['predicted_clearance_lower_m'],.24)
   self.assertIn(info['mode'],['BOTH','YIELD'])
 def test_crossing_priority_admission(self):
  poses=[(-2,0,0),(0,-2,math.pi/2)];cmd,meta=TrafficController().select(0,poses,[(2,0),(2,0)])
  self.assertEqual(meta['mode'],'YIELD');self.assertEqual(cmd[1],(0.,0.));self.assertGreaterEqual(swept_clearance(poses,cmd),.24)
 def test_parallel_clear_motion(self):
  cmd,meta=TrafficController().select(0,[(0,0,0),(0,3,0)],[(2,0),(2,0)]);self.assertEqual(meta['mode'],'BOTH')
 def test_head_on_requires_observed_reverse(self):
  poses=[(0,0,0),(1.3,0,math.pi)];grid=dict(frame='world',resolution=.2,origin=[-10,-10],width=100,height=100,data=[0]*10000,fresh=True)
  controller=TrafficController();controller.select(0,poses,[(2,0),(2,0)],grids=[grid,grid]);cmd,meta=controller.select(1,poses,[(2,0),(2,0)],grids=[grid,grid])
  self.assertEqual(meta['mode'],'RETREAT');self.assertTrue(any(v<0 for v,w in cmd));self.assertGreaterEqual(meta['predicted_clearance_lower_m'],.24)
 def test_unknown_or_stale_rear_fails_closed(self):
  poses=[(0,0,0),(1.3,0,math.pi)]
  for data,fresh in [([-1]*10000,True),([0]*10000,False)]:
   grid=dict(frame='world',resolution=.2,origin=[-10,-10],width=100,height=100,data=data,fresh=fresh);c=TrafficController();c.select(0,poses,[(2,0),(2,0)],grids=[grid,grid]);cmd,meta=c.select(1,poses,[(2,0),(2,0)],grids=[grid,grid]);self.assertFalse(any(abs(v)>.01 for v,w in cmd));self.assertEqual(meta['mode'],'HOLD_REPLAN')
 def test_rotating_footprint_obstacle(self):
  grid=dict(frame='world',resolution=.1,origin=[-2,-2],width=40,height=40,data=[0]*1600,fresh=True);grid['data'][20*40+24]=100
  self.assertFalse(free_footprint(grid,(0,0,0)));self.assertFalse(free_reverse(dict(grid,data=[-1]*1600),(0,0,0)))
 def test_safety_against_unexpected_peer_stop(self):
  p=[(0,0,0),(2,0,0)];cmd,m=TrafficController().select(0,p,[(2,0),(2,0)]);self.assertGreaterEqual(swept_clearance(p,cmd),.24)
  for i in range(2):
   one=[(0,0),(0,0)];one[i]=cmd[i];self.assertGreaterEqual(swept_clearance(p,one),.24)
 def test_recorded_oscillation_reports_stall(self):
  tracker=ProgressTracker();self.assertIsNone(tracker.update(0,(8.2,43),2.1))
  for t in range(1,13):self.assertIsNone(tracker.update(t,(8.2,43),2.1+.1*math.sin(t)))
  self.assertEqual(tracker.update(13,(8.2,43),2.2),'EXECUTION_STALL')
 def test_detour_route_progress_not_euclidean(self):
  points=[(0,0),(-2,0),(-2,4),(4,4),(4,0)];a=route_remaining((0,0),points);b=route_remaining((-1,0),points);self.assertGreater(math.dist((-1,0),(4,0)),math.dist((0,0),(4,0)));self.assertLess(b,a)
  tracker=ProgressTracker();tracker.update(0,(4,0),a);self.assertIsNone(tracker.update(10,(4,0),b));self.assertIsNone(tracker.update(20,(4,0),b-1))
 def test_traffic_wait_is_not_bad_frontier(self):
  tracker=ProgressTracker();tracker.update(0,(8,4),10,True);self.assertEqual(tracker.update(9,(8,4),10,True),'TRAFFIC_WAIT')
 def test_self_intersection_does_not_fake_finished_loop(self):
  path=[(0,0),(1,0),(1,1),(0,0),(0,-1)];expected=3+math.sqrt(2)
  self.assertAlmostEqual(route_remaining((0,0),path),expected)
 def test_moving_peer_braking_is_not_instant_stop(self):
  p=[(0,0,0),(6.2,0,math.pi)];cmd,m=TrafficController().select(0,p,[(2,0),(2,0)],current=[(2,0),(2,0)])
  self.assertNotEqual(cmd,[(2,0),(2,0)]);self.assertGreater(braking_uncertainty([(2,0),(2,0)],cmd),0);self.assertGreaterEqual(m['predicted_clearance_lower_m'],.24)
if __name__=='__main__':unittest.main()
