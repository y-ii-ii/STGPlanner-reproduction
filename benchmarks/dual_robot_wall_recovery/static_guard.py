"""Additional command admission against observed occupied terrain cells.

Unknown cells retain the native controller's handling except a bounded wall-end uncertainty buffer. This guard does not
certify unobserved space. Zero is always permitted as an emergency stop.
"""
import math
import numpy as np
from traffic import advance,RADIUS

class StaticObstacleGuard:
    def __init__(self,margin=.06,hold=.4,latency=.15,decel=2.,angular_decel=2.,dt=.05):
        self.margin=margin;self.hold=hold;self.latency=latency;self.decel=decel;self.angular_decel=angular_decel;self.dt=dt;self.cache={};self.last={};self.obstacle_memory={};self.memory_s=15.;self.clouds={};self.cloud_seq={};self.frame_clouds=None;self.frame_memo=None
        self.stats=dict(checks=0,known_obstacle_rejections=0,no_fresh_grid_rejections=0,buffer_escape_admissions=0)
    def begin_frame(self):
        self.frame_clouds=dict(self.clouds);self.frame_memo={}
    def end_frame(self):self.frame_clouds=None;self.frame_memo=None
    def observe_cloud(self,index,xyz,stamp,pose):
        # Independent own registered cloud, peer-filtered. Chassis-height returns
        # are kept before terrain cell sparsity/classification can discard them.
        a=np.asarray(xyz).reshape((-1,3));a=a[np.isfinite(a).all(axis=1)];finite=np.ones(len(a),dtype=bool);dx=a[:,0]-pose[0];dy=a[:,1]-pose[1];c=math.cos(pose[3]);ss=math.sin(pose[3])
        own=(np.abs(dx*c+dy*ss)<.37)&(np.abs(-dx*ss+dy*c)<.32)
        keep=finite&(~own)&(a[:,2]>pose[2]+.08)&(a[:,2]<pose[2]+.65)&(dx*dx+dy*dy<36.)
        cells=np.unique(np.floor(a[keep,:2]/.075).astype(np.int64),axis=0) if np.any(keep) else np.empty((0,2),dtype=np.int64);points=(cells+.5)*.075
        seq=self.cloud_seq.get(index,0)+1;self.cloud_seq[index]=seq;self.clouds[index]=(seq,stamp,points)
        return dict(sequence=seq,stamp=stamp,voxel_m=.075,points=points.tolist())
    def clearance(self,index,pose,g):
        xx,yy,cell=self.occupied(index,g)
        if len(xx)==0:return 10.
        dx=xx-pose[0];dy=yy-pose[1];c=math.cos(pose[2]);s=math.sin(pose[2]);ac=abs(c);ss=abs(s)
        return float(np.min(np.maximum.reduce([np.abs(dx)-.35*ac-.30*ss-cell,np.abs(dy)-.35*ss-.30*ac-cell,np.abs(dx*c+dy*s)-.35-cell*(ac+ss),np.abs(-dx*s+dy*c)-.30-cell*(ac+ss)])))
    def occupied(self,index,g):
        cloud=(self.frame_clouds if self.frame_clouds is not None else self.clouds).get(index);key=(g['stamp'],id(g['data']),cloud[0] if cloud else -1)
        if index not in self.cache or self.cache[index][0]!=key:
            data=np.asarray(g['data']);r=g['resolution'];ox,oy=g['origin'];w=g['width'];h=g['height'];mask=(data>=50).reshape(h,w);buffer=np.zeros((h,w),dtype=bool)
            # Bounded uncertainty at an observed straight wall end; never cross a known-free cell.
            def shift(a,dx,dy):
                out=np.roll(a,(dy,dx),(0,1))
                if dy>0:out[:dy,:]=False
                if dy<0:out[dy:,:]=False
                if dx>0:out[:,:dx]=False
                if dx<0:out[:,dx:]=False
                return out
            unknown=(data==-1).reshape(h,w)
            for dx,dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)]:
                ends=mask&shift(mask,dx,dy)&shift(mask,2*dx,2*dy)&shift(mask,3*dx,3*dy)
                for k in range(1,int(.45/(r*math.hypot(dx,dy))+1e-6)+1):
                    ends=shift(ends,dx,dy)&unknown;buffer |= ends
            # Static-scene, peer-filtered observation memory. Never clear a seen wall
            # merely because a moving local grid drops it. This guard-only memory
            # does not change the native map, free space, assignments or score.
            memory=self.obstacle_memory.setdefault(index,{})
            stamp=max(g['stamp'],cloud[1] if cloud else g['stamp'])
            for kind,indices in [(0,np.flatnonzero(mask)),(1,np.flatnonzero(buffer))]:
                for k in indices:
                    px=ox+(int(k)%w+.5)*r;py=oy+(int(k)//w+.5)*r
                    memory[(kind,round(px/.05),round(py/.05))]=(g['stamp'],px,py,r/2)
            if cloud and 0<=stamp-cloud[1]<=self.memory_s:
                for px,py in cloud[2]:memory[(0,round(px/.05),round(py/.05))]=(cloud[1],px,py,.075/2)
            expired=[k for k,v in memory.items() if not 0<=stamp-v[0]<=self.memory_s]
            for k in expired:del memory[k]
            near=lambda v:ox-1<=v[1]<=ox+w*r+1 and oy-1<=v[2]<=oy+h*r+1
            observed=[v for k,v in memory.items() if k[0]==0 and near(v)]
            inferred=[v for k,v in memory.items() if k[0]==1 and near(v)]
            points=observed+inferred
            self.cache[index]=(key,np.asarray([v[1] for v in points]),np.asarray([v[2] for v in points]),max([r/2]+[v[3] for v in points]),len(observed))
        return self.cache[index][1:4]
    def trajectories(self,pose,command,current):
        dt=self.dt
        for delayed in [False,True]:
            p=tuple(pose);v,w=current if delayed else command;points=[p];t=0.
            limit=self.hold+(self.latency if delayed else 0)
            while t<limit-1e-8:
                step=min(dt,limit-t)
                if delayed and t>=self.latency:
                    v+=max(-self.decel*step,min(self.decel*step,command[0]-v));w+=max(-self.angular_decel*step,min(self.angular_decel*step,command[1]-w))
                p=advance(p,v,w,step);points.append(p);t+=step
            while abs(v)+abs(w)>1e-8:
                v=math.copysign(max(0.,abs(v)-self.decel*dt),v);w=math.copysign(max(0.,abs(w)-self.angular_decel*dt),w)
                p=advance(p,v,w,dt);points.append(p)
            yield points
    def safe(self,index,pose,command,g,current=(0.,0.)):
        key=(index,tuple(pose),tuple(command),g['stamp'] if g else None,id(g['data']) if g else None,tuple(current))
        if self.frame_memo is not None and key in self.frame_memo:return self.frame_memo[key]
        value=self._safe(index,pose,command,g,current)
        if self.frame_memo is not None:self.frame_memo[key]=value
        return value
    def _safe(self,index,pose,command,g,current=(0.,0.)):
        self.stats['checks']+=1
        if abs(command[0])+abs(command[1])<1e-8:return True
        if not all(math.isfinite(v) for v in (*pose,*command,*current)) or not g or g.get('width',0)<=0 or g.get('height',0)<=0 or len(g.get('origin',[]))!=2 or not all(math.isfinite(v) for v in g.get('origin',[])) or not math.isfinite(g.get('stamp',float('nan'))) or not g.get('fresh',False) or g.get('frame')!='world' or g.get('resolution',0)<=0 or len(g.get('data',[]))!=g.get('width',0)*g.get('height',0):
            self.stats['no_fresh_grid_rejections']+=1;self.last[index]=dict(reason='NO_FRESH_OBSERVED_GRID');return False
        xx,yy,cell=self.occupied(index,g)
        if len(xx)==0:return True
        vmax=max(abs(command[0]),abs(current[0]));wmax=max(abs(command[1]),abs(current[1]));margin=self.margin+(vmax+RADIUS*wmax)*self.dt/2+self.decel*self.dt*self.dt
        hx=.35+margin;hy=.30+margin
        for trajectory in self.trajectories(pose,command,current):
            points=np.asarray(trajectory);x=points[:,0,None];y=points[:,1,None];c=np.cos(points[:,2,None]);s=np.sin(points[:,2,None]);ac=np.abs(c);ss=np.abs(s);dx=xx[None,:]-x;dy=yy[None,:]-y
            hit=(np.abs(dx)<=hx*ac+hy*ss+cell)&(np.abs(dy)<=hx*ss+hy*ac+cell)&(np.abs(dx*c+dy*s)<=hx+cell*(ac+ss))&(np.abs(-dx*s+dy*c)<=hy+cell*(ac+ss))
            if np.any(hit) and abs(command[0])<=.3 and abs(command[1])<=.4:
                # An updated grid may overlap only the EXTRA buffer at the present pose.
                # Permit low-speed departure only if actual body-cell separation is positive
                # and its minimum never decreases below the initial value or the normal margin. No physical overlap exemption.
                gap=np.maximum.reduce([np.abs(dx)-.35*ac-.30*ss-cell,np.abs(dy)-.35*ss-.30*ac-cell,np.abs(dx*c+dy*s)-.35-cell*(ac+ss),np.abs(-dx*s+dy*c)-.30-cell*(ac+ss)])
                initial=float(np.min(gap[0]));minimum=np.min(gap,axis=1)
                # Compare minimum body clearance, because nearest wall cells change during rotation.
                if initial>1e-4 and self.cache[index][4]>0 and np.min(gap[0,:self.cache[index][4]])>.02 and np.all(minimum>=min(initial,self.margin)-1e-4):
                    hit[:]=False;self.stats['buffer_escape_admissions']+=1
            if np.any(hit) and abs(command[0])<=.2 and abs(command[1])<=.3:
                # Recovery from discretization overlap already present in the current cell boxes.
                # Occupied sample centres must remain outside the actual body with positive gap.
                # No new occupied cell box may be entered; existing penetration must not increase.
                gap=np.maximum.reduce([np.abs(dx)-.35*ac-.30*ss-cell,np.abs(dy)-.35*ss-.30*ac-cell,np.abs(dx*c+dy*s)-.35-cell*(ac+ss),np.abs(-dx*s+dy*c)-.30-cell*(ac+ss)])
                pointgap=np.maximum.reduce([np.abs(dx)-.35*ac-.30*ss,np.abs(dy)-.35*ss-.30*ac,np.abs(dx*c+dy*s)-.35,np.abs(-dx*s+dy*c)-.30])
                initial=gap[0];penetration=np.maximum(0,-gap);old=initial<0;n_observed=self.cache[index][4]
                monotone=np.all(np.diff(np.sum(penetration,axis=1))<=1e-4)
                no_new=not np.any(gap[:,~old]<-1e-4)
                if old.any() and n_observed>0 and np.min(initial[:n_observed])>-.12 and np.min(pointgap[:,:n_observed])>.02 and no_new and monotone and np.sum(penetration[-1])<np.sum(penetration[0])-1e-4:
                    hit[:]=False;self.stats.setdefault('current_voxel_departures',0);self.stats['current_voxel_departures']+=1
            if np.any(hit):
                a,b=np.argwhere(hit)[0];self.stats['known_obstacle_rejections']+=1;self.last[index]=dict(reason='OCCUPIED_OR_WALL_END_BUFFER_SWEEP',sweep_pose=points[a].tolist(),occupied_cell=[float(xx[b]),float(yy[b])],obstacle_source='OBSERVED_OCCUPIED' if b<self.cache[index][4] else 'INFERRED_WALL_END',margin_m=margin,grid_stamp=g['stamp']);return False
        return True

    def choose(self,index,pose,command,g,current=(0.,0.)):
        candidates=[command,tuple(v*.5 for v in command),tuple(v*.25 for v in command),(0.,command[1]),tuple(v*.1 for v in command),(0.,0.)]
        for candidate in candidates:
            if self.safe(index,pose,candidate,g,current):return tuple(candidate)
        return (0.,0.)

    def recovery(self,index,pose,g,current=(0.,0.)):
        if not g or not g.get('fresh'):return (0.,0.)
        xx,yy,cell=self.occupied(index,g)
        if len(xx)==0:return (0.,0.)
        def clearance(p):
            dx=xx-p[0];dy=yy-p[1];c=math.cos(p[2]);s=math.sin(p[2]);ac=abs(c);ss=abs(s)
            gap=np.maximum.reduce([np.abs(dx)-.35*ac-.30*ss-cell,np.abs(dy)-.35*ss-.30*ac-cell,np.abs(dx*c+dy*s)-.35-cell*(ac+ss),np.abs(-dx*s+dy*c)-.30-cell*(ac+ss)])
            return float(np.min(gap))
        initial=clearance(pose);options=[]
        for w in [.3,-.3]:
            command=(0.,w);end=advance(pose,0,w,.4)
            if clearance(end)>initial+.005 and self.safe(index,pose,command,g,current):options.append((clearance(end),command))
        return max(options)[1] if options else (0.,0.)
