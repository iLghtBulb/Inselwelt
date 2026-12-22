"""Nächtliche Jagd auf der Hauptinsel, Flucht der Herden und Gegenwehr."""
from dataclasses import dataclass, field
import math

import wege
from insel import in_forest, terrain
from kampf import damage
from regeln import DAY, NIGHT, LAND_SPEED, RIDE_SPEED, BEWEGUNG

DENS = ((397,-595),(635,-462),(488,-275))
OUTINGS = ((351,-831),(847,-270),(453,-2))
TRACK_DISTANCE = 125
AMBUSH_DISTANCE = 70
LOSE_DISTANCE = 165
CHASE_TIME = 125
SCENT_DISTANCE = 530
SCOUT_END = 377
BITE_DELAY = 6
JAGDTEMPO = 2.5 * BEWEGUNG
FLEE_SPEED = {"Schaf":1.8*BEWEGUNG, "Kuh":1.55*BEWEGUNG, "Pferd":4.2*BEWEGUNG}
PREY_NAME = {"Schaf":"ein Schaf", "Kuh":"eine Kuh", "Pferd":"ein Pferd"}
DRY_TERRAIN = ("Wald","Wiese","Grasland","Hügel","Strand","Furt")


def blocked(a,b,pens):
    """Auch einen schmalen Zaun darf ein großer Zeitschritt nicht überspringen."""
    return any(pen.blocks(a,b) for pen in pens)


def escape_goal(world,pos,threat,pens,distance=5):
    """Vom Wolf weg, bei versperrtem Weg seitlich ausweichen statt stehenzubleiben."""
    x,y=pos
    angle=math.atan2(y-threat[1],x-threat[0])
    for turn in (0,1,-1,2,-2,3,-3,4,-4,5,-5,6,-6,7,-7,8):
        a=angle+turn*math.pi/8
        end=x+distance*math.cos(a),y+distance*math.sin(a)
        if wege.clear_step(world,pos,end) and not blocked(pos,end,pens):
            return end
    return pos


@dataclass
class Escape:
    """Fluchtroute in Metern. Rückweg über dieselben freien Wegstücke zur Weidespur."""
    pos: tuple
    start: float
    threat: tuple
    until: float
    left: bool = False
    back: list = field(default_factory=list)

    def run(self,world,animal,dt,pens):
        rest=FLEE_SPEED[animal.species]*(.8 if animal.young else 1)*dt
        start=self.pos
        # Nur geprüfte Teilstrecken zurücklegen, auch beim schnellsten Pferd.
        while rest>1e-8:
            distance=min(5,rest)
            goal=escape_goal(world,self.pos,self.threat,pens,distance)
            if goal==self.pos or (start!=self.pos and (
                    not wege.clear_step(world,start,goal) or blocked(start,goal,pens))):
                return
            if (not self.back or math.dist(self.back[-1],goal)>8
                    or not wege.clear_step(world,self.back[-1],goal)
                    or blocked(self.back[-1],goal,pens)):
                self.back.append(self.pos)
            self.left=goal[0]<self.pos[0]
            self.pos=goal
            rest-=distance

    def return_home(self,world,animal,dt):
        remaining=1.6*BEWEGUNG*dt
        start=self.pos
        while self.back and remaining>0:
            goal=self.back[-1]
            distance=math.dist(self.pos,goal)
            self.left=goal[0]<self.pos[0]
            if distance>remaining:
                f=remaining/distance
                x,y=self.pos
                step=x+(goal[0]-x)*f,y+(goal[1]-y)*f
            else:
                step=goal
            # Seit der Flucht kann ein Baum gewachsen oder ein Haus entstanden sein.
            if blocked(self.pos,step,world.fences):
                return
            if start!=self.pos and not wege.clear_step(world,start,step):
                return
            path=wege.detour(world,self.pos,step,goal)
            if path is not None:
                if path:
                    self.back[-1:]=reversed(path)
                return
            self.pos=step
            remaining-=distance
            if step==goal:
                self.back.pop()
        if not self.back:
            animal.hold(self.start,world.time-self.start)
            animal.escape=None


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
    chase_start: float = 0
    patrol_phase: float = 0
    outskirts: tuple | None = None
    scent: tuple | None = None
    via: list = field(default_factory=list)

    def release(self):
        self.prey = self.caught_at = self.scent = None
        self.via.clear()

    @property
    def label(self):
        if not self.prey:
            return "Folgt einer Fährte" if self.scent else "Wolf"
        name=self.prey.species if hasattr(self.prey,"species") else self.prey.name
        return "Jagt "+name

    def territory(self,point,limit):
        if self.outskirts:
            return math.dist(self.den,point)<SCENT_DISTANCE+20 and terrain(*point) in ("Wald","Grasland","Wiese")
        return math.dist(self.den,point)<limit and terrain(*point)=="Wald"

    def walk(self,goal,speed,dt,pens,world):
        if not self.via:
            for fence in world.fences:
                if fence.opened and fence.contains(self.pos)!=fence.contains(goal):
                    if fence.contains(goal):
                        self.via=fence.entrance(self.pos)
                    else:
                        x,y=fence.gate
                        self.via=[fence.gate,(x,y+1)]
                    break
        if self.via:
            goal=self.via[0]
        distance = math.dist(self.pos,goal)
        if not distance:
            if self.via:
                self.via.pop(0)
            return
        gap=1.5 if self.prey and not self.via else 0
        f = min(max(0,distance-gap),dt*speed)/distance
        x,y = self.pos
        step = x+(goal[0]-x)*f,y+(goal[1]-y)*f
        path=wege.detour(world,self.pos,step,goal)
        if path is not None:
            self.via=path[:-1]
            return
        # Eine begonnene Jagd darf über den Waldrand führen. Außerhalb des
        # Reviers kann der Wolf auch nach Ende der Jagd wieder zurücklaufen.
        allowed=(self.territory(step,175) or
                 (self.prey or self.scent or not self.territory(self.pos,175)) and
                 terrain(*step) in DRY_TERRAIN)
        avoiding_fire=(world._fire_cover(step) and
                       math.dist(step,world.fire_pos)<=math.dist(self.pos,world.fire_pos))
        if allowed and wege._ground(self.pos,step,False) and not blocked(self.pos,step,world.fences) and not avoiding_fire:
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
        self.lost_dens = set()
        self.scattered = []
        self.fed_until = 0
        self.next_scent = 0

    @property
    def pack_size(self):
        return len(DENS)-len(self.lost_dens)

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
        job = "Jagt einen Wolf"
        if auto and wolf.prey is not None and wolf.prey is not p:
            job = "Schützt die Schafe" if getattr(wolf.prey,"species",None)=="Schaf" else "Vertreibt einen Wolf"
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
            self.lost_dens.add(wolf.den)
            for hunter in self.people:
                if hunter.task in ("Wolf","Flucht") and hunter.target is wolf:
                    hunter.go("Jagd beendet" if hunter.task=="Wolf" else "In Sicherheit")
        else:
            if wolf.prey is not p and math.dist(wolf.pos,p.pos)<=4:
                # Wer sich dazwischenstellt, lenkt den Wolf von der Beute ab.
                wolf.release()
                wolf.prey=p
                wolf.chase_start=self.time
            if p.task == "Wolf" and not p.weapon:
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

    def _fire_cover(self,point):
        return self.fire and self.fire_pos and math.dist(point,self.fire_pos)<80

    def _exposed(self,p):
        return (not self._fire_cover(p.pos)
                and not any(math.dist(p.pos,igloo)<6 for igloo in self.igloos))

    def _huntable(self,a):
        return (a.alive and a.species in FLEE_SPEED and not a.rider
                and not (a.pen and a.pen.closed))

    def _forest_scents(self,scan,pens):
        """Freie Wölfe nähern sich verschiedenen Tieren im gesamten Wald.

        Alle drei Sekunden die letzte bekannte Position auffrischen. Erst auf
        kurze Distanz beginnt die schnelle Jagd mit Flucht und Zeitlimit.
        """
        elapsed=self.time%DAY-(DAY-NIGHT)
        free=[w for w in self.wolves if not w.prey and self.time>=w.bite_at
              and not (w.outskirts and elapsed<SCOUT_END)]
        if not free:
            return
        routes=[]
        for index,(animal,point) in enumerate(scan):
            if not in_forest(*point) or terrain(*point)!="Wald" or any(w.prey is animal for w in self.wolves):
                continue
            for wolf in free:
                if not blocked(wolf.pos,point,pens):
                    routes.append((math.dist(wolf.pos,point),wolf,index))
        assigned={}
        taken=set()
        for _,wolf,index in sorted(routes,key=lambda route:route[0]):
            if wolf not in assigned and index not in taken:
                assigned[wolf]=scan[index][1]
                taken.add(index)
        for wolf in free:
            wolf.scent=assigned.get(wolf)

    def _track(self,wolf,visitors,scan,pens):
        """Dasselbe Ziel verfolgen, auch wenn es inzwischen den Wald verlassen hat."""
        prey=wolf.prey
        if prey is not None:
            if hasattr(prey,"species"):
                point=prey.position(self.time) if self._huntable(prey) and self.time>=self.fed_until else None
            else:
                point=prey.pos if prey in visitors and prey.needs.alive else None
            if (point is not None and math.dist(wolf.pos,point)<LOSE_DISTANCE
                    and (hasattr(prey,"species") or
                         math.dist(wolf.den,point)<(SCENT_DISTANCE+145 if wolf.outskirts else 345))
                    and not self._fire_cover(point) and not blocked(wolf.pos,point,pens)
                    and terrain(*point) in DRY_TERRAIN):
                if self.time-wolf.chase_start<CHASE_TIME:
                    return point
                # Nach einer langen erfolglosen Jagd braucht der Wolf eine
                # Ruhepause. Sonst holt er dieselbe Beute durchgehend ein.
                wolf.bite_at=max(wolf.bite_at,self.time+CHASE_TIME)
            wolf.release()
        if self.time<wolf.bite_at:
            return None
        # Menschen in unmittelbarer Nähe, Lämmer und Schafe haben Vorrang
        # vor den größeren Tieren. Ein anderer Wolf kann eine zweite Spur aufnehmen.
        best=math.inf
        target=None
        for p in visitors:
            distance=math.dist(wolf.pos,p.pos)
            if (p.needs.alive and distance<min(best,TRACK_DISTANCE)
                    and wolf.territory(p.pos,240) and not blocked(wolf.pos,p.pos,pens)):
                wolf.prey,target,best=p,p.pos,distance
        if best>30 and self.time>=self.fed_until:
            for a,point in scan:
                distance=math.dist(wolf.pos,point)
                cost=distance+(0 if a.young or a.species=="Schaf" else 38)
                if (distance<=AMBUSH_DISTANCE and cost<best and a.alive
                        and not any(w.prey is a for w in self.wolves)
                        and (terrain(*point)=="Wald" or wolf.territory(point,240))
                        and not blocked(wolf.pos,point,pens)):
                    wolf.prey,target,best=a,point,cost
        if target is not None:
            wolf.chase_start=self.time
            wolf.scent=None
            wolf.via.clear()
            if hasattr(wolf.prey,"species"):
                self.log("Ein Wolf jagt "+PREY_NAME[wolf.prey.species]+".")
        return target

    def _bite_animal(self,wolf,point):
        if (math.dist(wolf.pos,point)>3 or not wege.clear_step(self,wolf.pos,point)
                or blocked(wolf.pos,point,self.fences)):
            wolf.caught_at=None
        elif wolf.caught_at is None:
            wolf.caught_at=self.time
        elif self.time-wolf.caught_at>=BITE_DELAY:
            animal=wolf.prey
            wolf.caught_at=self.time
            animal.hp=max(0,animal.hp-1)
            if animal.hp:
                self.log("Ein Wolf beißt "+PREY_NAME[animal.species]+".")
                return
            animal.alive=False
            self.log("Ein Wolf hat "+PREY_NAME[animal.species]+" gerissen.")
            self.fed_until=(self.wolf_night+1)*DAY
            for other in self.wolves:
                if other.scent or hasattr(other.prey,"species"):
                    other.release()

    def _bite_person(self,wolf,p):
        wolf.bite_at=self.time+45
        if not self.protect(p):
            p.needs.hurt()
        if not p.needs.alive:
            wolf.release()
            self.death(p,"Wolf")
            return
        self.log("Ein Wolf greift "+p.name+" an!")
        if p.weapon and p.task!="Wolf":
            self._strike_wolf(p,wolf)

    def _scatter(self,a,wolf):
        if a.rest_until>self.time or not self._huntable(a):
            return
        if a.pen:
            if math.dist(wolf.pos,a.pen.gate)>math.dist(wolf.pos,a.position(self.time)):
                from gehege import leave_pen
                leave_pen(a,self.time)
            return
        if a.escape is None:
            a.escape=Escape(a.position(self.time),self.time,wolf.pos,self.time+6)
            self.scattered.append(a)
        else:
            a.escape.threat=wolf.pos
            a.escape.until=self.time+6

    def _move_herd(self,dt,pens):
        returning=[]
        for animal in self.scattered:
            escape=animal.escape
            if not animal.alive or animal.rider or animal.pen:
                if not animal.alive and escape:
                    animal.home=escape.pos
                    animal.trail=None
                animal.escape=None
            elif animal.rest_until<=self.time:
                if escape.until>self.time:
                    escape.run(self,animal,dt,pens)
                else:
                    escape.return_home(self,animal,dt)
            if animal.escape is not None:
                returning.append(animal)
        self.scattered=returning

    def _react(self,outside,visitors,pens):
        for p in outside:
            if p.manual or p.task=="Wolf" or not p.needs.alive:
                continue
            danger=min((w for w in self.wolves if w.prey is p or
                        (math.dist(p.pos,w.pos)<42 and not blocked(w.pos,p.pos,pens))),
                       key=lambda w:math.dist(w.pos,p.pos),default=None) if p in visitors else None
            if danger and (not p.weapon or danger.prey is p and math.dist(p.pos,danger.pos)>6):
                # Der Fluchtweg muss einen vollen Bewegungsschritt abdecken.
                speed=RIDE_SPEED if p.horse else LAND_SPEED
                goal=escape_goal(self,p.pos,danger.pos,pens,speed+1)
                if goal==p.pos:
                    goal=escape_goal(self,p.pos,danger.pos,pens)
                p.go("Flieht vor einem Wolf",goal,"Flucht",danger)
                continue
            if p.task=="Flucht":
                p.go("In Sicherheit")
            if p.weapon and p in visitors:
                # Erst beim Einholen zur Gegenwehr übergehen. Andere Bewaffnete
                # können als Helfer auch aus größerer Entfernung eingreifen.
                for wolf in self.wolves:
                    if wolf.prey is None:
                        continue
                    if wolf.prey is p and math.dist(p.pos,wolf.pos)>6:
                        continue
                    if math.dist(p.pos,wolf.pos)<65 and not blocked(wolf.pos,p.pos,pens):
                        self.command(p,"Wolf",wolf,auto=True)
                        break

    def _patrol(self,wolf,pens,dt):
        if wolf.scent:
            wolf.walk(wolf.scent,2.1*BEWEGUNG,dt,pens,self)
            return
        t=(self.time%DAY)*.017*BEWEGUNG+wolf.patrol_phase
        goal=wolf.den[0]+62*math.sin(t),wolf.den[1]+57*math.sin(t*1.6)
        elapsed=self.time%DAY-(DAY-NIGHT)
        if wolf.outskirts and 48<elapsed<SCOUT_END:
            u,v=wolf.outskirts
            goal=u+14*math.cos(t),v+10*math.sin(1.7*t)
        wolf.walk(goal,(1.72 if wolf.outskirts else 1.15)*BEWEGUNG,dt,pens,self)

    def _scout(self,day,visitors,pens):
        # In jeder dritten Nacht kann ein Wolf eine frische Fährte bis zum
        # Ort der Dämmerung verfolgen. Danach muss er die Person neu finden.
        routes=sorted(((math.dist(w.den,p.pos),w,p.pos) for w in self.wolves for p in visitors
                       if math.dist(w.den,p.pos)<=SCENT_DISTANCE),key=lambda route:route[0])
        for _,wolf,point in routes:
            if (terrain(*point) in ("Grasland","Wiese") and not blocked(wolf.den,point,pens)
                    and wege._ground(wolf.den,point,False)):
                wolf.outskirts=point
                return
        scout=self.wolves[(day//3)%len(self.wolves)]
        scout.outskirts=OUTINGS[DENS.index(scout.den)]

    def wolf_tick(self,dt,night):
        if not night:
            if self.wolf_night is not None:
                self.wolves.clear()
                self.wolf_night=None
                for p in self.people:
                    if p.task in ("Wolf","Flucht"):
                        p.go("Jagd beendet" if p.task=="Wolf" else "In Sicherheit")
            if self.scattered:
                self._move_herd(dt,[])
            return
        day=int(self.time//DAY)
        first=day!=self.wolf_night
        if first:
            self.wolf_night=day
            self.next_scent=self.time
            self.wolves=[Wolf(pt,pt,patrol_phase=2*i) for i,pt in enumerate(DENS)
                         if pt not in self.lost_dens]
        if not self.wolves and not self.scattered:
            return
        pens=[f for f in self.fences if f.closed]
        outside=[p for p in self.people if p.needs.alive and not
                 (p.forest or p.cave or p.inside or p.aboard or p.on_rock)]
        visitors=[p for p in outside if self._exposed(p)]
        if first and day%3==1 and self.wolves:
            self._scout(day,visitors,pens)
        scan=[]
        sniff=self.time>=self.next_scent
        if sniff:
            self.next_scent=self.time+3
            for animal in self.animals:
                if self._huntable(animal):
                    point=animal.position(self.time)
                    if not self._fire_cover(point):
                        scan.append((animal,point))
        goals={wolf:self._track(wolf,visitors,scan,pens) for wolf in self.wolves}
        if sniff and self.time>=self.fed_until:
            self._forest_scents(scan,pens)
        for wolf,goal in goals.items():
            for animal,point in scan:
                if math.dist(point,wolf.pos)<42 and not blocked(wolf.pos,point,pens):
                    self._scatter(animal,wolf)
            if goal is None:
                self._patrol(wolf,pens,dt)
                continue
            if hasattr(wolf.prey,"species"):
                self._scatter(wolf.prey,wolf)
            wolf.walk(goal,JAGDTEMPO,dt,pens,self)
        self._react(outside,visitors,pens)
        for wolf in self.wolves[:]:
            prey=wolf.prey
            if prey is None:
                continue
            if hasattr(prey,"species"):
                self._bite_animal(wolf,prey.position(self.time))
            elif not prey.needs.alive:
                wolf.release()
            elif (self.time>=wolf.bite_at and math.dist(wolf.pos,prey.pos)<4
                  and wege.clear_step(self,wolf.pos,prey.pos) and not blocked(wolf.pos,prey.pos,self.fences)):
                self._bite_person(wolf,prey)
        if self.scattered:
            self._move_herd(dt,self.fences)
