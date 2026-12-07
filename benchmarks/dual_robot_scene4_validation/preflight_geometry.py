"""OFFLINE spawn/initialization validator ONLY. Never imported by run/core/planner.
Scene geometry is used to validate the experiment's initial placement, not explore.
"""
import math,sys,xml.etree.ElementTree as E
from pathlib import Path
def xy_compose(p,q):
 c=math.cos(p[5]);s=math.sin(p[5]);return [p[0]+c*q[0]-s*q[1],p[1]+s*q[0]+c*q[1],p[2]+q[2],0.,0.,p[5]+q[5]]
def pose(raw):return [float(x) for x in (raw or '0 0 0 0 0 0').split()]
def rectangle(p,sx,sy):
 c=math.cos(p[5]);s=math.sin(p[5]);return [(p[0]+c*x-s*y,p[1]+s*x+c*y) for x,y in [(-sx/2,-sy/2),(sx/2,-sy/2),(sx/2,sy/2),(-sx/2,sy/2)]]
def check(world,starts,targets,robots):
 sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'dual_robot_s4_acceptance'));from core4 import polygon_clearance
 w=E.parse(world).getroot().find('world');saved={m.get('name'):pose(m.findtext('pose')) for m in w.findall('state/model')};boxes=[]
 for m in w.findall('model'):
  p=saved.get(m.get('name'),pose(m.findtext('pose')))
  for link in m.findall('link'):
   l=xy_compose(p,pose(link.findtext('pose')))
   for co in link.findall('collision'):
    c=xy_compose(l,pose(co.findtext('pose')));raw=co.findtext('geometry/box/size')
    if raw is None:continue
    sx,sy,sz=map(float,raw.split())
    if c[2]-sz/2<.8 and c[2]+sz/2>.1:boxes.append((m.get('name'),rectangle(c,sx,sy)))
 minimum=1e9;closest=None;violations=[]
 for r in robots:
  p=starts[r];goal=targets[r]
  for i in range(101):
   t=i/100.;x=p[0]+t*(goal[0]-p[0]);y=p[1]+t*(goal[1]-p[1]);robot=rectangle([x,y,0,0,0,0],.7,.6)
   for name,wall in boxes:
    clearance=polygon_clearance(robot,wall)
    if clearance<minimum:minimum=clearance;closest=dict(robot=r,object=name,point=[x,y])
    if clearance<.15:violations.append(dict(robot=r,object=name,point=[x,y],clearance=clearance))
 return dict(passed=not violations,min_box_clearance_m=minimum,closest=closest,violations=violations,checked_boxes=len(boxes),scope='offline initialization placement/path only; geometry never supplied to the exploration planner')
