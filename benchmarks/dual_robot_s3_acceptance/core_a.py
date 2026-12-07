"""S3 central coordinator primitives; no Gazebo geometry or evaluation-map input."""
import heapq,math
R=.1
def key(p):return (int(math.floor(p[0]/R)),int(math.floor(p[1]/R)))
def point(k):return ((k[0]+.5)*R,(k[1]+.5)*R)
def distance(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
STEPS=[(x,y) for x in [-1,0,1] for y in [-1,0,1] if x or y]
class ObservedGraph:
    def __init__(self,snapshots,bounds,peer_positions=(),peer_radius=1.1):
        self.snapshots=snapshots
        self.epoch=tuple(sorted((r,m['seq']) for r,m in snapshots.items()));free=set();occupied=set();self.provenance={}
        for r,m in snapshots.items():
            if m['schema']!=2 or abs(m['resolution']-R)>1e-9 or m['frame']!='world' or m['origin']!=[0,0,0] or m['state_method']!='actual_leaf_iterator':raise ValueError('planning-map identity mismatch')
            for x,y,z,state in m['cells']:
                if state==1:free.add((x,y));self.provenance.setdefault((x,y),set()).add(r)
                elif state==2:occupied.add((x,y))
        offsets=[(dx,dy) for dx in range(-7,8) for dy in range(-7,8) if math.hypot(dx,dy)*R<=.65+1e-9]
        blocked={(x+dx,y+dy) for x,y in occupied for dx,dy in offsets}
        self.blocked=blocked;self.free={k for k in free-blocked if bounds[0]<point(k)[0]<bounds[1] and bounds[2]<point(k)[1]<bounds[3]}
        for p in peer_positions:self.free={k for k in self.free if distance(point(k),p)>peer_radius}
        self.bounds=bounds
    def neighbors(self,k):
        for dx,dy in STEPS:
            n=(k[0]+dx,k[1]+dy)
            if n not in self.free:continue
            if dx and dy and ((k[0]+dx,k[1]) not in self.free or (k[0],k[1]+dy) not in self.free):continue
            yield n,R*math.hypot(dx,dy)
    def nearest(self,p,limit=1.):
        if not self.free:raise ValueError('empty observed free graph')
        k=min(self.free,key=lambda k:distance(point(k),p))
        if distance(point(k),p)>limit:raise ValueError('pose/goal not connected to observed free grid')
        return k
    def dijkstra(self,start):
        start=self.nearest(start);cost={start:0.};parent={start:None};queue=[(0.,start)]
        while queue:
            d,k=heapq.heappop(queue)
            if d>cost[k]+1e-9:continue
            for n,w in self.neighbors(k):
                if d+w+1e-9<cost.get(n,math.inf):cost[n]=d+w;parent[n]=k;heapq.heappush(queue,(d+w,n))
        return cost,parent
    def path(self,start,goal):
        cost,parent=self.dijkstra(start);end=self.nearest(goal,limit=.35)
        if end not in parent:return [],math.inf
        path=[];n=end
        while n is not None:path.append(point(n));n=parent[n]
        return list(reversed(path)),cost[end]
    def tasks(self,visited,robot_positions):
        frontier=set()
        for k in self.free:
            p=point(k)
            if any(distance(p,v)<2.5 for v in visited):continue
            for dx,dy in STEPS:
                n=(k[0]+dx,k[1]+dy)
                if n not in self.free and n not in self.blocked and self.bounds[0]<point(n)[0]<self.bounds[1] and self.bounds[2]<point(n)[1]<self.bounds[3]:frontier.add(k);break
        groups={}
        for k in frontier:
            p=point(k);groups.setdefault((math.floor(p[0]/4),math.floor(p[1]/4)),set()).add(k)
        result=[]
        for tile,remaining in groups.items():
            component=0
            while remaining:
                seed=min(remaining);todo=[seed];remaining.remove(seed);nodes=[]
                while todo:
                    n=todo.pop();nodes.append(n)
                    for dx,dy in STEPS:
                        p=(n[0]+dx,n[1]+dy)
                        if p in remaining:remaining.remove(p);todo.append(p)
                if len(nodes)<2:continue
                # Farther known gateways expose unseen space; they remain on the observed graph.
                gateway=max(nodes,key=lambda k:(min(distance(point(k),p) for p in robot_positions),k))
                p=point(gateway)
                result.append(dict(id='tile_%d_%d_c%d'%(tile[0],tile[1],component),version=1,gateway=p,key=gateway,frontier_cells=len(nodes),tile=tile,expected_gain=len(nodes)))
                component+=1
        return result

def allocate(tasks,costs,mode='p0',sticky=None):
    result={};sticky=sticky or {}
    for t in tasks:
        finite=[(costs[r].get(tuple(t['key']),math.inf),r) for r in sorted(costs)]
        finite=[v for v in finite if math.isfinite(v[0])]
        if not finite:result[t['id']]=None;continue
        if mode=='static':
            owner='robot_1' if t['gateway'][0]<0 else 'robot_2'
            result[t['id']]=owner if any(r==owner for _,r in finite) else None
        else:
            owner=min(finite)[1]
            if t['id'] in sticky:
                old=sticky[t['id']];old_cost=costs.get(old,{}).get(tuple(t['key']),math.inf);best=min(finite)[0]
                if old_cost<=best+1.:owner=old
            result[t['id']]=owner
    return result

class Ownership:
    def __init__(self):self.tasks={};self.tombstones={};self.history=[]
    def assign(self,task,owner):
        ident=task['id'];version=task.get('version',1)
        if version<=self.tombstones.get(ident,0):raise ValueError('tombstoned task')
        old=self.tasks.get(ident)
        if old and old['state'] not in ['DONE','RELEASED']:raise ValueError('already owned')
        epoch=old['epoch']+1 if old else 1;self.tasks[ident]=dict(owner=owner,epoch=epoch,version=version,state='COMMITTED',release_ack=False)
        self.history.append(dict(event='COMMIT',task=ident,owner=owner,epoch=epoch));return epoch
    def activate(self,ident,owner,epoch):
        t=self.tasks[ident]
        if (t['owner'],t['epoch'],t['state'])!=(owner,epoch,'COMMITTED'):raise ValueError('invalid activation')
        t['state']='ACTIVE';self.history.append(dict(event='ACTIVATE',task=ident,owner=owner,epoch=epoch))
    def release(self,ident,owner,epoch):
        t=self.tasks[ident]
        if (t['owner'],t['epoch'])!=(owner,epoch):raise ValueError('stale release')
        t['state']='RELEASING';self.history.append(dict(event='RELEASE_REQUEST',task=ident,owner=owner,epoch=epoch))
    def ack_stop(self,ident,owner,epoch,stopped):
        t=self.tasks[ident]
        if not stopped or (t['owner'],t['epoch'],t['state'])!=(owner,epoch,'RELEASING'):raise ValueError('release not verified')
        t.update(state='RELEASED',owner=None,release_ack=True);self.history.append(dict(event='RELEASE_ACK',task=ident,old_owner=owner,epoch=epoch))
    def complete(self,ident,owner,epoch):
        t=self.tasks[ident]
        if (t['owner'],t['epoch'],t['state'])!=(owner,epoch,'ACTIVE'):raise ValueError('invalid completion')
        t['state']='DONE';self.history.append(dict(event='DONE',task=ident,owner=owner,epoch=epoch))
    def split(self,parent,children):
        old=self.tasks[parent]
        if old['state'] not in ['RELEASED','DONE']:raise ValueError('release before split')
        self.tombstones[parent]=old['version'];self.history.append(dict(event='SPLIT_TOMBSTONE',task=parent,version=old['version'],children=children))

class PassageToken:
    def __init__(self):self.owner=None;self.history=[]
    def request(self,robot):
        granted=self.owner in [None,robot]
        if granted:self.owner=robot
        self.history.append(dict(event='GRANT' if granted else 'WAIT',robot=robot,owner=self.owner));return granted
    def release(self,robot,verified_clear):
        if robot!=self.owner or not verified_clear:raise ValueError('cannot infer passage clear from timeout')
        self.history.append(dict(event='RELEASE',robot=robot));self.owner=None

def footprint(pose,margin=0.):
    x,y,yaw=pose;c=math.cos(yaw);s=math.sin(yaw);a=.35+margin;b=.30+margin
    return [(x+c*dx-s*dy,y+s*dx+c*dy) for dx,dy in [(-a,-b),(a,-b),(a,b),(-a,b)]]
def point_segment(p,a,b):
    d=(b[0]-a[0],b[1]-a[1]);den=d[0]**2+d[1]**2;t=max(0.,min(1.,((p[0]-a[0])*d[0]+(p[1]-a[1])*d[1])/den)) if den else 0.
    return distance(p,(a[0]+t*d[0],a[1]+t*d[1]))
def polygon_clearance(a,b):
    separated=False
    for poly in [a,b]:
        for i,p in enumerate(poly):
            q=poly[(i+1)%len(poly)];axis=(-(q[1]-p[1]),q[0]-p[0]);aa=[x*axis[0]+y*axis[1] for x,y in a];bb=[x*axis[0]+y*axis[1] for x,y in b]
            if max(aa)<min(bb) or max(bb)<min(aa):separated=True
    if not separated:return 0.
    return min(point_segment(p,poly[i],poly[(i+1)%len(poly)]) for p,poly in [(p,b) for p in a]+[(p,a) for p in b] for i in range(len(poly)))
def paths_conflict(a,b,clearance=1.4):
    return bool(a and b and min(distance(p,q) for p in a[::2]+a[-1:] for q in b[::2]+b[-1:])<clearance)

def controller_route(start,path,free):
    """Avoid an artificial 0.2m reversal from a continuous pose to its nearest cell center."""
    if len(path)<2 or distance(start,path[0])>.45:return path
    end=path[1];steps=max(2,int(distance(start,end)/.04)+1)
    if all(key((start[0]+(end[0]-start[0])*i/steps,start[1]+(end[1]-start[1])*i/steps)) in free for i in range(steps+1)):
        return path[1:]
    return path
