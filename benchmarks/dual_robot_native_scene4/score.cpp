// Compile and run against ORIGINAL Ufomap ABI; source-local score only.
#include <ros/ros.h>
#include <std_msgs/Int32MultiArray.h>
#include <std_msgs/Bool.h>
#include <perception/ufomap.h>
#include <fstream>
#include <cmath>
class Score:public perception::Ufomap{
 ros::Timer timer_;ros::Publisher pub_;ros::Subscriber finish_;std::string out_;bool saved_=false;
public:
 Score(ros::NodeHandle&n,ros::NodeHandle&p):Ufomap(n,p){
  pub_timer_.stop();write_ufomap_timer_.stop();frontier_timer_.stop();p.param<std::string>("output_directory",out_,"/tmp");
  txt_known_name=out_+"/coverage_mapping.tsv";txt_insert_cloud_name=out_+"/coverage_insert.tsv";
  pub_=p.advertise<std_msgs::Int32MultiArray>("plane_cells",1,true);timer_=p.createTimer(ros::Duration(1.),&Score::tick,this);finish_=p.subscribe("finish",1,&Score::finish,this);
 }
 void emit(bool final){
  std::lock_guard<std::mutex> guard(map_mutex_);
  for(auto it=map_.changesBegin();it!=map_.changesEnd();++it)known_cell_codes_.insert(*it);
  map_.resetChangeDetection();knownCellOutput();std_msgs::Int32MultiArray m;
  std::ofstream cells;if(final){cells.open(out_+"/known_plane_cells.csv");cells<<"ix,iy\n";}
  for(auto const& c:known_cell_codes_){auto p=map_.toCoord(c.toKey());if(c.getDepth()!=0||p.z()<=0||p.z()>=map_.getResolution())continue;
   int x=std::lround(p.x()/map_.getResolution()-.5),y=std::lround(p.y()/map_.getResolution()-.5);m.data.push_back(x);m.data.push_back(y);if(final)cells<<x<<","<<y<<"\n";
  }
  pub_.publish(m);if(final)map_.write(out_+"/coverage.ufo");
 }
 void tick(const ros::TimerEvent&){if(!saved_)emit(false);}
 void finish(const std_msgs::Bool::ConstPtr&m){if(!m->data||saved_)return;point_cloud_sub_->unsubscribe();odom_sub_->unsubscribe();saved_=true;timer_.stop();emit(true);}
};
int main(int argc,char**argv){ros::init(argc,argv,"team_score");ros::NodeHandle n,p("~");Score s(n,p);ros::spin();}
