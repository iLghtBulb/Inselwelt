"""Küstenabschnitte für einen Bootsbau aus Sicht des Erbauers vergleichen."""
from copy import copy
import math

import waldinsel
import wege
from boote import PORTS, SHIP_CLEARANCE, clear_lane, open_water
from insel import coast, terrain
from klettern import CLIFF, ROCK
from natur import LANDING, OFFSHORE, WEST, global_pos
from regeln import LAND_SPEED, SWIM_SPEED
from riffweg import ROUTE, collision
from schiffbruch import SAIL_SPEED


def _wreck(world,p):
    return (not p.forest and p not in world.council.crew and not world.drifter
            and world.salvage_available and not world.salvager())


def _reserved(world,p=None):
    """Auch im Bau befindliche, ankommende und vorübergehend verlassene Plätze."""
    forest=p.forest if p is not None else False
    for boat in world.boats:
        if boat.forest==forest:
            yield boat.pos
            if boat.driver and boat.home:
                yield boat.home
        if not forest and boat.origin:
            yield boat.origin[1]
    for q in world.people:
        if q is p or not q.needs.alive:
            continue
        if q.task=="Boot" and q.forest==forest:
            yield q.target[1][1]
        if q.task in ("Auf See","Anlegen") and isinstance(q.target,tuple):
            arrival=not q.forest if q.task=="Auf See" else q.forest
            if arrival==forest:
                yield q.target[1]


def _coast_sites(p,target):
    """Suche um die Richtung zum Ziel. Startort und Risikoneigung verschieben
    die Suchrichtung, die tatsächlichen Koordinaten liefert die Küstenlinie.
    """
    caution=p.personality.caution/100
    bias=.22*(1-caution)
    bearing=math.atan2(target[1]+bias*p.pos[1],target[0]+bias*p.pos[0])
    perimeter=waldinsel.coast if p.forest else coast
    step=24/perimeter(bearing)
    for i in range(-19,20):
        angle=bearing+i*step
        dx,dy=math.cos(angle),math.sin(angle)
        edge=perimeter(angle)
        shore=edge-9-3*caution
        anchor=edge+12
        yield (dx*shore,dy*shore),(dx*anchor,dy*anchor)


def _clear(world,shore,anchor,forest):
    if not wege.free_area(world,shore,16,16,forest) or not wege.land(shore,forest):
        return False
    if not forest:
        if world.fire_pos and math.dist(shore,world.fire_pos)<18:
            return False
        if any(math.dist(shore,f.pos)<10 for f in world.fields):
            return False
        if any(math.dist(shore,f.pos)<10+math.dist(f.pos,f.points[0]) for f in world.fences):
            return False
    at=global_pos(anchor,forest)
    if not open_water(at) or collision(global_pos(shore,forest),at):
        return False
    # Platz zum Arbeiten an Land und genug freies Wasser um den Rumpf.
    for dx,dy in ((6,0),(-6,0),(0,6),(0,-6),(4,4),(4,-4),(-4,4),(-4,-4)):
        if (not wege.land((shore[0]+dx,shore[1]+dy),forest)
                or not open_water((at[0]+dx,at[1]+dy))):
            return False
    return True


def _walk(world,person,shore):
    """Mit denselben Furten und Zwischenzielen wie beim späteren Fußweg rechnen."""
    if person.forest:
        route=waldinsel.route(person.pos,shore)
        if not route:
            return math.inf
    else:
        probe=copy(person)
        probe.manual=False
        world.go_land(probe,"Zum Boot",shore,"Boot")
        route=[probe.goal,*probe.waypoints]
    seconds=0
    a=person.pos
    for b in route:
        length=math.dist(a,b)
        steps=max(1,math.ceil(length/20))
        rock=False
        for i in range(1,steps+1):
            pt=a[0]+(b[0]-a[0])*i/steps,a[1]+(b[1]-a[1])*i/steps
            if person.forest:
                if CLIFF.contains(pt):
                    return math.inf
                speed=LAND_SPEED
            else:
                ground=terrain(*pt)
                if ground=="Meer":
                    return math.inf
                rock=rock or ROCK.contains(pt)
                speed=SWIM_SPEED if ground in ("Bach","See","Quelle") else LAND_SPEED
            seconds+=length/(speed*steps)
        if rock:
            # Beim Laufen erzwingt klettern.detour einen Bogen um den Seefelsen.
            seconds+=(math.pi-2)*ROCK.radius/SWIM_SPEED
        a=b
    return seconds


def shipyard_free(world,shore,anchor):
    """Der breite Rumpf benötigt mehr Abstand als ein normales Boot."""
    return (all(math.dist(anchor,pt)>=SHIP_CLEARANCE for pt in _reserved(world))
            and _clear(world,shore,anchor,False))


def choose_site(world,p):
    """Ein eigener Bauplatz besteht aus Arbeitsort und Liegeplatz in lokalen Metern."""
    crew=world.council.crew if p in world.council.crew else ()
    target=WEST if p.forest else ROUTE[1] if _wreck(world,p) else OFFSHORE
    destination=global_pos(target,p.forest)
    reserved=list(_reserved(world,p))
    nature=p.personality
    score=math.inf
    best=None
    for shore,anchor in _coast_sites(p,target):
        if not p.forest and world.yard_reserved(anchor):
            continue
        if crew and not p.forest and math.dist(shore,LANDING)>420:
            continue
        if any(math.dist(anchor,pt)<35 for pt in reserved):
            continue
        if not _clear(world,shore,anchor,p.forest):
            continue
        if not clear_lane(global_pos(anchor,p.forest),destination):
            continue
        walk=_walk(world,p,shore)
        for other in crew:
            if other is not p and other.forest==p.forest:
                walk+=max(0,_walk(world,other,shore)-walk)*nature.teamwork/100
        # Vorsichtige suchen kurze Fahrten und bekannte Anlegestellen.
        # Neugierige erkunden neue Ufer, Mutige sparen sich längere Fußwege.
        berth=min(math.dist(shore,port) for port,_ in PORTS[p.forest])
        trip=math.dist(anchor,target)/SAIL_SPEED
        # Auch bei schnellen Schritten bevorzugen die Figuren einen nahen Bauplatz.
        naehe=math.dist(p.pos,shore)*.45
        cost=((walk+naehe)*(.6+nature.courage/100)+trip*(.8+nature.caution/65)
              +min(60,berth)*(nature.caution-nature.curiosity)/100)
        if cost<score:
            best,score=(shore,anchor),cost
    return best


def reason(world,p,site):
    shore,_=site
    if p.forest:
        return "Ich baue am Westufer. Von dort kommen wir direkt zur Hauptinsel."
    if p in world.council.crew:
        return "Ich baue unser Boot im Osten. Wir kommen beide dorthin und können direkt zur Waldinsel fahren."
    if _wreck(world,p):
        return "Ich baue am Südwestufer. Von dort komme ich gut zur Durchfahrt am Wrack."
    if p.personality.caution>=65:
        return "Ich baue an der Ostküste. Von dort ist die Überfahrt kurz und die Strecke frei."
    if min(math.dist(shore,port) for port,_ in PORTS[False])>12:
        return "Ich probiere eine neue Stelle am Ostufer aus. Da ist Platz und der Weg zur Waldinsel ist frei."
    return "Ich baue an der Ostküste. So spare ich mir einen langen Umweg zum Boot."
