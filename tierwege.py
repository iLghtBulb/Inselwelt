"""Wanderwege im Gelände, Schwimmen und Rundflüge über der Hauptinsel."""
from bisect import bisect_right
from functools import lru_cache
from heapq import heappop, heappush
import math
import random

import wege
from insel import LAKES, decorations, water
from regeln import DAY, DAWN, BEWEGUNG


# Trockene Korridore rund um die Seen und über die beiden Furten.
WEST=(-490,125)
SOUTH=(-65,490)
EAST=(471,-388)
NORTH=(-55,-551)
OUTER=(WEST,(-799,73),(-730,-260),(-621,-581),(-390,-634),NORTH,
       (20,-922),(165,-747),EAST,(753,-312),(849,59),(763,303),
       (703,403),(650,500),(464,587),(310,467),(235,385),(15,385),
       SOUTH,(-216,774),(-545,558),(-492,295))
INNER=(WEST,(-199,40),(-167,-223),NORTH,(154,-486),EAST,(349,-143),
       (285,-58),(72,-58),(-49,193),SOUTH,(-313,407))


def dry(a,b):
    steps=max(1,math.ceil(math.dist(a,b)))
    dx,dy=(b[0]-a[0])/steps,(b[1]-a[1])/steps
    return all(not water(a[0]+i*dx,a[1]+i*dy) for i in range(steps+1))


# Lockere Gruppen mit unterschiedlichen Abständen. An Engstellen rücken
# die Tiere zusammen, über Furten ziehen sie in mehreren Reihen.
PLACES=((0,0),(-38,-13),(6,37),(-30,25),(35,30),(-4,-38),(35,-27),
        (-66,8),(-34,58),(43,59),(66,-2),(37,-58),(-38,-54),(5,69),(5,-69))

# Die Herden lernen feste Wege durch den ursprünglichen Wald. Nur beim Planen
# einer Etappe werden die Baumstämme geprüft, nicht in jedem Simulationsschritt.
_TRUNKS=tuple(wege.Box(x-wege.TREE[0]*f,y-2*wege.TREE[1]*f,x+wege.TREE[0]*f,y,None)
              for x,y,name,f in decorations() if name.startswith("tree"))


def _bypass(start,end,trunks):
    """Kürzester Weg über freie Ecken der Stämme nahe der direkten Strecke."""
    if not any(t.crosses(start,end) for t in trunks):
        return ()
    length=math.dist(start,end)
    # Bei breiten Weiden kann der Weg um den Zaun deutlich länger werden.
    extra=sum(2*max(t.right-t.left,t.bottom-t.top)+4 for t in trunks
              if t.owner=="Gehege" and t.crosses(start,end))
    near=[t for t in trunks if t.owner=="Gehege" or
          math.dist(start,t[:2])+math.dist(t[:2],end)<length+50+extra]
    queue=[(length,0,start,())]
    best={start:0}
    while queue:
        _,cost,here,via=heappop(queue)
        if cost>best[here]:
            continue
        if not any(t.crosses(here,end) for t in near):
            return via
        for box in near:
            for pt in box.corners():
                new=cost+math.dist(here,pt)
                estimate=new+math.dist(pt,end)
                if new>=best.get(pt,math.inf) or estimate>length+15+extra:
                    continue
                if any(t.crosses(here,pt) for t in near):
                    continue
                best[pt]=new
                heappush(queue,(estimate,new,pt,via+(pt,)))
    return ()


def grazing_point(center,slot,rng,trunks):
    x,y=center
    dx,dy=PLACES[slot]
    dx+=rng.uniform(-8,8)
    dy+=rng.uniform(-8,8)
    if y in (385,-58):
        dx,dy=dx*.8,dy*.28
    elif center in ((-730,-260),(763,303),(703,403),(310,467)):
        dx,dy=dx*.38,dy*.38
    point=x+dx,y+dy
    for box in trunks:
        if box.contains(point):
            return wege._outside(point,point,wege._cluster(box,trunks),False) or center
    return point


class Trail:
    """Gemeinsame Etappen mit eigenen Weideplätzen und Fresspausen.

    Die Position ergibt sich direkt aus der Spielzeit. Auch bei 6000× muss
    dadurch nicht jedes Tier in jeder simulierten Sekunde aktualisiert werden.
    """
    def __init__(self,species,slot,extra=()):
        self.slot=slot
        trunks=_TRUNKS+extra
        rng=random.Random(f"{species}-{slot}")
        cow=species=="Kuh"
        start=EAST if species=="Pferd" else WEST if cow else SOUTH
        speed=.79 if species=="Pferd" else .65 if cow else .76
        schedule=0
        self.times=[0.]
        self.points=[grazing_point(start,slot,rng,trunks)]
        for path in (INNER,OUTER):
            route=path if cow else path[::-1]
            i=route.index(start)
            route=route[i:]+route[:i+1]
            for a,b in zip(route,route[1:]):
                dest=grazing_point(b,slot,rng,trunks)
                if b==start and path is OUTER:
                    dest=self.points[0]
                # Die Herde verteilt sich beim Grasen. Schnellere Tiere
                # erreichen den nächsten Weideplatz früher und grasen länger.
                pause=145 if b in (WEST,SOUTH) else 68
                schedule+=math.dist(a,b)/speed+pause
                end=schedule if b==start and path is OUTER else schedule+rng.uniform(-15,15)
                arrive=max(schedule-rng.uniform(.65,1.1)*pause,
                           self.times[-1]+math.dist(self.points[-1],dest)/.93)
                via=_bypass(self.points[-1],dest,trunks)
                if via:
                    # Auf dem kurzen Umweg das Tempo beibehalten, ohne den
                    # gemeinsamen Zeitplan der Weidepausen zu verschieben.
                    length=math.dist(self.points[-1],via[0])+math.dist(via[-1],dest)
                    length+=sum(math.dist(u,v) for u,v in zip(via,via[1:]))
                    seconds_per_metre=(arrive-self.times[-1])/length
                    for pt in via:
                        self.times.append(self.times[-1]+math.dist(self.points[-1],pt)*seconds_per_metre)
                        self.points.append(pt)
                self.times.extend((arrive,end))
                self.points.extend((dest,dest))
        self.times=[v/BEWEGUNG for v in self.times]

    def position(self,time):
        t=max(0,time-DAWN)%self.times[-1]
        i=bisect_right(self.times,t)
        a,b=self.points[i-1],self.points[i]
        if a==b:
            return a
        return between(a,b,(t-self.times[i-1])/(self.times[i]-self.times[i-1]))


@lru_cache(maxsize=128)
def herd_trail(species,slot,extra=()):
    return Trail(species,slot,extra)


def new_trunk(world,node):
    """Beim Auswachsen betroffene Wanderwege nur in dieser Spielwelt neu planen."""
    x,y=node.pos
    dx,dy=(v*node.factor for v in wege.TREE)
    new_obstacle(world,wege.Box(x-dx,y-2*dy,x+dx,y,None))


def new_obstacle(world,trunk):
    """Weidetiere umgehen neue Hindernisse auf ihrem regelmäßigen Rundweg."""
    if trunk in world.new_trunks:
        return
    world.new_trunks+=(trunk,)
    for animal in world.animals:
        trail=animal.trail
        if not trail or not animal.alive or animal.pen:
            continue
        if any(trunk.crosses(a,b) for a,b in zip(trail.points,trail.points[1:])):
            animal.trail=herd_trail(animal.species,trail.slot,world.new_trunks)


def between(a,b,f):
    return a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f


def join_herd(species,occupied,parent,time,birth=True,extra=()):
    """Ein Tier sucht einen freien Platz in der Gruppe und läuft dorthin."""
    radius=24 if birth else 0
    free=[herd_trail(species,i,extra) for i in range(len(PLACES)) if i not in occupied]
    free.sort(key=lambda trail:math.dist(parent,trail.position(time)))
    for dt in range(40//BEWEGUNG,601,40//BEWEGUNG):
        for trail in free:
            target=trail.position(time+dt)
            distance=math.dist(parent,target)
            if (distance<=dt*.92*BEWEGUNG+radius and dry(parent,target)
                    and not any(t.crosses(parent,target) for t in _TRUNKS+extra)):
                home=between(parent,target,min(.65,radius/max(1,distance)))
                return trail,home,time+dt
    return None


def swimming(home,offset,time):
    # Gemeinsam in einem großen Bogen um den See, mit Abstand im Schwarm.
    west=home[0]<0
    # Der Felsen liegt im westlichen Teil des Westsees.
    rx,ry=(35,65) if west else (63,100)
    time*=BEWEGUNG
    phase=time/345+(0 if west else math.pi)
    return (home[0]+(40 if west else 0)+rx*math.sin(phase)+8*math.sin(time/48+offset),
            home[1]+ry*math.cos(phase)+6*math.cos(time/54+offset))


FLIGHT_SECONDS=320/BEWEGUNG


def flight_elapsed(home,time):
    return time%DAY-(220 if home[0]<0 else 600)


def flight(home,offset,time):
    """Über Wiesen und Wald zum anderen See und zurück zum eigenen Brutplatz."""
    west=home[0]<0
    other=LAKES[1 if west else 0][:2]
    t=flight_elapsed(home,time)
    if t==FLIGHT_SECONDS/2:
        return other
    # Zwei Halbellipsen mit derselben Tangente über dem anderen See.
    # Sanft abheben und abbremsen, auch bei verkürzter Flugzeit.
    out=t<FLIGHT_SECONDS/2
    elapsed=t if out else FLIGHT_SECONDS-t
    ramp=20/BEWEGUNG
    angle=math.pi*(elapsed**2/(2*ramp) if elapsed<ramp else elapsed-ramp/2)/(FLIGHT_SECONDS/2-ramp/2)
    anchor=swimming(home,offset,time-elapsed if out else time+elapsed)
    if elapsed<ramp:
        f=elapsed/ramp
        anchor=between(swimming(home,offset,time),anchor,f*f*(3-2*f))
    x,y=between(anchor,other,.5-.5*math.cos(angle))
    arc=math.sin(angle)*(1 if west==out else -1)
    return x-205*arc,y+433*arc
