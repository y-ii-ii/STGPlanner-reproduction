"""Execution progress, independent of public coverage scores."""
import math
def route_remaining(position,points):
 if not points:return 0.
 if len(points)==1:return math.dist(position,points[0])
 suffix=[0.]*len(points)
 for i in range(len(points)-2,-1,-1):suffix[i]=suffix[i+1]+math.dist(points[i],points[i+1])
 best=(float('inf'),float('inf'));prefix=0.
 for i,(a,b) in enumerate(zip(points,points[1:])):
  if i>0 and prefix>3.:break
  dx=b[0]-a[0];dy=b[1]-a[1];length=math.hypot(dx,dy);t=max(0.,min(1.,((position[0]-a[0])*dx+(position[1]-a[1])*dy)/(length*length))) if length>1e-8 else 0.
  distance=math.hypot(position[0]-a[0]-t*dx,position[1]-a[1]-t*dy);remaining=(1-t)*length+suffix[i+1]
  if distance<best[0]-1e-7 or abs(distance-best[0])<=1e-7 and remaining>best[1]:best=(distance,remaining)
  prefix+=length
 return best[0]+best[1]
class ProgressTracker:
 def __init__(self):self.target=None;self.best=1e9;self.progress_stamp=0.;self.hold_stamp=None;self.last_report=-1e9
 def update(self,now,target,remaining,traffic_hold=False):
  if self.target is None or math.dist(target,self.target)>.8:self.target=tuple(target);self.best=remaining;self.progress_stamp=now;self.hold_stamp=None
  if traffic_hold:
   if self.hold_stamp is None:self.hold_stamp=now
   self.progress_stamp=now
   if now-self.hold_stamp>8 and now-self.last_report>8:self.last_report=now;return 'TRAFFIC_WAIT'
   return None
  self.hold_stamp=None
  if remaining<self.best-.4:self.best=remaining;self.progress_stamp=now
  if now-self.progress_stamp>12 and now-self.last_report>12:self.last_report=now;self.progress_stamp=now;self.best=remaining;return 'EXECUTION_STALL'
  return None
