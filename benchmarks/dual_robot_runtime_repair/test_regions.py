import unittest,copy,math,json
from region_allocator import *
def catalog(robot,stamp,items,points=None,zero=False):
 c=dict(schema=2,robot=robot,stamp=stamp,frontier_counts=[0]*N,region_versions=[0]*N,bids=[],source_points=points or [])
 for region,x,y,cost in items:
  c['frontier_counts'][region]=0 if zero else 8;c['region_versions'][region]=0 if zero else 101;c['bids'].append([region,x,y,cost,8,x,y])
 return c
class Regions(unittest.TestCase):
 def fixture(self):
  a,b=key(5,5),key(25,5);points=[[5,5],[25,5]]
  return a,b,{1:catalog(1,1,[(a,5,5,2),(b,25,5,20)],points),2:catalog(2,1,[(a,5,5,10),(b,25,5,4)],points)}
 def step(self,o,c,t):return o.step(c,t,{1:[0,0],2:[-2,0]},{1:0,2:0},{})
 def test_connected_cost_pair(self):
  a,b,c=self.fixture();o=RegionAllocator();self.assertEqual(self.step(o,c,1),{a:1,b:2});self.assertFalse(o.rescue)
 def test_unreachable_is_not_complete_and_handover(self):
  a,b,c=self.fixture();o=RegionAllocator();self.step(o,c,1)
  c[1]['bids']=[x for x in c[1]['bids'] if x[0]!=a]
  for t in [3,5]:
   for v in c.values():v['stamp']=t
   self.step(o,c,t)
  self.assertNotEqual(o.jobs[a]['state'],'OBSERVED_CLEAR');self.assertNotEqual(o.owners.get(a),1)
 def test_zero_requires_two_fresh_robots_and_duration(self):
  a,b,c=self.fixture();o=RegionAllocator();self.step(o,c,1)
  for v in c.values():v['source_points']=[];v['bids']=[];v['frontier_counts']=[0]*N;v['region_versions']=[0]*N;v['stamp']=3
  self.step(o,c,3);self.step(o,c,6);self.assertNotEqual(o.jobs[a]['state'],'OBSERVED_CLEAR')
  for v in c.values():v['stamp']=6.1
  self.step(o,c,6.1);self.assertEqual(o.jobs[a]['state'],'OBSERVED_CLEAR');self.assertFalse(o.source_points())
  _,_,c=self.fixture()
  for v in c.values():v['stamp']=8
  self.step(o,c,8);self.assertEqual(o.jobs[a]['state'],'PENDING');self.assertTrue(any(e['kind']=='REOPENED' for e in o.events))
 def test_one_stale_zero_never_completes(self):
  a,b,c=self.fixture();o=RegionAllocator();self.step(o,c,1)
  for t in [3,5,8,11]:
   c[1]['stamp']=t;c[1]['frontier_counts']=[0]*N;c[1]['source_points']=[]
   self.step(o,{1:c[1]},t)
  self.assertNotEqual(o.jobs[a]['state'],'OBSERVED_CLEAR')
 def test_distinct_ids_close_views_do_not_both_execute(self):
  a,b,c=self.fixture();o=RegionAllocator()
  for v in c.values():v['bids'][1][1:3]=[6,5]
  self.assertEqual(len(self.step(o,c,1)),1)
 def test_blocked_does_not_erase_frontier(self):
  a,b,c=self.fixture();o=RegionAllocator();self.step(o,c,1);o.report_blocked(1,a,2,'EXECUTION_STALL')
  for v in c.values():v['stamp']=3
  self.step(o,c,3);self.assertNotEqual(o.owners.get(a),1);self.assertEqual(o.jobs[a]['count'],8);self.assertNotEqual(o.jobs[a]['state'],'OBSERVED_CLEAR')
 def test_no_score_input_or_unknown_jobs(self):
  o=RegionAllocator();self.step(o,{},0);self.assertTrue(o.rescue);self.assertFalse(o.jobs)
  import inspect
  self.assertNotIn('area_m2',inspect.getsource(RegionAllocator));self.assertNotIn('7790',inspect.getsource(RegionAllocator))
 def test_distant_idle_robot_waits_for_near_busy_peer(self):
  a,b,c=self.fixture();o=RegionAllocator();c[2]['bids']=[x for x in c[2]['bids'] if x[0]==a];self.step(o,c,1)
  # A new adjacent job appears beside the busy leader, far from its follower.
  for v in c.values():v['stamp']=3
  c[1]['bids'][0][3]=1;c[1]['bids'][1][3]=2;c[2]['bids'].append([b,25,5,35,8,25,5]);self.step(o,c,3)
  self.assertNotEqual(o.owners.get(b),2)
 def test_rescue_is_one_robot_and_block_feedback_hands_over(self):
  o=RegionAllocator();self.step(o,{},1);self.assertTrue(o.rescue);self.assertEqual(o.rescue_robot,1);o.report_blocked(1,-1,2,'TRAFFIC_WAIT');self.assertEqual(o.rescue_robot,2)
 def test_larger_margin_still_allows_certified_separating_reverse(self):
  from traffic import TrafficController,swept_clearance
  grid=dict(frame='world',resolution=.2,origin=[-10,-10],width=100,height=100,data=[0]*10000,fresh=True)
  poses=[(0,0,0),(1.,0,math.pi)];c=TrafficController(margin=.35)
  c.select(0,poses,[(0,0),(0,0)],grids=[grid,grid]);cmd,meta=c.select(1,poses,[(0,0),(0,0)],grids=[grid,grid]);self.assertEqual(meta['mode'],'RETREAT');self.assertGreaterEqual(swept_clearance(poses,cmd),.24)
 def test_retreat_requires_observed_space_and_fresh_state(self):
  from traffic import TrafficController
  for fresh,values in [(False,[0]*10000),(True,[-1]*10000)]:
   grid=dict(frame='world',resolution=.2,origin=[-10,-10],width=100,height=100,data=values,fresh=fresh);c=TrafficController(margin=.35);p=[(0,0,0),(1,0,math.pi)];c.select(0,p,[(0,0),(0,0)],grids=[grid,grid]);cmd,meta=c.select(1,p,[(0,0),(0,0)],grids=[grid,grid]);self.assertEqual(cmd,[(0.,0.),(0.,0.)]);self.assertEqual(meta['mode'],'HOLD_REPLAN')
 def test_native_branch_preserved_when_owned(self):
  from pathlib import Path
  s=(Path(__file__).parent/'overlay_src/planner/src/heri_graph_cover_planner/team_regions.cpp').read_text();self.assertIn('team_region_active_=true;team_selected_region_=selected->region;return false;',s);self.assertIn('preservePendingOnSwitch',s)
 def test_exclusive_current_owner_and_rescue(self):
  from pathlib import Path
  s=(Path(__file__).parent/'run.py').read_text();self.assertIn("intent=='OWNED_REGION' and (owners.get(task)!=int(r[-1]) or not allocator.can_execute(int(r[-1]),task,now))",s);self.assertIn("intent=='NATIVE_RESCUE' and (not allocator.rescue or allocator.rescue_robot!=int(r[-1]))",s);self.assertIn('rescue!=last_rescue',s)
if __name__=='__main__':unittest.main()
