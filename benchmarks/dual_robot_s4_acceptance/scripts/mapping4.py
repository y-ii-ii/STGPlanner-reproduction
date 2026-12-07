#!/usr/bin/env python3
import sys,json,math,threading,time,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'dual_robot_s2'))
import numpy as np
import rospy,message_filters
from std_msgs.msg import String
from std_srvs.srv import Trigger,TriggerResponse
from sensor_msgs.msg import PointCloud2
from nav_msgs.msg import Odometry
from map_core import Fusion,transform,peer_keep

def xyz(msg):
    offsets={f.name:f.offset for f in msg.fields};endian='>' if msg.is_bigendian else '<'
    dtype=np.dtype({'names':['x','y','z'],'formats':[endian+'f4']*3,'offsets':[offsets[k] for k in ['x','y','z']],'itemsize':msg.point_step})
    data=np.ndarray((msg.height,msg.width),dtype=dtype,buffer=msg.data,strides=(msg.row_step,msg.point_step))
    return np.column_stack([data[k].ravel() for k in ['x','y','z']])

class Team:
    def __init__(self):
        self.out=Path(rospy.get_param('~output'));self.out.mkdir(parents=True,exist_ok=True)
        self.yaw1=rospy.get_param('~yaw1',0.);self.x1=rospy.get_param('~x1',0.);self.y1=rospy.get_param('~y1',0.);self.yaw2=rospy.get_param('~yaw2',0.);self.x2=rospy.get_param('~x2',0.);self.y2=rospy.get_param('~y2',3.);self.shadow=rospy.get_param('~shadow',False);self.filtered_planner=rospy.get_param('~filtered_planner',False)
        self.lock=threading.RLock();self.fusion=Fusion();self.latest={};self.peer={};self.frozen=False;self.subs=[];self.syncs=[];self.pubs={};self.last={};self.local={r:[] for r in ['robot_1','robot_2']};self.shadow_latest=None;self.samples=set()
        self.stats={r:dict(keyframes=0,raw_points=0,removed_points=0,fresh_peer_frames=0,stale_peer_frames=0,geometry_matches=0,max_geometry_error_m=0.,first_pose=None,last_pose=None) for r in self.local}
        self.metrics=rospy.Publisher('~metrics',String,queue_size=1,latch=True)
        for r in self.local:
            root='/'+r
            self.pubs[r]={k:rospy.Publisher(root+'/s2/'+k,t,queue_size=10) for k,t in [('cloud',PointCloud2),('raw_cloud',PointCloud2),('odom',Odometry)]}
            self.subs.append(rospy.Subscriber(root+'/s4/peer_state',String,self.peer_cb,callback_args=r,queue_size=1))
            self.subs.append(rospy.Subscriber(root+'/s2_native/snapshot',String,self.snap_cb,callback_args=r,queue_size=2,buff_size=16*1024*1024))
            self.subs.append(rospy.Subscriber(root+'/registered_local_cloud',PointCloud2,self.local_cb,callback_args=r,queue_size=1,buff_size=4*1024*1024))
            self.subs.append(rospy.Subscriber(root+'/registered_point_cloud',PointCloud2,self.world_cb,callback_args=r,queue_size=1,buff_size=4*1024*1024))
            c=message_filters.Subscriber(root+'/velodyne/velodyne_points',PointCloud2,queue_size=3,buff_size=4*1024*1024)
            o=message_filters.Subscriber(root+'/sensor_to_world/odometry',Odometry,queue_size=30)
            sync=message_filters.ApproximateTimeSynchronizer([c,o],30,.03);sync.registerCallback(lambda cloud,odom,r=r:self.cloud_cb(r,cloud,odom));self.syncs.append(sync);self.subs.extend([c,o])
        if self.shadow:self.subs.append(rospy.Subscriber('/robot_1/s2_shadow/snapshot',String,self.shadow_cb,queue_size=2,buff_size=16*1024*1024))
        self.s1=rospy.Service('~freeze',Trigger,self.freeze);self.s2=rospy.Service('~save',Trigger,self.save);self.s3=rospy.Service('~checkpoint',Trigger,self.checkpoint)
    def peer_cb(self,m,r):
        # r is the receiving robot. This is a delivered, source-stamped team message.
        p=json.loads(m.data)
        with self.lock:self.peer[r]=p
    def cloud_cb(self,r,cloud,odom):
        with self.lock:
            if self.frozen:return
            stamp=cloud.header.stamp.to_sec()
            if stamp-self.last.get(r,0)<.5:return
            # All consumers must exist before the common stream starts.
            required=3+int(self.shadow and r=='robot_1')+int(self.filtered_planner)
            if self.pubs[r]['odom'].get_num_connections()<required or self.pubs[r]['cloud'].get_num_connections()<3+int(self.filtered_planner):return
            points=xyz(cloud);p=odom.pose.pose.position;q=odom.pose.pose.orientation
            world=transform(points,[p.x,p.y,p.z],[q.x,q.y,q.z,q.w])
            # Two-hop team delay affects only measured body-return filtering.
            # This never adds rays/endpoints or changes the raw safety stream.
            keep,fresh=peer_keep(world,self.peer.get(r),stamp,max_age=.75)
            # Copy original records, including all non-XYZ fields; preserve raw local frame.
            records=np.ndarray((cloud.height,cloud.width),dtype=np.dtype('V'+str(cloud.point_step)),buffer=cloud.data,strides=(cloud.row_step,cloud.point_step)).ravel()
            masked=PointCloud2();masked.header=cloud.header;masked.height=1;masked.width=int(keep.sum());masked.fields=cloud.fields;masked.is_bigendian=cloud.is_bigendian;masked.point_step=cloud.point_step;masked.row_step=masked.width*masked.point_step;masked.is_dense=cloud.is_dense;masked.data=records[keep].tobytes()
            # Equal stamps avoid introducing a new time offset into the native approximate synchronizer.
            import copy
            matched=copy.deepcopy(odom);matched.header.stamp=cloud.header.stamp
            self.pubs[r]['odom'].publish(matched);self.pubs[r]['cloud'].publish(masked);self.pubs[r]['raw_cloud'].publish(cloud)
            self.last[r]=stamp;s=self.stats[r];s['keyframes']+=1;s['raw_points']+=len(points);s['removed_points']+=int((~keep).sum());s['fresh_peer_frames' if fresh else 'stale_peer_frames']+=1
            pose=[p.x,p.y,p.z,q.x,q.y,q.z,q.w]
            if s['first_pose'] is None:s['first_pose']=pose
            s['last_pose']=pose
            if r not in self.samples:
                sample=self.out/(r+'_filter_sample');sample.mkdir();indices=np.flatnonzero(keep)
                (sample/'raw_records.bin').write_bytes(records.tobytes());(sample/'kept_records.bin').write_bytes(masked.data);np.save(sample/'kept_indices.npy',indices)
                (sample/'metadata.json').write_text(json.dumps(dict(point_step=cloud.point_step,fields=[dict(name=f.name,offset=f.offset,datatype=f.datatype,count=f.count) for f in cloud.fields],raw_points=len(points),kept_points=len(indices),stamp=stamp,frame=cloud.header.frame_id,sensor_pose=pose,peer=self.peer.get(r),is_bigendian=cloud.is_bigendian),indent=2));self.samples.add(r)
    def local_cb(self,m,r):
        if m.width*m.height<32:return
        points=xyz(m)[:32];yaw=self.yaw2 if r=='robot_2' else self.yaw1
        expected=transform(points,[self.x2 if r=='robot_2' else self.x1,self.y2 if r=='robot_2' else self.y1,.456],[0,0,math.sin(yaw/2),math.cos(yaw/2)])
        with self.lock:self.local[r]=(self.local[r]+[(m.width,expected)])[-15:]
    def world_cb(self,m,r):
        if m.width*m.height<32:return
        points=xyz(m)[:32]
        with self.lock:
            errors=[float(np.max(np.abs(points-p))) for width,p in self.local[r] if width==m.width]
            if errors and min(errors)<.002:
                self.stats[r]['geometry_matches']+=1;self.stats[r]['max_geometry_error_m']=max(self.stats[r]['max_geometry_error_m'],min(errors))
    def snap_cb(self,m,r):
        try:
            parsed=json.loads(m.data)
            if parsed['source']!=r:raise ValueError('source differs from topic')
            with self.lock:
                status=self.fusion.ingest(parsed)
                if status=='accepted':self.latest[r]=parsed
                self.metrics.publish(String(json.dumps(self.fusion.metrics())))
        except Exception as e:rospy.logerr('snapshot: %s',e)
    def freeze(self,_):
        with self.lock:
            self.frozen=True;(self.out/'bridge_stats.json').write_text(json.dumps(self.stats,indent=2))
        return TriggerResponse(True,'keyframes frozen')
    def shadow_cb(self,m):
        with self.lock:self.shadow_latest=json.loads(m.data)
    def checkpoint(self,_):
        with self.lock:
            if not self.shadow_latest or len(self.latest)!=2 or min([m['insertions'] for m in self.latest.values()]+[self.shadow_latest['insertions']])<8:return TriggerResponse(False,'wait for eight mapping insertions')
            (self.out/'pre_motion.json').write_text(json.dumps(dict(masked=self.latest,raw_shadow=self.shadow_latest,peer=self.peer)))
        return TriggerResponse(True,'pre-motion maps saved')
    def save(self,_):
        with self.lock:
            if not self.frozen or len(self.latest)!=2 or not all(v['final'] for v in self.latest.values()):return TriggerResponse(False,'require two final snapshots after freeze')
            before=self.fusion.fused();tests={}
            for r,m in self.latest.items():
                tests[r+'_duplicate']=self.fusion.ingest(m)=='duplicate'
                import copy
                stale=copy.deepcopy(m);stale['seq']-=1;stale['cells']=[];tests[r+'_stale']=self.fusion.ingest(stale)=='stale'
                bad=copy.deepcopy(m);bad['frame']='foreign';tests[r+'_bad_frame']=self.fusion.ingest(bad)=='rejected'
            tests['unchanged_after_injection']=before==self.fusion.fused()
            fused=self.fusion.fused()
            with (self.out/'fused_cells.csv').open('w',newline='') as f:
                w=csv.writer(f);w.writerow(['ix','iy','iz','state','conflict']);w.writerows([list(k)+list(v) for k,v in sorted(fused.items())])
            metrics=self.fusion.metrics();metrics.update(fused_3d_cells=len(fused),conflict_cells=sum(v[1] for v in fused.values()),transport_checks=tests,source_metadata={r:{k:v for k,v in m.items() if k!='cells'} for r,m in self.latest.items()})
            (self.out/'final_metrics.json').write_text(json.dumps(metrics,indent=2));(self.out/'bridge_stats.json').write_text(json.dumps(self.stats,indent=2))
        return TriggerResponse(all(tests.values()),'saved')
if __name__=='__main__':rospy.init_node('team_s2');team=Team();rospy.spin()
