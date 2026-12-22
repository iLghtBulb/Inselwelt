"""Das Zeltlager am Vulkan, Treffer und Gespräche der Inselbewohner."""
from collections import Counter, deque
from dataclasses import dataclass, field
import math
from random import Random

import waldinsel
import wege
from regeln import DAY, GUARD_SPEED


def damage(weapon):
    if weapon == "Eisenschwert":
        return 1.5
    return 1 if weapon.startswith("Eisen") or weapon == "Bogen" else .5


@dataclass(eq=False)
class Guard:
    home: tuple
    weapon: str
    hp: float = 2
    strike: float = 0
    pos: tuple = field(init=False)
    goal: tuple | None = None
    tree: object = None
    bag: Counter = field(default_factory=Counter)
    task: str = "Wache"
    until: float = 0
    next_wood: float = 0
    facing_left: bool = False
    fighting: bool = False
    dropped: bool = False
    waypoints: list = field(default_factory=list)

    def __post_init__(self):
        self.pos=self.post

    @property
    def post(self):
        return self.home[0], self.home[1]+24

    @property
    def job(self):
        return "Kämpft" if self.fighting else self.task

    def walk(self,dt,world):
        x,y=self.pos
        dx,dy=self.goal[0]-x,self.goal[1]-y
        dist=math.hypot(dx,dy)
        step=dt*GUARD_SPEED
        self.facing_left=dx<0
        dest=(x+dx*step/dist,y+dy*step/dist) if dist>step else self.goal
        path=wege.detour(world,self.pos,dest,self.goal,True,self.task=="Zum Baum")
        if path is not None:
            if path:
                self.goal=path[0]
                self.waypoints=path[1:]+self.waypoints
            else:
                self.waypoints.clear()
                self.task,self.tree,self.goal="Wache",None,None
            return
        # Die Wachen laufen zufällig um ihre Zelte. Nur ihre Wege zu Arbeitszielen zählen.
        if self.task!="Patrouille":
            world.trails.walk(self,self.pos,dest,min(step,dist),True)
        self.pos=dest
        if dist<=step:
            self.goal=self.waypoints.pop(0) if self.waypoints else None


class Camp:
    def init_camp(self):
        self.guards = [Guard(pt, "Axt" if i%2==0 else "Schwert",next_wood=650+i*100)
                       for i,pt in enumerate(waldinsel.TENTS)]
        # Eigener Zufall für Patrouillen, ohne den Wetter- oder Jagdverlauf zu ändern.
        self.guard_random=Random(0)
        self.guard_random.setstate(self.random.getstate())
        self.seeds_left = 4
        self.next_request=0
        self.messages = deque(maxlen=150)
        self.say(self.people[0],"Ich habe Durst. Sieht jemand Wasser?")
        self.say(self.people[1],"Ich schaue mich um und gebe euch Bescheid.")

    def nearby_tree(self,g):
        # Vom eigenen Zelt zum Waldrand. Der Weg vom Steg zur Saat bleibt frei.
        x,y=g.post
        choices=(n for n in self.forest_nodes
                 if not n.depleted and n.kind=="Holz" and math.dist(n.pos,g.post)<185
                 and (n.pos[0]-x)*x>0 and n.pos[1]>=y-10
                 and not any(p.target is n for p in self.people)
                 and not any(q.hp>0 and q.tree is n for q in self.guards))
        return min(choices,key=lambda n:math.dist(n.pos,g.post),default=None)

    def patrol(self,g,dt):
        if g.goal is not None:
            g.walk(dt,self)
            if g.goal is None:
                if g.task=="Zum Baum":
                    g.task="Fällt Baum"
                    g.until=self.time+(5 if g.weapon=="Axt" else 16)
                else:
                    g.task="Wache"
                    g.until=self.time+self.guard_random.randint(4,16)
            return
        if self.time<g.until:
            return
        if g.task=="Fällt Baum":
            # Gemeinsamer endlicher Wald. Ein bereits anvisierter Baum hat Vorrang
            # für den Bewohner, auch wenn dieser erst nach der Wache loslief.
            if not g.tree.depleted and not any(p.target is g.tree for p in self.people):
                self.leave_stump(g.tree)
                self.revision+=1
                g.bag["Holz"]+=self.guard_random.randint(4,7)
                g.bag["Samen"]+=1
            g.tree=None
            g.task,g.goal="Zum Zelt",g.post
            return
        if g.bag["Samen"]<2 and self.time>=g.next_wood:
            g.next_wood=self.time+3*DAY
            g.tree=self.nearby_tree(g)
            if g.tree:
                g.task,g.goal="Zum Baum",g.tree.pos
                return
        x,y=g.post
        side=-1 if x<0 else 1
        g.task="Patrouille"
        g.goal=(x+side*self.guard_random.randint(0,68), y+self.guard_random.randint(0,36))

    def guard_tick(self,dt):
        visitors=[p for p in self.people if p.forest and not p.aboard and p.needs.alive]
        for g in self.guards:
            if g.hp<=0:
                continue
            for p in visitors:
                # Wer angegriffen wird, stellt sich dem Gegner. Die übrigen Wachen
                # verteidigen weiterhin nur ihre unmittelbare Umgebung.
                reach=20 if p.task=="Angreifen" and p.target is g else 9
                if math.dist(p.pos,g.pos)<=reach:
                    g.fighting=True
                    g.facing_left=p.pos[0]<g.pos[0]
                    break
            else:
                g.fighting=False
                self.patrol(g,dt)
        for p in visitors:
            if p.task=="Angreifen" and p.goal is not None and not p.waypoints:
                p.goal=p.target.pos

    def say(self,p,text):
        self.messages.appendleft((self.time,p.name,p.color,text))

    def share(self,p,name):
        """Erste Entdeckungen weitererzählen. Andere übernehmen die Information."""
        news = {
            "Trinkwasser":"Am Bach können wir direkt vom Ufer trinken.",
            "Feuer":"Das Feuer brennt. Bringt das Fleisch her!",
            "Kiste":"Die Kiste steht. Hier können wir unser Essen lagern.",
            "Schilf":"Am See wächst Schilf. Ich nehme welches für unser Dach mit.",
            "Weizensamen":"Ich habe Weizensamen bei den Zelten gefunden!",
            "Ofen":"Der Ofen ist heiß. Wir können jetzt Brot backen.",
            "Brunnen":"Der Brunnen ist fertig. Der Weg zum Wasser ist jetzt kürzer.",
            "Brot":"Frisches Brot ist im Lager!",
            "Iglu":"Ich habe ein Iglu gebaut. Hier ist Platz zum Ausruhen.",
            "Haus":"Der Bau läuft. In fünf Tagen ist das Haus fertig.",
            "Boot":"Das Boot ist bereit. Ich erkunde die andere Küste.",
            "Schmiede":"Die Schmiede steht. Wir können Eisen verarbeiten.",
            "Säen":"Der Weizen ist gesät. Ich schaue im nächsten Spätsommer nach.",
            "Ernten":"Die erste Ernte ist eingebracht!",
            "Mais sammeln":"Auf der Südwiese wächst Mais. Einen Kolben hebe ich für die Aussaat auf.",
            "Mais entkörnen":"Aus einem rohen Kolben bekomme ich zwanzig Samen.",
            "Mais säen":"Der Mais ist gesät. Er wird im nächsten Spätsommer reif.",
            "Kessel":"Ich habe einen Kessel geschmiedet. Jetzt können wir Mais mit Wasser kochen.",
            "Mais kochen":"Im Lager gibt es gekochten Mais!",
            "Ente":"Auf dem See schwimmen Enten.",
            "Leder":"Ich habe bei der Jagd Leder gewonnen.",
            "Sattel":"Aus drei Stück Leder habe ich einen Sattel gemacht.",
            "Reiten":"Ich reite jetzt. So komme ich auf der Insel schneller voran.",
        }
        if name not in news or name in p.mind.learned:
            return
        self.say(p,news[name])
        for q in self.people:
            if q is not p and q.needs.alive:
                if name=="Trinkwasser":
                    q.mind.learned.add(name)
                elif name=="Weizensamen":
                    q.mind.learned.add("Saat gefunden")
                elif name=="Feuer" and q.cargo:
                    self.say(q,"Ich bringe die Beute zum Feuer.")

    def ask_food(self,p,alive):
        if self.time < self.next_request:
            return
        self.next_request=self.time+DAY/2
        for q in sorted(alive,key=lambda q:q.personality.teamwork,reverse=True):
            if q is p or q.manual or q.cave or q.forest or q.aboard:
                continue
            if q in self.council.crew:
                continue
            if q.task=="Jagd" or q.cargo:
                self.say(p,"Wer kümmert sich um das Essen?")
                self.say(q,"Ich bin schon dran. Wir treffen uns am Lager.")
                return
            if q.weapon and not q.work and q.task in ("Ausruhen","Erkunden","Zum Vorrat",""):
                for kind in ("Kuh","Schaf","Ente"):
                    if self.count(kind)>2 and self.command(q,kind,auto=True):
                        self.say(p,"Wir brauchen Essen. Kann jemand jagen gehen?")
                        self.say(q,"Ich übernehme die Jagd. Wartet am Lager.")
                        return

    def camp_command(self,p,action,auto,fail):
        if auto and self.ki is not None:
            c=self.council
            # Die Abwehr eines tatsächlichen Treffers läuft separat in camp_tick.
            if action=="Angreifen" and (c.stage!="Angriff" or p not in c.crew):
                return fail("Dafür fehlt ein gemeinsamer Angriffsbeschluss.")
            if action=="Saatgut" and c.stage=="Umgehen":
                return fail("Der Inselrat meidet das Zeltlager.")
        if action=="Angreifen":
            if not p.weapon:
                return fail("Dafür fehlt eine Waffe.")
            living=[g for g in self.guards if g.hp>0]
            if not living:
                return fail("Es ist kein Barbar mehr im Dorf.")
            guard=min(living,key=lambda g:math.dist(g.pos,p.pos))
            dest=guard.pos
            job="Greift an"
        else:
            if not self.seeds_left:
                return fail("Das Saatgut ist aufgebraucht.")
            guard=None
            dest=waldinsel.VILLAGE
            job="Sucht Weizensamen"
        path=waldinsel.route(p.pos,dest)
        if not path and math.dist(p.pos,dest)>.01:
            return fail("Kein Weg zum Lager.")
        p.go(job,dest,action,guard,path[:-1])
        p.manual=not auto
        return True

    def camp_done(self,p,task,t):
        if task=="Saatgut":
            if self.seeds_left:
                self.seeds_left-=1
                p.bag["Weizensamen"]+=50
                self.learn(p,"Weizensamen")
                self.log(p.name+" findet 50 Weizensamen.")
            return
        if t.hp<=0 or not p.weapon:
            return
        t.hp=max(0,t.hp-damage(p.weapon))
        self.wear_out(p,p.weapon)
        if not t.hp:
            self.guard_death(t,p)
        elif p.weapon:
            p.go("Kämpft",t.pos,task,t)

    def camp_tick(self,p):
        if not p.forest or p.aboard:
            p.in_geyser=False
            return
        hot=math.dist(p.pos,waldinsel.GEYSER)<=14
        if hot and not p.in_geyser:
            p.needs.hurt()
            if not p.needs.alive:
                self.death(p,"Geysir")
                return
            self.log(p.name+" verliert ein Herz im Geysir.")
            self.say(p,"Vorsicht, der Geysir ist kochend heiß!")
        p.in_geyser=hot
        for g in self.guards:
            if g.hp<=0 or math.dist(p.pos,g.pos)>9:
                continue
            if not g.strike:
                g.strike=self.time+3
            if g.strike<=self.time:
                g.strike=self.time+6
                if not self.protect(p):
                    self.council.injured=True
                    p.needs.hurt()
                    if not p.needs.alive:
                        self.death(p,"Barbar")
                        return
                    self.log(f"{p.name} · Barbar trifft mit {g.weapon} · −1 Herz")
                if not p.manual and p.weapon and p.task!="Angreifen":
                    p.go("Verteidigt sich",g.pos,"Angreifen",g)
