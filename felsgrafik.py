"""Pixelgrafik für den Block im See und den Aufstieg an der Steilküste."""
from functools import lru_cache

import pygame as pg

from klettern import ROCK, CLIFF
from natur import global_pos

# Schatten, Bruchflächen und Lichtkanten des Granits.
STONE = ("#222039","#36364e","#474c65","#616983","#7e879d",
         "#9ba6b7","#bdc4ca","#e0e0d4","#fff0d6")


def _cairn(surface,x,y):
    # Drei aufgeschichtete Steine mit einer rot-weißen Wegmarkierung.
    pg.draw.ellipse(surface,STONE[2],(x-4,y-1,11,3))
    for dy,width in ((0,9),(-2,7),(-4,5)):
        left = x-width//2
        pg.draw.rect(surface,STONE[1],(left,y+dy-2,width,3))
        pg.draw.line(surface,STONE[5],(left+1,y+dy-1),(left+width-2,y+dy-1))
        pg.draw.line(surface,STONE[7],(left+1,y+dy-2),(x,y+dy-2))
    pg.draw.line(surface,"#fff7ce",(x-2,y-3),(x+1,y-3))
    pg.draw.line(surface,"#eb5d36",(x-2,y-2),(x+1,y-2))


@lru_cache(maxsize=10)
def _lake_rock(winter,frame):
    s = pg.Surface((72,72),pg.SRCALPHA)
    def face(tone,*points):
        pg.draw.polygon(s,STONE[tone],points)
    def line(tone,*points):
        pg.draw.lines(s,STONE[tone],False,points)

    # Blaugrünes Tiefenwasser unter dem vorspringenden Felsfuß.
    for rect,color in (((4,36,64,28),"#12608199"),((8,37,57,25),"#104465cd"),
                       ((12,38,51,21),"#122e4b")):
        pg.draw.ellipse(s,color,rect)
    face(0,(10,43),(12,36),(12,29),(16,25),(18,18),(26,14),(39,13),(43,15),
         (50,15),(56,21),(56,25),(60,29),(60,37),(62,41),(62,46),(57,48),
         (56,52),(50,56),(44,56),(42,58),(29,58),(23,55),(18,54),(16,50),(10,48))
    # Die Westflanke liegt in der Sonne, rechts hängen große Platten über.
    face(2,(11,43),(13,35),(13,29),(19,22),(55,23),(59,30),(59,38),(61,42),
         (61,45),(55,47),(55,50),(49,55),(37,57),(21,54),(11,47))
    face(4,(11,44),(15,36),(15,29),(22,21),(33,29),(27,50),(20,52),(13,47))
    face(5,(15,34),(15,29),(19,24),(24,30),(21,41),(18,42),(17,48),(12,45))
    face(2,(16,32),(19,28),(21,37),(17,42),(14,42),(17,38))
    face(6,(12,44),(15,42),(19,43),(16,45),(14,47))
    face(3,(21,48),(24,39),(23,32),(33,36),(31,48),(27,52),(22,50))
    face(1,(22,35),(26,42),(24,48),(25,53),(22,52),(21,46),(22,42))
    face(1,(24,37),(38,37),(52,31),(55,46),(47,50),(39,55),(31,54),(34,46))
    face(4,(27,38),(35,40),(33,47),(28,49),(26,44))
    face(3,(30,41),(34,43),(30,49),(26,48),(29,46))
    face(3,(39,39),(45,38),(47,41),(45,51),(40,53),(37,48))
    face(2,(40,42),(46,41),(44,46),(40,48),(39,45))
    face(2,(45,37),(54,31),(54,41),(50,44),(48,41))
    face(3,(47,35),(54,30),(54,35),(50,39),(48,39))
    face(1,(55,25),(59,30),(59,38),(55,36),(56,31))
    face(1,(51,45),(58,38),(61,45),(54,47),(51,53),(47,54),(49,50))
    face(4,(47,48),(49,45),(54,44),(53,47),(48,50))
    face(3,(22,51),(27,48),(32,49),(34,55),(27,55))
    face(5,(24,51),(29,48),(32,49),(29,52))
    face(1,(19,50),(26,54),(31,53),(36,55),(42,53),(48,53),(48,55),
         (43,55),(41,57),(30,57),(25,55),(19,54))
    # Helle, ebene Kuppe. Risse und dünne Felsbänder folgen den Schichten.
    face(5,(16,28),(19,19),(26,15),(39,14),(43,16),(50,16),(55,21),(55,28),
         (51,34),(44,38),(34,39),(24,36),(20,32))
    face(6,(18,26),(21,19),(31,16),(41,16),(48,20),(51,27),(44,34),
         (35,35),(25,32))
    face(7,(20,25),(24,19),(32,18),(40,19),(37,21),(26,22),(23,26))
    face(4,(50,16),(55,21),(55,28),(51,33),(44,37),(39,36),(49,31),(53,25))
    line(7,(16,28),(19,19),(26,15),(38,14))
    line(7,(18,28),(25,34),(31,35))
    line(3,(21,34),(23,31),(28,29),(29,27))
    line(7,(22,34),(24,31),(28,30))
    line(4,(42,37),(44,33),(41,31),(45,28))
    line(7,(45,33),(42,31),(45,29))
    line(4,(53,21),(48,22),(46,25))
    line(7,(51,21),(48,21),(46,23))
    line(5,(33,16),(36,20),(33,22))
    for x,y,n in ((17,30,2),(21,28,2),(24,34,2),(26,25,3),(29,24,1),(32,32,1),
                  (37,25,3),(38,29,1),(42,20,2),(49,27,1),(27,40,4),(48,38,2),
                  (14,38,2),(20,47,2),(45,52,2),(54,41,2)):
        pg.draw.line(s,STONE[7 if y < 36 else 5],(x,y),(x+n,y))
        pg.draw.line(s,STONE[5 if y < 36 else 2],(x,y+1),(x+n-1,y+1))
    # Helle Griffe in der natürlichen Felsspalte zeigen den Aufstieg.
    for x,y in ((35,39),(36,42),(34,46),(36,49),(35,52),(36,55)):
        line(1,(x-1,y+1),(x+2,y+1))
        line(5,(x-1,y),(x+1,y))
    # Im Winter bleiben an den Nordkanten Schneepolster liegen.
    moss = ("#7994b4","#bcdae9","#f6ffff") if winter else ("#456344","#78a445","#bdd85a")
    for x,y,w in ((21,20,5),(18,23,4),(24,18,4),(47,33,5),(45,35,3),(51,31,2),
                  (16,42,3),(18,41,2),(26,49,3)):
        for dy,c in enumerate(moss):
            pg.draw.line(s,c,(x,y+1-dy),(x+w-(dy==2),y+1-dy))
    _cairn(s,26,19)
    for i,(x,y,w) in enumerate(((5,46,5),(9,50,5),(14,54,4),(21,56,5),(28,59,11),
                                (39,58,4),(46,56,6),(55,52,4),(58,48,6),(64,44,3),
                                (20,61,3),(40,62,7),(14,59,2),(59,56,4))):
        x += (0,1,1,0)[(frame+i)%4]
        y += (i+frame)%4==0
        shade = ("#5bd3da","#99fafa","#41a6bc","#2b8ead")[(i+frame)%4]
        pg.draw.line(s,shade,(x,y),(x+w,y))
    return s


@lru_cache(maxsize=1)
def _cliff_marker():
    s = pg.Surface((40,22),pg.SRCALPHA)
    for i,(x,y) in enumerate(((4,12),(7,10),(10,11),(13,9),(16,10),(19,9),(22,10))):
        pg.draw.line(s,"#3e3139",(x-1,y+1),(x+2,y+1))
        pg.draw.line(s,"#ebc28b" if i%2 else "#d19663",(x-1,y),(x+1,y))
    _cairn(s,28,8)
    return s


def _rim_dots(screen,cam,ledge):
    points = [pg.Vector2(cam.pixel(global_pos(point,ledge.forest))) for point in ledge.boundary()]
    radius = 2 if cam.scale > 1.5 else 1
    step = 6*radius
    rest = 0
    for a,b in zip(points,points[1:]+points[:1]):
        length = a.distance_to(b)
        while rest < length:
            point = a.lerp(b,rest/length)
            pg.draw.circle(screen,"#65392e",point,radius+1)
            pg.draw.circle(screen,"#ffcf65",point,radius)
            rest += step
        rest -= length


def draw_ledges(screen,cam,world,t,chosen):
    for ledge,center,width in ((ROCK,ROCK.pos,144),(CLIFF,(276,-343),80)):
        x,y = cam.pixel(global_pos(center,ledge.forest))
        size = max(1,round(width*cam.scale))
        if not cam.bounds.inflate(size,size).collidepoint(x,y):
            continue
        src = _cliff_marker() if ledge.forest else _lake_rock(world.date[3]=="Winter",int(t*2)%4)
        image = pg.transform.scale(src,(size,max(1,round(src.height*size/src.width))))
        screen.blit(image,image.get_rect(center=(x,y)))
        if cam.show_places and not ledge.forest:
            cam.label(ledge.name,x,y+round(54*cam.scale)+10,"#d4fbff")
    if chosen and chosen.summit:
        _rim_dots(screen,cam,chosen.summit)
