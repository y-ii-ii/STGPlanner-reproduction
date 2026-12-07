#include "heri_graph_cover_planner/heri_graph_cover_planner.h"
#include <std_msgs/String.h>
#include <queue>
#include <map>
#include <sstream>
#include <iomanip>
#include "rapid_cover_planner/team_grid_search.h"

namespace heri_graph_cover_planner {
// Native observed-map frontier coverage. No scorer, saved map, Gazebo geometry,
// branch gateway or fixed mission endpoint enters this routine.
void HeriGraphCoverPlanner::initializeTeam(const Point3D& current) {
  std::lock_guard<std::mutex> guard(planner_mutex_);
  team_path_.clear();tsp_path_.clear();path_segments_.clear();tour_points_.clear();
  no_frontier_left_=true;team_target_tile_=-1;
  const auto& g=global_topo_map_->grid_map_;
  const int nx=g.grid_x_num_,ny=g.grid_y_num_,n=nx*ny;
  auto id=[ny](int x,int y){return x*ny+y;};
  auto in=[nx,ny](int x,int y){return x>=0&&y>=0&&x<nx&&y<ny;};
  auto mat=[&](int x,int y){return global_topo_map_->grid_map_image_.at<unsigned char>(global_topo_map_->index2CvPoint(Index2D(x,y)));};
  std::vector<bool> free(n,false);
  bool peer=team_constraint_.robot_count>1 && (ros::WallTime::now()-team_peer_received_).toSec()<1.;
  for(int x=0;x<nx;++x)for(int y=0;y<ny;++y){
    bool ok=mat(x,y)==255 && g.grids_[x][y].status==perception::Free;
    // Native known-free transit only; one cell obstacle clearance, unknown blocked.
    if(ok)for(int dx=-1;dx<=1;++dx)for(int dy=-1;dy<=1;++dy)
      if(in(x+dx,y+dy)&&mat(x+dx,y+dy)==0)ok=false;
    auto p=g.getGridCenter(id(x,y));
    if(peer&&std::hypot(p.x()-team_peer_.x,p.y()-team_peer_.y)<.9)ok=false;
    free[id(x,y)]=ok;
  }
  int root=-1;double near=1.01;
  for(int u=0;u<n;++u)if(free[u]){auto p=g.getGridCenter(u);double d=std::hypot(p.x()-current.x(),p.y()-current.y());if(d<near){near=d;root=u;}}
  rapid_cover_planner::TeamGridSearch search(nx,ny,g.grid_size_,free,root);
  const auto& cost=search.cost;
  struct Bid {int u=-1,gain=0;double cost=INFINITY;};std::map<int,Bid> bids;
  std::vector<int> candidates;
  for(int x=1;x<nx-1;++x)for(int y=1;y<ny-1;++y){
    int u=id(x,y);if(!std::isfinite(cost[u])||cost[u]<2.)continue;
    bool boundary=false;for(int dx=-1;dx<=1;++dx)for(int dy=-1;dy<=1;++dy){auto s=g.grids_[x+dx][y+dy].status;if(s==perception::Empty||s==perception::Unknown)boundary=true;}
    if(!boundary)continue;
    auto p=g.getGridCenter(u);int tx=std::floor((p.x()+56.)/8.),ty=std::floor((p.y()+24.)/8.);
    if(tx<0||tx>=18||ty<0||ty>=16)continue;int tile=ty*18+tx;
    auto& b=bids[tile];++b.gain;if(cost[u]<b.cost){b.u=u;b.cost=cost[u];}candidates.push_back(u);
  }
  std::ostringstream js;js<<std::setprecision(10)<<"{\"robot\":"<<team_constraint_.robot_id<<",\"stamp\":"<<ros::Time::now().toSec()<<",\"root_connected\":"<<(root>=0?"true":"false")<<",\"bids\":[";
  bool first=true;for(auto& kv:bids){auto p=g.getGridCenter(kv.second.u);if(!first)js<<",";first=false;js<<"["<<kv.first<<","<<p.x()<<","<<p.y()<<","<<kv.second.cost<<","<<kv.second.gain<<"]";}
  js<<"]}";std_msgs::String message;message.data=js.str();team_bids_pub_.publish(message);
  // Completed/blocked targets receive finite cooldown, so undiscovered space is
  // reconsidered later rather than permanently deleted by another robot's task.
  static std::vector<std::pair<Point3D,double>> visits;
  double now=ros::Time::now().toSec();
  if(goal_point_.distanceXY(current)<2. && team_plan_epoch_>0){
    bool duplicate=false;for(auto&v:visits)if(v.first.distanceXY(goal_point_)<2.&&now-v.second<20.)duplicate=true;
    if(!duplicate)visits.push_back({goal_point_,now});
  }
  std::vector<double> blocked;nh_private_.getParam("team/blocked_targets",blocked);
  int best=-1;double best_score=INFINITY;
  for(int u:candidates){auto p=g.getGridCenter(u);if(!team_constraint_.allows(p.x(),p.y()))continue;
    int tile=int(std::floor((p.y()+24.)/8.))*18+int(std::floor((p.x()+56.)/8.));
    Point3D target(p.x(),p.y(),current.z());double score=cost[u]+8./std::sqrt(double(bids[tile].gain));
    for(auto& v:visits)if(now-v.second<60.&&v.first.distanceXY(target)<3.)score+=30.;
    bool exclude=false;for(size_t i=0;i+2<blocked.size();i+=3)if(blocked[i+2]>now&&std::hypot(p.x()-blocked[i],p.y()-blocked[i+1])<3.)exclude=true;
    if(exclude)continue;
    if(team_plan_epoch_ && goal_point_.distanceXY(current)>2. && goal_point_.distanceXY(target)<1.)score-=5.;
    if(score<best_score){best_score=score;best=u;team_target_tile_=tile;}
  }
  team_plan_epoch_=team_constraint_.epoch();
  if(best>=0){
    auto reverse=search.path(best);team_path_.push_back(current);
    // Retain the native grid path: the local controller handles curvature. No
    // unsafe start->goal fallback and no unknown-space shortcut is permitted.
    for(int u:reverse){auto p=g.getGridCenter(u);team_path_.emplace_back(p.x(),p.y(),current.z());}
    goal_point_=team_path_.back();tour_points_.insert(goal_point_);no_frontier_left_=false;
  }
  std::ostringstream status;status<<std::setprecision(10)<<"{\"epoch\":"<<team_plan_epoch_<<",\"tile\":"<<team_target_tile_<<",\"status\":\""<<(best>=0?"ACTIVE":"IDLE_LIVE")<<"\",\"x\":"<<(best>=0?goal_point_.x():current.x())<<",\"y\":"<<(best>=0?goal_point_.y():current.y())<<",\"path_points\":"<<team_path_.size()<<",\"reachable_candidates\":"<<candidates.size()<<"}";
  message.data=status.str();team_plan_pub_.publish(message);
}
}
