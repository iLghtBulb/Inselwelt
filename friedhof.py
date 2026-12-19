"""Die Bestattenden wählen selbst eine Ruhestätte in der Nähe ihrer Siedlung."""
from dataclasses import dataclass
from functools import cached_property
import math

import hoehle
import waldinsel
import wege
from insel import CAVE, HILL, LAKES, terrain, water


@dataclass(frozen=True)
class Cemetery:
    center: tuple
    forest: bool = False

    @cached_property
    def bounds(self):
        x,y = self.center
        return x-56,y-46,x+56,y+46

    @cached_property
    def plots(self):
        x,y = self.center
        return tuple((x+dx,y+dy) for dy in (-27,0,27) for dx in (-39,-14,14,39))

    @cached_property
    def paths(self):
        x,y = self.center
        return (((x,y-46),(x,y+46)),) + tuple(
            ((x-56,y+dy),(x+56,y+dy)) for dy in (-13.5,13.5,40))

    def approach(self,start,plot):
        """Am nächsten Querweg hineingehen, dann erst zum Grab abbiegen."""
        if start==plot:
            return []
        rows = [a[1] for a,b in self.paths[1:] if abs(a[1]-plot[1])<=14]
        aisle = min(rows,key=lambda y:abs(y-start[1]))
        left,top,right,bottom = self.bounds
        if left <= start[0] <= right and top <= start[1] <= bottom:
            return [(start[0],aisle),(plot[0],aisle)]
        middle = self.center[0]
        gates = [(left,aisle),(right,aisle),(middle,top),(middle,bottom)]
        gate = min(gates,key=lambda pt:math.dist(start,pt)+abs(pt[1]-aisle)+abs(pt[0]-plot[0]))
        path = [gate]
        if gate[1]!=aisle:
            path.append((middle,aisle))
        return path+[(plot[0],aisle)]


def _between_doors(world,center):
    """Eingänge und die Wege zwischen Häusern, Wasserstellen und Lager freihalten."""
    x,y = center
    doors = [h.pos for h in world.houses]
    other = list(world.wells)+[pt for pt in (world.chest_pos,world.fire_pos,world.forge) if pt]
    for i,a in enumerate(doors):
        if abs(a[0]-x)<93 and abs(a[1]+15-y)<85:
            return True
        for b in doors[:i]+other:
            n = max(1,math.ceil(math.dist(a,b)/12))
            for j in range(n+1):
                if (abs(a[0]+(b[0]-a[0])*j/n-x)<68 and
                        abs(a[1]+(b[1]-a[1])*j/n-y)<58):
                    return True
    return False


def _open(world,center,forest):
    x,y = center
    if not wege.land(center,forest) or not wege.free_area(world,center,132,112,forest):
        return False
    if forest:
        if (math.dist(center,waldinsel.GEYSER)<112 or waldinsel.mountainside(x,y,86)
                or math.dist(center,waldinsel.DOCK)<95
                or any(g.hp>0 and math.dist(center,g.pos)<110 for g in world.guards)):
            return False
    else:
        if math.dist(center,CAVE)<100 or math.dist(center,HILL)<243 or _between_doors(world,center):
            return False
        if any(not n.cave and not n.depleted and n.kind in ("Stein","Beeren")
               and abs(n.pos[0]-x)<65 and abs(n.pos[1]-y)<56 for n in world.nodes):
            return False
        for obj in [*world.fields,*world.fences]:
            if abs(obj.pos[0]-x)<70 and abs(obj.pos[1]-y)<60:
                return False
    # Zehn Meter Puffer am Ufer. Auch schmale Arme des Bachs ausschließen.
    return all(wege.land((x+dx,y+dy),forest)
               for dx in range(-66,67,12) for dy in range(-56,57,14))


def _reserved(world,p):
    return {b.pos for b in world.graves if b.same_place(p)} | {
        b.plot for b in world.bodies if b.same_place(p) and b.plot and b.carrier is not p}


def _view_distance(point):
    return min(math.dist(point,HILL),
               *(abs(math.dist(point,(x,y))-max(rx,ry)) for x,y,rx,ry,_ in LAKES))


def _score(p,plot,doors,existing):
    """Weg mit Last, Gemeinschaft, Sicherheit und Aussicht haben je nach Person anderes Gewicht."""
    traits = p.personality
    score = math.dist(p.pos,plot)
    if existing:
        score -= 120 + 3*traits.teamwork
    if doors:
        score += min(math.dist(plot,d) for d in doors)*traits.teamwork/100
    if not p.forest:
        if terrain(*plot)=="Wald":
            score += traits.caution
        if traits.curiosity>=70:
            score += min(300,_view_distance(plot))*traits.curiosity/200
        if any(water(p.pos[0]+(plot[0]-p.pos[0])*i/20,p.pos[1]+(plot[1]-p.pos[1])*i/20)
               for i in range(1,20)):
            score += 2*traits.caution
    return score


def _choices(p,doors):
    # Der Fund kann schon an einem guten Platz liegen. Andernfalls von dort
    # und vom nächsten Haus aus immer weitere Lichtungen in Betracht ziehen.
    x,y = p.pos
    if p.forest:
        yield waldinsel.GLADE
    for dx in (39,-39,14,-14):
        for dy in (27,-27,0):
            yield x+dx,y+dy
    origins = [p.pos]
    if doors:
        origins.append(min(doors,key=lambda d:math.dist(p.pos,d)))
    for radius in (85,145,215,295,390,510,640):
        for u,v in origins:
            for i in range(16):
                angle = math.tau*i/16
                yield round(u+radius*math.cos(angle)),round(v+radius*math.sin(angle))


def _mine_plot(world,p,used):
    floor = world.mine.floors[p.depth]
    keep_clear = [*floor.up,*floor.down]
    if not p.depth:
        keep_clear.append(hoehle.ENTRY)
    for radius in (0,5,9,14,20):
        for i in range(12):
            point = (p.pos[0]+radius*math.cos(math.tau*i/12),p.pos[1]+radius*math.sin(math.tau*i/12))
            if (all(math.dist(point,q)>4 for q in keep_clear) and
                    all(math.dist(point,q)>3 for q in used) and floor.can_bury(point)
                    and floor.route(p.pos,point)):
                return point
    return None


def nearby_grave(floor,pos):
    """Am Ausgang oder einer Leiter das Grab direkt daneben ausheben."""
    if not floor.lit(*pos):
        return None
    if floor.can_bury(pos):
        return pos
    for dx,dy in ((4,0),(-4,0),(0,-4),(0,4),(3,2),(-3,2),(3,-2),(-3,-2)):
        point=pos[0]+dx,pos[1]+dy
        if floor.can_bury(point) and floor.route(pos,point)==[point]:
            return point
    return None


def choose_plot(world,p):
    used = _reserved(world,p)
    if p.cave:
        return None,_mine_plot(world,p,used),"Ich halte in der Mine den Zugang und die Leitern frei."
    doors = [] if p.forest else [h.pos for h in world.houses]
    choices = []
    for site in world.cemeteries:
        if site.forest!=p.forest:
            continue
        free = [pt for pt in site.plots if pt not in used and wege.free_position(world,pt,p.forest,6)]
        if free:
            # Begonnene Reihen zuerst auffüllen, auch wenn bereits zwei
            # Bestattende gleichzeitig zum Friedhof unterwegs sind.
            taken = [pt for pt in site.plots if pt in used]
            def placement(q):
                row = [pt for pt in taken if pt[1]==q[1]]
                gap = min((math.dist(q,pt) for pt in row or taken),default=0)
                return not row,gap,math.dist(q,p.pos)
            plot = min(free,key=placement)
            choices.append((_score(p,plot,doors,True),site,plot,True))
    # Bei einem nahen freien Platz lohnt kein zweiter Friedhof.
    if not choices or min(c[0] for c in choices)>0:
        for center in _choices(p,doors):
            if not _open(world,center,p.forest):
                continue
            site = Cemetery(center,p.forest)
            plot = min(site.plots,key=lambda q:math.dist(q,p.pos))
            choices.append((_score(p,plot,doors,False),site,plot,False))
            if len(choices)>=18:
                break
    if not choices:
        return None,None,""
    _,site,plot,existing = min(choices,key=lambda c:c[0])
    if not existing:
        world.cemeteries.append(site)
    if existing:
        reason = "Ich nehme den freien Platz in der Grabreihe auf unserem Friedhof."
    elif p.forest:
        reason = "Ich lege das Grab auf der Waldinsel abseits der Zelte an."
    elif p.personality.curiosity>=70 and _view_distance(plot)<125:
        reason = "Ich wähle für den Friedhof den Platz mit Aussicht."
    elif doors:
        dx = site.center[0]-sum(x for x,y in doors)/len(doors)
        dy = site.center[1]-sum(y for x,y in doors)/len(doors)
        direction = ("östlich" if dx>0 else "westlich") if abs(dx)>abs(dy) else ("südlich" if dy>0 else "nördlich")
        reason = f"Ich lege den Friedhof {direction} vom Dorf an. Dort bleiben die Wege frei."
    else:
        reason = "Ich grabe hier. Der Boden ist trocken und es gibt Platz für weitere Gräber."
    return site,plot,reason


def step_aside(world,p):
    """Nach getaner Arbeit tritt die Figur zurück. Keine Bewegung per Teleport."""
    if p.cave:
        step=world.mine.floors[p.depth].gravestep(p.pos)
        if step:
            p.go("Grab fertig",step,"Vom Grab")
        return
    x,y=p.pos
    for dx,dy in ((0,-13.5),(-12,0),(12,0),(0,13.5),(0,-5),(-6,0),(6,0),(0,5)):
        point=x+dx,y+dy
        if (wege.free_position(world,point,p.forest)
                and wege.land((x+dx/2,y+dy/2),p.forest)):
            p.go("Grab fertig",point,"Vom Grab")
            return
