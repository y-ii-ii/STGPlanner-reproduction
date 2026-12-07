#include "rapid_cover_planner/native_team_policy.h"
#include <cassert>
#include <unordered_map>
#include <unordered_set>
#include <vector>
#include <iostream>
using rapid_cover_planner::NativeTeamPolicy;
int main(){
 ros::Time::init();NativeTeamPolicy policy;
 auto s=policy.capture();assert(!s.active&&s.owner(1e6,1e6)==1&&s.priority(1e6,1e6)==0);
 auto m=boost::make_shared<nav_msgs::OccupancyGrid>();m->header.frame_id="world";m->header.seq=999;m->info.map_load_time=ros::Time(7,0);m->info.resolution=4;m->info.width=2;m->info.height=1;m->info.origin.orientation.w=1;m->data={1,2};
 policy.receive(m);s=policy.capture();assert(s.epoch()==7);s.active=true;s.fresh=true;s.id=1;
 assert(s.owner(1,1)==1&&s.owner(5,1)==2&&s.priority(5,1)==2&&s.priority(1,1)==0&&s.priority(-1,0)==1);
 s.fresh=false;assert(s.priority(1,1)==1);s.active=false;assert(s.priority(5,1)==0);
 auto changed=boost::make_shared<nav_msgs::OccupancyGrid>(*m);changed->data={2,1};policy.receive(changed);assert(policy.capture().map.data[0]==1);
 changed->info.map_load_time=ros::Time(6,0);policy.receive(changed);assert(policy.capture().epoch()==7);
 changed->info.map_load_time=ros::Time(8,0);changed->header.seq=1;policy.receive(changed);assert(policy.capture().epoch()==8&&policy.capture().map.data[0]==2);
 changed->info.map_load_time=ros::Time(9,0);changed->info.resolution=0;policy.receive(changed);assert(policy.capture().epoch()==8);
 changed->info.resolution=4;changed->data={1};policy.receive(changed);assert(policy.capture().epoch()==8);
 changed->data={1,2};changed->header.frame_id="robot_2/map";policy.receive(changed);assert(policy.capture().epoch()==8);
 struct Pending {std::unordered_set<int>frontiers;};using History=std::vector<std::unordered_map<int,Pending>>;
 History h={{{1,{{10}}},{3,{{30}}}},{{2,{{20}}}}};std::unordered_set<int>old={11,12};
 rapid_cover_planner::preservePendingOnSwitch(h,1,2,old);
 std::unordered_set<int>all;for(auto&f:h)for(auto&kv:f){assert(kv.first!=2);all.insert(kv.second.frontiers.begin(),kv.second.frontiers.end());}
 assert(all==std::unordered_set<int>({10,11,12,30}));
 rapid_cover_planner::preservePendingOnSwitch(h,2,1,std::unordered_set<int>{20,21});
 all.clear();for(auto&f:h)for(auto&kv:f){assert(kv.first!=1);all.insert(kv.second.frontiers.begin(),kv.second.frontiers.end());}
 assert(all==std::unordered_set<int>({20,21,30}));
 auto n=h.size();rapid_cover_planner::preservePendingOnSwitch(h,2,2,old);assert(h.size()==n);
 std::cout<<"Native preference, logical epoch, stale fallback, and pending-history contracts passed\n";
}
