#include "rapid_cover_planner/remote_observation.h"
#include <cassert>
#include <iostream>
int main(){
 sensor_msgs::PointCloud2 cloud;nav_msgs::Odometry odom;
 cloud.header.frame_id="robot_2/velodyne";odom.header.frame_id="world";odom.child_frame_id="robot_2/sensor";
 cloud.header.stamp=ros::Time(15230,1000);odom.header.stamp=cloud.header.stamp;odom.pose.pose.orientation.w=1;odom.pose.pose.position.x=20;
 auto valid=[&](){return rapid_cover_planner::validRemoteObservation(cloud,odom,"robot_2/","world");};
 assert(valid());odom.header.stamp.nsec++;assert(!valid());odom.header.stamp=cloud.header.stamp;
 odom.child_frame_id="robot_1/sensor";assert(!valid());odom.child_frame_id="robot_2/sensor";
 cloud.header.frame_id="robot_1/velodyne";assert(!valid());cloud.header.frame_id="robot_2/velodyne";
 odom.header.frame_id="robot_2/map";assert(!valid());odom.header.frame_id="world";
 odom.pose.pose.orientation.w=0;assert(!valid());odom.pose.pose.orientation.w=1;
 odom.pose.pose.position.x=NAN;assert(!valid());odom.pose.pose.position.x=20;assert(valid());
 assert(!rapid_cover_planner::validRemoteObservation(cloud,odom,"","world"));
 std::cout<<"Remote source identity, exact stamps, world frame and finite-pose contracts passed\n";
}
