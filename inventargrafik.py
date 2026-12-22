"""Tragplätze und Gegenstände in Reichweite in derselben Ansicht."""
import math
from collections import Counter
from functools import lru_cache

import pygame as pg

from ausruestung import DURABILITY
from inventar16 import (PACK, REACH, SWORDS, WORN, area, capacity, carried, drop,
                        inventory, nearby, pickup, slots, stack_size)
from werkstatt import RECIPES

MINT="#70e6be"
GOLD="#ffd16a"
PALE="#afc7cc"
ROWS=7
ICONS={**{name:r.icon for name,r in RECIPES.items()},
       "Maissamen":"seed","Weizensamen":"seed","Samen":"seed","Mais":"corn",
       "Weizen":"wheat","Kessel":"kettle","Brot":"bread","Futter":"bread",
       "Holz":"log","Kohle":"coal","Stein":"rock","Gold":"gold","Eisen":"iron",
       "Schilf":"reeds","Blumen":"flowers","Wolle":"wool","Leder":"leather","Stoff":"cloth",
       "Ziegel":"brick","Fisch":"fish0","Ente":"duck0","Schaf":"sheep0",
       "Kuh":"cow0","Pferd":"horse","Milch":"kettle"}


@lru_cache(maxsize=48)
def bag_icon(size):
    rows=("....####....","...#b..b#...","..########..",".#llooooob#.",
          ".#ooooooob#.","#b#bbggbb#b#","#bobbggbbob#","#boooooooob#",
          "#bo######ob#","#bo#loob#ob#",".#bbbbbbbb#.","..########..")
    art=pg.Surface((12,12),pg.SRCALPHA)
    colors={"#":"#291f2b","l":"#f3bf72","o":"#bd693e","b":"#784033","g":"#ffd05e"}
    for y,row in enumerate(rows):
        for x,key in enumerate(row):
            if key!=".":
                art.set_at((x,y),colors[key])
    return pg.transform.scale(art,(size,size))


def _icon(screen,name,point,size):
    from karte import icon
    if name in ICONS:
        icon(screen,ICONS[name],point,size)
    else:
        art=bag_icon(size)
        screen.blit(art,art.get_rect(center=point))


def _ground_groups(cam,world,size):
    """Nur die Ansicht bündeln. Jeder Fundort bleibt für das Aufheben erhalten."""
    from natur import global_pos
    detail=cam.cave or cam.icon_scale>=.95
    show_all=detail or getattr(cam,"show_ground",False)
    if show_all:
        # Bei Überlappungen haben Köder und absichtlich abgelegte Sachen Vorrang.
        stacks=sorted(reversed(world.ground),key=lambda obj:obj.automatic)
    else:
        stacks=(obj for obj in reversed(world.unowned) if not obj.automatic)
    spacing=size if detail else max(22,size)
    groups={}
    for s in stacks:
        if (s.area=="Mine")!=cam.cave:
            continue
        if cam.cave and (s.depth!=cam.depth or not world.mine.floors[s.depth].lit(*s.pos)):
            continue
        point=cam.pixel(global_pos(s.pos,s.area=="Waldinsel"))
        if not cam.bounds.collidepoint(point):
            continue
        i,j=point[0]//spacing,point[1]//spacing
        # Auch die Nachbarzellen prüfen, damit Gruppen beim Verschieben stabil bleiben.
        group=next((groups[a,b] for a in range(i-1,i+2) for b in range(j-1,j+2)
                    if (a,b) in groups and groups[a,b][0].collidepoint(point)),None)
        if group:
            group[1].append(s)
        else:
            rect=pg.Rect(0,0,2*spacing-1,2*spacing-1)
            rect.center=point
            groups[i,j]=(rect,[s])
    return groups.values()


def draw_ground(screen,cam,world):
    size=max(5,round((2.1 if cam.cave else 14)*cam.icon_scale))
    cam.ground_marks=[]
    for rect,stacks in _ground_groups(cam,world,size):
        point=rect.center
        x,y=point
        pg.draw.ellipse(screen,"#463930",(x-size//2,y+size//4,size,max(2,size//3)))
        _icon(screen,stacks[0].name,point,size)
        if size>=11 and len(stacks)>1:
            dot=(x+size//3,y-size//3)
            pg.draw.circle(screen,"#0e232c",dot,3)
            pg.draw.circle(screen,GOLD,dot,2)
        rect.size=(size+4,size+4)
        rect.center=point
        cam.ground_marks.append((rect,stacks))


def ground_at(cam,mouse):
    if cam.orbit:
        return None
    return next((stacks[0] for rect,stacks in getattr(cam,"ground_marks",())
                 if rect.collidepoint(mouse)),None)


def ground_hint(cam,mouse):
    if cam.orbit:
        return None
    for rect,stacks in getattr(cam,"ground_marks",()):
        if rect.collidepoint(mouse):
            counts=Counter()
            for s in stacks:
                counts[s.name]+=s.count
            # Das sichtbare Symbol zuerst nennen, dann die größten übrigen Vorräte.
            first=stacks[0].name
            labels=[_label(first,counts.pop(first))]
            labels.extend(_label(k,n) for k,n in counts.most_common(2))
            if len(counts)>2:
                labels.append(f"+ {len(counts)-2} weitere")
            return "Am Boden · "+" · ".join(labels)+" · Rechtsklick zum Aufheben"


def _detail(name,wear):
    return f"{DURABILITY[name]-wear}/{DURABILITY[name]} Einsätze" if name in DURABILITY else ""


def _label(name,count):
    if name=="Samen":
        name="Baumsamen"
    return (f"{count} × " if count!=1 else "")+name


def _column(game,left,y,column,title,entries):
    """Das Inventar und beide Lager haben dieselben zwei blätterbaren Spalten."""
    from karte import write
    pages=max(1,math.ceil(len(entries)/ROWS))
    page=min(max(0,game.inventory_pages[column]),pages-1)
    game.inventory_pages[column]=page
    write(game.screen,title,(left,y+128),16,PALE,True)
    if pages>1:
        write(game.screen,f"{page+1}/{pages}",(left+253,y+128),13,PALE,False,"midright")
        for dx,sign,d in ((260,"‹",-1),(296,"›",1)):
            game.button((left+dx,y+114,32,28),sign,f"Inventar Seite {column} {d}",size=17)
    return page*ROWS


def _storage(game,r):
    import lager24
    from karte import font, icon, write
    w,p,s=game.world,game.chosen,game.screen
    private=game.inventory_store
    x,y=r.left+25,r.top
    for i,(label,cmd) in enumerate((("Lagerkiste · alle","Kiste"),("Mein Haus · privat","Haus"))):
        game.button((x+i*183,y+66,174,37),label,"Inventar "+cmd,private==i)
    places="Plätze" if capacity(p)>1 else "Platz"
    write(s,f"{slots(p)} / {capacity(p)} {places} belegt",(r.right-25,y+84),15,MINT,True,"midright")
    store=lager24.ablage(w,p,private)
    point=lager24.ort(w,p,private)
    preview=store is None and not private and point is not None
    if preview:
        store=lager24.kisteninhalt(w)
    if store is None:
        game.inventory_items=[]
        center=r.centerx
        icon(s,"house" if private else "chest",(center,y+202),85)
        write(s,lager24.grund(w,p,private),(center,y+279),16,GOLD,True,"center")
        if (point and area(p)=="Hauptinsel" and not p.aboard and not p.carrying
                and not p.on_rock and math.dist(point,p.pos)>REACH):
            distance=math.ceil(math.dist(point,p.pos))
            game.button((center-118,y+315,236,38),f"Hingehen  ·  {distance} m","Inventar Lagerweg",True)
            write(s,"Öffne am Ziel wieder das Inventar. Mit „Auto“ spielt die Figur danach selbst weiter.",
                  (center,y+378),14,PALE,False,"center")
        if game.inventory_note:
            write(s,game.inventory_note,(center,y+421),15,GOLD,False,"center")
    else:
        available={} if preview else lager24.verfuegbar(w,p)
        hand=carried(p)
        game.inventory_items=sorted(store,key=lambda item:(item.name,item.wear))
        groups=((p.name if preview else "Einlagern",sorted(available)),
                ("In der Kiste" if preview else "Entnehmen",game.inventory_items))
        for col,(title,entries) in enumerate(groups):
            left=x+348*col
            start=_column(game,left,y,col,title,entries)
            if preview and not col:
                center=left+165
                _icon(s,"Futter",(center,y+210),54)
                write(s,f"{w.chest.food:g} Barren Essen",(center,y+262),18,MINT,True,"center")
                write(s,lager24.grund(w,p,False),(center,y+303),14,GOLD,True,"center")
                if (p.needs.alive and area(p)=="Hauptinsel" and not p.aboard and not p.carrying
                        and not p.on_rock and math.dist(point,p.pos)>REACH):
                    distance=math.ceil(math.dist(point,p.pos))
                    game.button((center-118,y+333,236,38),f"Hingehen  ·  {distance} m","Inventar Lagerweg",True)
                continue
            if not entries:
                write(s,"Lager leer" if col else "Nichts zum Einlagern",(left+10,y+178),15,PALE)
            for i,item in enumerate(entries[start:start+ROWS]):
                top=y+151+48*i
                pg.draw.rect(s,"#183843",(left,top,331,44),border_radius=6)
                if col:
                    name,count=item.name,item.count
                    detail=_detail(name,item.wear)
                    cmd=f"Inventar Entnehmen {start+i}"
                else:
                    name,count=item,available[item]
                    at_hand=min(count,hand[name]+int(p.cargo==name))
                    detail=f"{at_hand} bei mir  ·  {count-at_hand} am Boden"
                    cmd="Inventar Einlagern "+name
                _icon(s,name,(left+21,top+22),26)
                label=_label(name,count)
                size=14 if font(14,True).size(label)[0]<=140 else 12
                write(s,label,(left+42,top+(14 if detail else 22)),size,"#edf8f7",True)
                if detail:
                    write(s,detail,(left+42,top+31),12,PALE)
                if preview:
                    continue
                if count>1:
                    game.button((left+189,top+6,64,32),"← 1" if col else "1 →",cmd+" 1",size=13)
                    game.button((left+259,top+6,65,32),"← Max." if col else "Alle →",cmd+f" {count}",size=13)
                else:
                    game.button((left+219,top+6,105,32),"← Nehmen" if col else "Einlagern →",cmd+" 1",size=13)
        hint=("Zum Einlagern und Entnehmen muss die gewählte Figur an der Kiste sein." if preview else
              f"Du kannst mitgeführte Sachen und eigene Ablagen in bis zu {REACH} m Entfernung einlagern.")
        write(s,game.inventory_note or hint,
              (x,y+519),14,GOLD if game.inventory_note else PALE)
    pg.draw.line(s,"#2e515a",(x,y+498),(r.right-25,y+498))
    write(s,("Nur der Bewohner dieses Hauses kann hier Sachen einlagern und entnehmen." if private else
             "Alle Bewohner können diese Kiste nutzen. Das Essen darin gehört dem Dorf."),(x,y+544),14,PALE)
    write(s,f"Zugriff auf der Mutterinsel an Land bis {REACH} m. Beim Entnehmen zählt der freie Platz.",
          (x,y+566),14,PALE)


def _storage_action(game,request,arg):
    import lager24
    w,p=game.world,game.chosen
    if request in ("Lager","Kiste","Haus"):
        # Bei einer eigenen Wohnung in Reichweite direkt das nutzbare Lager öffnen.
        game.inventory_store=(request=="Haus" or request=="Lager" and
                              bool(lager24.grund(w,p,False)) and not lager24.grund(w,p,True))
        game.inventory_pages=[0,0]
        game.inventory_items=[]
        game.inventory_note=""
        return
    private=game.inventory_store
    if private is None:
        return
    if request=="Lagerweg":
        point=lager24.ort(w,p,private)
        if point and not p.aboard and area(p)=="Hauptinsel" and w.command(p,"Ziel",point):
            game.dialog=None
        else:
            game.inventory_note="Die Figur kann gerade nicht zum Lager gehen."
        return
    item,amount=arg.rsplit(" ",1)
    amount=int(amount)
    if request=="Einlagern":
        game.inventory_note=(_label(item,amount)+" eingelagert."
                             if lager24.einlagern(w,p,private,item,amount)
                             else "Diese Gegenstände sind nicht mehr verfügbar.")
    elif 0<=int(item)<len(game.inventory_items):
        stack=game.inventory_items[int(item)]
        before=stack.count
        if lager24.nehmen(w,p,private,stack,amount):
            game.inventory_note=_label(stack.name,before-stack.count)+" entnommen."
        else:
            game.inventory_note="Kein passender Platz frei oder der Stapel ist nicht mehr verfügbar."


def popup(game,r):
    from karte import write
    s,w,p=game.screen,game.world,game.chosen
    if not hasattr(game,"inventory_pages"):
        action(game,"Inventar")
    x,y=r.left+25,r.top
    game.button((r.right-301,y+19,165,34),"Alle Ablagen · B","Inventar Ablagen",
                getattr(game.map,"show_ground",False),size=14)
    if not p.needs.alive and game.inventory_store is not False:
        write(s,"Diese Figur ist verstorben. Ihre Sachen findest du bei der Leiche.",
              (x,y+90),16,PALE)
        return
    if game.inventory_store is not None:
        game.button((r.right-417,y+19,108,34),"← Zurück","Inventar",size=14)
        _storage(game,r)
        return
    game.button((r.right-417,y+19,108,34),"Lager","Inventar Lager",size=14,color=GOLD)
    own=carried(p)
    if p.cargo:
        own[p.cargo]+=1
    items=sorted(own,key=lambda name:(name not in SWORDS,name not in WORN,name))
    ground=sorted(nearby(w,p),key=lambda obj:math.dist(obj.pos,p.pos))
    game.inventory_items=ground
    info=inventory(w,p)
    _icon(s,PACK,(x+16,y+84),30)
    sword=next((k for k in SWORDS if own[k]),"Schwertplatz frei")
    places="Plätze" if own[PACK] else "Platz"
    write(s,f"{slots(p)} / {capacity(p)} {places}   ·   {sword}",(x+41,y+(83 if own[PACK] else 74)),16,MINT,True)
    if own[PACK]:
        write(s,"Rucksack getragen   ·   +8 Plätze",(r.right-26,y+83),15,GOLD,True,"midright")
    else:
        hand=own["Leder"]
        floor=info["Leder"]-hand
        hint=(f"{hand} Leder in der Hand + {floor} am Boden   ·   Kein freier Platz nötig"
              if not p.aboard else "Zum Nähen erst aussteigen.")
        write(s,hint,(x+41,y+96),13,PALE)
        game.button((r.right-253,y+65,227,35),f"Rucksack nähen  ·  {min(3,info['Leder'])}/3 Leder",
                    "Inventar Nähen",size=14,color=GOLD if info["Leder"]>=3 else PALE)
    for column,(title,entries) in enumerate((("Bei mir",items),(f"Am Boden  ·  bis {REACH} m",ground))):
        left=x+348*column
        start=_column(game,left,y,column,title,entries)
        if not entries:
            write(s,"Nichts in Reichweite" if column else "Leer",(left+10,y+178),15,PALE)
        for i,item in enumerate(entries[start:start+ROWS]):
            top=y+151+48*i
            pg.draw.rect(s,"#183843",(left,top,331,44),border_radius=6)
            if column:
                name=item.name
                label=_label(name,item.count)
                distance=round(math.dist(item.pos,p.pos))
                detail=_detail(name,item.wear) or (item.owner.name if item.owner else "Frei")
                detail+=f"  ·  {distance} m"
                game.button((left+232,top+6,92,32),"Aufheben",f"Inventar Nehmen {start+i}",size=13)
            else:
                name=item
                label=_label(name,own[name])
                detail=_detail(name,p.wear[name])
                if name in WORN:
                    detail=detail or "Ausrüstung"
                elif p.cargo==name:
                    detail="Jagdbeute"
                elif stack_size(name)>1:
                    detail="Bis 1.000 je Platz"
                n=min(own[name],stack_size(name))
                if n>1:
                    game.button((left+184,top+6,42,32),"1 ↓","Inventar Eins "+name,size=13)
                game.button((left+232,top+6,92,32),"Stapel ↓" if n>1 else "Ablegen","Inventar Weg "+name,size=13)
            _icon(s,name,(left+21,top+22),26)
            write(s,label,(left+42,top+(14 if detail else 22)),14,"#edf8f7",True)
            if detail:
                write(s,detail,(left+42,top+31),12,PALE)
    pg.draw.line(s,"#2e515a",(x,y+498),(r.right-25,y+498))
    note="Bootsladung  ·  "+", ".join(_label(k,n) for k,n in p.freight.items()) if p.freight else ""
    write(s,game.inventory_note or note or "B zeigt alle Ablagen. Ein Rechtsklick auf der Karte schickt die Figur zum Fundstück.",
          (x,y+519),15,GOLD if game.inventory_note else PALE)
    supply="Eigene Baustoffe auf derselben Insel können zum Bauplatz gebracht werden."
    if not own[PACK] and not p.aboard:
        supply=f"Zum Nähen zählen eigene Ablagen auf der Insel und freies Leder bis {REACH} m Entfernung."
        if p.cave:
            supply=f"Auf dieser Ebene zählen eigene Ablagen und freies Leder bis {REACH} m Entfernung."
        elif area(p)=="Kontinent":
            supply=f"In Fjordland zählen eigene Ablagen und freies Leder bis {REACH} m Entfernung."
    write(s,supply,(x,y+544),14,PALE)
    write(s,"Schwert, Kleidung und Rüstung haben eigene Plätze. Jagdbeute belegt einen Platz.",(x,y+566),14,PALE)


def action(game,what):
    if what=="Inventar":
        game.dialog="Inventar"
        game.inventory_store=None
        game.inventory_pages=[0,0]
        game.inventory_items=[]
        game.inventory_note=""
        return True
    if not what.startswith("Inventar "):
        return False
    w,p=game.world,game.chosen
    request,_,arg=what[9:].partition(" ")
    if request=="Ablagen":
        game.map.show_ground=not getattr(game.map,"show_ground",False)
        return True
    if request=="Seite":
        i,d=map(int,arg.split())
        game.inventory_pages[i]+=d
        return True
    if request in ("Lager","Kiste","Haus","Lagerweg","Einlagern","Entnehmen"):
        if request=="Kiste":
            game.dialog="Inventar"
        _storage_action(game,request,arg)
        return True
    if p.aboard:
        game.inventory_note="Zum Ablegen und Aufheben erst aussteigen."
    elif request=="Nähen":
        missing=3-inventory(w,p)["Leder"]
        if missing>0:
            verb="fehlt" if missing==1 else "fehlen"
            game.inventory_note=f"Zum Nähen {verb} noch {missing} Stück Leder. Du kannst dein Werkzeug behalten."
        elif w.command(p,"Rucksack"):
            game.inventory_note="Rucksack fertig. Du hast acht zusätzliche Plätze."
        else:
            game.inventory_note="Nähen ist im Moment nicht möglich."
    elif request=="Nehmen":
        stack=game.inventory_items[int(arg)]
        game.inventory_note=(stack.name+" aufgehoben." if pickup(w,p,stack)
                             else "Kein freier Platz oder der Gegenstand ist außer Reichweite.")
    elif request in ("Weg","Eins"):
        n=1 if request=="Eins" or p.cargo==arg else min(carried(p)[arg],stack_size(arg))
        game.inventory_note=(_label(arg,n)+" abgelegt." if drop(w,p,arg,n) else "Bereits abgelegt.")
    return True
