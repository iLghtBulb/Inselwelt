"""Am Klippenriff kann während eines Gewitters ein fremdes Schiff stranden."""
from collections import Counter, deque
from dataclasses import dataclass
import math
import random

from boote import BOARDING, Trip, sea_path
from insel import DRINKING
from regeln import DAY, LAND_SPEED, BEWEGUNG
from riffweg import BEACH, CENTER, ROUTE, collision
from werkstatt import RECIPES
from inventar16 import inventory, limit

WRECK_CHANCE=.025
DRIFT_TIME=150
SEARCH_TIME=30
SAIL_SPEED=3.0*BEWEGUNG
SALVAGE=("Wrack","Rückfahrt")
RETURN_PATH=ROUTE[::-1]
SEA_DISTANCE=sum(math.dist(a,b) for a,b in zip(ROUTE,ROUTE[1:]))
NAMES_AT_SEA=("Sora","Enno","Runa","Ari","Juri","Nele","Inga","Mio","Elin","Jari","Alva","Timo")
# Ein gerettetes Werkzeug und das dazugehörige Handwerk reisen zusammen.
TRADES=(
    ("Schere",("Schmiede","Schere","Winterkleidung"),"Ich kann euch zeigen, wie man Schafe schert und aus zwei Wolle einen Mantel näht."),
    ("Eisenspitzhacke",("Schmiede","Spitzhacke","Eisenspitzhacke"),"Für eine Eisenpicke braucht ihr drei Eisen, ein Holz und eine Kohle an der Schmiede."),
    ("Angel",("Faden","Angel","Bogen"),"Ich zeige euch das Angeln. Eine Angel besteht aus einem Faden und einem Holz."),
    ("Eisenaxt",("Haus","Kiste","Eisenaxt"),"Ich kann Häuser bauen. Wir brauchen je 20 Holz, 30 Stein und zwei Schilf."),
    ("Eisenschwert",("Schmiede","Eisenschwert","Eisenpanzer"),"Ich kenne mich mit Rüstungen aus. Für einen Panzer brauche ich fünf Eisen und eine Kohle."),
)


@dataclass(eq=False)
class Wreck:
    cargo: Counter
    recovered_by: str = ""
    find: str = ""


def drift_position(progress):
    remaining=progress*SEA_DISTANCE
    for a,b in zip(RETURN_PATH,RETURN_PATH[1:]):
        length=math.dist(a,b)
        if remaining<length:
            return tuple(x+(y-x)*remaining/length for x,y in zip(a,b))
        remaining-=length
    return BEACH


class Sea:
    def init_sea(self,seed):
        self.sea_random=random.Random(None if seed is None else str(seed)+"-Klippenriff")
        self.wreck_until=0
        self.wreck=None
        self.drifter=None
        self.storm_checked=False
        self.ship_log=deque(maxlen=80)

    def storm_at_sea(self):
        if self.weather!="Gewitter" or self.storm_checked:
            return
        self.storm_checked=True
        if self.drifter or self.sea_random.random()>=WRECK_CHANCE:
            return
        self.wreck_until=self.time+2*DAY
        self.wreck_time=self.time
        self.drifter=self.new_sailor(CENTER)
        p=self.drifter
        p.trade=self.sea_random.choice(TRADES)
        p.bag[p.trade[0]]=1
        p.bag["Gold"]=self.sea_random.randint(1,3)
        p.bag["Eisen"]=self.sea_random.randint(2,5)
        item=self.sea_random.choice(("Eisenaxt","Eisenschwert","Eisenspitzhacke","Eisenpanzer"))
        self.wreck=Wreck(Counter({"Gold":self.sea_random.randint(2,5),
                                  "Eisen":self.sea_random.randint(3,6),item:1}))
        self.log("Am Klippenriff ist ein Schiff zerschellt. Jemand treibt zum Strand!")

    def drift_tick(self):
        p=self.drifter
        progress=min(1,(self.time-self.wreck_time)/DRIFT_TIME)
        p.pos=drift_position(progress)
        if progress<1:
            return
        self.drifter=None
        p.arrived=self.time
        p.pos=BEACH
        p.born=self.time-self.adult_age
        p.needs.eat(3)
        p.needs.drink("Bach")
        p.job="Am Strand gestrandet"
        p.wait=15
        self.people.append(p)
        limit(self,p,p.trade[0])
        item,lessons,message=p.trade
        article="ein" if item=="Eisenschwert" else "eine"
        cargo=f"{p.bag['Gold']} Gold, {p.bag['Eisen']} Eisen und {article} {item}"
        self.log(p.name+" ist am Strand angekommen.")
        self.say(p,"Mein Schiff ist am Riff zerschellt. Ich habe "+cargo+" gerettet.")
        self.say(p,message)
        # Die Anleitung wird im Chat weitergegeben. Der Bestand an Material
        # und fertigen Werkzeugen bleibt dabei unverändert.
        for q in self.people:
            if q.needs.alive:
                for recipe in lessons:
                    q.mind.recipes[recipe]=RECIPES[recipe].cost.copy()
        self.ship_log.appendleft((p.arrived,p.name,cargo,lessons))

    @property
    def salvage_available(self):
        return self.time<self.wreck_until and bool(self.wreck and self.wreck.cargo)

    def salvager(self):
        return next((p for p in self.people if p.needs.alive and
                     (p.task in SALVAGE and p.target is self.wreck or
                      p.task in BOARDING and isinstance(p.target,Trip) and p.target.mode=="Wrack"
                      and p.target.payload is self.wreck)),None)

    def salvage_plan(self,p):
        """Erst durch den Bericht am Strand erfahren die Bewohner vom Wrack."""
        if (self.drifter or p in self.council.crew or self.time-p.born<self.adult_age
                or not p.needs.water or p.needs.eaten<p.needs.required or p.cargo
                or self.date[3]=="Winter" and not p.warm or self.salvager()):
            return False
        if not self.boat_for(p):
            recipe=RECIPES["Boot"]
            if (recipe.missing(inventory(self,p)) or any(q.needs.alive and (self.has_boat(q) or q.task=="Boot")
                                             for q in self.people)):
                return False
            eta=math.dist(p.pos,BEACH)/LAND_SPEED+SEA_DISTANCE/SAIL_SPEED+SEARCH_TIME/p.pace+35
            if self.time+eta+recipe.seconds/p.pace<self.wreck_until:
                return self.command(p,"Boot",auto=True)
            return False
        return self.command(p,"Wrack",auto=True)

    def salvage_time(self,p,boat):
        """Zeit bis zurück zu Wasser und Essen. Kleine Boote haben keinen Reiseproviant."""
        shore=boat.bank()
        if not shore or not p.needs.water or p.needs.eaten<p.needs.required:
            return math.inf
        outward=sea_path(boat.pos,ROUTE[1])
        back=sea_path(ROUTE[1],boat.pos)
        if not outward or not back:
            return math.inf
        def seconds(path):
            return sum(math.ceil(math.dist(a,b)/SAIL_SPEED) for a,b in zip(path,path[1:]))
        walk=0 if p.aboard else math.dist(p.pos,shore)/LAND_SPEED+35
        find=walk+seconds((boat.pos,*outward,*ROUTE[2:]))+SEARCH_TIME/p.pace
        if self.time+find>=self.wreck_until:
            return math.inf
        drink=min((*DRINKING,*self.wells),key=lambda pt:math.dist(shore,pt))
        food=min((math.dist(drink,store) for store in self.stores),default=0)
        # Reserve für Aussteigen und Umwege. Heute ist die Tagesration bereits gedeckt.
        total=find+seconds((*RETURN_PATH[:-1],*back))+(math.dist(shore,drink)+food)/LAND_SPEED+120
        return total if total<2*DAY-self.time%DAY else math.inf

    def salvage_command(self,p,auto,fail):
        if p.cave or p.forest or p.on_rock:
            return fail("Starte die Fahrt von der Hauptinsel aus.")
        if not self.salvage_available:
            return fail("Das Wrack ist leer." if self.time<self.wreck_until else "Am Riff liegt kein Wrack.")
        other=self.salvager()
        if other:
            return fail(other.name+" ist schon unterwegs.")
        boat=None
        if auto:
            options=((self.salvage_time(p,b),b) for b in self.boats
                     if not b.large and not b.lake and self.seat_available(p,b,"Wrack"))
            duration,boat=min(options,key=lambda pair:pair[0],default=(math.inf,None))
            if not math.isfinite(duration):
                return False
        if not self.board_for(p,"Wrack",self.wreck,auto,fail,boat):
            return False
        self.say(p,"Ich fahre zum Wrack. Zwischen den Felsen ist eine schmale Durchfahrt.")
        return True

    def start_salvage(self,p,wreck):
        if wreck is not self.wreck or not self.salvage_available:
            return self.exit_boat(p,not p.manual,lambda reason:False)
        if not p.manual and not math.isfinite(self.salvage_time(p,p.boat)):
            self.log(p.name+" verschiebt die Wrackfahrt. Für den Rückweg fehlt jetzt die Zeit.")
            return self.exit_boat(p,True,lambda reason:False)
        if math.dist(p.pos,CENTER)<125:
            lane=sea_path(p.pos,CENTER)
        else:
            lane=sea_path(p.pos,ROUTE[1])
            if lane:
                lane+=ROUTE[2:]
        if not lane:
            self.log("Kein sicherer Weg zum Wrack.")
            return self.return_boat(p)
        p.go("Fährt zum Wrack",CENTER,"Wrack",wreck,lane[:-1])
        return True

    def arrive_reef(self,p,worked):
        wreck=p.target
        available=wreck is self.wreck and self.salvage_available
        if p.task=="Rückfahrt":
            shore=p.boat.shore
            if shore:
                self.land_party(p,shore)
            else:
                p.go("Am Ufer")
        elif available and not worked:
            p.job="Durchsucht das Wrack"
            p.work=SEARCH_TIME
        else:
            if available:
                wreck.find=", ".join(f"{n} {name}" for name,n in wreck.cargo.items())
                wreck.recovered_by=p.name
                # Bis zum Aussteigen bleibt die gesamte Ladung im Boot.
                p.freight.update(wreck.cargo)
                p.bag.update(wreck.cargo)
                wreck.cargo.clear()
                self.say(p,"Ich habe "+wreck.find+" aus dem Wrack geholt!")
                self.log(p.name+" birgt "+wreck.find+".")
            else:
                self.say(p,"Das Wrack ist versunken. Ich kehre um.")
            home=p.boat.home
            back=sea_path(ROUTE[1],home)
            if back:
                lane=RETURN_PATH[1:-1]+back
                p.go("Zurück zum Ufer",home,"Rückfahrt",wreck,lane[:-1])
            else:
                self.return_boat(p)

    def reef_impact(self,p,previous):
        if not collision(previous,p.pos):
            return False
        # Vor dem Felsen anhalten. Erst eine neue Fahrt kann erneut kollidieren.
        p.pos=previous
        p.needs.hurt()
        if not p.needs.alive:
            self.death(p,"Klippenriff")
        else:
            p.go("Am Klippenriff")
            self.log(p.name+" stößt gegen die Felsen und verliert ein Herz.")
        return True
