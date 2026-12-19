"""Materielle Regeln. Die Beobachteransicht darf sie sehen, die Figuren müssen sie entdecken."""
from collections import Counter
from dataclasses import dataclass, field
import math

from regeln import DAY
from ausruestung import IRON


@dataclass(frozen=True)
class Recipe:
    cost: dict
    seconds: int
    icon: str

    def missing(self, bag):
        return Counter(self.cost) - bag

    @property
    def label(self):
        cost = " + ".join(f"{n} {item}" for item,n in self.cost.items())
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
    "Faden": Recipe({"Wolle": 1}, 240, "thread"),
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

    def ready(self, now):
        return now >= self.finished and bool(self.roof)


@dataclass
class Fence:
    """Einzelne Meterstücke oder ein quadratisches Gatter."""
    pos: tuple
    length: int
    species: str = ""
    flock_time: float | None = None

    @property
    def closed(self):
        return self.length >= 4 and self.length % 4 == 0

    @property
    def capacity(self):
        return (self.length//4)**2 if self.closed else 0

    def contains(self,point):
        return self.closed and all(abs(x-y)<=self.length/8 for x,y in zip(point,self.pos))

    def grazing(self,slot,offset,time):
        """Ein Quadratmeter je Tier, mit Platz für kleine Bewegungen."""
        side=self.length//4
        x,y=self.pos
        row,col=divmod(slot,side)
        edge=(side-1)/2
        return (x+col-edge+.13*math.sin(time/34+offset),
                y+row-edge+.11*math.cos(time/45+offset))

    @property
    def points(self):
        x,y = self.pos
        if not self.closed:
            return [(x-self.length/2,y),(x+self.length/2,y)]
        a = self.length/8
        return [(x-a,y-a),(x+a,y-a),(x+a,y+a),(x-a,y+a),(x-a,y-a)]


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
