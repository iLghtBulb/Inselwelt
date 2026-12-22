"""Nachtruhe, Kleidung, Temperatur und die Wölfe im Wald der Hauptinsel."""
import math

from regeln import DAY, phase
from reiten import dismount
from ausruestung import held
from inventar16 import inventory, spare_coat
from woelfe import Wolf, WolfPack

MIN_SLEEP = 120
EXPOSURE = 180
COAT = "Winterkleidung"


def sleeping(p):
    return (p.goal is None and not p.work and not p.aboard and not p.horse
            and (p.inside is not None or p.job in ("Rastet","Schläft")) and not p.swimming)


class Seasons(WolfPack):
    def init_seasons(self):
        self.init_wolves()
        self.coats=0

    @property
    def temperature(self):
        base={"Frühling":15,"Sommer":32,"Herbst":11,"Winter":-5}[self.date[3]]
        cooling={"Bewölkt":2,"Regen":4,"Gewitter":5,"Schnee":3}.get(self.weather,0)
        return round(base-cooling+4*math.cos((self.time%DAY-590)*math.tau/DAY))

    def rest_command(self,p,action,auto,fail):
        if action=="Schlafen":
            if phase(self.time)[0]!="Nacht":
                return fail("Schlafen geht ab 20 Uhr.")
            if p.aboard or p.swimming or p.summit:
                return fail("Zum Schlafen sicheren Boden suchen.")
            if p.horse:
                dismount(self,p)
            p.go("Schläft")
            p.wait=DAY-self.time%DAY
            p.manual=not auto
        else:
            if not held(p,COAT):
                return fail("Nähe zuerst Winterkleidung aus zwei Wolle.")
            p.warm=action=="Anziehen"
            if p.warm==(self.date[3]=="Winter"):
                p.exposure=0
            if not auto:
                p.manual=True
        return True

    def clothing_plan(self,p):
        # Nur freie Arbeitszeit. Ein zusätzlicher Mantel kann am Lager abgegeben werden.
        if not self.forge or not self.count("Schaf"):
            return
        need=not held(p,COAT)
        spare=spare_coat(self,p)
        if spare and self.stores:
            return "Kleider abgeben"
        if not need and (self.coats>=self.mouths_for(p) or p.role!=1):
            return
        supplies=inventory(self,p)
        if supplies["Wolle"]>=2:
            return COAT
        if held(p,"Schere"):
            if any(a.alive and a.species=="Schaf" and a.wool_at<=self.time
                   and not any(q.target is a for q in self.people) for a in self.animals):
                return "Wolle"
        elif supplies["Eisen"]:
            return "Schere"

    def rest_tick(self,p,dt,night,season):
        fernfahrt=p.aboard and p.boat.voyage
        if not p.manual or fernfahrt:
            if self.coats and not held(p,COAT) and not p.cave and not p.forest and any(
                    math.dist(p.pos,store)<6 for store in self.stores):
                p.bag[COAT]+=1
                self.coats-=1
                self.log(p.name+" holt Winterkleidung aus dem Lager.")
            p.warm=bool(held(p,COAT)) and season=="Winter"
        elif not held(p,COAT):
            p.warm=False
        if night:
            p.night_time+=dt
            if sleeping(p) or fernfahrt:
                p.slept+=dt
        unsafe=(season=="Winter" and not p.warm or season=="Sommer" and p.warm)
        if unsafe and not p.cave and not p.inside and (
                p.forest or not any(math.dist(p.pos,pt)<6 for pt in self.igloos)):
            p.exposure+=dt
            if p.exposure>=EXPOSURE:
                p.exposure-=EXPOSURE
                p.needs.hurt()
                if not p.needs.alive:
                    self.death(p,"Hitze" if p.warm else "Kälte")
                elif not p.manual and not p.forest and not p.summit and not p.aboard and self.home_for(p):
                    self.say(p,"Mir ist eiskalt. Ich muss ins Haus!")
                    self.command(p,"Wohnen",auto=True)
        else:
            p.exposure=0

    def wake_up(self,p):
        if p.slept>=MIN_SLEEP:
            p.missed_nights=0
        elif p.night_time>=MIN_SLEEP:
            p.missed_nights+=1
        p.slept=p.night_time=0
        if p.job=="Schläft":
            p.go("Wacht auf")

