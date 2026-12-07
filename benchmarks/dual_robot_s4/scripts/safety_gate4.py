#!/usr/bin/env python3
"""Single final command publisher per robot; stale permission or raw command -> stop."""
import threading,time,json
from pathlib import Path
import rospy
from std_msgs.msg import Bool
from geometry_msgs.msg import Twist
class Gate:
    def __init__(self):
        self.data={r:dict(raw=Twist(),raw_wall=0.,allowed=False,permission_wall=0.) for r in ['robot_1','robot_2']};self.lock=threading.RLock();self.sub=[]
        self.pubs={r:rospy.Publisher('/'+r+'/cmd_vel',Twist,queue_size=1) for r in self.data}
        for r in self.data:
            self.sub.append(rospy.Subscriber('/'+r+'/s3/raw_cmd_vel',Twist,lambda m,r=r:self.raw(r,m),queue_size=1))
            self.sub.append(rospy.Subscriber('/'+r+'/s3/motion_permission',Bool,lambda m,r=r:self.permission(r,m),queue_size=1))
        self.thread=threading.Thread(target=self.loop,daemon=True);self.thread.start();rospy.on_shutdown(self.stop)
    def raw(self,r,m):
        with self.lock:self.data[r].update(raw=m,raw_wall=time.monotonic())
    def permission(self,r,m):
        with self.lock:self.data[r].update(allowed=m.data,permission_wall=time.monotonic())
    def stop(self):
        for p in self.pubs.values():p.publish(Twist())
    def loop(self):
        while not rospy.is_shutdown():
            with self.lock:
                now=time.monotonic()
                for r,s in self.data.items():
                    valid=s['allowed'] and now-s['permission_wall']<.65 and now-s['raw_wall']<.65
                    try:self.pubs[r].publish(s['raw'] if valid else Twist())
                    except rospy.ROSException:
                        if rospy.is_shutdown():return
                        raise
            time.sleep(.02)
if __name__=='__main__':rospy.init_node('s3_safety_gate');gate=Gate();rospy.spin()
