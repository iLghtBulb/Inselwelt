"""Beide Inseln, Forstwirtschaft und seltene Brände durch Blitzschlag."""
from collections import deque
from dataclasses import dataclass, field
import math

import waldinsel
from ausruestung import best, held, use
from inventar16 import inventory, pay
from insel import terrain, water
from regeln import calendar, DAY
from reiten import hit_mount
from werkstatt import Node

BRAND_CHANCE = .001
STUMP_TIME = 7 * DAY
LANDING = (989, 0)
OFFSHORE = (1175, 0)
OFFSET = 1840
WEST = (OFFSHORE[0]-OFFSET, 0)


def global_pos(point, forest):
    return (point[0]+OFFSET,point[1]) if forest else point


VOYAGE = ("Zur Küste","Einsteigen","Wartet an Bord","Mitfahrt","Auf See","Anlegen","An Land",
          "Aussteigen","Heim zum Steg","Sammelplatz")


def mature_time(now):
    """Gleicher Jahrestag zwei Kalenderjahre später, ggf. der letzte Tag des Jahres."""
    year, day, days, _ = calendar(int(now//DAY))
    following = 366 if (year+1)%4==0 else 365
    last = 366 if (year+2)%4==0 else 365
    return now + (days+following+min(0,last-day))*DAY


@dataclass
class Fire:
    pos: tuple
    forest: bool
    end: float
    hit: set = field(default_factory=set)


class Nature:
    def init_nature(self):
        self.forest_nodes=[Node((x,y),name,f) for x,y,name,f in waldinsel.trees()]
        self.fires=[]
        self.growing=[]
        self.new_trunks=()
        self.stumps=deque()
        self.forge=None

    def leave_stump(self,tree):
        # Bei gleicher Liegezeit genügt die Reihenfolge der Fällungen.
        tree.depleted=True
        tree.stump_until=self.time+STUMP_TIME
        self.stumps.append(tree)

    def wear_out(self,p,tool):
        if tool and use(p,tool):
            self.log(f"{p.name} · {tool} kaputt")

    def protect(self,p):
        if p.horse:
            hit_mount(self,p)
            return True
        if held(p,"Eisenpanzer"):
            self.log(p.name+" ist durch den Panzer geschützt.")
            self.wear_out(p,"Eisenpanzer")
            return True
        return False

    def lightning(self):
        if self.random.random()>=BRAND_CHANCE:
            return
        trees=[(n,island) for island,group in ((False,self.nodes),(True,self.forest_nodes))
               for n in group if n.kind=="Holz" and not n.depleted]
        if trees:
            n,island=self.random.choice(trees)
            self.leave_stump(n)
            self.fires.append(Fire(n.pos,island,self.time+75))
            self.revision+=1
            self.log("Blitzschlag · Brand auf der "+("Waldinsel!" if island else "Hauptinsel!"))

    def nature_tick(self):
        changed=False
        while self.stumps and self.stumps[0].stump_until<=self.time:
            tree=self.stumps.popleft()
            if tree.stump_until:
                # Nur der sichtbare Rest verschwindet. Es gibt kein neues Holz.
                tree.stump_until=0
                changed=True
        if changed:
            self.revision+=1
        if self.growing and self.growing[0].matures<=self.time:
            while self.growing and self.growing[0].matures<=self.time:
                plant=self.growing.pop(0)
                plant.name="tree"+str(self.random.randrange(3))
                plant.matures=0
                if any(plant is n for n in self.nodes):
                    from tierwege import new_trunk
                    new_trunk(self,plant)
                self.revision+=1
                self.log("Ein Baum ist nach zwei Jahren ausgewachsen.")
        for fire in self.fires[:]:
            if fire.end<=self.time:
                self.fires.remove(fire)
                self.log("Der Waldbrand ist erloschen.")
                continue
            for p in self.people:
                if not p.needs.alive or p.cave or p.forest!=fire.forest or p.name in fire.hit:
                    continue
                if math.dist(p.pos,fire.pos)<21:
                    fire.hit.add(p.name)
                    if not self.protect(p):
                        p.needs.hurt()
                        if p.needs.alive:
                            self.log(p.name+" verliert ein Herz im Feuer.")
                        else:
                            self.death(p,"Waldbrand")

    def planting_site(self,p):
        x,y=p.pos
        if any(s.forest==p.forest and abs(x-s.center[0])<63 and abs(y-s.center[1])<55
               for s in self.cemeteries):
            return False
        if any(g.forest==p.forest and not g.cave and math.dist(g.pos,p.pos)<14 for g in self.graves):
            return False
        if p.forest:
            return waldinsel.land(*p.pos)
        return terrain(*p.pos) in ("Grasland","Wiese","Wald","Hügel") and all(
            math.dist(p.pos,pt)>18 for pt in [self.chest_pos,self.fire_pos,self.forge,
                                               *(h.pos for h in self.houses)] if pt)

    def can_plant(self,p):
        nodes=self.forest_nodes if p.forest else self.nodes
        return self.date[3]!="Winter" and self.planting_site(p) and not any(
            not n.depleted and not n.cave and math.dist(n.pos,p.pos)<12 for n in nodes)

    def plant(self,p):
        if not self.can_plant(p) or not pay(self,p,{"Samen":1}):
            self.log("Hier ist kein Platz zum Pflanzen.")
            return
        nodes=self.forest_nodes if p.forest else self.nodes
        sapling=Node(p.pos,"sapling",.85,matures=mature_time(self.time))
        # Beim Nachpflanzen entfällt auch der spätere Kartenwechsel für den Stumpf.
        keep=[]
        for n in nodes:
            if n.depleted and n.kind=="Holz" and math.dist(n.pos,p.pos)<12:
                n.stump_until=0
            else:
                keep.append(n)
        nodes[:]=keep
        nodes.append(sapling)
        self.growing.append(sapling)
        self.growing.sort(key=lambda t:t.matures)
        self.wear_out(p,best(p,"Hacke"))
        self.revision+=1
        self.learn(p,"Pflanzen")
        self.log(p.name+" pflanzt einen Baum · 2 Jahre")

    def forest_action(self,p,action,point,auto,fail):
        if action in ("Waldinsel","Heimfahrt"):
            if p.forest != (action=="Heimfahrt"):
                return fail("Die Figur ist schon auf dieser Insel.")
            return self.board_for(p,action,point,auto,fail)
        elif action=="Pflanzen":
            if self.date[3]=="Winter":
                return fail("Der Winterboden ist gefroren.")
            if not inventory(self,p)["Samen"]:
                return fail("Fälle zuerst einen Baum für Samen.")
            if not self.can_plant(p):
                return fail("Braucht freien Boden oder einen Stumpf.")
            self.leave(p)
            p.go("Pflanzt Baum",p.pos,action)
        elif action in ("Angreifen","Saatgut"):
            return self.camp_command(p,action,auto,fail)
        elif action in ("Holz","Ziel"):
            node=None
            if action=="Holz":
                choices=[n for n in self.forest_nodes if n.kind=="Holz" and not n.depleted
                         and not any(q is not p and q.target is n for q in self.people)]
                if not choices:
                    return fail("Kein Baum zum Fällen übrig.")
                node=min(choices,key=lambda n:math.dist(p.pos,n.pos))
                point=node.pos
            if not point or not waldinsel.land(*point):
                return fail("Haie im Meer. Nutze die Rückfahrt.")
            path=waldinsel.route(p.pos,point)
            if not path and math.dist(p.pos,point)>.01:
                return fail("Kein Weg an Land.")
            p.go("Sammelt Holz" if node else "Unterwegs",point,action,node,path[:-1])
        else:
            return fail("Dafür zur Hauptinsel zurückfahren.")
        p.manual=not auto
        return True

    def landed(self,p):
        if p.forest:
            p.trip_wood=p.bag["Holz"]
            self.learn(p,"Waldinsel")
            self.report_camp(p)
            self.log(p.name+" erreicht die Waldinsel.")
            if self.council.stage=="Überfahrt" and p in self.council.crew:
                # Erst nach dem Aussteigen am Steg sammeln.
                p.go("Zum Sammelplatz",waldinsel.DOCK,"Sammelplatz")
        elif self.on_sand(p):
            self.learn(p,"Sandinsel")
            self.log(p.name+" erreicht die Sandinsel.")
        else:
            self.log(p.name+" ist zurück auf der Hauptinsel.")
        if p.after_sailing:
            dest,p.after_sailing=p.after_sailing,None
            self.command(p,"Ziel",dest,auto=not p.manual)

    def forest_decision(self,p):
        if p.role==2 and not p.mind.knows("Weizensamen") and self.seeds_left and self.command(p,"Saatgut",auto=True):
            return
        if (p.needs.water and p.needs.eaten>=p.needs.required and
                self.time%DAY < DAY-250 and p.bag["Holz"]<=p.trip_wood):
            if self.command(p,"Holz",auto=True):
                return
        boat=self.boat_for(p,mode="Heimfahrt")
        if boat and p in boat.visitors and not boat.driver and not self.boarding(boat):
            partner=next((q for q in boat.visitors if q is not p and q.forest and q.needs.alive and
                          not q.manual and not q.aboard),None)
            # Zwischen zwei Arbeiten ist die Aufgabe kurz leer. Erst wenn beide
            # fertig sind, die Plätze für den gemeinsamen Rückweg reservieren.
            if partner and partner.task!="Heimweg bereit":
                p.go("Wartet auf "+partner.name,task="Heimweg bereit")
                p.wait=5
                return
            if partner and not self.command(partner,"Heimfahrt",auto=True):
                p.wait=5
                return
        if not self.command(p,"Heimfahrt",auto=True):
            p.wait=15
