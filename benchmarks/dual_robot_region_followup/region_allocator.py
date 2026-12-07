"""Persistent jobs from observed native frontiers. No scoring/world input."""
import math,itertools,threading
TILE=12.;OX=-56.;OY=-24.;WIDTH=12;HEIGHT=11;N=WIDTH*HEIGHT
def key(x,y):
    a=math.floor((x-OX)/TILE);b=math.floor((y-OY)/TILE)
    return b*WIDTH+a if 0<=a<WIDTH and 0<=b<HEIGHT else -1

class RegionAllocator:
    def __init__(self):
        self.lock=threading.RLock();self.jobs={};self.points={};self.owners={};self.blocked={};self.events=[];self.rescue=True;self.no_owner_since=None;self.last_stamps={};self.rescue_robot=1
    def event(self,kind,now,**data):self.events.append(dict(kind=kind,stamp=now,**data))
    def report_blocked(self,robot,region,now,reason):
        if region<0:
            with self.lock:
                if self.rescue and self.rescue_robot==robot:self.rescue_robot=3-robot;self.event('RESCUE_BLOCKED_HANDOVER',now,robot=robot,reason=reason)
            return
        with self.lock:
            self.blocked[robot,region]=max(self.blocked.get((robot,region),0),now+(8 if reason=='TRAFFIC_WAIT' else 20))
            self.event('BLOCKED_NOT_COMPLETE',now,robot=robot,region=region,reason=reason)
    def can_execute(self,robot,region,now):
        with self.lock:return self.owners.get(region)==robot and self.blocked.get((robot,region),0)<=now
    def source_points(self):
        with self.lock:return [self.points[k] for k in sorted(self.points)][:1200]
    def drain_events(self):
        with self.lock:a=self.events;self.events=[];return a
    def snapshot(self):
        with self.lock:return dict(owners=dict(self.owners),rescue=self.rescue,rescue_robot=self.rescue_robot,source_points=len(self.points),jobs={r:dict(state=j['state'],count=j['count'],owner=j.get('owner'),zero_rounds=j['zero_rounds']) for r,j in self.jobs.items()})
    def step(self,catalogs,now,positions,travelled,goals):
        with self.lock:return self._step(catalogs,now,positions,travelled,goals)
    def _step(self,catalogs,now,positions,travelled,goals):
        fresh={r:c for r,c in catalogs.items() if c.get('schema')==2 and 0<=now-c.get('stamp',-1e9)<=5 and len(c.get('frontier_counts',[]))==N and len(c.get('region_versions',[]))==N}
        for r,c in fresh.items():
            for p in c.get('source_points',[]):
                if len(p)!=2 or not all(math.isfinite(v) for v in p) or key(*p)<0:continue
                quant=c.get('source_quantization_m',.4)
                if quant==4:self.points[math.floor(p[0]/4),math.floor(p[1]/4)]=list(p)
                else:self.points.setdefault((round(p[0]/.4),round(p[1]/.4)),list(p))
        regions=set(key(*p) for p in self.points.values())|set(self.jobs)
        bids={r:{int(b[0]):b for b in c.get('bids',[]) if len(b)>=7 and 0<=int(b[0])<N and all(math.isfinite(x) for x in b) and b[3]>=0} for r,c in fresh.items()}
        for region in regions:
            if region not in self.jobs:
                self.jobs[region]=dict(state='PENDING',count=0,version=None,last_progress=now,zero_since=None,zero_rounds=0,zero_stamps={},owner=None,assigned_at=now,assigned_distance=0.,assigned_cost=0.,missing=0,missing_stamp=None)
                self.event('DISCOVERED',now,region=region)
            j=self.jobs[region];count=max((c['frontier_counts'][region] for c in fresh.values()),default=j['count']);version=tuple((r,c['region_versions'][region]) for r,c in sorted(fresh.items()))
            if count>0:
                if j['state']=='OBSERVED_CLEAR':self.event('REOPENED',now,region=region)
                if j['version']!=version:j['last_progress']=now
                j.update(state='PENDING',count=count,version=version,zero_since=None,zero_rounds=0,zero_stamps={})
            elif len(fresh)==2:
                stamps={r:c['stamp'] for r,c in fresh.items()}
                if all(stamps[r]>j['zero_stamps'].get(r,-1e9) for r in stamps):
                    j['zero_rounds']+=1;j['zero_stamps']=stamps
                    if j['zero_since'] is None:j['zero_since']=now
                if j['zero_rounds']>=2 and now-j['zero_since']>=3:
                    if j['state']!='OBSERVED_CLEAR':self.event('OBSERVED_CLEAR',now,region=region,source_stamps=stamps,zero_rounds=j['zero_rounds'],zero_duration_s=now-j['zero_since'])
                    j.update(state='OBSERVED_CLEAR',count=0,owner=None)
                    self.points={q:p for q,p in self.points.items() if key(*p)!=region}
        kept={}
        for region,robot in self.owners.items():
            j=self.jobs[region];b=bids.get(robot,{}).get(region)
            if j['state']=='OBSERVED_CLEAR' or self.blocked.get((robot,region),0)>now:continue
            if b is None:
                stamp=fresh.get(robot,{}).get('stamp')
                if stamp is not None and stamp!=j['missing_stamp']:j['missing']+=1;j['missing_stamp']=stamp
                if j['missing']>=2:self.event('UNREACHABLE_NOT_COMPLETE',now,region=region,robot=robot);self.blocked[robot,region]=now+8;continue
                if robot not in fresh:continue
            else:j['missing']=0
            if now-j['last_progress']>35 and now-j['assigned_at']>max(35,j['assigned_cost']+15) and travelled.get(robot,0)-j['assigned_distance']>max(12,j['assigned_cost']+8):
                self.blocked[robot,region]=now+20;self.event('NO_FRONTIER_PROGRESS',now,region=region,robot=robot);continue
            kept[region]=robot
        # Actual native endpoints can converge despite distinct region labels.
        if len(kept)==2:
            pair=list(kept.items());views=[]
            for region,robot in pair:
                g=goals.get(robot);b=bids.get(robot,{}).get(region);views.append(g['target'] if g and g.get('tile')==region else b[1:3] if b else positions.get(robot,[0,0]))
            if math.dist(*views)<6:
                loser=max(pair,key=lambda q:bids.get(q[1],{}).get(q[0],[0,0,0,1e9])[3]);kept.pop(loser[0]);self.blocked[loser[1],loser[0]]=now+8;self.event('CONFLICTING_VIEWS_RELEASED',now,region=loser[0],robot=loser[1])
        free_robots=[r for r in [1,2] if r not in kept.values() and r in fresh]
        options={r:[t for t,b in bids[r].items() if self.jobs.get(t,{}).get('state')!='OBSERVED_CLEAR' and self.jobs.get(t,{}).get('count',0)>0 and t not in kept and self.blocked.get((r,t),0)<=now] for r in free_robots}
        # Do not send a distant idle follower to a frontier which a nearby peer
        # can service after its short current job. Long peer jobs still permit
        # a second robot to take a separate branch.
        for r in free_robots:
            def useful(t):
                other=3-r;ob=bids.get(other,{}).get(t)
                if not ob or self.blocked.get((other,t),0)>now:return True
                busy=next((k for k,v in kept.items() if v==other),None)
                delay=min(12,bids.get(other,{}).get(busy,[0,0,0,0])[3]+6) if busy is not None else 0
                return ob[3]+delay+4>=bids[r][t][3]
            options[r]=[t for t in options[r] if useful(t)]
        def view(r,t):return bids[r][t][1:3]
        def utility(r,t):return bids[r][t][3]-2*math.sqrt(min(64,bids[r][t][4]))
        choices=[]
        if len(free_robots)==2:
            a,b=free_robots
            for x,y in itertools.product(options[a],options[b]):
                if x!=y and math.dist(view(a,x),view(b,y))>=8:choices.append((utility(a,x)+utility(b,y),{x:a,y:b}))
        if choices:kept.update(min(choices,key=lambda q:q[0])[1])
        else:
            for robot in free_robots:
                eligible=[]
                for t in options[robot]:
                    if t in kept:continue
                    if any(math.dist(view(robot,t),bids.get(r,{}).get(k,[0,*positions.get(r,[0,0])])[1:3])<8 for k,r in kept.items()):continue
                    eligible.append(t)
                if eligible:kept[min(eligible,key=lambda t:utility(robot,t))]=robot
        old=self.owners
        for region,robot in kept.items():
            j=self.jobs[region];j['owner']=robot
            if old.get(region)!=robot:
                j.update(assigned_at=now,assigned_distance=travelled.get(robot,0),assigned_cost=bids[robot][region][3],last_progress=now,missing=0,missing_stamp=None)
                self.event('ASSIGNED',now,region=region,robot=robot,cost=bids[robot][region][3],view=list(view(robot,region)))
        for region,robot in old.items():
            if kept.get(region)!=robot:self.jobs[region]['owner']=None;self.event('RELEASED',now,region=region,robot=robot,state=self.jobs[region]['state'])
        self.owners=kept
        was_rescue=self.rescue
        if kept:self.no_owner_since=None;self.rescue=False
        else:
            if self.no_owner_since is None:self.no_owner_since=now
            self.rescue=not fresh or not any(j['count']>0 for j in self.jobs.values()) or now-self.no_owner_since>=6
        if getattr(self,"native_leader_mode",False):self.rescue=False;self.rescue_robot=1
        if self.rescue and not was_rescue:
            available=[r for r in [1,2] if r in fresh]
            if available:self.rescue_robot=min(available,key=lambda r:min((b[3] for b in bids.get(r,{}).values()),default=1000-travelled.get(r,0)*.01))
            self.event('RESCUE_LEADER',now,robot=self.rescue_robot)
        if len(self.points)>1200:self.owners={};self.rescue=True;self.event('SOURCE_CAP_RESCUE',now,count=len(self.points))
        return dict(self.owners)


class LeaderSupportAllocator(RegionAllocator):
    """Keep STG's continuous primary mission; dispatch disjoint reachable work."""
    def __init__(self):
        super().__init__();self.native_leader_mode=True;self.rescue=False;self.handover_history={}
    @staticmethod
    def route_distance(point,route):
        if not route:return float('inf')
        def segment(a,b):
            dx=b[0]-a[0];dy=b[1]-a[1];v=dx*dx+dy*dy
            t=max(0,min(1,((point[0]-a[0])*dx+(point[1]-a[1])*dy)/v)) if v else 0
            return math.hypot(point[0]-a[0]-t*dx,point[1]-a[1]-t*dy)
        return min((segment(a,b) for a,b in zip(route,route[1:])),default=math.dist(point,route[0]))
    def step(self,catalogs,now,positions,travelled,goals):
        import copy
        with self.lock:
            c=copy.deepcopy(catalogs);leader=goals.get(1);leadpose=positions.get(1);old=dict(self.owners);offers={}
            lc=c.get(1,{})
            leadbids={int(b[0]):b for b in lc.get('bids',[])} if 0<=now-lc.get('stamp',-1e9)<=5 and lc.get('root_connected',True) else {}
            if 1 in c:c[1]['bids']=[]
            available=[]
            for b in c.get(2,{}).get('bids',[]):
                t=int(b[0]);view=b[1:3];current=goals.get(2);endpoint=current['target'] if current and current.get('tile')==t else view
                if not leader:
                    if self.owners.get(t)==2:available.append(b)
                    continue
                other=leadbids.get(t)
                blocking=bool(leadpose and positions.get(2) and math.dist(leadpose,positions[2])<3 and self.route_distance(positions[2],leader.get('route_prefix',[]))<1.2)
                handover_margin=.5 if blocking else 2
                cheaper=bool(other and leader.get('tile')==t and b[3]+handover_margin<other[3] and b[3]+handover_margin<leader.get('remaining_m',0))
                if cheaper and not blocking and self.owners.get(t)!=2 and other[3]-b[3]<8:
                    pair=(lc.get('stamp',0),c.get(2,{}).get('stamp',0));history=self.handover_history.get(t)
                    if history is None or now-history['last']>5:
                        history=dict(first=now,last=now,rounds=1,pair=pair);self.handover_history[t]=history
                    elif all(a>b for a,b in zip(pair,history['pair'])):
                        history.update(last=now,rounds=history['rounds']+1,pair=pair)
                    cheaper=history['rounds']>=2 and now-history['first']>=1.5
                elif not cheaper:self.handover_history.pop(t,None)
                conflict=leader.get('tile')==t or math.dist(endpoint,leader['target'])<8
                if conflict and not cheaper:
                    if self.owners.get(t)==2:self.blocked[2,t]=max(self.blocked.get((2,t),0),now+8);self.event('LEADER_CONFLICT_NOT_COMPLETE',now,region=t,robot=2)
                    continue
                if not leadpose:continue
                if self.owners.get(t)!=2 and not cheaper:
                    if math.dist(view,leadpose)<4 or math.dist(view,leader['target'])<8 or self.route_distance(view,leader.get('route_prefix',[]))<2.5:continue
                    if other and self.blocked.get((1,t),0)<=now and b[3]>other[3]+max(12,leader.get('remaining_m',0))+8:continue
                if cheaper:offers[t]=dict(blocking_peer=blocking,handover_margin_m=handover_margin,leader_cost_m=other[3],support_cost_m=b[3],leader_route_remaining_m=leader['remaining_m'],source_stamps={1:lc['stamp'],2:c[2]['stamp']})
                available.append(b)
            if 2 in c:c[2]['bids']=available
            result=super()._step(c,now,positions,travelled,goals)
            for t,costs in offers.items():
                if result.get(t)==2 and old.get(t)!=2:self.event('COST_ADVANTAGE_HANDOVER',now,region=t,robot=2,**costs)
            self.rescue=False;self.rescue_robot=1
            return result
