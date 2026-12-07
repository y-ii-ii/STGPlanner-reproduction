#include <ros/ros.h>
#include <std_msgs/String.h>
#include <std_msgs/Bool.h>
#include <perception/ufomap.h>
#include <fstream>
#include <sstream>
#include <cmath>
#include <mutex>
class NativeMap : public perception::Ufomap {
public:
 NativeMap(ros::NodeHandle& nh,ros::NodeHandle& priv):Ufomap(nh,priv) {
  pub_timer_.stop();write_ufomap_timer_.stop();frontier_timer_.stop();
  priv.param<std::string>("output_directory",out_,"/tmp");priv.param<std::string>("source",source_,"invalid");priv.param<std::string>("boot",boot_,"invalid");
  txt_known_name=out_+"/native_mapping.tsv";txt_frontier_name=out_+"/native_frontier.tsv";txt_insert_cloud_name=out_+"/native_insert.tsv";
  pub_=priv.advertise<std_msgs::String>("snapshot",1,true);finish_=priv.subscribe("finish",1,&NativeMap::finish,this);
  timer_=priv.createTimer(ros::Duration(2.),&NativeMap::tick,this);
 }
private:
 void emit(bool final) {
  std::lock_guard<std::mutex> guard(map_mutex_);
  for(auto it=map_.changesBegin();it!=map_.changesEnd();++it)known_cell_codes_.insert(*it);
  map_.resetChangeDetection();knownCellOutput();
  std::ostringstream ss;ss<<"{\"schema\":1,\"source\":\""<<source_<<"\",\"boot\":\""<<boot_<<"\",\"seq\":"<<++seq_<<",\"frame\":\"world\",\"origin\":[0,0,0],\"resolution\":"<<map_.getResolution()<<",\"pose_epoch\":1,\"insertions\":"<<insert_num<<",\"final\":"<<(final?"true":"false")<<",\"cells\":[";
  bool first=true;size_t coarse=0;
  for(const auto& code:known_cell_codes_) {
   if(code.getDepth()!=0){++coarse;continue;}
   auto p=map_.toCoord(code.toKey());double r=map_.getResolution();
   if(!first)ss<<",";first=false;
   ss<<"["<<static_cast<long>(std::floor(p.x()/r))<<","<<static_cast<long>(std::floor(p.y()/r))<<","<<static_cast<long>(std::floor(p.z()/r))<<","<<(map_.isOccupied(code)?2:map_.isFree(code)?1:0)<<"]";
  }
  ss<<"],\"coarse_changed_codes\":"<<coarse<<"}";std_msgs::String msg;msg.data=ss.str();pub_.publish(msg);
  if(final){std::ofstream f(out_+"/snapshot.json");f<<msg.data;map_.write(out_+"/native.ufo");}
 }
 void tick(const ros::TimerEvent&){if(!saved_)emit(false);}
 void finish(const std_msgs::Bool::ConstPtr& m){if(!m->data||saved_)return;saved_=true;timer_.stop();point_cloud_sub_->unsubscribe();odom_sub_->unsubscribe();emit(true);}
 std::string out_,source_,boot_;ros::Publisher pub_;ros::Subscriber finish_;ros::Timer timer_;bool saved_=false;long seq_=0;
};
int main(int argc,char** argv){ros::init(argc,argv,"s2_native_map");ros::NodeHandle nh,priv("~");NativeMap map(nh,priv);ros::spin();}
