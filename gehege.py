"""Schafherden, die beim Bau eines Gatters zusammengetrieben werden."""
from dataclasses import dataclass
import math

from insel import terrain, water
from regeln import DAY
from tierwege import between, dry, join_herd
from werkstatt import Fence


AUTO_LENGTH=8


def has_shelter(world):
    """Ein Schafgatter genügt. Auch ein laufender Bau zählt als Auftrag."""
    return (any(f.closed and f.species=="Schaf" for f in world.fences) or
            any(p.task=="Zaun" and p.needs.alive for p in world.people))


def lead_animal(world,builder,auto):
    candidates=(a for a in world.animals if a.alive and not a.pen
                and a.rest_until<=world.time and a.species in ("Schaf","Kuh")
                and (not auto or a.species=="Schaf")
                and (not auto or terrain(*a.position(world.time)) in ("Grasland","Wiese"))
                and not any(p.target is a for p in world.people))
    def distance(a):
        return math.dist(builder.pos,a.position(world.time))
    lead=min(candidates,key=lambda a:(auto and a.young,distance(a)),default=None)
    if lead and (auto or distance(lead)<=25):
        return lead


@dataclass(frozen=True)
class Gathering:
    fence: Fence
    slot: int
    origin: tuple
    start: float
    duration: float

    def position(self,time,offset):
        # Bei einem Abbruch gibt es keinen Zaun. Dann laufen die Tiere
        # von selbst zu ihrem vorherigen Weideplatz zurück.
        fraction=1-abs((time-self.start)/self.duration-1)
        if fraction>0:
            return between(self.origin,self.fence.grazing(self.slot,offset,time),fraction)


def gather(world,builder,lead,length,seconds):
    """Nur Nachbarn mit trockenem Weg kommen während der Bauzeit zum Gatter."""
    fence=Fence(builder.pos,length)
    if not lead:
        return fence
    if not builder.manual and (terrain(*builder.pos) not in ("Grasland","Wiese")
            or any(math.dist(h.pos,builder.pos)<76 for h in world.houses)
            or any(math.dist(builder.pos,site.center)<120 for site in world.cemeteries if not site.forest)):
        return None
    if (not lead.alive or lead.pen or lead.rest_until>world.time
            or any(water(*pt) for pt in fence.points)):
        return None
    now=world.time
    fence.species=lead.species
    animals=[lead]
    if lead.species=="Schaf" and fence.capacity>1:
        flock=[a for a in world.animals if a.species=="Schaf" and a.alive and not a.pen]
        # Zwei Erwachsene im Gatter sind gegen Wölfe geschützt. Eine zweite
        # Gruppe wandert weiter. Kleine Restbestände bekommen zuerst Schutz.
        if not builder.manual:
            fence.flock_time=lead.walk_time(now)-lead.herd_shift
            limit=2 if len(flock)>=4 else len(flock)
        else:
            limit=fence.capacity
        nearby=(a for a in flock if a is not lead and a.rest_until<=now
                and not any(p.target is a for p in world.people))
        for a in sorted(nearby,key=lambda a:(a.young,math.dist(a.position(now),fence.pos))):
            if len(animals)>=limit:
                break
            origin=a.position(now)
            if math.dist(origin,fence.pos)<=seconds*1.7 and dry(origin,fence.pos):
                animals.append(a)
    for slot,a in enumerate(animals):
        a.gathering=Gathering(fence,slot,a.position(now),now,seconds)
        a.hold(now,seconds*2)
    return fence


def close_fence(world,fence):
    world.fences.append(fence)
    count=0
    for a in world.animals:
        if a.gathering and a.gathering.fence is fence:
            if a.alive:
                a.pen,a.pen_slot=fence,a.gathering.slot
                count+=1
            a.gathering=None
    if count and fence.species=="Schaf":
        world.log(f"Schutz vor Wölfen · {count} von {fence.capacity} Plätzen belegt")


def breeding_pairs(adults,animals):
    """Ein Paar muss im selben Gatter oder zusammen im Freien sein."""
    if not any(a.pen for a in adults):
        return adults
    return [a for a in adults if any(b is not a and b.pen is a.pen for b in adults)
            and (not a.pen or sum(b.alive and b.pen is a.pen for b in animals)<a.pen.capacity)]


def turnout(world):
    """Nach Erholung eines Restbestands wieder eine freie Gruppe bilden."""
    for pen in world.fences:
        if pen.flock_time is None or pen.species!="Schaf" or not pen.closed:
            continue
        sheep=[a for a in world.animals if a.alive and a.species=="Schaf"]
        free=[a for a in sheep if not a.pen]
        if len(free)>=2:
            return
        adults=[a for a in sheep if a.pen is pen and world.time-a.born>=2*DAY]
        if len(adults)<4-len(free):
            continue
        # Ohne freie Herde beginnt der nächste Rundweg am Ort des Zaunbaus.
        shift=free[0].herd_shift if free else world.time-pen.flock_time
        t=world.time-shift
        taken={a.trail.slot for a in free if a.trail}
        for a in adults[2:4-len(free)]:
            route=join_herd("Schaf",taken,a.position(world.time),t,birth=False,extra=world.new_trunks)
            if not route:
                break
            a.pen=None
            a.trail,a.home,a.joins_at=route
            a.rest_until=a.delay=0
            a.herd_shift,a.joins_from=shift,t
            taken.add(a.trail.slot)
            world.log("Ein Schaf kehrt auf die freie Weide zurück.")
