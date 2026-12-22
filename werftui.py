"""Stand der Expedition, Inselgespräche und Handarbeit an der Werft."""
import pygame as pg

import expedition
import fernreise as see
from karte import icon, write, font
from regeln import DAY, calendar
from ausruestung import held

MINT="#69e5bd"
GOLD="#ffcd76"
PALE="#aac7ca"
INK="#0e232c"
CARD="#1a3842"
TEXT="#f2fbf6"
BLUE="#72d3ff"


def _card(s,x,y,width,height,color=CARD):
    pg.draw.rect(s,color,(x,y,width,height),border_radius=9)


def _track(s,x,y,n,total,color):
    pg.draw.rect(s,"#0b242d",(x,y,260,7),border_radius=3)
    if n:
        pg.draw.rect(s,color,(x,y,round(260*min(1,n/total)),7),border_radius=3)


def _datum(t):
    jahr,tag,*_=calendar(int(t//DAY))
    return f"J{jahr} · Tag {tag}"


def _status(w):
    v=w.werft
    if v.schiff and v.schiff.voyage:
        b=v.schiff
        if b.driver:
            distance=f"{see.remaining(b.driver):.1f}".replace(".",",")
            names=" und ".join(q.name for q in b.occupants) if len(b.occupants)<=2 else f"{len(b.occupants)} Personen an Bord"
            return ("Heimfahrt" if b.voyage.returning else "Auf See",f"Noch {distance} km  ·  "+names)
        return "Am Ostkap","Landgang in Fjordland"
    if v.schiff:
        if v.phase in ("Idee","Beratung"):
            return ("Reisevorschlag" if w.ki is not None and not v.reisen else "Weitere Reise"),v.hinweis
        if v.phase!="Zurück" and (v.crew or v.aktiv):
            return ("Reisevorbereitung" if v.aktiv else v.phase),v.hinweis
        if v.abfahrt is not None and v.heimkehr is not None:
            return "Zurück aus Fjordland",f"Letzte Abfahrt {_datum(v.abfahrt)}    ·    Rückkehr {_datum(v.heimkehr)}"
        return (v.phase if v.crew else "Im Hafen",v.hinweis if v.aktiv or v.crew else "Das Schiff liegt am Westufer und ist bereit für eine neue Reise.")
    if v.phase=="Idee":
        if w.ki is not None:
            return "Reisevorschlag",v.hinweis
        reason=expedition.debate_block(w,expedition._adults(w))
        return "Reisevorschlag",reason or "Das Dorf berät demnächst über die Reise nach Fjordland."
    if not v.aktiv:
        return v.phase,v.hinweis
    if not w.stores:
        return "Lager fehlt","Für den Werftbetrieb braucht das Dorf eine Kiste oder ein fertiges Haus."
    workers=expedition._adults(w)
    if not workers:
        return "Werft wartet","Zurzeit ist kein Erwachsener auf Auto auf der Hauptinsel verfügbar."
    if v.holz>=see.HOLZ and v.stoff>=see.STOFF:
        if not v.site:
            return "Schiffbau","Wir suchen einen freien Anleger am Westufer."
        builder=next((p for p in w.people if p.needs.alive and p.task=="Großschiff"),None)
        return "Schiffbau",builder.name+" baut das Schiff am Westufer." if builder else "Alles vorhanden. Wir warten auf einen freien Schiffbauer."
    if v.stoff>=see.STOFF:
        return "Rumpf bauen",f"Das Segel ist fertig. Für den Rumpf fehlen noch {see.HOLZ-v.holz} Holz."
    if v.bedarf and not w.count("Schaf"):
        return "Es fehlt Wolle","Auf der Insel gibt es keine Schafe mehr."
    if not v.maschine:
        return "Vorbereitung","Die Nähmaschine braucht vier Stück bearbeitetes Holz."
    if not v.wolle and v.faden<expedition.FADEN_PRO_WOLLE and v.bedarf:
        if not any(a.alive and a.species=="Schaf" and a.wool_at<=w.time for a in w.animals):
            return "Schafschur","Bei den Schafen wächst die Wolle nach. Eine Schur ist alle zwei Tage möglich."
        if not any(held(p,"Schere") for p in workers):
            if any(p.task=="Schere" for p in workers):
                return "Schafschur","In der Schmiede entsteht eine neue Schere."
            if any(p.task in ("Eisen holen","Expedition") or p.cave and p.mine_goal in ("Eisen","Erkunden")
                   for p in w.people if p.needs.alive):
                return "Schafschur","Keine Schere zur Hand. In der Mine läuft die Suche nach Erz."
            return "Schafschur","Keine Schere zur Hand. Für eine neue braucht die Schmiede ein Eisen."
        return "Schafschur",f"Für das Segel fehlen noch {v.bedarf} Schuren."
    if v.wolle and v.faden<expedition.FADEN_PRO_WOLLE:
        return "Garn spinnen",f"Die Werft hat {v.wolle} Wolle. Eine Portion Garn braucht vier Minuten."
    return "Segel nähen",f"Noch {see.STOFF-v.stoff} Stoff für das Segel. Das Dorf teilt sich die Arbeit."


def _message(s,x,y,message):
    stamp,name,color,text=message
    yr,day,*_=calendar(int(stamp//DAY))
    _card(s,x,y,676,57)
    pg.draw.rect(s,color,(x,y+9,4,39),border_radius=2)
    write(s,name,(x+16,y+17),15,color,True)
    write(s,f"J{yr} · Tag {day}",(x+16,y+38),13,PALE)
    size=15
    while True:
        rows=[""]
        for word in text.split():
            trial=(rows[-1]+" "+word).strip()
            if font(size).size(trial)[0]>530:
                rows.append(word)
            else:
                rows[-1]=trial
        if len(rows)<=2 or size==12:
            break
        size-=1
    step=19 if len(rows)<=2 else 16
    for i,part in enumerate(rows):
        write(s,part,(x+119,y+28+step*i-step*(len(rows)-1)//2),size,TEXT)


def popup(g,r):
    s,w,p=g.screen,g.world,g.chosen
    v=w.werft
    x,y=r.left+27,r.top
    g.button((r.right-230,y+19,94,34),"Weiter" if g.paused else "Pause","Pause",g.paused)
    g.button((r.right-332,y+19,94,34),"Atlas","Fjordland",color=BLUE)
    g.button((r.right-434,y+19,94,34),"Schiff","Schiff",color=GOLD)
    stage,info=_status(w)
    _card(s,x,y+68,676,113,"#173e4c")
    icon(s,"knarr",(x+67,y+124),108)
    write(s,stage,(x+137,y+94),20,MINT,True)
    size=14
    while size>11 and font(size).size(info)[0]>520:
        size-=1
    write(s,info,(x+137,y+124),size,TEXT)
    details=f"100 km zum Ostkap    ·    {see.KNOTEN:g} Knoten    ·    rund {see.DAUER_TEXT} Spieltage"
    if v.reisen:
        details=f"Abgeschlossene Reisen · {len(v.reisen)}"
        if v.phase=="Zurück" and w.ki is None:
            details+=f"    ·    Nächste Beratung im Frühling, Jahr {v.naechstes_jahr}"
        else:
            details+="    ·    100 km zum Ostkap"
    write(s,details,(x+137,y+155),14,PALE,True)
    crew=next((q for q in v.crew if q.needs.alive),None)
    if v.schiff:
        crew=v.schiff.driver or crew
    if v.pos or crew:
        g.button((x+506,y+77,158,30),"Crew folgen" if crew else "Zur Westküste","Werft zeigen",size=13,fill=INK,color=GOLD)
    for i,(name,art,n,total,color) in enumerate((
        ("Holz","log",v.holz,see.HOLZ,GOLD),("Stoff","cloth",v.stoff,see.STOFF,MINT),
        ("Proviant","chest",min(expedition.VORRAT,v.proviant+(v.schiff.cargo.food if v.schiff else 0)),expedition.VORRAT,BLUE))):
        top=y+208+46*i
        icon(s,art,(x+18,top+5),32)
        used=(i<2 and v.schiff) or (i==2 and v.schiff and v.schiff.voyage)
        value=("Verbaut" if i<2 else "Verladen") if used else f"{n} / {total}"
        write(s,name,(x+45,top),15,TEXT,True)
        write(s,value,(x+305,top),15,color,True,"midright")
        _track(s,x+45,top+13,total if used else n,total,color)
    _card(s,x+333,y+194,343,133)
    icon(s,"sewing",(x+371,y+229),54)
    write(s,"Nähmaschine",(x+410,y+215),16,TEXT,True)
    status="Einsatzbereit" if v.maschine else f"{v.werkholz} / 4 Werkholz"
    person=next((q for q in w.people if q.task=="Stoff" and q.needs.alive),None)
    if person:
        status=person.name+" näht" if person.work else person.name+" geht zur Maschine"
    write(s,status,(x+410,y+239),14,MINT if v.maschine else GOLD)
    s.fill("#33545e",(x+349,y+259,311,1))
    for i,(art,label) in enumerate((("shears",f"{v.schuren} Schuren"),("wool",f"{v.wolle} Wolle"),("thread",f"{v.faden} Fäden"))):
        a=x+357+104*i
        icon(s,art,(a,y+280),23)
        write(s,label,(a+15,y+280),12,TEXT,True)
    write(s,"1 Wolle ergibt 1.000 Fäden. Nähen dauert 3 min.",(x+348,y+308),13,PALE)
    write(s,"Aufträge für "+p.name,(x,y+355),16,GOLD,True)
    hinweis=("Der Rat entscheidet über Vorbereitung und Abfahrt." if w.ki is not None
             else "Im Auto-Modus organisiert das Dorf die Reise selbst.")
    write(s,hinweis,(x+675,y+355),14,PALE,False,"midright")
    for i,(title,task) in enumerate((("Spinnen","Segelgarn"),("Maschine bauen","Nähmaschine"),("Stoff nähen","Stoff"),
                                      ("Material abgeben","Werft beliefern"),("Schiff bauen","Großschiff"))):
        g.button((x+136*i,y+376,132,34),title,"Befehl "+task,size=13)
    write(s,"Im Gespräch",(x,y+441),16,TEXT,True)
    if not v.crew:
        g.button((x+327,y+424,211,32),"Pause bei Abfahrt · "+("An" if g.pause_on_ship else "Aus"),
                 "Abfahrtspause",g.pause_on_ship,size=13)
    g.button((x+547,y+424,129,32),"Zum Inselrat","Inselrat",size=13,color=GOLD)
    if v.messages:
        for i,msg in enumerate(list(v.messages)[:2]):
            _message(s,x,y+465+62*i,msg)
    else:
        _card(s,x,y+465,676,107)
        icon(s,"shipyard",(x+60,y+519),80)
        write(s,"Noch keine Reise geplant",(x+120,y+501),16,TEXT,True)
        write(s,"Sobald das Dorf Vorräte lagern kann, beraten die Erwachsenen",(x+120,y+527),14,PALE)
        write(s,"über eine gemeinsame Überfahrt nach Fjordland.",(x+120,y+547),14,PALE)


def action(g,cmd):
    if cmd=="Werft":
        g.dialog=cmd
        g.drag=None
    elif cmd=="Abfahrtspause":
        g.pause_on_ship=not g.pause_on_ship
    elif cmd=="Werft zeigen":
        v=g.world.werft
        q=(v.schiff and v.schiff.driver) or next((p for p in v.crew if p.needs.alive),None)
        g.dialog=g.drag=None
        g.map.cave=g.waiting_for_shaft=False
        g.map.depth=0
        g.map.home()
        g.map.zoom=6
        g.follow=bool(q)
        if q:
            g.chosen=q
            g.page=3*(g.roster().index(q)//3)
        elif v.pos:
            g.map.focus.update(v.pos)
    else:
        return False
    return True

