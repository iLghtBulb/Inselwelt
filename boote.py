"""Boote mit zwei und große Schiffe mit hundert Plätzen, jeweils inklusive Steuer."""
from collections import Counter
from dataclasses import dataclass, field
from functools import lru_cache
import heapq
import math

import sandinsel
import waldinsel
import wege
from festland import KAP
from insel import LAKES, terrain, water
from natur import LANDING, OFFSET, OFFSHORE, WEST, global_pos
from riffweg import BEACH, ROUTE, collision
from werkstatt import RECIPES
from inventar16 import inventory
from fracht import Cargo

SHIP_CLEARANCE=50
SHIP_CAPACITY=100
# Der erste Punkt liegt trocken, der zweite im flachen Meer.
EAST=(LANDING,(1010,0))
WEST_DOCK=(waldinsel.DOCK,(-345,0))
COVE=(BEACH,(-700,684))
BOARDING=("Zur Küste","Einsteigen")
LANDING_TASKS=("Aussteigen","An Land")
PILOT_TASKS=("Auf See","Anlegen","Heim zum Steg","Fernfahrt")


@dataclass(eq=False)
class Boat:
    pos: tuple
    forest: bool
    shore: tuple | None
    owner: str
    driver: object = None
    facing_left: bool = False
    home: tuple | None = None
    passenger: object = None
    pending: object = None
    origin: tuple | None = None
    visitors: tuple = ()
    voyage: object = None
    large: bool = False
    cargo: Cargo = field(default_factory=Cargo)
    extra_passengers: tuple = ()

    @property
    def capacity(self):
        return SHIP_CAPACITY if self.large else 2

    @property
    def passengers(self):
        # Der erste Mitfahrer bleibt auch bei größeren Gruppen auf Deck sichtbar.
        return ((self.passenger,) if self.passenger else ())+self.extra_passengers

    @property
    def occupants(self):
        return ((self.driver,) if self.driver else ())+self.passengers

    def seat(self,people):
        """Die erste Person steuert. Beim Aussteigen rückt die nächste nach."""
        if len(people)>self.capacity:
            raise ValueError("Zu viele Personen für dieses Schiff.")
        self.driver=people[0] if people else None
        self.passenger=people[1] if len(people)>1 else None
        self.extra_passengers=tuple(people[2:])

    @property
    def at_shore(self):
        if not self.driver:
            return self.shore is not None
        if self.driver.task not in ("","Wartet an Bord") or self.driver.goal is not None:
            return False
        return self.bank() is not None

    def bank(self):
        if self.shore and math.dist(self.shore,self.pos)<(48 if self.large else 31):
            return self.shore
        return waterfront(self.pos,self.forest)

    @property
    def lake(self):
        return not self.forest and terrain(*self.pos)=="See"


@dataclass(eq=False)
class Trip:
    boat: Boat
    mode: str
    payload: object = None


def berths(forest=False):
    if not forest:
        yield EAST
        yield COVE
    else:
        yield WEST_DOCK
    for d in range(45,361,45):
        for y in (-d,d):
            if forest:
                x=next(x for x in range(-445,0) if waldinsel.land(x,y))
                yield ((x+12,y),(x-12,y))
            else:
                x=next(x for x in range(1150,400,-1) if terrain(x,y)!="Meer")
                yield ((x-11,y),(x+11,y))


PORTS=tuple(berths()),tuple(berths(True))


def lake_berths():
    for cx,cy,*_ in LAKES:
        for side in (-1,1):
            x=next(cx+side*i for i in range(1,370) if terrain(cx+side*i,cy)!="See")
            yield (x+side*8,cy),(x-side*11,cy)


LAKE_PORTS=tuple(lake_berths())


def open_water(pt):
    x,y=pt
    return terrain(x,y)=="Meer" and (x<1400 or not waldinsel.land(x-OFFSET,y))


@lru_cache(maxsize=16384)
def clear_lane(a,b):
    if collision(a,b):
        return False
    n=max(1,math.ceil(math.dist(a,b)/5))
    return all(open_water((a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n))
               for i in range(1,n))


# Wegpunkte vor den Kaps, nicht durch die Landmasse zum anderen Steg abkürzen.
BUOYS=(*ROUTE[1:],COVE[1],(-718,775),(-696,838),(-671,910),(-660,984),
       (-583,1015),(-579,1164),(-390,1125),(-380,1020),(-256,1025),
       (16,1070),(337,1030),(680,940),(893,745),(994,517),(1080,244),OFFSHORE,
       *((round(1170*math.cos(i*math.pi/12)),round(1170*math.sin(i*math.pi/12))) for i in range(12,24)),
       *sandinsel.BUOYS)


@lru_cache(maxsize=512)
def sea_path(a,b):
    """Kürzester freier Kurs zwischen sichtbaren Seezeichen, in globalen Metern."""
    if not open_water(a) or not open_water(b):
        return ()
    if clear_lane(a,b):
        return (b,)
    queue=[(math.dist(a,b),0,a,())]
    cost={a:0}
    while queue:
        _,travel,pos,via=heapq.heappop(queue)
        if pos==b:
            return via
        if travel>cost[pos]:
            continue
        for pt in (*BUOYS,b):
            new=travel+math.dist(pos,pt)
            if new>=cost.get(pt,math.inf) or not clear_lane(pos,pt):
                continue
            cost[pt]=new
            heapq.heappush(queue,(new+math.dist(pt,b),new,pt,via+(pt,)))
    return ()


def waterfront(point,forest):
    """Zum Aussteigen muss das Ufer zu Fuß erreichbar sein."""
    x,y=point
    # Nur die Fernfahrt hat eine Anlegestelle in Fjordland.
    if not forest and x<KAP+30:
        return None
    for radius in range(2,30,2):
        for i in range(24):
            a=math.tau*i/24
            pt=x+math.cos(a)*radius,y+math.sin(a)*radius
            if waldinsel.land(*pt) if forest else not water(*pt):
                return pt
    return None


class Boats:
    def yard_reserved(self,at):
        """Auch während des Baus und der Fernfahrt den Liegeplatz freihalten."""
        site=self.werft.site
        return site is not None and math.dist(site[1],at)<SHIP_CLEARANCE

    def on_sand(self,p):
        return not (p.forest or p.cave or p.boat) and sandinsel.land(*p.pos)

    def sand_home(self,p):
        if not self.command(p,"Heimfahrt",auto=True):
            p.go("Wartet auf ein Boot")
            p.wait=15

    def sand_route(self,p,action,point,auto,fail):
        if p.cave or p.summit:
            return None
        island=self.on_sand(p)
        if action in ("Ziel","Heimfahrt") and point and (not p.forest or action=="Heimfahrt"):
            if sandinsel.land(*point):
                if island:
                    p.go("Auf der Sandinsel",point,"Ziel",via=sandinsel.path(p.pos,point))
                    p.manual=not auto
                    return True
                return self.board_for(p,"Sandinsel",point,auto,fail)
        departing=island or (p.boat and not p.forest and p.boat.shore and sandinsel.land(*p.boat.shore))
        if departing and (action=="Heimfahrt" or action=="Ziel" and point and terrain(*point)!="Meer"):
            return self.board_for(p,"Zur Hauptinsel",point,auto,fail)
        if action in ("Durchsuchen","Tragen","Begraben","Friedhof") and hasattr(point,"pos"):
            if island!=sandinsel.land(*point.pos):
                return fail("Erst mit dem Boot zum richtigen Ufer fahren.")
            if action!="Friedhof":
                return None
        if island:
            if action not in ("Ziel","Auto","Waldinsel","Einsteigen","Boot nutzen","Boot",
                              "Schlafen","Anziehen","Ausziehen"):
                return fail("Dafür mit dem Boot zur Hauptinsel zurückfahren.")
        return None

    def sand_berth(self,p):
        start=global_pos(p.pos,p.forest)
        for shore,at in sorted(sandinsel.BERTHS,key=lambda pair:math.dist(pair[1],start)):
            if any(not b.forest and math.dist(b.pos,at)<33 for b in self.boats if b is not p.boat):
                continue
            if any(q.task=="Boot" and math.dist(q.target[1][1],at)<33 or
                   q.task in ("Auf See","Anlegen") and math.dist(q.target[1],at)<33 for q in self.people):
                continue
            if wege.free_position(self,shore,False,3):
                return shore,at
        return None

    def free_berth(self,forest=False,cove=False,lake=None,returning=None):
        slots=PORTS[forest]
        if lake:
            slots=(lake,)
        elif not forest:
            slots=(COVE,EAST,*slots[2:]) if cove else slots
            if returning and returning.origin:
                slots=(returning.origin,*slots)
        for shore,at in slots:
            if not forest and self.yard_reserved(at):
                continue
            if not forest and shore==BEACH and not cove and not returning:
                continue
            if any(b.forest==forest and math.dist(b.pos,at)<33 for b in self.boats):
                continue
            if not forest and any(b is not returning and b.origin and
                                  math.dist(b.origin[1],at)<33 for b in self.boats):
                continue
            # Wer zum Wrack oder aufs offene Meer fährt, braucht den Steg für die Rückkehr.
            if any(b.driver and b.forest==forest and b.home and math.dist(b.home,at)<33 and
                   b.driver.task not in ("Auf See","Anlegen") for b in self.boats):
                continue
            if any(q.forest==forest and q.task=="Boot" and math.dist(q.target[1][1],at)<33 for q in self.people):
                continue
            if any(q.task in ("Auf See","Anlegen") and math.dist(q.target[1],at)<33 and
                   (not q.forest if q.task=="Auf See" else q.forest)==forest for q in self.people):
                continue
            if wege.free_position(self,shore,forest,3):
                return shore,at
        return None

    def boarding(self,boat,exclude=None):
        return [q for q in self.people if q is not exclude and q.task in BOARDING
                and isinstance(q.target,Trip) and q.target.boat is boat and q.needs.alive]

    def seat_available(self,p,b,mode=None,manual=False):
        # Am fernen Kap ist das Boot für die Rückfahrt seiner Reisenden reserviert.
        if b.voyage or (b.large and mode not in (None,"Steuer")):
            return False
        drifting=not b.driver and not b.shore and not p.forest and open_water(p.pos) and math.dist(b.pos,p.pos)<3
        if b.forest!=p.forest or not (b.at_shore or drifting):
            return False
        if not b.forest and not drifting and math.dist(p.pos,b.pos)>32:
            if sandinsel.land(*p.pos)!=sandinsel.land(*b.bank()):
                return False
        if not manual:
            c=self.council
            if c.boat is b and p not in c.crew:
                return False
            if b.forest and p not in b.visitors and any(q.needs.alive and q.forest for q in b.visitors):
                return False
        reserved=self.boarding(b,p)
        if p.aboard or len(b.occupants)+len(reserved)>=b.capacity:
            return False
        if b.driver and not b.pending and mode!="Steuer":
            return False
        intent=b.pending or (reserved[0].target if reserved else None)
        return not intent or (mode in ("Steuer","Waldinsel","Heimfahrt","Sandinsel","Zur Hauptinsel")
                              and mode==intent.mode)

    def boat_for(self,p,shared=False,allow_lake=False,mode=None):
        if p.boat:
            return p.boat if not p.boat.large and (allow_lake or not p.boat.lake) else None
        def free(b):
            return not b.large and (allow_lake or not b.lake) and self.seat_available(p,b,mode,shared)
        return min((b for b in self.boats if free(b)),
                   key=lambda b:(p not in b.visitors,b.owner!=p.name,math.dist(p.pos,b.pos)),default=None)

    def has_boat(self,p):
        return self.boat_for(p) is not None

    def boat_expected(self):
        """Für eine ausgeliehene oder begonnene Fähre kein Ersatzboot bauen."""
        return (any(q.task=="Boot" and not q.forest for q in self.people) or
                any(not b.large and not b.voyage and not b.lake and (b.driver or b.origin and any(q.needs.alive for q in b.visitors)
                    or not b.forest and b.shore and not sandinsel.land(*b.shore)) for b in self.boats))

    def build_boat(self,p,auto,fail):
        from bootsplatz import choose_site, reason
        price=RECIPES["Boot"].cost
        if p.cave or p.summit or p.aboard:
            return fail("Zum Bootsbau an Land gehen.")
        if inventory(self,p)["Holz"]<price["Holz"]:
            return fail("Ein Boot braucht 30 Holz.")
        if self.on_sand(p):
            site=self.sand_berth(p)
        elif auto:
            site=choose_site(self,p)
        else:
            cove=not p.forest and p not in self.council.crew and (self.salvage_available or math.dist(p.pos,BEACH)<180)
            lake=next((slot for slot in LAKE_PORTS if not p.forest and math.dist(p.pos,slot[0])<80),None)
            site=self.free_berth(p.forest,cove,lake)
        if not site:
            return fail("Alle Bauplätze am Ufer sind belegt.")
        if not self.to_jetty(p,site[0],"Baut Boot am Ufer","Boot",(Counter(price),site,1),auto,fail):
            return False
        if auto:
            line=reason(self,p,site)
            if p in self.council.crew:
                self.announce_once(p,"Bauplatz",line)
            else:
                self.say(p,line)
        return True

    def to_jetty(self,p,shore,job,task,target,auto,fail):
        if self.on_sand(p):
            p.go(job,shore,task,target,sandinsel.path(p.pos,shore))
        elif p.forest:
            path=waldinsel.route(p.pos,shore)
            if not path and math.dist(p.pos,shore)>.01:
                return fail("Kein Weg zum Steg.")
            p.go(job,shore,task,target,path[:-1])
        else:
            self.go_land(p,job,shore,task,target)
        self.leave(p)
        p.manual=not auto
        return True

    def board_for(self,p,mode,payload,auto,fail,boat=None):
        if p.cave or p.on_rock or p.carrying:
            return fail("Erst an Land gehen und die Hände frei machen.")
        if (auto and p in self.council.crew and self.council.boat and
                self.council.stage in ("Überfahrt","Heimweg") and mode in ("Waldinsel","Heimfahrt")):
            boat=self.council.boat
        boat=boat or self.boat_for(p,shared=not auto,allow_lake=mode=="Steuer",mode=mode)
        if not boat or boat not in self.boats or boat.forest!=p.forest:
            return fail("Am Ufer fehlt ein Boot. Baue eins aus 30 Holz.")
        if boat.large and mode!="Steuer":
            return fail("Das große Schiff fährt nur nach Fjordland.")
        trip=Trip(boat,mode,payload)
        if p.boat:
            if boat is not p.boat or mode=="Steuer":
                return fail("Du bist bereits an Bord.")
            p.manual=not auto
            return self.depart(p,trip)
        if not self.seat_available(p,boat,mode,not auto):
            return fail("In diesem Boot ist kein Platz frei oder es ist schon unterwegs.")
        if math.dist(p.pos,boat.pos)<3 or not boat.shore and not p.forest and math.dist(p.pos,boat.pos)<28:
            p.go("Steigt ein",boat.pos,"Einsteigen",trip)
            p.manual=not auto
            self.leave(p)
            return True
        shore=boat.bank()
        if not shore:
            return fail("Das Boot liegt draußen auf See.")
        return self.to_jetty(p,shore,"Zum Boot","Zur Küste",trip,auto,fail)

    def disembark(self,p,shore=None):
        p.at_risk=False
        b=p.boat
        if not b:
            return
        p.boat=None
        steering=b.driver is p
        b.seat(tuple(q for q in b.occupants if q is not p))
        if not steering:
            return
        if b.driver:
            # Beim Aussteigen am Ufer oder beim Tod bleibt das Boot am selben Ort.
            q=b.driver
            if not p.needs.alive and p.task in (*PILOT_TASKS,"Wrack","Rückfahrt","Ziel"):
                q.go(p.job,p.goal,p.task,p.target)
                q.waypoints=p.waypoints.copy()
                q.work=p.work
            else:
                q.go("Am Steuer")
            for other in b.passengers:
                other.job="Fährt mit "+q.name
        else:
            b.pending=None
            b.shore=shore or waterfront(b.pos,b.forest)
            if b.voyage and not p.needs.alive:
                # Ohne Besatzung auf See beansprucht das Boot keinen Hafen mehr.
                b.cargo.food+=b.voyage.food
                b.voyage=b.origin=None
                b.visitors=()

    def land_party(self,p,shore,crossed=False):
        b=p.boat
        if crossed:
            visiting=b.forest or sandinsel.land(*shore)
            b.visitors=b.occupants if visiting else ()
            if not visiting:
                b.origin=None
        for person in reversed(b.occupants):
            self.disembark(person,shore)
            person.go("Steigt aus",shore,"An Land" if crossed else "Aussteigen")

    def exit_boat(self,p,auto,fail):
        if not p.boat:
            return fail("Die Figur ist nicht im Boot.")
        if not p.boat.at_shore:
            return fail("Zum Aussteigen zuerst am Ufer anhalten.")
        shore=p.boat.bank()
        if shore is None:
            return fail("Fahre näher ans Ufer, um auszusteigen.")
        self.disembark(p,shore)
        p.manual=not auto
        p.go("Steigt aus",shore,"Aussteigen")
        return True

    def sync_boat(self,p):
        b=p.boat
        if b and b.driver is p:
            b.pos,b.forest,b.facing_left=p.pos,p.forest,p.facing_left
            for q in b.passengers:
                q.pos,q.forest,q.facing_left=b.pos,b.forest,b.facing_left

    def ready_to_depart(self,p):
        b=p.boat
        if b.pending and not self.boarding(b):
            trip,b.pending=b.pending,None
            self.depart(p,trip)

    def pilot(self,p,task,trip):
        if task=="Zur Küste":
            if self.seat_available(p,trip.boat,trip.mode,p.manual):
                p.go("Steigt ein",trip.boat.pos,"Einsteigen",trip)
            else:
                p.go("Boot ist nicht mehr frei")
        elif task=="Einsteigen":
            b=trip.boat
            if not self.seat_available(p,b,trip.mode,p.manual) or math.dist(b.pos,p.pos)>1:
                p.go("Boot ist nicht mehr frei")
                return
            p.boat=b
            b.seat((*b.occupants,p))
            if b.driver is not p:
                p.go("Fährt mit "+b.driver.name,task="Mitfahrt")
                if trip.mode in ("Waldinsel","Heimfahrt","Sandinsel","Zur Hauptinsel"):
                    p.after_sailing=trip.payload
                self.sync_boat(b.driver)
            else:
                b.home=b.pos
                b.pending=trip
                p.go("Wartet an Bord",task="Wartet an Bord")
            self.ready_to_depart(b.driver)
        elif task=="Auf See":
            p.forest=not p.forest
            p.pos=((WEST if p.forest else OFFSHORE)[0],p.pos[1])
            self.sync_boat(p)
            lane=sea_path(global_pos(p.pos,p.forest),global_pos(trip[1],p.forest))
            via=[(u-OFFSET,v) if p.forest else (u,v) for u,v in lane[:-1]]
            p.go("Legt an",trip[1],"Anlegen",trip,via)
        elif task in ("Anlegen","Heim zum Steg"):
            self.land_party(p,trip[0],task=="Anlegen")
        elif task=="An Land":
            self.landed(p)
        elif task=="Aussteigen":
            p.go("Wieder an Land")

    def depart(self,p,trip):
        mode=trip.mode
        if mode=="Steuer":
            p.go("Am Steuer")
            return True
        if mode=="Wrack":
            return self.start_salvage(p,trip.payload)
        if mode=="Bergen":
            path=sea_path(p.pos,trip.payload.pos)
            if path:
                p.go("Birgt Leiche",path[-1],"Bergen",trip.payload,path[:-1])
                return True
            return self.return_boat(p)
        if mode=="Sandinsel":
            target=self.sand_berth(p)
        elif mode=="Zur Hauptinsel":
            target=self.free_berth(returning=p.boat)
        else:
            target=self.free_berth(not p.forest,returning=p.boat if p.forest else None)
        if not target:
            self.log("Am Ziel ist kein Liegeplatz frei.")
            return self.return_boat(p)
        direct=not p.forest and mode in ("Sandinsel","Zur Hauptinsel")
        x,y=target[1] if direct else WEST if p.forest else OFFSHORE
        path=sea_path(global_pos(p.pos,p.forest),global_pos((x,y),p.forest))
        if not path:
            return self.return_boat(p)
        via=[(u-OFFSET,v) if p.forest else (u,v) for u,v in path[:-1]]
        p.after_sailing=trip.payload
        if not p.forest and p.boat.shore and p.boat.home and not sandinsel.land(*p.boat.shore):
            p.boat.origin=(p.boat.shore,p.boat.home)
        p.go("Auf See",(x,y),"Anlegen" if direct else "Auf See",target,via)
        return True

    def return_boat(self,p):
        b=p.boat
        if b and b.shore:
            anchor=b.home
            if anchor:
                path=(anchor,) if b.lake else sea_path(global_pos(p.pos,p.forest),global_pos(anchor,p.forest))
                if path:
                    via=[(u-OFFSET,v) if p.forest else (u,v) for u,v in path[:-1]]
                    p.go("Zurück zum Steg",anchor,"Heim zum Steg",(b.shore,anchor),via)
                    return True
        p.go("Am Steuer")
        p.manual=True
        return False

    def recovery_by_boat(self,p,body,auto,fail):
        return self.board_for(p,"Bergen",body,auto,fail)
