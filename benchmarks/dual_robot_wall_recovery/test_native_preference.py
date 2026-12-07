import unittest,json
from pathlib import Path
from native_preference import NativePreferenceAllocator
class NativePreference(unittest.TestCase):
 def test_recorded_old_dual02_auction_sequence_identical(self):
  r=Path('/mnt/d/STGPlanner');rows=[json.loads(x) for x in (r/'benchmarks/results/dual_validate_scene4_20261102_02_dual/assignments.jsonl').read_text().splitlines()];clock=[0.];a=NativePreferenceAllocator(clock=lambda:clock[0])
  for row in rows:
   now=row['stamp'];clock[0]=now;c={int(k):dict(schema=1,bids=v,_received_wall=now) for k,v in row['bids'].items()};self.assertEqual(a.step(c,now,{},{},{}),{int(k):v for k,v in row['owners'].items()})
 def test_no_fresh_catalogue_preserves_native_fallback(self):
  a=NativePreferenceAllocator(clock=lambda:10.);self.assertEqual(a.step({},1,{},{},{}),{});self.assertFalse(a.rescue)
 def test_stale_wall_catalogue_does_not_create_assignment(self):
  a=NativePreferenceAllocator(clock=lambda:10.);c={1:dict(schema=1,bids=[[1,1,1,1,1]],_received_wall=4)};self.assertEqual(a.step(c,5,{},{},{}),{})
 def test_execution_feedback_does_not_cancel_original_mission(self):
  a=NativePreferenceAllocator();a.owners={1:1};a.report_blocked(1,1,8,'STATIC_OBSTACLE');self.assertEqual(a.owners,{1:1});self.assertFalse(a.rescue)
if __name__=='__main__':unittest.main()
