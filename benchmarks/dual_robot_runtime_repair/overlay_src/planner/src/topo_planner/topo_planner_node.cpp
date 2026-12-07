
#include <ros/ros.h>
#include <execinfo.h>
#include <signal.h>
#include <unistd.h>
static void nativeCrash(int signal_number){const char msg[]="STGPLANNER_NATIVE_CRASH_BACKTRACE\n";::write(2,msg,sizeof(msg)-1);void* frames[64];int n=::backtrace(frames,64);::backtrace_symbols_fd(frames,n,2);::signal(signal_number,SIG_DFL);::raise(signal_number);}


#include "topo_planner/topo_planner.h"


int main(int argc, char** argv){
    void* frames[1];::backtrace(frames,1);::signal(SIGSEGV,nativeCrash);::signal(SIGABRT,nativeCrash);
    ros::init(argc,argv,"topo_planner_node");
    ros::NodeHandle nh;
    ros::NodeHandle nh_private("~");

    ROS_INFO_STREAM("start planner");

    topo_planner::TopoPlanner planner(nh, nh_private);

    ros::spin();
    return 0;
}
