"""Der freistehende Fels im Westsee und die Steilküste der Waldinsel."""
import math
from dataclasses import dataclass
from functools import lru_cache

import waldinsel
from regeln import DAY, DAWN, DAYLIGHT, LAND_SPEED

CLIMBS = {"Hochklettern": 20, "Hinunterklettern": 15}
TOP_RX, TOP_RY = 36, 22

# Westkante der Felswand in der Waldinsel-Grafik, je ein Punkt alle 20 m.
_RIM = (285,251,249,245,242,231,236,243,255,255,251,250,247,254,257,263,274,290,308)


def _rim(y):
    step = (y+520)/20
    i = min(len(_RIM)-2, int(step))
    return _RIM[i] + (step-i)*(_RIM[i+1]-_RIM[i])


@dataclass(frozen=True)
class Ledge:
    name: str
    forest: bool
    pos: tuple
    top: tuple
    foot: tuple
    radius: int

    def contains(self, point):
        """Grundfläche der Wand einschließlich der begehbaren Oberseite."""
        x,y = point
        if self.forest:
            return -520 <= y <= -160 and x >= _rim(y) and waldinsel.land(x,y)
        return ((x-self.pos[0])/self.radius)**2 + ((y-self.pos[1])/46)**2 <= 1

    def on_top(self, point):
        if self.forest:
            return self.contains(point)
        x,y = point
        return ((x-self.top[0])/TOP_RX)**2 + ((y-self.top[1])/TOP_RY)**2 <= 1

    @lru_cache(maxsize=2)
    def boundary(self):
        """Für die Kartenmarkierung dieselbe Kante wie für den Absturz verwenden."""
        if not self.forest:
            return [(self.top[0]+TOP_RX*math.cos(i*math.tau/120),
                     self.top[1]+TOP_RY*math.sin(i*math.tau/120)) for i in range(120)]
        west,east = [],[]
        for y in range(-520,-159,2):
            left = _rim(y)
            if not waldinsel.land(left,y):
                continue
            lo,hi = left,350
            while hi-lo > .1:
                middle = (lo+hi)/2
                if waldinsel.land(middle,y):
                    lo = middle
                else:
                    hi = middle
            west.append((left,y))
            east.append((lo,y))
        return west + east[::-1]

    def below(self, point):
        if self.forest:
            y = min(-160,max(-520,point[1]))
            return _rim(y)-9, y
        return self.foot


ROCK = Ledge("Seefelsen",False,(-585,-217),(-585,-233),(-585,-165),52)
CLIFF = Ledge("Klippe",True,waldinsel.CLIFF,(283,-343),(246,-343),180)


def climb_position(p):
    """Während des Kletterns die Figur an der Wand entlang bewegen."""
    if p.work and p.task in CLIMBS:
        destination = p.target.below(p.pos) if p.summit else p.target.top
        t = 1 - p.work / CLIMBS[p.task]
        return tuple(start + t*(end-start) for start,end in zip(p.pos,destination))
    return p.pos


def wants_to_climb(world,p):
    ledge = CLIFF if p.forest else ROCK
    # Einmal die Aussicht erkunden, wenn Versorgung und Tageslicht reichen.
    return (not p.mind.knows(ledge.name) and not p.cargo and p.needs.water
            and p.needs.eaten >= p.needs.required and p.needs.hearts >= 2
            and world.time-p.born >= world.adult_age and p not in world.council.crew
            and max(p.personality.curiosity,p.personality.courage) >= 70
            and world.weather in ("Sonnig","Bewölkt")
            and world.time % DAY + math.dist(p.pos,ledge.foot)/LAND_SPEED + 180 < DAWN+DAYLIGHT)


def climbing_command(world,p,action,point,auto,fail):
    if p.cave:
        return fail("Dafür zuerst die Mine verlassen.")
    if action == "Hochklettern" and not p.summit:
        ledge = CLIFF if p.forest else ROCK
        if p.forest:
            path = waldinsel.route(p.pos,ledge.foot)
            if not path:
                return fail("Kein Weg zur Klippe.")
            p.go("Klettert hoch",ledge.foot,action,ledge,path[:-1])
        else:
            world.go_land(p,"Klettert hoch",ledge.foot,action,ledge)
        world.leave(p)
    elif not p.summit:
        return fail("Die Figur ist schon unten.")
    elif action == "Hinunterklettern":
        p.go("Klettert hinunter",p.pos,action,p.summit)
    elif action == "Ziel" and point and not auto:
        p.go("Auf der Kante",point,"Gipfel")
    else:
        return fail("Erst hinunterklettern.")
    p.manual = not auto
    return True


def finish_climb(world,p,task,ledge):
    if task == "Hochklettern":
        p.pos,p.summit = ledge.top,ledge
        p.go("Auf der Klippe" if ledge.forest else "Auf dem Seefelsen")
        p.wait = 25
        if not p.mind.knows(ledge.name):
            world.learn(p,ledge.name)
            world.say(p,"Von der Klippe sehe ich weit aufs Meer!" if p.forest else
                      "Vom Felsen aus kann ich den ganzen Westsee überblicken!")
    else:
        p.pos,p.summit = ledge.below(p.pos),None


def detour(p,step):
    """Eine anstehende Kollision am Fuß der Wand umgehen, auch mit dem Boot."""
    x,y = p.pos
    if p.forest:
        if x < 225 or y < -525 or y > -155 or not CLIFF.contains(step):
            return False
        if CLIFF.contains(p.goal):
            p.go("Am Fuß der Klippe")
            return True
        # Auf der Landseite westlich der gesamten Wand vorbeigehen.
        path = [(216,y),(216,min(-155,max(-525,p.goal[1])))]
    else:
        cx,cy = ROCK.pos
        if abs(x-cx)>56 or abs(y-cy)>50 or not ROCK.contains(step):
            return False
        if ROCK.contains(p.goal):
            p.go("Am Fuß des Seefelsens")
            return True
        # Kürzerer Bogen auf einer etwas größeren Ellipse um den Fels.
        start = math.atan2((y-cy)/46,(x-cx)/ROCK.radius)
        end = math.atan2((p.goal[1]-cy)/46,(p.goal[0]-cx)/ROCK.radius)
        turn = math.remainder(end-start,math.tau)
        count = max(1,math.ceil(abs(turn)/.55))
        angles = (start+turn*i/count for i in range(count+1))
        path = [(cx+58*math.cos(a),cy+51*math.sin(a)) for a in angles]
    p.waypoints = path[1:] + [p.goal] + p.waypoints
    p.goal = path[0]
    return True
