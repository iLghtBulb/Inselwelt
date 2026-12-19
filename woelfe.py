"""Nächtliche Wolfsreviere auf der Hauptinsel, Schafschutz und Gegenwehr."""
from dataclasses import dataclass, field
import math

import wege
from insel import in_forest, terrain
from kampf import damage
from regeln import DAY, NIGHT

DENS = ((397,-595),(635,-462),(488,-275))
OUTINGS = ((351,-831),(847,-270),(453,-2))
RETURN_AFTER = 4            # Drei Nächte bleibt ein verwaister Bau leer.
TRACK_DISTANCE = 65
BITE_DELAY = 6              # Zeit zum Eingreifen, sobald der Wolf das Schaf einholt.


def blocked(a,b,pens):
    """Prüft die ganze Strecke gegen quadratische Gehege, auch bei 1-m-Gattern."""
    for pen in pens:
        radius = pen.length/8
        start,end = 0,1
        for x,y,center in zip(a,b,pen.pos):
            if x == y:
                if abs(x-center) > radius:
                    break
            else:
                lo,hi = sorted(((center-radius-x)/(y-x),(center+radius-x)/(y-x)))
                start,end = max(start,lo),min(end,hi)
                if start > end:
                    break
        else:
            return True
    return False


@dataclass(eq=False)
class Wolf:
    max_hp = 2
    den: tuple
    pos: tuple
    left: bool = False
    bite_at: float = 0
    hp: float = max_hp
    prey: object = None
    caught_at: float | None = None
    patrol_phase: float = 0
    outskirts: tuple | None = None
    via: list = field(default_factory=list)

    def release(self):
        self.prey = self.caught_at = None

    def territory(self,point,limit):
        if self.outskirts:
            return math.dist(self.den,point)<370 and terrain(*point) in ("Wald","Grasland","Wiese")
        return math.dist(self.den,point)<limit and terrain(*point)=="Wald"

    def walk(self,goal,speed,dt,pens,world):
        if self.via:
            goal=self.via[0]
        distance = math.dist(self.pos,goal)
        if not distance:
            if self.via:
                self.via.pop(0)
            return
        f = min(1,dt*speed/distance)
        x,y = self.pos
        step = x+(goal[0]-x)*f,y+(goal[1]-y)*f
        path=wege.detour(world,self.pos,step,goal)
        if path is not None:
            self.via=path[:-1]
            return
        if self.territory(step,175) and not blocked(self.pos,step,pens):
            self.left = step[0]<x
            self.pos = goal if f==1 else step
            if f==1 and self.via:
                self.via.pop(0)
        else:
            self.via.clear()


class WolfPack:
    def init_wolves(self):
        self.wolves = []
        self.wolf_night = None
        self.vacant_until = {}
        self.fed_until = 0
        self.next_scent = 0

    def wolf_command(self,p,wolf,auto,fail):
        if p.forest or p.cave or p.aboard or p.summit:
            return fail("Dafür an Land auf die Hauptinsel.")
        if not p.weapon:
            return fail("Die Wolfsjagd braucht eine Waffe.")
        if self.time%DAY < DAY-NIGHT:
            return fail("Wölfe kommen erst nachts aus ihren Bauten.")
        if wolf is None:
            wolf = min(self.wolves,key=lambda w:math.dist(p.pos,w.pos),default=None)
        if wolf not in self.wolves or wolf.hp <= 0:
            return fail("Kein Wolf mehr zu sehen.")
        self.leave(p)
        job = "Schützt die Schafe" if auto and wolf.prey else "Jagt einen Wolf"
        self.go_land(p,job,wolf.pos,"Wolf",wolf)
        p.manual = not auto
        return True

    def _strike_wolf(self,p,wolf):
        if self.time < p.wolf_strike:
            return
        weapon = p.weapon
        p.wolf_strike = self.time+2
        p.facing_left = wolf.pos[0] < p.pos[0]
        wolf.hp = max(0,wolf.hp-damage(weapon))
        self.wear_out(p,weapon)
        if not wolf.hp:
            wolf.release()
            self.wolves.remove(wolf)
            self.vacant_until[wolf.den] = int(self.time//DAY)+RETURN_AFTER
            for hunter in self.people:
                if hunter.task == "Wolf" and hunter.target is wolf:
                    hunter.go("Jagd beendet")
        elif p.task == "Wolf" and not p.weapon:
            p.go("Ohne Waffe")

    def hunting_wolf(self,p):
        """True bedeutet, dass die Figur in diesem Schritt nicht laufen soll."""
        wolf = p.target
        if wolf not in self.wolves or not p.weapon:
            p.go("Jagd beendet")
            return True
        reach = 32 if p.weapon == "Bogen" else 4
        if not p.waypoints and math.dist(p.pos,wolf.pos)<=reach:
            p.goal = None
            self._strike_wolf(p,wolf)
            return True
        if not p.waypoints:
            p.goal = wolf.pos
        return False

    def _sheep(self,wolf,pens,scan):
        if self.time < self.fed_until:
            return
        if scan and not wolf.prey:
            best = TRACK_DISTANCE
            for animal,point in scan:
                distance = math.dist(wolf.pos,point)
                if distance < best and wolf.territory(point,165) and not blocked(wolf.pos,point,pens):
                    wolf.prey,best = animal,distance
        if wolf.prey:
            a = wolf.prey
            point = a.position(self.time)
            if (not a.alive or (a.pen and a.pen.closed) or not wolf.territory(point,165)
                    or self._fire_cover(point)
                    or blocked(wolf.pos,point,pens)):
                wolf.release()
            else:
                return point

    def _fire_cover(self,point):
        return self.fire and self.fire_pos and math.dist(point,self.fire_pos)<80

    def _bite_sheep(self,wolf,point):
        if math.dist(wolf.pos,point)>3:
            wolf.caught_at = None
        elif wolf.caught_at is None:
            wolf.caught_at = self.time
        elif self.time-wolf.caught_at >= BITE_DELAY:
            wolf.prey.hp = 0
            wolf.prey.alive = False
            # Eine Beute ernährt das Rudel für mehrere Nächte.
            self.fed_until = (self.wolf_night+3)*DAY
            for other in self.wolves:
                other.release()

    def _bite_person(self,wolf,p):
        wolf.bite_at = self.time+45
        if not self.protect(p):
            p.needs.hurt()
        if not p.needs.alive:
            self.death(p,"Wolf")
            return
        self.log("Ein Wolf greift "+p.name+" an!")
        if p.weapon:
            # Auch bei manuellen Aufträgen ist ein Schlag zur Abwehr möglich.
            if p.task != "Wolf":
                self._strike_wolf(p,wolf)
        elif not p.manual:
            self.go_land(p,"Flieht vor Wolf",(95,-168),"Ziel")

    def wolf_tick(self,dt,night):
        if not night:
            if self.wolf_night is not None:
                self.wolves.clear()
                self.wolf_night = None
                for p in self.people:
                    if p.task == "Wolf":
                        p.go("Jagd beendet")
            return
        day = int(self.time//DAY)
        if day != self.wolf_night:
            self.wolf_night = day
            self.next_scent = self.time
            self.wolves = [Wolf(pt,pt,patrol_phase=2*i) for i,pt in enumerate(DENS)
                           if self.vacant_until.get(pt,0)<=day]
            # Nur ein Tier streift gelegentlich über den Waldrand. Eigener
            # Rhythmus, damit Wetter und Nachwuchs davon unabhängig bleiben.
            if day%3==1 and self.wolves:
                scout=self.wolves[(day//3)%len(self.wolves)]
                scout.outskirts=OUTINGS[DENS.index(scout.den)]
        if not self.wolves:
            return
        pens = [f for f in self.fences if f.closed]
        outside = [p for p in self.people if p.needs.alive and not
                   (p.forest or p.cave or p.inside or p.aboard or p.summit)]
        roaming=any(w.outskirts for w in self.wolves)
        visitors = [p for p in outside if (roaming or in_forest(*p.pos))
                    and not any(math.dist(p.pos,igloo)<6 for igloo in self.igloos)]
        # Nicht in jedem Einzelbild die komplette Herde abfragen. Sobald ein
        # Wolf Witterung hat, wird die Position fortlaufend aktualisiert.
        scan = []
        if self.time>=self.next_scent and self.time>=self.fed_until:
            self.next_scent = self.time+3
            for a in self.animals:
                if a.species=="Schaf" and a.alive and not (a.pen and a.pen.closed):
                    point = a.position(self.time)
                    if (roaming or in_forest(*point)) and not self._fire_cover(point):
                        scan.append((a,point))
        for wolf in self.wolves[:]:
            target = min((p for p in visitors if self.time>=wolf.bite_at and p.needs.alive
                          and math.dist(wolf.pos,p.pos)<32 and wolf.territory(p.pos,128)
                          and not self._fire_cover(p.pos) and not blocked(wolf.pos,p.pos,pens)),
                         key=lambda p:math.dist(wolf.pos,p.pos),default=None)
            if target:
                wolf.release()
            sheep = self._sheep(wolf,pens,scan) if not target and self.time>=wolf.bite_at else None
            # Auch vom Waldrand aus kann eine bewaffnete Figur helfen.
            for p in outside if sheep else visitors:
                if p.manual or p.task=="Wolf" or not p.needs.alive:
                    continue
                distance = math.dist(p.pos,wolf.pos)
                if target is not p and distance>=TRACK_DISTANCE and not (
                        sheep and math.dist(p.pos,sheep)<TRACK_DISTANCE):
                    continue
                if p.weapon and (target is p or sheep):
                    self.command(p,"Wolf",wolf,auto=True)
                elif not p.weapon and p in visitors and not p.work and p.task in ("Erkunden",""):
                    self.go_land(p,"Meidet Wölfe",(95,-168),"Ziel")
            if target or sheep:
                goal = target.pos if target else sheep
                wolf.walk(goal,2.5,dt,pens,self)
                if target and math.dist(wolf.pos,target.pos)<4:
                    self._bite_person(wolf,target)
                elif sheep:
                    self._bite_sheep(wolf,sheep)
            else:
                t = (self.time%DAY)*.017+wolf.patrol_phase
                goal = wolf.den[0]+62*math.sin(t),wolf.den[1]+57*math.sin(t*1.6)
                elapsed=self.time%DAY-(DAY-NIGHT)
                if wolf.outskirts and 48<elapsed<377:
                    u,v=wolf.outskirts
                    goal=(u+14*math.cos(t),v+10*math.sin(1.7*t))
                wolf.walk(goal,1.72 if wolf.outskirts else 1.15,dt,pens,self)
