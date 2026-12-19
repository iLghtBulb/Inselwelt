"""Pixelgrafik für Pferde, Sattel und Leder. Alle Motive zeigen nach rechts."""
from functools import lru_cache
import pygame as pg

INK="#232039"
MANE="#432736"
GOLD="#ffcf63"
WHITE="#ffedc5"


def goods(name):
    pic=pg.Surface((32,32),pg.SRCALPHA)
    def fill(c,*xy):
        pg.draw.polygon(pic,c,xy)
    if name=="leather":
        fill(INK,(9,3),(15,6),(22,3),(29,10),(25,16),(29,23),(22,29),(15,26),(8,29),(2,23),(6,16),(2,9))
        fill("#91402a",(9,5),(15,8),(22,5),(26,10),(23,16),(27,22),(22,27),(15,24),(8,27),(4,23),(8,16),(4,10))
        fill("#db7d39",(9,6),(15,8),(21,6),(25,10),(21,16),(24,21),(20,23),(13,21),(9,24),(6,22),(9,15),(5,10))
        pg.draw.lines(pic,"#ffc971",False,[(7,10),(10,8),(15,10),(20,8)],2)
        pic.fill("#9d4929",(12,16,5,2))
    else:
        fill(INK,(3,6),(9,6),(12,11),(20,11),(22,5),(28,5),(28,10),(26,11),(30,17),(25,21),(18,21),(18,28),(10,28),(9,22),(3,21),(1,16),(5,11))
        fill("#b85a2c",(5,8),(8,8),(11,13),(22,13),(23,7),(26,7),(24,13),(28,17),(24,19),(5,19),(3,16))
        pg.draw.lines(pic,"#ffa95b",False,[(6,8),(10,14),(22,14),(24,8)],2)
        pic.fill("#693032",(10,16,7,5))
        pic.fill(GOLD,(12,17,4,2))
        pg.draw.rect(pic,"#ffca65",(11,20,6,7),2)
    return pic


@lru_cache(maxsize=32)
def horse(frame=0,saddled=False,coat=0):
    """Der gegenüberliegende Beinwechsel stützt den Rumpf im Trab."""
    pic=pg.Surface((48,40),pg.SRCALPHA)
    dark,base,light,glint=[
        ("#81372b","#bb5530","#e48042","#ffb065"),
        ("#774434","#b96c40","#e79a57","#ffd184"),
        ("#563147","#814240","#b45d43","#db8661")][coat%3]
    def fill(c,*points):
        pg.draw.polygon(pic,c,points)
    def box(c,*r):
        pic.fill(c,r)
    def line(c,w,*points):
        pg.draw.lines(pic,c,False,points,w)
    pg.draw.ellipse(pic,(17,27,42,63),(6,35,34,4))
    # Beine mit dunklen Hufen, beweglichem Sprunggelenk und weißen Fesseln
    for x,side in ((16,-1),(32,1),(12,1),(28,-1)):
        rear=x in (16,32)
        d=(0,3,0,-3)[frame]*side
        knee=(x+(-2 if x<22 else 1)+d//2,29)
        hx,hy=x+d,36-int(d==3)*2-int(rear)
        line(INK,5,(x,23),knee,(hx,hy))
        line(dark if rear else base,3,(x,23),knee,(hx,hy-2))
        if not rear:
            box(WHITE,hx-1,hy-4,3,3)
        box(INK,hx-2,hy-1,6,3)
        box("#6c5060",hx,hy-1,3,1)
    # Schweif und Sattellage
    flick=(0,2,1,-1)[frame]
    fill(INK,(15,15),(8,15),(5,18),(3,25),(0,28+flick),(3,30+flick),(7,29),(10,21),(13,20))
    line("#664052",2,(10,17),(7,19),(5,26),(3,27+flick))
    pg.draw.ellipse(pic,INK,(8,13,28,15))
    pg.draw.ellipse(pic,dark,(10,14,24,12))
    pg.draw.ellipse(pic,base,(10,14,23,10))
    pg.draw.ellipse(pic,light,(11,15,19,6))
    box(glint,13,16,6,2)
    # Bogen des Halses, abstehende Mähne, Ohren und Stirn
    fill(INK,(24,21),(21,12),(25,12),(24,8),(28,8),(30,4),(33,5),(32,1),(35,1),(38,5),(40,2),(41,8),(47,14),(46,18),(42,20),(35,16),(34,22),(30,26))
    fill(MANE,(23,13),(26,13),(26,9),(30,9),(31,6),(35,7),(30,17),(25,18))
    line("#825059",1,(26,12),(31,7),(33,7))
    fill(base,(25,20),(30,13),(33,7),(38,7),(42,12),(37,14),(34,12),(32,21),(28,24))
    fill(light,(29,19),(32,12),(34,8),(38,8),(41,12),(35,11))
    box(light,34,3,1,4)
    line(WHITE,2,(39,8),(40,11),(44,14))
    fill("#ffd498",(39,14),(43,12),(45,14),(45,17),(42,18),(38,16))
    box(INK,36,9,3,4)
    box("#fff8dd",36,9,1,2)
    box(INK,43,15,2,1)
    if saddled:
        box(INK,15,13,13,8)
        box("#167985",16,14,11,6)
        box(GOLD,16,18,11,2)
        line(INK,4,(15,12),(17,14),(25,14),(26,12))
        line("#b95a31",2,(15,12),(17,14),(25,14),(26,12))
        box(MANE,20,16,3,10)
        pg.draw.rect(pic,GOLD,(19,22,5,4),1)
        line("#512b29",1,(33,7),(38,15),(41,12))
        line("#512b29",1,(39,16),(35,19),(26,15))
        box(GOLD,37,15,2,2)
    return pic


@lru_cache(maxsize=192)
def mount(size,frame,saddled,coat,left):
    pic=horse(frame,saddled,coat)
    if left:
        pic=pg.transform.flip(pic,True,False)
    return pg.transform.scale(pic,(size,round(size*40/48)))


def ridden(outfit,width,frame,coat,left):
    """Reiter mit sichtbarem Mantel oder Panzer, Zügeln und einem Fuß im Bügel."""
    pic=pg.Surface((48,55),pg.SRCALPHA)
    pic.blit(horse(frame,True,coat),(0,15))
    lift=int(frame%2)
    pic.blit(outfit,(5,3-lift),(0,0,32,24))
    pic.fill(INK,(16,26-lift,10,5))
    pic.fill("#546989",(17,26-lift,7,3))
    pic.fill(INK,(21,29-lift,5,6))
    pic.fill("#8b4329",(22,30-lift,3,4))
    pic.fill(INK,(21,34-lift,8,3))
    pic.fill(GOLD,(22,36-lift,6,1))
    pg.draw.line(pic,MANE,(27,23-lift),(37,30))
    if left:
        pic=pg.transform.flip(pic,True,False)
    return pg.transform.scale(pic,(width,round(width*55/48)))
