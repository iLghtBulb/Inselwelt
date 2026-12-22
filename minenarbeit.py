"""Abbau, Beleuchtung und Rückwege. Ein Auftrag darf nur beleuchtete Stellen ansteuern."""
import math
import random

import hoehle
from ausruestung import best
from inventar16 import inventory, limit, pay
from bergbau import LEVELS, Mine
from regeln import phase
from werkstatt import Node


MINING = ("Stein", "Kohle", "Eisen", "Gold")
ORE_SECONDS = {"Kohle": 120, "Eisen": 180, "Gold": 300}
VEIN_NAMES = {"Kohle": "Kohleflöz", "Eisen": "Eisenader", "Gold": "Goldader"}
TASKS = ("Wand", "Schacht", "Hinab", "Hinauf", "Aufstellen", "Fund", "Rückweg")


class Mining:
    def init_mine(self, seed):
        self.mine=Mine(seed,self.graves)
        self.torches=[]
        rng=random.Random(seed)
        # Alle losen Brocken liegen von Anfang an fest. Das Erz in den Wänden ist verborgen.
        for i,pt in enumerate(hoehle.MINES):
            image = "iron" if i in (0,4,10,14,18) else ("coal" if i in (3,7,9,13,16) else "rock")
            self.nodes.append(Node(pt,image,.8,True))
        self.nodes.extend([Node((-18,112),"coal",.88,True),Node((16,103),"iron",.82,True),
                           Node((-26,131),"rock",.72,True)])
        self.entrance_nodes=[n for n in self.nodes if n.cave]
        for node in self.entrance_nodes:
            if node.kind in ORE_SECONDS:
                node.remaining=rng.randint(2,4)

    def exposed(self,depth):
        floor=self.mine.floors[depth]
        nodes=list(floor.veins.values())
        if depth==0:
            nodes.extend(self.entrance_nodes)
        return [n for n in nodes if not n.depleted and floor.lit(*n.pos)]

    def mine_command(self,p,action,point,auto,fail):
        floor=self.mine.floors[p.depth]
        if action in (*MINING,"Fund","Wand","Schacht") and not best(p,"Spitzhacke"):
            return fail("Zum Abbauen fehlt eine Spitzhacke.")
        def walk(label,task,dest,target=None):
            path=floor.route(p.pos,dest)
            if not path and math.dist(p.pos,dest)>.01:
                return False
            p.go(label,dest,task,target,path[:-1])
            return True

        if action in MINING or action=="Fund":
            nodes=[n for n in self.exposed(p.depth) if action=="Fund" or n.kind==action]
            nodes.sort(key=lambda n:math.dist(n.pos,point or p.pos))
            if point is not None:
                # Ein gezielter Auftrag darf nicht auf den Nachbarblock ausweichen.
                nodes=nodes[:1] if nodes and math.dist(nodes[0].pos,point)<=5 else []
            for node in nodes:
                if p.task=="Fund" and p.target is node:
                    return True  # Ein zweiter Klick darf die Abbauzeit nicht zurücksetzen.
                if any(q.target is node and q is not p for q in self.people):
                    if point is not None:
                        return fail("Hier baut bereits jemand ab.")
                    continue
                if walk("Baut "+node.kind+" ab","Fund",node.pos,node):
                    return True
            return fail("Kein erreichbarer Fund im Licht.")
        if action=="Ziel":
            if point is None or not floor.lit(*point):
                return fail("Dort fehlt Licht. Fackel aufstellen.")
            if not floor.walkable(*point):
                return fail("Hier ist kein freier Boden.")
            return walk("Im Stollen","Ziel",point) or fail("Kein Weg im Licht.")
        if action=="Wand":
            wall=floor.wall(point or p.pos)
            if wall is None:
                return fail("Keine erreichbare Wand im Licht.")
            center,approach=wall
            if point and (not floor.lit(*point) or math.dist(point,center)>12):
                return fail("Hier ist keine sichtbare Abbaustelle.")
            if any(q is not p and q.cave and q.depth==p.depth and q.task=="Wand"
                   and q.target==center for q in self.people):
                return fail("Hier gräbt schon jemand.")
            return walk("Gräbt","Wand",approach,center) or fail("Wand nicht erreichbar.")
        if action=="Schacht":
            if p.depth>=LEVELS-1:
                return fail("Tiefste Ebene erreicht.")
            if not inventory(self,p)["Fackel"]:
                return fail("Für unten fehlt eine Fackel.")
            if any(math.dist(p.pos,pt)<12 for pt in floor.down) or any(
                    q is not p and q.cave and q.depth==p.depth and q.task=="Schacht"
                    and math.dist(q.pos,p.pos)<12 for q in self.people):
                return fail("In der Nähe ist schon ein Schacht.")
            p.go("Gräbt tiefer",p.pos,"Schacht")
            return True
        if action=="Verlassen" and p.depth==0:
            return walk("Zum Ausgang","Verlassen",hoehle.ENTRY) or fail("Ausgang nicht erreichbar.")
        if action in ("Verlassen","Hinauf","Hinab"):
            down=action=="Hinab"
            spots=floor.down if down else floor.up
            if down and not spots:
                if p.depth==LEVELS-1:
                    return fail("Tiefste Ebene erreicht.")
                return fail("Zuerst mit „Tiefer graben“ einen Schacht anlegen.")
            if point is not None:
                if point not in spots:
                    return fail("An dieser Stelle ist keine Leiter.")
                spots=(point,)
            for pos in sorted(spots,key=lambda pt:math.dist(p.pos,pt)):
                if walk("Zur Leiter","Rückweg" if action=="Verlassen" else action,pos):
                    return True
            return fail("Kein beleuchteter Weg zur Leiter.")
        return fail("Dafür erst die Mine verlassen.")

    def place_torch(self,p):
        if not inventory(self,p)["Fackel"]:
            return False
        if p.cave:
            if not self.mine.floors[p.depth].place(p.pos):
                return False
        else:
            if p.swimming or p.aboard or any(math.dist(p.pos,t)<4 for t in self.torches):
                return False
            self.torches.append(p.pos)
        pay(self,p,{"Fackel":1})
        self.learn(p,"Licht")
        self.log(p.name+" stellt eine Fackel auf.")
        return True

    def mining_duration(self,p,task,target):
        """Arbeitszeit in Sekunden nach der Werkzeugprüfung, ohne Verschleiß."""
        iron = best(p,"Spitzhacke") == "Eisenspitzhacke"
        if ((task == "Fund" and target.kind == "Stein") or
                (task == "Wand" and self.mine.floors[p.depth].stone_wall(target))):
            return 240 if iron else 360
        seconds = ORE_SECONDS[target.kind] if task=="Fund" else {"Wand":60,"Schacht":30}[task]
        return seconds / 2 if iron else seconds

    def mining_done(self,p,task,target):
        floor=self.mine.floors[p.depth]
        tool=best(p,"Spitzhacke")
        if task in ("Fund","Wand","Schacht") and not tool:
            return
        if task=="Fund":
            if p.pos!=target.pos or not any(n is target for n in self.exposed(p.depth)):
                return
            if target.kind == "Stein":
                self.take_stone(p,target)
                return
            if target.remaining<=0:
                return
            target.remaining-=1
            target.depleted=not target.remaining
            self.collect(p,target.kind,1)
            self.wear_out(p,tool)
            if target.depleted:
                self.log(f"{target.kind} · Vorkommen erschöpft")
        elif task=="Wand":
            result=floor.dig(target)
            if result:
                kind,count=result
                if kind=="Stein":
                    self.collect(p,kind,count)
                else:
                    name=VEIN_NAMES[kind]
                    self.log(f"{p.name} entdeckt {name} · {count} Stück")
                    if not p.mind.knows(name) or kind=="Gold":
                        self.say(p,f"Auf Ebene {p.depth+1} habe ich {kind} freigelegt!")
                    self.learn(p,name)
                self.wear_out(p,tool)
            else:
                self.log("Dieser Wandabschnitt ist abgebaut.")
        elif task=="Schacht":
            below=self.mine.floors[p.depth+1]
            old=set(below.veins)
            pos=self.mine.sink(p.depth,p.pos) if inventory(self,p)["Fackel"] else None
            if pos is None:
                self.log("Hier ist kein neuer Schacht möglich.")
                return
            pay(self,p,{"Fackel":1})
            self.wear_out(p,tool)
            p.pos=pos
            p.depth+=1
            self.learn(p,"Schacht")
            self.log(f"{p.name} gräbt bis Ebene {p.depth+1}.")
            finds={below.veins[key].kind for key in below.veins.keys()-old}
            if finds:
                materials=", ".join(sorted(finds))
                self.say(p,f"Hier auf Ebene {p.depth+1} sehe ich {materials}!")
        elif task in ("Hinauf","Hinab","Rückweg"):
            p.depth+=1 if task=="Hinab" else -1
            self.log(f"{p.name} erreicht Ebene {p.depth+1}.")
            if task=="Rückweg":
                self.command(p,"Verlassen",auto=not p.manual)

    def collect(self,p,kind,count):
        p.bag[kind]+=count
        limit(self,p)
        self.learn(p,kind)
        self.revision+=1
        self.log(f"{p.name} sammelt {count} {kind}.")

    def mine_decision(self,p):
        """Endliche Erkundungstouren. Kein Zugriff auf Vorkommen hinter Wänden."""
        def try_task(task,point=None):
            return self.command(p,task,point,auto=True)

        daylight=phase(self.time)[0]!="Nacht"
        if p.needs.water and daylight and p.mine_steps>0 and best(p,"Spitzhacke"):
            p.mine_steps-=1
            floor=self.mine.floors[p.depth]
            if p.mine_goal in MINING:
                # Nur der Ertrag dieser Tour zählt. Stein vom letzten Besuch
                # liegt oft schon draußen und ersetzt keinen neuen Fund.
                if p.bag[p.mine_goal]<p.mine_target:
                    if try_task(p.mine_goal) or try_task("Wand"):
                        return
                    # Nach Erschöpfung der beleuchteten Wände kann eine
                    # vorhandene Leiter zu weiteren Steinblöcken führen.
                    if p.mine_goal=="Stein" and floor.down and try_task("Hinab"):
                        return
            elif p.mine_goal=="Erkunden":
                # Jede Entnahme ist ein eigener Auftrag. Zuerst bekannte Adern
                # nutzen, dann mit einer Fackel nach neuen Vorkommen suchen.
                if try_task("Gold"):
                    return
                if p.bag["Kohle"]<3 and try_task("Kohle"):
                    return
                if p.bag["Eisen"]<3 and try_task("Eisen"):
                    return
                if not p.bag["Fackel"] and p.bag["Kohle"] and p.bag["Holz"] and try_task("Fackel"):
                    return
                if p.bag["Fackel"] and p.depth==0 and not floor.torches:
                    # Zum Rand des bekannten Lichts gehen, ohne dunkle Felder abzufragen.
                    if math.dist(p.pos,hoehle.ENTRY)>=35:
                        if self.place_torch(p):
                            return
                    else:
                        for k in range(16):
                            angle=math.pi+k*math.tau/16
                            dst=(hoehle.ENTRY[0]+41*math.cos(angle),hoehle.ENTRY[1]+41*math.sin(angle))
                            if floor.lit(*dst) and try_task("Ziel",dst):
                                return
                if p.bag["Fackel"] and p.depth<LEVELS-1 and not floor.down and try_task("Schacht"):
                    return
                if p.depth<LEVELS-1 and floor.down and try_task("Hinab"):
                    return
                if p.bag["Fackel"] and not any(math.dist(p.pos,t)<25 for t in floor.torches):
                    if self.place_torch(p):
                        return
                if try_task("Eisen") or try_task("Kohle") or try_task("Wand"):
                    return
        p.mine_steps=0
        if not try_task("Verlassen"):
            p.go("Sucht den Ausgang")
            p.wait=15
