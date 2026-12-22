"""Sprungziele für Zuschauer und echter Schiffsverkehr für die Bewohner."""
from functools import lru_cache

import pygame as pg
import festland as land
import fernkarte
import fernreise
import orbit
from wildnis import SITES, visitor

INK="#0e232c"
MINT="#69e5bd"
GOLD="#ffcd76"
PALE="#aac7ca"
CENTER=(-3_550_000,-290_000)
SCALE=.000052


@lru_cache(maxsize=1)
def chart():
    area=pg.Surface((393,385))
    fernkarte.draw(area,CENTER,SCALE,area.get_rect(),detail=True)
    return area


def popup(game,r):
    from karte import write
    s=game.screen
    game.button((r.right-230,r.top+19,94,34),"Werft","Werft",color=GOLD)
    game.button((r.right-332,r.top+19,94,34),"Schiff","Schiff",color=GOLD)
    pic=chart()
    x,y=r.left+23,r.top+88
    write(s,"24,7 Mio. km²   ·   100 km westlich der Hauptinsel",(x,y-17),15,PALE,True)
    rect=pic.get_rect(topleft=(x,y))
    s.blit(pic,rect)
    pg.draw.rect(s,"#356273",rect,1,6)
    write(s,"N",(x+25,y+22),14,"#e1faff",True,"center")
    pg.draw.polygon(s,"#e1faff",[(x+25,y+32),(x+18,y+47),(x+25,y+44),(x+32,y+47)])
    pg.draw.line(s,"#e1faff",(x+18,y+354),(x+122,y+354),2)
    write(s,"2 000 km",(x+19,y+367),12,"#e1faff",True)
    game.button((x+231,y+339,149,34),"Auf der Erde zeigen","Gebiet Erde",size=13,fill=INK)
    for i,(name,pt,note) in enumerate(SITES):
        px=rect.centerx+round((pt[0]-CENTER[0])*SCALE)
        py=rect.centery+round((pt[1]-CENTER[1])*SCALE)
        pin=pg.Rect(0,0,20,20)
        pin.center=px,py
        cmd="Gebiet "+str(i)
        row=game.button((x+406,y+43*i,278,40),"",cmd,fill="#1b3943")
        hover=row.collidepoint(game.mouse) or pin.collidepoint(game.mouse)
        color=GOLD if hover or i==0 else "#fd9580" if i==8 else MINT
        for pos in (pin.center,(row.x+20,row.centery)):
            pg.draw.circle(s,INK,pos,11)
            pg.draw.circle(s,color,pos,9)
            write(s,str(i+1),pos,12,INK,True,"center")
        game.buttons.append((pin,cmd))
        write(s,name,(row.x+42,row.y+11),15,color,True)
        write(s,note,(row.x+42,row.y+29),13,PALE)
    p=game.chosen
    visiting=visitor(p)
    at_sea=p.boat and p.boat.voyage
    title="Reise von "+p.name
    if visiting:
        hint="Alle Reisenden müssen bis auf 300 m zum Steg am Ostkap kommen."
        btn="Zurück zur Insel"
    elif at_sea:
        hint="Bis zum Anlegen bleiben etwa "+str(round(fernreise.remaining(p),1)).replace(".",",")+" km."
        btn="Boot folgen"
    else:
        hint=f"Am Westufer ins große Schiff steigen. Je Person {fernreise.PROVIANT} Barren für {fernreise.TAGE} Tage."
        btn="Überfahrt starten"
    pg.draw.line(s,"#345360",(x,y+398),(x+683,y+398))
    write(s,title,(x,y+422),16,GOLD,True)
    write(s,hint,(x,y+446),14,"#f2fbf6")
    write(s,"Die neun Orte oben bewegen nur deine Kamera.",(x,y+472),13,PALE)
    game.button((x+509,y+420,174,42),btn,"Fjordfahrt",True)


def action(game,cmd):
    if cmd=="Fjordland":
        game.dialog=cmd
        game.drag=None
    elif cmd.startswith("Gebiet "):
        cam=game.map
        game.dialog=game.drag=None
        game.follow=game.waiting_for_shaft=cam.cave=False
        cam.depth=0
        cam.home()
        if cmd=="Gebiet Erde":
            pos=CENTER
            cam.zoom=.00030
        else:
            pos=SITES[int(cmd.split()[1])][1]
            cam.zoom=min(10,cam.bounds.w/660/cam.base_scale)
        cam.globe.lon=(pos[0]-orbit.HOME_X)/orbit.WORLD_RADIUS
        cam.globe.lat=-pos[1]/orbit.WORLD_RADIUS
        cam.sync_focus()
    elif cmd=="Fjordfahrt":
        game.dialog=None
        p=game.chosen
        if p.boat and p.boat.voyage or game.world.command(p,"Überfahrt"):
            game.follow=True
            game.map.cave=False
            game.map.home()
            game.map.zoom=4
        else:
            game.chat=False
    else:
        return False
    return True
