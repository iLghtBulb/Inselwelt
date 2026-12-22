"""Fjordlands Bewohner. Nur die Umgebung einer Kamera oder eines Reisenden auswerten."""
from dataclasses import dataclass
from functools import lru_cache
import math
import random

import festland as land
from regeln import DAY, LAND_SPEED, calendar, phase, BEWEGUNG
from kampf import damage
from inventar16 import limit

PORT=(land.KAP-207,0)
FARM=land.punkt(-3100,-1000)
CAMP=land.punkt(-1500,-1200)
SITES=(
    ("Ostkap",PORT,"Hafen der Küstenleute"),
    ("Weidenhof",FARM,"Rinder, Schafe und Mais"),
    ("Bisonsteppe",land.punkt(-900,900),"Wildpferde und Bisons"),
    ("Beerenwald",land.punkt(-3100,-1400),"Wölfe und Bären"),
    ("Wolkengrat",land.punkt(-4870,-590),"Bergziegen"),
    ("Goldwüste",land.punkt(-2800,930),"Dünen und Kakteen"),
    ("Blausee",land.punkt(-1720,-835),"Enten und Wasservögel"),
    ("Nordwald",land.punkt(-2600,-1800),"Taiga und Bären"),
    ("Rotfels",CAMP,"Barbarenlager"),
)
# Angriffstempo in m/s, Treffer in Herzen und eigene Lebenspunkte.
DANGERS={"Wolf":(2.7*BEWEGUNG,1,1.5),"Bär":(1.35*BEWEGUNG,2,4),"Barbar":(2.1*BEWEGUNG,1,2)}
HERDS={land.GRAS:("Kuh","Schaf","Pferd"),land.STEPPE:("Bison","Pferd"),
       land.BERG:("Ziege",),land.SCHNEE:("Ziege",),land.SEE:("Ente",),
       land.WALD:("Wolf","Bär"),land.TAIGA:("Bär","Wolf")}
CELL=500
# Auch außerhalb der Atlasorte sind Siedlungen über mehrere Regionen verstreut.
VILLAGES=(("Küstenleute",PORT,False),("Weidenvolk",FARM,False),("Rotfels",CAMP,True),
          ("Waldwacht",(land.KAP-1485,316),True),("Birkental",(land.KAP-5100,-265),False),
          ("Farnhain",land.punkt(-3450,15),False),("Steinlager",land.punkt(-4200,1600),True),
          ("Silberweide",land.punkt(-5500,1020),False),("Ebenholz",land.punkt(-2350,1770),False),
          ("Nordlager",land.punkt(-2150,-2150),True),("Weißklee",land.punkt(-940,-290),False))


@dataclass(frozen=True)
class Local:
    kind:str
    pos:tuple
    phase:float=0.
    size:float=1.

    def at(self,time):
        x,y=self.pos
        time*=BEWEGUNG
        if self.kind=="Vogel":
            return x+100*math.sin(time*.057+self.phase),y+53*math.cos(time*.08+self.phase)
        if self.kind not in ANIMALS:
            return self.pos
        angle=time*.037+self.phase
        r=9 if self.kind=="Ente" else 16
        pt=(x+r*math.cos(angle),y+r*.6*math.sin(1.6*angle))
        if self.kind=="Ente":
            return pt if land.biome(*pt)==land.SEE else self.pos
        return pt if land.biome(*pt) not in (land.WASSER,land.SEE) else self.pos


ANIMALS={kind for kinds in HERDS.values() for kind in kinds}|{"Vogel","Barbar"}


@dataclass
class Chase:
    pos:tuple
    hp:float
    attack:float=0
    last:float=0


@dataclass
class Village:
    name:str
    pos:tuple
    hostile:bool
    day:int=0
    cattle:int=4
    grain:int=40
    harvests:int=0

    def progress(self,day):
        if self.hostile or day<=self.day:
            return
        # Auf dem Kontinent bewirtschaften Bauern mehrere zeitversetzt gesäte Felder.
        year,today,*_=calendar(day)
        crops=year-1+int(today>=160)-self.harvests
        births=day//75-self.day//75
        self.harvests+=crops
        self.grain+=crops*40
        self.cattle=min(9,self.cattle+births)
        self.day=day


def init(w):
    w.villages=[Village(*entry) for entry in VILLAGES]
    w.chases={}
    w.picked={}
    w.gifts={}


def dawn(w):
    for v in w.villages:
        v.progress(int(w.time//DAY))
    w.picked.clear()
    w.gifts.clear()


@lru_cache(maxsize=384)
def region(i,j):
    """Stabile, wiederauffindbare Gruppen, unabhängig von Zoom und Blickrichtung."""
    rng=random.Random((i*7302011+j*9311339)^39107)
    x,y=i*CELL,j*CELL
    result=[]
    if x>=land.KAP or x<-8_001_000 or abs(y)>5_001_000:
        return ()
    towns=[c for _,c,_ in VILLAGES if abs(c[0]-x)<CELL+160 and abs(c[1]-y)<CELL+160]
    def blocked(pt):
        return any(abs(pt[0]-c[0])<155 and abs(pt[1]-c[1])<115 for c in towns)
    def add(kind,pt,size=1.):
        result.append(Local(kind,pt,rng.random()*math.tau,size))
    for k in range(125):
        pt=x+rng.random()*CELL,y+rng.random()*CELL
        code=land.biome(*pt)
        if not code or blocked(pt):
            continue
        if k<2:
            add("Vogel",pt)
        if code==land.SEE:
            continue
        if code in (land.WALD,land.TAIGA):
            kind=rng.choice(("Tanne","Tanne","Baum","Baum","Baum","Beeren","Fels"))
        elif code==land.SAND:
            if k>10: continue
            kind=rng.choice(("Kaktus","Fels"))
        elif code in (land.BERG,land.SCHNEE):
            if k>30: continue
            kind="Fels" if k%4 else "Tanne"
        elif code in (land.GRAS,land.STEPPE):
            if k>(27 if code==land.GRAS else 9): continue
            kind=rng.choice(("Baum","Blumen","Gras","Gras","Fels"))
        else:
            continue
        add(kind,pt,rng.uniform(.68,1.16))
    for k in range(2):
        x0,y0=x+rng.uniform(80,420),y+rng.uniform(80,420)
        code=land.biome(x0,y0)
        if code not in HERDS or blocked((x0,y0)):
            continue
        kind=rng.choice(HERDS[code])
        if kind in DANGERS:
            if k==1 or rng.random()>.48 or math.dist((x0,y0),PORT)<360:
                continue
        for n in range(1 if kind in DANGERS else rng.randint(2,5)):
            pt=(x0+43*(n-1),y0+rng.uniform(-42,42))
            if land.biome(*pt)==code and not blocked(pt):
                add(kind,pt,rng.uniform(.8,1.1))
    # Im Atlas führen feste Ziele zu charakteristischen Herden und Pflanzen.
    for index,kinds in ((2,("Bison","Bison","Bison","Pferd","Pferd")),
                        (3,("Wolf","Beeren","Bär")),(4,("Ziege",)*4),
                        (5,("Kaktus",)*3),(6,("Ente",)*4),(7,("Bär","Beeren"))):
        cx,cy=SITES[index][1]
        if cx//CELL==i and cy//CELL==j:
            for n,kind in enumerate(kinds):
                add(kind,(cx+(n-(len(kinds)-1)/2)*70,cy+(-1)**n*31))
            add("Vogel",(cx+32,cy-80))
    for _,center,hostile in VILLAGES:
        if hostile and center[0]//CELL==i and center[1]//CELL==j:
            for dx,dy in ((-78,20),(70,0),(-5,66)):
                add("Barbar",(center[0]+dx,center[1]+dy))
    return tuple(result)


def around(pos,rx,ry):
    x,y=pos
    for i in range(math.floor((x-rx-180)/CELL),math.floor((x+rx+180)/CELL)+1):
        for j in range(math.floor((y-ry-180)/CELL),math.floor((y+ry+180)/CELL)+1):
            for obj in region(i,j):
                if abs(x-obj.pos[0])<=rx+130 and abs(y-obj.pos[1])<=ry+130:
                    yield obj


def visitor(p):
    return p.pos[0]<=land.KAP and not p.aboard and not p.cave and not p.forest


def nearest(w,p):
    return next((v for v in w.villages if not v.hostile and math.dist(v.pos,p.pos)<250),None)


def activity(w,p):
    v=nearest(w,p)
    if v:
        p.needs.drink("Brunnen")
        p.needs.eat(p.needs.required-p.needs.eaten)
        if p.name not in w.gifts and math.dist(p.pos,v.pos)<95 and v.grain:
            v.grain-=1
            p.bag["Mais"]+=1
            w.gifts[p.name]=True
            limit(w,p,"Mais")
            w.log(f"{p.name} erhält einen Maiskolben von den Bauern.")
    for o in neighborhood(*sector(p.pos),False):
        if o.kind=="Beeren" and o not in w.picked and math.dist(p.pos,o.pos)<14 and p.needs.eaten<5:
            w.picked[o]=True
            p.needs.eat(.25)
            p.job="Nascht Waldbeeren"


def command(w,p,action,point,auto,fail):
    if not visitor(p):
        if action=="Ziel" and point and point[0]<=land.KAP:
            return fail("Für Fjordland im Atlas die Überfahrt wählen.")
        return None
    if action=="Auto":
        p.manual=False
        p.go("Erkundet Fjordland")
        return True
    if action in ("Anziehen","Ausziehen","Schlafen"):
        return w.rest_command(p,action,auto,fail)
    if action=="Ziel" and point and land.biome(*point) not in (land.WASSER,land.SEE):
        p.go("Erkundet Fjordland",point,"Streifzug")
        p.manual=not auto
        return True
    if action=="Beeren":
        berries=[o.pos for o in around(p.pos,500,500) if o.kind=="Beeren" and o not in w.picked]
        if berries:
            p.go("Sucht Beeren",min(berries,key=lambda pt:math.dist(pt,p.pos)),"Streifzug")
            return True
    return fail("In Fjordland per Rechtsklick wandern. Am Ostkap über den Atlas zurückfahren.")


def decide(w,p):
    if phase(w.time)[0]=="Nacht":
        p.go("Schläft")
        p.wait=DAY-w.time%DAY
        return
    v=nearest(w,p)
    if v:
        x,y=v.pos
        if p.name not in w.gifts:
            pt=x+18,y+42
        else:
            pt=x+w.random.uniform(-58,62),y+w.random.uniform(10,75)
    else:
        pt=p.pos[0]+w.random.uniform(-80,80),p.pos[1]+w.random.uniform(-80,80)
    if land.biome(*pt) in (land.WASSER,land.SEE):
        p.go("Rastet")
        p.wait=30
        return
    p.go("Besucht "+v.name if v else "Erkundet Fjordland",pt,"Streifzug")


def approach(a,b,step):
    dx,dy=b[0]-a[0],b[1]-a[1]
    d=math.hypot(dx,dy)
    return b if d<=step else (a[0]+step*dx/d,a[1]+step*dy/d)


def sector(pos):
    return int(pos[0]//100),int(pos[1]//100)


@lru_cache(maxsize=256)
def neighborhood(i,j,danger):
    """Ein Läufer bleibt einige Sekunden im selben 100-Meter-Quadrat."""
    return tuple(o for o in around((i*100+50,j*100+50),150,150)
                 if (o.kind in DANGERS if danger else o.kind=="Beeren"))


def hunt(w,p,dt):
    # Pro Raubtier nur ein Bewegungsschritt, auch bei zwei Reisenden.
    known=set(neighborhood(*sector(p.pos),True))
    known.update(o for o,state in w.chases.items() if state.hp>0 and math.dist(state.pos,p.pos)<130)
    for o in sorted(known,key=lambda a:a.pos):
        state=w.chases.get(o)
        pos=state.pos if state else o.at(w.time)
        if math.dist(pos,p.pos)>95 or state and (state.hp<=0 or state.last==w.time):
            continue
        speed,hit,hp=DANGERS[o.kind]
        if not state:
            state=w.chases[o]=Chase(pos,hp,last=-1)
        state.last=w.time
        nextpos=approach(pos,p.pos,speed*dt)
        if land.biome(*nextpos) not in (land.WASSER,land.SEE):
            state.pos=nextpos
        d=math.dist(state.pos,p.pos)
        if not p.manual and not p.weapon and d<65:
            dx,dy=p.pos[0]-pos[0],p.pos[1]-pos[1]
            p.go("Flieht vor "+o.kind,approach(p.pos,(p.pos[0]+dx*100,p.pos[1]+dy*100),75),"Streifzug")
        if w.time<state.attack or d>(28 if p.weapon=="Bogen" else 4):
            continue
        state.attack=w.time+4
        if p.weapon:
            state.hp-=damage(p.weapon)
            w.wear_out(p,p.weapon)
            if state.hp<=0 or d>4:
                continue
        if not w.protect(p):
            p.needs.hearts=max(0,p.needs.hearts-hit)
            if not p.needs.alive:
                w.death(p,o.kind)
                return


def move(w,p,dt):
    hunt(w,p,dt)
    if not p.needs.alive:
        return
    if not p.goal:
        p.wait-=dt
        if p.wait<=0 and not p.manual:
            decide(w,p)
    if p.goal:
        dest=approach(p.pos,p.goal,LAND_SPEED*dt)
        if land.biome(*dest) in (land.WASSER,land.SEE):
            p.go("Am Ufer")
        else:
            p.facing_left=dest[0]<p.pos[0]
            distance=math.dist(p.pos,dest)
            p.distance+=distance
            w.trails.walk(p,p.pos,dest,distance)
            p.pos=dest
            if dest==p.goal and p.task=="Aufheben":
                w.arrive(p)
            elif dest==p.goal:
                p.go("Rastet")
                p.wait=15
    activity(w,p)


def describe(world,cam,mouse,where):
    if where[0]>land.KAP:
        return None
    for rect,text in reversed(cam.wild_boxes):
        if rect.collidepoint(mouse):
            return text
    code=land.biome(*where)
    return "Fjordland · "+land.NAMEN[code] if code else None
