import copy,json,math,threading,time
from pathlib import Path
from transport4 import Wire,MapStore,TaskReplica,digest
from core4 import distance
ROBOTS=['robot_1','robot_2']

class Agent:
    """One local executor. Reads only this robot's odometry, sensors and native action clients."""
    def __init__(self,team,r):
        self.team=team;self.ctx=team.ctx;self.r=r;self.replica=TaskReplica(team.boot);self.phase='IDLE';self.task=None;self.last_hb=-1e9;self.hb_seq=0;self.fence=-1;self.done_epochs=set();self.stop_info={};self.park_max=0.;self.events=[]
    def pose(self):return self.ctx['state'][self.r]['pose']
    def log(self,event,**kw):
        row=dict(event=event,robot=self.r,wall=self.team.now,sim=self.ctx['clock_s'](),phase=self.phase,**kw);self.events.append(row);self.team.log(**row)
    def permit(self,value):self.ctx['permissions'][self.r]=value
    def goal(self,path):
        from geometry_msgs.msg import Pose
        from std_msgs.msg import Bool
        from control_planner_interface.msg import VehicleExecuteGoal,Path as PlannerPath
        goal=VehicleExecuteGoal();goal.header.frame_id='world';goal.header.stamp=self.ctx['rospy'].Time.now();p=PlannerPath();points=[self.pose()[:2]]+path
        for i,(x,y) in enumerate(points):
            v=Pose();v.position.x=x;v.position.y=y;v.position.z=self.pose()[2];n=points[min(i+1,len(points)-1)];yaw=math.atan2(n[1]-y,n[0]-x);v.orientation.z=math.sin(yaw/2);v.orientation.w=math.cos(yaw/2);p.path.append(v)
        goal.paths=[p];self.ctx['pause_pubs'][self.r].publish(Bool(False));self.ctx['motions'][self.r].send(goal);self.permit(True)
    def start(self,returning=False):
        route=self.task['path'];i=min(range(len(route)),key=lambda j:distance(route[j],self.pose()))
        if returning:route=list(reversed(route[:i+1]))+[self.task['start_pose'][:2]]
        else:route=route[i:]
        self.goal(route);self.phase='RETURNING' if returning else 'ACTIVE';self.progress_goal=route[-1];self.best_distance=distance(self.pose(),self.progress_goal);self.progress_wall=self.team.now;self.log('LOCAL_RETURN' if returning else 'LOCAL_EXECUTE',task=self.task['id'],epoch=self.task['epoch'],resume_generation=self.task['resume_generation'],path=route)
    def stop(self,purpose):
        from std_msgs.msg import Bool
        from control_planner_interface.msg import VehicleExecuteGoal
        self.permit(False);self.ctx['pause_pubs'][self.r].publish(Bool(True));self.ctx['motions'][self.r].cancel();self.ctx['stops'][self.r].send(VehicleExecuteGoal());self.phase='STOPPING';self.stop_purpose=purpose;self.stop_started=self.team.now;self.log('LOCAL_STOP_REQUEST',purpose=purpose)
    def step(self):
        if not self.pose():return
        c=self.ctx['motions'][self.r];s=self.ctx['stops'][self.r]
        if self.phase in ['ACTIVE','RETURNING']:
            d=distance(self.pose(),self.progress_goal)
            if d<self.best_distance-.2:self.best_distance=d;self.progress_wall=self.team.now
            if self.team.now-self.progress_wall>35:raise RuntimeError('no local physical task progress 35s '+self.r)
            local=self.ctx['state'][self.r]
            if time.monotonic()-local['last_odom_wall']>2 or time.monotonic()-local['last_cloud_wall']>2:raise RuntimeError('local sensor watchdog '+self.r)
            if c.terminal():
                target=self.task['start_pose'] if self.phase=='RETURNING' else self.task['path'][-1];err=distance(self.pose(),target)
                if c.status()!=3 or err>=.85:raise RuntimeError('native goal failed '+self.r+' '+str(c.status())+' error '+str(err))
                self.log('LOCAL_GOAL_REACHED',target_error=err,native_status=c.status());self.stop('recovered' if self.phase=='RETURNING' else 'completed');return
            if self.phase=='ACTIVE' and self.team.now-self.last_hb>2.:
                self.fence=self.task['resume_generation'];self.log('HEARTBEAT_EXPIRED',last_hb=self.last_hb,owner=self.r,epoch=self.task['epoch']);self.stop('link_timeout');return
            self.permit(True)
        elif self.phase=='STOPPING':
            self.permit(False)
            if self.team.now-self.stop_started>12:raise RuntimeError('local stop ACK timeout '+self.r)
            if s.terminal() and c.terminal():
                if s.status()!=3 or c.status() not in [2,3,8]:raise RuntimeError('invalid local stop states')
                self.stop_info=dict(native_status=c.status(),stop_status=s.status());self.park_pose=self.pose()[:2];self.park_until=self.ctx['clock_s']()+2.;self.park_max=0.;self.phase='PARKING';self.log('LOCAL_STOP_ACK',**self.stop_info)
        elif self.phase=='PARKING':
            self.permit(False);self.park_max=max(self.park_max,distance(self.pose(),self.park_pose))
            if self.park_max>.08:raise RuntimeError('parking drift exceeded '+self.r)
            if self.ctx['clock_s']()>=self.park_until:
                self.phase={'completed':'DONE','recovered':'RECOVERED','link_timeout':'RETURN_READY' if self.team.case=='C2_range_reunion' else 'PAUSED'}[self.stop_purpose]
                self.log('LOCAL_PARK_VERIFIED',purpose=self.stop_purpose,drift=self.park_max)
                if self.phase=='DONE':self.done_epochs.add((self.task['id'],self.task['epoch']))
        elif self.phase=='RETURN_READY':self.start(True)
        elif self.phase in ['IDLE','READY','PAUSED']:
            self.permit(False)
            owned=[t for t in self.replica.table.values() if t['owner']==self.r and t['state'] in ['COMMITTED','ACTIVE']]
            if not owned:return
            if len(owned)!=1:raise RuntimeError('multiple local owned jobs')
            item=owned[0]
            if (item['id'],item['epoch']) in self.done_epochs:return
            self.task=copy.deepcopy(item)
            ready=all(self.team.stores[self.r].maps.get(src,{}).get('seq',0)>=seq for src,seq in item['map_epochs'])
            if not ready:return
            if self.phase=='IDLE':self.phase='READY';self.log('LOCAL_COMMIT_READY',task=item['id'],epoch=item['epoch'])
            if item['state']=='ACTIVE' and self.team.now-self.last_hb<=1.5 and (self.phase!='PAUSED' or item['resume_generation']>self.fence):self.start()
        else:self.permit(False)
    def status(self,seq):
        pose=self.pose();q=pose[3:] if pose else [0,0,0,1];yaw=math.atan2(2*(q[3]*q[2]+q[0]*q[1]),1-2*(q[1]*q[1]+q[2]*q[2]))
        return dict(kind='STATUS',boot=self.team.boot,robot=self.r,seq=seq,pose=pose,stamp=self.ctx['clock_s'](),yaw=yaw,phase=self.phase,task=self.task['id'] if self.task else None,epoch=self.task['epoch'] if self.task else None,revision=self.replica.revision,table_hash=self.replica.hash,stop_info=self.stop_info,park_drift=self.park_max,map_versions={r:m['seq'] for r,m in self.team.stores[self.r].maps.items()},resume_generation=self.task['resume_generation'] if self.task else None)

class Team:
    def __init__(self,ctx):
        from std_msgs.msg import String
        self.ctx=ctx;self.boot=ctx['out'].name;self.case=ctx['manifest']['case'];self.profile=ctx['manifest']['communication'];self.start_wall=time.monotonic();self.now=0.;self.lock=threading.RLock();self.error=None;self.done=threading.Event();self.log_file=(ctx['out']/'communication.jsonl').open('w',buffering=1024*1024);self.last_log_flush=0.;self.stat_file=ctx['out']/'communication_final.json'
        self.local_pending={};self.coordinator_status={};self.revision=0;self.table={};self.history=[];self.seq=0;self.last_period={};self.requested={};self.served={};self.chunk_resends=0;self.armed=False;self.fault_start=None;self.fault_end=None;self.outage_windows=[];self.down=False;self.pre_outage=None;self.post_outage=None;self.remote_peer={}
        self.peer_pubs={r:ctx['rospy'].Publisher('/'+r+'/s4/peer_state',String,queue_size=1,latch=True) for r in ROBOTS}
        self.stores={}
        for endpoint in ['C']+ROBOTS:
            self.stores[endpoint]=MapStore(self.boot,request=lambda sender,missing,e=endpoint:self.need(e,sender,missing),applied=lambda src,m,e=endpoint:self.applied(e,src,m),tile_cells=int(self.profile['map_chunk_tile_m']/.1))
        self.agents={r:Agent(self,r) for r in ROBOTS}
        self.wire=Wire(self.profile['bytes_per_second'],self.profile['one_way_latency_s'],self.profile['loss_probability'],self.profile['seed'],self.receive,self.log)
        self.thread=threading.Thread(target=self.loop,daemon=True);self.thread.start()
    def log(self,**v):
        self.log_file.write(json.dumps(dict(wall=self.now,**{k:x for k,x in v.items() if k!='wall'}),allow_nan=False)+'\n')
        if self.now-self.last_log_flush>=1. or v.get('event') not in ['TX','RX']:
            self.log_file.flush();self.last_log_flush=self.now
    def native_map(self,r,m):
        with self.lock:self.local_pending[r]=m
    def need(self,receiver,sender,hashes):
        want=[]
        for h in hashes[:self.profile['chunk_request_window']]:
            key=(receiver,sender,h);prev=self.requested.get(key,-1e9)
            if self.now-prev>=self.profile['chunk_retry_wall_s']:
                if key in self.requested:self.chunk_resends+=1
                self.requested[key]=self.now;want.append(h)
        if want:self.wire.send(receiver,sender,dict(kind='NEED',hashes=want),1)
    def applied(self,endpoint,source,m):
        if endpoint=='C':self.ctx['latest_maps'][source]=m
        self.log(event='MAP_APPLIED',endpoint=endpoint,source=source,seq=m['seq'],insertions=m['insertions'],hash=digest(m),final=m['final'])
    def receive(self,src,dst,msg):
        kind=msg['kind']
        if kind=='DIGEST':self.stores[dst].receive_manifest(src,msg['manifest'])
        elif kind=='NEED':
            for h in msg['hashes']:
                key=(dst,src,h)
                if h in self.stores[dst].cas and self.now-self.served.get(key,-1e9)>=.8:
                    self.served[key]=self.now;self.wire.send(dst,src,dict(kind='CHUNK',hash=h,rows=self.stores[dst].cas[h]),3)
        elif kind=='CHUNK':self.stores[dst].receive_chunk(msg['hash'],msg['rows'])
        elif kind=='HB' and dst in self.agents:
            a=self.agents[dst]
            if msg['boot']==self.boot and msg['seq']>a.hb_seq:a.last_hb=self.now;a.hb_seq=msg['seq']
        elif kind=='AUTH' and dst in self.agents:self.agents[dst].replica.apply(msg)
        elif kind=='STATUS' and dst=='C':
            if msg['boot']!=self.boot or msg['seq']<=self.coordinator_status.get(src,{}).get('seq',0):return
            msg['_received_wall']=self.now;self.coordinator_status[src]=msg
            peer=next(r for r in ROBOTS if r!=src);self.wire.send('C',peer,dict(kind='PEER',status=msg),0)
        elif kind=='PEER' and dst in self.agents:
            from std_msgs.msg import String
            p=msg['status'];old=self.remote_peer.get(dst)
            if old and p['seq']<=old['seq']:return
            self.remote_peer[dst]=p
            if p['pose']:self.peer_pubs[dst].publish(String(json.dumps(dict(stamp=p['stamp'],position=p['pose'][:3],yaw=p['yaw']))))
    def set_table(self,table,event):
        with self.lock:
            self.table=copy.deepcopy(table);self.revision+=1;row=dict(event=event,revision=self.revision,table=copy.deepcopy(self.table),wall=self.now);self.history.append(row);self.log(**row)
    def arm(self):
        with self.lock:self.armed=True;self.arm_wall=self.now;self.log(event='FAULT_ARMED',case=self.case)
    def fault(self):
        desired=False
        if self.armed and self.case=='C3_blackout_30s':
            if self.fault_start is None:self.fault_start=self.now
            desired=self.now-self.fault_start<30.
        elif self.armed and self.case=='C2_range_reunion':
            positions=[self.ctx['state'][r]['physical'] for r in ROBOTS]
            desired=all(positions) and distance(*positions)>self.profile['range_m']
            if desired and self.fault_start is None:self.fault_start=self.now
        if desired!=self.down:
            self.down=desired;self.wire.set_down(desired)
            if desired:
                self.outage_windows.append(dict(start=self.now,end=None));self.pre_outage=self.audit();self.log(event='OUTAGE_BEGIN_AUDIT',audit=self.pre_outage)
            else:
                self.fault_end=self.now;self.outage_windows[-1]['end']=self.now;self.post_outage=self.audit();self.log(event='OUTAGE_END_AUDIT',audit=self.post_outage)
    def audit(self):
        return dict(local_sequences={r:self.stores[r].maps.get(r,{}).get('seq') for r in ROBOTS},coordinator_sequences={r:m['seq'] for r,m in self.stores['C'].maps.items()},owner_table=copy.deepcopy(self.table),agent_phases={r:a.phase for r,a in self.agents.items()})
    def periodic(self,name,period):
        if self.now-self.last_period.get(name,-1e9)<period:return False
        self.last_period[name]=self.now;return True
    def step(self):
        self.now=time.monotonic()-self.start_wall;self.wire.now=self.now;self.fault()
        for r,m in list(self.local_pending.items()):self.stores[r].local(m)
        self.local_pending.clear()
        if self.periodic('state',.2):
            self.seq+=1
            for r,a in self.agents.items():self.wire.send(r,'C',a.status(self.seq),0);self.wire.send('C',r,dict(kind='HB',boot=self.boot,seq=self.seq,revision=self.revision),0)
        if self.periodic('authority',.5):
            for r in ROBOTS:self.wire.send('C',r,dict(kind='AUTH',boot=self.boot,revision=self.revision,table=self.table),1)
        if self.periodic('digest',.8):
            for r in ROBOTS:
                if r in self.stores[r].manifests:self.wire.send(r,'C',dict(kind='DIGEST',manifest=self.stores[r].manifests[r]),2)
                peer=next(p for p in ROBOTS if p!=r)
                if peer in self.stores['C'].manifests:self.wire.send('C',r,dict(kind='DIGEST',manifest=self.stores['C'].manifests[peer]),2)
            for endpoint,store in self.stores.items():
                for source in list(store.pending):store.try_apply(source)
        self.wire.tick(self.now)
        for a in self.agents.values():a.step()
    def loop(self):
        try:
            while not self.done.wait(.005):
                with self.lock:self.step()
        except BaseException as e:self.error=repr(e);self.log(event='TEAM_ERROR',error=self.error)
    def converged(self,expected):
        with self.lock:return all(source in self.stores[e].maps and digest(self.stores[e].maps[source])==digest(m) for e in self.stores for source,m in expected.items())
    def save(self):
        with self.lock:
            maps={e:{r:dict(seq=m['seq'],hash=digest(m),cells=len(m['cells']),final=m['final']) for r,m in s.maps.items()} for e,s in self.stores.items()}
            data=dict(case=self.case,profile=self.profile,stats=dict(self.wire.stats),chunk_resends=self.chunk_resends,store_counts={e:dict(s.counts) for e,s in self.stores.items()},outage_windows=self.outage_windows,pre_outage=self.pre_outage,post_outage=self.post_outage,map_endpoints=maps,authority_revision=self.revision,authority_table=self.table,authority_hash=digest(self.table),task_replicas={r:dict(revision=a.replica.revision,hash=a.replica.hash,table=a.replica.table,rejected=a.replica.rejected) for r,a in self.agents.items()},agent_events={r:a.events for r,a in self.agents.items()},history=self.history,error=self.error)
            self.stat_file.write_text(json.dumps(data,indent=2));return data
    def close(self):self.done.set();self.thread.join(timeout=3);self.save();self.log_file.close()
