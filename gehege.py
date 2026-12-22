"""Gatterbau, Tore und Tiere, die auf dem Weg zum ausgelegten Futter sind."""
from dataclasses import dataclass
import math

import wege
from ausruestung import held
from insel import LAKES, MAP_EDGE, SOURCE, terrain, water
from regeln import DAY, NIGHT, BEWEGUNG

GATE_SPEED=1.35*BEWEGUNG
from tierwege import between, dry, join_herd, new_obstacle
from werkstatt import Fence


AUTO_LENGTH=8
LURE_DISTANCE=175
GRAZING_TIME=60
HERBIVORES=("Schaf","Kuh","Pferd")


def has_shelter(world):
    """Der erste Unterstand hat Vorrang vor den späteren Weiden."""
    return (any(f.enclosed and f.species=="Schaf" for f in world.fences) or
            any(p.task=="Zaun" and p.needs.alive for p in world.people))


def hunt_stock(world,kind):
    """Der Jagdplan muss bei lauter geschützten Zuchtpaaren auf andere Nahrung ausweichen."""
    herd=[a for a in world.animals if a.alive and a.species==kind]
    if len(herd)<=2 or any(a.young or not a.pen or not a.pen.closed for a in herd):
        return len(herd)
    if any(sum(b.pen is a.pen for b in herd)>2 for a in herd):
        return len(herd)
    return 2


def next_pasture(world):
    """Erst die Schafe sichern, bei wachsenden Herden weitere Weiden einrichten."""
    if any(p.task=="Zaun" and p.needs.alive for p in world.people):
        return
    places={kind:sum(f.capacity for f in world.fences if f.species==kind)
            for kind in ("Schaf","Kuh")}
    if not places["Schaf"] and world.count("Schaf"):
        return "Schaf"
    if len(world.homes)<3:
        return
    pairs=max(2,(len(world.homes)+3)//4)
    for kind in ("Kuh","Schaf"):
        free=sum(a.alive and a.species==kind and not a.pen and not a.young for a in world.animals)
        if places[kind]<4*pairs and free>=4 and world.count(kind)>=places[kind]+4:
            return kind


def raise_calves(world,animal_type):
    """Pro geschütztem Paar mit Platz kann alle drei Tage ein Jungtier dazukommen."""
    for i,f in enumerate(world.fences):
        if (not f.closed or f.species not in ("Kuh","Schaf") or
                (int(world.time//DAY)+i)%3):
            continue
        group=[a for a in world.animals if a.alive and a.pen is f]
        parents=[a for a in group if a.species==f.species and not a.young
                 and a.parenting_until<=world.time]
        if len(group)>=f.capacity or len(parents)<2 or any(a.born==world.time for a in group):
            continue
        used={a.pen_slot for a in group}
        slot=next(j for j in range(f.capacity) if j not in used)
        pair=tuple(parents[:2])
        for parent in pair:
            parent.parenting_until=world.time+3*DAY
        child=animal_type(f.species,f.pos,world.random.uniform(0,math.tau),
                          born=world.time,pen=f,pen_slot=slot,parents=pair)
        child.home=child.position(world.time)
        world.animals.append(child)
        world.log("Nachwuchs im Gehege · "+("Kalb" if f.species=="Kuh" else "Lamm"))


def expand_pasture(world,p,s,action):
    """Nur freie Arbeitszeit und eigenes Holz nutzen. Die Werft behält ihren Vorrat."""
    if (action not in ("Erkunden","Ausruhen","Schutz","Blumen","Bogen","Werkholz") or s.carrying or s.child or s.hungry
            or s.thirsty or s.night or s.low or not s.my_house or not s.flame
            or world.time%DAY>750 or (world.werft.aktiv and not world.werft.schiff and world.werft.holz<100)):
        return False
    if not any(q.task=="Lockfutter" for q in world.people):
        for fence in world.fences:
            if (fence.closed and math.dist(fence.gate,p.pos)<=350 and lure_needed(world,fence)
                    and world.command(p,"Lockfutter",fence,auto=True)):
                return True
    if not next_pasture(world):
        return False
    if s.bag["Holz"]>=2*AUTO_LENGTH:
        return world.command(p,"Zaun",auto=True)
    if any(q.task=="Holz" for q in world.people):
        return False
    if any(n.kind=="Holz" and not n.depleted for n in world.nodes):
        return world.command(p,"Holz",auto=True)
    return False


def lead_animal(world,builder,auto):
    kind=next_pasture(world) if auto else None
    candidates=(a for a in world.animals if a.alive and not a.pen
                and a.rest_until<=world.time and a.species in ("Schaf","Kuh")
                and not (a.pen_trip or a.escape)
                and (not auto or a.species==kind)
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
    if isinstance(lead,Fence):
        return lead if free_pasture(world,lead) else None
    fence=Fence(builder.pos,length)
    if not lead:
        return fence
    if not builder.manual and (terrain(*builder.pos) not in ("Grasland","Wiese")
            or any(math.dist(h.pos,builder.pos)<76 for h in world.houses)
            or any(math.dist(f.pos,builder.pos)<90 for f in world.fences if f.enclosed)
            or any(math.dist(builder.pos,site.center)<120 for site in world.cemeteries if not site.forest)):
        return None
    if (not lead.alive or lead.pen or lead.rest_until>world.time
            or any(water(*pt) for pt in fence.points)):
        return None
    now=world.time
    fence.species=lead.species
    animals=[lead]
    if lead.species in ("Schaf","Kuh") and fence.capacity>1:
        flock=[a for a in world.animals if a.species==lead.species and a.alive and not a.pen]
        # Bei gesunden Beständen bleiben zwei Tiere auf der freien Weide.
        if not builder.manual:
            fence.flock_time=lead.walk_time(now)-lead.herd_shift
            limit=min(fence.capacity,len(flock)-2 if len(flock)>=4 else len(flock))
        else:
            limit=fence.capacity
        nearby=(a for a in flock if a is not lead and not a.pen_trip and not a.escape and a.rest_until<=now
                and not any(p.target is a for p in world.people))
        for a in sorted(nearby,key=lambda a:(a.young,math.dist(a.position(now),fence.pos))):
            if len(animals)>=limit:
                break
            origin=a.position(now)
            if (math.dist(origin,fence.pos)<=seconds*1.7 and dry(origin,fence.pos)
                    and not any(f.blocks(origin,fence.pos) for f in world.fences)):
                animals.append(a)
    for slot,a in enumerate(animals):
        a.gathering=Gathering(fence,slot,a.position(now),now,seconds)
        a.hold(now,seconds*2)
    return fence


def close_fence(world,fence):
    world.fences.append(fence)
    count=0
    for a in world.animals:
        if (fence.sides and a.alive and a.species in HERBIVORES and not a.rider
                and not a.pen and count<fence.capacity and fence.contains(a.position(world.time))):
            origin=a.position(world.time)
            a.pen,a.pen_slot=fence,count
            a.gathering=None
            a.pen_trip=GateTrip(fence,origin,[fence.grazing(count,a.offset,world.time)])
            count+=1
            if not fence.species:
                fence.species=a.species
        if a.gathering and a.gathering.fence is fence:
            if a.alive:
                a.pen,a.pen_slot=fence,a.gathering.slot
                count+=1
            a.gathering=None
    if count:
        world.log(f"{fence.species} · Schutz vor Wölfen · {count} von {fence.capacity} Plätzen belegt")
    if fence.enclosed:
        corners=fence.points
        new_obstacle(world,wege.Box(*corners[0],*corners[2],"Gehege"))


def free_pasture(world,fence):
    """Der gewählte Umriss und der Zugang zum Tor müssen auf Land liegen."""
    if not fence.enclosed or fence.length!=2*sum(fence.size) or min(fence.size)<1:
        return False
    corners=fence.points
    if any(math.hypot(*pt)>MAP_EDGE or water(*pt) or terrain(*pt)=="Sandinsel" for pt in corners):
        return False
    if fence.contains(SOURCE) or any(fence.contains(pt[:2]) for pt in LAKES):
        return False
    if water(*fence.pos) or not wege.free_area(world,fence.pos,*fence.size):
        return False
    if any(not dry(a,b) for a,b in zip(corners,corners[1:])):
        return False
    for other in world.fences:
        if other.enclosed and all(abs(x-y)<=(a+b)/2+1 for x,y,a,b in
                                  zip(fence.pos,other.pos,fence.size,other.size)):
            return False
    x,y=fence.gate
    return wege.free_position(world,(x,y+1))


def gate_command(world,p,action,fence,auto,fail):
    if (p.forest or p.cave or p.summit or p.aboard or not isinstance(fence,Fence)
            or fence not in world.fences or not fence.enclosed):
        return fail("Dafür brauchst du ein Gehege auf der Hauptinsel.")
    if action=="Lockfutter" and world.chest.food<1 and not held(p,"Futter"):
        return fail("Zum Anlocken brauchst du einen Barren Futter im Gepäck oder Lager.")
    world.leave(p)
    if action=="Gatter":
        job="Schließt das Tor" if fence.opened else "Öffnet das Tor"
        pos=fence.gate
    else:
        job="Legt Futter ins Gehege"
        pos=fence.pos
    world.go_land(p,job,pos,action,fence)
    p.manual=not auto
    return True


def gate_arrive(world,p,task,fence):
    from inventar16 import bait, drop_food
    if math.dist(p.pos,fence.gate if task=="Gatter" else fence.pos)>1.5:
        world.log("Der Zugang zum Gehege ist blockiert.")
        return
    if task=="Lockfutter":
        if p.manual or not any(fence.contains(s.pos) for s in bait(world)):
            if not drop_food(world,p,fence.pos):
                world.log("Kein Futter für das Gehege verfügbar.")
                return
            world.log(f"{p.name} legt einen Barren Futter ins Gehege.")
        fence.keeper=p.name if not p.manual else ""
        fence.opened=True
    else:
        fence.opened=not fence.opened
        fence.keeper=""
    fence.opened_at=world.time
    fence.next_check=0
    world.log("Gehegetor geöffnet." if fence.opened else "Gehegetor geschlossen.")


@dataclass
class GateTrip:
    """Einzelne Wegstücke zum Tor und von dort ins Gehege oder wieder hinaus."""
    fence: Fence
    pos: tuple
    route: list
    food: object = None
    entering: bool = True

    def move(self,world,dt):
        start=self.pos
        while self.route and dt>0:
            dest=self.route[0]
            distance=math.dist(self.pos,dest)
            step=between(self.pos,dest,GATE_SPEED*dt/distance) if distance>GATE_SPEED*dt else dest
            # Bei einer Kurve vor dem Tor die Ecke im Bild nicht abschneiden.
            if self.pos!=start and self.fence.blocks(start,step):
                return True
            path=wege.detour(world,self.pos,step,dest)
            if path is not None:
                if not path:
                    return False
                self.route[:1]=path
                return True
            if water(*step) or any(f.blocks(self.pos,step) and not
                                   (f is self.fence and f.contains(self.pos) and f.contains(step))
                                   for f in world.fences):
                return False
            self.pos=step
            dt-=distance/GATE_SPEED
            if self.pos==dest:
                self.route.pop(0)
        return True


def _continue_grazing(world,a,pos):
    """Nach dem Verlassen vom tatsächlichen Standort wieder zur Herde laufen."""
    a.pen=a.pen_trip=None
    a.rest_until=a.delay=0
    now=world.time-a.herd_shift
    occupied={b.trail.slot for b in world.animals if b is not a and b.alive
              and b.species==a.species and b.trail and not b.pen}
    route=join_herd(a.species,occupied,pos,now,birth=False,extra=world.new_trunks)
    a.trail,a.home,a.joins_at=route or (None,pos,now)
    a.joins_from=now


def _enter(world,a,fence):
    used={b.pen_slot for b in world.animals if b.alive and b.pen is fence}
    slot=next((i for i in range(fence.capacity) if i not in used),None)
    if slot is None:
        return False
    a.pen,a.pen_slot=fence,slot
    if not fence.species:
        fence.species=a.species
    return True


def _lure(world,fence,food):
    if sum(a.alive and a.pen is fence for a in world.animals)>=fence.capacity:
        return
    candidates=(a for a in world.animals if a.alive and a.species in HERBIVORES
                and not a.pen and not a.pen_trip and not a.escape and not a.rider
                and a.rest_until<=world.time and not any(p.target is a for p in world.people)
                and (not fence.keeper or not fence.species or a.species==fence.species))
    def distance(a):
        return math.dist(a.position(world.time),fence.gate)
    for a in sorted(candidates,key=distance):
        if distance(a)>LURE_DISTANCE:
            break
        start=a.position(world.time)
        path=fence.entrance(start)+[food.pos]
        if not all(dry(u,v) and not any(f.blocks(u,v) for f in world.fences if f is not fence)
                   for u,v in zip([start]+path,path)):
            continue
        a.pen_trip=GateTrip(fence,start,path,food)
        a.gathering=None
        return


def _trip_tick(world,a,dt):
    from inventar16 import bait, eat_bait
    trip=a.pen_trip
    fence=trip.fence
    if not a.alive or a.rider:
        a.pen_trip=None
        return
    inside=fence.contains(trip.pos)
    if (a.escape or fence.closed and (not inside or not trip.entering)
            or trip.food and trip.food not in bait(world) or not trip.move(world,dt)):
        if not inside and not fence.contains(trip.pos):
            _continue_grazing(world,a,trip.pos)
        else:
            if not a.pen:
                _enter(world,a,fence)
            a.pen_trip=None
        return
    if trip.route:
        return
    if not trip.entering:
        _continue_grazing(world,a,trip.pos)
        return
    if trip.food:
        if not _enter(world,a,fence):
            trip.entering=False
            trip.route=[fence.gate,(fence.gate[0],fence.gate[1]+1)]
            return
        if eat_bait(world,trip.food):
            world.log(f"{a.species} frisst das Lockfutter.")
        fence.opened_at=world.time
        trip.food=None
        trip.route=[fence.grazing(a.pen_slot,a.offset,world.time)]
        if fence.keeper:
            fence.opened=False
            fence.keeper=""
            world.log("Die Herde ist im Gehege. Das Tor ist zu.")
    else:
        a.pen_trip=None


def leave_pen(a,now):
    """Der Weg nach draußen führt auch bei einer Flucht über den Torbereich."""
    fence=a.pen
    if fence and fence.opened and not a.pen_trip:
        x,y=fence.gate
        a.pen_trip=GateTrip(fence,a.position(now),[(x,y),(x,y+1)],entering=False)
        fence.opened_at=now


def lure_needed(world,fence):
    """Freie Plätze nachfüllen, wenn ein Tier nahe genug ist und Zeit bis zur Nacht bleibt."""
    if fence.flock_time is None or world.chest.food<12 or world.time%DAY>=DAY-NIGHT-300:
        return False
    occupied=sum(a.alive and a.pen is fence for a in world.animals)
    if occupied>=fence.capacity:
        return False
    free=[a for a in world.animals if a.alive and a.species==fence.species
          and not a.pen and not a.pen_trip and not a.escape and a.rest_until<=world.time]
    return (occupied<2 or len(free)>2) and any(
        math.dist(a.position(world.time),fence.gate)<LURE_DISTANCE for a in free)


def gate_tick(world,dt):
    """Futter bleibt auf dem Boden, bis es tatsächlich ein Tier erreicht."""
    for a in world.animals:
        if a.pen_trip:
            _trip_tick(world,a,dt)
    for fence in world.fences:
        if not fence.enclosed or fence.next_check>world.time:
            continue
        fence.next_check=world.time+3
        if fence.closed:
            fence.next_check=world.time+20
            if not lure_needed(world,fence) or any(p.task=="Lockfutter" for p in world.people):
                continue
            for p in world.people:
                if (p.needs.alive and not p.manual and not p.aboard and not p.carrying and
                        not p.cave and not p.forest and not p.task and not p.inside and not p.cargo
                        and world.time-p.born>=world.adult_age and math.dist(p.pos,fence.gate)<180):
                    world.command(p,"Lockfutter",fence,auto=True)
                    break
            continue
        from inventar16 import bait
        food=next((stack for stack in bait(world) if fence.contains(stack.pos)),None)
        if fence.keeper and (world.time-fence.opened_at>220 or world.time%DAY>=DAY-NIGHT):
            fence.keeper=""
            fence.opened=False
        elif food:
            if not any(a.pen_trip and a.pen_trip.fence is fence and a.pen_trip.food for a in world.animals):
                _lure(world,fence,food)
        elif world.time-fence.opened_at>GRAZING_TIME:
            for a in world.animals:
                if a.pen is fence and a.alive and not a.pen_trip and a.rest_until<=world.time:
                    leave_pen(a,world.time)
                    break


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
            route=join_herd("Schaf",taken,pen.gate,t,birth=False,extra=world.new_trunks)
            if not route:
                break
            a.pen=None
            a.trail,a.home,a.joins_at=route
            a.rest_until=a.delay=0
            a.herd_shift,a.joins_from=shift,t
            taken.add(a.trail.slot)
            world.log("Ein Schaf kehrt auf die freie Weide zurück.")
