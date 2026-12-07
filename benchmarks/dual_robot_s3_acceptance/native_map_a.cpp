#include <ros/ros.h>
#include <std_msgs/String.h>
#include <std_msgs/Bool.h>
#include <perception/ufomap.h>
#include <fstream>
#include <sstream>
#include <cmath>
#include <mutex>
#include <map>
class NativeMapA:public perception::Ufomap{
 using Code=ufo::map::Code;
 using States=std::unordered_map<Code,int,Code::Hash>;
 ros::Publisher pub_;ros::Subscriber finish_;ros::Timer timer_;std::string out_,source_,boot_;bool saved_=false,xy_=false;long seq_=0;
public:
 NativeMapA(ros::NodeHandle&nh,ros::NodeHandle&priv):Ufomap(nh,priv){
  pub_timer_.stop();write_ufomap_timer_.stop();frontier_timer_.stop();priv.param<std::string>("output_directory",out_,"/tmp");priv.param<std::string>("source",source_,"invalid");priv.param<std::string>("boot",boot_,"invalid");priv.param("planning_xy",xy_,false);
  txt_known_name=out_+"/native_mapping.tsv";txt_insert_cloud_name=out_+"/native_insert.tsv";txt_frontier_name=out_+"/native_frontier.tsv";
  pub_=priv.advertise<std_msgs::String>("snapshot",1,true);finish_=priv.subscribe("finish",1,&NativeMapA::finish,this);timer_=priv.createTimer(ros::Duration(2),&NativeMapA::tick,this);
 }
private:
 void emit(bool final){
  std::lock_guard<std::mutex> guard(map_mutex_);for(auto it=map_.changesBegin();it!=map_.changesEnd();++it)known_cell_codes_.insert(*it);map_.resetChangeDetection();knownCellOutput();
  double r=map_.getResolution();States states;std::map<std::pair<int,int>,int> xy;size_t leaves=0;
  for(auto it=map_.beginLeaves(true,true,true,false,0),end=map_.endLeaves();it!=end;++it){
   int state=it.isOccupied()?2:it.isFree()?1:0;states[it.getCode()]=state;++leaves;
   if(!xy_||!state)continue;auto p=it.getCenter();double h=map_.getNodeSize(it.getDepth())*.5;
   if(p.z()+h<=.10||p.z()-h>=1.20)continue;
   // Expand only uniform known leaves. No point query and no unknown-space filling.
   int x0=std::lround((p.x()-h)/r),x1=std::lround((p.x()+h)/r);int y0=std::lround((p.y()-h)/r),y1=std::lround((p.y()+h)/r);
   if(x1-x0>1024||y1-y0>1024)continue;
   for(int x=x0;x<x1;++x)for(int y=y0;y<y1;++y){auto key=std::make_pair(x,y);xy[key]=std::max(xy[key],state);}
  }
  std::ostringstream ss;ss<<"{\"schema\":"<<(xy_?"2":"1")<<",\"source\":\""<<source_<<"\",\"boot\":\""<<boot_<<"\",\"seq\":"<<++seq_<<",\"frame\":\"world\",\"origin\":[0,0,0],\"resolution\":"<<r<<",\"pose_epoch\":1,\"insertions\":"<<insert_num<<",\"final\":"<<(final?"true":"false")<<",\"state_method\":\"actual_leaf_iterator\",\"cells\":[";
  bool first=true;
  if(xy_){for(auto const&kv:xy){if(!first)ss<<",";first=false;ss<<"["<<kv.first.first<<","<<kv.first.second<<",0,"<<kv.second<<"]";}}
  else{for(auto const&code:known_cell_codes_){if(code.getDepth()!=0)continue;int state=0;for(unsigned d=0;d<=map_.getTreeDepthLevels();++d){auto found=states.find(code.toDepth(d));if(found!=states.end()){state=found->second;break;}}auto p=map_.toCoord(code.toKey());if(!first)ss<<",";first=false;ss<<"["<<std::lround(p.x()/r-.5)<<","<<std::lround(p.y()/r-.5)<<","<<std::lround(p.z()/r-.5)<<","<<state<<"]";}}
  ss<<"],\"native_leaf_count\":"<<leaves<<"}";std_msgs::String msg;msg.data=ss.str();pub_.publish(msg);
  if(final){std::ofstream f(out_+"/snapshot.json");f<<msg.data;map_.write(out_+"/native.ufo");}
 }
 void tick(const ros::TimerEvent&){if(!saved_)emit(false);}
 void finish(const std_msgs::Bool::ConstPtr&m){if(!m->data||saved_)return;saved_=true;timer_.stop();point_cloud_sub_->unsubscribe();odom_sub_->unsubscribe();emit(true);}
};
int main(int argc,char**argv){ros::init(argc,argv,"s3a_native_map");ros::NodeHandle nh,priv("~");NativeMapA map(nh,priv);ros::spin();}
