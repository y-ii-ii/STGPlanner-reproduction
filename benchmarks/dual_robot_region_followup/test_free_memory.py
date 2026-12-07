import unittest,copy,math
from free_memory import ObservedFreeMemory
from traffic import TrafficController,free_reverse,free_footprint

def grid(stamp=0,values=None,origin=(-3.,-3.),res=.15,width=40,height=40):
 return dict(frame='world',stamp=stamp,resolution=res,origin=list(origin),width=width,height=height,data=values if values is not None else [0]*(width*height),fresh=True)
def hole(g):
 d=copy.deepcopy(g)
 for y in range(d['height']):
  for x in range(d['width']):
   if math.hypot(d['origin'][0]+(x+.5)*d['resolution'],d['origin'][1]+(y+.5)*d['resolution'])<1.5:d['data'][y*d['width']+x]=-1
 return d
class Memory(unittest.TestCase):
 def test_unknown_never_becomes_free_without_observation(self):
  g=grid(values=[-1]*1600);m=ObservedFreeMemory();a=m.update(g,(0,0));self.assertEqual(a['data'],g['data']);self.assertEqual(a['history_restored_unknown_cells'],0)
 def test_rolling_origin_preserves_only_fully_certified_world_area(self):
  m=ObservedFreeMemory();m.update(grid(),(0,0));g=hole(grid(20,origin=(-2.965,-2.965)));before=copy.deepcopy(g);a=m.update(g,(0,0));self.assertTrue(free_reverse(a,(0,0,0)));self.assertGreater(a['history_restored_unknown_cells'],0);self.assertEqual(g,before)
  for x,y,stamp,frame_id in a['history_certificates']:
   f=next(v for v in a['certificate_frames'] if v['certificate_frame_id']==frame_id);self.assertTrue(m.covered_free(f,x*.1,y*.1,(x+1)*.1,(y+1)*.1));self.assertLessEqual(a['stamp']-stamp,300)
 def test_current_occupied_always_wins(self):
  m=ObservedFreeMemory();m.update(grid());g=hole(grid(10));g['data'][20*40+20]=100;a=m.update(g,(0,0));self.assertEqual(a['data'][20*40+20],100);self.assertFalse(free_footprint(a,(0,0,0)))
 def test_occupied_then_unknown_cannot_reuse_prior_free(self):
  m=ObservedFreeMemory();m.update(grid());g=grid(1);g['data'][20*40+20]=100;m.update(g);g['stamp']=2;g['data'][20*40+20]=-1;a=m.update(g,(0,0));self.assertEqual(a['data'][20*40+20],-1)
 def test_expired_evidence_is_not_fresh_free(self):
  m=ObservedFreeMemory();m.update(grid());a=m.update(hole(grid(301)),(0,0));self.assertFalse(free_footprint(a,(0,0,0)));self.assertEqual(a['history_restored_unknown_cells'],0)
 def test_certificates_are_not_point_samples_across_barrier(self):
  g=grid();g['data'][20*40+20]=100;m=ObservedFreeMemory();m.update(g);new=hole(grid(1,origin=(-2.925,-2.925)));a=m.update(new,(0,0));self.assertFalse(free_footprint(a,(0,0,0)))
 def test_wrong_frame_resets_history(self):
  m=ObservedFreeMemory();m.update(grid());g=grid(1);g['frame']='robot_2/map';m.update(g);a=m.update(hole(grid(2)),(0,0));self.assertEqual(a['history_restored_unknown_cells'],0)
 def test_backward_clock_fails_closed(self):
  m=ObservedFreeMemory();m.update(grid(10));a=m.update(hole(grid(9)),(0,0));self.assertEqual(a['history_restored_unknown_cells'],0)
 def test_bounded_retreat_uses_history_when_current_has_self_hole(self):
  m=ObservedFreeMemory();m.update(grid());raw=hole(grid(25));a=m.update(raw,(0,0));poses=[(0,0,0),(1,0,math.pi)];c=TrafficController(margin=.35);c.select(25,poses,[(0,0),(0,0)],grids=[a,a]);cmd,info=c.select(26,poses,[(0,0),(0,0)],grids=[a,a]);self.assertEqual(info['mode'],'RETREAT');self.assertTrue(any(v<0 for v,w in cmd));self.assertGreaterEqual(info['predicted_clearance_lower_m'],.24)
 def test_coarse_backfill_sources_stay_bounded_and_observed(self):
  from region_allocator import LeaderSupportAllocator,WIDTH,HEIGHT,TILE,OX,OY,N
  from test_regions import catalog
  points=[[OX+x*4+.2,OY+y*4+.2] for x in range(WIDTH*3) for y in range(HEIGHT*3)];cs={r:catalog(r,1,[],points) for r in [1,2]}
  for c in cs.values():c['source_quantization_m']=4;c['frontier_counts']=[1]*N
  o=LeaderSupportAllocator();o.step(cs,1,{1:[0,0],2:[-2,0]},{},{});self.assertEqual(len(o.source_points()),1188);self.assertFalse(o.rescue)
 def test_cost_advantage_handover_and_leader_wait_preserve_job(self):
  from region_allocator import LeaderSupportAllocator,key
  from test_regions import catalog
  t=key(25,5);cs={1:catalog(1,1,[(t,25,5,40)],[[25,5]]),2:catalog(2,1,[(t,25,5,4)],[[25,5]])};g={1:dict(tile=t,target=[25,5],remaining_m=45,route_prefix=[[5,5],[25,5]])};o=LeaderSupportAllocator();self.assertEqual(o.step(cs,1,{1:[5,5],2:[20,5]},{},g),{t:2});self.assertTrue(any(e['kind']=='COST_ADVANTAGE_HANDOVER' for e in o.events));g[1]=None
  for c in cs.values():c['stamp']=3
  self.assertEqual(o.step(cs,3,{1:[5,5],2:[20,5]},{},g),{t:2});self.assertNotEqual(o.jobs[t]['state'],'OBSERVED_CLEAR')
 def test_local_mask_preserves_external_obstacles_and_does_not_clear_space(self):
  import sys,numpy as np
  from pathlib import Path
  sys.path.insert(0,str(Path(__file__).parent.parent/'dual_robot_s2'));from map_core import peer_keep
  points=np.array([[2.,0.,.5],[3.,0.,.5],[2.,2.,.5],[2.,0.,2.]])
  keep,fresh=peer_keep(points,dict(stamp=1.,position=[2,0,0],yaw=0),1.)
  self.assertTrue(fresh);self.assertEqual(keep.tolist(),[False,True,True,True]);self.assertTrue(np.array_equal(points[keep],np.array([[3.,0.,.5],[2.,2.,.5],[2.,0.,2.]])))
 def test_scoring_cloud_function_unchanged_and_memory_confined_to_retreat(self):
  import ast
  from pathlib import Path
  root=Path('/mnt/d/STGPlanner');current=Path(__file__).parent/'run.py';old=root/'benchmarks/results/region_opt_scene4_20261103_03_dual/implementation/run.py'
  def fn(path,name):
   text=path.read_text();node=next(n for n in ast.walk(ast.parse(text)) if isinstance(n,ast.FunctionDef) and n.name==name);return ast.get_source_segment(text,node)
  self.assertEqual(fn(current,'cloud_cb'),fn(old,'cloud_cb'));self.assertIn('g=traffic_grids.get(r)',fn(current,'command_gate'));self.assertIn('allocator.can_execute',fn(current,'command_gate'))
 def test_nearby_blocking_peer_can_accept_shorter_same_region_task(self):
  from region_allocator import LeaderSupportAllocator,key
  from test_regions import catalog
  t=key(0,8);cs={1:catalog(1,1,[(t,0,8,8)],[[0,8]]),2:catalog(2,1,[(t,0,8,7.3)],[[0,8]])};g={1:dict(tile=t,target=[0,8],remaining_m=10,route_prefix=[[0,0],[0,10]])};o=LeaderSupportAllocator();self.assertEqual(o.step(cs,1,{1:[0,0],2:[0,1.4]},{},g),{t:2});e=next(e for e in o.events if e['kind']=='COST_ADVANTAGE_HANDOVER');self.assertTrue(e['blocking_peer']);self.assertEqual(e['handover_margin_m'],.5)
if __name__=='__main__':unittest.main()
