#include "rapid_cover_planner/execution_grid.h"
#include <cassert>
#include <iostream>
int main(){
 rapid_cover_planner::ExecutionGrid g;g.resolution=.15;g.x0=-3;g.y0=-3;g.width=40;g.height=40;g.data.assign(1600,0);
 for(int y=0;y<40;++y)for(int x=0;x<20;++x)g.data[y*40+x]=100;
 // The recorded nominal0.058m body-wall margin is insufficient for0.15m.
 assert(g.footprint(.408,0,0)==1);assert(g.footprint(.408,0,1.57079632679)==1);
 assert(g.footprint(.75,0,0)==0);assert(g.footprint(2.9,0,0)==2);
 g.data.assign(1600,-1);assert(g.footprint(0,0,0)==2);
 g.data[20*40+20]=100;assert(g.footprint(0,0,0)==1);
 rapid_cover_planner::ExecutionGrid empty;assert(empty.footprint(0,0,0)==2);
 std::cout<<"Execution footprint: near-wall rejection, safe approach, unknown and boundary contracts passed\n";
}
