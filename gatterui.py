"""Rechteckige Weiden auf der Karte einzeichnen und ihre Tore bedienen."""
import math

import pygame as pg

from gehege import free_pasture
from inventar16 import inventory
from werkstatt import Fence


def start(game):
    game.dialog=game.drag=None
    game.follow=False
    if game.map.cave or game.map.orbit or game.map.open_sea:
        game.map.cave=False
        game.map.home()
    game.fence_plan=()


def _corner(game,pos):
    return tuple(round(v) for v in game.map.meters(pos))


def _bounds(cam,fence):
    # Kleine Gatter müssen auch bei der Übersicht noch anklickbar sein.
    # Bei gezeichneten Weiden gilt sonst der Kartenmaßstab.
    w,h=fence.size
    if fence.sides:
        width=max(24*cam.icon_scale,w*cam.scale)
        height=max(20*cam.icon_scale,h*cam.scale)
    else:
        width,height=w*cam.pen_scale,h*cam.pen_scale
    area=pg.Rect(0,0,max(8,round(width)),max(7,round(height)))
    area.center=cam.pixel(fence.pos)
    return area


def plot_animal(cam,fence,pos,young):
    area=_bounds(cam,fence)
    pixel=tuple(round(c+(v-o)*span/n) for c,v,o,span,n in
                zip(area.center,pos,fence.pos,area.size,fence.size))
    size=round((22 if young else 30)*cam.icon_scale)
    if fence.sides:
        size=min(size,round(.67*min(area.size)))
    return pixel,max(4,size)


def _gate(cam,fence,area):
    width=max(7,round(max(cam.scale*fence.opening,19*cam.icon_scale)))
    gate=pg.Rect(0,0,min(width,area.width-1),max(4,round(10*cam.icon_scale)))
    gate.midbottom=area.midbottom
    return gate


def _gate_at(game,pos):
    if not game.map.bounds.collidepoint(pos) or any(r.collidepoint(pos) for r,_ in game.buttons):
        return None
    for fence in reversed(game.world.fences):
        if fence.enclosed:
            gate=_gate(game.map,fence,_bounds(game.map,fence))
            if gate.inflate(10,12).collidepoint(pos):
                return fence
    return None


def event(game,e):
    plan=getattr(game,"fence_plan",None)
    if game.dialog or game.map.cave or game.map.orbit:
        game.fence_plan=None
        return False
    if plan is not None and e.type==pg.KEYDOWN and e.key==pg.K_ESCAPE:
        game.fence_plan=None
        return True
    if e.type!=pg.MOUSEBUTTONDOWN or e.button not in (1,3):
        return False
    if not game.map.bounds.collidepoint(e.pos) or any(r.collidepoint(e.pos) for r,_ in game.buttons):
        return False
    if plan is not None:
        if e.button==3:
            game.fence_plan=None
        elif not plan:
            game.fence_plan=_corner(game,e.pos)
        else:
            fence=Fence.rectangle(plan,_corner(game,e.pos))
            if fence and free_pasture(game.world,fence):
                if not game.world.command(game.chosen,"Zaun",fence):
                    game.chat=False
                game.fence_plan=None
        return True
    if fence:=_gate_at(game,e.pos):
        if not game.world.command(game.chosen,"Gatter" if e.button==1 else "Lockfutter",fence):
            game.chat=False
        return True
    return False


def overlay(game):
    from karte import badge
    cam=game.map
    if cam.orbit or cam.cave or game.dialog:
        return
    plan=getattr(game,"fence_plan",None)
    color="#89f5ca"
    if plan is None:
        fence=_gate_at(game,game.mouse)
        if not fence:
            return
        action="schließt" if fence.opened else "öffnet"
        text=f"Linksklick {action} das Tor   ·   Rechtsklick für Lockfutter (1 Barren)"
    else:
        if not plan:
            text="Erste Ecke der Weide wählen"
        else:
            text="Gegenüberliegende Ecke wählen"
            fence=Fence.rectangle(plan,_corner(game,game.mouse))
            if fence:
                w,h=fence.size
                text=f"{w} × {h} m   ·   {2*fence.length} Holz"
                missing=2*fence.length-inventory(game.world,game.chosen,fence.pos)["Holz"]
                if not free_pasture(game.world,fence):
                    text+="   ·   Fläche versperrt"
                    color="#ff977c"
                elif missing>0:
                    text+=f"   ·   Es fehlen {missing} Holz"
                    color="#ffdf96"
                else:
                    text+="   ·   Klicken zum Bauen"
                old=game.screen.get_clip()
                game.screen.set_clip(cam.bounds)
                area=_bounds(cam,fence)
                pg.draw.rect(game.screen,"#19372f",area.inflate(2,2),4)
                pg.draw.rect(game.screen,color,area,2)
                pg.draw.rect(game.screen,"#ffdf96",_gate(cam,fence,area))
                game.screen.set_clip(old)
        text+="   ·   Esc zum Abbrechen"
    badge(game.screen,text,cam.bounds.centerx,cam.bounds.bottom-77,color,14)


def draw_fences(cam,screen,world):
    unit=cam.icon_scale
    rail=max(1,round(unit*2))
    for fence in world.fences:
        if fence.enclosed:
            area=_bounds(cam,fence)
            if not area.inflate(60,60).colliderect(cam.bounds):
                continue
            gate=_gate(cam,fence,area)
            pts=[gate.bottomleft,area.bottomleft,area.topleft,area.topright,area.bottomright,gate.bottomright]
            cam.structures.append(area)
            if cam.show_places or unit>=.9:
                total=sum(a.alive and a.pen is fence for a in world.animals)
                name="Schafgehege" if fence.species=="Schaf" else "Gehege"
                state="offen" if fence.opened else "zu"
                cam.label(f"{name} · {total}/{fence.capacity} · Tor {state}",
                          area.centerx,area.bottom+20,"#ffe5ac")
        else:
            x,y=cam.pixel(fence.pos)
            span=max(cam.scale,12*unit)*fence.length/2
            pts=[(x-span,y),(x+span,y)]
        for dy in (-round(5*unit),0):
            line=[(a,b+dy) for a,b in pts]
            pg.draw.lines(screen,"#653624",False,line,rail+2)
            pg.draw.lines(screen,"#ffd391",False,line,rail)
        for a,b in zip(pts,pts[1:]):
            steps=max(1,round(math.dist(a,b)/max(10,28*unit)))
            for i in range(steps+1):
                x,y=(lo+(hi-lo)*i/steps for lo,hi in zip(a,b))
                pg.draw.rect(screen,"#8c5034",(x-rail,y-9*unit,2*rail,12*unit))
                pg.draw.rect(screen,"#ffdd9e",(x-rail,y-9*unit,2*rail,rail))
        if fence.enclosed:
            if fence.opened:
                end=gate.left,gate.bottom+gate.height
                pg.draw.line(screen,"#38281d",gate.bottomleft,end,rail+3)
                pg.draw.line(screen,"#7bf8c5",gate.bottomleft,end,rail+1)
            else:
                pg.draw.rect(screen,"#673721",gate.inflate(2,2))
                pg.draw.rect(screen,"#e09338",gate)
                pg.draw.line(screen,"#ffeac4",gate.bottomleft,gate.topright,rail)
                pg.draw.line(screen,"#ffeac4",gate.topleft,gate.bottomright,rail)
