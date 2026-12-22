"""Ereignisse und Bewegung der Insel, unabhängig von Grafik und Zeitraffer."""
import math
import random
from collections import Counter, deque
from dataclasses import dataclass, field
from types import SimpleNamespace

import hoehle
import fernreise
import expedition
import versorgung
from gehege import raise_calves
import naeherei
import wildnis
import waldinsel
import wege
from klettern import CLIMBS, CLIFF, ROCK, Ledge, climbing_command, detour, finish_climb, wants_to_climb
from insel import (CAVE, DRINKING, FISHING, FORDS, HILL, LAKES, decorations, drinkable,
                   offshore, terrain, water, coast)
from regeln import DAY, DAWN, NIGHT, ESSENSLIMIT, LAND_SPEED, RIDE_SPEED, SWIM_SPEED, Needs, Stock, calendar, phase, BEWEGUNG
from reiten import FOAL_INTERVAL, HORSE_LIMIT, ON_FOOT, dismount, mount, ride_command, ride_plan
from reiten import pick_up_mount, riding_stop
from werkstatt import RECIPES, STRUCTURES, WEAPONS, Fence, House, Node
from verhalten import Mind
import insel_ki
import lagern_ki
from trampelpfade import Trails
from minenarbeit import Mining, TASKS
from ausruestung import best, held, DURABILITY, IRON
from inventar16 import (backpack, drop, equip, inventory, limit, lower_supplies, mine_cart,
                        pay, retrieve, spare_coat, transport, collect, fetch, scavenge)
from natur import Nature, VOYAGE, OFFSET
from siedlung import Settlement, ACTIONS
from kampf import Camp, damage
from charakter import Personality, personality_for
from inselrat import IslandCouncil
from fundstuecke import Body, Recoveries, BURIAL_TIME
from jahreszeiten import Seasons, COAT
from woelfe import Escape
from vermisst import Missing
from familien import Families, compatible, ready_parent, BIRTH_GAP
from schiffbruch import Sea, NAMES_AT_SEA, SAIL_SPEED, SALVAGE
from boote import Boat, Boats, BOARDING, PILOT_TASKS, LANDING_TASKS, open_water
from tierwege import FLIGHT_SECONDS, Trail, between, flight, flight_elapsed, herd_trail, join_herd, swimming
from gehege import AUTO_LENGTH, Gathering, breeding_pairs, close_fence, gather, has_shelter, lead_animal, turnout
from gehege import GateTrip, expand_pasture, free_pasture, gate_arrive, gate_command, gate_tick, hunt_stock

WEATHER = ("Sonnig", "Bewölkt", "Regen", "Gewitter")
SHARK_RISK = 0.8
COLORS = (("fox","#ff8c71"), ("sky","#72cafa"), ("sun","#ffd16a"))
NAMES = ["Nika","Sami","Jona","Lina","Mika","Kaya","Noa","Mila","Kian","Luna","Levi","Tara"]
ADULT = 18 * DAY
DESTINATIONS = [CAVE, HILL, (-300,240), (424,-270), (32,465), (-651,95), (-171,95)]
# Vier getrennte Schwimmbereiche je See. Nach der Jagd wird nur ein freier Bereich belegt.
DUCK_SITES = ((-54,0),(0,23),(54,0),(0,-50))


@dataclass
class Animal:
    species: str
    home: tuple
    offset: float
    alive: bool = True
    wool_at: float = 0
    born: float = -10*DAY
    pen: Fence | None = None
    pen_slot: int = 0
    gathering: Gathering | None = None

    hp: float = 0
    young: bool = False
    parents: tuple = field(default=(),repr=False,compare=False)
    parenting_until: float = 0
    milk_day: int = -1
    trail: Trail | None = field(default=None,repr=False,compare=False)
    joins_at: float = 0
    joins_from: float = 0
    herd_shift: float = 0
    rest_until: float = 0
    delay: float = 0
    rider: object = field(default=None,repr=False,compare=False)
    saddled: bool = False
    escape: Escape | None = field(default=None,repr=False,compare=False)
    pen_trip: GateTrip | None = field(default=None,repr=False,compare=False)

    def __post_init__(self):
        self.young=self.born>=0
        self.hp=.5 if self.young else self.adult_hp

    @property
    def adult_hp(self):
        return 3 if self.species in ("Kuh","Pferd") else 1

    def position(self, time):
        if self.rider:
            return self.rider.pos
        if self.pen_trip and not self.escape:
            return self.pen_trip.pos
        if self.pen:
            return self.pen.grazing(self.pen_slot,self.offset,time)
        if self.escape:
            return self.escape.pos
        if self.gathering:
            point=self.gathering.position(time,self.offset)
            if point is not None:
                return point
        if self.species!="Ente":
            if self.trail is None:
                return self.home
            t=self.walk_time(time)-self.herd_shift
            if t<self.joins_at and self.joins_at>self.joins_from:
                f=max(0,t-self.joins_from)/(self.joins_at-self.joins_from)
                return between(self.home,self.trail.position(self.joins_at),f)
            return self.trail.position(t)
        if self.flying(time):
            return flight(self.home,self.offset,time)
        x,y=swimming(self.home,self.offset,time)
        if self.young and self.parents:
            # Das Küken folgt einem Elternteil. Kurz vor dem Auswachsen löst es sich von ihm.
            parent=next((p for p in self.parents if p.alive),None)
            if parent:
                px,py=parent.position(time-4/BEWEGUNG)
                bond=min(.44,max(0,2-(time-self.born)/DAY))
                x,y=x+bond*(px-x),y+bond*(py-y)
        return x,y

    def flying(self,time):
        if self.species!="Ente" or self.young or time<self.parenting_until or time<3*DAY:
            return False
        west=self.home[0]<0
        if not 0<=flight_elapsed(self.home,time)<FLIGHT_SECONDS:
            return False
        cx,cy=LAKES[0 if west else 1][:2]
        slot=DUCK_SITES[int(time//DAY)%len(DUCK_SITES)]
        return (self.home[0]-cx,self.home[1]-cy)==slot

    def facing_left(self,time):
        if self.rider:
            return self.rider.facing_left
        if self.escape:
            return self.escape.left
        return self.position(time)[0]<self.position(time-.5)[0]

    def walk_time(self,time):
        # Nach einer Unterbrechung mit 10 % höherem Tempo wieder aufschließen.
        return max(time,self.rest_until)-max(0,self.delay-.1*max(0,time-self.rest_until))

    def hold(self,time,seconds):
        """Beim Scheren und Einzäunen bleibt ein eingeholtes Tier vor Ort."""
        paused_at=self.walk_time(time)
        self.rest_until=max(self.rest_until,time+seconds)
        self.delay=self.rest_until-paused_at


@dataclass(eq=False)
class Explorer:
    name: str
    sprite: str
    color: str
    pos: tuple
    role: int = 0
    born: float = -ADULT
    parents: tuple = ()
    needs: Needs = field(default_factory=Needs)
    mind: Mind = field(default_factory=Mind)
    bag: Counter = field(default_factory=Counter)
    staged: Counter = field(default_factory=Counter,repr=False)
    piles: list = field(default_factory=list,repr=False)
    freight: Counter = field(default_factory=Counter,repr=False)
    wear: Counter = field(default_factory=Counter)
    spare_wear: dict = field(default_factory=dict)
    dropped: bool = False
    forest: bool = False
    trip_wood: int = 0
    in_geyser: bool = False
    after_sailing: tuple | None = None
    planted_year: int = 0
    snacked_day: int = -1
    goal: tuple | None = None
    job: str = "Sieht sich um"
    task: str = ""
    target: object = None
    cargo: str = ""
    raw: bool = False
    manual: bool = False
    at_risk: bool = False
    facing_left: bool = False
    cave: bool = False
    boat: Boat | None = None
    distance: float = 0.0
    wait: float = 0.0
    work: float = 0.0
    waypoints: list = field(default_factory=list)
    inside: House | None = None
    urge: float = 0
    fence_m: int = 1
    depth: int = 0
    mine_steps: int = 0
    mine_goal: str = ""
    mine_target: int = 1
    last_trip: float = 0
    summit: Ledge | None = None
    missed_nights: int = 0
    night_time: float = 0
    slept: float = 0
    exposure: float = 0
    warm: bool = False
    arrived: float = 0
    trade: tuple = ()
    wolf_strike: float = 0
    carrying: Body | None = field(default=None,repr=False)
    horse: Animal | None = field(default=None,repr=False)
    ride_pickup: Animal | None = field(default=None,init=False,repr=False)
    personality: Personality = field(init=False)
    werftschur: bool = field(default=False,init=False)

    def __post_init__(self):
        self.personality=personality_for(self.name,self.parents)

    def go(self, job, goal=None, task="", target=None, via=()):
        self.ride_pickup=None
        self.werftschur=False
        self.job,self.task,self.target = job,task,target
        self.waypoints = list(via) + [goal]
        self.goal = self.waypoints.pop(0)
        self.wait = self.work = 0

    @property
    def aboard(self):
        return self.boat is not None

    @property
    def swimming(self):
        return not self.forest and not self.cave and not self.aboard and not self.on_rock and water(*self.pos)

    @property
    def on_rock(self):
        return self.summit is not None or (self.work > 0 and self.task in CLIMBS)

    @property
    def weapon(self):
        return next((name for name in WEAPONS if held(self,name)),None)

    @property
    def work_rate(self):
        return 1/(1+.25*self.missed_nights)

    @property
    def pace(self):
        # Kampf und Klettern sind Bewegungen, keine Handwerksarbeit.
        return 1.0 if self.task in ("Angreifen","Jagd",*CLIMBS) else self.work_rate

    @property
    def status(self):
        if not self.needs.alive:
            return "Ausgeschieden"
        if self.aboard and self.boat.voyage:
            return f"Fernfahrt · noch {fernreise.remaining(self):.1f} km".replace(".",",")
        if self.boat and self.boat.driver is not self:
            return "Fährt mit "+self.boat.driver.name
        if self.task=="Wartet an Bord":
            return self.job
        if self.horse and self.goal is not None and not self.work:
            return "Reitet · "+self.job
        if self.work:
            return f"{self.job} · {math.ceil(self.work/self.pace)} s"
        if self.task in SALVAGE:
            return self.job
        if self.aboard and not self.on_rock and (self.task in ("Auf See","Anlegen") or not self.cave and not self.forest and water(*self.pos)):
            return "Fährt Boot"
        if self.swimming:
            return "Schwimmt"
        if self.cave and self.goal is None:
            return f"Mine · Ebene {self.depth+1}"
        return self.job


def describe_time(time):
    """Die Spieluhr beginnt bei Sonnenaufgang um 05:00. Dann wird der Bedarf abgerechnet."""
    name, progress = phase(time)
    start, end = {"Sonnenaufgang": (5, 7), "Tag": (7, 18), "Abend": (18, 20), "Nacht": (20, 29)}[name]
    minute = int((start + progress * (end - start)) * 60) % 1440
    return f"{minute // 60:02d}:{minute % 60:02d}"


class World(Mining, Nature, Settlement, Camp, IslandCouncil, Recoveries, Seasons, Missing, Families, Sea, Boats):
    adult_age=ADULT

    def __init__(self, seed=None):
        self.ki = None
        self.random = random.Random(seed)
        self.time = float(DAWN)
        self.weather = WEATHER[0]
        self.weather_until = self.time+365
        self.thunder_at = math.inf
        self.thunder_count = 0
        self.shark_attack = None
        self.chest = Stock()
        self.ground,self.unowned = [],[]
        self.chest_pos = self.fire_pos = None
        self.fire = False
        self.houses,self.fences = [],[]
        self.people = [Explorer(name,*COLORS[i],pos,i) for i,(name,pos) in enumerate(
            [("Mira",(-218,75)),("Finn",(98,-186)),("Lio",(32,223))])]
        self.animals = []
        self.fjord_animals = []
        for kind,count in (("Kuh",7),("Schaf",4)):
            for i in range(count):
                trail=herd_trail(kind,i)
                self.animals.append(Animal(kind,trail.position(self.time),i*2.71,trail=trail))
        for x,y,*_ in LAKES:
            for i,(dx,dy) in enumerate(DUCK_SITES[:3]):
                self.animals.append(Animal("Ente",(x+dx,y+dy),2*i))
        self.horse_random=random.Random(None if seed is None else str(seed)+"-Pferde")
        self.next_foal=FOAL_INTERVAL
        for i in range(self.horse_random.randint(2,3)):
            trail=herd_trail("Pferd",i)
            self.animals.append(Animal("Pferd",trail.position(self.time),i*2.71,trail=trail))
        self.events = deque(maxlen=80)
        self.nodes = []
        self.decor = []
        self.paths = [None,None]
        self.trails = Trails()
        self.revision = 0
        for x,y,name,f in decorations():
            if name.startswith("tree") or name=="rock":
                self.nodes.append(Node((x,y),name,f))
            elif name=="bush" and not water(x,y):
                self.nodes.append(Node((x,y),"berries",max(.79,f)))
            else:
                self.decor.append((x,y,name,f))
        # Einige kleine, lose Geröllhaufen für die allererste Picke.
        for n in self.nodes:
            if n.kind=="Stein" and (n.pos in [(-260,151),(160,-207),(7,276),(8,73)] or n.factor<.60):
                n.loose=True
                n.factor=.53
        self.werft=expedition.Werft()
        self.init_nature()
        self.init_settlement()
        wildnis.init(self)
        self.init_camp()
        self.init_recoveries()
        self.init_council()
        self.init_seasons()
        self.init_search()
        self.init_families()
        self.init_sea(seed)
        self.boats=[]
        self.init_mine(seed if seed is not None else random.randrange(2**30))
        self.log("Am Anfang fehlen Werkzeuge und Vorräte.")
        self.log("Alle drei spüren Hunger und Durst.")

    @property
    def date(self):
        return calendar(int(self.time//DAY))

    @property
    def over(self):
        return self.drifter is None and not any(p.needs.alive for p in self.people)

    @property
    def homes(self):
        return [h for h in self.houses if h.ready(self.time)]

    @property
    def stores(self):
        return ([self.chest_pos] if self.chest_pos else []) + [h.pos for h in self.homes]

    def count(self, species):
        return sum(a.alive and a.species==species for a in self.animals)

    def log(self,message):
        self.events.appendleft((describe_time(self.time),message))

    def take_stone(self,p,node):
        pick=best(p,"Spitzhacke")
        if node.depleted or not pick:
            return
        if not node.remaining:
            node.remaining=self.random.randint(6,10)
        node.remaining-=1
        node.depleted=not node.remaining
        self.collect(p,"Stein",1)
        self.wear_out(p,pick)

    def new_sailor(self,pos):
        i=sum(bool(q.arrived) for q in self.people)
        serial,idx=divmod(i,len(NAMES_AT_SEA))
        name=NAMES_AT_SEA[idx]+(str(serial+1) if serial else "")
        return Explorer(name,*COLORS[i%3],pos,i%3)

    def change_weather(self,weather=None):
        if weather is None:
            pool = ["Sonnig"]*4+["Bewölkt"]*3+["Regen"]*2+["Gewitter"]
            weather = self.random.choice([w for w in pool if w!=self.weather])
        if self.date[3]=="Winter" and weather in ("Regen","Gewitter","Bewölkt"):
            weather="Schnee"
        if weather!="Gewitter":
            self.storm_checked=False
        self.weather = weather
        self.weather_until = self.time+self.random.uniform(270,580)
        self.thunder_at = self.time+1 if weather=="Gewitter" else math.inf
        self.log("Wetterwechsel · "+weather)

    def learn(self,p,name):
        self.share(p,name)
        if name in RECIPES:
            p.mind.recipes[name] = RECIPES[name].cost.copy()
        p.mind.learned.add(name)

    def decide(self,p):
        if p.manual or not p.needs.alive:
            return
        if wildnis.visitor(p):
            wildnis.decide(self,p)
            return
        if p.aboard:
            if p.boat.large and p in self.werft.crew:
                return
            if p.boat.driver is p and p.goal is None and not p.work and not p.boat.pending:
                self.return_boat(p)
            return
        if p.carrying and self.resume_carrying(p):
            return
        if self.on_sand(p):
            self.sand_home(p)
            return
        if p.summit:
            self.command(p,"Hinunterklettern",auto=True)
            return
        scavenge(self,p)
        if held(p,"Futter") and p.needs.eaten<p.needs.required:
            self.command(p,"Essen",auto=True)
            return
        if (not held(p,"Rucksack") and (p.staged or self.unowned or p.bag["Sattel"] or p.horse)
                and inventory(self,p)["Leder"]>=3):
            backpack(self,p)
        if self.council.stage=="Angriff" and p in self.council.crew:
            self.council_action(p)
            return
        if self.unclaimed and self.search_nearby(p):
            return
        if self.bodies and self.burial_plan(p):
            return
        if self.searches and self.search_trip(p):
            return
        if p.cave:
            self.mine_decision(p)
            return
        if self.council.crew and self.council_action(p):
            return
        if p.forest:
            if wants_to_climb(self,p) and self.command(p,"Hochklettern",auto=True):
                return
            self.forest_decision(p)
            return
        if self.salvage_available and self.salvage_plan(p):
            return
        alive = [q for q in self.people if q.needs.alive]
        if self.houses and self.home_for(p) is None:
            self.assign_homes()
        mouths=self.mouths_for(p)
        s = SimpleNamespace(
            boat=self.boat_for(p,mode="Waldinsel") is not None,
            boat_planned=p in self.council.crew or self.boat_expected(),
            hungry=p.needs.eaten<p.needs.required, thirsty=not p.needs.water,
            carrying=bool(p.cargo), storage=bool(self.stores), flame=self.fire_pos is not None,
            fire=self.fire, food=bool(self.chest.food),
            low=self.chest.food<(7*mouths+6 if self.houses else 4*mouths),
            bag=inventory(self,p), cattle=hunt_stock(self,"Kuh"), sheep=hunt_stock(self,"Schaf"),
            ducks=self.count("Ente"), role=p.role, weapon=p.weapon, child=self.time-p.born<ADULT,
            procuring=any((q.cargo and (not q.manual or q.task=="Lager")) or q.task in ("Jagd","Angeln") for q in alive if q!=p),
            night=phase(self.time)[0]=="Nacht", housing=self.home_for(p) is not None,
            rain=self.weather in ("Regen","Gewitter","Schnee"), paddock=has_shelter(self),
            my_house=not self.plan_housing(p), space=True)
        if s.hungry and s.flame and not s.food and not s.thirsty:
            self.ask_food(p,alive)
            s.procuring=s.procuring or any(q.task=="Jagd" for q in alive if q!=p)
        if self.ki and self.ki.act(self,p,s):
            return
        action = p.mind.choose(s)
        if versorgung.supply(self,p,s,alive):
            return
        if self.help_build(p,s):
            return
        if action=="Probieren":
            action = self.experiment(p,s)
        action=self.initiative(p,action,s)
        if (self.hausvorrat and not s.my_house and not s.child and not s.night
                and not s.hungry and not s.thirsty and not s.carrying and s.flame
                and action in ("Holz","Stein","Schilf","Haus","Erkunden","Ausruhen")):
            action=next(iter(self.housing_cost()-s.bag),"Haus")
        if expand_pasture(self,p,s,action):
            return
        if versorgung.cultivate(self,p,s,action):
            return
        if self.werft.aktiv and expedition.plan(self,p,s,action):
            return
        action=self.stone_plan(p,s,action)
        if action=="Stein" and not best(p,"Spitzhacke") and s.flame:
            if retrieve(self,p,"Eisenspitzhacke") or retrieve(self,p,"Spitzhacke"):
                return
            if s.bag["Stein"]>=2:
                action="Spitzhacke" if s.bag["Holz"] else "Holz"
        if action in DURABILITY and retrieve(self,p,action):
            return
        if not self.command(p,action,auto=True):
            p.go("Überlegt")
            p.wait = 10

    def initiative(self,p,action,s):
        """Für den nächsten Versuch benötigtes Werkzeug bauen oder Material besorgen."""
        def prepare(recipe):
            missing=RECIPES[recipe].missing(s.bag)
            if not missing:
                return recipe
            key=next(iter(missing))
            return "Kohle holen" if key=="Kohle" else key

        if s.thirsty or s.child or s.carrying or p.cave:
            return action
        if held(p,"Sattel") and not s.hungry and not s.night and ride_plan(self,p)=="Aufsteigen":
            return "Aufsteigen"
        if s.night and p.missed_nights and not s.hungry:
            return "Wohnen" if s.housing else "Schlafen"
        if not s.hungry and s.food and not s.night and not s.low and s.flame:
            if p.role==1 and not self.forge and not any(q.task=="Schmiede" for q in self.people):
                if s.bag["Eisen"]:
                    plan=prepare("Schmiede")
                    if plan=="Kohle holen" and not best(p,"Spitzhacke"):
                        return prepare("Spitzhacke")
                    return plan
                if self.time-p.last_trip>3*DAY:
                    return "Erkunden" if best(p,"Spitzhacke") else prepare("Spitzhacke")
            clothes=self.clothing_plan(p)
            if clothes and (action not in ("Wolle","Probieren") or self.date[3] in ("Herbst","Winter")):
                return clothes
        # Die Feuerstelle benötigt kein Holz. Mit fertiger Picke direkt zur Kohle.
        if s.storage and not s.flame and best(p,"Spitzhacke"):
            if not s.bag["Kohle"]:
                return "Kohle holen"
            return "Stein" if s.bag["Stein"]<3 else "Feuer"
        if s.hungry and p.snacked_day!=int(self.time//DAY) and not s.night and (
                not s.food or self.time>=DAY and not p.mind.knows("Beeren")):
            p.snacked_day=int(self.time//DAY)
            radius=160 if self.time>=DAY else 90
            if any(n.kind=="Beeren" and not n.depleted and math.dist(n.pos,p.pos)<radius
                   and not any(q.target is n for q in self.people) for n in self.nodes):
                return "Beeren"
        if action in ("Kohle holen","Stein holen") and not best(p,"Spitzhacke"):
            return prepare("Spitzhacke")
        if action=="Holz" and s.boat and not any(
                n.kind=="Holz" and not n.depleted for n in self.nodes):
            return "Waldinsel"
        if not s.hungry and not s.night and s.food and s.flame and not s.low:
            if any(s.bag[k] for k in ("Weizensamen","Weizen","Mehl","Maissamen","Mais")) or any(
                    f.ripe<=self.time for f in self.fields) or any(not h.roof for h in self.houses):
                plan=self.settlement_plan(p, farming=True)
                if plan:
                    return plan
        if not s.hungry and not s.night and s.food and action in ("Erkunden","Schutz","Ausruhen"):
            if self.date[3]=="Winter" and self.igloos and self.weather=="Schnee" and action=="Schutz":
                return "Schutz"
            if s.boat and not p.mind.knows("Waldinsel") and self.time%DAY<680:
                return "Waldinsel"
            if self.date[3]=="Winter" and not self.igloos and not best(p,"Schaufel"):
                return prepare("Schaufel")
            plan=self.settlement_plan(p)
            if plan:
                return plan
            if s.bag["Samen"] and p.planted_year!=self.date[0] and self.can_plant(p):
                return "Pflanzen"
            if s.bag["Eisen"]:
                if not self.forge and not any(q.task=="Schmiede" for q in self.people):
                    action=prepare("Schmiede")
                    if action=="Kohle holen" and not best(p,"Spitzhacke"):
                        return prepare("Spitzhacke")
                    return action
                if self.forge:
                    for tool in ("Eisenspitzhacke","Eisenpanzer","Eisenschwert","Eisenaxt","Eisenspeer","Eisenhacke"):
                        if not p.bag[tool] and not RECIPES[tool].missing(s.bag):
                            return tool
            if p.role==1 and self.time-p.last_trip>3*DAY and not best(p,"Spitzhacke"):
                return prepare("Spitzhacke")
            if not s.low and not s.rain:
                riding=ride_plan(self,p)
                if riding:
                    return riding
        return action

    def experiment(self,p,s):
        """Die Umwelt löst Materialversuche auf. Die Figur erfährt nur das Ergebnis."""
        if not s.storage and not any(q.task=="Kiste" for q in self.people):
            goal = "Kiste"
        elif not s.flame and not any(q is not p and q.needs.alive and not q.manual and
                                     (q.task=="Feuer" or q.bag["Kohle"] or q.task=="Kohle holen"
                                      or q.cave and q.mine_goal=="Kohle") for q in self.people):
            goal = "Feuer"
        elif not s.weapon:
            # Wer häufig Werkzeuge wechselt, hält den Schwertplatz zur Jagd frei.
            goal = "Steinschwert" if s.flame else ("Axt","Hacke","Speer")[p.role]
        elif not s.flame:
            if not s.procuring and not s.carrying and s.cattle:
                return "Kuh"
            return "Ausruhen"
        elif not s.bag["Angel"] and (s.bag["Faden"] or s.bag["Wolle"]):
            goal = "Angel" if s.bag["Faden"] else "Faden"
        elif p.role==2 and not s.paddock and s.sheep:
            goal = "Zaun"
        elif not s.my_house and s.space:
            goal = "Haus"
        elif p.role==1 and not s.bag["Bogen"] and (s.bag["Schere"] or s.bag["Faden"]):
            goal = "Faden" if not s.bag["Faden"] else ("Werkholz" if not s.bag["Werkholz"] else "Bogen")
        elif p.role==2 and not s.boat_planned:
            goal = "Boot"
        else:
            return "Ausruhen"
        cost=Counter(RECIPES[goal].cost)
        if goal=="Zaun":
            cost["Holz"]*=AUTO_LENGTH
        missing=cost-s.bag
        if missing:
            material=next(iter(missing))
            if not p.mind.knows("Mehr "+material):
                self.learn(p,"Mehr "+material)
                self.log(p.name+" probiert es mit mehr "+material+".")
            return "Kohle holen" if material=="Kohle" else material
        return goal

    def nearest(self,p,points):
        return min(points,key=lambda pt: math.dist(p.pos,pt))

    def drinking_path(self,start):
        """Trockener Zugang zum Bach, auch hinter einer Bucht eines Sees."""
        def dry(a,b):
            steps=max(2,math.ceil(math.dist(a,b)))
            return not any(water(a[0]+(b[0]-a[0])*i/steps,
                                 a[1]+(b[1]-a[1])*i/steps) for i in range(1,steps+1))

        def bank(a):
            choices=sorted(DRINKING,key=lambda t:math.dist(t,a))
            return next((t for t in choices if wege.free_position(self,t) and dry(a,t)),None)

        # Neue Häuser, Bäume und Gräber können frühere Trinkstellen versperren.
        # Ein Ausweichpunkt vor der Wand ist oft zu weit vom Wasser entfernt.
        closest=next((t for t in sorted(DRINKING,key=lambda t:math.dist(t,start))
                      if wege.free_position(self,t)),DRINKING[0])
        if water(*start):
            return [closest]
        direct=bank(start)
        if direct:
            return [direct]
        # Wenn ein See alle direkten Wege versperrt, über trockene Punkte am Rand gehen.
        markers=[]
        for x,y,rx,ry,r in LAKES:
            for i in range(32):
                u=rx*1.25*math.cos(i*math.tau/32)
                v=ry*1.25*math.sin(i*math.tau/32)
                pt=(x+u*math.cos(r)-v*math.sin(r),y+u*math.sin(r)+v*math.cos(r))
                if not water(*pt):
                    markers.append(pt)
        queue=deque([[start]])
        while queue:
            path=queue.popleft()
            a=path[-1]
            for pt in sorted(markers,key=lambda t:math.dist(t,a)+math.dist(t,closest)):
                if math.dist(a,pt)>750 or not dry(a,pt):
                    continue
                dest=bank(pt)
                if dest:
                    return path[1:]+[pt,dest]
                queue.append(path+[pt])
                markers.remove(pt)
        return [closest]

    def go_land(self,p,job,goal,task,target=None):
        # Eine Furt erlaubt den Weg zum gegenüberliegenden Ufer zu Fuß.
        from insel import brook
        a,b = p.pos, goal
        via = []
        if min(a[1],b[1])>=-344 and (a[0]-brook(a[1]))*(b[0]-brook(b[1]))<0:
            fx,fy = min(FORDS,key=lambda f:math.dist(a,f)+math.dist(f,b))
            if task in ("Treffpunkt","Zur Küste","Boot") and b[0]>800:
                # Ohne Boot im Gepäck wäre der direkte Weg quer durch den Ostsee langsam.
                fx,fy=FORDS[0]
            d = 49 if a[0]>brook(a[1]) else -49
            via = [(fx+d,fy),(fx-d,fy)]
        if task in ("Treffpunkt","Zur Küste","Boot") and b[0]>800:
            x,y=via[-1] if via else a
            if x<420 and any(terrain(x+(b[0]-x)*t/16,y+(b[1]-y)*t/16)=="See" for t in range(1,16)):
                via.extend([(265,-55),(736,-55)])
        if not p.manual and not p.aboard and not via and max(math.hypot(*a),math.hypot(*b))>780:
            # Bei einer Bucht nicht quer durch das Haigebiet abkürzen.
            if any(terrain(a[0]+(b[0]-a[0])*i/20,a[1]+(b[1]-a[1])*i/20)=="Meer"
                   for i in range(1,20)):
                via=[((a[0]+b[0])*.34,(a[1]+b[1])*.34)]
        p.go(job,goal,task,target,via)
        if self.ki:
            self.ki.begin(self,p,task,target)

    def leave(self,p):
        if p.inside:
            p.inside.opened=True
            p.inside.inside.discard(p.name)
            p.inside=None

    def nearest_house(self,p):
        if p.inside:
            return p.inside
        if self.homes:
            return min(self.homes,key=lambda h:(len(h.inside)>=2, math.dist(p.pos,h.pos)))

    def location(self,p,action):
        if action=="Feuer" and self.oven:
            return self._bauplatz(p,"Feuer",self.fire_pos)
        if action=="Feuer" and self.chest_pos:
            x,y = self.chest_pos
            for dx,dy in [(50,-15),(-50,-15),(0,50),(0,-50)]:
                if not water(x+dx,y+dy):
                    return (x+dx,y+dy)
        if action=="Haus" and self.ki:
            return self.beschlossen(p)
        if action=="Haus" and not p.manual:
            x,y = self.stores[0] if self.stores else p.pos
            for r in (148,240,340,*range(450,1650,110)):
                count=max(10,int(math.tau*r/116))
                for i in range(count):
                    angle=2.51+i*math.tau/count
                    pt=(x+r*math.cos(angle),y+r*math.sin(angle))
                    if self.baugrund(pt):
                        return pt
            return None
        return p.pos

    def command(self,p,action,point=None,auto=False):
        if not p.needs.alive:
            return False

        def fail(reason):
            if not auto:
                self.log(reason)
            return False

        if action=="Überfahrt":
            return fernreise.start(self,p)
        if p.task=="Zum Ostkap":
            return fail("Die Reisenden sind schon auf dem Weg zum Boot.")
        if p.boat and p.boat.voyage:
            return fail("Erst die Fernfahrt beenden.")
        if p.boat and p.boat.large and action not in ("Aussteigen","Auto"):
            return fail("Das große Schiff fährt zwischen der Werft und Fjordland.")
        if p.boat and p.boat.driver is not p:
            if action=="Auto":
                p.manual=False
                return True
            if action=="Aussteigen":
                return self.exit_boat(p,auto,fail)
            return fail(p.boat.driver.name+" sitzt am Steuer.")
        if p.boat and (p.boat.pending or self.boarding(p.boat)):
            if action=="Auto":
                p.manual=False
                return True
            return fail("Warte, bis alle an Bord sind.")
        if p.carrying:
            if action=="Auto" and p.task in ("Begraben","Friedhof"):
                p.manual=False
                return True
            if p.task=="Ans Ufer":
                if action=="Auto":
                    p.manual=False
                    return True
                return fail("Erst die Leiche ans Ufer bringen.")
            if action!="Auto":
                return self.carry_command(p,action,point,auto,fail)
        if p.task in PILOT_TASKS or p.task in (*SALVAGE,*BOARDING,*LANDING_TASKS) and action!="Ziel":
            if action=="Auto":
                p.manual=False
                return True
            return fail("Erst die Überfahrt beenden.")
        if action=="Rucksack":
            return backpack(self,p)
        if action=="Essen" and held(p,"Futter"):
            if not p.needs.eat(1):
                return fail("Tageslimit erreicht.")
            p.bag["Futter"]-=1
            self.learn(p,"Nahrung")
            self.log(p.name+" isst einen mitgebrachten Barren.")
            return True
        if action=="Gegenstand ablegen":
            return drop(self,p,point)
        if action=="Aufheben":
            return fetch(self,p,point,auto,fail)
        local=wildnis.command(self,p,action,point,auto,fail)
        if local is not None:
            return local
        needed={"Angeln":"Angel","Wolle":"Schere","Aufsteigen":"Sattel","Begraben":"Schaufel","Pflanzen":"Hacke",
                "Stein":"Spitzhacke","Kohle holen":"Spitzhacke","Stein holen":"Spitzhacke","Eisen holen":"Spitzhacke",
                "Wand":"Spitzhacke","Schacht":"Spitzhacke","Fund":"Spitzhacke"}.get(action)
        if needed:
            equip(self,p,needed)
        request=self.sand_route(p,action,point,auto,fail)
        if request is not None:
            return request
        if action=="Auto":
            p.manual=False
            p.after_sailing=None
            if p.boat:
                return self.return_boat(p)
            if p.task in CLIMBS:
                return True
            p.go("Überlegt")
            self.decide(p)
            return True
        if action=="Aussteigen":
            return self.exit_boat(p,auto,fail)
        if action in ("Aufsteigen","Absteigen"):
            return ride_command(self,p,action,point,auto,fail)
        if action in ("Einsteigen","Boot nutzen"):
            return self.board_for(p,"Steuer",None,auto,fail,point)
        if action=="Boot":
            return self.build_boat(p,auto,fail)
        if p.boat and action not in ("Wrack","Waldinsel","Heimfahrt","Durchsuchen","Begraben","Ziel"):
            return fail("Steige zuerst am Ufer aus.")
        if p.boat and action=="Ziel" and point:
            if not p.forest and waldinsel.land(point[0]-OFFSET,point[1]):
                return self.forest_action(p,"Waldinsel",(point[0]-OFFSET,point[1]),auto,fail)
            p.go("Am Steuer",point,"Ziel")
            p.manual=not auto
            return True
        if action in ("Schlafen","Anziehen","Ausziehen"):
            return self.rest_command(p,action,auto,fail)
        if action in CLIMBS or p.summit:
            return climbing_command(self,p,action,point,auto,fail)
        if action=="Wrack":
            return self.salvage_command(p,auto,fail)
        if action in naeherei.TASKS:
            return naeherei.command(self,p,action,auto,fail)
        if action in ("Werft beliefern","Großschiff","Segelgarn"):
            return expedition.command(self,p,action,auto,fail)
        if action=="Wolf":
            return self.wolf_command(p,point,auto,fail)
        if action in ("Gatter","Lockfutter"):
            return gate_command(self,p,action,point,auto,fail)
        if action=="Zaun" and point is not None:
            if p.cave or p.forest or not isinstance(point,Fence) or not free_pasture(self,point):
                return fail("Wähle eine freie Fläche auf der Hauptinsel.")
        if action=="Ziel" and point and not p.cave and (CLIFF if p.forest else ROCK).contains(point):
            return fail("Dort geht es nur mit Hochklettern weiter.")
        if action=="Erkunden" and auto and not p.cave and wants_to_climb(self,p):
            return climbing_command(self,p,"Hochklettern",None,True,fail)
        if action=="Durchsuchen":
            return self.search_command(p,point,auto,fail)
        if action in ("Tragen","Ablegen","Friedhof","Begraben"):
            return self.carry_command(p,action,point,auto,fail)
        if action=="Ziel" and not p.cave and not p.forest and point:
            local=(point[0]-OFFSET,point[1])
            if waldinsel.land(*local):
                return self.forest_action(p,"Waldinsel",local,auto,fail)
        if (p.forest and action!="Schaufel") or not p.cave and action in ("Waldinsel","Pflanzen","Heimfahrt"):
            return self.forest_action(p,action,point,auto,fail)
        if action=="Aufstellen":
            if not self.place_torch(p):
                return fail("Fackel fehlt oder Platz ungeeignet.")
            return True
        if p.cave and action not in ("Fackel","Schaufel"):
            if self.mine_command(p,action,point,auto,fail):
                p.manual=not auto
                return True
            return False
        if action in ACTIONS:
            return self.settlement_command(p,action,auto,fail)
        if action in ("Angreifen","Saatgut"):
            return fail("Dafür mit dem Boot zur Waldinsel fahren.")
        if action=="Tür" and p.inside:
            p.inside.opened=not p.inside.opened
            self.log("Tür "+("offen" if p.inside.opened else "geschlossen"))
            return True
        if action=="Feuer an" and not self.fire_pos:
            return fail("Noch keine Feuerstelle gebaut.")
        if action in ("Kuh","Pferd","Schaf","Ente") and not p.weapon:
            if not p.mind.knows("Waffe nötig") or not auto:
                self.log(p.name+" braucht eine Waffe für die Jagd.")
            self.learn(p,"Waffe nötig")
            return False
        if action=="Angeln" and not held(p,"Angel"):
            self.learn(p,"Angel nötig")
            return fail("Zum Angeln fehlt die Angel.")
        if action=="Ziel" and point is None:
            return False
        if action=="Ziel":
            if water(*point):
                p.go("Unterwegs",point,action)
            else:
                self.go_land(p,"Unterwegs",point,action)
        elif action in ("Trinken","Wasser prüfen"):
            if p.needs.water:
                return fail(p.name+" hat keinen Durst.")
            path=self.drinking_path(p.pos)
            if self.wells:
                well=self.nearest(p,self.wells)
                if math.dist(p.pos,well)<math.dist(p.pos,path[-1]):
                    path=[well]
            p.go("Sucht Wasser" if action=="Wasser prüfen" else "Zum Ufer",path[-1],"Trinken",via=path[:-1])
        elif action=="Essen":
            if not self.stores or not self.chest.food:
                return fail("Kein Essen eingelagert.")
            if p.needs.eaten>=ESSENSLIMIT:
                return fail("Tageslimit erreicht.")
            self.go_land(p,"Holt Essen",self.nearest(p,self.stores),action)
        elif action in ("Holz","Stein","Beeren"):
            if action=="Beeren" and p.needs.eaten>=ESSENSLIMIT:
                return fail("Tageslimit erreicht.")
            nodes=[n for n in self.nodes if not n.cave and n.kind==action and not n.depleted
                   and not any(q is not p and q.target is n for q in self.people)]
            if action=="Stein":
                loose=[n for n in nodes if n.loose]
                if not best(p,"Spitzhacke"):
                    nodes=loose
                    if not nodes:
                        if auto and self.stores:
                            if self.recover_stone(p):
                                return True
                            # Andere Bewohner können beim Bau der ersten Picke aushelfen.
                            for q in self.people:
                                if (q is not p and q.needs.alive and not q.manual and not q.cave
                                        and not q.forest and not q.aboard and not wildnis.visitor(q)
                                        and q.bag["Stein"]>=4 and inventory(self,q)["Stein"]>=4
                                        and not any(r.task=="Tauschen" and r.target is q for r in self.people)):
                                    self.say(p,"Für meine erste Picke fehlen mir Steine.")
                                    self.say(q,"Komm zu mir, ich habe zwei übrig.")
                                    self.leave(p)
                                    self.go_land(p,"Holt Steine",q.pos,"Tauschen",q)
                                    return True
                        return fail("Kein loses Geröll mehr. Baue eine Spitzhacke.")
                else:
                    nodes=[n for n in nodes if not n.loose] or loose
            if not nodes:
                if auto and action=="Stein" and best(p,"Spitzhacke"):
                    return self.command(p,"Stein holen",auto=True)
                return fail("Kein freier Rohstoff mehr an Land.")
            node=min(nodes,key=lambda n:math.dist(n.pos,p.pos))
            self.go_land(p,"Sammelt "+action,node.pos,action,node)
        elif action=="Melken":
            cows=versorgung.dairy(self,p)
            if p.cargo or not self.stores or not cows:
                return fail("Zum Melken brauchst du freie Hände, ein Lager und eine erwachsene Kuh im Gehege.")
            a=min(cows,key=lambda a:math.dist(a.pen.gate,p.pos))
            self.go_land(p,"Melkt eine Kuh",a.pen.gate,"Melken",a)
        elif action in ("Kuh","Pferd","Schaf","Ente","Wolle"):
            if action=="Wolle" and not held(p,"Schere"):
                return fail("Zum Scheren fehlt die Schere aus der Schmiede.")
            if p.cargo:
                return fail("Erst Beute ins Lager bringen.")
            species="Schaf" if action=="Wolle" else action
            candidates=[a for a in self.animals if a.species==species and a.alive and not a.rider and not a.flying(self.time)
                        and (species!="Pferd" or (point is None or point is a) and not (auto and a.saddled))
                        and (action!="Wolle" or a.wool_at<=self.time)
                        and not any(q is not p and q.target is a for q in self.people)]
            if auto and action!="Wolle":
                # Die Jäger lassen je zwei erwachsene Tiere für Nachwuchs zurück.
                # Auch ein von einer anderen Figur verfolgtes Tier zählt als vergeben.
                free=[a for a in candidates if not a.young]
                if species=="Ente":
                    candidates=[a for a in candidates if a.young or
                                sum(math.dist(a.home,b.home)<150 for b in free)>2]
                elif len(free)<=2:
                    candidates=[a for a in candidates if a.young]
                elif species in ("Schaf","Kuh"):
                    # Jedes geschlossene Gehege braucht sein eigenes Zuchtpaar.
                    candidates=[a for a in candidates if a.young or not a.pen or not a.pen.closed
                                or sum(b.pen is a.pen for b in free)>2]
            if not candidates:
                return fail("Kein passendes Tier frei.")
            a=min(candidates,key=lambda a:math.dist(a.position(self.time),p.pos))
            if species=="Ente":
                self.learn(p,"Ente")
            self.go_land(p,"Holt Wolle" if action=="Wolle" else "Jagt "+species,
                         a.position(self.time),"Wolle" if action=="Wolle" else "Jagd",a)
        elif action=="Angeln":
            if p.cargo:
                return fail("Erst Beute ins Lager bringen.")
            spots=[FISHING]
            for i in range(24):
                t=i*math.tau/24
                pt=((coast(t)-6)*math.cos(t),(coast(t)-6)*math.sin(t))
                if not water(*pt):
                    spots.append(pt)
            self.go_land(p,"Am Meer angeln",self.nearest(p,spots),action)
        elif action=="Kleider abgeben" and self.stores and spare_coat(self,p):
            self.go_land(p,"Bringt Winterkleidung",self.nearest(p,self.stores),action)
        elif action in ("Lager","Zum Vorrat"):
            if not self.stores:
                return fail("Erst Kiste oder Haus bauen.")
            cooked=bool(p.cargo) and p.cargo!="Milch" and (not p.raw or p.cargo=="Fisch")
            food_only=action=="Lager" and held(p,"Futter") and (not p.cargo or cooked and not self.fire_pos)
            if cooked and not self.fire_pos and not food_only:
                return fail("Es fehlt eine Feuerstelle.")
            dest=self.fire_pos if cooked and not food_only else self.nearest(p,self.stores)
            self.go_land(p,"Zum Lager",dest,action,"Futter" if food_only else None)
        elif action in ("Höhle","Kohle holen","Stein holen","Eisen holen"):
            self.go_land(p,"Zur Mine",CAVE,action)
        elif action=="Erkunden" and auto and p.needs.water and p.role==1 and self.time-p.last_trip>3*DAY:
            stock=inventory(self,p)
            if not (stock["Holz"] or stock["Fackel"]) and self.command(p,"Holz",auto=True):
                return True
            self.go_land(p,"Zur Mine",CAVE,"Expedition")
        elif action=="Feuer an":
            self.go_land(p,"Zum Feuer",self.fire_pos,action)
        elif action in ("Wohnen","Tür"):
            self.assign_homes()
            if action=="Tür":
                h=self.nearest_house(p)
            else:
                h=self.meetings.get(p) or self.home_for(p)
                if h is None and self.homes:
                    return fail("Alle Wohnplätze sind belegt. Ein weiteres Haus bauen.")
            if not h:
                return fail("Noch kein Haus fertig.")
            self.go_land(p,"Zum Haus",h.pos,action,h)
        elif action in RECIPES:
            recipe=RECIPES[action]
            if action=="Schmiede" and self.forge:
                return fail("Die Schmiede steht schon.")
            if action in IRON and not self.forge:
                return fail("Zuerst eine Schmiede bauen.")
            plan=point if action=="Zaun" else None
            length = plan.length if plan else AUTO_LENGTH if auto else p.fence_m
            cost=self.housing_cost() if action=="Haus" and auto else Counter(recipe.cost)
            if action=="Zaun":
                cost["Holz"]=2*length
            missing=cost-inventory(self,p,plan.pos if plan else None)
            if missing:
                return fail("Fehlt · "+", ".join(f"{n} {k}" for k,n in missing.items()))
            if action=="Feuer" and self.fire_pos and (not self.oven or self.cookfire) or action=="Kiste" and self.chest_pos:
                return fail("Schon vorhanden.")
            if action in STRUCTURES and water(*p.pos):
                return fail("Zum Bauen an Land gehen.")
            pos=self.location(p,action) if auto or action=="Feuer" else p.pos
            if pos is None:
                return fail("Kein freier Bauplatz.")
            if action in IRON:
                pos=self.forge
            elif action=="Schmiede" and auto and self.stores:
                x,y=self.stores[0]
                for dx,dy in [(90,-70),(-115,-64),(-40,95),(112,20)]:
                    candidate=x+dx,y+dy
                    if not water(*candidate) and all(math.dist(candidate,h.pos)>80 for h in self.houses):
                        pos=candidate
                        break
            if action in wege.PLOTS:
                pos=wege.building_site(self,pos,action,auto and not (self.ki and action=="Haus"))
                if pos is None:
                    return fail("Hier fehlt freier Baugrund. Halte Wege und Stege frei.")
            pen=None
            if plan:
                pen=plan
                pos=plan.pos
            elif action=="Zaun" and length>=4 and length%4==0:
                pen=lead_animal(self,p,auto)
                if auto and not pen:
                    return False
                if pen:
                    pos=pen.position(self.time)
            if p.cave or p.forest:
                p.go("Macht "+action,p.pos,action,(cost,pen,length))
            else:
                self.go_land(p,"Baut "+action if action in STRUCTURES else "Macht "+action,
                             pos,action,(cost,pen,length))
        elif action in ("Ausruhen","Schutz","Erkunden"):
            if action=="Schutz" and self.igloos:
                action="Ausruhen"
                self.go_land(p,"Zum Iglu",self.nearest(p,self.igloos),action)
                self.leave(p)
                p.manual=not auto
                return True
            dest = self.random.choice(DESTINATIONS) if action=="Erkunden" else (CAVE if action=="Schutz" else p.pos)
            if auto and terrain(*dest)=="Wald" and self.time%DAY+math.dist(p.pos,dest)/LAND_SPEED+150>DAY-NIGHT:
                dest=HILL
            self.go_land(p,"Erkundet" if action=="Erkunden" else "Rastet",dest,action)
        else:
            return False
        if action!="Wohnen" or p.inside is not p.target:
            self.leave(p)
        p.manual=not auto
        return True

    def craft(self,p,task,target):
        cost,pen,length=target
        if task=="Haus" and not p.manual:
            if self.ki and (self.bauplatz!=p.pos or not self.baugrund(p.pos)):
                self.bauplatz=None
                self.log("Hausbau gestoppt · Der beschlossene Standort ist nicht mehr frei.")
                return
            cost=self.housing_cost()
        if task=="Zaun" and pen.sides and not free_pasture(self,pen):
            self.log("Der Bauplatz für den Zaun ist inzwischen belegt.")
            return
        if cost-inventory(self,p):
            return
        if task=="Kiste" and self.chest_pos or task=="Feuer" and self.fire_pos and (not self.oven or self.cookfire):
            return
        if task in wege.PLOTS and not wege.buildable(self,p.pos,task):
            self.log("Der Bauplatz ist inzwischen belegt.")
            return
        if task=="Schmiede" and self.forge or task in IRON and (not self.forge or p.pos!=self.forge):
            return
        if task=="Boot":
            shore,anchor=pen
            if (math.dist(p.pos,shore)>5 or not wege.free_position(self,shore,p.forest,3)
                    or not (open_water((anchor[0]+OFFSET,anchor[1]) if p.forest else anchor)
                            or not p.forest and terrain(*anchor)=="See")
                    or any(b.forest==p.forest and math.dist(b.pos,anchor)<30 for b in self.boats)):
                self.log("Der Bauplatz am Wasser ist blockiert.")
                return
            self.boats.append(Boat(anchor,p.forest,shore,p.name))
        pay(self,p,cost)
        if task=="Kiste":
            self.chest_pos=p.pos
        elif task=="Schmiede":
            self.forge=p.pos
        elif task=="Feuer":
            if self.oven:
                self.cookfire=p.pos
            else:
                self.fire_pos=p.pos
            self.fire=True
        elif task=="Haus":
            if not p.manual:
                self.hausvorrat.clear()
                self.bauplatz=None
            self.houses.append(House(p.pos,p.name,self.time+5*DAY))
            self.log(p.name+" beginnt ein Haus · 5 Tage")
        elif task=="Zaun":
            close_fence(self,pen)
        elif task!="Boot":
            if not held(p,task):
                p.wear.pop(task,None)
            p.bag[task]+=RECIPES[task].output
            limit(self,p,task)
        if task!="Haus":
            self.log(f"{p.name} · {task} fertig")
        if not p.mind.knows(task):
            self.learn(p,task)

    def deliver(self,p):
        if p.cargo=="Milch":
            self.chest.food+=versorgung.MILK
            self.farm_yield["Milch"]+=versorgung.MILK
            p.cargo=""
            self.log(f"{p.name} lagert Milch ein · +{versorgung.MILK} Barren")
            return
        cooked=not p.raw or p.cargo=="Fisch"
        if cooked and not self.fire:
            if p.manual:
                self.log("Vor dem Braten Feuer anzünden.")
                return
            self.fire=True
        amount=self.chest.harvest(p.needs,p.cargo,cooked)
        if amount:
            self.log(f"{p.name} · {p.cargo} "+("gebraten" if cooked else "roh")+f" · +{amount}")
            p.cargo=""
            self.learn(p,"Braten" if cooked else "Rohkost")
            if not p.needs.alive:
                self.death(p,"Rohes Fleisch","Isst die Jagdbeute roh")
        else:
            self.log("Satt. Braten oder morgen essen.")
            p.wait=DAY-self.time%DAY

    def arrive(self,p,worked=False):
        if p.waypoints:
            if p.ride_pickup:
                pick_up_mount(self,p)
            p.goal=p.waypoints.pop(0)
            return
        depth=p.depth
        task=p.task
        track=self.ki and task in insel_ki.JOBS and p in self.ki.memory
        if track:
            target=p.target
            before=insel_ki.value(self,p,task)
        self.finish_arrival(p,worked)
        if track:
            self.ki.finish(self,p,task,target,before)
        if task in ("Hinauf","Rückweg","Verlassen") and (p.depth<depth or not p.cave):
            mine_cart(self,p,depth)
        if task in ("Schacht","Hinab") and p.depth>depth:
            lower_supplies(p,depth)
        if not p.work and not p.aboard and p.needs.alive:
            if task in ("Aussteigen","An Land"):
                p.freight.clear()
            limit(self,p,"Weizensamen" if task=="Saatgut" else None)
            if task=="Wohnen" and p.inside and p.inside.resident==p.name:
                lagern_ki.vorrat(self,p,True)
            elif task in ("Essen","Lager","Zum Vorrat") and self.chest_pos:
                lagern_ki.vorrat(self,p,False)

    def finish_arrival(self,p,worked=False):
        task,t=p.task,p.target
        p.goal=None
        if task=="Fernfahrt":
            fernreise.arrive(self,p)
            return
        if p.horse and task in ON_FOOT:
            dismount(self,p)
        if task in SALVAGE:
            self.arrive_reef(p,worked)
            return
        if not worked:
            tool=best(p,{"Holz":"Axt","Stein":"Spitzhacke","Pflanzen":"Hacke"}.get(task,""))
            duration={"Holz":5 if tool else 16,"Saatgut":8,"Angreifen":2,"Durchsuchen":4,
                      "Pflanzen":6 if tool else 15, "Wolle":10,"Angeln":15,"Beeren":4,"Melken":20,
                      "Jagd":2 if p.weapon in IRON else 5}.get(task,0)
            if tool in IRON:
                duration=2
            if task=="Begraben":
                shovel=best(p,"Schaufel")
                if not shovel or t not in self.bodies:
                    p.go("Wartet")
                    return
                self.discover(p,t)
                duration=BURIAL_TIME[shovel]
            if task=="Stein":
                if not tool and not t.loose:
                    p.go("Ohne Spitzhacke")
                    return
                duration=6 if t.loose else (240 if tool in IRON else 360)
            if task in ACTIONS:
                duration=self.settlement_duration(p,task,t)
            if task=="Baustoffe":
                duration=10+transport(self,p,self.contribution(p))
            if task in naeherei.TASKS:
                duration=naeherei.duration(task)
            if task in expedition.DAUER:
                duration=expedition.DAUER[task]
            if task in CLIMBS:
                duration=CLIMBS[task]
            if task in ("Fund","Wand","Schacht"):
                pick=best(p,"Spitzhacke")
                if not pick:
                    p.go("Ohne Spitzhacke")
                    return
                duration=self.mining_duration(p,task,t)
            if task in RECIPES and task!="Haus":
                duration=RECIPES[task].seconds*(t[2] if task=="Zaun" else 1)
                duration+=transport(self,p,t[0])
            if task=="Zaun":
                if isinstance(t[1],Fence):
                    missing=t[0]-inventory(self,p)
                    if missing:
                        self.log(f"Am Bauplatz fehlen {missing['Holz']} Holz für den Zaun.")
                        p.go("Wartet auf Holz")
                        return
                pen=gather(self,p,t[1],t[2],duration/p.pace)
                if pen is None:
                    p.go("Kein Platz für das Gehege")
                    return
                p.target=t[0],pen,t[2]
            elif task in ("Jagd","Wolle"):
                t.hold(self.time,duration/p.pace)
            if duration:
                p.work=duration
                return
        schur=p.werftschur
        p.go("Wartet")
        if task in naeherei.TASKS:
            naeherei.done(self,p,task)
        elif task in expedition.DAUER:
            expedition.done(self,p,task)
        elif task in ("Gatter","Lockfutter"):
            gate_arrive(self,p,task,t)
        elif task=="Aufsteigen":
            mount(self,p,t)
        elif task=="Aufheben":
            collect(self,p,t)
        elif task=="Werkzeug holen":
            if t in p.piles:
                equip(self,p,t.name)
        elif task in CLIMBS:
            finish_climb(self,p,task,t)
        elif task=="Gipfel":
            p.go("Auf der Klippe" if p.forest else "Auf dem Seefelsen")
        elif task in RECIPES:
            self.craft(p,task,t)
        elif task in ACTIONS:
            self.settlement_done(p,task,t)
        elif task in ("Angreifen","Saatgut"):
            self.camp_done(p,task,t)
        elif task=="Durchsuchen":
            self.take_items(p,t)
        elif task=="Bergen":
            self.recover_at_shore(p,t)
        elif task in ("Tragen","Zum Friedhof","Friedhof"):
            self.carrier_arrival(p,task,t)
        elif task=="Ans Ufer":
            t.pos=p.pos
            self.disembark(p)
            self.carrier_arrival(p,task,t)
        elif task=="Begraben":
            self.finish_burial(p,t)
        elif task in VOYAGE:
            self.pilot(p,task,t)
        elif task in TASKS:
            self.mining_done(p,task,t)
        elif task=="Pflanzen":
            self.plant(p)
            p.planted_year=self.date[0]
        elif task=="Beeren" and not t.depleted:
            if p.needs.eat(.25):
                t.depleted=True
                self.revision+=1
                self.learn(p,"Beeren")
                self.log(p.name+" isst Beeren · ¼ Barren")
        elif task=="Baustoffe":
            self.donate_material(p)
        elif task=="Tauschen":
            if t.needs.alive and not t.manual and inventory(self,t)["Stein"]>=4 and pay(self,t,{"Stein":2}):
                self.collect(p,"Stein",2)
        elif task=="Stein" and not t.depleted:
            if t.loose:
                t.depleted=True
                self.collect(p,task,6)
            else:
                self.take_stone(p,t)
        elif task=="Holz" and not t.depleted:
            self.leave_stump(t)
            self.collect(p,task,self.random.randint(4,7))
            self.wear_out(p,best(p,"Axt"))
            p.bag["Samen"]+=1
        elif task=="Wolle" and held(p,"Schere") and t.alive and t.wool_at<=self.time:
            self.wear_out(p,"Schere")
            if schur and self.werft.bedarf:
                self.werft.wolle+=1
                self.werft.schuren+=1
            else:
                p.bag["Wolle"]+=1
            t.wool_at=self.time+2*DAY
            self.learn(p,"Wolle")
            self.log(p.name+" schert ein Schaf.")
        elif task=="Melken":
            if not p.cargo and t in versorgung.dairy(self,p) and math.dist(t.pen.gate,p.pos)<=2:
                t.milk_day=int(self.time//DAY)
                p.cargo="Milch"
                self.command(p,"Lager",auto=not p.manual)
        elif task in ("Jagd","Angeln"):
            if t:
                if not t.alive or not p.weapon:
                    return
                t.hp=max(0,t.hp-damage(p.weapon))
                self.wear_out(p,p.weapon)
                if t.hp:
                    if p.weapon:
                        p.go("Jagt "+t.species,t.position(self.time),"Jagd",t)
                    return
                t.alive=False
                if t.species in ("Kuh","Pferd"):
                    p.bag["Leder"]+=1
                    if not p.mind.knows("Leder"):
                        self.learn(p,"Leder")
                if t.species=="Pferd":
                    if t.saddled:
                        t.saddled=False
                        p.bag["Sattel"]+=1
                    self.learn(p,"Jagd")
                    self.log(p.name+" erlegt ein Pferd · +1 Leder")
                    return
            elif not held(p,"Angel"):
                return
            else:
                self.wear_out(p,"Angel")
            p.cargo=t.species if t else "Fisch"
            self.learn(p,"Jagd" if t else "Angeln")
            catch={"Ente":"eine Ente.","Kuh":"eine Kuh · +1 Leder","Schaf":"ein Schaf.","Fisch":"einen Fisch."}
            self.log(p.name+" fängt "+catch[p.cargo])
            if self.stores and (self.fire_pos or p.raw):
                self.command(p,"Lager",auto=not p.manual)
        elif task=="Lager":
            if self.stores and (n:=held(p,"Futter")):
                p.bag["Futter"]-=n
                self.chest.food+=n
                self.log(f"{p.name} legt {n} Barren ins Lager.")
            if p.cargo and t!="Futter":
                self.deliver(p)
        elif task=="Kleider abgeben" and spare_coat(self,p,deposit=True):
            self.coats+=1
            self.log(p.name+" legt Winterkleidung ins Lager.")
        elif task=="Zum Vorrat":
            p.wait=18
        elif task=="Suchen":
            house=next((h for h in self.homes if not p.cave and not p.forest and h.pos==p.pos),None)
            if house:
                p.inside=house
                house.inside.add(p.name)
            p.job="Hält Ausschau"
            p.wait=20
        elif task=="Essen":
            amount=1 if p.manual else max(0,p.needs.required-p.needs.eaten)
            if self.chest.feed(p.needs,amount):
                self.learn(p,"Nahrung")
                self.log(p.name+(" isst einen Barren." if p.manual else " isst am Lager."))
        elif task=="Feuer an":
            self.fire=not self.fire if p.manual else True
            self.log("Das Feuer brennt." if self.fire else "Das Feuer ist aus.")
        elif task in ("Ziel","Trinken") and not p.cave:
            if p.pos in self.wells and p.needs.drink("Brunnen"):
                self.log(p.name+" trinkt am Brunnen.")
            elif drinkable(*p.pos) and p.needs.drink("Bach"):
                self.learn(p,"Trinkwasser")
                self.log(p.name+" trinkt am Ufer.")
            elif terrain(*p.pos)=="Meer":
                self.log("Salzwasser ist nicht trinkbar.")
        elif task in ("Höhle","Schutz","Kohle holen","Stein holen","Eisen holen","Expedition"):
            p.cave=True
            p.pos=hoehle.ENTRY
            p.depth=0
            p.mine_goal={"Kohle holen":"Kohle","Stein holen":"Stein","Eisen holen":"Eisen","Expedition":"Erkunden"}.get(task,"")
            p.mine_target=p.bag[p.mine_goal]+1
            if p.mine_goal=="Kohle" and self.fire_pos and not self.forge:
                p.mine_target=max(2,p.mine_target)
            p.mine_steps=8 if p.mine_goal else 0
            if task=="Expedition":
                p.last_trip=self.time
            if task=="Schutz":
                p.wait=55
            self.learn(p,"Höhlenzugang")
            self.log(p.name+" betritt die Höhle.")
        elif task=="Verlassen":
            p.cave=False
            p.mine_goal=""
            p.pos=CAVE
            self.log(p.name+" verlässt die Höhle.")
        elif task=="Tür":
            if not t.ready(self.time):
                return
            t.opened=not t.opened
            self.log("Tür "+("offen" if t.opened else "geschlossen"))
        elif task=="Wohnen":
            if not t.ready(self.time) or (t.resident!=p.name and self.meetings.get(p) is not t):
                return
            t.opened=True
            t.inside.add(p.name)
            p.inside=t
            if not p.manual:
                t.opened=not (self.weather in ("Regen","Gewitter") or phase(self.time)[0]=="Nacht")
            p.job="Im Haus" if t.resident==p.name else "Zu Besuch"
            p.wait=DAY-self.time%DAY if phase(self.time)[0]=="Nacht" or self.meetings.get(p) is t else 65
            self.family(t)
        elif task in ("Ausruhen","Erkunden"):
            p.job="Rastet"
            p.wait=75

    def family(self,h):
        day=int(self.time//DAY)
        if phase(self.time)[0]!="Nacht" or not h.ready(self.time) or day-h.last_birth<BIRTH_GAP:
            return
        residents=[q for q in self.people if q.needs.alive]
        self.assign_homes()
        if not any(not house.resident for house in self.homes) or self.chest.food<6*(len(residents)+1):
            return
        willing=[q for q in residents if q.inside is h and ready_parent(self,q)]
        willing.sort(key=lambda q:self.meetings.get(q) is not h)
        for i,a in enumerate(willing):
            for b in willing[i+1:]:
                if not compatible(a,b):
                    continue
                number=sum(not q.arrived for q in self.people)-3
                name=NAMES[number%len(NAMES)]
                if number>=len(NAMES):
                    name+=str(1+number//len(NAMES))
                baby=Explorer(name,*COLORS[number%3],h.pos,number%3,self.time,(a.name,b.name))
                baby.inside=h
                h.inside.add(name)
                h.last_birth=day
                baby.needs.eaten=3
                baby.needs.water=1
                baby.job="Im Haus"
                baby.wait=DAY-self.time%DAY
                self.people.append(baby)
                self.assign_homes()
                a.urge=b.urge=0
                self.log(f"{a.name} und {b.name} bekommen {name}.")
                self.say(a,f"{name} ist da! Unser Kind ist gesund.")
                return

    def move(self,p,dt):
        if p.task=="Zum Ostkap":
            fernreise.gather(self,p,dt)
            return
        if wildnis.visitor(p):
            wildnis.move(self,p,dt)
            return
        if p.boat:
            if p.boat.driver is not p:
                return
            if p.boat.pending:
                self.ready_to_depart(p)
                return
        if p.task=="Wolf" and self.hunting_wolf(p):
            return
        if p.task in ("Jagd","Wolle","Aufsteigen") and (not p.target.alive or p.target.rider or p.target.flying(self.time)):
            p.go("Hält Ausschau")
            return
        if p.work>0:
            p.work=max(0,p.work-dt*p.pace)
            if p.work<=1e-8:
                self.arrive(p,True)
            return
        if p.goal is None:
            p.wait-=dt
            # Am Morgen erst die Rationen abrechnen. Sonst legt zum Beispiel
            # ein Boot noch mit dem Sättigungsstand des Vortags ab.
            if p.wait<=0 and not p.manual and (not dt or self.time%DAY):
                self.decide(p)
                riding_stop(self,p)
            if p.goal is None:
                return
        if p.task=="Tauschen" and not p.waypoints:
            if p.target.cave or p.target.forest or p.target.aboard or not p.target.needs.alive:
                p.go("Wartet")
                return
            p.goal=p.target.pos
        if p.task in ("Jagd","Wolle","Aufsteigen") and not p.waypoints:
            p.goal=p.target.position(self.time)
        elif p.task=="Zaun" and isinstance(p.target[1],Animal) and not p.waypoints:
            p.goal=p.target[1].position(self.time)
        x,y=p.pos
        dx,dy=p.goal[0]-x,p.goal[1]-y
        dist=math.hypot(dx,dy)
        if p.task=="Angreifen" and not p.waypoints and dist<=4:
            self.arrive(p)
            return
        speed=RIDE_SPEED if p.horse else LAND_SPEED
        if p.boat or p.task in ("Auf See","Anlegen"):
            speed=fernreise.SPEED if p.boat and p.boat.large else SAIL_SPEED
        elif p.task=="Einsteigen" or p.task in LANDING_TASKS:
            speed=LAND_SPEED
        elif not p.summit and not p.cave and not p.forest and water(x,y):
            speed=SAIL_SPEED if p.aboard else SWIM_SPEED
        step=speed*dt
        dest=p.goal if dist<=step else (x+dx*step/dist,y+dy*step/dist)
        abstieg=None
        if (speed in (LAND_SPEED,RIDE_SPEED) and not p.cave and not p.forest
                and not p.summit and p.task!="Einsteigen" and p.task not in LANDING_TASKS):
            ufer=wege.uferstrecke(p.pos,dest,speed,dt)
            if ufer is not None:
                abstieg,step=ufer
                dest=p.goal if dist<=step else (x+dx*step/dist,y+dy*step/dist)
        if p.summit:
            if p.task not in ("Gipfel","Hinunterklettern"):
                self.command(p,"Hinunterklettern",auto=not p.manual)
                return
            if not p.summit.on_top(dest):
                self.death(p,"Absturz")
                return
        elif p.cave and wege.mine_detour(self,p,dest):
            return
        elif not p.cave and detour(p,dest):
            return
        elif not p.cave and not p.boat and p.task not in ("Auf See","Anlegen"):
            path=wege.detour(self,p.pos,dest,p.goal,p.forest,
                             p.task in ("Holz","Wohnen","Tür","Friedhof","Zum Friedhof","Tragen",
                                        "Begraben","Durchsuchen","Bergen","Ans Ufer","Suchen","Aufheben"))
            if path is not None:
                if path:
                    p.goal=path[0]
                    p.waypoints=path[1:]+p.waypoints
                else:
                    p.go("Weg versperrt")
                    p.wait=15
                return
        if p.boat and not (terrain(*dest)=="See" if p.boat.lake else
                           open_water((dest[0]+OFFSET,dest[1]) if p.forest else dest)):
            if p.task=="Ans Ufer":
                self.disembark(p,dest)
            else:
                p.go("Am Ufer · Aussteigen")
                return
        if abstieg is not None and p.horse:
            dismount(self,p,abstieg)
        p.facing_left=dx<0
        p.distance+=min(step,dist)
        p.pos=dest
        if p.carrying:
            p.carrying.pos=p.pos
        if not p.cave and not p.forest and terrain(*p.pos)=="Meer":
            if self.reef_impact(p,(x,y)):
                return
            if p.pos[0]>OFFSET-480 and waldinsel.land(p.pos[0]-OFFSET,p.pos[1]):
                p.pos=(x,y)
                p.go("Vor der Küste")
                self.log("Zum Anlegen die Waldinsel als Ziel wählen.")
                return
            if not p.at_risk and not p.aboard and offshore(*p.pos)>=30-1e-8:
                p.at_risk=True
                if self.random.random()<SHARK_RISK:
                    self.shark_attack=(self.time,p.pos)
                    if self.protect(p):
                        self.log(p.name+" wehrt einen Hai ab.")
                        return
                    self.death(p,"Haiangriff")
                    return
                self.log(p.name+" entkommt einem Hai.")
        else:
            p.at_risk=False
        if p.boat:
            self.sync_boat(p)
        elif not p.cave and not p.summit and p.task not in ("Auf See","Anlegen") and speed!=SWIM_SPEED:
            self.trails.walk(p,(x,y),dest,min(step,dist),p.forest)
        # Am Ende eines schnellen Schritts kann der Jäger den Wolf schon erreichen.
        if p.task=="Wolf" and not p.waypoints and self.hunting_wolf(p):
            return
        if dist<=step:
            self.arrive(p)

    def next_day(self):
        self.trails.dawn(int(self.time//DAY))
        self.meetings.clear()
        wildnis.dawn(self)
        year,day,_,season=self.date
        self.log(f"{season} · Tag {day} im Jahr {year}")
        for p in self.people:
            if not p.needs.alive:
                continue
            hungry=p.needs.eaten<p.needs.required
            thirsty=not p.needs.water
            last_job=p.job
            self.wake_up(p)
            loss=p.needs.finish_day()
            if not p.needs.alive:
                reason="Hunger und Durst" if hungry and thirsty else "Hunger" if hungry else "Durst"
                self.death(p,reason,last_job)
                continue
            if p.boat and p.boat.voyage:
                fernreise.ration(p)
            elif wildnis.visitor(p):
                wildnis.activity(self,p)
                continue
            if loss:
                self.log(p.name+" verliert ein Herz.")
            if self.time-p.born>=ADULT:
                p.urge=min(1,p.urge+1/BIRTH_GAP)
            if not p.manual and not p.aboard and not p.cargo and not p.work and not p.carrying and p.task not in ("Angeln","Jagd",*VOYAGE,*SALVAGE):
                p.go("Wacht auf")
        if season=="Winter" and self.weather!="Schnee":
            self.change_weather("Schnee")
        elif season!="Winter" and self.weather=="Schnee":
            self.change_weather("Sonnig")
        # Auch auf See und am Ostkap altern die Jungtiere weiter.
        tiere=self.animals+self.fjord_animals
        for b in self.boats:
            if b.large:
                tiere.extend(b.cargo.animals)
        for a in tiere:
            if a.alive and a.young and self.time-a.born>=2*DAY:
                a.young=False
                a.parents=()
                a.hp=a.adult_hp
        for lake,(x,y,*_) in enumerate(LAKES):
            flock=[a for a in self.animals if a.species=="Ente" and a.alive
                   and math.dist(a.home,(x,y))<110]
            adults=[a for a in flock if not a.young]
            if len(flock)>=len(DUCK_SITES) or len(adults)<2:
                continue
            occupied={a.home for a in flock}
            home=next((x+dx,y+dy) for dx,dy in DUCK_SITES if (x+dx,y+dy) not in occupied)
            parents=sorted(adults,key=lambda a:math.dist(a.home,home))[:2]
            for parent in parents:
                parent.parenting_until=self.time+2*DAY
            self.animals.append(Animal("Ente",home,parents[0].offset-.3,born=self.time,parents=tuple(parents)))
            self.log(f"Im {'Westsee' if lake==0 else 'Ostsee'} ist ein Entenküken geschlüpft.")
        turnout(self)
        raise_calves(self,Animal)
        for species,limit in (("Kuh",15),("Schaf",12),("Pferd",HORSE_LIMIT)):
            if species!="Pferd":
                limit+=max(0,sum(f.capacity for f in self.fences if f.species==species)-8)
            if species=="Pferd" and self.time<self.next_foal:
                continue
            adults=[a for a in self.animals if a.species==species and a.alive
                    and not a.rider and self.time-a.born>=2*DAY]
            adults=breeding_pairs([a for a in adults if a.parenting_until<=self.time],self.animals)
            if species=="Pferd":
                adults=[a for a in adults if any(b is not a and
                        math.dist(a.position(self.time),b.position(self.time))<=160 for b in adults)]
            if len(adults)>=2 and self.count(species)<limit:
                rng=self.horse_random if species=="Pferd" else self.random
                a=rng.choice(adults)
                offset=rng.uniform(0,math.tau)
                child=Animal(species,a.position(self.time),offset,born=self.time,pen=a.pen)
                if species=="Pferd":
                    other=min((b for b in adults if b is not a),
                              key=lambda b:math.dist(b.position(self.time),child.home))
                    child.parents=(a,other)
                if a.pen:
                    used={b.pen_slot for b in self.animals if b.alive and b.pen is a.pen}
                    child.pen_slot=next(i for i in range(a.pen.capacity) if i not in used)
                    child.home=child.position(self.time)
                else:
                    taken={b.trail.slot for b in self.animals if b.species==species
                           and b.alive and b.trail and not b.pen}
                    child.herd_shift=a.herd_shift
                    child.joins_from=self.time-a.herd_shift
                    route=join_herd(species,taken,child.home,child.joins_from,extra=self.new_trunks)
                    if not route:
                        continue
                    child.trail,child.home,child.joins_at=route
                self.animals.append(child)
                if species=="Pferd":
                    self.next_foal=self.time+FOAL_INTERVAL
                name={"Kuh":"Kalb","Schaf":"Lamm","Pferd":"Fohlen"}[species]
                self.log(f"Ein {name} ist geboren.")

    def advance(self,seconds,*,stop_at_wreck=False,stop_at_ship=False,stop_at_vote=False):
        until=self.time+seconds
        while self.time<until and not self.over:
            before=self.time
            boundary=(int(before//DAY)+1)*DAY
            self.time=min(until,before+1,boundary)
            if self.time>=self.weather_until:
                self.change_weather()
            if self.time>=self.thunder_at:
                self.thunder_count+=1
                self.lightning()
                self.storm_at_sea()
                if stop_at_wreck and self.drifter and self.wreck_time==self.time:
                    # Den aktuellen Schritt vollständig abschließen, auch bei 6000×.
                    until=self.time
                self.thunder_at=self.time+self.random.uniform(45,136)
            if self.drifter:
                self.drift_tick()
            if (self.fires or self.growing and self.growing[0].matures<=self.time
                    or self.stumps and self.stumps[0].stump_until<=self.time):
                self.nature_tick()
            self.settlement_tick()
            self.guard_tick(self.time-before)
            night=before%DAY>=DAY-NIGHT
            if self.fences:
                gate_tick(self,self.time-before)
            self.wolf_tick(self.time-before,self.time%DAY>=DAY-NIGHT)
            season=self.date[3]
            if self.bodies or self.pending_reports:
                self.discovery_tick()
            self.missing_tick()
            if self.ki and self.bauwahl:
                self.baurat()
            self.council_tick()
            if self.time>=self.werft.next:
                alte_phase=self.werft.phase
                expedition.tick(self)
                if stop_at_ship and alte_phase!="Auf See" and self.werft.phase=="Auf See":
                    until=self.time
            if self.houses and self.time>=self.next_family_check:
                self.family_tick()
            for h in self.houses:
                if before<h.finished<=self.time:
                    self.log("Haus von "+h.owner+" ist fertig.")
                if h.inside and phase(before)[0]!="Nacht" and phase(self.time)[0]=="Nacht":
                    self.family(h)
            for p in self.people[:]:
                if p.needs.alive:
                    self.rest_tick(p,self.time-before,night,season)
                    if not p.needs.alive:
                        continue
                    self.move(p,self.time-before)
                    if self.unclaimed and p.needs.alive:
                        self.collect_in_passing(p)
            # Erst die gleichzeitigen Aktionen der Gruppe abschließen, dann
            # dürfen die noch kampffähigen Wachen zurückschlagen.
            for p in self.people:
                if p.needs.alive and (p.forest or p.in_geyser):
                    self.camp_tick(p)
            if self.time==boundary:
                self.next_day()
            if stop_at_vote and self.ki and self.ki.beraet:
                break
