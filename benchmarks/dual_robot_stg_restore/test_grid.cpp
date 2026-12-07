#include "rapid_cover_planner/team_grid_search.h"
#include <stdexcept>
#include <iostream>
void require(bool b){if(!b)throw std::runtime_error("grid contract failed");}
int main(){
 using rapid_cover_planner::TeamGridSearch;
 std::vector<bool> free(9,true);TeamGridSearch a(3,3,.4,free,0);require(std::abs(a.cost[8]-.8*std::sqrt(2))<1e-8);require(a.path(8).size()==3);
 free[1]=false;free[3]=false;TeamGridSearch b(3,3,.4,free,0);require(b.path(4).empty());require(!std::isfinite(b.cost[8]));
 TeamGridSearch c(3,3,.4,free,-1);require(c.path(0).empty());
 free[3]=true;TeamGridSearch d(3,3,.4,free,0);require(!d.path(8).empty());for(int u:d.path(8))require(free[u]);require(d.path(12).empty());
 std::cout<<"7 native known-free path contracts passed\n";
}
