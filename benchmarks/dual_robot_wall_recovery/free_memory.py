"""Observed terrain-free certificates for bounded retreat in static Scene4.

Never enters a planner or scorer. Unknown cells require complete coverage by
previously observed free microcells; current occupied observations revoke them.
"""
import math,threading

class ObservedFreeMemory:
    def __init__(self,window=300.,micro=.1,cap=500000):
        self.window=window;self.micro=micro;self.cap=cap;self.cert={};self.last=-1e30;self.pruned=-1e30;self.res=None;self.seq=0;self.lock=threading.RLock()
        self.stats=dict(frames=0,restored_cells=0,max_age_s=0.,resets=0,cap_resets=0)
    def bounds(self,x0,y0,x1,y1):
        h=self.micro
        return range(math.floor((x0+1e-9)/h),math.ceil((x1-1e-9)/h)),range(math.floor((y0+1e-9)/h),math.ceil((y1-1e-9)/h))
    @staticmethod
    def covered_free(g,x0,y0,x1,y1):
        r=g['resolution'];ox,oy=g['origin'];w=g['width'];n=g['height']
        a=math.floor((x0-ox+1e-9)/r);b=math.floor((x1-ox-1e-9)/r);c=math.floor((y0-oy+1e-9)/r);d=math.floor((y1-oy-1e-9)/r)
        return a>=0 and c>=0 and b<w and d<n and all(g['data'][y*w+x]==0 for y in range(c,d+1) for x in range(a,b+1))
    def update(self,g,pose=None):
        with self.lock:return self._update(g,pose)
    def _update(self,g,pose):
        now=g.get('stamp',float('nan'));r=g.get('resolution',0);w=g.get('width',0);n=g.get('height',0)
        valid=g.get('frame')=='world' and math.isfinite(now) and math.isfinite(r) and r>0 and w>0 and n>0 and len(g.get('data',[]))==w*n and all(math.isfinite(v) for v in g.get('origin',[])) and len(g.get('origin',[]))==2
        if not valid or now<self.last or (self.res is not None and abs(self.res-r)>1e-7):
            self.cert.clear();self.stats['resets']+=1;self.last=now if math.isfinite(now) else -1e30;self.res=r if valid else None
            return dict(g,history_restored_unknown_cells=0)
        self.last=now;self.res=r;self.seq+=1;self.stats['frames']+=1
        if now-self.pruned>=1:
            self.cert={k:v for k,v in self.cert.items() if now-v[0]<=self.window};self.pruned=now
        ox,oy=g['origin'];h=self.micro;free=set();occupied=set()
        for u,value in enumerate(g['data']):
            if value not in (0,100):continue
            x=u%w;y=u//w;xs,ys=self.bounds(ox+x*r,oy+y*r,ox+(x+1)*r,oy+(y+1)*r)
            target=free if value==0 else occupied
            target.update((a,b) for a in xs for b in ys)
        raw=dict(g,certificate_frame_id=self.seq)
        for k in free-occupied:
            x,y=k
            if self.covered_free(g,x*h,y*h,(x+1)*h,(y+1)*h):self.cert[k]=(now,raw)
        for k in occupied:self.cert.pop(k,None)
        if len(self.cert)>self.cap:
            self.cert.clear();self.stats['cap_resets']+=1
        data=list(g['data']);used={};restored=0;max_age=0.
        if pose is not None:
            for u,value in enumerate(data):
                if value!=-1:continue
                x=u%w;y=u//w;x0=ox+x*r;y0=oy+y*r
                if math.hypot(x0+r/2-pose[0],y0+r/2-pose[1])>2.2:continue
                xs,ys=self.bounds(x0,y0,x0+r,y0+r);keys=[(a,b) for a in xs for b in ys]
                if keys and all(k in self.cert and 0<=now-self.cert[k][0]<=self.window for k in keys):
                    data[u]=0;restored+=1
                    for k in keys:used[k]=self.cert[k];max_age=max(max_age,now-self.cert[k][0])
        frames={v[1]['certificate_frame_id']:v[1] for v in used.values()}
        self.stats['restored_cells']+=restored;self.stats['max_age_s']=max(self.stats['max_age_s'],max_age)
        return dict(g,data=data,history_restored_unknown_cells=restored,history_max_age_s=max_age,history_window_s=self.window,micro_resolution_m=h,history_certificates=[[a,b,v[0],v[1]['certificate_frame_id']] for (a,b),v in used.items()],certificate_frames=list(frames.values()))
