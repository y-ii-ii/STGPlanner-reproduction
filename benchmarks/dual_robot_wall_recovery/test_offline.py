import unittest,math,ast
from pathlib import Path
from core import *
HERE=Path(__file__).resolve().parent
PRIMARY=Path('/mnt/d/STGPlanner/catkin_ws/src/STGPlanner/stgp_planner/planner')
def function(text,name):
 i=text.index(name);start=text.index('{',i);level=1;end=start+1
 while level:
  if text[end]=='{':level+=1
  if text[end]=='}':level-=1
  end+=1
 return text[start:end]
class Test(unittest.TestCase):
 def test_original_planning_body(self):
  rel='src/heri_graph_cover_planner/heri_graph_cover_planner.cpp'
  a=(HERE/'overlay_src/planner'/rel).read_text();b=(PRIMARY/rel).read_text()
  self.assertEqual(function(a,'void HeriGraphCoverPlanner::planning('),function(b,'void HeriGraphCoverPlanner::planning('))
 def test_original_initialize(self):
  rel='src/heri_graph_cover_planner/heri_graph_cover_planner.cpp';a=(HERE/'overlay_src/planner'/rel).read_text();b=(PRIMARY/rel).read_text()
  body=function(a,'void HeriGraphCoverPlanner::Initialize(').replace('  if(applyExecutionRecovery(current_position))return;\n','').replace('  if(applyTeamRegions(current_position))return;\n','').replace('  preferNativeBranch();\n  native_guide_evidence_valid_=false;\n','')
  self.assertEqual(body,function(b,'void HeriGraphCoverPlanner::Initialize('))
 def test_original_callback(self):
  s=(HERE/'overlay_src/planner/src/topo_planner/topo_planner.cpp').read_text();self.assertNotIn('initializeTeam',s)
  self.assertLess(s.index('->updateTopo()'),s.index('planner_->Initialize('));self.assertIn('planner_->planning(',s)
 def test_original_ufomap(self):
  rel='src/perception/ufomap.cpp';a=(HERE/'overlay_src/planner'/rel).read_text().replace('        initializeNativeMapExchange();\n','').replace('        std::lock_guard<std::mutex> frontier_guard(map_mutex_);\n','');self.assertEqual(a,(PRIMARY/rel).read_text())
 def test_remote_keeps_own_state(self):
  s=(HERE/'overlay_src/planner/src/perception/native_map_exchange.cpp').read_text();remote=function(s,'void Ufomap::remotePointCloudOdomCallback(')
  self.assertNotIn('current_sensor_pose_',remote);self.assertNotIn('current_robot_pose_',remote);self.assertNotIn('pointCloudOdomCallback(',remote)
  self.assertIn('map_.insertPointCloud(source_pose.translation()',remote);self.assertIn('if(!enabled||!shared||count!=2)return;',s)
 def test_driver_preserves_segments(self):
  s=(HERE/'run.py').read_text();self.assertIn('goal.paths=copy.deepcopy(paths)',s);self.assertNotIn('endpoint_speed',s);self.assertNotIn('stamp-mapping_last',s);self.assertIn('if time.monotonic()-last_plan<cadence',s);self.assertIn("cadence=1. if state[r]['plan'].get('intent')=='REGION_STANDBY' or (allocator.rescue and allocator.rescue_robot!=int(r[-1])) else manifest['plan_cadence_wall_s']",s)
  self.assertNotIn("meta['epoch']!=epoch",s);self.assertIn("meta.get('iteration')!=i",s)
 def test_ast(self):
  for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
 def test_grid_constants(self):self.assertEqual((TILE,WIDTH,HEIGHT),(4.,36,32))
 def test_prediction(self):
  v=predicted_velocity((.4,0),0,.6,(1.2,0));self.assertAlmostEqual(v[0],.32)
  self.assertGreaterEqual(closest_approach((3.,0),(.4,0),(0,0),v),1.8-1e-9)
 def test_crossing(self):self.assertAlmostEqual(closest_approach((-2,0),(0,-2),(2,0),(0,2)),0.)
 def test_union(self):
  r=score_sets({'a':{(0,0),(1,0)},'b':{(1,0),(2,0)}});self.assertAlmostEqual(r['area_m2'],.48);self.assertAlmostEqual(r['overlap_m2'],.16)
 def test_threshold(self):self.assertLess(46253*.16,7400.5);self.assertGreaterEqual(46254*.16,7400.5)
 def test_distinct(self):
  b={1:[[0,0,0,1,1],[1,4,0,2,1]],2:[[0,0,0,1,1],[1,4,0,3,1]]};r=assignment(b,{},0,{},[1,2]);self.assertEqual(set(r.values()),{1,2});self.assertEqual(len(r),2)
 def test_no_catalog_fallback(self):self.assertEqual(assignment({1:[],2:[]},{0:1},10,{0:100},[1,2]),{})
 def test_unreachable(self):self.assertEqual(assignment({1:[[0,0,0,2,1]],2:[[1,4,0,3,1]]},{},0,{},[1,2]),{0:1,1:2})
 def test_lease(self):
  b={1:[[0,0,0,3,1]],2:[[0,0,0,1,1]]};self.assertEqual(assignment(b,{0:1},0,{0:8},[1,2]),{0:1});self.assertEqual(assignment(b,{0:1},9,{0:8},[1,2]),{0:2})
if __name__=='__main__':unittest.main()
