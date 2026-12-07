import unittest,copy
from region_allocator import *
from test_regions import catalog
class LeaderSupport(unittest.TestCase):
 def fixture(self):
  a,b=key(5,5),key(25,5);p=[[5,5],[25,5]];c={1:catalog(1,1,[(a,5,5,2),(b,25,5,20)],p),2:catalog(2,1,[(a,5,5,10),(b,25,5,4)],p)}
  goals={1:dict(target=[5,40],tile=key(5,40),route_prefix=[[5,5],[5,25]],remaining_m=35),2:None}
  return a,b,c,goals
 def step(self,o,c,t,g):return o.step(c,t,{1:[5,5],2:[0,0]},{1:0,2:0},g)
 def test_primary_mission_has_no_one_region_lease(self):
  a,b,c,g=self.fixture();original=copy.deepcopy(c);o=LeaderSupportAllocator();self.assertEqual(self.step(o,c,1,g),{b:2});self.assertEqual(c,original);self.assertFalse(o.rescue);self.assertNotIn(1,o.owners.values())
 def test_no_leader_route_means_support_waits(self):
  a,b,c,g=self.fixture();g[1]=None;o=LeaderSupportAllocator();self.assertEqual(self.step(o,c,1,g),{});self.assertFalse(o.rescue)
 def test_candidate_on_native_route_is_excluded(self):
  t=key(5,20);c={r:catalog(r,1,[(t,5,20,4)],[[5,20]]) for r in [1,2]};_,_,_,g=self.fixture();o=LeaderSupportAllocator();self.assertEqual(self.step(o,c,1,g),{})
 def test_separate_parallel_branch_no_longer_removed_by_five_metre_band(self):
  t=key(8,20);c={r:catalog(r,1,[(t,8,20,4)],[[8,20]]) for r in [1,2]};_,_,_,g=self.fixture();o=LeaderSupportAllocator();self.assertEqual(self.step(o,c,1,g),{t:2})
 def test_same_route_and_same_endpoint_remain_excluded(self):
  for x,y in [(6,20),(5,39)]:
   t=key(x,y);c={r:catalog(r,1,[(t,x,y,4)],[[x,y]]) for r in [1,2]};_,_,_,g=self.fixture();o=LeaderSupportAllocator();self.assertEqual(self.step(o,c,1,g),{})
 def test_expensive_follower_is_excluded_by_both_connected_bids(self):
  a,b,c,g=self.fixture();c[2]['bids'][1][3]=1000;g[1]['remaining_m']=10;o=LeaderSupportAllocator();self.assertEqual(self.step(o,c,1,g),{})
 def test_native_leader_conflict_releases_without_completion(self):
  a,b,c,g=self.fixture();c[2]['bids'][1][3]=25;o=LeaderSupportAllocator();self.step(o,c,1,g);g[1]['target']=[25,5];g[1]['tile']=b
  for v in c.values():v['stamp']=3
  self.assertEqual(self.step(o,c,3,g),{});self.assertNotEqual(o.jobs[b]['state'],'OBSERVED_CLEAR');self.assertFalse(o.can_execute(2,b,3))
 def test_smaller_advantage_handover_requires_two_new_catalogs(self):
  a,b,c,g=self.fixture();g[1].update(target=[25,5],tile=b,remaining_m=30);c[1]['bids'][1][3]=20;c[2]['bids'][1][3]=17;o=LeaderSupportAllocator()
  self.assertEqual(self.step(o,c,1,g),{});self.assertEqual(self.step(o,c,3,g),{})
  for v in c.values():v['stamp']=3.1
  self.assertEqual(self.step(o,c,3.1,g),{b:2});e=[x for x in o.events if x['kind']=='COST_ADVANTAGE_HANDOVER'];self.assertEqual(len(e),1);self.assertEqual(e[0]['handover_margin_m'],2)
 def test_block_feedback_immediately_revokes_execution_before_next_epoch(self):
  a,b,c,g=self.fixture();o=LeaderSupportAllocator();self.step(o,c,1,g);self.assertTrue(o.can_execute(2,b,1));o.report_blocked(2,b,2,'LEADER_REGION_PRIORITY');self.assertFalse(o.can_execute(2,b,2));self.assertEqual(o.owners[b],2)
 def test_role_metadata_survives_ros_header_sequence_serialization(self):
  from nav_msgs.msg import OccupancyGrid
  import rospy,io
  from rospy.msg import serialize_message
  m=OccupancyGrid();m.header.frame_id='world';m.header.seq=2;m.info.map_load_time=rospy.Time(7,2);m.info.resolution=TILE;m.info.width=WIDTH;m.info.height=HEIGHT;m.info.origin.orientation.w=1.;m.data=[1]*N
  buffer=io.BytesIO();serialize_message(buffer,47,m);n=OccupancyGrid();n.deserialize(buffer.getvalue()[4:]);self.assertEqual(n.header.seq,47);self.assertEqual(n.info.map_load_time.secs,7);self.assertEqual(n.info.map_load_time.nsecs,2);self.assertEqual(n.data,tuple([1]*N))
if __name__=='__main__':unittest.main()
