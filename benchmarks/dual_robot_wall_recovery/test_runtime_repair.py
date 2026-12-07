import unittest,json,copy,xml.etree.ElementTree as E
from pathlib import Path
from launch_layout import split_execution
from mobility import MobilityMonitor
from static_guard import StaticObstacleGuard
class RuntimeRepair(unittest.TestCase):
 def test_executor_and_sensing_survive_planning_stack_exit(self):
  p=Path('/mnt/d/STGPlanner/benchmarks/results/region_followup_scene4_20261104_04_dual/frozen/stack.launch');root=E.parse(p).getroot();before={g.get('ns'):{n.get('name'):E.tostring(n) for n in g.findall('node')} for g in root.findall('group')};execution=split_execution(root)
  for g in root.findall('group'):self.assertEqual([n.get('name') for n in g.findall('node')],['topo_planner_node'])
  for g in execution.findall('group'):
   names=[n.get('name') for n in g.findall('node')];self.assertIn('path_execution_node',names);self.assertIn('sensor_to_world',names);self.assertIn('pathFollower',names);self.assertNotIn('topo_planner_node',names)
   for n in g.findall('node'):self.assertEqual(E.tostring(n),before[g.get('ns')][n.get('name')])
 def test_stationarity_survives_goal_handover_but_recovery_is_bounded(self):
  m=MobilityMonitor();self.assertFalse(m.recovery_allowed(0,(0,0,0),True));self.assertFalse(m.recovery_allowed(7,(.05,0,0),True));self.assertTrue(m.recovery_allowed(8,(.05,0,0),True));self.assertTrue(m.recovery_allowed(9,(.05,0,0),True));self.assertFalse(m.recovery_allowed(10.1,(.05,0,0),True));self.assertFalse(m.recovery_allowed(18,(.05,0,0),False));self.assertTrue(m.recovery_allowed(18,(.05,0,0),True))
 def test_real_translation_resets_stationarity(self):
  m=MobilityMonitor();m.recovery_allowed(0,(0,0,0),True);self.assertFalse(m.recovery_allowed(9,(.3,0,0),True));self.assertFalse(m.recovery_allowed(16,(.3,0,0),True))
 def test_recorded_support_stall_can_rotate_away_but_not_toward_buffer(self):
  r=Path('/mnt/d/STGPlanner');g=json.loads((r/'benchmarks/results/region_followup_scene4_20261104_04_dual/final_execution_grid_robot_2.json').read_text());g['fresh']=True;d=json.loads((r/'codex/outputs/dual_robot_runtime_repair_20261104/last_stall_footprint_diagnosis.json').read_text())[1];a=StaticObstacleGuard();self.assertEqual(a.recovery(1,d['pose'],g),(0.,.3));self.assertFalse(a.safe(1,d['pose'],(0.,-.3),g))
 def test_inferred_positive_gap_deadband_has_outward_escape(self):
  r=Path('/mnt/d/STGPlanner');d=json.loads((r/'codex/outputs/dual_robot_runtime_repair_20261104/trial01_stall_analysis_live.json').read_text());g=json.loads((r/'benchmarks/results/runtime_repair_scene4_20261104_01_dual/recovery_grids'/d['snapshot']).read_text());g['fresh']=True;a=StaticObstacleGuard();before=list(g['data']);self.assertTrue(a.safe(1,d['pose'],(0.,-.3),g));self.assertFalse(a.safe(1,d['pose'],(0.,.3),g));self.assertEqual(a.recovery(1,d['pose'],g),(0.,-.3));self.assertEqual(before,g['data'])
 def test_missing_or_stale_observation_does_not_allow_recovery(self):
  self.assertEqual(StaticObstacleGuard().recovery(0,(0,0,0),None),(0.,0.))
if __name__=='__main__':unittest.main()
