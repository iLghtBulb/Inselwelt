"""Materielle Regeln. Die Beobachteransicht darf sie sehen, die Figuren müssen sie entdecken."""
from collections import Counter
from dataclasses import dataclass, field
import math

from regeln import DAY, BEWEGUNG
from ausruestung import IRON

FADEN_PRO_WOLLE = 1000


@dataclass(frozen=True)
class Recipe:
    cost: dict
    seconds: int
    icon: str
    output: int = 1

    def missing(self, bag):
        return Counter(self.cost) - bag

    @property
    def label(self):
        cost = " + ".join(f"{n} {item}" for item,n in self.cost.items())
        if self.output>1:
            cost+=f" ergibt {self.output} Stück"
        if self.seconds >= DAY:
            return f"{cost}  ·  5 Tage"
        if self.seconds >= 60 and self.seconds%60==0:
            return f"{cost}  ·  {self.seconds//60} min"
        return f"{cost}  ·  {self.seconds} s"


RECIPES = {
    "Speer": Recipe({"Holz": 2, "Stein": 1}, 18, "spear"),
    "Axt": Recipe({"Holz": 2, "Stein": 2}, 24, "axe"),
    "Spitzhacke": Recipe({"Holz": 1, "Stein": 2}, 26, "pick"),
    "Hacke": Recipe({"Holz": 2, "Stein": 1}, 20, "hoe"),
    "Steinschwert": Recipe({"Holz": 1, "Stein": 2}, 24, "sword"),
    "Schaufel": Recipe({"Holz": 1, "Stein": 1}, 18, "shovel"),
    "Faden": Recipe({"Wolle": 1}, 240, "thread", FADEN_PRO_WOLLE),
    "Winterkleidung": Recipe({"Wolle": 2}, 120, "coat"),
    "Sattel": Recipe({"Leder": 3}, 30, "saddle"),
    "Werkholz": Recipe({"Holz": 1}, 420, "plank"),
    "Bogen": Recipe({"Faden": 1, "Werkholz": 1}, 20, "bow"),
    "Angel": Recipe({"Faden": 1, "Holz": 1}, 15, "rod"),
    "Kiste": Recipe({"Holz": 3}, 20, "chest"),
    "Feuer": Recipe({"Stein": 3, "Kohle": 1}, 12, "fire1"),
    "Fackel": Recipe({"Holz": 1, "Kohle": 1}, 8, "torch0"),
    "Zaun": Recipe({"Holz": 2}, 5, "log"),
    "Boot": Recipe({"Holz": 30}, 55, "boat"),
    "Haus": Recipe({"Holz": 20, "Stein": 30, "Schilf": 2}, 5*DAY, "thatch"),
}
SMITH = {"Schmiede": Recipe({"Stein":8,"Holz":5,"Kohle":2}, 90, "forge"),
         **{name:Recipe(*data) for name,data in IRON.items()}}
RECIPES.update(SMITH)
WEAPONS = ("Eisenschwert", "Eisenspeer", "Bogen", "Eisenaxt", "Eisenhacke", "Eisenspitzhacke",
           "Steinschwert", "Speer", "Axt", "Hacke", "Spitzhacke")
STRUCTURES = {"Kiste","Feuer","Haus","Zaun","Schmiede"}
RAW = ("Holz","Stein","Wolle","Faden","Werkholz","Kohle","Eisen","Gold","Leder")


@dataclass
class House:
    pos: tuple
    owner: str
    finished: float
    opened: bool = True
    inside: set = field(default_factory=set)
    last_birth: int = -100
    roof: str = "Schilf"
    expires: float = 0
    # Erbauer, fester Wohnplatz und momentan Anwesende sind unabhängig.
    resident: str = ""
    # Bei einem Bewohnerwechsel bleiben die früheren Fächer verschlossen.
    lager: dict = field(default_factory=dict,repr=False,compare=False)

    def ready(self, now):
        return now >= self.finished and bool(self.roof)


@dataclass
class Fence:
    """Meterstücke, quadratische Sofortbauten oder frei geplante Rechtecke."""
    pos: tuple
    length: int
    species: str = ""
    flock_time: float | None = None
    sides: tuple | None = None
    opened: bool = False
    opened_at: float = 0.
    keeper: str = ""
    next_check: float = 0.

    @classmethod
    def rectangle(cls,first,second):
        x,y=first
        dx,dy=(round(b-a) for a,b in zip(first,second))
        if not dx or not dy:
            return None
        w,h=abs(dx),abs(dy)
        return cls((x+dx/2,y+dy/2),2*(w+h),sides=(w,h))

    @property
    def enclosed(self):
        return self.sides is not None or self.length>=4 and self.length%4==0

    @property
    def size(self):
        return self.sides or (self.length//4,self.length//4)

    @property
    def closed(self):
        return self.enclosed and not self.opened

    @property
    def capacity(self):
        return math.prod(self.size) if self.enclosed else 0

    @property
    def gate(self):
        return self.pos[0],self.pos[1]+self.size[1]/2

    @property
    def opening(self):
        return min(2.,self.size[0]*.8)

    def contains(self,point):
        return self.enclosed and all(abs(x-y)<=size/2 for x,y,size in zip(point,self.pos,self.size))

    def blocks(self,a,b):
        """Strecke gegen beide Zaunübergänge prüfen, selbst bei sehr kleinen Gehegen."""
        if not self.enclosed:
            return False
        start,end=0.,1.
        for x,y,center,side in zip(a,b,self.pos,self.size):
            radius=side/2
            if x==y:
                if abs(x-center)>radius:
                    return False
            else:
                lo,hi=sorted(((center-radius-x)/(y-x),(center+radius-x)/(y-x)))
                start,end=max(start,lo),min(end,hi)
                if start>end:
                    return False
        if self.closed:
            return True
        gx,gy=self.gate
        for t,pos in ((start,a),(end,b)):
            if not self.contains(pos):
                x,y=(u+(v-u)*t for u,v in zip(a,b))
                if abs(y-gy)>1e-6 or abs(x-gx)>self.opening/2:
                    return True
        return False

    def entrance(self,start):
        """An der Außenkante entlang zum südlichen Tor gehen."""
        x,y=self.gate
        front=(x,y+1)
        if self.contains(start):
            return []
        if not self.blocks(start,front):
            return [front,(x,y)]
        side=x+math.copysign(self.size[0]/2+1,start[0]-x)
        corner=(side,y+1)
        around=[corner,front,(x,y)]
        if self.blocks(start,corner):
            around.insert(0,(side,y-self.size[1]-1))
        return around

    def grazing(self,slot,offset,time):
        """Ein Quadratmeter je Tier, mit Platz für kleine Bewegungen."""
        w,h=self.size
        x,y=self.pos
        if self.sides:
            # Erst die Mitte belegen, weitere Tiere über die Weide verteilen.
            # Eine teilerfremde Schrittweite erreicht jeden Platz genau einmal.
            step=max(1,int(.618*w*h))
            while math.gcd(step,w*h)!=1:
                step-=1
            slot=(h//2*w+w//2+step*slot)%(w*h)
        row,col=divmod(slot,w)
        time*=BEWEGUNG
        return (x+col-(w-1)/2+.13*math.sin(time/34+offset),
                y+row-(h-1)/2+.11*math.cos(time/45+offset))

    @property
    def points(self):
        x,y = self.pos
        if not self.enclosed:
            return [(x-self.length/2,y),(x+self.length/2,y)]
        a,b=self.size[0]/2,self.size[1]/2
        return [(x-a,y-b),(x+a,y-b),(x+a,y+b),(x-a,y+b),(x-a,y-b)]


@dataclass
class Node:
    pos: tuple
    name: str
    factor: float
    cave: bool = False
    depleted: bool = False
    matures: float = 0
    remaining: int = 0
    loose: bool = False
    vein: bool = False
    stump_until: float = 0

    @property
    def kind(self):
        if self.name.startswith("tree"):
            return "Holz"
        return {"coal":"Kohle", "iron":"Eisen", "gold":"Gold", "berries":"Beeren",
                "sapling":"Setzling"}.get(self.name, "Stein")
