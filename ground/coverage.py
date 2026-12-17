"""Visibility along two street margins, given LOCAL 2D geometry and permissible return paths."""
import argparse
import json
import math
from pathlib import Path


def blocked(start,end,box):
    """Clip the sightline against an opaque axis-aligned rectangle. Tangency counts."""
    lo,hi = 0.,1.
    for axis in range(2):
        speed = end[axis]-start[axis]
        a,b = box[axis]-start[axis],box[axis+2]-start[axis]
        if speed==0:
            if not a<=0<=b:
                return False
        else:
            left,right=sorted((a/speed,b/speed))
            lo,hi=max(lo,left),min(hi,right)
            if lo>hi:
                return False
    return True


def visibility(point,path,obstacles,range_limit):
    eligible=[p for p in path if math.dist(p,point)<=range_limit]
    visible=[p for p in eligible if not any(blocked(p,point,box) for box in obstacles)]
    if len(visible)<2:
        return "uncertain" if visible else ("blocked" if eligible else "unknown")
    bearings=[math.atan2(point[1]-y,point[0]-x) for x,y in visible]
    angles=[math.remainder(b-bearings[0],2*math.pi) for b in bearings]
    return "clear" if max(angles)-min(angles)>=math.radians(10) else "uncertain"


def plan(geometry,budget):
    if not math.isfinite(budget) or budget<0:
        raise ValueError("invalid return distance")
    rects=geometry["obstacles"]
    routes=geometry["returns"]
    path=geometry["walk"]
    for box in rects:
        if (len(box)!=4 or not all(map(math.isfinite,box)) or
                box[0]>=box[2] or box[1]>=box[3]):
            raise ValueError("invalid obstruction")
    for route in [path,*routes.values()]:
        if len(route)<2 or any(len(p)!=2 or not all(map(math.isfinite,p)) for p in route):
            raise ValueError("invalid path")
        if any(blocked(a,b,o) for a,b in zip(route,route[1:]) for o in rects):
            raise ValueError("path intersects obstruction")
    limits=geometry["length_m"],geometry["margin_m"],geometry["range_m"]
    if not all(math.isfinite(x) and x>0 for x in limits) or limits[0]>10000:
        raise ValueError("invalid limits")
    length,margin,reach=limits
    intervals=[]
    for side,sign in (("left",1),("right",-1)):
        for x in range(math.ceil(length)):
            stop=min(length,x+1)
            point=((x+stop)*.5,sign*margin)
            status=visibility(point,path,rects,reach)
            choices=sorted(name for name,route in routes.items()
                           if status!="clear" and visibility(point,route,rects,reach)=="clear")
            if intervals and all(intervals[-1][k]==v for k,v in
                                 [("side",side),("status",status),("options",choices)]):
                intervals[-1]["to_m"]=stop
            else:
                intervals.append(dict(side=side,from_m=x,to_m=stop,status=status,options=choices))
    costs={name:sum(math.dist(a,b) for a,b in zip(r,r[1:])) for name,r in routes.items()}
    unresolved={i for i,v in enumerate(intervals) if v["status"]!="clear"}
    selected=[]
    while unresolved:
        options=[]
        for name,cost in costs.items():
            if not 0<cost<=budget:
                continue
            gains={i for i in unresolved if name in intervals[i]["options"]}
            gain=sum(intervals[i]["to_m"]-intervals[i]["from_m"] for i in gains)
            if gain>0:
                options.append((gain/cost,gain,name,gains))
        if not options:
            break
        _,gain,name,gains=max(options)
        selected.append(dict(route=name,walk_m=costs[name],potential_margin_m=gain))
        budget-=costs[name]
        unresolved-=gains
    return dict(intervals=intervals,suggested=selected,without_plan=sorted(unresolved))


def scenario():
    return dict(length_m=30,margin_m=5,range_m=7,walk=[[x,0] for x in range(31)],
                obstacles=[[11,1,17,3]],returns={"same":[[x,0] for x in range(11,18)],
                                                 "offset":[[x,4] for x in range(11,18)]})


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--geometry",type=Path,help="defaults to the simulated van scenario")
    p.add_argument("--budget",type=float,default=6.)
    args=p.parse_args()
    data=json.loads(args.geometry.read_text()) if args.geometry else scenario()
    print(json.dumps(plan(data,args.budget),indent=2))
