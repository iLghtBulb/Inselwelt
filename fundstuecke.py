"""Leichen bleiben am Fundort liegen. Nur vor Ort lassen sich Gegenstände übernehmen."""
from collections import Counter
from dataclasses import dataclass, field
import math
from reiten import dismount

import waldinsel
import wege
from ausruestung import best, held
from inventar16 import inventory, limit, release
from friedhof import choose_plot, nearby_grave, step_aside
from insel import terrain, water, coast_point
from natur import VOYAGE, global_pos
from werkstatt import RECIPES

REPORT_DELAY=16
BURIAL_TIME={"Schaufel":30,"Eisenschaufel":15}
BURIAL_TASKS=("Begraben","Bergen","Ans Ufer","Tragen","Zum Friedhof","Friedhof")


@dataclass(eq=False)
class Body:
    name: str
    sprite: str
    pos: tuple
    forest: bool
    bag: Counter
    cave: bool = False
    depth: int = 0
    cargo: str = ""
    wear: Counter = field(default_factory=Counter)
    spare_wear: dict = field(default_factory=dict)
    reported_by: str = ""
    buried_by: str = ""
    buried_at: float = 0
    died_at: float | None = None
    found_by: str = ""
    carrier: object = field(default=None,repr=False)
    plot: tuple | None = None
    choice: tuple | None = field(default=None,repr=False)
    reason: str = "Unbekannt"
    last_job: str = "Unbekannt"

    @property
    def location(self):
        if self.cave:
            return f"in der Mine auf Ebene {self.depth+1}"
        if self.forest:
            return "auf der Waldinsel"
        if self.pos[0]<-90_000:
            from festland import KAP
            return "in Fjordland" if self.pos[0]<=KAP else "auf See"
        ground=terrain(*self.pos)
        return {"Meer":"im Meer","See":"im See","Bach":"am Bach","Wald":"im Wald",
                "Wiese":"auf der Wiese","Strand":"am Strand","Hügel":"am Hügel"}.get(
                    ground,"auf der Hauptinsel")

    @property
    def stocked(self):
        return bool(self.bag or self.cargo)

    def same_place(self,p):
        return (self.cave==p.cave and self.forest==p.forest
                and (not self.cave or self.depth==p.depth))

    def available(self,p):
        return (self.carrier in (None,p) and self.same_place(p)
                and (bool(self.bag) or bool(self.cargo and not p.cargo)))


class Recoveries:
    def init_recoveries(self):
        self.bodies=[]
        self.unclaimed=[]
        self.graves=[]
        self.cemeteries=[]
        self.pending_reports={}
        self.next_look=0

    def leave_body(self,body):
        self.bodies.append(body)
        if body.stocked:
            self.unclaimed.append(body)

    def death(self,p,reason,last_job=None):
        if p.dropped:
            return
        # Nur für die Zuschauer. Beim Ablegen und Verlassen ändert sich der Auftrag.
        activity=last_job or p.job or p.task or "Rastet"
        if p.carrying:
            activity+=" · trägt "+p.carrying.name
        elif p.task=="Trinken" and activity=="Zum Ufer":
            activity="Geht zum Ufer, um zu trinken"
        elif p.task=="Ziel" and activity=="Unterwegs":
            activity="Unterwegs zum gewählten Ziel"
        if reason=="Absturz" and p.summit:
            reason="Sturz von der Klippe" if p.forest else "Sturz vom Seefelsen"
        self.leave(p)
        if p.horse:
            dismount(self,p)
        p.needs.hearts=0
        p.dropped=True
        if p.summit:
            # Der Körper landet am Fuß der Wand und bleibt dort erreichbar.
            p.pos,p.summit=p.summit.below(p.pos),None
        # Auf See wechselt die lokale Koordinate schon vor dem Anlegen.
        pos,forest=p.pos,p.forest
        if forest and not waldinsel.land(*pos):
            pos,forest=global_pos(pos,True),False
        if p.carrying:
            p.carrying.forest=forest
            self.put_down(p,pos)
        release(self,p)
        self.leave_body(Body(p.name,p.sprite,pos,forest,+p.bag,p.cave,p.depth,
                             p.cargo,p.wear,p.spare_wear,died_at=self.time,
                             reason=reason,last_job=activity))
        p.bag.clear()
        p.wear,p.spare_wear=Counter(),{}
        p.cargo=""
        self.disembark(p)
        p.after_sailing=None
        p.go("Ausgeschieden")

    def guard_death(self,g,attacker=None):
        if g.dropped:
            return
        g.hp=0
        g.dropped=True
        items=+g.bag
        items["Steinschwert" if g.weapon=="Schwert" else g.weapon]+=1
        reason="Im Kampf mit "+attacker.name if attacker else "Im Kampf gefallen"
        self.leave_body(Body("Barbar","barbar",g.pos,True,items,died_at=self.time,
                             reason=reason,last_job=g.job))
        g.bag.clear()
        g.goal=g.tree=None

    def discover(self,p,body):
        """Nur die Figur selbst nimmt den Fund wahr. Kein Eintrag in die Chronik."""
        if (not p.needs.alive or not body.same_place(p) or body.buried_by or
                body in p.mind.deaths or math.dist(p.pos,body.pos)>(5 if p.cave else 24)):
            return False
        if p.inside and math.dist(p.pos,body.pos)>2:
            return False
        if p.cave:
            floor=self.mine.floors[p.depth]
            if len(floor.route(p.pos,body.pos))!=1:
                return False
        p.mind.deaths[body]=(p.name,self.time,body.location)
        if not body.found_by:
            body.found_by=p.name
        if not body.reported_by:
            self.pending_reports.setdefault(body,(p,self.time+REPORT_DELAY))
        return True

    def discovery_tick(self):
        if self.time>=self.next_look:
            self.next_look=self.time+1
            for p in self.people:
                if p.needs.alive:
                    for body in self.bodies:
                        if body not in p.mind.deaths:
                            self.discover(p,body)
        for body,(p,when) in list(self.pending_reports.items()):
            if not p.needs.alive:
                # Nur ein anderer Augenzeuge kann den Fund noch weitererzählen.
                del self.pending_reports[body]
                witness=next((q for q in self.people if q.needs.alive and body in q.mind.deaths),None)
                if witness:
                    self.pending_reports[body]=(witness,self.time+REPORT_DELAY)
            elif self.time>=when:
                del self.pending_reports[body]
                body.reported_by=p.name
                person="einen toten Barbaren" if body.sprite=="barbar" else body.name+" tot"
                location=p.mind.deaths[body][2]
                self.say(p,f"Ich habe {person} {location} gefunden.")
                self.reported_deaths.add(body.name)
                if body.name in self.searches:
                    self.search_messages.appendleft(self.messages[0])
                    self.end_search(body.name)
                for q in self.people:
                    if q.needs.alive:
                        q.mind.deaths.setdefault(body,(p.name,self.time,location))
                self.announce_plot(body)

    def approach_body(self,p,body,task,auto,fail):
        if p.task==task and p.target is body:
            return True
        job={"Durchsuchen":"Durchsucht Leiche","Begraben":"Gräbt ein Grab",
             "Tragen":"Holt "+body.name,"Zum Friedhof":"Holt "+body.name+" zur Bestattung",
             "Bergen":"Birgt Leiche"}[task]
        dest=body.pos
        if not p.cave and (p.forest or not water(*dest)):
            dest=wege.near_free(self,dest,p.forest)
            if not dest or math.dist(dest,body.pos)>4:
                return fail("Kein erreichbarer Weg zum Fundort.")
        if p.cave or p.forest:
            area=self.mine.floors[p.depth] if p.cave else waldinsel
            path=area.route(p.pos,dest)
            if not path:
                return fail("Kein erreichbarer Weg zum Fundort.")
            p.go(job,dest,task,body,path[:-1])
        elif water(*dest):
            p.go(job,dest,task,body)
        else:
            self.go_land(p,job,dest,task,body)
        self.leave(p)
        p.manual=not auto
        return True

    def search_command(self,p,body,auto,fail):
        if body not in self.unclaimed or not body.stocked:
            return fail("Hier ist nichts mehr zu holen.")
        if not body.same_place(p):
            return fail("Zum Durchsuchen auf dieselbe Insel oder Minenebene gehen.")
        if not body.available(p):
            return fail("Erst die eigene Jagdbeute ablegen.")
        if any(q.target is body and q.task in BURIAL_TASKS for q in self.people):
            return fail("Hier kümmert sich schon jemand um die Beerdigung.")
        return self.approach_body(p,body,"Durchsuchen",auto,fail)

    def search_nearby(self,p,homeward=False):
        """Nur in Sichtweite nachsehen, ohne Wasserholen, Rückfahrt oder Jagd zu unterbrechen."""
        if (p.aboard or p.inside or not homeward and (p.cargo or not p.needs.water
                or p.needs.eaten<p.needs.required or p in self.council.crew)):
            return False
        reach=5 if homeward or p.cave else 24
        for body in self.unclaimed:
            if not body.available(p) or math.dist(body.pos,p.pos)>reach:
                continue
            self.discover(p,body)
            if body not in p.mind.deaths:
                continue
            if any(q.target is body for q in self.people):
                continue
            if p.forest:
                if math.dist(body.pos,waldinsel.GEYSER)<=14:
                    continue
            elif not p.cave and terrain(*body.pos)=="Meer":
                continue
            if self.command(p,"Durchsuchen",body,auto=True):
                return True
        return False

    def collect_in_passing(self,p):
        """Auch auf dem Heimweg wird direkt vor den Füßen liegende Ausrüstung bemerkt."""
        if (p.manual or p.inside or p.carrying or p in self.council.crew
                or p.task in (*VOYAGE,*BURIAL_TASKS,"Durchsuchen","Jagd","Angeln","Angreifen")):
            return
        for body in self.unclaimed:
            if not body.available(p) or math.dist(p.pos,body.pos)>(1 if p.cave else 4):
                continue
            if not any(q.target is body for q in self.people):
                self.take_items(p,body)
                return

    def take_items(self,p,body):
        if (not p.needs.alive or body not in self.unclaimed or not body.available(p)
                or math.dist(p.pos,body.pos)>(1 if p.cave else 4)):
            return
        if p.cave and not self.mine.floors[p.depth].route(p.pos,body.pos):
            return
        self.discover(p,body)
        # Beide schon benutzten Werkzeuge behalten ihren eigenen Verschleiß.
        for key in body.bag:
            if not held(p,key):
                p.wear.pop(key,None)
        for key,wear in body.wear.items():
            if wear and body.bag[key]:
                if held(p,key):
                    p.spare_wear.setdefault(key,[]).append(wear)
                else:
                    p.wear[key]=wear
        for key,values in body.spare_wear.items():
            p.spare_wear.setdefault(key,[]).extend(values)
        p.bag.update(body.bag)
        body.bag.clear()
        body.wear.clear()
        body.spare_wear.clear()
        if body.cargo and not p.cargo:
            p.cargo,body.cargo=body.cargo,""
        limit(self,p)
        if not body.stocked:
            self.unclaimed.remove(body)

    def pick_up(self,p,body):
        if (body not in self.bodies or body.carrier not in (None,p)
                or p.carrying not in (None,body) or not body.same_place(p)
                or math.dist(p.pos,body.pos)>(1 if p.cave else 4)):
            return False
        self.discover(p,body)
        if body not in p.mind.deaths:
            return False
        body.pos=p.pos
        body.carrier,p.carrying=p,body
        return True

    def put_down(self,p,pos):
        body=p.carrying
        body.pos=pos
        body.carrier=body.plot=body.choice=None
        p.carrying=None

    def announce_plot(self,body):
        # Erst nach der normalen Fundmeldung ist der Todesfall öffentlich bekannt.
        if body.reported_by and body.choice:
            person,reason=body.choice
            body.choice=None
            if person.needs.alive:
                self.say(person,reason)

    def carry_command(self,p,action,point,auto,fail):
        if action=="Ablegen":
            if not p.carrying:
                return fail("Die Hände sind frei.")
            if p.aboard:
                return fail("Erst ans Ufer fahren.")
            self.put_down(p,p.pos)
            p.go("Abgelegt")
            p.manual=not auto
            return True
        if action=="Ziel" and point and p.carrying:
            body=p.carrying
            if p.aboard:
                return fail("Erst die Bergung abschließen.")
            if p.cave:
                floor=self.mine.floors[p.depth]
                path=floor.route(p.pos,point)
                if not path:
                    return fail("Kein erreichbarer Weg im Licht.")
            elif not wege.free_position(self,point,p.forest):
                return fail("Zum Tragen einen freien Platz an Land wählen.")
            elif p.forest:
                path=waldinsel.route(p.pos,point)
                if not path:
                    return fail("Kein Weg an Land.")
            body.plot=body.choice=None
            job="Trägt "+body.name
            if p.cave or p.forest:
                p.go(job,point,"Tragen",body,path[:-1])
            else:
                self.go_land(p,job,point,"Tragen",body)
            p.manual=not auto
            return True
        if action not in ("Tragen","Friedhof","Begraben"):
            return fail("Die Leiche zuerst ablegen oder begraben.")
        body=point if point is not None else p.carrying
        if body not in self.bodies:
            return fail("Hier liegt keine Leiche.")
        if p.carrying and p.carrying is not body:
            return fail("Zuerst die andere Leiche ablegen.")
        if body.carrier and body.carrier is not p:
            return fail("Die Leiche wird schon getragen.")
        if not body.same_place(p):
            return fail("Zuerst auf dieselbe Insel oder Minenebene gehen.")
        if any(q is not p and q.target is body for q in self.people):
            return fail("Hier kümmert sich schon jemand um die Leiche.")
        if action=="Tragen":
            if p.carrying:
                return True
            if not (body.cave or body.forest) and terrain(*body.pos)=="Meer":
                return fail("Im Meer die Leiche mit einem Boot bergen und begraben.")
            return self.approach_body(p,body,"Tragen",auto,fail)
        if not best(p,"Schaufel"):
            return fail("Zum Begraben fehlt eine Schaufel.")
        if p.target is body and p.task in ("Begraben","Bergen","Ans Ufer"):
            return True
        afloat=not (body.cave or body.forest) and water(*body.pos)
        if afloat:
            if terrain(*body.pos)=="Meer":
                return self.recovery_by_boat(p,body,auto,fail)
            return self.approach_body(p,body,"Bergen",auto,fail)
        if action=="Friedhof" or auto:
            if p.cave and not auto:
                return fail("Friedhöfe gibt es nur oberirdisch.")
            if p.target is body and p.task=="Friedhof" and p.carrying:
                return True
            if p.carrying:
                p.manual=not auto
                return self.to_plot(p,body) or fail("Kein freier Grabplatz erreichbar.")
            return self.approach_body(p,body,"Zum Friedhof",auto,fail)
        if not self.grave_allowed(body):
            return fail("Hier bliebe zu wenig Platz. Trage die Leiche zu einem freien Ort.")
        if p.carrying:
            body.plot=body.choice=None
        return self.approach_body(p,body,"Begraben",auto,fail)

    def grave_allowed(self,body):
        if body.cave:
            return nearby_grave(self.mine.floors[body.depth],body.pos) is not None
        x,y=body.pos
        if not wege.free_position(self,body.pos,body.forest,6):
            return False
        for site in self.cemeteries:
            if site.forest!=body.forest:
                continue
            l,t,r,b=site.bounds
            if l<=x<=r and t<=y<=b and body.pos not in site.plots:
                return False
        return not any(b is not body and b.forest==body.forest and b.plot
                       and math.dist(b.plot,body.pos)<10 for b in self.bodies)

    def to_plot(self,p,body):
        site,plot,reason=choose_plot(self,p)
        if not plot:
            return False
        route=[] if p.cave else site.approach(p.pos,plot)
        first=route[0] if route else plot
        if p.cave or p.forest:
            area=self.mine.floors[p.depth] if p.cave else waldinsel
            path=area.route(p.pos,first)
            if not path:
                return False
            p.go("Trägt "+body.name+" zum Grab",plot,"Friedhof",body,path[:-1]+route)
        else:
            self.go_land(p,"Trägt "+body.name+" zum Grab",first,"Friedhof",body)
            if route:
                p.waypoints.extend(route[1:]+[plot])
        body.plot=plot
        if not p.manual:
            body.choice=(p,reason)
            self.announce_plot(body)
        if plot==p.pos:
            p.go("Gräbt ein Grab",p.pos,"Begraben",body)
        return True

    def carrier_arrival(self,p,task,body):
        if task in ("Tragen","Zum Friedhof") and not self.pick_up(p,body):
            return
        if p.carrying is not body:
            return
        if task=="Tragen":
            p.go("Trägt "+body.name,None,"Tragen",body)
        elif task=="Zum Friedhof" or task=="Ans Ufer" and not p.manual:
            if not self.to_plot(p,body):
                self.put_down(p,p.pos)
                p.go("Kein freier Grabplatz")
                p.wait=40
        elif self.grave_allowed(body):
            p.go("Gräbt ein Grab",p.pos,"Begraben",body)
        else:
            self.put_down(p,p.pos)
            p.go("Grabplatz belegt")

    def resume_carrying(self,p):
        body=p.carrying
        if (best(p,"Schaufel") and p.needs.water and p.needs.eaten>=p.needs.required
                and self.to_plot(p,body)):
            return True
        self.put_down(p,p.pos)
        return False

    def burial_plan(self,p,homeward=False):
        """Nur bekannte Funde ansteuern. Tagesbedarf und sichere Rückkehr haben Vorrang."""
        if (not p.mind.deaths or p.manual or p.aboard or p.cargo or self.time-p.born<self.adult_age
                or not p.needs.water or p.needs.eaten<p.needs.required
                or p in self.council.crew and not homeward):
            return False
        reach=6 if homeward else 35 if p.cave else 70 if p.forest else 380
        for body in p.mind.deaths:
            if body.buried_by or body.carrier or not body.same_place(p) or math.dist(p.pos,body.pos)>reach:
                continue
            if any(q.target is body for q in self.people):
                continue
            at_sea=not p.cave and not p.forest and terrain(*body.pos)=="Meer"
            if p.forest:
                if (math.dist(body.pos,waldinsel.GEYSER)<=14 or
                        any(g.hp>0 and math.dist(g.pos,body.pos)<24 for g in self.guards)):
                    continue
            elif at_sea and not self.has_boat(p):
                continue
            if body.stocked and not at_sea:
                if self.command(p,"Durchsuchen",body,auto=True):
                    return True
                continue
            if best(p,"Schaufel"):
                if self.command(p,"Begraben",body,auto=True):
                    return True
            elif (not RECIPES["Schaufel"].missing(inventory(self,p)) and
                  not any(q.task=="Schaufel" and q.pos==p.pos for q in self.people)):
                return self.command(p,"Schaufel",auto=True)
        return False

    def recover_at_shore(self,p,body):
        """Die Figur bringt einen Fund im Wasser bis zu einem trockenen Ufer."""
        if body not in self.bodies or body.pos!=p.pos or not best(p,"Schaufel"):
            return
        if not self.pick_up(p,body):
            return
        x,y=p.pos
        if terrain(x,y)=="Meer":
            angle=math.atan2(y,x)
            options=(coast_point(angle+i*.014,9) for i in range(-18,19))
            shore=min((pt for pt in options if not water(*pt)),key=lambda pt:math.dist(pt,p.pos))
        else:
            shore=next((x+r*math.cos(i*math.tau/24),y+r*math.sin(i*math.tau/24))
                       for r in range(4,1201,4) for i in range(24)
                       if not water(x+r*math.cos(i*math.tau/24),y+r*math.sin(i*math.tau/24)))
        p.go("Bringt Leiche ans Ufer",shore,"Ans Ufer",body)

    def finish_burial(self,p,body):
        tool=best(p,"Schaufel")
        if (not tool or body not in self.bodies or not body.same_place(p)
                or not p.needs.alive or p.pos!=body.pos):
            return
        if body.carrier not in (None,p):
            return
        grave=nearby_grave(self.mine.floors[p.depth],body.pos) if p.cave else body.pos
        if not grave or (not p.cave and not self.grave_allowed(body)):
            return
        self.discover(p,body)
        self.take_items(p,body)
        self.bodies.remove(body)
        body.pos=grave
        body.buried_by=p.name
        body.buried_at=self.time
        self.graves.append(body)
        if p.carrying is body:
            body.carrier=None
            p.carrying=None
        self.wear_out(p,tool)
        p.job="Grab fertig"
        if p.pos==grave:
            step_aside(self,p)
