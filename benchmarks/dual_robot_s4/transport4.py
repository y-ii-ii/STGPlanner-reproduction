"""Serialized, bounded application-layer team links. Local sensing/safety are outside these links."""
import base64,collections,hashlib,heapq,json,math,random,zlib
def encode(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(v):return hashlib.sha256(encode(v)).hexdigest()
class Wire:
    def __init__(self,rate,latency,loss,seed,deliver,log=lambda **v:None):
        self.rate=rate;self.latency=latency;self.loss=loss;self.rng=random.Random(seed);self.deliver=deliver;self.log=log
        self.now=0.;self.seq=0;self.frame_seq=0;self.queues={};self.busy={};self.flying=[];self.assembling={};self.down=False
        self.stats=collections.defaultdict(lambda:dict(wire_bytes=0,delivered_bytes=0,lost_frames=0,outage_frames=0,sent_frames=0,delivered_frames=0,messages=0,raw_payload_bytes=0,compressed_payload_bytes=0,queue_peak=0))
    def send(self,src,dst,msg,priority=2):
        self.seq+=1;ident=self.seq;raw=encode(msg);payload=zlib.compress(raw,3);h=hashlib.sha256(payload).hexdigest();link=(src,dst)
        q=self.queues.setdefault(link,[]);s=self.stats[src+'->'+dst];s['raw_payload_bytes']+=len(raw);s['compressed_payload_bytes']+=len(payload);s['messages']+=1
        parts=[payload[i:i+768] for i in range(0,len(payload),768)]
        for i,p in enumerate(parts):
            frame=encode(dict(id=ident,part=i,total=len(parts),sha256=h,data=base64.b64encode(p).decode()))
            self.frame_seq+=1
            if len(q)>=4096:s['lost_frames']+=1;continue
            heapq.heappush(q,(priority,self.frame_seq,self.now,frame));s['queue_peak']=max(s['queue_peak'],len(q))
        return ident
    def set_down(self,down):
        if down==self.down:return
        self.down=down;self.log(event='LINK_DOWN' if down else 'LINK_UP',wall=self.now)
        if down:
            for link,q in self.queues.items():self.stats[link[0]+'->'+link[1]]['outage_frames']+=len(q);q.clear()
            self.assembling.clear()
    def tick(self,now):
        self.now=now
        for link,q in self.queues.items():
            if self.down:
                self.stats[link[0]+'->'+link[1]]['outage_frames']+=len(q);q.clear();continue
            if not q or self.busy.get(link,0)>now:continue
            priority,n,born,frame=heapq.heappop(q);s=self.stats[link[0]+'->'+link[1]];size=len(frame);finish=now+size/self.rate;self.busy[link]=finish
            s['wire_bytes']+=size;s['sent_frames']+=1;lost=self.rng.random()<self.loss
            self.log(event='TX',wall=now,link=list(link),bytes=size,serialization_end=finish,priority=priority,queue_delay=now-born,lost=lost)
            if lost:s['lost_frames']+=1;continue
            self.frame_seq+=1;heapq.heappush(self.flying,(finish+self.latency,self.frame_seq,link,frame,now))
        while self.flying and self.flying[0][0]<=now:
            due,n,link,frame,sent=heapq.heappop(self.flying);s=self.stats[link[0]+'->'+link[1]]
            if self.down:s['outage_frames']+=1;continue
            s['delivered_bytes']+=len(frame);s['delivered_frames']+=1
            self.log(event='RX',wall=now,link=list(link),bytes=len(frame),sent_wall=sent,latency=now-sent)
            f=json.loads(frame);key=(*link,f['id']);box=self.assembling.setdefault(key,dict(total=f['total'],hash=f['sha256'],parts={},last=now));box['parts'][f['part']]=base64.b64decode(f['data']);box['last']=now
            if len(box['parts'])==box['total']:
                payload=b''.join(box['parts'][i] for i in range(box['total']));del self.assembling[key]
                if hashlib.sha256(payload).hexdigest()!=box['hash']:continue
                self.deliver(link[0],link[1],json.loads(zlib.decompress(payload)))
        self.assembling={k:v for k,v in self.assembling.items() if now-v['last']<8.}

class MapStore:
    """Atomic manifest/chunk synchronization; a missing chunk never erases the previous snapshot."""
    def __init__(self,boot,request=lambda *v:None,applied=lambda *v:None,tile_cells=40):
        self.tile_cells=tile_cells
        self.boot=boot;self.request=request;self.applied=applied;self.cas={};self.maps={};self.manifests={};self.pending={};self.next={};self.counts=collections.Counter()
    @staticmethod
    def valid(m,boot):
        return m.get('schema')==2 and m.get('source') in ['robot_1','robot_2'] and m.get('boot')==boot and m.get('frame')=='world' and m.get('origin')==[0,0,0] and m.get('resolution')==.1 and m.get('state_method')=='actual_leaf_iterator' and isinstance(m.get('seq'),int) and m['seq']>0 and m.get('pose_epoch')==1
    def local(self,m):
        if not self.valid(m,self.boot):raise ValueError('invalid local map identity')
        groups={}
        for cell in m['cells']:groups.setdefault('%d_%d'%(cell[0]//self.tile_cells,cell[1]//self.tile_cells),[]).append(cell)
        hashes={}
        for key,rows in groups.items():
            rows.sort();h=digest(rows);self.cas[h]=rows;hashes[key]=h
        manifest=dict(meta={k:v for k,v in m.items() if k!='cells'},tiles=hashes,full_hash=digest(m))
        self.maps[m['source']]=m;self.manifests[m['source']]=manifest;return manifest
    def receive_manifest(self,sender,m):
        meta=m.get('meta',{});source=meta.get('source')
        if not self.valid(meta,self.boot):self.counts['invalid_identity']+=1;return
        old=self.maps.get(source)
        if old and meta['seq']<=old['seq']:
            self.counts['stale' if meta['seq']<old['seq'] else 'duplicate']+=1;return
        pending=self.pending.get(source)
        if pending and meta['seq']>pending[1]['meta']['seq']:self.next[source]=(sender,m)
        elif pending and meta['seq']<pending[1]['meta']['seq']:self.counts['stale']+=1;return
        else:self.pending[source]=(sender,m)
        self.try_apply(source)
    def try_apply(self,source):
        if source not in self.pending:return
        sender,m=self.pending[source];missing=sorted(set(m['tiles'].values())-self.cas.keys())
        if missing:self.counts['need_requests']+=1;self.request(sender,missing);return
        rows=sorted(c for h in m['tiles'].values() for c in self.cas[h]);snapshot=dict(m['meta'],cells=rows)
        if digest(snapshot)!=m['full_hash']:self.counts['bad_hash']+=1;del self.pending[source];return
        self.maps[source]=snapshot;self.manifests[source]=m;del self.pending[source];self.counts['applied']+=1;self.applied(source,snapshot)
        if source in self.next:
            sender,new=self.next.pop(source);self.receive_manifest(sender,new)
    def receive_chunk(self,h,rows):
        if digest(rows)!=h:self.counts['bad_hash']+=1;return
        self.cas[h]=rows
        for source in list(self.pending):self.try_apply(source)

class TaskReplica:
    def __init__(self,boot):self.boot=boot;self.revision=0;self.table={};self.hash=digest({});self.rejected=0;self.fences={}
    def apply(self,m):
        if m.get('boot')!=self.boot or m.get('revision',0)<self.revision:self.rejected+=1;return False
        h=digest(m['table'])
        if m['revision']==self.revision:
            if h!=self.hash:self.rejected+=1
            return False
        for key,t in m['table'].items():
            old=self.fences.get(key)
            if old and (t['epoch']<old['epoch'] or (t['epoch']==old['epoch'] and t['owner']!=old['owner'])):self.rejected+=1;return False
            if old and t['owner']!=old['owner'] and (t.get('release_ack_epoch',0)<old['epoch'] or not t.get('previous_owner_stopped')):self.rejected+=1;return False
            if old and old['state'] in ['DONE','CANCELLED'] and t['epoch']<=old['epoch'] and t['state'] not in ['DONE','CANCELLED']:self.rejected+=1;return False
        self.revision=m['revision'];self.table=m['table'];self.hash=h;self.fences.update(m['table']);return True
