"""Kleine Grabfelder mit offenen Wegen. Die Koordinaten kommen aus der Spielwelt."""
from functools import lru_cache
import random

import pygame as pg

from natur import global_pos


@lru_cache(maxsize=12)
def _ground(size, paths, season):
    area = pg.Surface(size,pg.SRCALPHA)
    dark,grass,light = {
        "Frühling":("#477640","#76a952","#9bcb66"),
        "Sommer":("#4e7339","#80a747","#b7cf62"),
        "Herbst":("#826640","#a88b4a","#d9a85d"),
        "Winter":("#7391a5","#bed6de","#f5f8ee"),
    }[season]
    # Nur die Wege auf das vorhandene Gras setzen. Die Lichtung bleibt erhalten.
    area.fill((0,0,0,0))
    rng=random.Random(23)
    for _ in range(size[0]*2):
        x,y=rng.randrange(size[0]),rng.randrange(size[1])
        area.fill((*pg.Color(rng.choice((dark,light)))[:3],110),(x,y,rng.randrange(1,5),1))
    for width,color in ((10,dark),(8,"#ab8653"),(6,"#e8c486")):
        for a,b in paths:
            pg.draw.line(area,color,a,b,width)
    for a,b in paths:
        for i in range(3,int(pg.Vector2(a).distance_to(b)),7):
            x,y=(a[0]+i,a[1]) if a[1]==b[1] else (a[0],a[1]+i)
            area.fill("#fff1bd",(x-1,y-2,3,2))
            area.fill("#c6965c",(x,y,3,2))
    # Blumen an den Ecken, ohne undurchlässigen Zaun um das Gelände.
    for x in (8,size[0]-9):
        for y in (8,size[1]-9):
            for dx,dy,c in ((-3,1,"#fff4cd"),(2,2,"#f0a94f"),(0,-2,"#f39ba8")):
                pg.draw.circle(area,dark,(x+dx,y+dy+1),4)
                pg.draw.circle(area,c,(x+dx,y+dy-1),2)
    return area


def draw_cemeteries(screen,cam,world):
    for site in world.cemeteries:
        left,top,right,bottom = site.bounds
        x,y = cam.pixel(global_pos((left,top),site.forest))
        end = cam.pixel(global_pos((right,bottom),site.forest))
        dest = pg.Rect(x,y,end[0]-x,end[1]-y)
        if not dest.colliderect(cam.bounds):
            continue
        def local(point):
            return round((point[0]-left)*2),round((point[1]-top)*2)
        paths = tuple((local(a),local(b)) for a,b in site.paths)
        art = _ground(local((right,bottom)),paths,world.date[3])
        screen.blit(pg.transform.scale(art,dest.size),dest)
        if cam.show_places or cam.zoom>=4:
            cam.label("Friedhof",dest.centerx,dest.top-13,"#fff2cd")
