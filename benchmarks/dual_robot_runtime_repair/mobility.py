"""Physical stationarity survives changing task endpoints; bounded recovery windows."""
import math
class MobilityMonitor:
 def __init__(self):self.anchor=None;self.since=0.;self.until=-1.;self.cooldown=-1.;self.windows=0
 def recovery_allowed(self,now,pose,intended):
  if self.anchor is None or math.dist(pose[:2],self.anchor)>.15:
   self.anchor=tuple(pose[:2]);self.since=now;self.until=-1.
  if not intended:return False
  if self.until>=now:return True
  if now-self.since>=8 and now>=self.cooldown:
   self.until=now+2.;self.cooldown=now+10.;self.windows+=1;return True
  return False
