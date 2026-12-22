"""Laderaum des großen Schiffes. Die Ladung verbleibt auch im Hafen an Bord."""
from collections import Counter
from dataclasses import dataclass, field
import math
from types import SimpleNamespace

import festland
import inventar16 as inv
import wege
from ausruestung import DURABILITY, held
from regeln import DAWN, DAY

WAREN = 50
TIERE = 50
LEBENSMITTEL = {*inv.FEED, "Mehl", "Proviant"}


@dataclass
class Cargo:
    animals: list = field(default_factory=list)
    goods: Counter = field(default_factory=Counter)
    wear: dict = field(default_factory=dict)
    food: float = 0

    @property
    def slots(self):
        return sum(math.ceil(qty/inv.stack_size(name))
                   for name,qty in self.goods.items() if name not in LEBENSMITTEL)

    def room(self,name):
        """Auch bei 50 Stapeln kann ein angefangenes Saatgutbündel noch Platz haben."""
        size=inv.stack_size(name)
        return (WAREN-self.slots)*size + (-self.goods[name])%size


def docked(b):
    return bool(b and b.large and b.shore and b.at_shore and b.bank()==b.shore
                and not b.forest and not b.lake)


def _at_cape(b):
    return b.shore[0]<=festland.KAP


def _herd(w,b):
    return w.fjord_animals if _at_cape(b) else w.animals


def _free_animals(w,b):
    """Kein Tier aus einem laufenden Auftrag, einer Flucht oder unter einem Reiter holen."""
    occupied={id(p.target) for p in w.people if p.needs.alive}
    occupied.update(id(wolf.prey) for wolf in w.wolves)
    for a in _herd(w,b):
        if (a.alive and not a.rider and not a.gathering and not a.pen_trip
                and not a.escape and id(a) not in occupied
                and (_at_cape(b) or not a.flying(w.time))):
            yield a


def _sources(w,b,p):
    """Nur die ausgewählte Person und Vorräte auf der Hafenseite berücksichtigen."""
    cape=_at_cape(b)
    area="Kontinent" if cape else "Hauptinsel"
    points=[b.shore]
    if not cape:
        points.extend(w.stores)
    if p and p.needs.alive and (p.boat is b or not p.aboard and inv.area(p)==area):
        if not p.aboard:
            points.append(p.pos)
        for name,n in inv.carried(p).items():
            # Bei der Rucksackabgabe dürfen an Bord keine Gegenstände ins Meer fallen.
            if name==inv.PACK and p.aboard and inv.slots(p)>1:
                continue
            yield name,n,p
        if p.cargo:
            yield p.cargo,1,p
        for stack in p.piles:
            if stack.area==area and (not cape or any(math.dist(stack.pos,q)<=inv.REACH for q in points)):
                yield stack.name,stack.count,stack
    for stack in w.unowned:
        if stack.area==area and any(math.dist(stack.pos,q)<=inv.REACH for q in points):
            yield stack.name,stack.count,stack
    if not cape and w.chest.food>=1:
        yield "Futter",int(w.chest.food),w.chest


def _label(name):
    return "Proviant" if name=="Futter" else name


def listing(w,b,p,category,onboard=False):
    """Mengen je Bezeichnung für eine der beiden Seiten der Ladeliste."""
    result=Counter()
    if not b or not b.large or not onboard and not docked(b):
        return result
    if category=="Tiere":
        animals=b.cargo.animals if onboard else _free_animals(w,b)
        return Counter(a.species for a in animals)
    if category not in ("Waren","Essen"):
        return result
    if onboard:
        items=b.cargo.goods.items()
        if category=="Essen" and b.cargo.food>=1:
            result["Proviant"]=int(b.cargo.food)
    else:
        items=((name,n) for name,n,_ in _sources(w,b,p))
    for name,n in items:
        if (name in LEBENSMITTEL)==(category=="Essen"):
            result[_label(name)]+=n
    return result


def _load(w,b,p,name,count):
    cargo=b.cargo
    if name not in LEBENSMITTEL:
        count=min(count,cargo.room(name))
    remaining=count
    # Bodenstapel können beim Entnehmen aus der Quellliste verschwinden.
    for item,n,source in list(_sources(w,b,p)):
        if not remaining:
            break
        if _label(item)!=name:
            continue
        take=min(n,remaining)
        if source is w.chest:
            w.chest.food-=take
        elif source is not p:
            if item in DURABILITY:
                cargo.wear.setdefault(item,[]).extend([source.wear]*take)
            inv._take(w,source,take)
        elif item==p.cargo:
            p.cargo=""
            p.raw=False
        elif item in DURABILITY:
            for _ in range(take):
                cargo.wear.setdefault(item,[]).append(inv._remove_wear(p,item,True))
                p.bag[item]-=1
            if not held(p,item):
                p.wear.pop(item,None)
        else:
            p.bag[item]-=take
            if item=="Winterkleidung" and not held(p,item):
                p.warm=False
            if item==inv.PACK:
                inv.limit(w,p)
        remaining-=take
    moved=count-remaining
    if moved:
        if name=="Proviant":
            cargo.food+=moved
        else:
            cargo.goods[name]+=moved
    return moved


def _unload(w,b,name,count):
    cargo=b.cargo
    # Eine Figur kann gerade am gegenüberliegenden Ufer ausgewählt sein.
    # Der Ablageort hängt allein vom aktuellen Anleger ab.
    dock=SimpleNamespace(pos=b.shore,cave=False,forest=False)
    if name=="Proviant":
        if _at_cape(b) or not w.stores:
            inv._put(w,dock,"Futter",count,b.shore)
        else:
            w.chest.food+=count
        cargo.food-=count
        return count
    if name in DURABILITY:
        wear=cargo.wear.get(name,[])
        for _ in range(count):
            inv._put(w,dock,name,1,b.shore,wear.pop() if wear else 0)
        if not wear:
            cargo.wear.pop(name,None)
    else:
        inv._put(w,dock,name,count,b.shore)
    cargo.goods[name]-=count
    if not cargo.goods[name]:
        del cargo.goods[name]
    return count


def _load_animals(w,b,name,count):
    n=min(count,TIERE-len(b.cargo.animals))
    if n<=0:
        return 0
    herd=_herd(w,b)
    chosen=[a for a in _free_animals(w,b) if a.species==name][:n]
    # Tiere mit gleichem Alter, Ort und Zustand können nach Wert gleich sein.
    # Trotzdem dürfen nur genau die ausgewählten Individuen die Insel verlassen.
    aboard={id(a) for a in chosen}
    herd[:]=[a for a in herd if id(a) not in aboard]
    if name=="Ente":
        for duck in herd:
            if duck.species=="Ente" and duck.parents:
                duck.parents=tuple(parent for parent in duck.parents if id(parent) not in aboard)
    for a in chosen:
        a.pen=a.trail=None
        a.rest_until=a.delay=a.herd_shift=a.joins_from=a.joins_at=0
        if a.species=="Ente":
            a.parents=()
        b.cargo.animals.append(a)
    return len(chosen)


def _pasture(w,b):
    """Die Tiere auf freien Boden neben dem Steg verteilen."""
    x,y=b.shore
    cape=_at_cape(b)
    positions=[a.home if cape else a.position(w.time) for a in _herd(w,b) if a.alive]
    for i in range(160):
        row,col=divmod(i,9)
        point=(x+(-1 if cape else 1)*(32+row*23),y+(col-4)*20)
        if any(math.dist(point,pt)<17 for pt in positions):
            continue
        if cape:
            if festland.biome(*point) not in (festland.WASSER,festland.SEE):
                return point
        elif wege.free_position(w,point,clearance=3) and not any(f.contains(point) for f in w.fences):
            return point
    return b.shore


def _home(w,b,a):
    """Enten zurück an die Seen, Weidetiere über den Westweg zur Herde."""
    from insel import LAKES
    from simulation import DUCK_SITES
    from tierwege import PLACES, dry, herd_trail
    if a.species=="Ente":
        used={d.home for d in w.animals if d.alive and d.species=="Ente"}
        sites=((x+dx,y+dy) for x,y,*_ in LAKES for dx,dy in DUCK_SITES)
        a.home=next((pt for pt in sites if pt not in used),LAKES[0][:2])
        return
    a.home=_pasture(w,b)
    if a.saddled:
        return
    used={q.trail.slot for q in w.animals if q.alive and q.species==a.species and q.trail}
    slot=next((i for i in range(len(PLACES)) if i not in used),len(used)%len(PLACES))
    trail=herd_trail(a.species,slot,w.new_trunks)
    for i in sorted(range(len(trail.points)),key=lambda i:math.dist(a.home,trail.points[i])):
        dest=trail.points[i]
        if dry(a.home,dest) and not any(t.crosses(a.home,dest) for t in w.new_trunks):
            a.trail=trail
            a.joins_at=DAWN+trail.times[i]
            a.joins_from=a.joins_at-math.dist(a.home,dest)/.85
            a.herd_shift=w.time-a.joins_from
            break


def _unload_animals(w,b,name,count):
    herd=_herd(w,b)
    moved=0
    for i in range(len(b.cargo.animals)-1,-1,-1):
        a=b.cargo.animals[i]
        if a.species!=name:
            continue
        b.cargo.animals.pop(i)
        if a.young and w.time-a.born>=2*DAY:
            a.young=False
            a.parents=()
            a.hp=a.adult_hp
        if _at_cape(b):
            a.home=_pasture(w,b)
        else:
            _home(w,b,a)
        herd.append(a)
        moved+=1
        if moved==count:
            break
    return moved


def transfer(w,b,p,category,name,count=None,unload=False):
    """Bis zur verfügbaren Menge oder Ladekapazität umladen. None bedeutet alles."""
    if not docked(b) or b not in w.boats:
        return 0
    available=listing(w,b,p,category,unload)[name]
    if count is None:
        count=available
    if not isinstance(count,int) or count<=0 or not available:
        return 0
    count=min(available,count)
    if category=="Tiere":
        return (_unload_animals if unload else _load_animals)(w,b,name,count)
    return _unload(w,b,name,count) if unload else _load(w,b,p,name,count)

