"""Sandrippen, Muscheln und Brandung auf der kleinen unbewohnten Insel."""
from functools import lru_cache
import math
import random

import pygame as pg

from sandinsel import CENTER, edge, risk_line

W,H=250,208


def local(point):
    return round(point[0]-CENTER[0])+W,round(point[1]-CENTER[1])+H


@lru_cache(maxsize=1)
def strand():
    rng=random.Random(286)
    image=pg.Surface((2*W,2*H),pg.SRCALPHA)
    angles=[math.tau*i/300 for i in range(300)]
    wave=[math.sin(13*a+1.6)+.62*math.sin(22*a)+.3*math.sin(47*a) for a in angles]
    drift=[math.sin(5*a+2)+.55*math.cos(10*a)+.25*math.sin(27*a) for a in angles]

    def band(radius,noise,colour):
        outline=[local(edge(a,radius+noise*(.35*u+v))) for a,u,v in zip(angles,wave,drift)]
        pg.draw.polygon(image,colour,outline)

    # Das transparente Flachwasser geht ohne rechteckige Kante in das Meer über.
    for r,n,colour in ((97,6,(21,124,145,54)),(88,7,(21,124,145,106)),
                       (80,8,(21,124,145,160)),(72,7,(21,124,145,225)),
                       (59,6,"#188d9e"),(45,5,"#1da5ac"),(33,4,"#32bfba"),
                       (23,3,"#55d5c4"),(15,2,"#76e0c8"),
                       (10,1.3,"#99eacf"),(6,.9,"#dfffdc"),
                       (0,0,"#bb7743"),(-2,0,"#d69d54"),(-5,.75,"#f1bd6a"),
                       (-9,1,"#f8d182"),(-15,1.9,"#ffdf97"),(-21,2.4,"#ffe7a7")):
        band(r,n,colour)

    for _ in range(1660):
        x,y=rng.randint(45,455),rng.randint(48,368)
        red,green,blue,alpha=image.get_at((x,y))
        if alpha<255:
            continue
        if red>170 and blue<185:
            value=rng.choice((-17,-12,-6,9,15))
            colour=tuple(min(255,c+value) for c in (red,green,blue))
            image.fill(colour,(x,y,rng.choice((1,1,1,2,3)),1))
        elif red<145:
            value=rng.choice((-8,-5,7,9,13))
            colour=tuple(min(255,c+value) for c in (red,green,blue))
            image.fill(colour,(x,y,rng.randint(1,5),1))

    # Kurze, vom Wind gebogene Kämme mit heller Nordseite.
    for x,y,size in ((-78,-4,18),(-57,-18,35),(-59,18,24),(-31,5,51),
                     (-28,30,20),(-20,39,25),(4,-28,31),(15,12,22),(45,-29,26)):
        base=[(W+x+i,H+y-round(.21*i+2.7*math.sin(i*3.65/size))) for i in range(size)]
        for dy,colour in ((3,"#ffd98d"),(2,"#f6c87d"),(1,"#fbd08a"),(0,"#fff2bb")):
            pg.draw.lines(image,colour,False,[(u,v+dy) for u,v in base])

    shell=("...222...","..23332..",".2323232.","132323231","132323231",
           ".1232321.","..11111..","...222...","...111...")
    star=("....11....","....22....","....32....","11.232.111",
          ".22333322.","..232232..","..122221..","..23..22..",".22....22.",".1......1.")
    for x,y,shape,palette in (
            (-73,22,star,("#ba6a42","#ef7953","#ffba73")),
            (-40,39,shell,("#b47455","#f5b88b","#fff2cb")),
            (34,-45,shell,("#b57955","#f7c596","#fff5d5")),
            (47,-8,star,("#b36544","#ed8553","#ffd377")),
            (74,-32,shell,("#aa6d52","#f1b08a","#ffebc5"))):
        for j,row in enumerate(shape):
            for i,ch in enumerate(row):
                if ch!=".":
                    u,v=W+x+i,H+y+j
                    image.set_at((u,v+1),"#dfad69")
                    image.set_at((u,v),palette[int(ch)-1])
    return image


def draw_sand(screen,cam,t):
    x,y=cam.pixel(CENTER)
    rect=pg.Rect(0,0,max(1,round(2*W*cam.scale)),max(1,round(2*H*cam.scale)))
    rect.center=x,y
    visible=rect.clip(cam.bounds)
    if not visible:
        return
    art=strand()
    fx,fy=art.width/rect.w,art.height/rect.h
    part=pg.Rect(round((visible.x-rect.x)*fx),round((visible.y-rect.y)*fy),
                 max(1,round(visible.w*fx)),max(1,round(visible.h*fy))).clip(art.get_rect())
    if part:
        screen.blit(pg.transform.scale(art.subsurface(part),visible.size),visible)
    if cam.scale>.35:
        # Kleine Schaumkämme kommen nacheinander an den Strand.
        width=max(1,round(1.35*cam.scale))
        for i in range(25):
            phase=(t*.21+i*.382)%1
            start=i*2.39
            radius=30-22*phase+5*math.sin(i)
            arc=[cam.pixel(edge(start+j*.018,radius+1.6*math.sin(j*.5+i)))
                 for j in range(5+i%7)]
            tint=round(80*math.sin(phase*math.pi))
            pg.draw.lines(screen,(135+tint,231+tint//4,209+tint//3),False,arc,width)
    if cam.show_risk:
        line=risk_line()
        for i in range(0,120,4):
            pg.draw.lines(screen,"#ff786b",False,[cam.pixel(pt) for pt in line[i:i+3]],2)
    if cam.show_places:
        cam.label("Sandinsel",x,y-round(100*cam.scale),"#ffe6a9")
