"""Large synthetic team messages with a fake clock. No ROS, Gazebo or saved native-map input."""
import copy
import transport4
def exercise(module=transport4,window=8,retry=1.6,tile_cells=20,blackout=True):
    stores={};last={};served={};now=[0.];resends=[0];w=None
    def need(receiver,sender,hashes):
        want=[]
        for h in hashes[:window]:
            k=(receiver,sender,h)
            if now[0]-last.get(k,-1e9)>=retry:
                if k in last:resends[0]+=1
                last[k]=now[0];want.append(h)
        if want:w.send(receiver,sender,dict(kind='NEED',hashes=want),1)
    for e in ['C','robot_1','robot_2']:
        args=dict(request=lambda sender,hs,e=e:need(e,sender,hs))
        if module is transport4:args['tile_cells']=tile_cells
        stores[e]=module.MapStore('trial',**args)
    def receive(src,dst,m):
        k=m['kind']
        if k=='DIGEST':stores[dst].receive_manifest(src,m['manifest'])
        elif k=='NEED':
            for h in m['hashes']:
                key=(dst,src,h)
                if h in stores[dst].cas and now[0]-served.get(key,-1e9)>=.8:
                    served[key]=now[0];w.send(dst,src,dict(kind='CHUNK',hash=h,rows=stores[dst].cas[h]),3)
        elif k=='CHUNK':stores[dst].receive_chunk(m['hash'],m['rows'])
        elif k=='STATUS':w.send('C','robot_2' if src=='robot_1' else 'robot_1',dict(kind='PEER',status=m),0)
    w=module.Wire(125000,.1,.05,4102,receive);expected={};first_converged=None
    def local(version):
        for r in ['robot_1','robot_2']:
            m=dict(schema=2,source=r,boot='trial',seq=version,frame='world',origin=[0,0,0],resolution=.1,state_method='actual_leaf_iterator',pose_epoch=1,insertions=version,final=version==3,cells=[[x,y,0,2 if version==3 and x>90 and y>0 else 1] for x in range(-110,110+10*(version-1)) for y in range(-50,50)])
            stores[r].local(m);expected[r]=m
    local(1)
    for i in range(5000):
        now[0]=i*.02;w.now=now[0]
        if i==300:local(2)
        if i==1000:local(3)
        w.set_down(blackout and 10<=now[0]<40)
        if i%10==0:
            for r in ['robot_1','robot_2']:w.send(r,'C',dict(kind='STATUS',robot=r,pose=[1,2,0],seq=i),0);w.send('C',r,dict(kind='HB',seq=i),0)
        if i%25==0:
            for r in ['robot_1','robot_2']:w.send('C',r,dict(kind='AUTH',paths=[[j*.1,j*.1] for j in range(100)]),1)
        if i%40==0:
            for r in ['robot_1','robot_2']:
                w.send(r,'C',dict(kind='DIGEST',manifest=stores[r].manifests[r]),2);peer='robot_1' if r=='robot_2' else 'robot_2'
                if peer in stores['C'].manifests:w.send('C',r,dict(kind='DIGEST',manifest=stores['C'].manifests[peer]),2)
            for e in stores:
                for source in list(stores[e].pending):stores[e].try_apply(source)
        w.tick(now[0])
        if i>2000 and first_converged is None and all(r in s.maps and module.digest(s.maps[r])==module.digest(m) for s in stores.values() for r,m in expected.items()):first_converged=now[0]
    return dict(converged=first_converged is not None,first_final_convergence_wall_s=first_converged,chunk_resends=resends[0],max_queue=max(s['queue_peak'] for s in w.stats.values()),wire_bytes=sum(s['wire_bytes'] for s in w.stats.values()),lost_frames=sum(s['lost_frames'] for s in w.stats.values()),grid_cells_per_source=len(expected['robot_1']['cells']),blackout_wall_s=30 if blackout else 0,native_map_replay=False,new_Gazebo_trials=0)
