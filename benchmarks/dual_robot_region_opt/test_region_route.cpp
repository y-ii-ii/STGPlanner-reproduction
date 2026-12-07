#include "rapid_cover_planner/team_grid_route.h"
#include "rapid_cover_planner/region_layout.h"
#include <cassert>
using namespace rapid_cover_planner;
int main(){std::vector<bool>f(25,true);auto p=teamGridRoute(5,5,.4,f,0,24);assert(p.size()==5&&p.front()==0&&p.back()==24);
for(int y=0;y<5;++y)f[2*5+y]=false;assert(teamGridRoute(5,5,.4,f,0,24).empty());f[2*5+2]=true;assert(!teamGridRoute(5,5,.4,f,0,24).empty());
std::vector<bool>corner{true,false,false,true};assert(teamGridRoute(2,2,1.,corner,0,3).empty());assert(teamGridRoute(5,5,1.,corner,0,3).empty());assert(teamGridRoute(0,0,1.,{},0,0).empty());assert(teamGridRoute(5,5,.4,f,-1,24).empty());
assert(RegionLayout::key(-56,-24)==0);assert(RegionLayout::key(-56.1,-24)==-1);assert(RegionLayout::key(5,5)==29);}
