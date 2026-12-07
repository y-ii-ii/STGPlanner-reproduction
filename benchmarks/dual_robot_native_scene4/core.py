"""Observed frontier auction and public score set algebra; no ROS dependency."""
import itertools,math
TILE=8.;OX=-56.;OY=-24.;WIDTH=18;HEIGHT=16
def endpoint_speed(distance,vmax=2.):return min(vmax,math.sqrt(.8*max(0.,distance-.2)))
def predicted_velocity(position,yaw,velocity,target=None,horizon=2.5):
    if target is not None:
        remaining=math.hypot(target[0]-position[0],target[1]-position[1]);velocity=math.copysign(min(abs(velocity),remaining/horizon),velocity)
    return velocity*math.cos(yaw),velocity*math.sin(yaw)
def closest_approach(a,b,va,vb,horizon=2.5):
    x=a[0]-b[0];y=a[1]-b[1];vx=va[0]-vb[0];vy=va[1]-vb[1];vv=vx*vx+vy*vy
    t=max(0.,min(horizon,-(x*vx+y*vy)/vv)) if vv>1e-10 else 0.
    return math.hypot(x+vx*t,y+vy*t)
def assignment(bids,previous,now,leases,robots):
    costs={r:{int(b[0]):float(b[3]) for b in bids.get(r,[]) if math.isfinite(b[3])} for r in robots}
    tiles=sorted(set().union(*(set(c) for c in costs.values())))
    owned={}
    # Minimum cost distinct initial jobs, then Voronoi bundles. A previous
    # assignment gets a finite switching penalty, not a permanent partition.
    choices={r:sorted(costs[r],key=costs[r].get)[:16] for r in robots}
    if len(robots)==1:owned={t:robots[0] for t in tiles}
    elif all(choices.values()):
        pairs=[p for p in itertools.product(*(choices[r] for r in robots)) if len(set(p))==len(p)]
        if pairs:
            def score(p):return sum(costs[r][t]+(4. if previous.get(t) not in (None,r) and now<leases.get(t,0) else 0.) for r,t in zip(robots,p))
            for r,t in zip(robots,min(pairs,key=score)):owned[t]=r
    for t in tiles:
        if t in owned:continue
        available=[r for r in robots if t in costs[r]]
        owned[t]=min(available,key=lambda r:costs[r][t]+(4. if previous.get(t) not in (None,r) and now<leases.get(t,0) else 0.))
    return owned
def score_sets(sources):
    union=set().union(*sources.values()) if sources else set()
    individual={r:len(s)*.16 for r,s in sources.items()}
    return dict(area_m2=len(union)*.16,coverage_fraction=len(union)*.16/7790.,individual_m2=individual,overlap_m2=sum(individual.values())-len(union)*.16)

