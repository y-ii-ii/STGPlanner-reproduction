#pragma once
#include <cmath>
namespace rapid_cover_planner {
struct RegionLayout {
 static constexpr double resolution=12.,x0=-56.,y0=-24.;
 static constexpr int width=12,height=11,size=width*height;
 static int key(double x,double y){int a=std::floor((x-x0)/resolution),b=std::floor((y-y0)/resolution);return a>=0&&b>=0&&a<width&&b<height?b*width+a:-1;}
};
}
