#pragma once
#include <ros/ros.h>
#include <nav_msgs/OccupancyGrid.h>
#include <mutex>
#include <cmath>

// Exploration evidence/targets are restricted; transit is deliberately unrestricted.
// A missing, stale, foreign-frame or out-of-order assignment never grants ownership.
namespace rapid_cover_planner {
class TeamTaskConstraint {
  ros::Subscriber sub_;
  nav_msgs::OccupancyGrid map_;
  mutable std::mutex mutex_;
  ros::WallTime received_;
public:
  bool enabled=false;
  int robot_id=1,robot_count=1;
  void init(ros::NodeHandle& nh,ros::NodeHandle& priv) {
    priv.param("team/enabled",enabled,false);
    priv.param("team/robot_id",robot_id,1);
    priv.param("team/robot_count",robot_count,1);
    if(enabled) sub_=nh.subscribe("/team/task_ownership",1,&TeamTaskConstraint::receive,this);
  }
  void receive(const nav_msgs::OccupancyGrid::ConstPtr& m) {
    if(m->header.frame_id!="world" || m->info.resolution<=0 ||
       m->data.size()!=m->info.width*m->info.height ||
       std::abs(m->info.origin.orientation.w-1)>1e-6) return;
    std::lock_guard<std::mutex> lock(mutex_);
    // Header.seq is a ROS transport counter and is rewritten by rospy.
    // map_load_time.sec carries the coordinator's logical ownership epoch.
    if(!map_.data.empty() && m->info.map_load_time.sec<map_.info.map_load_time.sec) return;
    if(!map_.data.empty() && m->info.map_load_time==map_.info.map_load_time && m->data!=map_.data) return;
    map_=*m;received_=ros::WallTime::now();
  }
  bool allows(double x,double y) const {
    if(!enabled) return true;
    std::lock_guard<std::mutex> lock(mutex_);
    if(map_.data.empty() || (ros::WallTime::now()-received_).toSec()>3.) return false;
    int ix=std::floor((x-map_.info.origin.position.x)/map_.info.resolution);
    int iy=std::floor((y-map_.info.origin.position.y)/map_.info.resolution);
    return ix>=0 && iy>=0 && ix<int(map_.info.width) && iy<int(map_.info.height)
      && map_.data[iy*map_.info.width+ix]==robot_id;
  }
  unsigned epoch() const {std::lock_guard<std::mutex> lock(mutex_);return map_.info.map_load_time.sec;}
};
}
