"""Bounded recovery from physical non-translation, independent of changing goals.
Uses only own odometry, executed breadcrumbs and the observed collision guard.
"""
import math
from collections import deque
from traffic import advance
class RecoverySupervisor:
 def __init__(self):
  self.anchor=None;self.since=0.;self.mode='IDLE';self.until=0.;self.origin=None;self.windows=0;self.successes=0;self.failures=0;self.cooldown=-1.;self.command=(0.,0.);self.command_until=0.;self.direction=0;self.history=deque();self.events=[];self.last_observe=None
 @property
 def active(self):return self.mode!='IDLE'
 def observe(self,now,pose,intended,peer_hold=False):
  dt=0. if self.last_observe is None else max(0.,now-self.last_observe);self.last_observe=now
  if not self.history or math.dist(pose[:2],self.history[-1][1][:2])>.05:self.history.append((now,tuple(pose)))
  while self.history and now-self.history[0][0]>60:self.history.popleft()
  if self.anchor is None:self.anchor=tuple(pose[:2]);self.since=now
  if self.active:
   moved=math.dist(pose[:2],self.origin[:2])
   if moved>=.55 or now>=self.until:
    good=moved>=.3;self.successes+=good;self.failures+=not good;self.events.append(dict(kind='RECOVERY_END',stamp=now,success=good,displacement_m=moved));self.mode='IDLE';self.anchor=tuple(pose[:2]);self.since=now;self.cooldown=now+3.;self.command=(0.,0.);return False
   if self.mode=='BRAKE' and now>=self.brake_until:self.mode='ESCAPE'
   return True
  if math.dist(pose[:2],self.anchor)>.25:self.anchor=tuple(pose[:2]);self.since=now
  if peer_hold or not intended:self.since+=dt;return False
  if intended and now-self.since>=8 and now>=self.cooldown:
   self.mode='BRAKE';self.brake_until=now+.6;self.until=now+8.;self.origin=tuple(pose);self.windows+=1;self.direction=0;self.command=(0.,0.);self.command_until=now
   self.events.append(dict(kind='RECOVERY_BEGIN',stamp=now,origin=list(pose),stationary_s=now-self.since));return True
  return False
 def proposal(self,now,index,pose,guard,grid,current=(0.,0.)):
  if self.mode!='ESCAPE' or not grid or not grid.get('fresh'):return (0.,0.)
  if now<self.command_until and guard.safe(index,pose,self.command,grid,current):return self.command
  initial=guard.clearance(index,pose,grid);candidates=[]
  crumbs=[p for t,p in self.history if .3<=math.dist(p[:2],pose[:2])<=1.2 and now-t>=1.]
  # Pure rotation only if it measurably opens clearance; no arbitrary spinning.
  for v,w in [(-.2,0),(-.15,.2),(-.15,-.2),(.15,0),(.15,.2),(.15,-.2),(0,.2),(0,-.2)]:
   if self.direction and v and (v>0)!=(self.direction>0):continue
   end=advance(pose,v,w,.8);gain=guard.clearance(index,end,grid)-initial
   retrace=max((math.dist(pose[:2],p[:2])-math.dist(end[:2],p[:2]) for p in crumbs),default=-1.)
   if v<0 and retrace<.05:continue
   if v==0 and gain<.015:continue
   if v>0 and gain<.015 and retrace<.05:continue
   if gain<-.005:continue
   if not guard.safe(index,pose,(v,w),grid,current):continue
   candidates.append((gain+max(0.,retrace)+.05*abs(v),v,w))
  if not candidates:self.command=(0.,0.);return self.command
  _,v,w=max(candidates);self.command=(v,w);self.command_until=now+1.
  if v:self.direction=1 if v>0 else -1
  self.events.append(dict(kind='RECOVERY_PRIMITIVE',stamp=now,command=list(self.command),clearance=initial))
  return self.command
 def drain(self):v=self.events;self.events=[];return v
