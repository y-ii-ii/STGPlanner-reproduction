"""Verified Old dual02 task preference; original native missions continue on fallback."""
import time
from core import assignment
class NativePreferenceAllocator:
 def __init__(self,clock=time.monotonic):
  self.clock=clock;self.owners={};self.leases={};self.events=[];self.rescue=False;self.rescue_robot=1
 def step(self,catalogs,now,positions,travelled,goals):
  wall=self.clock();fresh={r:c.get('bids',[]) if c.get('schema')==1 and 0<=wall-c.get('_received_wall',-1e9)<5 else [] for r,c in catalogs.items()}
  new=assignment(fresh,self.owners,now,self.leases,[1,2])
  if new!=self.owners:
   for tile,robot in new.items():
    if self.owners.get(tile)!=robot:self.leases[tile]=now+8.
   self.events.append(dict(kind='NATIVE_PREFERENCE_ASSIGNMENT',stamp=now,owners=dict(new)));self.owners=new
  return dict(new)
 def report_blocked(self,robot,region,now,reason):self.events.append(dict(kind='NATIVE_EXECUTION_FEEDBACK',stamp=now,robot=robot,region=region,reason=reason))
 def can_execute(self,robot,region,now):return self.owners.get(region)==robot
 def source_points(self):return []
 def snapshot(self):return dict(policy='verified_old_dual02_native_preference',owners=dict(self.owners),leases=dict(self.leases),rescue=False,jobs={})
 def drain_events(self):out=self.events;self.events=[];return out
