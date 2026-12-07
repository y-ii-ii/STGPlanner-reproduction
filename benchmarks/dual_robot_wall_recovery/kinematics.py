"""Finite-window odometry velocities; repeated poses do not erase recent motion."""
import math
from collections import deque
class Kinematics:
 def __init__(self):self.samples=deque();self.last_stamp=None;self.cached=(0.,0.)
 def update(self,stamp,pose):
  if self.last_stamp is not None and stamp-self.last_stamp<.019999:return self.cached
  self.last_stamp=stamp;self.samples.append((stamp,tuple(pose)))
  while len(self.samples)>1 and stamp-self.samples[0][0]>.4:self.samples.popleft()
  self.cached=self.velocity();return self.cached
 def velocity(self):
  if len(self.samples)<2:return (0.,0.)
  t,p=self.samples[-1];options=[]
  for s,q in self.samples:
   dt=t-s
   if .08<=dt<=.4:
    v=((p[0]-q[0])*math.cos(p[2])+(p[1]-q[1])*math.sin(p[2]))/dt
    w=math.atan2(math.sin(p[2]-q[2]),math.cos(p[2]-q[2]))/dt
    if math.isfinite(v) and math.isfinite(w):options.append((v,w))
  if not options:return (0.,0.)
  return tuple(max((x[i] for x in options),key=abs) for i in (0,1))
