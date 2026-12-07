"""Known-pose sparse-map fusion. Full snapshots replace one source, never add odds twice."""
import copy, hashlib, json, math
import numpy as np

def transform(points, position, quaternion):
    x,y,z,w=quaternion
    norm=x*x+y*y+z*z+w*w
    if not math.isfinite(norm) or abs(norm-1)>1e-3:raise ValueError('invalid quaternion')
    rotation=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                       [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                       [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    return np.asarray(points).dot(rotation.T)+np.asarray(position)

def grid(points,resolution=.4):return np.floor(np.asarray(points)/resolution).astype(np.int64)

def peer_keep(world_points,peer,stamp,max_age=.35):
    """Drop only measured peer-body hits; no clearing ray or synthetic endpoint."""
    points=np.asarray(world_points);keep=np.ones(len(points),dtype=bool)
    if peer is None or abs(stamp-peer['stamp'])>max_age:return keep,False
    p=points-np.asarray(peer['position']);yaw=peer['yaw'];c=math.cos(yaw);s=math.sin(yaw)
    x=c*p[:,0]+s*p[:,1];y=-s*p[:,0]+c*p[:,1]
    hits=(abs(x)<=.65)&(abs(y)<=.55)&(p[:,2]>=-.18)&(p[:,2]<=.80)
    return ~hits,True

class Fusion:
    def __init__(self,sources=('robot_1','robot_2')):
        self.expected=set(sources);self.sources={};self.counts={k:0 for k in ['accepted','duplicate','stale','rejected']}
    def ingest(self,message):
        try:
            m=copy.deepcopy(message);source=m['source']
            if source not in self.expected:raise ValueError('source')
            if m['schema']!=1 or m['frame']!='world' or m['origin']!=[0,0,0] or abs(m['resolution']-.4)>1e-10 or m['pose_epoch']!=1:raise ValueError('grid identity')
            if not isinstance(m['seq'],int) or m['seq']<1:raise ValueError('sequence')
            cells={}
            for row in m['cells']:
                if len(row)!=4 or any(not isinstance(v,int) for v in row) or row[3] not in [0,1,2]:raise ValueError('cell schema')
                key=tuple(row[:3])
                if key in cells:raise ValueError('duplicate cell')
                cells[key]=row[3]
            digest=hashlib.sha256(json.dumps(sorted(m['cells']),separators=(',',':')).encode()).hexdigest()
            old=self.sources.get(source)
            if old:
                if m['boot']!=old['meta']['boot']:raise ValueError('boot requires explicit reset')
                if m['seq']<old['meta']['seq']:self.counts['stale']+=1;return 'stale'
                if m['seq']==old['meta']['seq']:
                    if digest!=old['digest']:raise ValueError('sequence payload changed')
                    self.counts['duplicate']+=1;return 'duplicate'
            self.sources[source]={'meta':{k:v for k,v in m.items() if k!='cells'},'cells':cells,'digest':digest}
            self.counts['accepted']+=1;return 'accepted'
        except (KeyError,ValueError,TypeError):self.counts['rejected']+=1;return 'rejected'
    def fused(self):
        values={}
        for source in self.sources.values():
            for key,value in source['cells'].items():values.setdefault(key,set()).add(value)
        return {k:(2 if 2 in v else 1 if 1 in v else 0,int(1 in v and 2 in v)) for k,v in values.items()}
    def metrics(self):
        planes={s:{k[:2] for k in item['cells'] if k[2]==0} for s,item in self.sources.items()}
        union=set().union(*planes.values()) if planes else set()
        overlap=set.intersection(*planes.values()) if len(planes)==2 else set()
        return {'sources':len(planes),'plane_counts':{s:len(v) for s,v in planes.items()},'union_cells':len(union),'overlap_cells':len(overlap),
                'union_area_m2':len(union)*.16,'naive_sum_area_m2':sum(map(len,planes.values()))*.16,
                'coverage_percent':len(union)*.16/7790*100,'transport_counts':dict(self.counts)}
