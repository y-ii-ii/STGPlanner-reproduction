import unittest,ast
from pathlib import Path
HERE=Path(__file__).parent
class Acceptance(unittest.TestCase):
 def expression(self):
  s=(HERE/'run.py').read_text()
  node=next(n for n in ast.walk(ast.parse(s)) if isinstance(n,ast.Assign) and 'local_registered_filter_active' in ast.get_source_segment(s,n))
  return compile(ast.Expression(node.value),'<actual-acceptance>','eval')
 def evaluate(self,names,frames=1):
  return eval(self.expression(),dict(r='robot_1',local_filter_stats={'robot_1':{'frames':frames}},subscribers={'/robot_1/team/registered_point_cloud':['/robot_1/'+n for n in names]}))
 def test_real_consumers_pass_without_path_follower(self):self.assertTrue(self.evaluate(['topo_planner_node','terrainAnalysis','localPlanner']))
 def test_no_frames_rejected(self):self.assertFalse(self.evaluate(['topo_planner_node','terrainAnalysis','localPlanner'],0))
 def test_missing_native_consumer_rejected(self):self.assertFalse(self.evaluate(['terrainAnalysis','localPlanner']))
 def test_missing_terrain_consumer_rejected(self):self.assertFalse(self.evaluate(['topo_planner_node','localPlanner']))
 def test_missing_local_planner_rejected(self):self.assertFalse(self.evaluate(['topo_planner_node','terrainAnalysis']))
 def test_actual_deployed_path_follower_does_not_subscribe_to_cloud(self):
  s=Path('/opt/stgplanner/dual_robot_s1_ws/src/local_planner/src/pathFollower.cpp').read_text();self.assertNotIn('registered_scan',s);self.assertIn('subscribe<nav_msgs::Path>',s)
if __name__=='__main__':unittest.main()
