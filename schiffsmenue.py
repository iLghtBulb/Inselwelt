"""Besatzung und Ladung des großen Schiffs an beiden Ufern."""
import math
import pygame as pg

import fracht
import fernreise
import inventargrafik as inv
from boote import SHIP_CAPACITY
from inventar16 import area
from karte import dressed, font, icon, write

INK="#0e232c"
CARD="#1a3842"
LINE="#305461"
TEXT="#f2fbf6"
MINT="#69e5bd"
PALE="#aac7ca"
GOLD="#ffcd76"
TABS=("Personen","Tiere","Waren","Essen")
ROWS=6


def _ship(g):
    return g.world.werft.schiff or next((b for b in g.world.boats if b.large),None)


def _number(n):
    if isinstance(n,float) and not n.is_integer():
        return f"{n:,.2f}".translate(str.maketrans(",.",".,")).rstrip("0").rstrip(",")
    return f"{int(n):,}".replace(",",".")


def _small(s,label,x,y,max_width,color=TEXT,bold=False,size=15,align="midleft"):
    while size>10 and font(size,bold).size(label)[0]>max_width:
        size-=1
    write(s,label,(x,y),size,color,bold,align)


def _button(g,x,y,w,label,cmd,active=True,color=TEXT):
    if active:
        return g.button((x,y,w,31),label,cmd,size=13,color=color)
    pg.draw.rect(g.screen,INK,(x,y,w,31),border_radius=6)
    write(g.screen,label,(x+w//2,y+15),13,"#75949e",True,"center")


def leiste(g,b,x,y):
    """Kompakte Anzeige am Kartenrand, unabhängig von der Anzahl Mitreisender."""
    s=g.screen
    icon(s,"knarr",(x+30,y+28),46)
    write(s,f"{len(b.occupants)}/{b.capacity} an Bord",(x+61,y+17),14,GOLD,True)
    _small(s,b.driver.name+" am Steuer",x+61,y+38,139,PALE,size=13)
    g.button((x+208,y+9,125,39),"Schiff & Ladung","Schiff",color=MINT,size=13)
    if b.voyage or b.pending or g.world.boarding(b):
        g.button((x+340,y+9,128,39),"Reise ansehen","Werft",color=GOLD,size=13)
    else:
        g.button((x+340,y+9,128,39),"Aussteigen","Befehl Aussteigen",size=13)


def _tabs(g,b,x,y):
    s=g.screen
    counts=(len(b.occupants),len(b.cargo.animals),b.cargo.slots) if b else (0,0,0)
    limits=(SHIP_CAPACITY,fracht.TIERE,fracht.WAREN)
    for i,(category,pic) in enumerate(zip(TABS,("knarr","sheep0","chest","bread"))):
        a=x+171*i
        selected=category==g.ship_tab
        rect=g.button((a,y,163,70),"","Schiff Tab "+category,fill=CARD)
        if selected:
            pg.draw.rect(s,MINT,rect,2,border_radius=8)
        icon(s,pic,(a+32,y+35),45 if i==0 else 41)
        write(s,category,(a+63,y+22),15,MINT if selected else TEXT,True)
        amount=f"{counts[i]} / {limits[i]}" if i<3 else "ohne Limit"
        write(s,amount,(a+63,y+47),15,PALE,True)


def _people(g,b,x,y):
    w,s=g.world,g.screen
    boarding=w.boarding(b)
    roster=g.roster()
    members=set(b.occupants)
    visiting=set(b.visitors)
    order=sorted(range(len(roster)),key=lambda i:0 if roster[i] is b.driver else
                 1 if roster[i] in members else 2 if roster[i] in boarding or roster[i] in visiting else 3)
    _small(s,f"{len(members)} an Bord  ·  {len(boarding)} auf dem Weg zum Schiff",x,y+20,410,GOLD,True)
    if b.voyage and b.driver:
        _small(s,f"Noch {fernreise.remaining(b.driver):.1f} km".replace(".",","),x+675,y+20,245,PALE,True,align="midright")
    elif not b.voyage:
        _button(g,x+506,y+4,169,"Alle einsteigen","Schiff Alle",
                bool(_candidates(g,b)) and len(members)+len(boarding)<b.capacity)
    for j,k in enumerate(_page(g,order,x,y)):
        p=roster[k]
        top=y+46+46*j
        pg.draw.rect(s,CARD,(x,top,676,42),border_radius=6)
        s.blit(dressed(p,37),(x+8,top+2))
        _small(s,p.name,x+52,top+21,115,p.color,True)
        state=("Am Steuer" if p is b.driver else "An Bord" if p in members else
               "Auf dem Weg zum Schiff" if p in boarding else "Am Ostkap" if p in visiting else area(p))
        write(s,state,(x+173,top+21),14,MINT if p in members else PALE)
        _button(g,x+415,top+5,118,"Folgen","Schiff Folgen "+str(k))
        if p in members:
            _button(g,x+540,top+5,127,"Aussteigen","Schiff Aus "+str(k),
                    not b.voyage and not boarding and not b.pending)
        elif p in visiting:
            _button(g,x+540,top+5,127,"Rückfahrt","Schiff Start",not b.driver,GOLD)
        else:
            _button(g,x+540,top+5,127,"Einsteigen","Schiff Ein "+str(k),
                    _can_board(g,b,p,boarding),MINT)


def _can_board(g,b,p,boarding):
    return (not b.voyage and p not in boarding and not p.carrying and not p.on_rock
            and not p.horse and not p.aboard and area(p)=="Hauptinsel"
            and g.world.seat_available(p,b,"Steuer",True))


def _candidates(g,b):
    boarding=g.world.boarding(b)
    return [p for p in g.roster() if _can_board(g,b,p,boarding)]


def _page(g,items,x,y):
    n=max(1,math.ceil(len(items)/ROWS))
    g.ship_page=min(n-1,max(0,g.ship_page))
    start=ROWS*g.ship_page
    if n>1:
        _button(g,x+456,y+330,64,"‹","Schiff Vorige",g.ship_page>0)
        write(g.screen,f"{g.ship_page+1} / {n}",(x+565,y+346),14,PALE,True,"center")
        _button(g,x+612,y+330,64,"›","Schiff Weiter",g.ship_page+1<n)
    return items[start:start+ROWS]


def _cargo(g,b,x,y):
    s,w,p,tab=g.screen,g.world,g.chosen,g.ship_tab
    free=fracht.listing(w,b,p,tab)
    loaded=fracht.listing(w,b,p,tab,onboard=True)
    if tab=="Essen" and b.voyage and b.voyage.food:
        loaded["Proviant"]+=b.voyage.food
    names=sorted(free.keys()|loaded.keys(),key=lambda k:(k!="Proviant",k))
    write(s,{"Waren":"Ware","Essen":"Lebensmittel","Tiere":"Tierart"}[tab],(x+11,y+20),14,PALE,True)
    write(s,"An Land",(x+245,y+20),14,PALE,True,"center")
    write(s,"An Bord",(x+353,y+20),14,PALE,True,"center")
    if fracht.docked(b):
        write(s,"Menge",(x+444,y+20),13,PALE,True)
        for i,k in enumerate(("1","10","Alle")):
            g.button((x+492+60*i,y+4,55,31),k,"Schiff Menge "+k,g.ship_amount==k,13)
    else:
        write(s,"Umladen nur im Hafen",(x+671,y+20),14,GOLD,True,"midright")
    for j,name in enumerate(_page(g,names,x,y)):
        top=y+46+46*j
        pg.draw.rect(s,CARD,(x,top,676,42),border_radius=6)
        inv._icon(s,"Futter" if name=="Proviant" else name,(x+25,top+20),33)
        label=name+" (roh)" if tab=="Essen" and name in ("Kuh","Pferd","Schaf","Ente","Fisch") else name
        _small(s,label,x+48,top+21,136,TEXT,True)
        _small(s,_number(free[name]) if fracht.docked(b) else "–",x+245,top+21,100,PALE,True,align="center")
        _small(s,_number(loaded[name]),x+353,top+21,100,MINT,True,align="center")
        room=(len(b.cargo.animals)<fracht.TIERE if tab=="Tiere" else tab=="Essen" or b.cargo.room(name)>0)
        _button(g,x+415,top+5,118,"Einladen","Schiff Laden "+name,free[name]>0 and room,MINT)
        _button(g,x+540,top+5,127,"Ausladen","Schiff Entladen "+name,loaded[name]>0 and fracht.docked(b))
    if not names:
        icon(s,"shipyard" if fracht.docked(b) else "knarr",(x+338,y+151),100)
        write(s,"Hier ist gerade nichts zum Umladen." if fracht.docked(b) else "Diese Abteilung ist leer.",
              (x+338,y+227),16,PALE,True,"center")
    detail={"Waren":"Saatgut und Fäden belegen je 1.000 Stück einen Platz.",
            "Essen":"Ein Barren Proviant zählt als eine Portion.",
            "Tiere":"Nur freie Tiere können an Bord gehen."}[tab]
    _small(s,detail,x,y+346,445,PALE,size=13)


def popup(g,r):
    s,b=g.screen,_ship(g)
    x,y=r.left+27,r.top
    g.button((r.right-230,y+19,94,34),"Werft","Werft",color=GOLD)
    g.button((r.right-332,y+19,94,34),"Atlas","Fjordland",color="#72d3ff")
    _tabs(g,b,x,y+67)
    if not b:
        icon(s,"knarr",(x+338,y+274),190)
        write(s,"Noch kein Schiff am Westufer",(x+338,y+403),21,TEXT,True,"center")
        write(s,"Für den Bau braucht das Dorf 100 Holz und 400 Stück Stoff.",(x+338,y+439),16,PALE,False,"center")
        g.button((x+230,y+479,216,39),"Zur Werft","Werft",True)
        return
    title="Auf See" if not fracht.docked(b) else "Ostkap" if b.voyage else "Westufer"
    write(s,title,(x+153,y+35),15,GOLD,True)
    if g.ship_tab=="Personen":
        _people(g,b,x,y+145)
    else:
        _cargo(g,b,x,y+145)
    s.fill(LINE,(x,y+513,676,1))
    if b.voyage:
        info="Zur Heimfahrt treffen sich die Reisenden am Steg." if not b.driver else "Das Schiff ist unterwegs."
    else:
        passengers=len(b.occupants)+len(g.world.boarding(b))
        need=passengers*fernreise.PROVIANT
        info=f"Für die Überfahrt braucht jede Person {fernreise.PROVIANT} Barren."
        if passengers:
            ready=b.cargo.food+g.world.werft.proviant+g.world.chest.food
            info=f"Für die Überfahrt · {_number(need)} Barren"
            info+=" · bereit" if ready>=need else f" · noch {_number(need-ready)} fehlen"
    if g.ship_tab=="Waren" and fracht.docked(b):
        info=f"Vorräte von {g.chosen.name} und vom Ufer. Ausladen am Steg."
    if g.ship_tab=="Tiere" and fracht.docked(b):
        info="Ausgeladene Tiere gehen an Land und können wieder mitfahren."
    _small(s,g.ship_note or info,x,y+537,482,GOLD if g.ship_note else TEXT,True,14)
    write(s,"Die Spielzeit steht still, solange das Schiffsmenü geöffnet ist.",(x,y+564),13,PALE)
    if b.voyage and b.driver:
        g.button((x+497,y+531,179,39),"Schiff folgen","Schiff Verfolgen",True)
    elif b.voyage or (b.driver and not g.world.boarding(b) and not b.pending):
        g.button((x+497,y+531,179,39),"Rückfahrt" if b.voyage else "Überfahrt starten","Schiff Start",True)
    else:
        g.button((x+497,y+531,179,39),"Zur Karte","Zu",True)


def _follow(g,p):
    g.chosen=p
    g.page=3*(g.roster().index(p)//3)
    g.follow=True
    g.map.cave=p.cave
    g.map.depth=p.depth
    g.map.home()
    g.map.zoom=6
    g.dialog=g.drag=None


def action(g,cmd):
    if cmd=="Schiff":
        g.dialog=cmd
        g.drag=None
        g.ship_tab="Personen"
        g.ship_amount="1"
        g.ship_note=""
        g.ship_page=0
        return True
    if not cmd.startswith("Schiff "):
        return False
    b=_ship(g)
    if b is None:
        return True
    w=g.world
    op,_,arg=cmd[7:].partition(" ")
    g.ship_note=""
    if op=="Tab":
        g.ship_tab=arg
        g.ship_page=0
    elif op=="Menge":
        g.ship_amount=arg
    elif op in ("Vorige","Weiter"):
        g.ship_page+=1 if op=="Weiter" else -1
    elif op in ("Laden","Entladen"):
        amount=None if g.ship_amount=="Alle" else int(g.ship_amount)
        n=fracht.transfer(w,b,g.chosen,g.ship_tab,arg,amount,op=="Entladen")
        if n:
            g.ship_note=f"{_number(n)} × {arg} "+("eingeladen" if op=="Laden" else "ausgeladen")+"."
        else:
            g.ship_note="Dafür fehlt Platz oder der Vorrat ist aufgebraucht."
    elif op=="Alle":
        sent=0
        for p in _candidates(g,b):
            if len(b.occupants)+len(w.boarding(b))>=b.capacity:
                break
            if w.command(p,"Einsteigen",b):
                sent+=1
        g.ship_note=("Eine Person geht nach dem Schließen zum Schiff." if sent==1 else
                     f"{sent} Personen gehen nach dem Schließen zum Schiff.")
    elif op in ("Ein","Aus","Folgen"):
        p=g.roster()[int(arg)]
        if op=="Folgen":
            _follow(g,p)
        elif w.command(p,"Einsteigen" if op=="Ein" else "Aussteigen",b):
            g.ship_note=p.name+(" geht zum Schiff." if op=="Ein" else " geht an Land.")
        else:
            g.ship_note=w.events[0][1] if w.events else "Das geht gerade nicht."
    elif op=="Verfolgen":
        _follow(g,b.driver)
    elif op=="Start":
        p=b.driver or next((q for q in b.visitors if q.needs.alive),None)
        if p and w.command(p,"Überfahrt"):
            _follow(g,p)
        else:
            g.ship_note=w.events[0][1] if w.events else "Die Besatzung fehlt."
    return True
