"""Die Knarr, ihre Werft und das Segeltuch. Alle Maße sind Pixel der Originalgrafik."""
from functools import lru_cache
import math

import pygame as pg

INK = "#272038"
GOLD = "#ffca57"
WALNUT = "#683430"
CLOTH = ("#9285a0", "#ceaf95", "#eed8af", "#fff1c8", "#fffce8")
MADDER = ("#79273c", "#ae3044", "#d84240", "#f25b44", "#ff8e59")


def _sewing():
    s = pg.Surface((46,40),pg.SRCALPHA)
    # Tisch und gusseiserne Füße
    pg.draw.ellipse(s,(25,22,44,90),(1,32,44,8))
    for x in (6,34):
        s.fill(INK,(x,26,6,11))
        s.fill("#73515a",(x+1,28,2,7))
        s.fill(INK,(x-1,36,8,2))
    s.fill(INK,(1,22,44,7))
    s.fill("#ae5c35",(3,24,40,3))
    s.fill(GOLD,(3,23,40,1))
    # Das Tuch hängt unter dem Nähfuß über die Tischkante.
    s.fill(INK,(5,21,15,14))
    for i in range(3):
        c = CLOTH if i==1 else MADDER
        s.fill(c[2],(6+4*i,22,5,12))
        s.fill(c[4],(6+4*i,22,2,10))
        s.fill(c[1],(9+4*i,25,1,9))
    for r,c in ((8,INK),(7,"#b57840"),(6,GOLD),(5,INK),(4,"#604356")):
        pg.draw.circle(s,c,(36,13),r)
    for dx,dy in ((3,3),(3,-3)):
        pg.draw.line(s,GOLD,(36-dx,13-dy),(36+dx,13+dy))
    pg.draw.circle(s,INK,(36,13),2)
    s.fill(INK,(23,1,6,6))
    s.fill(MADDER[3],(24,2,4,4))
    pg.draw.lines(s,"#fff4ca",False,[(26,3),(13,3),(11,19)])
    pg.draw.polygon(s,INK,[(7,6),(29,6),(33,10),(33,22),(21,22),(21,19),
                          (24,17),(24,13),(15,13),(15,17),(7,17),(5,14),(5,9)])
    s.fill("#505673",(7,8,22,3))
    s.fill("#95abbb",(8,7,18,1))
    s.fill("#48506b",(26,11,5,8))
    s.fill(GOLD,(7,11,19,1))
    s.fill(GOLD,(23,20,10,1))
    pg.draw.circle(s,"#ef9834",(28,12),2)
    s.set_at((28,11),"#ffffb0")
    s.fill("#95abbb",(9,14,2,7))
    s.fill("#fff4d4",(9,20,5,1))
    return s


def _cloth():
    s = pg.Surface((30,26),pg.SRCALPHA)
    for y,c in ((14,MADDER),(8,CLOTH)):
        pg.draw.polygon(s,INK,[(1,y+1),(9,y-5),(26,y-5),(29,y-2),(29,y+5),
                              (21,y+10),(3,y+10),(0,y+7),(0,y+3)])
        pg.draw.polygon(s,c[3],[(2,y+2),(10,y-4),(25,y-4),(20,y+2)])
        pg.draw.polygon(s,c[1],[(20,y+2),(26,y-3),(27,y-2),(27,y+4),
                                (20,y+8),(2,y+8),(2,y+3)])
        s.fill(c[2],(2,y+3,18,5))
        s.fill(c[0],(3,y+5,16,2))
        s.fill(c[4],(3,y+2,16,1))
        pg.draw.line(s,c[4],(21,y+2),(26,y-2))
    pg.draw.polygon(s,"#975137",[(10,10),(18,3),(23,3),(15,10),(15,24),(10,24)])
    pg.draw.line(s,GOLD,(12,10),(20,3),3)
    s.fill("#e98f35",(11,10,3,14))
    s.fill("#ffdd80",(11,10,1,13))
    pg.draw.circle(s,INK,(12,16),4)
    pg.draw.circle(s,"#d63f42",(12,16),3)
    s.fill(GOLD,(11,14,2,2))
    return s


def _yard(stage):
    s = pg.Surface((64,48),pg.SRCALPHA)
    pg.draw.ellipse(s,(34,24,46,100),(0,36,64,12))
    s.fill(INK,(2,32,60,12))
    for y in range(33,43,3):
        s.fill("#a56845",(3,y,58,2))
        s.fill("#db9859",(3,y,58,1))
    for x in (11,52):
        for c,w in ((INK,5),("#ae6035",3),("#efb664",1)):
            pg.draw.line(s,c,(x,34),(x,6),w)
            pg.draw.line(s,c,(x,19),(x+(10 if x<32 else -10),9),w)
        pg.draw.line(s,INK,(x,34),(x,41),6)
        pg.draw.line(s,WALNUT,(x,35),(x,40),4)
    s.fill(INK,(5,5,54,6))
    s.fill("#bb6736",(6,6,52,3))
    s.fill(GOLD,(6,6,52,1))
    for x in (19,42):
        s.fill(INK,(x,4,3,21))
        s.fill("#d2a061",(x+1,4,1,21))
        pg.draw.circle(s,INK,(x+1,24),3)
        pg.draw.circle(s,GOLD,(x+1,24),2)
    if stage:
        # Erst Spanten, dann Planken. Zuletzt liegen die Tuchballen bereit.
        for x in range(15,51,6):
            pg.draw.line(s,INK,(x,22),(x+1,32),3)
            pg.draw.line(s,"#f1ae56",(x,22),(x+1,32))
        for y in range(33,33-3*stage,-3):
            pg.draw.lines(s,INK,False,[(7,y-7),(16,y),(47,y),(56,y-7)],4)
            pg.draw.lines(s,"#d4803d",False,[(7,y-7),(16,y),(47,y),(56,y-7)],2)
        if stage>=2:
            s.blit(pg.transform.scale(_cloth(),(17,15)),(34,28))
    pg.draw.polygon(s,INK,[(10,0),(26,2),(22,4),(10,6)])
    pg.draw.polygon(s,MADDER[3],[(11,1),(23,2),(20,3),(11,4)])
    for i in range(3):
        s.fill(INK,(3+i*5,36,21,6))
        s.fill("#b96330",(4+i*5,37,19,4))
        s.fill("#ffca65",(4+i*5,37,3,3))
    return s


def _sail(s,frame):
    """Jede Bahn wölbt sich mit dem Segel. Licht und Saum folgen den Falten."""
    swell = (0,1,2,1)[frame]
    for row in range(35):
        billow = math.sin(math.pi*row/34)
        for col in range(57):
            u = col/56
            x = 17+col+round((5+swell)*billow - 3*row/34 + 5*u*row/34)
            y = 16+row+round(-4*u - (4*math.sin(math.pi*u)*row/34))
            if row in (0,34) or col in (0,56):
                color = INK
            else:
                palette = MADDER if (col//8)%2==0 else CLOTH
                light = (0,1,1,2,2,2,1,1)[col%8]
                light += int(row<27)+int(6<row<19)
                color = palette[light]
                if row in (2,32) and col%2:
                    color = GOLD if palette is MADDER else CLOTH[1]
            # Der Versatz zwischen zwei benachbarten Pixeln kann zwei betragen.
            s.fill(color,(x,y,2,2))
    pg.draw.line(s,INK,(14,14),(77,10),4)
    pg.draw.line(s,"#e49847",(14,13),(77,9))
    for x in (16,45,73):
        pg.draw.line(s,GOLD,(x,12-(x-16)//14),(x,16-(x-16)//14),2)


def _hull():
    s = pg.Surface((96,90),pg.SRCALPHA)
    # Die geklinkerten Planken laufen zum Bug steil hinauf.
    for y,c in enumerate((INK,INK,"#ffdf87","#d37c3a",WALNUT,"#492036","#a04b32",
                           "#d07a3e",WALNUT,"#4c2832","#b25f35","#803630",
                           "#512635","#44273a",INK,INK)):
        for x in range(4+y,93-y):
            lift = round((abs(x-48)/44)**3*(14-y*.40))
            s.set_at((x,68+y-lift),c)
    for x in (16,30,44,58,72):
        y = 73-round((abs(x-48)/44)**3*12)
        for r,c in ((4,INK),(3,"#b45832"),(2,WALNUT),(1,GOLD)):
            pg.draw.circle(s,c,(x,y),r)
        s.fill("#ffcc72",(x-2,y-2,2,1))
    for x,dx in ((5,-1),(90,1)):
        pg.draw.lines(s,INK,False,[(x-dx*7,67),(x,55),(x+dx*2,50),(x-dx*2,48)],5)
        pg.draw.lines(s,"#b96430",False,[(x-dx*7,65),(x,55),(x+dx*2,50),(x-dx*2,48)],3)
        pg.draw.line(s,GOLD,(x-dx,55),(x+dx,50))
        pg.draw.circle(s,GOLD,(x-dx*2,48),2)
    return s


@lru_cache(maxsize=5)
def _ship(frame):
    s = pg.Surface((96,90),pg.SRCALPHA)
    pg.draw.ellipse(s,(17,40,62,132),(4,71,88,17))
    if frame>=0:
        for i in range(13):
            x = (7*i-frame*3)%89
            y = 78+(i*7)%11 - round((abs(x-48)/46)**3*13)
            s.fill(("#68e5d8","#ecfff3","#42b9c9")[i%3],(x,y,3+i%5,1+i%2))
        for x,y in ((83,71),(86,68),(88,66),(85,70),(89,73),(92,71),(92,62)):
            s.fill("#f3fff9",(x,y+frame%2,2,2))
    pg.draw.polygon(s,INK,[(6,56),(26,60),(70,60),(90,54),(76,74),(21,74)])
    pg.draw.polygon(s,"#a45737",[(10,58),(27,62),(68,62),(86,58),(74,74),(21,74)])
    for x in range(18,81,9):
        s.fill("#e0974f",(x,62,3,7))
    for a,b in (((47,9),(9,60)),((47,9),(86,59)),((16,14),(12,61)),((73,10),(83,62))):
        pg.draw.line(s,INK,a,b,2)
        pg.draw.line(s,"#c18251",a,b)
    s.fill(INK,(45,2,6,70))
    s.fill("#a85534",(46,2,4,68))
    s.fill("#ffca63",(46,2,1,68))
    pg.draw.polygon(s,INK,[(47,0),(26,3),(31,6),(27,8),(31,8),(47,7)])
    pg.draw.polygon(s,"#e8483b",[(46,1),(29,3),(34,6),(31,7),(46,6)])
    s.fill(GOLD,(42,2,2,5))
    if frame>=0:
        _sail(s,frame)
    else:
        # Im Hafen liegt das Rahsegel aufgetucht an der Rah.
        pg.draw.line(s,INK,(16,16),(78,11),9)
        for i in range(7):
            x = 19+8*i
            y = 13-i//2
            c = MADDER if i%2==0 else CLOTH
            s.fill(c[1],(x,y,7,6))
            s.fill(c[3],(x,y,7,4))
            s.fill(c[4],(x,y,6,1))
    return s


@lru_cache(maxsize=24)
def layers(width,left,frame):
    """Raster unter und über den Reisenden. Im Hafen ist frame gleich -1."""
    size = width, round(width*90/96)
    def scaled(s):
        return pg.transform.scale(pg.transform.flip(s,True,False) if left else s,size)
    rig,hull = scaled(_ship(frame)),scaled(_HULL)
    mask = pg.mask.from_surface(rig,140)
    mask.draw(pg.mask.from_surface(hull),(0,0))
    return rig,hull,mask


_HULL = _hull()


def art(name):
    if name=="cloth":
        return _cloth()
    if name=="sewing":
        return _sewing()
    if name.startswith("shipyard"):
        return _yard(int(name[-1]) if name[-1].isdigit() else 3)
    if name=="knarr":
        s = _ship(0).copy()
        s.blit(_HULL,(0,0))
        return s
    raise KeyError(name)
