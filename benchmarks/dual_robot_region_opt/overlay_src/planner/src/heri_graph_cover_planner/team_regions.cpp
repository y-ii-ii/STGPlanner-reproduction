#include "heri_graph_cover_planner/heri_graph_cover_planner.h"
#include "rapid_cover_planner/region_layout.h"
#include "rapid_cover_planner/team_grid_search.h"
#include <map>
#include <set>
#include <sstream>
#include <iomanip>

namespace heri_graph_cover_planner {
void HeriGraphCoverPlanner::initTeamRegions(){
 nh_private_.param("team/regions_enabled",team_regions_enabled_,false);
 if(team_regions_enabled_&&global_topo_map_->team_policy_.active())team_region_sources_sub_=nh_.subscribe("/team/region_candidates",1,&HeriGraphCoverPlanner::receiveTeamSources,this);
}
void HeriGraphCoverPlanner::receiveTeamSources(const geometry_msgs::PoseArray::ConstPtr&m){
 if(m->header.frame_id!="world"||std::abs(ros::Time::now().toSec()-m->header.stamp.toSec())>5.||m->poses.size()>1200)return;
 std::vector<Point2D>points;for(auto const&p:m->poses){if(!std::isfinite(p.position.x)||!std::isfinite(p.position.y))return;points.emplace_back(p.position.x,p.position.y);}
 std::lock_guard<std::mutex>guard(team_region_sources_mutex_);team_shared_sources_=points;team_shared_sources_stamp_=m->header.stamp.toSec();
}
void HeriGraphCoverPlanner::updateTeamRegions(const Point3D&current){
 using Layout=rapid_cover_planner::RegionLayout;
 if(!team_regions_enabled_||!global_topo_map_->team_policy_.active())return;
 double now=ros::Time::now().toSec();if(now-team_catalog_stamp_<1.5)return;team_catalog_stamp_=now;++team_catalog_refreshes_;
 auto&gm=*global_topo_map_;auto const&g=gm.grid_map_;team_region_candidates_.clear();
 std::map<std::pair<int,int>,Point3D>frontier_xy;
 {std::lock_guard<std::mutex>guard(gm.ufomap_->map_mutex_);
  auto add=[&](const ufo::map::Code&code){
   // Recheck distant cached frontiers against the CURRENT fused observations.
   if(!gm.ufomap_->isFrontier(code)){++team_pruned_stale_;return;}
   auto f=gm.ufomap_->map_.toCoord(code.toKey());frontier_xy.emplace(std::make_pair(int(std::floor(f.x()/.4)),int(std::floor(f.y()/.4))),Point3D(f.x(),f.y(),f.z()));
  };
  for(auto const&code:gm.ufomap_->global_frontier_cells_)add(code);
  for(auto const&code:gm.ufomap_->local_frontier_cells_)add(code);
 }
 std::vector<Point3D>frontiers;std::map<std::pair<int,int>,std::vector<int>>bins;
 for(auto const&kv:frontier_xy){int u=frontiers.size();frontiers.push_back(kv.second);bins[{int(std::floor(kv.second.x()/2.)),int(std::floor(kv.second.y()/2.))}].push_back(u);}
 auto neighbors=[&](const Point2D&p){std::vector<std::pair<double,int>>found;int x=std::floor(p.x()/2.),y=std::floor(p.y()/2.);
  for(int dx=-2;dx<=2;++dx)for(int dy=-2;dy<=2;++dy){auto it=bins.find({x+dx,y+dy});if(it==bins.end())continue;for(int u:it->second){double d=std::hypot(frontiers[u].x()-p.x(),frontiers[u].y()-p.y());if(d<=3.)found.push_back({d,u});}}
  std::sort(found.begin(),found.end());if(found.size()>8)found.resize(8);return found;
 };
 std::map<std::pair<int,int>,Point2D>own,all;
 std::set<int>labels(gm.local_frontier_labels_.begin(),gm.local_frontier_labels_.end());
 for(auto const&frame:history_missed_branches_)for(auto const&entry:frame)labels.insert(entry.second.frontiers.begin(),entry.second.frontiers.end());
 auto add_source=[&](const Point2D&p,bool native){if(Layout::key(p.x(),p.y())<0||neighbors(p).empty())return;auto key=std::make_pair(int(std::round(p.x()/.4)),int(std::round(p.y()/.4)));all.emplace(key,p);if(native)own.emplace(key,p);};
 // Complementary backfill proposals use CURRENT native UFO frontiers only.
 // One actual observed frontier per4m bin bounds communication; no score/world
 // cells enter this catalogue. The native leader remains its original planner.
 std::set<std::pair<int,int>>backfill_bins;
 for(auto const&f:frontiers){auto bin=std::make_pair(int(std::floor(f.x()/4.)),int(std::floor(f.y()/4.)));if(backfill_bins.insert(bin).second)add_source(Point2D(f.x(),f.y()),true);}
 for(int label:labels){if(label<0||boost::vertex_by_label(label,gm.heriTopo_)>=boost::num_vertices(gm.heriTopo_)||gm.heriTopo_[label].confirmed)continue;add_source(gm.index2Point(gm.nodeLabel2Index(label)),true);}
 {std::lock_guard<std::mutex>guard(team_region_sources_mutex_);if(now-team_shared_sources_stamp_<=5.)for(auto const&p:team_shared_sources_)add_source(p,false);}
 int nx=0,ny=0,root=-1;std::vector<bool>free;
 if(!g.grids_.empty()&&!g.grids_[0].empty()){nx=g.grid_x_num_;ny=g.grid_y_num_;free.assign(nx*ny,false);double nearest=.65;
  for(int x=0;x<nx;++x)for(int y=0;y<ny;++y){int u=x*ny+y;free[u]=g.grids_[x][y].status==Free;if(free[u]){auto p=g.getGridCenter(u);double d=std::hypot(p.x()-current.x(),p.y()-current.y());if(d<nearest){nearest=d;root=u;}}}
 }
 rapid_cover_planner::TeamGridSearch search(nx,ny,nx>0?g.grid_size_:.4,free,root);
 std::vector<std::set<int>>region_frontiers(Layout::size);std::vector<std::vector<RegionCandidate>>candidates(Layout::size);
 auto safe_view=[&](int x,int y){if(x<=0||y<=0||x+1>=nx||y+1>=ny)return false;for(int a=-1;a<=1;++a)for(int b=-1;b<=1;++b)if(!free[(x+a)*ny+y+b])return false;return true;};
 for(auto const&kv:all){auto p=kv.second;int region=Layout::key(p.x(),p.y());
  for(auto const&item:neighbors(p)){int fi=item.second;region_frontiers[region].insert(fi);auto f=frontiers[fi];if(root<0||isExecutionDeferred(f.x(),f.y()))continue;
   auto index=g.getIndexInMap2D(Point2D(f.x(),f.y()));double best=INFINITY;int chosen=-1;
   for(int dx=-3;dx<=3;++dx)for(int dy=-3;dy<=3;++dy){int x=index.x()+dx,y=index.y()+dy;if(x<0||y<0||x>=nx||y>=ny||!safe_view(x,y))continue;int u=x*ny+y;if(!std::isfinite(search.cost[u]))continue;auto q=g.getGridCenter(u);double gap=std::hypot(q.x()-f.x(),q.y()-f.y());if(gap>1.6||isExecutionDeferred(q.x(),q.y()))continue;if(search.cost[u]<best){best=search.cost[u];chosen=u;}}
   if(chosen>=0){auto q=g.getGridCenter(chosen);candidates[region].push_back({region,Point3D(q.x(),q.y(),current.z()),f,best});}
  }
 }
 for(auto&v:candidates){std::sort(v.begin(),v.end(),[](const RegionCandidate&a,const RegionCandidate&b){return a.cost<b.cost;});std::vector<RegionCandidate>kept;for(auto const&c:v){bool distinct=true;for(auto const&k:kept)if(std::hypot(k.view.x()-c.view.x(),k.view.y()-c.view.y())<1.6)distinct=false;if(distinct){kept.push_back(c);if(kept.size()==4)break;}}v=kept;for(auto const&c:v)team_region_candidates_.push_back(c);}
 std::ostringstream s;s<<std::setprecision(12)<<"{\"schema\":2,\"source\":\"SHARED_NATIVE_BRANCH_AND_UFO_BACKFILL\",\"robot\":"<<gm.team_policy_.robotId()<<",\"stamp\":"<<now<<",\"root_connected\":"<<(root>=0?"true":"false")<<",\"native_pending_labels\":"<<labels.size()<<",\"source_points\":[";bool first=true;
 for(auto const&kv:own){if(!first)s<<",";first=false;s<<"["<<kv.second.x()<<","<<kv.second.y()<<"]";}s<<"],\"frontier_counts\":[";
 for(int r=0;r<Layout::size;++r){if(r)s<<",";s<<region_frontiers[r].size();}s<<"],\"region_versions\":[";
 for(int r=0;r<Layout::size;++r){if(r)s<<",";unsigned long long hash=0;for(int u:region_frontiers[r]){auto p=frontiers[u];long long x=std::llround(p.x()/.4),y=std::llround(p.y()/.4);hash^=(static_cast<unsigned long long>(x)*73856093ULL)^(static_cast<unsigned long long>(y)*19349663ULL);}s<<hash;}s<<"],\"bids\":[";first=true;
 for(int r=0;r<Layout::size;++r)if(!candidates[r].empty()){auto const&c=candidates[r].front();if(!first)s<<",";first=false;s<<"["<<r<<","<<c.view.x()<<","<<c.view.y()<<","<<c.cost<<","<<region_frontiers[r].size()<<","<<c.evidence.x()<<","<<c.evidence.y()<<"]";}
 s<<"],\"source_quantization_m\":4,\"catalog_refreshes\":"<<team_catalog_refreshes_<<",\"pruned_stale_frontiers\":"<<team_pruned_stale_<<"}";team_region_catalog_json_=s.str();
}
bool HeriGraphCoverPlanner::applyTeamRegions(const Point3D&current){
 team_region_active_=false;team_region_standby_=false;team_region_guided_=false;team_selected_region_=-1;
 if(!team_regions_enabled_||!global_topo_map_->team_policy_.active()||team_region_catalog_json_.empty()||initilize_num_<=1)return false;
 auto policy=global_topo_map_->team_policy_.capture();if(!policy.fresh)return false;
 if(policy.map.info.map_load_time.nsec==2&&policy.id==1){
  auto&gm=*global_topo_map_;std::set<int>pending(gm.local_frontier_labels_.begin(),gm.local_frontier_labels_.end());
  for(auto const&frame:history_missed_branches_)for(auto const&entry:frame)pending.insert(entry.second.frontiers.begin(),entry.second.frontiers.end());
  for(int label:pending)if(label>=0&&boost::vertex_by_label(label,gm.heriTopo_)<boost::num_vertices(gm.heriTopo_)&&!gm.heriTopo_[label].confirmed){auto p=gm.index2Point(gm.nodeLabel2Index(label));if(policy.owner(p.x(),p.y())!=2)return false;}
  // All native branches are delegated or exhausted: observe other CURRENT
  // native UFO frontiers while the lower-cost peer completes its branch.
 }
 if(policy.map.info.map_load_time.nsec!=2&&std::any_of(policy.map.data.begin(),policy.map.data.end(),[](int v){return v<0;}))return false; // Explicit native rescue, never "completed".
 const RegionCandidate*selected=nullptr;double best=INFINITY;
 for(auto const&c:team_region_candidates_){if(c.region>=int(policy.map.data.size())||policy.map.data[c.region]!=policy.id||isExecutionDeferred(c.view.x(),c.view.y())||isExecutionDeferred(c.evidence.x(),c.evidence.y()))continue;double score=c.cost;if(score<best){best=score;selected=&c;}}
 // Preserve the original long native branch whenever it represents the owned
 // pending frontier. Connected grid guidance is only a peer-task access bridge.
 auto&gm=*global_topo_map_;auto valid=[&](int n){return n>=0&&boost::vertex_by_label(n,gm.heriTopo_)<boost::num_vertices(gm.heriTopo_);};
 int branch=-1;double nearest=INFINITY;utils::NodeSet old_pending;
 if(selected)for(int label:gm.local_frontier_labels_){if(!valid(label)||gm.heriTopo_[label].confirmed)continue;int b=gm.heriTopo_[label].parent_branch_label;if(!valid(b))continue;
  if(b==current_explore_branch_)old_pending.insert(label);
  auto p=gm.index2Point(gm.nodeLabel2Index(label));if(rapid_cover_planner::RegionLayout::key(p.x(),p.y())!=selected->region)continue;
  double cost=std::hypot(p.x()-current.x(),p.y()-current.y());if(b==current_explore_branch_)cost-=4.;if(cost<nearest){nearest=cost;branch=b;}
 }
 if(branch>=0){
  if(branch!=current_explore_branch_){rapid_cover_planner::preservePendingOnSwitch(history_missed_branches_,current_explore_branch_,branch,old_pending);current_explore_branch_=branch;during_relocate_=false;is_frontier_guiding_=false;is_frontier_robot_same_=false;last_target_node_=-1;tour_topo_path_.clear();}
  team_region_active_=true;team_selected_region_=selected->region;return false;
 }
 during_relocate_=false;is_frontier_guiding_=true;no_frontier_left_=false;tour_points_.clear();tour_points_gains_.clear();max_gain_=0.;native_guide_evidence_valid_=false;
 if(!selected){team_region_standby_=true;return true;}
 team_selected_region_=selected->region;
 if(std::hypot(selected->view.x()-current.x(),selected->view.y()-current.y())<.6){
  int region=selected->region;selected=nullptr;double alternate=INFINITY;
  for(auto const&c:team_region_candidates_)if(c.region==region&&c.cost<alternate&&std::hypot(c.view.x()-current.x(),c.view.y()-current.y())>=.7&&!isExecutionDeferred(c.view.x(),c.view.y())&&!isExecutionDeferred(c.evidence.x(),c.evidence.y())){alternate=c.cost;selected=&c;}
  if(!selected){team_region_standby_=true;return true;}
 }
 team_region_guided_=true;team_region_active_=true;team_selected_region_=selected->region;native_guide_evidence_=selected->evidence;native_guide_evidence_valid_=true;tour_points_.insert(selected->view);tour_points_gains_[selected->view]=1.;max_gain_=1.;return true;
}
}
