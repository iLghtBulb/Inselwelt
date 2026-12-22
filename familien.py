"""Besuche und Familienplanung in bewohnbaren Häusern."""
from itertools import combinations
from collections import Counter
import math
from regeln import DAY, DUSK, NIGHT, LAND_SPEED
from festland import KAP
from inventar16 import inventory, pay
from werkstatt import RECIPES
from insel import DRINKING, terrain
import wege

BIRTH_GAP=8
EVENING=DAY-NIGHT-DUSK


def compatible(a,b):
    return (a is not b and a.name not in b.parents and b.name not in a.parents
            and not set(a.parents).intersection(b.parents))


def ready_parent(w,p):
    return (p.needs.alive and w.time-p.born>=w.adult_age and p.urge>=1
            and p.needs.water and p.needs.eaten>=p.needs.required)


class Families:
    def init_families(self):
        self.meetings={}
        self.next_family_check=0
        self.hausvorrat=Counter()
        self.bauwahl={}
        self.bauplatz=None
        self.baurat_ab=0

    def baugrund(self,pt):
        return (terrain(*pt) in ("Grasland","Wiese")
                and all(math.dist(pt,h.pos)>110 for h in self.houses)
                and wege.buildable(self,pt,"Haus"))

    def bauoptionen(self,mitte):
        """Tatsächliche Alternativen für kurze Lagerwege, Trinkwasser und freien Raum."""
        x,y=mitte
        frei=[]
        for r in (148,240,340,*range(450,1650,110)):
            count=max(10,int(math.tau*r/116))
            for i in range(count):
                angle=2.51+i*math.tau/count
                pt=round(x+r*math.cos(angle)),round(y+r*math.sin(angle))
                if self.baugrund(pt):
                    frei.append(pt)
            if len(frei)>=15:
                break
        orte={}
        for name,wert in (
                ("Kurzer Weg",lambda pt:math.dist(pt,mitte)),
                ("Trinkwasser",lambda pt:min(math.dist(pt,q) for q in DRINKING)),
                ("Freiraum",lambda pt:-min(math.dist(pt,q) for q in
                                           (mitte,*orte.values(),*(h.pos for h in self.houses))))):
            if not frei:
                break
            pos=min(frei,key=wert)
            frei=[pt for pt in frei if math.dist(pt,pos)>90]
            orte[name]=pos
        return orte

    def baurat(self):
        if not self.bauwahl or self.time<self.baurat_ab:
            return
        self.baurat_ab=self.time+2
        voters=[p for p in self.ki.founders if self.eligible(p) and not p.forest
                and not p.aboard and p not in self.council.crew]
        if not voters:
            self.ki.rat.abbruch("bau")
            return
        info=[]
        for name,pt in self.bauwahl.items():
            bach=round(min(math.dist(pt,q) for q in DRINKING))
            lager=round(min((math.dist(pt,q) for q in self.stores),default=math.hypot(*pt)))
            info.append(f"{name}: {lager} m bis {'Lager' if self.stores else 'Inselmitte'}, "
                        f"{bach} m bis zum Trinkwasser, {terrain(*pt)}")
        stimmen=self.ki.rat.frage(self,"bau","Wo wollen wir das nächste Haus bauen?",
                    (*self.bauwahl,"Abwarten"),voters,
                    f"{len(self.houses)} Häuser einschließlich Baustellen. Bauzeit fünf Tage. "
                    +" / ".join(info))
        if not stimmen:
            return
        wahl,zahl=Counter(stimmen.values()).most_common(1)[0]
        pt=self.bauwahl.get(wahl)
        self.bauwahl.clear()
        if 2*zahl<=len(stimmen) or pt is None:
            self.baurat_ab=self.time+DAY
            self.log("Hausbau vertagt · "+("keine Mehrheit" if 2*zahl<=len(stimmen) else "abwarten"))
        elif not self.baugrund(pt):
            self.log("Der gewählte Bauplatz ist inzwischen belegt. Neue Beratung nötig.")
        else:
            self.bauplatz=pt
            self.log(f"Hausbau · {wahl} bei {pt} · {zahl} von {len(stimmen)} Stimmen")

    def beschlossen(self,p):
        if (p.cave or p.forest or p.aboard or any(q.task=="Haus" and q.needs.alive
                for q in self.people)):
            return None
        if self.bauplatz and not self.baugrund(self.bauplatz):
            self.bauplatz=None
            self.log("Der gewählte Bauplatz ist belegt. Neue Beratung nötig.")
        if not self.bauplatz and not self.bauwahl and self.time>=self.baurat_ab:
            self.bauwahl=self.bauoptionen(self.stores[0] if self.stores else p.pos)
            if not self.bauwahl:
                self.baurat_ab=self.time+DAY
            self.baurat()
        return self.bauplatz

    def housing_cost(self):
        return Counter(RECIPES["Haus"].cost)-self.hausvorrat

    def contribution(self,p):
        available=inventory(self,p)
        # Material für eine neue Picke und einen Zaun bleibt beim Besitzer.
        available["Stein"]-=4
        available["Holz"]-=6
        return available & self.housing_cost()

    def help_build(self,p,s):
        if (len(self.homes)<5 or s.child or s.night or s.hungry or s.thirsty or s.carrying
                or s.low or p in self.meetings or any(not h.resident for h in self.houses)
                or any(q.task in ("Haus","Baustoffe") for q in self.people)):
            return False
        if not self.housing_cost():
            return self.command(p,"Haus",auto=True)
        if not self.contribution(p):
            return False
        if not any(q.needs.alive and not q.manual and self.plan_housing(q)
                   for q in self.people if not q.cave and not q.forest and not q.aboard):
            return False
        self.leave(p)
        self.go_land(p,"Bringt Baustoffe zum Lager",self.nearest(p,self.stores),"Baustoffe")
        return True

    def donate_material(self,p):
        if p.pos not in self.stores or any(q.task=="Haus" for q in self.people):
            return
        parts=self.contribution(p)
        if parts and pay(self,p,parts):
            self.hausvorrat.update(parts)
            self.log(p.name+" bringt "+", ".join(f"{n} {k}" for k,n in parts.items())+" für ein Haus.")

    def assign_homes(self):
        """Ein fester Platz pro Bewohner. Besuch verändert die Belegung nicht."""
        homes=self.homes
        waiting={p.name:p for p in self.people if p.needs.alive}
        for house in self.houses:
            if not house.ready(self.time) or house.resident in self.reported_deaths:
                house.resident=""
            if house.resident:
                waiting.pop(house.resident,None)
        # Erbauer haben Vorrang. Ein noch ungemeldeter Todesfall verrät
        # sich nicht dadurch, dass jemand anderes in das Haus einzieht.
        for house in homes:
            if not house.resident and house.owner in waiting:
                house.resident=waiting.pop(house.owner).name
        free=[h for h in homes if not h.resident]
        for p in waiting.values():
            if not free:
                break
            home=min(free,key=lambda h: math.dist(p.pos,h.pos))
            home.resident=p.name
            free.remove(home)

    def home_for(self,p):
        return next((h for h in self.houses if h.resident==p.name and h.ready(self.time)),None)

    def plan_housing(self,p):
        """Freie Erwachsene sammeln für den nächsten Wohnplatz, auch bei Fernreisen."""
        if self.home_for(p) is None:
            return not any(h.owner==p.name and h.finished>self.time for h in self.houses)
        if (p.urge<1 or self.chest.food<6*(self.mouths_for(p)+1)
                or any(not h.resident for h in self.houses)
                or any(q.task=="Haus" for q in self.people if q is not p)):
            return False
        adults=[q for q in self.people if q.needs.alive and not q.manual
                and q.urge>=1 and self.time-q.born>=self.adult_age
                and not (q.aboard or q.forest or q.pos[0]<=KAP)
                and q not in self.werft.crew and q not in self.council.crew]
        if p not in adults or not any(compatible(a,b) for a,b in combinations(adults,2)):
            return False
        # Bei mehreren Erwachsenen kann eine zweite Person das Material
        # für den folgenden Bau sammeln. Die erste Baustelle sperrt jede
        # weitere, bis der neue Wohnplatz vergeben ist.
        builders=2 if len(adults)>=4 else 1
        adults.sort(key=lambda q:(q.name in self.searches,
                                  -min(q.bag["Stein"],30),-min(q.bag["Holz"],20)))
        return p in adults[:builders]

    def mouths_for(self,p):
        return p.mind.expected_residents(len(self.people),self.reported_deaths)

    def family_houses(self):
        return [h for h in self.homes if int(self.time//DAY)-h.last_birth>=BIRTH_GAP]

    def family_tick(self):
        # Auch prüfen, wenn die Vorräte erst im Lauf der Nacht ausreichen.
        clock=self.time%DAY
        if clock<EVENING:
            self.next_family_check=self.time+EVENING-clock
            return
        self.next_family_check=self.time+20
        homes=self.family_houses()
        if not homes:
            return
        if clock>=DAY-NIGHT:
            for h in homes:
                if len(h.inside)>=2:
                    self.family(h)
        if clock>DAY-60:
            return
        residents=[p for p in self.people if p.needs.alive]
        if not any(not h.resident for h in self.homes) or self.chest.food<6*(len(residents)+1):
            return
        available=[h for h in self.family_houses() if h not in self.meetings.values()]
        willing=[p for p in residents if ready_parent(self,p) and not p.manual and p.pos[0]>KAP and
                 not (p.work or p.cargo or p.carrying or p.cave or p.forest or p.aboard or p.on_rock)
                 and p not in self.council.crew and p not in self.meetings
                 and p.task not in ("Durchsuchen","Begraben","Bergen","Ans Ufer","Suchen","Wolf")
                 and self.chest.food>=6*(self.mouths_for(p)+1)]
        for a,b in combinations(willing,2):
            if not available:
                break
            if a in self.meetings or b in self.meetings or not compatible(a,b):
                continue
            def walk(h):
                return max(math.dist(p.pos,h.pos) for p in (a,b))
            house=min(available,key=walk)
            if walk(house)>LAND_SPEED*(DAY-clock):
                continue
            # Ein gemeinsames Ziel bleibt bis zum Morgen erhalten. Der normale
            # Weg ins Haus und alle Bedingungen für die Geburt gelten weiter.
            available.remove(house)
            self.say(a,f"{b.name}, treffen wir uns heute Abend im Haus von {house.resident or house.owner}?")
            self.say(b,"Gerne. Da haben wir Platz für ein Kind.")
            for p in (a,b):
                self.meetings[p]=house
                if p.inside is house:
                    p.wait=DAY-clock
                else:
                    self.command(p,"Wohnen",auto=True)

    def family_status(self):
        """Erklärung in der Zuschaueransicht, unabhängig vom Wissen der Figuren."""
        people=[p for p in self.people if p.needs.alive]
        adults=[p for p in people if self.time-p.born>=self.adult_age]
        homes=self.homes
        if len(adults)<2:
            return "Im Dorf gibt es noch keine Erwachsenen." if not adults else "Nur eine erwachsene Person im Dorf."
        if not homes and not self.houses:
            return "Es fehlt ein fertiges Haus mit intaktem Dach."
        if len(people)>=len(homes) or all(h.resident for h in homes):
            text="Alle Wohnplätze sind belegt. " if homes else ""
            finish=min((h.finished for h in self.houses if h.finished>self.time),default=None)
            if finish:
                days=math.ceil((finish-self.time)/DAY)
                return text+f"Das nächste Haus ist in {days} "+("Tag" if days==1 else "Tagen")+" fertig."
            if any(not h.roof for h in self.houses):
                return text+"Ein Haus braucht ein neues Dach."
            builders=[p for p in adults if not (p.manual or p.cave or p.forest or p.aboard)
                      and p.pos[0]>KAP and self.plan_housing(p)]
            if builders:
                p=min(builders,key=lambda q:sum((self.housing_cost()-inventory(self,q)).values()))
                missing=self.housing_cost()-inventory(self,p)
                if missing:
                    return text+f"{p.name} braucht fürs nächste Haus noch "+", ".join(
                        f"{n} {name}" for name,n in missing.items())+"."
                return text+f"{p.name} hat das Material für ein neues Haus."
            return text+"Ein Kind braucht ein eigenes Haus."
        pairs=[(a,b) for a,b in combinations(adults,2) if compatible(a,b)]
        if not pairs:
            return "Die Erwachsenen sind zu eng verwandt. Ein Schiffbrüchiger könnte das ändern."
        needed=6*(len(people)+1)
        if self.chest.food<needed:
            return f"Für zwei Tage mit Kind fehlen noch {needed-self.chest.food:g} Barren."
        if not self.family_houses():
            return "Nach einer Geburt braucht das Haus acht Tage Pause."
        pairs=[(a,b) for a,b in pairs if a.urge>=1 and b.urge>=1]
        if not pairs:
            return "Noch kein passendes Paar mit beidseitigem Familienwunsch."
        for a,b in pairs:
            if self.meetings.get(a) and self.meetings.get(a) is self.meetings.get(b):
                house=self.meetings[a]
                return f"{a.name} und {b.name} treffen sich im Haus von {house.resident or house.owner}."
        if not any(ready_parent(self,a) and ready_parent(self,b) for a,b in pairs):
            return "Mindestens eine Person braucht noch Essen oder Wasser."
        if all(a.manual or b.manual for a,b in pairs):
            return "Für ein automatisches Treffen müssen beide im Automatikmodus sein."
        return "Ein Treffen ist möglich. Beide müssen nachts im selben Haus sein."
