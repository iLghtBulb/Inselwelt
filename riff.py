"""Klippenriff und kleine Sandbucht vor der Südwestküste."""
from functools import lru_cache
import math
import random

import pygame as pg


from insel import coast
from riffweg import CENTER, ROCKS, contains, silhouette


# Ein Meter je Pixel. Felsen und Kollisionsumrisse nutzen dieselbe Vorlage.
_ORIGIN = (-1240,285)
_SIZE = (875,895)
_STONE = ("#1e213d","#313552","#41496a","#5b6784","#7b8fa6","#9fadc0","#c1cdd3","#f3eddc")


def _local(point):
    return point[0]-_ORIGIN[0],point[1]-_ORIGIN[1]


def _sand(s):
    # Die diffuse Kante folgt am Wasser exakt dem Verlauf der Insel.
    rng = random.Random(43)
    for y in range(619,744):
        for x in range(-691,-638):
            edge = ((x+686)/42)**2+((y-680)/58)**2+.05*math.sin(y/3)
            if edge > 1.08:
                continue
            inset = coast(math.atan2(y,x))-math.hypot(x,y)
            if inset<0:
                continue
            tone = "#d49c59" if inset<5 else "#f3cd79" if inset<10 else "#ffe09a"
            color = pg.Color(tone)
            color.a = min(255,round((1.08-edge)*1300))
            s.set_at(_local((x,y)),color)
            if rng.randrange(41)==0 and edge<.9 and inset>10:
                s.set_at(_local((x,y)),rng.choice(("#fff1ba","#e9bc73")))


@lru_cache(maxsize=1)
def _shoal():
    s = pg.Surface(_SIZE, pg.SRCALPHA)
    rng = random.Random(127)
    # Jeder Felsen hat seine eigene Untiefe. Zwischen den Schwärmen bleibt
    # tiefblaues Wasser, damit die schmalen Durchfahrten zu erkennen sind.
    for color, factor in (("#157c9299",1.56),("#1b8fa1ba",1.21),
                          ("#199eac",.98),("#24b6b9",.80),("#50d2ce",.66)):
        for rock in ROCKS:
            x,y = _local(rock)
            r = rock[2]*factor
            edge = []
            for i in range(26):
                angle = i * math.tau / 26
                v = r + rng.randrange(-3,4)
                edge.append((x+v*math.cos(angle),y+.69*v*math.sin(angle)))
            pg.draw.polygon(s,color,edge)
    for rock in ROCKS:
        x,y = _local(rock)
        for _ in range(rock[2]):
            u,v = x+rng.randrange(-42,43),y+rng.randrange(-40,41)
            if s.get_at((u,v)).a:
                shade = rng.choice(("#178da1","#5fded8","#66d7d2","#b6fff1"))
                pg.draw.line(s,shade,(u,v),(u+rng.randrange(1,7),v))
    _sand(s)
    return s


def _rock(s, rock, frame):
    """Rechts liegen die senkrechten Schieferplatten im Schatten."""
    x,y = _local(rock)
    w,h,lean = rock[2:]
    rng = random.Random(x*4096 + y)
    def point(dx, height):
        return (round(x+w*dx+lean*height),round(y-h*height))

    def facet(tone,*pts):
        pg.draw.polygon(s,_STONE[tone],[point(*p) for p in pts])

    pg.draw.ellipse(s,"#176888",(x-w//2-2,y-w//5,w+8,w//3+6))
    pg.draw.ellipse(s,"#194361",(x-w//2,y-w//6,w+3,w//3+2))
    shape = silhouette(rock)
    left,right = shape[:6],shape[6:]
    a,b,c = -left[4][0],left[3][1],left[1][1]
    facet(1,*left,*right)
    facet(3,*left, (.13,.7),(.04,.34),(-.05,-.04),(-.31,-.02))
    facet(5,*left[:5],(.02,.85),(-.21,.47),(-.29,.17))
    facet(6,(-.26,b),(-a,.97),(a*.45,1),(.14,.92),(.04,.81),(-.2,b-.06))
    facet(4,(-.19,b-.04),(.04,.81),(-.06,.5),(-.08,.27),(-.23,.16))
    facet(2,(.04,.81),(.14,.92),(.24,.62),(.13,.5),(.04,.11),(-.07,.05))
    facet(3,(.29,.39),(.43,.23),(.25,.05),(.12,.01),(.22,.18))
    facet(4,(-.49,.05),(-.38,c),(-.31,c-.05),(-.27,.05))
    pg.draw.lines(s,_STONE[0],True,[point(*p) for p in left+right])
    pg.draw.lines(s,_STONE[7],False,[point(-.24,b),point(-a,.94),point(a*.4,.98)],1+w//38)
    if w >= 29:
        # Verschieden breite Risse und frisch abgebrochene Kanten.
        crack = rng.uniform(.26,.65)
        edge = [point(-.27,crack),point(-.15,crack-.04),point(-.08,crack-.02),
                point(.01,crack-.12),point(.15,crack-.16)]
        pg.draw.lines(s,_STONE[1],False,edge)
        pg.draw.lines(s,_STONE[6],False,[(x,y+1) for x,y in edge[:3]])
    for _ in range(w//3):
        dx,dy = rng.uniform(-.24,.19),rng.uniform(.08,.58)
        tone = rng.choice((2,3,5,6)) if dx<0 else rng.choice((1,2,4))
        pg.draw.line(s,_STONE[tone],point(dx,dy),point(dx+.04,dy+.025))
    # Gebrochene Schaumkronen. Die Wellen laufen je nach Fels versetzt ein.
    for i in range(13):
        phi = (frame+x+i//4) % 6
        angle = math.pi*i/12
        u = round(x+math.cos(angle)*(.54*w+phi))
        v = round(y+math.sin(angle)*(.10*w+phi*.9)+rng.randrange(3))
        color = ("#67dbd7","#aafbed","#fafff5","#e9fff8","#9af7ed","#56d2ce")[phi]
        pg.draw.line(s,color,(u-2,v),(u+w//12,v),1+(phi in (1,2,3)))


def _wreck(s, frame, effects=True):
    """Geborstener Kiel zwischen zwei Felsen, schräger Mast und zerrissenes Segel."""
    edge = "#361e32"
    def poly(color,*pts):
        pg.draw.polygon(s,color,pts)
    def line(color, width,*pts):
        pg.draw.lines(s,color,False,pts,width)

    if effects:
        pg.draw.ellipse(s,"#126884",(109,200,144,36))
        pg.draw.ellipse(s,"#173e58",(120,205,121,22))
    # Takelage, Rah und geknickter Mast.
    for start, end in (((163,108),(115,196)),((164,110),(236,183)),((178,106),(244,184))):
        line(edge,2,start,end)
    line(edge,9,(156,80),(193,208))
    line("#b55732",5,(156,80),(193,208))
    line("#fcbc65",2,(154,81),(190,206))
    wave = (0,1,3,4,3,1)[frame]
    poly("#952238",(155,81),(133,77),(114,82+wave),(123,87+wave),(116,95+wave),(137,91),(158,96))
    poly("#f44337",(154,82),(133,78),(117,82+wave),(128,87+wave),(137,86),(157,92))
    pg.draw.circle(s,"#ffcf52",(156,79),4)
    line(edge,6,(118,121),(206,95))
    line("#d0773e",3,(118,120),(206,94))
    # An der Unterkante hängen einzelne Fetzen. Ein Loch lässt Meer durchscheinen.
    sail = [(125,121),(199,99),(211,124),(213,143),(225,158),
            (205,156),(203,150),(199,159),(185,162),(190,143),(178,161),
            (166,162),(153,169),(152,156),(146,171),(134,179),(137,158),(134,142)]
    poly("#d9b685",*sail)
    poly("#fff3c9",(126,122),(199,100),(204,111),(206,132),(213,151),(199,146),
         (194,151),(189,140),(171,150),(155,153),(150,149),(141,163),(138,139))
    poly("#bf4338",(149,114),(168,108),(175,129),(186,147),(178,160),(162,163),(160,143))
    poly("#fb6948",(150,116),(166,111),(171,129),(160,137))
    pg.draw.lines(s,edge,True,sail,2)
    poly("#2b6576",(141,126),(150,123),(149,128),(144,135))
    poly("#297c8e",(195,121),(199,127),(196,139),(192,136))
    # Gebrochenes Heck und aufgestiegener Bug mit bronzenen Beschlägen.
    line(edge,6,(226,192),(266,159))
    line("#ed9950",2,(226,190),(265,158))
    hull = [(102,179),(153,196),(166,196),(177,207),(182,200),(190,207),
            (194,195),(223,183),(245,166),(256,166),(249,191),(233,210),
            (209,221),(193,224),(185,217),(180,228),(152,226),(122,215),(111,203)]
    poly("#703236",*hull)
    poly("#b7552e",*hull[:5],(170,212),(152,212),(113,199))
    poly("#b7552e",(193,197),(223,186),(251,167),(246,189),(219,205),(196,212))
    line(edge,3,(113,199),(143,211),(177,217))
    line(edge,3,(197,215),(223,205),(248,189))
    line("#ffab4a",4,(105,184),(151,200),(166,200))
    line("#ffab4a",4,(196,199),(225,186),(250,169))
    pg.draw.lines(s,edge,True,hull,3)
    for x,y in ((125,199),(143,205),(160,209),(205,204),(222,197),(236,188)):
        pg.draw.circle(s,"#e49745",(x,y),5)
        pg.draw.circle(s,"#311f33",(x,y),3)
    if not effects:
        return
    for x,y in ((153,237),(181,242),(214,230),(114,220)):
        line(edge,5,(x-8,y-2),(x+6,y+3))
        line("#e78b38",2,(x-9,y-3),(x+6,y+2))
    for i in range(20):
        x = 112+7*i
        y = round(230-.005*(x-170)**2 + (frame+i)%6)
        line("#befdf0" if i%3 else "#6cdbd6",2,(x,y),(x+5,y))


@lru_cache(maxsize=6)
def _tile(frame):
    art = _shoal().copy()
    for rock in sorted(ROCKS,key=lambda r:r[1]):
        _rock(art,rock,frame)
    return art


@lru_cache(maxsize=7)
def _ship(frame, effects=True):
    ship = pg.Surface((270,250),pg.SRCALPHA)
    _wreck(ship,frame,effects)
    return ship.subsurface((95,71,175,175))


def _ship_rect(center, scale):
    # Der Rumpf bricht im Original bei Pixel 194/211. Der Anker bleibt bei
    # jedem Zoom genau über dem Zielpunkt der Bootsfahrt.
    size = max(1,round(112*scale))
    return pg.Rect(center[0]-round(size*99/175), center[1]-round(size*140/175),size,size)


def wreck_at(cam, pixel):
    """Das Schiff ist anklickbar, sein Schatten, Gischt und Treibholz bleiben frei."""
    if cam.cave or not cam.bounds.collidepoint(pixel):
        return False
    rect = _ship_rect(cam.pixel(CENTER),cam.scale)
    if not rect.collidepoint(pixel):
        return False
    u = (pixel[0]-rect.x)*175//rect.width
    v = (pixel[1]-rect.y)*175//rect.height
    return bool(_ship(0,False).get_at((u,v)).a)


@lru_cache(maxsize=4)
def reef_icon(width,wreck):
    # Nahaufnahme der Bruchstelle für die kleine Dorfansicht.
    area = pg.Rect(0,0,274,274)
    area.center = _local(CENTER)
    image = _tile(0).subsurface(area).copy()
    if wreck:
        image.blit(_ship(0),(38,0))
    return pg.transform.smoothscale(image,(width,width))


def draw_reef(screen, cam, world, t):
    if cam.cave:
        return
    x,y = cam.pixel(CENTER)
    dest = pg.Rect(cam.pixel(_ORIGIN),tuple(round(length*cam.scale) for length in _SIZE))
    visible = dest.clip(cam.bounds)
    if not visible:
        return
    wreck = world.wreck_until > world.time
    frame = int(t*4)%6
    tile = _tile(frame)
    # Nur den sichtbaren Ausschnitt vergrößern. Auch ganz nah am Wrack bleibt
    # der Speicherbedarf auf etwa eine Bildschirmfläche begrenzt.
    factor = 1/cam.scale
    left = math.floor((visible.left-dest.left)*factor)
    top = math.floor((visible.top-dest.top)*factor)
    right = min(tile.width,math.ceil((visible.right-dest.left)*factor))
    bottom = min(tile.height,math.ceil((visible.bottom-dest.top)*factor))
    source = tile.subsurface((left,top,right-left,bottom-top))
    target = pg.Rect(dest.left+round(left/factor),dest.top+round(top/factor),
                     round(source.width/factor),round(source.height/factor))
    screen.blit(pg.transform.scale(source,target.size),target)
    if wreck:
        rect = _ship_rect((x,y),cam.scale)
        if rect.colliderect(cam.bounds):
            screen.blit(pg.transform.scale(_ship(frame),rect.size),rect)
    if cam.show_places or cam.zoom >= 2.5:
        title = "Klippenriff · Wrack" if wreck else "Klippenriff"
        cam.label(title,x,y+min(round(40*cam.scale)+12,cam.bounds.height//3),"#ffe298")
