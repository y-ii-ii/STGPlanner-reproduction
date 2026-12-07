import unittest,math,json
from pathlib import Path
from static_guard import StaticObstacleGuard
from traffic import TrafficController

def grid(points=(),value=0):
 g=dict(frame='world',stamp=1.,fresh=True,resolution=.1,origin=[-6.,-6.],width=120,height=120,data=[value]*14400)
 for x,y in points:g['data'][math.floor((y+6)/.1)*120+math.floor((x+6)/.1)]=100
 return g
class Static(unittest.TestCase):
 def test_open_ground_keeps_speed_cap(self):
  a=StaticObstacleGuard();self.assertEqual(a.choose(0,(0,0,0),(2,0),grid()),(2,0))
 def test_observed_wall_rejects_fast_motion_and_admits_slower(self):
  a=StaticObstacleGuard();g=grid([(2,0)]);self.assertFalse(a.safe(0,(0,0,0),(2,0),g));c=a.choose(0,(0,0,0),(2,0),g);self.assertGreater(c[0],0);self.assertLess(c[0],2);self.assertTrue(a.safe(0,(0,0,0),c,g))
 def test_rotation_checks_full_body_not_center(self):
  a=StaticObstacleGuard();self.assertFalse(a.safe(0,(0,0,0),(0,1),grid([(.5,0)])))
 def test_measured_momentum_included(self):
  a=StaticObstacleGuard();g=grid([(1.6,0)]);self.assertTrue(a.safe(0,(0,0,0),(.2,0),g,(0,0)));self.assertFalse(a.safe(0,(0,0,0),(.2,0),g,(2,0)))
 def test_stale_map_commands_stop(self):
  g=grid();g['fresh']=False;self.assertEqual(StaticObstacleGuard().choose(0,(0,0,0),(2,0),g),(0,0))
 def test_missing_map_stops_but_emergency_zero_is_permitted(self):
  a=StaticObstacleGuard();self.assertFalse(a.safe(0,(0,0,0),(1,0),None));self.assertTrue(a.safe(0,(0,0,0),(0,0),None))
 def test_unknown_not_reclassified_as_observed_free(self):
  g=grid(value=-1);before=list(g['data']);a=StaticObstacleGuard();a.safe(0,(0,0,0),(.5,0),g);self.assertEqual(g['data'],before)
 def test_recorded_collision_command_is_rejected_on_terminal_observation(self):
  root=Path('/mnt/d/STGPlanner/benchmarks/results/region_followup_scene4_20261104_01_dual');g=json.loads((root/'final_execution_grid_robot_1.json').read_text());g['fresh']=True;a=StaticObstacleGuard()
  self.assertFalse(a.safe(0,(32.890398792715615,67.16217554894062,.4982690330985342),(1.5,-1.0471975803375244),g));self.assertEqual(a.last[0]['reason'],'OCCUPIED_OR_WALL_END_BUFFER_SWEEP')
 def test_wall_end_extension_is_bounded_unknown_only(self):
  g=grid([(x,0) for x in [.05,.15,.25,.35,.45]],value=-1);before=list(g['data']);a=StaticObstacleGuard();xx,yy,half=a.occupied(0,g);self.assertGreaterEqual(min(xx),-.45);self.assertLess(min(xx),-.1);self.assertEqual(g['data'],before)
 def test_known_free_gap_and_isolated_hit_are_not_extended(self):
  g=grid([(x,0) for x in [.05,.15,.25,.35,.45]]);a=StaticObstacleGuard();xx,yy,half=a.occupied(0,g);self.assertGreaterEqual(min(xx),0)
  g=grid([(0,0)],value=-1);xx,yy,half=a.occupied(1,g);self.assertEqual(len(xx),1)
 def test_departure_from_extra_buffer_can_escape_without_reducing_body_gap(self):
  # Use a wide grid centered at this robot instead of the helper's fixed extent.
  g=grid([(x, .55) for x in [-.45,-.35,-.25,-.15,-.05,.05,.15,.25,.35,.45]])
  a=StaticObstacleGuard();pose=(0,.05,-.35)
  self.assertTrue(a.safe(0,pose,(0,.3),g));self.assertFalse(a.safe(0,pose,(0,-.3),g))
 def test_actual_body_overlap_has_no_escape_exemption(self):
  g=grid([(0,.25)]);a=StaticObstacleGuard();self.assertFalse(a.safe(0,(0,0,0),(.1,0),g))
 def test_recorded_buffer_stall_has_nonzero_admitted_departure(self):
  p=Path('/mnt/d/STGPlanner/benchmarks/results/region_followup_scene4_20261104_02_dual/static_guard/rejection_016.json');d=json.loads(p.read_text());d['grid']['fresh']=True;a=StaticObstacleGuard();c=a.choose(0,d['pose'],d['proposed'],d['grid'],d['measured']);self.assertGreater(sum(abs(v) for v in c),0)
 def test_recorded_voxel_overlap_allows_only_outward_rotation(self):
  p=Path('/mnt/d/STGPlanner/benchmarks/results/region_followup_scene4_20261104_03_dual/static_guard/rejection_010.json');d=json.loads(p.read_text());d['grid']['fresh']=True;a=StaticObstacleGuard()
  self.assertTrue(a.safe(0,d['pose'],(0,.2),d['grid'],d['measured']));self.assertFalse(a.safe(0,d['pose'],(0,-.2),d['grid'],d['measured']))
 def test_voxel_recovery_does_not_allow_observed_sample_inside_body(self):
  a=StaticObstacleGuard();g=grid([(.15,.15)]);self.assertFalse(a.safe(0,(0,0,0),(0,.2),g))
 def test_peer_and_static_validation_composed(self):
  poses=[(0,0,0),(0,4,0)];g=grid([(2,0)]);a=StaticObstacleGuard();commands=[a.choose(i,poses[i],(2,0),g) for i in range(2)];validate=lambda proposal:all(a.safe(i,poses[i],proposal[i],g) for i in range(2));cmd,info=TrafficController(margin=.35).select(1,poses,commands,grids=[g,g],current=[(0,0),(0,0)],admissible=validate);self.assertTrue(validate(cmd));self.assertGreater(cmd[1][0],0)
 def test_recorded_disappearing_wall_does_not_release_collision_rotation(self):
  root=Path('/mnt/d/STGPlanner/benchmarks/results/runtime_repair_scene4_20261104_03_dual')
  old=json.loads((root/'static_guard/rejection_013.json').read_text())['grid'];new=json.loads((root/'final_execution_grid_robot_1.json').read_text())
  old['fresh']=new['fresh']=True;pose=(2.528771643871447,27.76904215910582,-3.067722329301363);command=(0.,-1.0471975803375244)
  before=list(new['data']);a=StaticObstacleGuard();a.occupied(0,old)
  self.assertFalse(a.safe(0,pose,command,new));self.assertEqual(new['data'],before)
 def test_obstacle_memory_is_source_separate_and_expires(self):
  a=StaticObstacleGuard();old=grid([(0,.25)]);a.occupied(0,old);new=grid();new['stamp']=2.
  self.assertFalse(a.safe(0,(0,0,0),(0,.2),new));self.assertTrue(a.safe(1,(0,0,0),(0,.2),new))
  later=grid();later['stamp']=18.;self.assertTrue(a.safe(0,(0,0,0),(0,.2),later))
if __name__=='__main__':unittest.main()


