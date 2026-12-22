"""Tragplätze, Bodenstapel und Baustoffe.

bag führt Buch über den ganzen Besitz. Davon liegt staged am Boden, in
einzelnen Stapeln mit echtem Ort. Nur carried ist am Körper. Handwerk darf
auch eigenes Baumaterial von derselben Insel heranschaffen. Von Hand
Abgelegtes gehört niemandem und muss in Reichweite bleiben.
"""
import math
from collections import Counter
from dataclasses import dataclass, field

import sandinsel
from ausruestung import DURABILITY, held
from regeln import DAY, LAND_SPEED, NIGHT
from werkstatt import FADEN_PRO_WOLLE

SWORDS = ("Eisenschwert", "Steinschwert")
PACK = "Rucksack"
WORN = (PACK, "Winterkleidung", "Eisenpanzer")
MEAT = ("Fisch", "Kuh", "Pferd", "Schaf", "Ente", "Milch")
FEED = ("Futter", "Weizen", "Mais", "Brot", *MEAT)
EQUIPMENT = {*DURABILITY, *WORN, "Sattel", *MEAT}
REACH = 50


@dataclass(eq=False)
class Stack:
    name: str
    count: int
    pos: tuple
    area: str
    depth: int = 0
    wear: int = 0
    owner: object = field(default=None, repr=False)
    # Die Übersicht unterscheidet gezielt Abgelegtes auch nach dem Tod des Besitzers.
    automatic: bool = False


def area(p):
    if p.cave:
        return "Mine"
    if p.forest:
        return "Waldinsel"
    if p.pos[0] < -90_000:
        return "Kontinent"
    return "Sandinsel" if sandinsel.land(*p.pos) else "Hauptinsel"


def carried(p):
    items=p.bag-p.staged
    return items-p.freight if p.freight else items


def stack_size(name):
    if name=="Faden":
        return FADEN_PRO_WOLLE
    return 1000 if name.lower().endswith("samen") else 1


def capacity(p):
    return 9 if held(p, PACK) else 1


def slots(p):
    return int(bool(p.cargo)) + sum(math.ceil(qty/stack_size(name))
        for name,qty in carried(p).items() if name not in SWORDS and name not in WORN)


def nearby(w,p):
    """Reichweite am Boden. Im Bergwerk muss es auch einen Weg im Licht geben."""
    location=area(p)
    if p.aboard:
        return
    for stack in w.ground:
        if stack.area!=location or math.dist(stack.pos,p.pos)>REACH:
            continue
        if p.cave and (stack.depth!=p.depth or
                p.pos!=stack.pos and not w.mine.floors[p.depth].route(p.pos,stack.pos)):
            continue
        yield stack


def _put(w,p,name,count,pos,wear=0,owner=None):
    location=area(p)
    depth=p.depth if p.cave else 0
    if owner:
        owner.staged[name]+=count
    for stack in reversed(owner.piles if owner else w.unowned):
        if (stack.name==name and stack.area==location and stack.depth==depth
                and stack.wear==wear and math.dist(pos,stack.pos)<(4 if owner else .01)):
            stack.count+=count
            if owner is None:
                stack.automatic=False
            return stack
    stack=Stack(name,count,tuple(pos),location,depth,wear,owner,automatic=owner is not None)
    w.ground.append(stack)
    (owner.piles if owner else w.unowned).append(stack)
    return stack


def _take(w,stack,count):
    stack.count-=count
    owner=stack.owner
    if owner:
        owner.bag[stack.name]-=count
        owner.staged[stack.name]-=count
        if not owner.staged[stack.name]:
            del owner.staged[stack.name]
    if not stack.count:
        w.ground.remove(stack)
        (owner.piles if owner else w.unowned).remove(stack)


def _materials(w,p,pos=None):
    """Werkzeuge müssen tatsächlich in die Hand genommen werden."""
    location=area(p)
    for stacks in (p.piles,w.unowned):
        for s in stacks:
            if s.area!=location or s.name in EQUIPMENT:
                continue
            if p.cave and s.depth!=p.depth:
                continue
            if (not s.owner or location=="Kontinent") and math.dist(s.pos,pos or p.pos)>REACH:
                continue
            yield s


def inventory(w,p,pos=None):
    bag=carried(p)
    if p.aboard:
        return bag
    for s in _materials(w,p,pos):
        bag[s.name]+=s.count
    return bag


def _supply(w,p,cost):
    missing=Counter(cost)-carried(p)
    if missing and not p.aboard:
        for s in sorted((s for s in _materials(w,p) if s.name in missing),
                        key=lambda stack: math.dist(stack.pos,p.pos)):
            use=min(missing[s.name],s.count)
            if use:
                missing[s.name]-=use
                yield s,use


def transport(w,p,cost):
    """Zusätzliche Arbeitszeit für den Transport weiter entfernter Vorräte."""
    return sum(min(20,max(0,math.dist(p.pos,s.pos)-REACH)/10) for s,_ in _supply(w,p,cost))


def pay(w,p,cost):
    cost=Counter(cost)
    if any(n<0 for n in cost.values()) or cost-inventory(w,p):
        return False
    for s,n in _supply(w,p,cost):
        _take(w,s,n)
        cost[s.name]-=n
    p.bag.subtract(cost)
    return True


def _remove_wear(p,name,primary):
    extra=p.spare_wear.get(name)
    spare=extra.pop() if extra else 0
    if not extra:
        p.spare_wear.pop(name,None)
    if not primary:
        return spare
    wear=p.wear[name]
    if held(p,name)>1:
        p.wear.pop(name,None)
    if spare:
        p.wear[name]=spare
    return wear


def _lay(w,p,name,count,auto):
    owner=p if auto else None
    if name in DURABILITY:
        for _ in range(count):
            wear=_remove_wear(p,name,not auto or held(p,name)==1)
            _put(w,p,name,1,p.pos,wear,owner)
            if not auto:
                p.bag[name]-=1
    else:
        _put(w,p,name,count,p.pos,owner=owner)
        if not auto:
            p.bag[name]-=count
    if name=="Winterkleidung" and not held(p,name):
        p.warm=False


def limit(w,p,prefer=None):
    """Überschüsse am Fundort ablegen. Ein aktives Werkzeug bleibt in der Hand."""
    bag=carried(p)
    free=capacity(p)-int(bool(p.cargo))
    sword=True
    def priority(name):
        return (name!=prefer, name not in DURABILITY, not name.startswith("Eisen"))
    for name in sorted(bag,key=priority):
        if name in WORN:
            keep=1
        elif name in SWORDS:
            keep=int(sword)
            sword=False
        else:
            keep=min(bag[name],free*stack_size(name))
            free-=math.ceil(keep/stack_size(name))
        if bag[name]>keep:
            _lay(w,p,name,bag[name]-keep,True)


def drop(w,p,name,count=1):
    if not p.needs.alive or p.aboard or count<=0:
        return False
    if name and p.cargo==name and count==1:
        _put(w,p,name,1,p.pos)
        p.cargo=""
        p.raw=False
    elif held(p,name)>=count:
        _lay(w,p,name,count,False)
        if not held(p,name):
            p.wear.pop(name,None)
        if name==PACK:
            limit(w,p)
    else:
        return False
    return True


def fits(p,stack):
    """Freier Platz für genau diesen Fund, einschließlich angebrochener Bündel."""
    name=stack.name
    if name in SWORDS:
        return int(not any(held(p,k) for k in SWORDS))
    if name in WORN:
        return int(not held(p,name))
    if name in MEAT:
        return int(not p.cargo and slots(p)<capacity(p))
    size=stack_size(name)
    return max(0,min(size,stack.count,(capacity(p)-slots(p))*size + (-held(p,name))%size))


def pickup(w,p,stack):
    """Höchstens einen Stapel aufnehmen, bei Saatgut und Faden zuerst Plätze auffüllen."""
    if not p.needs.alive or stack not in nearby(w,p):
        return False
    n=fits(p,stack)
    if not n:
        return False
    _take(w,stack,n)
    einpacken(p,stack,n)
    return True


def einpacken(p,stack,n):
    """Ein bereits auf freien Platz geprüftes Bündel vom Boden oder aus dem Lager übernehmen."""
    name=stack.name
    if name in MEAT:
        p.cargo=name
    else:
        if not held(p,name):
            p.wear.pop(name,None)
        if stack.wear:
            if held(p,name):
                p.spare_wear.setdefault(name,[]).append(stack.wear)
            else:
                p.wear[name]=stack.wear
        p.bag[name]+=n


def fetch(w,p,stack,auto,fail):
    """Für entfernte Stapel den normalen Weg zur Fundstelle benutzen."""
    if p.aboard or p.on_rock or p.carrying:
        return fail("Zum Aufheben erst an Land gehen und die Hände frei machen.")
    if stack not in w.ground or stack.area!=area(p) or (p.cave and p.depth!=stack.depth):
        return fail("Wähle eine Figur auf derselben Insel oder Minenebene.")
    if not fits(p,stack):
        return fail("Kein passender Platz frei. Mit I kannst du etwas ablegen.")
    if stack in nearby(w,p):
        return collect(w,p,stack)
    if not w.command(p,"Ziel",stack.pos,auto=auto):
        return False
    p.task,p.target,p.job="Aufheben",stack,"Holt "+stack.name
    return True


def collect(w,p,stack):
    if pickup(w,p,stack):
        w.log(f"{p.name} hebt {stack.name} auf.")
        return True
    if p.manual:
        w.log("Der Fund ist weg, außer Reichweite oder das Inventar ist voll.")
    return False


def scavenge(w,p):
    """Bei der nächsten Entscheidung einen nützlichen Fund in der Nähe mitnehmen."""
    if p.aboard or p.carrying or p.on_rock or p.inside or not w.ground:
        return
    hungry=p.needs.eaten<p.needs.required
    def priority(s):
        if s.name=="Futter" and hungry:
            return 0
        if s.name in WORN or s.name in SWORDS:
            return 1
        return 2 if s.name in DURABILITY else 3
    # Keine fremden Baustoffe stehlen und kein Lockfutter aus einem Gehege nehmen.
    candidates=[]
    location=area(p)
    for stacks in (w.unowned,p.piles):
        for s in stacks:
            if s.area!=location or math.dist(s.pos,p.pos)>18:
                continue
            if s.name in FEED and any(f.contains(s.pos) for f in w.fences):
                continue
            if s.name in MEAT and not (w.stores and w.fire_pos):
                continue
            if (s.name in DURABILITY and held(p,s.name)) or (s.name=="Futter" and not hungry):
                continue
            if any(q.task=="Aufheben" and q.target is s for q in w.people):
                continue
            if not fits(p,s) and s.name!="Futter":
                continue
            candidates.append(s)
    for s in sorted(candidates,key=priority):
        if s.name=="Futter" and not fits(p,s):
            # Nur tatsächlich erreichbares Essen rechtfertigt das Ablegen eines Werkzeugs.
            if s not in nearby(w,p) or not make_room(w,p,s):
                continue
        if pickup(w,p,s):
            w.log(f"{p.name} hebt {s.name} auf.")
            return


def make_room(w,p,stack):
    """Ein Fach freimachen, ohne den bisherigen Gegenstand zu verlieren."""
    if fits(p,stack):
        return True
    old=next((k for k in carried(p) if k not in (*SWORDS,*WORN)),None)
    if old is None:
        return False
    _lay(w,p,old,min(held(p,old),stack_size(old)),True)
    return bool(fits(p,stack))


def equip(w,p,name):
    """Werkzeug vor Ort wechseln. Kein Zugriff auf fremde Ausrüstung."""
    iron="Eisen"+name.removeprefix("Stein").lower()
    options=(iron,name) if iron in DURABILITY else (name,)
    if any(held(p,k) for k in options):
        return True
    if p.aboard or not p.needs.alive:
        return False
    stack=min((s for s in nearby(w,p) if s.name in options and s.owner in (p,None)),
              key=lambda s:(options.index(s.name),math.dist(p.pos,s.pos)),default=None)
    if not stack:
        return False
    if stack.name not in (*SWORDS,*WORN) and slots(p)>=capacity(p):
        if not make_room(w,p,stack):
            return False
    return pickup(w,p,stack)


def retrieve(w,p,name):
    """Ein deponiertes Werkzeug erst wieder holen, bevor ein neues gebaut wird."""
    if not p.staged[name] or held(p,name) or p.cargo or p.cave or p.forest or p.aboard:
        return False
    pile=min((s for s in p.piles if s.area=="Hauptinsel" and s.name==name),
             default=None,key=lambda s:math.dist(s.pos,p.pos))
    if not pile:
        return False
    dist=math.dist(p.pos,pile.pos)
    if dist<=REACH:
        return equip(w,p,name)
    if not p.needs.water or p.needs.eaten<p.needs.required:
        return False
    if dist>550 and (name not in ("Spitzhacke","Eisenspitzhacke","Schere")
                     or w.time%DAY+dist/LAND_SPEED+180>DAY-NIGHT):
        return False
    w.leave(p)
    w.go_land(p,"Holt "+name,pile.pos,"Werkzeug holen",pile)
    return True


def backpack(w,p):
    if p.aboard or not p.needs.alive or held(p,PACK) or not pay(w,p,{"Leder":3}):
        return False
    p.bag[PACK]+=1
    limit(w,p)
    w.log(p.name+" näht aus drei Leder einen Rucksack.")
    return True


def spare_coat(w,p,deposit=False):
    """Ein zusätzlicher Mantel kann zum Lager geliefert werden."""
    name="Winterkleidung"
    if held(p,name)>1:
        if deposit:
            p.bag[name]-=1
        return True
    if held(p,name) and p.staged[name]:
        for s in p.piles:
            if s.name==name and s.area==area(p):
                if deposit:
                    _take(w,s,1)
                return True
    return False


def release(w,p):
    """Beim Tod bleibt Ausgelagertes an Ort und Stelle und wird herrenlos."""
    p.bag.subtract(p.staged)
    p.freight.clear()
    for s in p.piles:
        if not p.bag[s.name]:
            p.wear.pop(s.name,None)
        s.owner=None
        w.unowned.append(s)
    p.piles.clear()
    p.staged.clear()


def mine_cart(w,p,depth):
    """Beim Aufstieg nur selbst gefördertes Gestein auf die nächste Ebene mitnehmen."""
    for s in p.piles:
        if s.area=="Mine" and s.depth==depth and s.name in ("Stein","Gold","Kohle","Eisen"):
            s.area=area(p)
            s.depth=p.depth
            s.pos=p.pos


def lower_supplies(p,depth):
    """Ein am Schacht bereitliegendes Fackelbündel mit der Lore absenken."""
    for s in p.piles:
        if (s.area=="Mine" and s.depth==depth and s.name=="Fackel"
                and math.dist(s.pos,p.pos)<=REACH):
            s.depth=p.depth
            s.pos=p.pos


def bait(w):
    return (s for s in w.ground if s.name in FEED and s.area=="Hauptinsel")


def eat_bait(w,stack):
    if stack not in bait(w):
        return False
    _take(w,stack,1)
    return True


def drop_food(w,p,pos):
    if not p.needs.alive or p.aboard or area(p)!="Hauptinsel":
        return False
    if held(p,"Futter"):
        p.bag["Futter"]-=1
    elif w.chest.food>=1:
        w.chest.food-=1
    else:
        return False
    _put(w,p,"Futter",1,pos)
    return True
