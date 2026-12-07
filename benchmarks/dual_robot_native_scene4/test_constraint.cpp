#include "rapid_cover_planner/team_task_constraint.h"
#include <iostream>
#include <stdexcept>
void require(bool b){if(!b)throw std::runtime_error("constraint test failed");}
int main(){
 rapid_cover_planner::TeamTaskConstraint c;c.enabled=true;c.robot_id=1;
 require(!c.allows(0,0));auto m=boost::make_shared<nav_msgs::OccupancyGrid>();m->header.frame_id="world";m->header.seq=42;m->info.map_load_time=ros::Time(2);m->info.resolution=8;m->info.width=2;m->info.height=1;m->info.origin.orientation.w=1;m->data={1,2};c.receive(m);
 require(c.allows(1,1));require(!c.allows(9,1));require(!c.allows(-.01,1));require(!c.allows(16,1));require(c.epoch()==2);
 m->header.seq=99;c.receive(m);require(c.epoch()==2);
 m->data={2,1};c.receive(m);require(c.allows(1,1));
 m->info.map_load_time=ros::Time(1);c.receive(m);require(c.allows(1,1));
 m->info.map_load_time=ros::Time(3);m->header.frame_id="foreign";c.receive(m);require(c.epoch()==2);
 m->header.frame_id="world";m->data={1};c.receive(m);require(c.epoch()==2);
 c.enabled=false;require(c.allows(-999,999));std::cout<<"12 native ownership checks passed\n";
}
