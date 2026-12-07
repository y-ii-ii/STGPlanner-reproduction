#pragma once
#include <vector>
#include <queue>
#include <cmath>
#include <algorithm>
namespace rapid_cover_planner {
inline std::vector<int> teamGridRoute(int nx,int ny,double res,const std::vector<bool>&free,int root,int goal){
 if(nx<=0||ny<=0||res<=0||free.size()!=size_t(nx*ny)||root<0||goal<0||root>=nx*ny||goal>=nx*ny||!free[root]||!free[goal])return {};
 std::vector<double>cost(nx*ny,INFINITY);std::vector<int>parent(nx*ny,-1);
 using E=std::pair<double,int>;std::priority_queue<E,std::vector<E>,std::greater<E>>queue;
 auto h=[&](int u){return res*std::hypot(u/ny-goal/ny,u%ny-goal%ny);};cost[root]=0;queue.push({h(root),root});
 while(!queue.empty()){
  auto e=queue.top();queue.pop();int u=e.second;if(e.first>cost[u]+h(u)+1e-8)continue;if(u==goal)break;
  int x=u/ny,y=u%ny;
  for(int dx=-1;dx<=1;++dx)for(int dy=-1;dy<=1;++dy){int a=x+dx,b=y+dy;if((!dx&&!dy)||a<0||b<0||a>=nx||b>=ny)continue;int v=a*ny+b;
   if(!free[v]||(dx&&dy&&(!free[(x+dx)*ny+y]||!free[x*ny+y+dy])))continue;
   double c=cost[u]+res*std::hypot(dx,dy);if(c+1e-8<cost[v]){cost[v]=c;parent[v]=u;queue.push({c+h(v),v});}
  }
 }
 if(!std::isfinite(cost[goal]))return {};std::vector<int>path;for(int u=goal;u!=-1;u=parent[u])path.push_back(u);std::reverse(path.begin(),path.end());return path;
}
}
