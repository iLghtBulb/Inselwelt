"""Begehbare Flächen der Inseln. Alle Positionen sind lokale Meterangaben."""
import math
from heapq import heappop, heappush
from typing import NamedTuple

import waldinsel
from insel import CAVE, FORDS, water
from klettern import CLIFF, ROCK
from regeln import LAND_SPEED, RIDE_SPEED, SWIM_SPEED


# Halbe Breite und Tiefe des Bodens. Die Tür liegt am Südrand, Gräber
# verwenden ihren Mittelpunkt. Die Baumkrone versperrt den Weg nicht.
HOUSE=(26,14)
TENT=(19,11)
TREE=(5,4)
GRAVE=(4,3)
BUILDINGS={"forge":(18,10),"tower":(12,9),"igloo":(14,8),"mill":(12,8),"sewing":(12,8),
           "well":(9,6),"oven":(9,6),"chest":(7,4)}
PLOTS={"Haus":HOUSE,"Schmiede":BUILDINGS["forge"],"Turm":BUILDINGS["tower"],
       "Iglu":BUILDINGS["igloo"],"Mühle":BUILDINGS["mill"],"Brunnen":BUILDINGS["well"],
       "Feuer":BUILDINGS["oven"],"Kiste":BUILDINGS["chest"],"Nähmaschine":BUILDINGS["sewing"]}


def mine_detour(world,p,dest):
    """Ein während des Laufens angelegtes Grab kann den alten Weg sperren."""
    floor = world.mine.floors[p.depth]
    if not floor.grave_blocks(p.pos,dest):
        return False
    path = floor.route(p.pos,p.waypoints[-1] if p.waypoints else p.goal)
    if path:
        p.goal,p.waypoints = path[0],path[1:]
    else:
        p.go("Weg versperrt")
        p.wait = 15
    return True


class Box(NamedTuple):
    left: float
    top: float
    right: float
    bottom: float
    owner: object

    def contains(self,point):
        x,y=point
        return self.left<x<self.right and self.top<y<self.bottom

    def crosses(self,a,b):
        """Nur das Innere sperren. Am Rand liegen die Türen und Arbeitsplätze."""
        x,y=a
        u,v=b
        l,t,r,d,_=self
        if (x<=l and u<=l or x>=r and u>=r or y<=t and v<=t or y>=d and v>=d):
            return False
        if x==u or y==v:
            return True
        x0,x1=(l-x)/(u-x),(r-x)/(u-x)
        y0,y1=(t-y)/(v-y),(d-y)/(v-y)
        return max(min(x0,x1),min(y0,y1)) < min(max(x0,x1),max(y0,y1))

    def corners(self):
        l,t,r,b,_=self
        return ((l-1,t-1),(r+1,t-1),(l-1,b+1),(r+1,b+1))


def _boxes(world,forest):
    def base(pos,size,owner):
        x,y=pos
        w,h=size
        return Box(x-w,y-2*h,x+w,y,owner)

    if forest:
        for tent in waldinsel.TENTS:
            yield base(tent,TENT,tent)
    else:
        for house in world.houses:
            yield base(house.pos,HOUSE,house)
        for kind,spots in (("tower",world.towers),("well",world.wells),("igloo",world.igloos),
                           ("forge",[world.forge]),("mill",[world.mill]),("chest",[world.chest_pos]),
                           ("sewing",[world.werft.maschine]),
                           ("oven",[world.fire_pos] if world.oven else [])):
            for pos in spots:
                if pos:
                    yield base(pos,BUILDINGS[kind],pos)
    for node in world.forest_nodes if forest else world.nodes:
        if not node.cave and not node.depleted and node.kind=="Holz":
            yield base(node.pos,(TREE[0]*node.factor,TREE[1]*node.factor),node)
    for grave in world.graves:
        if not grave.cave and grave.forest==forest:
            x,y=grave.pos
            w,h=GRAVE
            yield Box(x-w,y-h,x+w,y+h,grave)


class Index:
    """Der Überlappungsbereich deckt einen vollen Reitschritt am Zellrand ab."""
    margin=math.ceil(max(LAND_SPEED,RIDE_SPEED))

    def __init__(self,world,forest,key):
        self.key=key
        self.boxes=list(_boxes(world,forest))
        self.cells={}
        for box in self.boxes:
            l,t,r,b,_=box
            for i in range(math.floor((l-self.margin)/64),math.floor((r+self.margin)/64)+1):
                for j in range(math.floor((t-self.margin)/64),math.floor((b+self.margin)/64)+1):
                    self.cells.setdefault((i,j),[]).append(box)


def _index(world,forest):
    key=(world.revision,len(world.graves),len(world.forest_nodes)) if forest else (
        world.revision,len(world.graves),len(world.nodes),len(world.houses),len(world.towers),
        len(world.wells),len(world.igloos),world.forge,world.mill,world.oven,world.fire_pos,world.chest_pos,
        world.werft.maschine)
    index=world.paths[forest]
    if index is None or index.key!=key:
        index=world.paths[forest]=Index(world,forest,key)
    return index


def obstacles(world,forest=False):
    return _index(world,forest).boxes


def land(point,forest):
    if forest:
        return waldinsel.land(*point) and not CLIFF.contains(point)
    return not water(*point) and not ROCK.contains(point)


def uferstrecke(start,ziel,tempo,dt):
    """Am ersten Ufer des Schritts auf Schwimmtempo wechseln, auch bei trockenem Ziel."""
    x,y=start
    dx,dy=ziel[0]-x,ziel[1]-y
    strecke=math.hypot(dx,dy)
    if not strecke:
        return None
    n=math.ceil(strecke/4)
    for i in range(1,n+1):
        hi=i/n
        if not water(x+dx*hi,y+dy*hi):
            continue
        lo=(i-1)/n
        for _ in range(10):
            mid=(lo+hi)/2
            if water(x+dx*mid,y+dy*mid):
                hi=mid
            else:
                lo=mid
        rest=max(0,dt-strecke*hi/tempo)
        landpunkt=(x+dx*lo,y+dy*lo)
        return landpunkt,min(strecke,strecke*hi+rest*SWIM_SPEED)
    return None


def free_area(world,center,width,height,forest=False):
    """Freier Baugrund zwischen Objekten und Friedhöfen. Gelände separat prüfen."""
    x,y=center
    dx,dy=width/2,height/2
    def overlaps(bounds):
        l,t,r,b=bounds
        return l<x+dx and r>x-dx and t<y+dy and b>y-dy
    return (not any(overlaps(g.bounds) for g in getattr(world,"cemeteries",()) if g.forest==forest)
            and not any(overlaps(box[:4]) for box in obstacles(world,forest)))


def buildable(world,point,action):
    """Die Grundfläche und der Zugang zur Tür müssen frei bleiben."""
    from boote import PORTS, LAKE_PORTS

    w,h=PLOTS[action]
    x,y=point
    cy=y-h
    if not free_area(world,(x,cy),2*w+4,2*h+4):
        return False
    # Die Dächer reichen im Bild von der Tür nach Norden über den Grundriss
    # hinaus. Insbesondere vor einem Haus muss der Zugang sichtbar bleiben.
    if action not in ("Kiste","Feuer"):
        roofs=[(house.pos,32) for house in world.houses]
        for spots,half in ((world.towers,30),(world.igloos,24),(world.wells,19),
                           ([world.forge],29),([world.mill],19),([world.werft.maschine],19)):
            roofs.extend((pos,half) for pos in spots if pos)
        half={"Haus":32,"Turm":30,"Schmiede":29,"Iglu":24}.get(action,19)
        for (u,v),other in roofs:
            if abs(x-u)<half+other+3 and abs(y-v)<2*(half if y>v else other)+6:
                return False
        if any(f.enclosed and (all(abs(a-b)<half+c/2+5 for a,b,c in zip(f.pos,point,f.size))
                              if f.sides else math.dist(f.pos,point)<half+f.length*5) for f in world.fences):
            return False
    # Auch selbst gewählte Baustellen und Stege gerade abwesender Boote freihalten.
    shores=[shore for shore,_ in (*PORTS[False],*LAKE_PORTS)]
    if world.werft.pos:
        shores.append(world.werft.pos)
    shores.extend(b.shore for b in world.boats if not b.forest and b.shore)
    shores.extend(b.origin[0] for b in world.boats if b.origin)
    shores.extend(q.target[1][0] for q in world.people if q.task=="Boot" and not q.forest and q.needs.alive)
    if any(abs(x-u)<w+8 and abs(cy-v)<h+8 for u,v in shores):
        return False
    if any(abs(x-u)<w+8 and abs(cy-v)<h+8 for u,v in (CAVE,*FORDS)):
        return False
    if any(abs(x-f.pos[0])<w+1 and abs(cy-f.pos[1])<h+1 for f in world.fields):
        return False
    if action=="Haus" and any(math.dist(house.pos,point)<65 for house in world.houses):
        return False
    for spot in (world.fire_pos,world.cookfire):
        if not spot or action=="Kiste" and spot==world.fire_pos:
            continue
        u,v=spot
        if abs(x-u)<w+10 and abs(cy-v)<h+10:
            return False
    return all(land((u,v),False) for u in (x-w,x,x+w) for v in (cy-h,cy,y))


def building_site(world,point,action,auto):
    if buildable(world,point,action):
        return point
    if auto:
        for r in (20,45,75,120):
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)):
                pt=point[0]+dx*r,point[1]+dy*r
                if buildable(world,pt,action):
                    return pt
    return None


def free_position(world,point,forest=False,clearance=0,ignore=None):
    """Trockener, freier Standpunkt. Für die eigene Tür das Gebäude ignorieren."""
    x,y=point
    index=_index(world,forest)
    nearby=index.cells.get((math.floor(x/64),math.floor(y/64)),()) if clearance<=3 else index.boxes
    return land(point,forest) and not any(
        obj is not ignore and l-clearance<x<r+clearance and t-clearance<y<b+clearance
        for l,t,r,b,obj in nearby)


def clear_step(world,start,end):
    """Kurze Fluchtwege und Bisse dürfen nicht durch einen Stamm oder eine Wand gehen."""
    index=_index(world,False)
    x,y=start
    boxes=(index.cells.get((math.floor(x/64),math.floor(y/64)),())
           if math.dist(start,end)<=index.margin+1e-8 else index.boxes)
    return (land(end,False) and _ground(start,end,False)
            and not any(b.crosses(start,end) and not b.contains(start) for b in boxes))


def near_free(world,point,forest=False,clearance=0,ignore=None):
    """Nächster freier Platz für eine Figur oder einen Gegenstand."""
    if free_position(world,point,forest,clearance,ignore):
        return point
    x,y=point
    for radius in (2,4,6,9,12,16,22,30,40,55,80):
        for i in range(16):
            angle=math.tau*i/16
            pt=x+radius*math.cos(angle),y+radius*math.sin(angle)
            if free_position(world,pt,forest,clearance,ignore):
                return pt
    return None


def _ground(a,b,forest):
    """Ein Umweg darf nicht über eine Bucht, eine Felswand oder ins Wasser führen."""
    x,y=a
    u,v=b
    if forest:
        # Die Lichtung im Zentrum liegt vollständig im Inselinneren.
        if max(math.hypot(x,y*.5),math.hypot(u,v*.5))<215:
            return True
        if waldinsel.route(a,b)!=[b]:
            return False
        if max(x,u)<225 or min(y,v)>-160 or max(y,v)<-520:
            return True
    elif (max(math.hypot(x,y),math.hypot(u,v))<760 and
          (max(y,v)<-400 or min(y,v)>540 and min(x,u)>400)):
        return True
    n=math.ceil(math.dist(a,b))
    for i in range(1,n):
        if not land((x+(u-x)*i/n,y+(v-y)*i/n),forest):
            return False
    return True


def _cluster(first,boxes):
    """Bei dicht gepflanzten Bäumen alle sich berührenden Stämme gemeinsam umgehen."""
    group=[first]
    for box in group:
        for other in boxes:
            if (other.left<box.right+2 and other.right>box.left-2 and
                    other.top<box.bottom+2 and other.bottom>box.top-2 and other not in group):
                group.append(other)
    return group


def _outside(goal,start,group,forest):
    # Die nächste freie Außenkante ist auch dann erreichbar, wenn der
    # angeklickte Punkt mitten in einem Haus oder auf einem Grab liegt.
    x,y=goal
    candidates=[]
    for l,t,r,b,_ in group:
        u,v=min(r,max(l,x)),min(b,max(t,y))
        candidates.extend(((u,t-.5),(u,b+.5),(l-.5,v),(r+.5,v)))
    return min((p for p in candidates if land(p,forest) and not any(g.contains(p) for g in group)),
               key=lambda p:math.dist(goal,p)+math.dist(start,p),default=None)


def _around(start,end,group,forest):
    """Kürzeste Folge sichtbarer Ecken bis der ursprüngliche Weg wieder frei ist."""
    corners=[p for box in group for p in box.corners()
             if land(p,forest) and not any(g.contains(p) for g in group)]
    if not corners:
        return []
    length=math.dist(start,end)
    # Nur die nähere Umgebung muss erneut geprüft werden. Der verbleibende Weg
    # soll seine geplante Furt oder den Zugang zum Wasser behalten.
    radius=max(math.dist(start,p) for p in corners)+10
    f=min(1,radius/max(.01,length))
    restart=(start[0]+(end[0]-start[0])*f,start[1]+(end[1]-start[1])*f)
    dry=land(start,forest) and land(restart,forest) and _ground(start,restart,forest)
    if not dry:
        # Bei einer geplanten Wasserquerung den letzten Landabschnitt gegen
        # das tatsächliche Ziel prüfen, ohne einen Wegpunkt ins Wasser zu setzen.
        restart=end
    queue=[(length,0,start,[])]
    best={start:0}
    while queue:
        _,cost,here,path=heappop(queue)
        if cost>best[here]:
            continue
        if not any(g.crosses(here,restart) for g in group) and (not dry or _ground(here,restart,forest)):
            if f<1 and dry:
                path.append(restart)
            return path+[end]
        for pt in corners:
            total=cost+math.dist(here,pt)
            if total>=best.get(pt,math.inf) or any(g.crosses(here,pt) for g in group):
                continue
            if not _ground(here,pt,forest):
                continue
            best[pt]=total
            heappush(queue,(total+math.dist(pt,restart),total,pt,path+[pt]))
    return []


def detour(world,start,step,goal,forest=False,exact=False):
    """None lässt den geplanten Schritt zu. Sonst einen Umweg inklusive Ziel liefern."""
    if start==step:
        return None
    index=_index(world,forest)
    x,y=start
    nearby=(index.cells.get((math.floor(x/64),math.floor(y/64)),())
            if math.dist(start,step)<=index.margin+1e-8 else index.boxes)
    for box in nearby:
        if not box.crosses(start,step) or box.contains(start):
            continue
        if exact and box.contains(goal):
            continue
        group=_cluster(box,index.boxes)
        if any(b.contains(goal) for b in group):
            goal=_outside(goal,start,group,forest)
            if goal is None:
                return []
        return _around(start,goal,group,forest)
    return None
