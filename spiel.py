"""Inselwelt – mit Python, pygame-ce und NumPy starten."""
import os
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import math
import pygame as pg

from insel import terrain, offshore, water
from werkstatt import RECIPES, RAW, SMITH
from ausruestung import DURABILITY, IRON, left as remaining, best
import waldinsel
import hoehle
import orbit
import atlas16
import werftui
import versorgung
import schiffsmenue
import gatterui
import inventargrafik as inv
import wildnis
import kiblick
from insel_ki import IslandAI
from fuenfergruppe import erweitern
from lokalmodell import PROGRAM, Worker
from inventar16 import carried, inventory
from karte import Map, badge, font, icon, sprite, write, dressed, grave_sprite, fallen_sprite
from hausblick import draw_house
from jahreszeiten import sleeping, EXPOSURE
from riffweg import CENTER as REEF, contains as on_reef, collision
from riff import reef_icon, wreck_at
from regeln import phase, DAY, calendar, RIDE_SPEED
from natur import global_pos, OFFSET
from siedlung import HINTS
from minenarbeit import VEIN_NAMES
from fundstuecke import BURIAL_TASKS, BURIAL_TIME
from aktualisieren import TITEL
TABS = ("Aufträge","Werkstatt","Schmiede","Dorf & Feld","Wissen","Charakter")
CHAT_ROWS = 7
from simulation import World, WEATHER, describe_time, ADULT


INK, PANEL, CARD = "#0e232c", "#112b34", "#1a3842"
LINE, PALE, TEXT = "#31515a", "#aac7ca", "#f2fbf6"
MINT, GOLD, WATER, RED = "#69e5bd", "#ffcd76", "#72d3ff", "#ff796e"
MAX_SPEED = 6000
SPEED_COLORS = ("#a5fa96", "#20af60", "#dbec76", "#ffda36", "#ff983e", "#ff8c88", "#e33c4c")
SPEED_DIGITS = {getattr(pg, f"K_{i}"):str(i) for i in range(10)}
SPEED_DIGITS.update({getattr(pg, f"K_KP{i}"):str(i) for i in range(10)})
SPEED_CHARS = {**SPEED_DIGITS,pg.K_MINUS:"-",pg.K_KP_MINUS:"-",pg.K_PERIOD:".",
               pg.K_KP_PERIOD:".",pg.K_COMMA:","}


def speed_level(speed, living):
    """Grobe Aufwandsschätzung für die Simulation, bezogen auf die drei Startfiguren."""
    weight = speed * max(3, living)
    return sum(weight >= 3*threshold for threshold in (2,10,30,100,600,2000))


MIN_SIZE = 1050, 680
BAR = 70
FLOOR_KEYS = {pg.K_1:0, pg.K_2:1, pg.K_3:2, pg.K_KP1:0, pg.K_KP2:1, pg.K_KP3:2}
PAN_KEYS = {pg.K_LEFT:(-1,0),pg.K_RIGHT:(1,0),pg.K_UP:(0,-1),pg.K_DOWN:(0,1)}
MINE_ITEMS = (("coal","Kohle"),("iron","Eisen"),("gold","Gold"),("torch0","Fackel"))


def box(surface, rect, color, radius=8, border=0):
    return pg.draw.rect(surface, color, rect, border, border_radius=radius)


def wrap_text(text,width,size=14):
    lines=[""]
    for word in text.split():
        while len(word)>1 and font(size).size(word)[0]>width:
            i=len(word)-1
            while i>1 and font(size).size(word[:i])[0]>width:
                i-=1
            if lines[-1]:
                lines.append("")
            lines[-1]=word[:i]
            word=word[i:]
            lines.append("")
        trial=(lines[-1]+" "+word).strip()
        if lines[-1] and font(size).size(trial)[0]>width:
            lines.append(word)
        else:
            lines[-1]=trial
    return lines


def fitted_size(text,width,size=14,bold=False):
    while size>10 and font(size,bold).size(text)[0]>width:
        size-=1
    return size


def boat_hint(boat,person,world):
    """Zeigt echte Sitzplätze, auch wenn am Ufer schon jemand am Steuer sitzt."""
    if boat.large:
        return (f"Großschiff · {len(boat.occupants)}/{boat.capacity} Personen · "
                f"{len(boat.cargo.animals)}/50 Tiere · {boat.cargo.slots}/50 Waren · L für Ladung")
    prefix=f"Boot · {len(boat.occupants)}/2"
    if boat.driver:
        prefix+=f" · {boat.driver.name} am Steuer"
    else:
        prefix+=f" · von {boat.owner}"
    if boat.passenger:
        return prefix+f" · {boat.passenger.name} fährt mit"
    if not boat.at_shore:
        return prefix+" · Einsteigen nur am Ufer"
    boarding=world.boarding(boat)
    if boarding and (person in boarding or not world.seat_available(person,boat,"Steuer",True)):
        names=" und ".join(p.name for p in boarding)
        return prefix+f" · {names} "+("steigen ein" if len(boarding)>1 else "steigt ein")
    if person.boat is not None:
        return prefix+" · Platz frei"
    return prefix+(" · Rechtsklick zum Mitfahren" if boat.driver else " · Rechtsklick zum Einsteigen")


def heart(s, x, y, full):
    color = RED if full else "#466069"
    for j, row in enumerate(("0110110", "1111111", "1111111", "0111110", "0011100", "0001000")):
        for i, bit in enumerate(row):
            if bit == "1":
                s.fill(color, (x+i*2, y+j*2, 2, 2))
    if full:
        s.fill("#ffc0a3", (x+2, y+2, 2, 2))


def sky(s, x, y, weather):
    if weather == "Sonnig":
        pg.draw.circle(s, GOLD, (x, y), 7)
        for i in range(8):
            d = pg.Vector2(1, 0).rotate(i * 45)
            pg.draw.line(s, GOLD, (x, y)+d*10, (x, y)+d*13, 2)
    else:
        for dx, dy, r in [(-7,1,6), (0,-3,8), (8,1,6)]:
            pg.draw.circle(s, "#dce9ec", (x+dx,y+dy), r)
        box(s, (x-7,y,16,7), "#dce9ec", 0)
        if weather=="Gewitter":
            pg.draw.polygon(s,GOLD,[(x,y+1),(x+6,y+1),(x+1,y+7),(x+5,y+7),(x-4,y+16),(x-2,y+9),(x-7,y+9)])
        if weather == "Schnee":
            for dx in (-6,0,6):
                pg.draw.circle(s,"#eaffff",(x+dx,y+12),2)
        if weather == "Regen":
            for dx in (-5,1,7):
                pg.draw.line(s, WATER, (x+dx,y+9), (x+dx-2,y+13), 2)


class Game:
    def __init__(self, size=None, seed=None, worker=None):
        self.worker=worker
        pg.display.init()
        if not pg.font.get_init():
            font.cache_clear()
        pg.font.init()
        sw, sh = pg.display.get_desktop_sizes()[0]
        if not size:
            size = max(MIN_SIZE[0], min(1400,sw-66)), max(MIN_SIZE[1], min(880,sh-105))
        self.screen = pg.display.set_mode(size, pg.RESIZABLE)
        pg.display.set_caption(TITEL)
        pg.display.set_icon(sprite("pick", 48))
        self.buttons = []
        self.mouse = pg.mouse.get_pos()
        self.drag = None
        self.map_press = None
        self.pause_on_wreck=False
        self.pause_on_ship=False
        self.reset(seed)

    def reset(self, seed=None):
        self.speed_edit=None
        self.speed_selected=False
        self.fence_plan=None
        self.page=0
        self.chat=True
        self.chat_offset=0
        self.memory_page=0
        self.dead_page=0
        self.chat_anchor=None
        self.council_only=False
        self.search_only=False
        self.house_view=None
        self.body_view=None
        self.council_seen=None
        self.follow=False
        self.waiting_for_shaft=False
        self.map = Map()
        self.pan_keys=set()
        self.spotted=None
        self.world = World(seed)
        if self.worker:
            erweitern(self.world)
            self.world.ki=IslandAI(self.world,self.worker)
        self.chosen = self.world.people[0]
        self.paused = False
        self.speed = 1
        self.anim = 0.0
        self.last_thunder = -5
        self.dialog = None
        self.drag = None

    def button(self, rect, label, action, selected=False, size=14, color=TEXT, fill=None):
        r = pg.Rect(rect)
        self.buttons.append((r, action))
        hover = r.collidepoint(self.mouse)
        bg = MINT if selected else ("#315865" if hover else fill or "#21434d")
        box(self.screen, r, bg, 7)
        if label:
            write(self.screen, label, r.center, size, INK if selected else color, True, "center")
        return r

    def header(self):
        s,w,width=self.screen,self.world,self.screen.width
        year,day,_,season=w.date
        s.fill(INK,(0,0,width,BAR))
        s.fill(LINE,(0,BAR-1,width,1))
        icon(s,"pick",(37,34),47)
        write(s,"Inselwelt",(68,32),25,TEXT,True)
        s.fill(LINE,(193,14,1,41))
        write(s,f"Tag {day}",(213,23),18,TEXT,True)
        write(s,f"{season} · Jahr {year}",(213,46),14,PALE)
        x=345 if width<1150 else 375
        write(s,describe_time(w.time),(x,23),18,TEXT,True)
        write(s,phase(w.time)[0],(x,46),14,PALE)

        center=width//2
        if w.ki:
            ai=w.ki
            active=ai.enabled
            color=PALE if not active else MINT if ai.online else GOLD
            label=("Rat" if ai.fast or ai.beraet else "KI") if active else "KI aus"
            btn=self.button((center-99,15,62,39),"","KI",fill=CARD)
            pg.draw.circle(s,color,(btn.left+12,btn.centery),4)
            write(s,label,(btn.centerx+6,btn.centery),14 if active else 12,color,True,"center")
        r=self.button((center-27,10,54,49),"","Pause",self.paused,fill=CARD)
        if self.paused:
            pg.draw.polygon(s,INK,[(center-6,23),(center+10,34),(center-6,45)])
        else:
            for dx in (-9,3):
                box(s,(center+dx,24,6,21),MINT,2)
        if r.collidepoint(self.mouse) and not self.dialog and width-440-r.right>55:
            write(s,"Weiter" if self.paused else "Pause",(r.right+8,34),13,MINT,True)
        self.speed_field(width-440)
        self.button((width-124,15,39,39),"?","Hilfe",size=18,fill=CARD)
        self.button((width-78,15,64,39),"Neu","Neu",fill=CARD)

    def speed_value(self):
        if self.speed_edit is None:
            return self.speed
        return int(self.speed_edit) if self.speed_edit.isdecimal() else 0

    def speed_field(self,x):
        s=self.screen
        editing=self.speed_edit is not None
        digits=self.speed_edit if editing else str(self.speed)
        value=self.speed_value()
        valid=1<=value<=MAX_SPEED
        level=speed_level(value,sum(p.needs.alive for p in self.world.people))
        color=SPEED_COLORS[level] if valid else RED
        write(s,"Zeitraffer",(x,23),16,TEXT,True)
        box(s,(x+77,14,18,18),CARD,4)
        write(s,"T",(x+86,23),12,PALE,True,"center")
        hint=f"Aufwand {level+1}/7" if not editing else ("Enter · Esc" if valid else f"1 bis {MAX_SPEED}")
        if not editing and self.speed>10 and self.world.ki and self.world.ki.beraet:
            hint="Inselrat · 1×"
        write(s,hint,(x,46),13,PALE if valid else RED)
        field=pg.Rect(x+104,12,114,45)
        self.buttons.append((field,"Zeitraffer"))
        box(s,field,"#06161e")
        border=MINT if editing or field.collidepoint(self.mouse) else LINE
        box(s,field,border if valid else RED,8,2)
        size=fitted_size(digits,74,24,True)
        pos=(field.right-34,field.centery)
        if editing and self.speed_selected:
            width=font(size,True).size(digits)[0]
            box(s,(pos[0]-width-4,19,width+8,31),"#234750",4)
        write(s,digits,pos,size,color,True,"midright")
        write(s,"×",(field.right-17,field.centery),18,PALE,True,"center")
        if editing and not self.speed_selected and pg.time.get_ticks()%1000<600:
            box(s,(pos[0]+2,23,2,23),TEXT,0)
        self.button((x+226,15,72,39),"OK" if editing else "Ändern",
                    "Tempo OK" if editing else "Zeitraffer",editing and valid,fill=CARD)

    def finish_speed(self):
        value=self.speed_value()
        if 1<=value<=MAX_SPEED:
            self.speed=value
            self.speed_edit=None
        else:
            self.speed_selected=True

    def speed_key(self,e):
        if e.key==pg.K_ESCAPE:
            self.speed_edit=None
        elif e.key in (pg.K_RETURN,pg.K_KP_ENTER,pg.K_TAB):
            self.finish_speed()
        elif e.key==pg.K_a and getattr(e,"mod",0)&pg.KMOD_CTRL:
            self.speed_selected=True
        elif e.key in (pg.K_BACKSPACE,pg.K_DELETE):
            self.speed_edit="" if self.speed_selected or e.key==pg.K_DELETE else self.speed_edit[:-1]
            self.speed_selected=False
        elif e.key in SPEED_CHARS:
            digits="" if self.speed_selected else self.speed_edit
            if digits=="0" and e.key in SPEED_DIGITS:
                digits=""
            # Eine zusätzliche Stelle zeigt auch bei fünf Ziffern einen ungültigen Wert.
            self.speed_edit=(digits+SPEED_CHARS[e.key])[:5]
            self.speed_selected=False

    def weather_gauge(self):
        s,w=self.screen,self.world
        y=self.map.bounds.centery-123
        area=self.button((15,y,70,216),"","Wetter",fill=INK)
        temp=w.temperature
        fill=WATER if temp<=0 else RED if temp>=28 else MINT
        x=area.centerx
        sky(s,x,y+22,w.weather)
        write(s,w.weather,(x,y+45),fitted_size(w.weather,63,12,True),TEXT,True,"center")
        base=y+166
        column=x-10
        box(s,(column-5,y+61,10,110),"#415f67",5)
        height=min(102,max(2,round((temp+15)*1.85)))
        box(s,(column-3,base-height,6,height+4),fill,3)
        pg.draw.circle(s,fill,(column,base+2),8)
        for degree in (40,30,20,10,0,-10):
            level=base-round((degree+15)*1.85)
            pg.draw.line(s,PALE,(column+8,level),(column+12,level))
            write(s,str(degree),(column+16,level),11,PALE)
        write(s,f"{temp} °C",(x,y+195),16,fill,True,"center")

    def island_info(self):
        s,w,cam=self.screen,self.world,self.map
        x,y=cam.bounds.right-420,BAR+16
        frame=box(s,(x,y,364,71),INK,9)
        s.fill(LINE,(x+125,y+10,1,51))
        icon(s,"chest",(x+21,y+19),27)
        store=f"{w.chest.food:g} Barren".replace(".",",") if w.stores else "Kein Lager"
        write(s,store,(x+40,y+19),fitted_size(store,81,13,True),GOLD,True)
        icon(s,"kiln" if w.oven else "fire1" if w.fire else "fire_off",(x+21,y+50),25)
        state=(("Ofen" if w.oven else "Feuer")+(" an" if w.fire else " aus")) if w.fire_pos else "Kein Feuer"
        write(s,state,(x+40,y+50),13,GOLD if w.fire else PALE,True)
        pt=cam.meters(self.mouse) if cam.bounds.collidepoint(self.mouse) else cam.focus
        write(s,cam.coordinates(pt),(x+245,y+17),13,PALE,True,"center")
        for i,(kind,art) in enumerate((("Haus","house"),("Kuh","cow0"),("Schaf","sheep0"),("Pferd","horse"),("Ente","duck0"))):
            left=x+130+i*46
            n=len(w.homes) if i==0 else w.count(kind)
            hit=pg.Rect(left,y+32,46,34)
            if n or i==0:
                self.buttons.append((hit,"Tier "+kind if i else "Dorfleben"))
                if hit.collidepoint(self.mouse):
                    box(s,hit,"#315865",6)
            icon(s,art,(left+13,y+49),25)
            write(s,str(n),(left+26,y+49),13,TEXT,True)
        self.buttons.append((frame,None))

    def figure_controls(self):
        s,p=self.screen,self.chosen
        if not p.needs.alive:
            return
        width=min(477,self.map.bounds.width-323)
        x,y=self.map.bounds.centerx-width//2,s.height-64
        frame=box(s,(x,y,width,52),INK,11)
        s.blit(dressed(p,42),(x+3,y+5))
        title=pg.Rect(x+43,y+7,68,38)
        write(s,p.name,(title.left+2,y+25),fitted_size(p.name,63,16,True),p.color,True)
        step=(width-116)//4
        for i,(label,cmd,active) in enumerate((("Auto","Auto",not p.manual),("Inventar","Inventar",False),
                                               ("Folgen","Folgen",self.follow),("Daten","Charakter",False))):
            self.button((x+111+step*i,y+7,step-4,38),label,cmd,active,14,fill=CARD)
        self.buttons.append((frame,None))

    def person_card(self, rect, p):
        s, r = self.screen, pg.Rect(rect)
        self.buttons.append((r,p))
        chosen = p is self.chosen
        box(s,r,"#234750" if chosen or r.collidepoint(self.mouse) else CARD,10)
        if chosen:
            box(s,r,p.color,10,2)
        x, y, right = r.left, r.centery, r.right
        s.blit(dressed(p,44),(x+5,y-22))
        name_size=fitted_size(p.name,51,17,True)
        name=write(s,p.name,(x+54,y-12),name_size,p.color,True)
        hearts=max(x+99,name.right+6)
        for i in range(2):
            heart(s,hearts+i*17,y-18,p.needs.hearts>i)
        mode = "Manuell" if p.manual else "Auto"
        title=p.personality.title
        available=right-12-font(13,True).size(mode)[0]-(hearts+46)
        write(s,title,(hearts+39,y-11),fitted_size(title,available,13),PALE)
        if p.needs.alive:
            write(s,mode,(right-12,y-11),13,GOLD if p.manual else MINT,True,"midright")
        status=p.status
        if p.boat and p.boat.driver is p and status=="Fährt Boot":
            status="Am Steuer"
        color=TEXT
        if p.needs.alive:
            if p.exposure:
                status="Überhitzt" if p.warm else "Friert"
                status+=f" · −1 ♥ in {math.ceil(EXPOSURE-p.exposure)} s"
                color=RED if p.warm else WATER
            elif phase(self.world.time)[0]=="Nacht" and sleeping(p):
                status="Schläft"
                color=WATER
            elif p.missed_nights:
                status+=f" · {p.work_rate:.0%}"
                color=GOLD
        write(s,status,(x+54,y+12),fitted_size(status,r.width-152),color)
        if not p.needs.alive:
            return
        x = right - 94
        for i in range(5):
            color = "#62818b" if i<p.needs.required else "#142f38"
            box(s,(x+8*i,y+8,6,10),color,2)
            fill=round(10*min(1,max(0,p.needs.eaten-i)))
            if fill:
                box(s,(x+8*i,y+18-fill,6,fill),GOLD,1)
        x += 54
        color = WATER if p.needs.water else "#62818b"
        pg.draw.polygon(s,color,[(x,y+5),(x-5,y+13),(x+5,y+13)])
        pg.draw.circle(s,color,(x,y+14),5)
        write(s,f"{p.needs.water} l",(x+10,y+12),13,color,True)

    def roster(self):
        # Die Geburtsreihenfolge in der Simulation bleibt erhalten.
        return [p for p in self.world.people if p.needs.alive]

    def living_page(self,people,step=0):
        last=max(0,(len(people)-1)//3)
        self.page=3*min(last,max(0,self.page//3+step))
        if not self.chosen.needs.alive:
            self.follow=False
            if people:
                self.chosen=people[self.page]

    def sidebar(self,people):
        s, w, p = self.screen, self.world, self.chosen
        left = self.map.bounds.right
        s.fill(PANEL,(left,BAR,s.width-left,s.height-BAR))
        s.fill(LINE,(left,BAR,1,s.height-BAR))
        x, right, y = left+16, s.width-16, BAR+24
        wide = right - x
        self.button((x,y-15,94,30),"Dorfleben","Dorfleben",size=14,color=MINT)
        total=len(w.bodies)+len(w.graves)
        button=self.button((right-89,y-15,89,30),"","Verstorbene")
        s.blit(grave_sprite("fox",23,False),(button.left+4,y-11))
        caption=f"Tote · {total}"
        write(s,caption,(button.left+55,y),fitted_size(caption,56,14,True),TEXT,True,"center")
        middle=(x+94+button.left)//2
        if len(people)>3:
            if self.page:
                self.button((x+99,y-14,24,28),"‹","Zurück",size=19)
            if self.page+3<len(people):
                self.button((button.left-29,y-14,24,28),"›","Vor",size=19)
            count=f"{self.page+1}–{min(self.page+3,len(people))}/{len(people)}"
            write(s,count,(middle,y),fitted_size(count,wide-245,13,True),MINT,True,"center")
        else:
            write(s,f"{len(people)} aktiv",(middle,y),14,MINT,True,"center")
        y+=22
        h=min(74,58+(s.height-680)//7)
        for q in people[self.page:self.page+3]:
            self.person_card((x,y,wide,h),q)
            y+=h+7
        if not people:
            box(s,(x,y,wide,54),CARD,9)
            waiting="Jemand treibt zur Insel." if w.drifter else "Niemand lebt mehr im Dorf."
            write(s,waiting,(x+wide//2,y+27),15,PALE,True,"center")
            y+=61
        if people:
            y+=5
            if self.map.cave or self.map.orbit:
                # Die Minenleiste und die Planetenansicht brauchen den unteren Kartenrand.
                for i,(label,cmd,active) in enumerate((("Auto","Auto",not p.manual),("Inventar","Inventar",False),
                                                       ("Folgen","Folgen",self.follow),("Daten","Charakter",False))):
                    step=(wide+4)//4
                    self.button((x+step*i,y,step-4,31),label,cmd,active,13,fill=CARD)
                y+=37
        self.sidebar_chat(x,right,wide,y+3)

    def sidebar_chat(self,x,right,wide,y):
        s,w=self.screen,self.world
        s.fill(LINE,(x,y,wide,1))
        y += 23
        self.button((x,y-14,54,29),"Chat","Chatseite",self.chat)
        rat=self.button((x+59,y-14,wide-208,29),"Inselrat","Inselrat",size=13,color=GOLD)
        if w.council_messages and w.council_messages[0] is not self.council_seen:
            pg.draw.circle(s,GOLD,(rat.right-8,rat.top+7),3)
        self.button((right-144,y-14,79,29),"Chronik","Logseite",not self.chat,size=13)
        self.button((right-60,y-14,60,29),"Mehr","Chat" if self.chat else "Chronik",size=13,fill=CARD)
        y += 31
        if self.chat:
            for stamp,name,color,line in w.messages:
                lines=wrap_text(line,wide)
                if y+len(lines)*18+9>s.height:
                    if y+27>s.height:
                        break
                    lines=[wrap_text(line,wide-font(14).size("…")[0])[0]+"…"]
                write(s,name,(x,y),14,color,True)
                when=describe_time(stamp)
                if int(stamp//DAY)!=int(w.time//DAY):
                    yr,day,*_=calendar(int(stamp//DAY))
                    when=f"J{yr} · Tag {day} · {when}"
                write(s,when,(right,y),12,PALE,False,"midright")
                for line in lines:
                    y+=18
                    write(s,line,(x,y),14,TEXT)
                y+=26
        else:
            for when, event in w.events:
                if y+10 > s.height:
                    break
                self.entry(when,event,x,y,wide)
                y += 23

    def entry(self,when,event,x,y,width):
        write(self.screen,when,(x,y),13,MINT,True)
        size = 14
        while font(size).size(event)[0] > width-50 and size > 10:
            size -= 1
        write(self.screen,event,(x+49,y),size,TEXT)

    def show_floor(self,depth):
        """Nur die Kamera wechseln. Keine Figur bewegen oder ihren Auftrag ändern."""
        cam=self.map
        floor=self.world.mine.floors[depth]
        self.follow=False
        self.drag=None
        self.waiting_for_shaft=bool(depth and not floor.up)
        miners=[q for q in self.world.people if q.cave and q.depth==depth and q.needs.alive]
        if self.chosen in miners:
            pos=self.chosen.pos
        elif miners:
            pos=miners[0].pos
        else:
            ladders=floor.down if cam.cave and cam.depth>depth else floor.up
            pos=min(ladders,key=cam.focus.distance_to,default=hoehle.ENTRY)
        cam.look_below(depth,pos)

    def mine_bar(self):
        cam,p=self.map,self.chosen
        y=self.screen.height-99
        mid=cam.bounds.centerx
        floors=self.world.mine.floors
        if cam.depth and not floors[cam.depth].up:
            # Auch eine noch geschlossene Ebene lässt sich zur Orientierung auswählen.
            start=next(f.depth for f in floors if f.depth and not f.up)-1
            cy=cam.bounds.centery-22
            box(self.screen,(mid-260,cy-66,520,148),PANEL,12)
            icon(self.screen,"ladder",(mid-163,cy-33),36)
            write(self.screen,f"Ebene {cam.depth+1} hat noch keinen Zugang",(mid+16,cy-33),18,TEXT,True,"center")
            write(self.screen,f"Zuerst auf Ebene {start+1} mit Spitzhacke und Fackel „Tiefer graben“ wählen.",
                  (mid,cy+3),15,PALE,False,"center")
            self.button((mid-92,cy+31,184,34),f"Ebene {start+1} ansehen",f"Ebene {start+1}",True)
        if not p.cave:
            self.button((mid-127,y,254,36),p.name+" in die Mine schicken","Befehl Höhle",True)
            return
        floor=floors[p.depth]
        if p.depth!=cam.depth:
            down=p.depth<cam.depth
            cmd="Hinab" if down and floor.down else "Schacht" if down else "Hinauf"
            step=p.depth+(2 if down else 0)
            label="Tiefer graben" if cmd=="Schacht" else f"{cmd} zu Ebene {step}"
            self.button((mid-201,y,200,36),f"Zu {p.name} · Ebene {p.depth+1}","Folgen")
            if p.task in ("Schacht","Hinauf","Hinab","Rückweg"):
                badge(self.screen,p.status,mid+103,y+17,GOLD)
            else:
                self.button((mid+6,y,195,36),label,"Befehl "+cmd,True)
            return
        items=[("1 abbauen","Fund"),("Wand","Wand"),("Fackel bauen","Fackel"),
               ("Aufstellen","Aufstellen")]
        if p.depth<len(floors)-1:
            items.append(("Tiefer graben","Schacht"))
            if floor.down:
                items.append(("Hinab","Hinab"))
        if p.depth:
            items.append(("Hinauf","Hinauf"))
        items.append(("Ausgang","Verlassen"))
        width=min(113,(cam.bounds.width-18)//len(items))
        left=mid-len(items)*width//2
        for i,(label,action) in enumerate(items):
            self.button((left+i*width,y,width-5,34),label,"Befehl "+action,
                        size=13 if width<106 else 14,color=MINT if action in ("Hinauf","Hinab") else
                        GOLD if action in ("Fackel","Aufstellen") else TEXT)
        if p.work and p.task=="Fund" and p.target.kind in VEIN_NAMES:
            badge(self.screen,f"{p.status} · noch {p.target.remaining} Stück am Fundort",mid,y-21,GOLD)
        elif p.work:
            badge(self.screen,p.status,mid,y-21,GOLD)
        elif any(n.vein for n in self.world.exposed(cam.depth)):
            badge(self.screen,"Rechtsklick auf eine Ader baut ein Stück ab.",mid,y-21,MINT)
        elif floor.up or floor.down:
            badge(self.screen,"Leiter per Rechtsklick benutzen · kein Werkzeug nötig",mid,y-21,MINT)
        else:
            badge(self.screen,"Für den ersten Schacht brauchst du eine Spitzhacke und eine Fackel.",mid,y-21,GOLD)

    def mine_click(self,point,ore=None):
        w,p=self.world,self.chosen
        floor=w.mine.floors[p.depth]
        if ore is not None:
            ok=w.command(p,"Fund",ore.pos)
        elif not floor.lit(*point):
            w.log("Dort fehlt Licht. Fackel aufstellen.")
            ok=False
        elif not floor.walkable(*point):
            ok=w.command(p,"Wand",point)
        elif any(n.kind=="Stein" and math.dist(point,n.pos)<5 for n in w.exposed(p.depth)):
            ok=w.command(p,"Stein",point)
        else:
            ok=w.command(p,"Ziel",point)
        if not ok:
            self.chat=False

    def bag_hint(self,center,index):
        s=self.screen
        x,y=center-130,BAR+56
        box(s,(x,y,260,90),INK,9)
        box(s,(x,y,260,90),LINE,9,1)
        for i,(_,item) in enumerate(MINE_ITEMS):
            write(s,"Fackeln" if item=="Fackel" else item,(x+36+63*i,y+15),13,
                  GOLD if i==index else PALE,True,"center")
        s.fill(LINE,(x+12,y+30,236,1))
        name="Rucksack" if carried(self.chosen)["Rucksack"] else "Inventar"
        write(s,name+" von "+self.chosen.name,(x+13,y+47),15,MINT,True)
        depth=self.map.depth
        count=len(self.world.mine.floors[depth].torches)
        lamps="1 Fackel" if count==1 else f"{count} Fackeln"
        write(s,f"Auf Ebene {depth+1} aufgestellt · {lamps}",(x+13,y+70),13,TEXT)

    def body_hint(self,body):
        p=self.chosen
        afloat=not (body.cave or body.forest) and water(*body.pos)
        searcher=next((q for q in self.world.people if q.target is body and q.task in (*BURIAL_TASKS,"Durchsuchen")),None)
        items=[f"{n} {name}" for name,n in body.bag.items() if n and name!="Boot"]
        if body.cargo:
            items.append("Beute · "+body.cargo)
        title=("Grab · " if body.buried_by else "Leiche · ")+body.name
        if body.buried_by:
            year,day,*_=calendar(int(body.buried_at//DAY))
            items.insert(0,f"J{year} · Tag {day} · Beigesetzt von {body.buried_by}")
        if body.buried_by and not body.stocked:
            hint="Hier ruht "+("eine Wache" if body.sprite=="barbar" else body.name)+"."
        elif searcher:
            hint=f"{searcher.name} · {searcher.status}"
        elif not p.needs.alive:
            hint="Wähle einen lebenden Bewohner."
        elif not body.same_place(p):
            hint="Zuerst zur selben Insel oder Ebene gehen."
        elif afloat:
            hint="Linksklick für die Bergung"
        elif not body.stocked and not self.world.grave_allowed(body):
            hint="Zu wenig Platz für ein Grab."
        elif not body.stocked:
            tool=best(p,"Schaufel")
            hint=(f"Rechtsklick zum Begraben · {BURIAL_TIME[tool]} s" if tool else
                  "Zum Begraben fehlt eine Schaufel.")
        elif not body.available(p):
            hint="Erst die eigene Jagdbeute ablegen."
        else:
            hint="Rechtsklick zum Durchsuchen"
        lines=wrap_text("Todesursache · "+body.reason,278,14)
        lines+=wrap_text("Zuletzt · "+body.last_job,278,14)
        if items:
            lines+=wrap_text(" · ".join(items),278,14)
        if not body.buried_by:
            lines.append("Eine Schaufel wird benötigt." if afloat else
                         "Linksklick für Tragen und weitere Aktionen")
        rect=pg.Rect(0,0,306,65+len(lines)*20)
        rect.topleft=(self.mouse[0]+16,self.mouse[1]+13)
        if rect.right>self.map.bounds.right-8:
            rect.right=self.mouse[0]-16
        if rect.bottom>self.map.bounds.bottom-8:
            rect.bottom=self.mouse[1]-13
        rect.clamp_ip(self.map.bounds.inflate(-12,-12))
        box(self.screen,rect,INK,10)
        box(self.screen,rect,LINE,10,1)
        x=rect.left+14
        write(self.screen,title,(x,rect.top+18),16,GOLD,True)
        for i,line in enumerate(lines):
            write(self.screen,line,(x,rect.top+41+i*20),14,TEXT)
        write(self.screen,hint,(x,rect.bottom-17),fitted_size(hint,278,14,True),PALE if body.buried_by else MINT,True)

    def body_actions(self,r):
        body,p,s=self.body_view,self.chosen,self.screen
        x,y=r.left+25,r.top
        write(s,"Leiche von "+body.name,(x,y+34),22,TEXT,True)
        self.button((r.right-122,y+18,98,33),"Schließen","Zu")
        box(s,(x,y+67,500,83),CARD,11)
        s.blit(fallen_sprite(body.sprite,91,body.stocked),(x+9,y+72))
        write(s,body.reason,(x+112,y+83),fitted_size(body.reason,376,15,True),GOLD,True)
        write(s,body.last_job,(x+112,y+105),fitted_size(body.last_job,376,14),TEXT)
        shovel=best(p,"Schaufel")
        hint=("Die Bestattung dauert mit deiner Schaufel "+str(BURIAL_TIME[shovel])+" s."
              if shovel else "Für eine Bestattung fehlt noch eine Schaufel.")
        write(s,hint,(x+112,y+129),14,PALE)
        afloat=not (body.cave or body.forest) and water(*body.pos)
        if afloat:
            options=[("Begraben","Bergen und begraben")]
            instruction="Die Figur holt die Leiche aus dem Wasser und begräbt sie an Land."
            note=("Für die Bergung auf See brauchst du ein Boot." if terrain(*body.pos)=="Meer" else
                  "Am See oder Bach kann die Figur die Leiche ans Ufer bringen.")
        else:
            options=[("Tragen","Leiche tragen"),("Durchsuchen","Durchsuchen") if body.stocked else (None,"Keine Gegenstände"),
                     ("Begraben","Hier begraben") if self.world.grave_allowed(body) else (None,"Kein Platz für ein Grab")]
            if not body.cave:
                options.append(("Friedhof","Grabplatz wählen lassen"))
            instruction="Beim Tragen bestimmst du mit einem Rechtsklick das Ziel."
            note=("Unter Tage kannst du die Leiche in einem freien Gang ablegen." if body.cave else
                  "Die Figur kann auch selbst einen passenden Grabplatz suchen.")
        for i,(command,text) in enumerate(options):
            slot=pg.Rect(x+254*(i%2),y+168+46*(i//2),246,39)
            if command:
                self.button(slot,text,"Leiche "+command,i==0,15)
            else:
                box(s,slot,INK,7)
                write(s,text,slot.center,14,PALE,False,"center")
        write(s,instruction,(x,y+276),fitted_size(instruction,500,15),TEXT)
        write(s,note,(x,y+301),14,PALE)

    def carrying_controls(self):
        p=self.chosen
        width=441 if p.cave else 565
        x=self.map.bounds.centerx-width//2
        y=BAR+104 if p.cave else self.map.bounds.bottom-121
        box(self.screen,(x,y,width,46),INK,9)
        note=f"{p.name} trägt {p.carrying.name}"
        write(self.screen,note,(x+13,y+15),fitted_size(note,172,14,True),GOLD,True)
        write(self.screen,"Rechtsklick für das Ziel",(x+13,y+32),13,PALE)
        self.button((x+191,y+6,91,34),"Ablegen","Befehl Ablegen",size=14)
        if self.world.grave_allowed(p.carrying):
            self.button((x+288,y+6,134,34),"Hier begraben","Befehl Begraben",size=14)
        else:
            write(self.screen,"Grab hier blockiert",(x+355,y+23),13,GOLD,True,"center")
        if not p.cave:
            self.button((x+428,y+6,128,34),"Grabplatz suchen","Befehl Friedhof",size=13,color=MINT)

    def boat_controls(self,center,y):
        """Auch in der Übersicht lassen sich beide Sitzplätze getrennt auswählen."""
        s,b=self.screen,self.chosen.boat
        x=center-238
        panel=box(s,(x,y,476,57),INK,10)
        if b.large:
            schiffsmenue.leiste(self,b,x,y)
            self.buttons.append((panel,None))
            return
        boarding=self.world.boarding(b)
        icon(s,"boat",(x+30,y+19),27)
        write(s,f"{len(b.occupants)}/2",(x+30,y+42),14,GOLD,True,"center")
        for i,(p,role) in enumerate(((b.driver,"Am Steuer"),(b.passenger,"Fährt mit"))):
            slot=pg.Rect(x+57+143*i,y+6,137,45)
            if p is None:
                box(s,slot,CARD,7)
                if boarding:
                    q=boarding[0]
                    write(s,q.name,(slot.centerx,y+19),14,q.color,True,"center")
                    write(s,"Steigt ein",(slot.centerx,y+38),13,PALE,False,"center")
                else:
                    write(s,"Platz frei",slot.center,14,PALE,True,"center")
                continue
            self.button(slot,"","Sitz "+str(i),fill=CARD)
            if p is self.chosen:
                box(s,slot,p.color,7,2)
            s.blit(dressed(p,38),(slot.left+3,slot.top+3))
            write(s,p.name,(slot.left+43,slot.top+13),fitted_size(p.name,88,15,True),p.color,True)
            write(s,role,(slot.left+43,slot.top+32),13,TEXT)
        if boarding or b.pending:
            write(s,"Wartet auf",(x+406,y+19),14,PALE,True,"center")
            write(s,"die Abfahrt",(x+406,y+38),13,PALE,False,"center")
        elif b.at_shore:
            self.button((x+344,y+6,125,45),"Aussteigen","Befehl Aussteigen",True)
        else:
            write(s,"Aussteigen",(x+406,y+19),14,PALE,True,"center")
            write(s,"erst am Ufer",(x+406,y+38),13,PALE,False,"center")
        # Auch die freien Flächen der Sitzanzeige verdecken die Karte.
        self.buttons.append((panel,None))

    def zoom_controls(self):
        cam=self.map
        right,y=cam.bounds.right,self.screen.height-52
        self.button((right-158,y,35,35),"−","Minus",size=21,fill=INK,
                    color=PALE if cam.orbit and cam.zoom<=orbit.MIN_ZOOM else TEXT)
        z=cam.display_zoom
        amount=(f"{z:.1f}×" if not cam.orbit else f"{z*100:.0f} %" if z>=.1 else
                f"{z*100:.1f} %" if z>=.01 else f"{z*100:.2f} %")
        self.button((right-117,y,59,35),amount.replace(".",","),"Mitte",fill=INK)
        self.button((right-52,y,35,35),"+","Plus",size=20,fill=INK)

    def orbit_controls(self):
        s,cam=self.screen,self.map
        view=cam.globe
        right,y=cam.bounds.right,s.height-52
        self.zoom_controls()
        self.button((16,y,159,35),"Inseln markieren","Orte",cam.show_places,fill=INK)
        self.button((16,BAR+56,113,34),"Planeten","Planeten",view.menu,fill=INK)
        objects=orbit.ephemeris(orbit.sky_time(self.world.time))[0]
        if view.menu:
            panel=pg.Rect(16,BAR+96,165,8*34+14)
            box(s,panel,INK)
            for i,obj in enumerate(objects):
                row=self.button((23,panel.y+7+i*34,151,31),"","Blick "+obj.name,
                                obj.name==view.target,fill=CARD)
                pg.draw.circle(s,obj.farbe,(row.x+16,row.centery),5 if i==0 else 3)
                write(s,obj.name,(row.x+32,row.centery),14,INK if obj.name==view.target else TEXT,True)
            self.buttons.append((panel,None))
        if self.paused:
            badge(s,"Pausiert",max(right//2,420),BAR+33,GOLD,15)
        for area,obj in orbit.names(s,cam,font,[r for r,_ in self.buttons]):
            self.buttons.append((area,"Blick "+obj.name))
        hover=self.near_islands(self.mouse) and not any(r.collidepoint(self.mouse) for r,_ in self.buttons)
        orbit.location(s,cam,hover)
        if hover:
            label="Unsere Inseln · Klicken zum Zurückkehren"
        elif view.target:
            obj=next(o for o in objects if o.name==view.target)
            distance=f"{obj.distanz*149.59787:,.1f}".replace(","," ").replace(".",",")
            label=f"{obj.name} · {distance} Mio. km von der Erde"
        elif cam.display_zoom<orbit.FLAT_ZOOM:
            label="Erde · Ziehen oder Pfeiltasten"
        else:
            label=cam.ocean_label()
        badge(s,label,right//2,y+17,TEXT,fitted_size(label,right-382,14,True))

    def near_islands(self,point):
        center=orbit.island_point(self.map)
        return (center is not None and self.map.bounds.collidepoint(point) and
                math.dist(point,center)<max(18,1800*self.map.scale))

    def controls(self):
        s, cam = self.screen, self.map
        y, right = s.height-52, cam.bounds.right
        bag_index=None
        if cam.cave or cam.orbit:
            self.button((16,BAR+16,77,34),"Karte","Insel",fill=INK)
            self.button((99,BAR+16,78,34),"Mine","Höhlenblick",cam.cave,fill=INK)
        if cam.orbit:
            self.button((183,BAR+16,101,34),"Fjordland","Fjordland",color=GOLD,fill=INK)
            self.orbit_controls()
            return
        if cam.cave:
            for floor in self.world.mine.floors:
                name=f"Ebene {floor.depth+1}"
                self.button((16+82*floor.depth,BAR+56,77,32),name,name,cam.depth==floor.depth,
                            color=PALE if floor.depth and not floor.up else TEXT,fill=INK)
            center=max(right//2,416)
            box(s,(center-130,BAR+15,260,36),INK,9)
            self.buttons.append((pg.Rect(center-130,BAR+15,260,36),"Rucksack"))
            for i,(name,resource) in enumerate(MINE_ITEMS):
                x0=center-122+63*i
                area=pg.Rect(x0-4,BAR+17,63,32)
                if area.collidepoint(self.mouse):
                    box(s,area,"#34505a",6)
                    bag_index=i
                icon(s,name,(x0+13,BAR+32),30)
                write(s,str(carried(self.chosen)[resource]),(x0+31,BAR+32),14,TEXT,True)
            self.mine_bar()
        else:
            self.button((15,BAR+16,155,33),"Mutterinsel","Insel",not cam.open_sea,14,fill=INK)
            self.button((175,BAR+16,118,33),"Mine","Höhlenblick",fill=INK)
            self.button((15,BAR+54,108,33),"Fjordland","Fjordland",color=GOLD,fill=INK)
            self.button((128,BAR+54,80,33),"Werft","Werft",color=GOLD,fill=INK)
            self.button((213,BAR+54,80,33),"Schiff","Schiff",color=GOLD,fill=INK)
            self.island_info()
            self.weather_gauge()
            self.figure_controls()
            y-=16
            if self.chosen.summit:
                box(s,(right//2-242,y-51,484,40),INK,8)
                write(s,"Nicht über die Kante laufen · Lebensgefahr",(right//2-231,y-31),14,RED,True)
                self.button((right//2+78,y-48,160,34),"Hinunterklettern","Befehl Hinunterklettern",True)
            elif self.chosen.boat and not self.chosen.carrying:
                self.boat_controls(right//2,y-64)
            elif self.chosen.horse and not self.chosen.carrying:
                cx=right//2
                box(s,(cx-159,y-55,318,46),INK,9)
                icon(s,"horse",(cx-134,y-33),36)
                hp=f"{self.chosen.horse.hp:g}".replace(".",",")
                write(s,f"{hp} ♥  ·  {RIDE_SPEED:g} m/s",(cx-106,y-32),15,TEXT,True)
                self.button((cx+20,y-49,132,34),"Absteigen","Befehl Absteigen",True)
            elif self.chosen.forest and not self.chosen.carrying:
                for i,(label,cmd) in enumerate((("Angreifen","Angreifen"),("Saatgut suchen","Saatgut"),("Heimfahrt","Heimfahrt"))):
                    self.button((right//2-186+125*i,y-48,120,34),label,"Befehl "+cmd,i==2,14,fill=INK)
            if cam.show_risk:
                badge(s,"Ab 30 m · 80 % Gefahr",101,BAR+109,"#ffd2bd")
            if self.world.time<self.world.wreck_until:
                self.button((16,BAR+(128 if cam.show_risk else 92),161,32),
                            "Wrack zeigen","Riff zeigen",color=GOLD,fill=INK)
        if self.chosen.carrying and not self.chosen.boat and self.chosen.cave==cam.cave:
            self.carrying_controls()
        self.zoom_controls()
        y=s.height-52
        x = right-29
        write(s,"N",(x,BAR+21),15,TEXT,True,"center")
        pg.draw.polygon(s,TEXT,[(x,BAR+34),(x-10,BAR+61),(x,BAR+53)])
        pg.draw.polygon(s,PALE,[(x,BAR+34),(x+10,BAR+61),(x,BAR+53)])
        # Maßstab folgt der aktuellen Vergrößerung.
        dist = next(n for n in (250,100,50,25,10,5,2,1) if n*cam.scale<120)
        length = int(dist*cam.scale)
        pg.draw.lines(s,TEXT,False,[(20,y+18),(20,y+24),(20+length,y+24),(20+length,y+18)],2)
        write(s,str(dist)+" m",(20+length//2,y+7),14,TEXT,True,"center")
        body=None
        if bag_index is None and cam.bounds.collidepoint(self.mouse) and not any(r.collidepoint(self.mouse) for r,_ in self.buttons):
            body=cam.body_at(self.mouse) or cam.grave_at(self.mouse)
            where = cam.meters(self.mouse)
            if cam.cave:
                floor=self.world.mine.floors[cam.depth]
                place="Dunkelheit"
                if floor.lit(*where):
                    place="Stollen" if floor.walkable(*where) else ("Felswand" if floor.cells[hoehle._feld(*where)]==0 else "Wasser")
                    if floor.light[hoehle._feld(*where)]<64:
                        place+=" · schwaches Licht"
                ladder=cam.ladder_at(self.mouse)
                ore=cam.ore_at(self.mouse)
                if ladder:
                    body=None
                    place="Leiter · "+ladder[0]+" zu Ebene "+str(cam.depth+(2 if ladder[0]=="Hinab" else 0))
                    if ladder[1] in floor.torches:
                        place+=" · Fackel am Schacht"
                elif ore:
                    name=VEIN_NAMES[ore.kind] if ore.vein else ore.kind
                    seconds=self.world.mining_duration(self.chosen,"Fund",ore)
                    duration=f"{int(seconds//60)} min"+(" 30 s" if seconds%60 else "")
                    info=duration+" pro Stück" if best(self.chosen,"Spitzhacke") else "Spitzhacke nötig"
                    place=f"{name} · {ore.remaining} Stück · {info}"
            elif waldinsel.land(where[0]-OFFSET,where[1]):
                pt=(where[0]-OFFSET,where[1])
                place="Waldinsel"
                if waldinsel.mountainside(*pt):
                    place="Vulkan · ungefährlich"
                for spot,distance,desc in ((waldinsel.GEYSER,42,"Geysir · −1 Herz"),
                        (waldinsel.VILLAGE,132,f"Zeltlager · {self.world.seeds_left*50} Samen")):
                    if math.dist(pt,spot)<distance:
                        place=desc
            else:
                place=wildnis.describe(self.world,cam,self.mouse,where) or terrain(*where)
                for animal in self.world.animals:
                    if animal.alive and math.dist(animal.position(self.world.time),where)<max(6,11/cam.scale):
                        title={"Kuh":"Kalb","Schaf":"Lamm","Ente":"Küken","Pferd":"Fohlen"}[animal.species] if animal.young else animal.species
                        if animal.flying(self.world.time):
                            title+=" im Flug"
                        place=f"{title} · {animal.hp:g} ♥".replace(".",",")
                if place=="Meer" and not cam.open_sea and where[0]>1250 and offshore(*where)>=30:
                    place="Meer · Haie · nur mit Boot"
                horse=cam.horse_at(self.mouse)
                if horse:
                    title="Fohlen" if horse.young else "Pferd"
                    place=f"{title} · {horse.hp:g} ♥".replace(".",",")
                    if not horse.young:
                        place+=" · Rechtsklick zum Aufsteigen" if horse.saddled or carried(self.chosen)["Sattel"] else " · Sattel aus 3 Leder nötig"
                wolf=cam.wolf_at(self.mouse)
                if wolf:
                    place=f"{wolf.label} · {wolf.hp:g} ♥ · Rechtsklick zum Angreifen".replace(".",",")
            if not body and not (cam.cave and (ladder or ore)) and not (not cam.cave and (cam.horse_at(self.mouse) or cam.wolf_at(self.mouse))):
                place=inv.ground_hint(cam,self.mouse) or place
            if not cam.cave:
                house=cam.house_at(self.mouse)
                ledge=cam.ledge_at(self.mouse)
                if house:
                    place=f"Haus von {house.owner} · Linksklick zum Hineinschauen"
                    body=None
                elif ledge:
                    place=ledge.name+(" · Kante beachten · Absturzgefahr" if self.chosen.summit else " · Rechtsklick zum Hochklettern")
            guard=cam.guard_at(self.mouse)
            if guard:
                place=f"Barbar · {guard.job} · {guard.weapon} · {guard.hp:g} ♥ · {guard.bag['Holz']} Holz".replace(".",",")
            danger = place=="Meer" and offshore(*where)>=30
            if self.world.wreck_until>self.world.time and wreck_at(cam,self.mouse):
                danger=False
                place=("Wrack · Rechtsklick mit Boot zum Bergen" if self.world.salvage_available
                       else "Wrack · Ladung geborgen")
            elif not cam.cave and on_reef(where):
                danger=True
                place=("Felsen · Zusammenstoß kostet 1 Herz" if collision(where,where)
                       else "Klippenriff · Zwischen den Felsen bleiben · Haigefahr")
            elif place=="Meer" and cam.open_sea:
                place=cam.ocean_label()
                danger=False
            elif place == "Meer":
                meters = int(offshore(*where))
                place = f"Meer · {meters} m vom Ufer · " + ("Haigefahr" if danger else "Salzwasser")
            elif place in ("Bach","Quelle"):
                place += " · Trinkwasser"
            boat=cam.boat_at(self.mouse)
            if boat and not body:
                danger=False
                place=boat_hint(boat,self.chosen,self.world)
            if not body:
                special=self.chosen.summit or self.chosen.boat or self.chosen.horse or self.chosen.forest or self.chosen.carrying
                hint_y=y+17 if cam.cave else y-(101 if special else 32)
                badge(s,place,right//2,hint_y,"#ffd2bd" if danger else TEXT,fitted_size(place,right-100,14,True))
        if self.paused and cam.cave:
            badge(s,"Pausiert",right//2,BAR+68,GOLD,15)
        if self.world.fires and not cam.cave:
            badge(s,"Waldbrand",right-76,BAR+93,RED,15)
        if bag_index is not None:
            self.bag_hint(center,bag_index)
        elif body:
            self.body_hint(body)

    def profile(self,x,y):
        s,p,w=self.screen,self.chosen,self.world
        traits=p.personality
        box(s,(x,y,678,106),CARD,11)
        s.blit(dressed(p,80),(x+14,y+14))
        write(s,traits.title,(x+108,y+28),22,p.color,True)
        for i,line in enumerate(wrap_text(traits.description,545,15)):
            write(s,line,(x+108,y+58+21*i),15,TEXT)
        y+=135
        for i,(label,score) in enumerate((("Mut",traits.courage),("Vorsicht",traits.caution),
                                         ("Neugier",traits.curiosity),("Teamgeist",traits.teamwork))):
            top=y+39*i
            write(s,label,(x+8,top),16,TEXT,True)
            box(s,(x+140,top-5,455,10),INK,5)
            if score:
                box(s,(x+140,top-5,round(455*score/100),10),p.color,5)
            write(s,str(score),(x+661,top),16,p.color,True,"midright")
        y+=157
        s.fill(LINE,(x,y,678,1))
        write(s,"Letzter Beitrag im Inselrat",(x,y+30),16,GOLD,True)
        self.button((x+539,y+13,138,33),"Zum Inselrat","Inselrat",color=GOLD)
        message=next((msg for msg in w.council_messages if msg[1]==p.name),None)
        if message:
            stamp,_,_,line=message
            year,day,*_=calendar(int(stamp//DAY))
            write(s,f"Jahr {year} · Tag {day} · {describe_time(stamp)}",(x+230,y+31),13,PALE)
            for i,part in enumerate(wrap_text("„"+line+"“",660,15)):
                write(s,part,(x+4,y+69+20*i),15,TEXT)
        else:
            write(s,f"{p.name} hat sich noch nicht zu Wort gemeldet.",(x,y+68),15,PALE)

    def workshop(self,r):
        s,p,w=self.screen,self.chosen,self.world
        x,y=r.left+25,r.top+74
        for i,k in enumerate(TABS):
            self.button((x+114*i,y-15,108,34),k,k,self.dialog==k,14)
        if self.dialog=="Charakter":
            self.profile(x,y+40)
            return
        y+=57
        stock=inventory(w,p)
        if self.dialog=="Dorf & Feld":
            stock=w.farm_stock(p)
            for i,k in enumerate(("Schilf","Blumen","Ziegel","Weizensamen","Weizen","Mehl","Wasser","Mais","Maissamen","Kessel")):
                cx=x+68*i+33
                label="Weizensaat" if k=="Weizensamen" else k
                write(s,str(stock[k]),(cx,y-8),16,GOLD,True,"center")
                write(s,label,(cx,y+11),fitted_size(label,66,12,True),PALE,True,"center")
            icons=("reeds","flowers","kiln","brick","thatch","house","igloo","well","tower","mill",
                   "seed","wheat","mill","well","bread","corn","corn","seed","kettle","kettle")
            for i,(key,hint) in enumerate(HINTS.items()):
                col=x+344*(i//10)
                top=y+28+(i%10)*40
                self.button((col,top,333,38),"","Befehl "+key,fill=CARD)
                icon(s,icons[i],(col+22,top+19),32)
                title={"Turm":"Aussichtsturm","Brot":"Brot backen","Ziegel":"Ziegel brennen","Säen":"Weizen säen"}.get(key,key)
                write(s,title,(col+44,top+10),14,TEXT,True)
                write(s,hint,(col+44,top+27),fitted_size(hint,282,13),PALE)
            corn=sum(f.crop=="Mais" for f in w.fields)
            write(s,f"{len(w.fields)-corn} m² Weizen · {corn} m² Mais · {sum(f.ripe<=w.time for f in w.fields)} m² erntereif",(x+3,y+443),14,GOLD,True)
            self.button((x+473,y+429,201,30),"Kuh im Gehege melken","Befehl Melken",size=13)
            return
        for i,k in enumerate(RAW):
            cx=x+i*76
            icon(s,("log","rock","wool","thread","plank","coal","iron","gold","leather")[i],(cx+22,y-8),29)
            write(s,str(stock[k]),(cx+41,y-8),14,GOLD,True)
            write(s,k,(cx+36,y+14),12,PALE,True,"center")
        y+=32
        if self.dialog=="Schmiede":
            forge_ready=w.forge is not None
            write(s,"Schmiede gebaut" if forge_ready else "Noch keine Schmiede",(x,y+11),16,
                  MINT if forge_ready else GOLD,True)
            write(s,"Picke aus Eisen · 4 min je Stein · 50 Einsätze",(x+675,y+11),14,PALE,False,"midright")
            for i,(name,recipe) in enumerate(SMITH.items()):
                col=x+344*(i//5)
                top=y+27+(i%5)*51
                enough=not recipe.missing(stock) and (forge_ready==(name!="Schmiede"))
                self.button((col,top,333,48),"","Baue "+name,fill=CARD)
                icon(s,recipe.icon,(col+26,top+24),42)
                title=name
                if name in IRON and carried(p)[name]:
                    title+=f" · {remaining(p,name)}/{DURABILITY[name]}"
                write(s,title,(col+57,top+16),15,MINT if enough else TEXT,True)
                write(s,recipe.label,(col+57,top+34),13,PALE)
            y+=298
            write(s,"Haltbarkeit",(x,y),16,MINT,True)
            tools=[name for name in DURABILITY if carried(p)[name]]
            if not tools:
                write(s,"Noch keine Werkzeuge im Gepäck.",(x,y+32),14,PALE)
            for i,name in enumerate(tools):
                cx,cy=x+226*(i%3),y+21+18*(i//3)
                icon(s,RECIPES[name].icon,(cx+12,cy),20)
                write(s,name,(cx+29,cy),13,TEXT,True)
                write(s,f"{remaining(p,name)}/{DURABILITY[name]}",(cx+204,cy),13,GOLD,True,"midright")
            return
        if self.dialog=="Werkstatt":
            for i,(name,recipe) in enumerate((k,v) for k,v in RECIPES.items() if k not in SMITH):
                col=x+344*(i//9)
                top=y+(i%9)*39
                self.button((col,top,333,38),"","Baue "+name,fill=CARD)
                icon(s,recipe.icon,(col+24,top+19),35)
                cost=recipe.label
                enough=not recipe.missing(stock)
                label="Feuerstelle" if name=="Feuer" else name
                if name=="Zaun":
                    label+=f" · {p.fence_m} m"
                    enough=stock["Holz"]>=2*p.fence_m
                    cost=f"{2*p.fence_m} Holz · {5*p.fence_m} s"
                if name=="Boot":
                    label="Boot für zwei bauen"
                    cost+=" · Am freien Steg"
                elif carried(p)[name] and name not in RAW:
                    label+=f" · {carried(p)[name]} dabei"
                write(s,label,(col+51,top+10),14,MINT if enough else TEXT,True)
                write(s,cost,(col+51,top+27),13,PALE)
            yy=y+351
            write(s,"Zaunlänge",(x,yy+18),14,PALE,True)
            for i,n in enumerate((1,4,8,12)):
                self.button((x+87+61*i,yy+3,55,31),f"{n} m","Länge "+str(n),n==p.fence_m,13)
            self.button((x+345,yy+3,332,31),f"Fackel aufstellen · {stock['Fackel']} verfügbar","Befehl Aufstellen",size=14)
            self.button((x,yy+39,230,30),"Freies Gehege zeichnen","Gehege planen",size=14)
            write(s,"Zwei Ecken wählen · 2 Holz pro Meter",(x+245,yy+54),14,PALE)
        elif self.dialog=="Aufträge":
            entries=[
                ("Trinken","Wasser vom Ufer"),("Essen","1 Barren essen"),("Lager","Beute zum Lager"),
                ("Holz","Baum fällen"),("Stein","Stein abbauen"),("Wolle","Schaf scheren"),
                ("Kuh","Kuh jagen"),("Schaf","Schaf jagen"),("Angeln","Am Meer angeln"),
                ("Verlassen" if p.cave else "Höhle","Mine verlassen" if p.cave else "Mine betreten"),
                ("Wohnen","Ins Haus gehen"),("Tür","Tür auf / zu"),
                ("Aussteigen","Aussteigen") if p.boat else ("Einsteigen","Ins Boot steigen"),
                ("Feuer an","Feuer löschen" if w.fire else "Feuer entzünden"),("Auto","Selbst entscheiden")]
            entries.extend([("Beeren","Beeren sammeln"),("Pflanzen",f"Baum pflanzen · {stock['Samen']} Samen"),("Waldinsel","Zur Waldinsel"),("Ente","Ente jagen"),("Blumen","Blumen pflücken"),("Schilf","Schilf schneiden")])
            if p.forest:
                entries=[("Holz","Einen Baum fällen"),("Pflanzen",f"Pflanzen · {stock['Samen']} Samen"),
                         ("Heimfahrt","Zur Hauptinsel"),("Angreifen","Barbar angreifen"),("Saatgut","Saatgut suchen"),("Auto","Selbst entscheiden"),
                         ("Aussteigen","Aussteigen") if p.boat else ("Einsteigen","Ins Boot steigen")]
            if not p.forest and not p.cave:
                entries.extend([("Pferd","Pferd jagen"),("Absteigen","Absteigen") if p.horse else
                                ("Aufsteigen","Pferd reiten"),("Sattel","Sattel aus 3 Leder")])
            if p.cave:
                entries=[("Kohle","1 Kohle abbauen"),("Eisen","1 Eisen abbauen"),("Gold","1 Gold abbauen"),
                         ("Stein","1 Stein abbauen"),("Wand","Wand öffnen"),("Schacht","Tiefer graben"),
                         ("Fackel","Fackel bauen"),("Aufstellen","Fackel aufstellen"),("Auto","Selbst entscheiden"),
                         ("Hinab","Leiter hinab"),("Hinauf","Leiter hinauf"),("Verlassen","Mine verlassen")]
            entries.append(("Schlafen","Schlafen"))
            entries.append(("Ausziehen","Mantel ausziehen") if p.warm else ("Anziehen","Mantel anziehen"))
            if not p.cave:
                entries.append(("Hinunterklettern","Hinunterklettern") if p.summit else
                               ("Hochklettern","Klippe erklimmen" if p.forest else "Auf den Seefelsen"))
            spacing=35 if len(entries)>24 else 40
            for i,(action,label) in enumerate(entries):
                self.button((x+(i%3)*229,y+(i//3)*spacing,219,spacing-4),label,"Befehl "+action,action=="Auto" and not p.manual,15)
            if p.forest:
                for i,text in enumerate(["Im Zeltlager findest du Weizensamen. Eine Suche bringt 50 Samen für 1 m².",
                                         "Barbaren haben zwei Herzen. Jeder Treffer mit Axt oder Schwert kostet ein Herz.",
                                         "Steinschwert −0,5 · Eisenschwert −1,5 · Eisenpanzer schützt vor sechs Treffern.",
                                         "Der Vulkan ist ungefährlich. Der heiße Geysir kostet beim Betreten ein Herz.",
                                         "Zwei Plätze pro Boot. Rechtsklick auf ein Boot am Ufer zum Einsteigen."]):
                    write(s,text,(x,y+183+36*i),15,PALE)
                return
            if p.cave:
                y+=238
                for text in ["Öffne Wände, um Erzadern zu entdecken. Die Zahl zeigt den Restvorrat.",
                             "Ein Rechtsklick auf das Erz oder seine Beschriftung baut genau ein Stück ab.",
                             "Pro Stück mit Steinpicke · Kohle 2 min · Eisen 3 min · Gold 5 min.",
                             "Die Eisenpicke halbiert die Erzzeiten. Ein Stein braucht 6 bzw. 4 Minuten.",
                             "Jeder Schacht bekommt unten an der Leiter eine Fackel. Nur helle Kanten sind abbaubar."]:
                    write(s,text,(x,y),15,PALE)
                    y+=32
                return
            y+=325
            write(s,"Fleisch verarbeiten",(x,y+17),16,TEXT,True)
            self.button((x+205,y,146,34),"Braten","Braten",not p.raw)
            self.button((x+359,y,155,34),"Roh  −1 Herz","Roh",p.raw)
            self.button((x+522,y,155,34),"Wolf jagen","Befehl Wolf",color=GOLD)
            write(s,"Kühe und Pferde geben Leder. Mit Sattel per Rechtsklick auf ein erwachsenes Pferd steigen.",(x,y+61),14,PALE)
            write(s,"Rechtsklick auf ein Boot am Ufer. Wer zuerst einsteigt, steuert. Eine zweite Figur kann mitfahren.",(x,y+85),14,PALE)
        else:
            feelings=[f"Arbeitstempo {p.work_rate:.0%}"]
            if p.missed_nights:
                feelings.append(f"{p.missed_nights} Nacht ohne Schlaf" if p.missed_nights==1 else f"{p.missed_nights} Nächte ohne Schlaf")
            if p.warm:
                feelings.append("Warm angezogen")
            if p.exposure:
                feelings.append("Überhitzt" if p.warm else "Friert")
            if not p.needs.water:
                feelings.append("Durst")
            if p.needs.eaten<p.needs.required:
                feelings.append("Hunger")
            if p.urge>=1:
                feelings.append("Familienwunsch")
            def row(head,detail):
                nonlocal y
                write(s,head,(x,y+12),16,MINT,True)
                y+=34
                for line in wrap_text(detail,670):
                    write(s,line,(x,y),14,TEXT)
                    y+=19
                y+=3
            self.button((x+467,y-4,210,32),f"Todesfälle · {len(p.mind.deaths)}","Todesfälle",color=GOLD)
            row("Empfindungen"," · ".join(feelings))
            row("Erfahrungen"," · ".join(sorted(p.mind.learned-set(RECIPES))) or "Noch keine Erfahrungen gesammelt.")
            row("Entdeckte Rezepte"," · ".join(sorted(p.mind.recipes)) or "Noch keine Rezepte ausprobiert.")
            row("Ausrüstung"," · ".join(f"{n} {k}" for k,n in carried(p).items() if n and k not in RAW and k!="Boot") or "Keine Ausrüstung")
            origin="Nach einem Schiffbruch angekommen" if p.arrived else "Erste Generation"
            row("Familie",("Eltern sind "+" und ".join(p.parents) if p.parents else origin)+
                (" · Kind" if w.time-p.born<ADULT else " · Erwachsen"))

    def deceased(self,r):
        """Nur die Zuschaueransicht. Ein Blick hier ist kein Fund im Spiel."""
        w,s=self.world,self.screen
        x,y=r.left+25,r.top
        records=sorted(w.bodies+w.graves,
                       key=lambda b:b.died_at if b.died_at is not None else -1,reverse=True)
        write(s,"Nur für dich sichtbar. Die Bewohner erfahren von Todesfällen durch Funde oder im Chat.",
              (x,y+74),15,PALE)
        if not records:
            s.blit(grave_sprite("fox",76,False),(r.centerx-38,r.centery-64))
            write(s,"Bisher ist niemand gestorben.",(r.centerx,r.centery+41),18,TEXT,True,"center")
            return
        pages=(len(records)+5)//6
        self.dead_page=max(0,min(self.dead_page,pages-1))
        for offset,label in ((12,"Name und Ort"),(200,"Todesursache und letzte Tätigkeit"),(526,"Zeit und Fundstatus")):
            write(s,label,(x+offset,y+106),14,PALE,True)
        start=self.dead_page*6
        for i,body in enumerate(records[start:start+6]):
            top=y+122+i*69
            box(s,(x,top,680,64),CARD,9)
            icon(s,body.sprite+"0",(x+25,top+31),37)
            write(s,body.name,(x+49,top+20),fitted_size(body.name,136,16,True),TEXT,True)
            write(s,body.location,(x+49,top+43),fitted_size(body.location,141,13),PALE)
            write(s,body.reason,(x+200,top+20),fitted_size(body.reason,316,16,True),GOLD,True)
            write(s,body.last_job,(x+200,top+43),fitted_size(body.last_job,316,14),TEXT)
            if body.died_at is not None:
                year,day,*_=calendar(int(body.died_at//DAY))
                write(s,f"Jahr {year} · Tag {day}",(x+526,top+13),13,TEXT,True)
                write(s,describe_time(body.died_at)+" Uhr",(x+526,top+31),13,PALE)
            else:
                write(s,"Unbekannt",(x+526,top+21),14,PALE)
            if body.buried_by:
                status,person,color="Begraben",body.buried_by,MINT
            elif body.found_by or body.reported_by:
                status,person,color="Gefunden",body.found_by or body.reported_by,GOLD
            else:
                status,person,color="Nicht gefunden","",PALE
            label=write(s,status,(x+526,top+50),13,color,True)
            if person:
                write(s,"von "+person,(label.right+4,top+50),fitted_size("von "+person,x+672-label.right,13),PALE)
        write(s,f"Seite {self.dead_page+1} von {pages}  ·  Neueste zuerst",(x,y+563),14,PALE)
        if self.dead_page:
            self.button((x+460,y+546,104,34),"‹ Neuer","Tote neuer")
        if self.dead_page+1<pages:
            self.button((x+574,y+546,104,34),"Älter ›","Tote älter")

    def memories(self,r):
        p,s=self.chosen,self.screen
        records=list(reversed(p.mind.deaths.items()))
        pages=max(1,(len(records)+5)//6)
        self.memory_page=min(max(0,self.memory_page),pages-1)
        x,y=r.left+25,r.top
        self.button((x,y+65,146,34),"‹  Zum Wissen","Wissen")
        write(s,"Selbst gefunden oder im Inselchat erfahren",(x+165,y+81),15,PALE)
        if not records:
            s.blit(dressed(p,88),(r.centerx-44,r.centery-76))
            write(s,f"{p.name} weiß bisher von keinem Todesfall.",(r.centerx,r.centery+39),18,TEXT,True,"center")
            return
        start=self.memory_page*6
        for i,(body,(source,stamp,location)) in enumerate(records[start:start+6]):
            top=y+118+i*69
            box(s,(x,top,679,63),CARD,9)
            icon(s,body.sprite+"0",(x+33,top+31),44)
            own=source==p.name
            year,day,*_=calendar(int(stamp//DAY))
            write(s,body.name,(x+68,top+19),16,TEXT,True)
            write(s,"Fundort · "+location,(x+68,top+43),14,PALE)
            detail="Selbst gefunden" if own else f"Im Chat von {source} erfahren"
            write(s,detail,(x+662,top+19),15,MINT if own else GOLD,True,"midright")
            write(s,f"Jahr {year} · Tag {day} · {describe_time(stamp)}",(x+662,top+43),14,PALE,False,"midright")
        write(s,f"Seite {self.memory_page+1} von {pages}",(x,y+563),14,PALE)
        if self.memory_page:
            self.button((x+460,y+546,104,34),"‹ Neuer","Funde neuer")
        if self.memory_page+1<pages:
            self.button((x+574,y+546,104,34),"Älter ›","Funde älter")

    def chat_messages(self):
        if self.search_only:
            return self.world.search_messages
        return self.world.council_messages if self.council_only else self.world.messages

    def scroll_chat(self,delta):
        messages=self.chat_messages()
        self.chat_offset=max(0,min(self.chat_offset+delta,len(messages)-CHAT_ROWS))
        self.chat_anchor=messages[self.chat_offset] if self.chat_offset else None

    def chat_view(self,r):
        s,w=self.screen,self.world
        x,y=r.left+25,r.top
        self.button((r.right-230,y+19,94,34),"Weiter" if self.paused else "Pause","Pause",self.paused)
        self.button((x,y+64,98,33),"Alle","Chat",not self.council_only and not self.search_only)
        tab=self.button((x+106,y+64,126,33),"Inselrat","Inselrat",self.council_only,color=GOLD)
        self.button((x+240,y+64,112,33),"Suche","Suche",self.search_only,color=WATER)
        write(s,"Neueste zuerst · Mit dem Mausrad blättern",(r.right-27,y+81),14,PALE,False,"midright")
        status=w.council_status
        if w.ki and w.ki.rat.aktuell:
            status=w.ki.rat.status if w.ki.beraet else w.ki.status
        elif w.ki and w.ki.rat.status and w.council.stage in ("unbekannt","Frieden","Umgehen","abwarten"):
            status=w.ki.rat.status
        if self.search_only:
            status="Vermisst · "+", ".join(w.searches) if w.searches else "Keine laufende Suche"
        write(s,status,(x,y+119),fitted_size(status,670,15,True),GOLD,True)
        messages=list(self.chat_messages())
        # Beim Nachlesen den obersten Eintrag halten, auch wenn im Zeitraffer neue eintreffen.
        if self.chat_anchor is not None:
            try:
                self.chat_offset=messages.index(self.chat_anchor)
            except ValueError:
                self.scroll_chat(len(messages))
        if w.council_messages:
            if self.council_only and self.chat_offset==0:
                self.council_seen=w.council_messages[0]
            elif w.council_messages[0] is not self.council_seen:
                pg.draw.circle(s,GOLD,(tab.right-11,tab.top+8),4)
        start=self.chat_offset
        end=min(start+CHAT_ROWS,len(messages))
        if not messages:
            icon(s,"tent",(r.centerx,r.centery-23),82)
            if self.search_only:
                write(s,"Bisher wurde niemand vermisst.",(r.centerx,r.centery+41),18,TEXT,True,"center")
                write(s,"Nach drei Tagen ohne Sichtung beginnen die Bewohner zu suchen.",(r.centerx,r.centery+71),15,PALE,False,"center")
                return
            write(s,"Der Inselrat hat noch nicht getagt.",(r.centerx,r.centery+41),18,TEXT,True,"center")
            write(s,"Hier beraten die Bewohner über Bauplätze, das Zeltlager und Fjordland.",(r.centerx,r.centery+71),15,PALE,False,"center")
            return
        for i,(stamp,name,color,text) in enumerate(messages[start:end]):
            top=y+143+i*57
            yr,day,*_=calendar(int(stamp//DAY))
            box(s,(x,top,679,52),CARD,7)
            box(s,(x,top+7,4,38),color,2)
            write(s,name,(x+14,top+15),15,color,True)
            when=f"J{yr} · Tag {day} · {describe_time(stamp)}"
            write(s,when,(x+14,top+36),fitted_size(when,120,12),PALE)
            s.fill(LINE,(x+143,top+9,1,34))
            size=15
            lines=wrap_text(text,503,size)
            while len(lines)>2 and size>11:
                size-=1
                lines=wrap_text(text,503,size)
            step=20 if len(lines)<=2 else 14
            for j,line in enumerate(lines):
                write(s,line,(x+158,top+26+step*j-step*(len(lines)-1)//2),size,TEXT)
        write(s,f"{start+1}–{end} von {len(messages)} Beiträgen",(x,y+565),14,PALE)
        if start:
            self.button((x+342,y+549,117,32),"Zu den neuen","Neueste",size=13)
            self.button((x+467,y+549,102,32),"‹  Neuer","Neuer")
        if end<len(messages):
            self.button((x+577,y+549,102,32),"Älter  ›","Älter")

    def harvest_view(self,r):
        w,s=self.world,self.screen
        x,y=r.left+25,r.top
        self.button((r.right-355,y+19,115,34),"Dorfleben","Dorfleben")
        self.button((r.right-230,y+19,94,34),"Weiter" if self.paused else "Pause","Pause",self.paused)
        n=sum(p.needs.alive for p in w.people)
        need=3*n
        days=versorgung.target_days(w)
        current=w.chest.food
        box(s,(x,y+69,680,165),CARD,11)
        icon(s,"chest",(x+48,y+116),64)
        write(s,"Essen im Dorf",(x+97,y+94),18,MINT,True)
        mouths="1 Person" if n==1 else f"{n} Personen"
        write(s,f"{current:g} Barren für {mouths}  ·  {need} Barren pro Tag".replace(".",","),(x+97,y+122),16,TEXT)
        stock=f"{current/need:.1f} Tage".replace(".",",") if need else "Niemand im Dorf"
        write(s,f"{stock}  ·  Ziel im {w.date[3]}  ·  {days} Tage",(x+97,y+149),15,GOLD,True)
        box(s,(x+19,y+175,642,9),INK,4)
        width=round(642*min(1,current/max(1,need*days)))
        if width:
            box(s,(x+19,y+175,width,9),MINT,4)
        write(s,f"Zum Winterbeginn sind {versorgung.WINTER_DAYS} Tage das Ziel. Proviant der Werft zählt extra.",(x+19,y+207),14,PALE)
        box(s,(x,y+245,680,160),CARD,11)
        icon(s,"wheat",(x+48,y+293),62)
        self.button((x+520,y+255,143,32),"Dorf & Feld","Dorf & Feld",color=GOLD)
        write(s,"Felder und Ernte",(x+97,y+272),18,MINT,True)
        for i,k in enumerate(("Weizen","Mais")):
            crops=[f for f in w.fields if f.crop==k]
            row=y+307+29*i
            write(s,k,(x+97,row),15,TEXT,True)
            write(s,f"{len(crops)} m² angebaut",(x+204,row),15,TEXT)
            write(s,f"{sum(f.ripe<=w.time for f in crops)} m² reif",(x+359,row),15,TEXT)
            write(s,f"{w.grain[k+'samen']} Samen im Lager",(x+470,row),14,PALE)
        write(s,"Aussaat bis Herbst  ·  Ernte ab Tag 160 im Folgejahr",(x+97,y+375),14,PALE)
        box(s,(x,y+416,680,157),CARD,11)
        icon(s,"cow0",(x+48,y+471),70)
        write(s,"Erträge seit Spielbeginn",(x+97,y+445),18,MINT,True)
        for i,(k,name) in enumerate((("Milch","Milch"),("Brot","Brot"),("Mais kochen","Gekochter Mais"))):
            col=x+97+185*i
            write(s,name,(col,y+480),15,PALE)
            write(s,f"{w.farm_yield[k]} Barren",(col,y+506),17,TEXT,True)
        write(s,"Eine erwachsene Kuh im geschlossenen Gehege gibt einmal täglich 3 Barren Milch.",(x+19,y+547),14,PALE)

    def village_view(self,r):
        w,s=self.world,self.screen
        x,y=r.left+25,r.top
        self.button((r.right-456,y+19,217,34),
                    "Pause bei Schiffbruch · "+("An" if self.pause_on_wreck else "Aus"),
                    "Wrackpause",self.pause_on_wreck)
        self.button((r.right-230,y+19,94,34),"Weiter" if self.paused else "Pause","Pause",self.paused)
        self.button((x+137,y+19,105,34),"Vorräte","Vorräte",size=14,color=GOLD)
        people=[p for p in w.people if p.needs.alive]
        adults=sum(w.time-p.born>=ADULT for p in people)
        capacity=len(w.homes)
        occupied=sum(bool(h.resident) for h in w.homes)
        needed=6*(len(people)+1)
        box(s,(x,y+69,680,159),CARD,11)
        icon(s,"house",(x+48,y+116),71)
        write(s,"Familie und Nachwuchs",(x+97,y+94),18,MINT,True)
        if w.hausvorrat:
            parts=w.hausvorrat
            text=f"Hausbau  ·  {parts['Holz']} Holz  ·  {parts['Stein']} Stein  ·  {parts['Schilf']} Schilf"
            write(s,text,(x+362,y+94),14,PALE)
        write(s,f"{adults} erwachsen  ·  {len(people)-adults} Kinder  ·  {occupied} von {capacity} Wohnplätzen belegt"
              if capacity else f"{len(people)} Bewohner  ·  Noch kein bezugsfertiges Haus",(x+97,y+122),15,TEXT)
        stock=f"Vorrat für zwei Tage mit Kind  ·  {w.chest.food:g} / {needed} Barren".replace(".",",")
        write(s,stock,(x+97,y+146),14,GOLD if w.chest.food<needed else MINT,True)
        s.fill(LINE,(x+18,y+165,644,1))
        for i,line in enumerate(wrap_text(w.family_status(),642,15)):
            write(s,line,(x+19,y+184+20*i),15,TEXT)

        box(s,(x,y+239,680,132),CARD,11)
        icon(s,"sheep0",(x+48,y+297),70)
        sheltered=sum(a.alive and a.species=="Schaf" and bool(a.pen and a.pen.closed) for a in w.animals)
        write(s,"Schutz der Herde",(x+97,y+264),18,MINT,True)
        pack="1 Wolf im Rudel" if w.pack_size==1 else f"{w.pack_size} Wölfe im Rudel"
        if w.wolves and w.time<w.fed_until:
            pack+=" · satt bis zum Morgen"
        elif any(hasattr(wolf.prey,"species") for wolf in w.wolves):
            pack+=" · auf der Jagd"
        elif any(wolf.scent for wolf in w.wolves):
            pack+=" · auf der Fährte"
        cattle=sum(a.alive and a.species=="Kuh" and bool(a.pen and a.pen.closed) for a in w.animals)
        write(s,f"Im Gehege · {sheltered}/{w.count('Schaf')} Schafe und {cattle}/{w.count('Kuh')} Kühe",
              (x+97,y+292),15,TEXT)
        write(s,pack+"  ·  Geschlossene Tore halten Wölfe ab.",(x+97,y+319),14,PALE)
        saddles=sum(a.saddled for a in w.animals if a.species=="Pferd" and a.alive)
        write(s,f"{saddles} von {w.count('Pferd')} Pferden gesattelt  ·  Reiten spart auf langen Wegen Zeit.",(x+97,y+342),14,PALE)
        self.button((x+539,y+249,125,32),"Zaun bauen","Werkstatt",color=GOLD)

        box(s,(x,y+382,680,192),CARD,11)
        s.blit(reef_icon(82,w.wreck_until>w.time),(x+7,y+396))
        write(s,"Klippenriff im Südwesten",(x+97,y+409),18,MINT,True)
        self.button((x+539,y+393,125,32),"Riff zeigen","Riff zeigen",color=WATER)
        note="Bei Gewitter kann ein Schiff an den Felsen zerschellen."
        if w.salvage_available:
            sailor=w.salvager()
            if sailor:
                note=f"{sailor.name} · {sailor.status}"
                self.button((x+390,y+393,140,32),"Fahrt ansehen","Fahrt ansehen",color=GOLD)
            else:
                note="Plane Zeit für die Fahrt entlang der Küste ein."
                self.button((x+390,y+393,140,32),"Zum Wrack","Befehl Wrack",color=GOLD)
            note+=f"   ·   Noch {math.ceil((w.wreck_until-w.time)/60)} min"
        elif w.wreck and w.wreck.recovered_by:
            note=f"{w.wreck.recovered_by} hat {w.wreck.find} geborgen."
            if w.salvager():
                self.button((x+390,y+393,140,32),"Fahrt ansehen","Fahrt ansehen",color=GOLD)
        write(s,note,(x+97,y+438),fitted_size(note,565,15),TEXT)
        write(s,"Ein Zusammenstoß mit einem Felsen kostet ein Herz.",(x+97,y+461),14,PALE)
        s.fill(LINE,(x+18,y+485,644,1))
        if w.drifter:
            write(s,f"{w.drifter.name} treibt gerade auf den Strand zu!",(x+19,y+524),16,GOLD,True)
        elif w.ship_log:
            stamp,name,cargo,lessons=w.ship_log[0]
            year,day,*_=calendar(int(stamp//DAY))
            line=f"Jahr {year} · Tag {day}   {name} rettete {cargo}"
            write(s,line,(x+19,y+511),fitted_size(line,642,15,True),GOLD,True)
            write(s,"Geteiltes Wissen  ·  "+"  ·  ".join(lessons),(x+19,y+541),15,TEXT)
        else:
            write(s,"Bisher ist niemand am Strand angekommen.",(x+19,y+524),15,PALE)

    def popup(self):
        s = self.screen
        self.buttons.clear()
        shade = pg.Surface(s.size,pg.SRCALPHA)
        shade.fill((5,17,26,174))
        s.blit(shade,(0,0))
        if self.dialog=="Leiche":
            panel=pg.Rect(0,0,550,329)
            panel.center=s.get_rect().center
            box(s,panel,PANEL,14)
            box(s,panel,LINE,14,2)
            self.body_actions(panel)
            return
        ask = self.dialog=="Neu"
        r = pg.Rect(0,0,500 if ask else 730,196 if ask else 598)
        r.center = s.get_rect().center
        box(s,r,PANEL,16)
        box(s,r,LINE,16,2)
        x,y = r.left+30,r.top+35
        title = {"Neu":"Neu anfangen?", "KI":"Ministral · Inselwelt", "Fjordland":"Fjordland  ·  Atlas","Werft":"Werft  ·  Fjordland","Schiff":"Großschiff",
                 "Hilfe":"So funktioniert die Insel", "Chronik":"Inselchronik","Chat":"Inselchat"}.get(self.dialog,self.chosen.name+" · "+self.dialog)
        if self.dialog=="Inventar" and getattr(self,"inventory_store",None) is False:
            title="Lagerkiste"
        elif self.dialog=="Hausblick":
            title="Haus von "+self.house_view.owner
        elif self.dialog=="Verstorbene":
            title=f"Verstorbene · {len(self.world.bodies)+len(self.world.graves)}"
        elif self.dialog in ("Dorfleben","Vorräte"):
            title=self.dialog
        write(s,title,(x,y),23,TEXT,True)
        if ask:
            write(s,"Bei einem Neustart geht diese Runde verloren.",(x,y+54),16,PALE)
            self.button((x,r.bottom-64,205,38),"Zurück","Zu")
            self.button((r.right-235,r.bottom-64,205,38),"Neue Runde","Neustart",True)
            return
        self.button((r.right-128,r.top+19,98,34),"Schließen","Zu")
        if self.dialog=="KI":
            kiblick.popup(self,r)
            return
        if self.dialog=="Schiff":
            schiffsmenue.popup(self,r)
            return
        if self.dialog=="Inventar":
            inv.popup(self,r)
            return
        if self.dialog=="Fjordland":
            atlas16.popup(self,r)
            return
        if self.dialog=="Werft":
            werftui.popup(self,r)
            return
        if self.dialog=="Dorfleben":
            self.village_view(r)
            return
        if self.dialog=="Vorräte":
            self.harvest_view(r)
            return
        if self.dialog=="Hausblick":
            draw_house(self,self.house_view,r)
            return
        y += 46
        if self.dialog in TABS:
            self.workshop(r)
            return
        if self.dialog=="Chat":
            self.chat_view(r)
            return
        if self.dialog=="Todesfälle":
            self.memories(r)
            return
        if self.dialog=="Verstorbene":
            self.deceased(r)
            return
        if self.dialog == "Chronik":
            for when, event in list(self.world.events)[:21]:
                self.entry(when,event,x,y,r.width-60)
                y += 24
            return
        self.button((r.right-421,r.top+19,91,34),"Erde · E","Erde",size=13)
        self.button((r.right-324,r.top+19,91,34),"Orte · M","Orte",self.map.show_places,13)
        self.button((r.right-227,r.top+19,91,34),"Haie · K","Haie",self.map.show_risk,13)
        for line in [
            "Steuerung",
            "Mausrad zoomt am Zeiger. Ziehen oder Pfeiltasten bewegen die Ansicht. Pos1 zeigt die Inseln.",
            "T öffnet den Zeitraffer. 1 bis 6000 eintippen, Enter bestätigt, Esc bricht ab. Leertaste pausiert.",
            "I öffnet das Inventar. Klicke auf Kiste, Werft oder Großschiff, um hineinzusehen.",
            "Daten öffnet Aufträge, Werkstatt, Schmiede, Dorf & Feld, Wissen und das Profil.",
            "„Folgen“ hält die Figur im Bild. In der Mine wechseln 1, 2 und 3 die Ansicht.",
            "B zeigt alle Ablagen. Mit einem Rechtsklick auf ein Fundstück lässt du es aufheben.",
            "Linksklick auf eine Leiche zeigt die Aktionen zum Tragen, Durchsuchen und Begraben.",
            "Im Chat unter „Suche“ siehst du, wie die Bewohner nach Vermissten suchen.",
            "V öffnet die Werft. Mit L verwaltest du 100 Plätze, 50 Tiere, 50 Waren und Proviant.",
            "Überleben",
            "Rechtsklick auf Felsen oder Klippe zum Klettern. Ein Sturz ist tödlich!",
            "Ab 30 m im Meer besteht einmal pro Ausflug 80 % Haigefahr. Boote schützen.",
            "Täglich 1 Liter und 3 Barren. 4 oder 5 gegessene Barren sparen morgen 1 oder 2.",
            "Ab 20 Uhr schlafen. Jede verpasste Nacht verlängert die Arbeit um 25 %.",
            "Werkzeuge und Vorräte",
            "Die erste Picke braucht loses Geröll. Pro Stein brauchst du 6 min, mit Eisen 4 min.",
            "Steinschwert −0,5 und Eisenschwert −1,5 Herzen. Ein Barbar trifft für 1 Herz.",
            "Schere aus 1 Eisen schmieden, Schafe scheren und aus 2 Wolle Winterkleidung nähen.",
            "Wohnen und Familien",
            "Linksklick öffnet Häuser. Rechtsklick auf einen Wolf schickt die Figur zur Jagd.",
            "Ein Haus hat einen Wohnplatz. Besuch ist möglich. Ein Kind braucht ein freies Haus.",
            "Dafür brauchen alle einschließlich des Kindes genug Vorräte für zwei Tage.",
        ]:
            heading = len(line) < 25
            write(s,line,(x,y),17 if heading else 15,MINT if heading else TEXT,heading)
            y += 26 if heading else 21

    def draw(self):
        s = self.screen
        people=self.roster()
        self.living_page(people)
        side = 342 if s.width >= 1250 else 321
        self.map.bounds = pg.Rect(0,BAR,s.width-side,s.height-BAR)
        self.buttons.clear()
        if self.follow and self.chosen.needs.alive:
            self.waiting_for_shaft=False
            if self.map.cave!=self.chosen.cave or self.map.depth!=self.chosen.depth:
                self.map.cave=self.chosen.cave
                self.map.depth=self.chosen.depth
                self.map.home()
                self.map.zoom=9 if self.chosen.depth else 2 if self.chosen.forest else 4
            self.map.focus.update(global_pos(self.chosen.pos,self.chosen.forest))
            if self.map.cave and not self.map.depth and self.map.zoom<=5:
                self.map.focus.y-=10
            self.map.clamp()
        if self.map.cave and not self.follow and self.waiting_for_shaft and self.world.mine.floors[self.map.depth].up:
            self.show_floor(self.map.depth)
        self.map.render(s,self.world,self.anim,self.chosen)
        self.header()
        self.sidebar(people)
        self.controls()
        gatterui.overlay(self)
        if self.dialog:
            self.popup()

    def action(self, what):
        cam, p, w = self.map, self.chosen, self.world
        if isinstance(what,str) and (inv.action(self,what) or atlas16.action(self,what)
                                     or werftui.action(self,what) or schiffsmenue.action(self,what)):
            return
        if what=="Zeitraffer":
            if self.speed_edit is None:
                self.speed_edit=str(self.speed)
            self.speed_selected=True
            self.pan_keys.clear()
        elif what=="Tempo OK":
            self.finish_speed()
        elif isinstance(what,int):
            self.speed = what
            self.paused = False
        elif not isinstance(what,str):
            self.chosen = what
        elif what.startswith("Tier "):
            herd=[a for a in w.animals if a.species==what[5:] and a.alive]
            if herd:
                last=next((i for i,a in enumerate(herd) if a is self.spotted),-1)
                self.spotted=herd[(last+1)%len(herd)]
                self.follow=self.waiting_for_shaft=cam.cave=False
                cam.home()
                cam.zoom=max(4,min(9,2/cam.scale))
                cam.focus.update(self.spotted.position(w.time))
                cam.clamp()
        elif what in ("Sitz 0","Sitz 1") and p.boat:
            seat=p.boat.driver if what=="Sitz 0" else p.boat.passenger
            if seat and seat.needs.alive:
                self.chosen=seat
                self.page=3*(self.roster().index(seat)//3)
        elif what in ("Chatseite","Logseite"):
            self.chat=what=="Chatseite"
        elif what in TABS:
            self.dialog=what
            self.drag=None
        elif what=="Todesfälle":
            self.memory_page=0
            self.dialog=what
        elif what=="Verstorbene":
            self.dead_page=0
            self.dialog=what
            self.drag=None
        elif what in ("Tote neuer","Tote älter"):
            self.dead_page+=1 if what=="Tote älter" else -1
        elif what in ("Funde neuer","Funde älter"):
            self.memory_page+=1 if what=="Funde älter" else -1
        elif what=="Gehege planen":
            gatterui.start(self)
        elif what.startswith("Länge "):
            p.fence_m=int(what.split()[1])
        elif what.startswith("Leiche "):
            self.dialog=None
            if not w.command(p,what.split(" ",1)[1],self.body_view):
                self.chat=False
            self.body_view=None
        elif what.startswith(("Baue ","Befehl ")):
            cmd=what.split(" ",1)[1]
            self.dialog=None
            if not w.command(p,cmd):
                self.chat=False
            elif cmd=="Wrack":
                self.action("Fahrt ansehen")
            elif cmd in ("Höhle","Verlassen","Schacht","Hinauf","Hinab"):
                self.follow=True
        elif what=="Folgen":
            self.follow=not self.follow
            if self.follow:
                cam.cave=p.cave
                cam.depth=p.depth
                cam.zoom=max(5,min(cam.zoom,12))
        elif what.startswith("Ebene "):
            self.show_floor(int(what.split()[1])-1)
        elif what in ("Höhlenblick","Insel"):
            self.follow=False
            self.waiting_for_shaft=False
            if what=="Höhlenblick":
                self.show_floor(p.depth if p.cave else 0)
            else:
                cam.cave=False
                cam.home()
        elif what in ("Vor","Zurück"):
            self.living_page(self.roster(),1 if what=="Vor" else -1)
        elif what == "Neustart":
            self.reset()
        elif what in ("Haus zurück","Haus weiter"):
            index=w.houses.index(self.house_view)+(1 if what=="Haus weiter" else -1)
            self.house_view=w.houses[index%len(w.houses)]
        elif what in ("Chat","Inselrat","Suche"):
            self.council_only=what=="Inselrat"
            self.search_only=what=="Suche"
            self.chat_offset=0
            self.chat_anchor=None
            self.dialog="Chat"
            self.drag=None
        elif what in ("Neuer","Älter","Neueste"):
            self.scroll_chat({"Neuer":-CHAT_ROWS,"Älter":CHAT_ROWS,"Neueste":-self.chat_offset}[what])
        elif what=="Wrackpause":
            self.pause_on_wreck=not self.pause_on_wreck
        elif what=="Fahrt ansehen":
            sailor=w.salvager()
            if sailor:
                self.chosen=sailor
                self.page=3*(self.roster().index(sailor)//3)
                self.follow=True
                cam.cave=False
                cam.depth=0
                cam.zoom=5
                self.dialog=None
        elif what=="Riff zeigen":
            self.follow=self.waiting_for_shaft=cam.cave=False
            cam.depth=0
            cam.zoom=5
            cam.focus.update(REEF)
            self.dialog=None
        elif what=="KI wechseln" and w.ki:
            w.ki.toggle()
        elif what in ("Neu","Hilfe","Chronik","Dorfleben","Vorräte","KI"):
            self.dialog = what
            self.drag = None
        elif what == "Zu":
            self.dialog = None
        elif what == "Pause":
            self.paused = not self.paused
        elif what=="Erde":
            self.dialog=None
            self.drag=None
            self.follow=False
            cam.cave=False
            cam.zoom_at(orbit.MIN_ZOOM/cam.zoom,cam.bounds.center)
            cam.globe.aim()
        elif what=="Planeten":
            cam.globe.menu=not cam.globe.menu
        elif what.startswith("Blick "):
            self.follow=False
            cam.zoom_at(orbit.MIN_ZOOM/cam.zoom,cam.bounds.center)
            cam.globe.aim(what.split()[1])
        elif what == "Mitte":
            self.follow=False
            cam.home()
        elif what in ("Plus","Minus"):
            cam.zoom_at(1.3 if what=="Plus" else 1/1.3,cam.bounds.center)
            if cam.orbit:
                self.follow=False
                self.drag=None
        elif what == "Orte":
            self.dialog=None
            cam.show_places = not cam.show_places
            if cam.orbit and cam.show_places:
                cam.globe.aim()
        elif what == "Haie":
            self.dialog=None
            cam.show_risk = not cam.show_risk
        elif what == "Wetter":
            pool=("Sonnig","Schnee") if w.date[3]=="Winter" else WEATHER
            w.change_weather(pool[(pool.index(w.weather)+1)%len(pool)] if w.weather in pool else pool[0])
        elif what in ("Braten","Roh"):
            p.raw = what == "Roh"
            if p.cargo:
                w.command(p,"Lager")
        else:
            w.command(p,what)

    def handle(self,e):
        if e.type in (pg.WINDOWFOCUSLOST,pg.MOUSEBUTTONDOWN,pg.MOUSEWHEEL,pg.KEYDOWN):
            self.map_press=None
        if self.speed_edit is not None:
            if e.type==pg.KEYDOWN:
                self.speed_key(e)
                return
            if e.type==pg.MOUSEBUTTONDOWN:
                if not any(a in ("Zeitraffer","Tempo OK") and r.collidepoint(e.pos)
                           for r,a in self.buttons):
                    self.speed_edit=None
        if gatterui.event(self,e):
            return
        if e.type == pg.VIDEORESIZE:
            if e.w<MIN_SIZE[0] or e.h<MIN_SIZE[1]:
                size = max(e.w,MIN_SIZE[0]), max(e.h,MIN_SIZE[1])
                self.screen = pg.display.set_mode(size,pg.RESIZABLE)
        elif e.type==pg.WINDOWFOCUSLOST:
            self.speed_edit=None
            self.pan_keys.clear()
            self.drag=self.map.globe.grab=None
        elif e.type==pg.KEYUP:
            self.pan_keys.discard(e.key)
        elif e.type == pg.KEYDOWN:
            if self.dialog:
                if e.key in (pg.K_ESCAPE,pg.K_h) or e.key=={"Chat":pg.K_c,"Fjordland":pg.K_g,"Inventar":pg.K_i,"Werft":pg.K_v,"Schiff":pg.K_l}.get(self.dialog):
                    self.action("Zu")
                elif e.key==pg.K_b and self.dialog=="Inventar":
                    self.action("Inventar Ablagen")
                elif self.dialog in ("Chat","Hausblick","Dorfleben","Vorräte","Werft","KI") and e.key==pg.K_SPACE:
                    self.action("Pause")
            else:
                if e.key in PAN_KEYS:
                    self.pan_keys.add(e.key)
                    return
                if self.map.orbit and e.key==pg.K_ESCAPE:
                    if self.map.globe.menu:
                        self.map.globe.menu=False
                    else:
                        self.action("Erde")
                    return
                if self.map.cave and e.key in FLOOR_KEYS:
                    self.show_floor(FLOOR_KEYS[e.key])
                    return
                commands = {pg.K_l:"Schiff",pg.K_b:"Inventar Ablagen",pg.K_i:"Inventar",pg.K_g:"Fjordland",pg.K_v:"Werft",pg.K_c:"Chat",pg.K_SPACE:"Pause",pg.K_h:"Hilfe",pg.K_F1:"Hilfe",pg.K_r:"Neu",
                            pg.K_e:"Erde",pg.K_m:"Orte",pg.K_k:"Haie",pg.K_HOME:"Mitte",pg.K_a:"Auto",pg.K_f:"Folgen",pg.K_w:"Werkstatt",pg.K_PLUS:"Plus",pg.K_EQUALS:"Plus",pg.K_MINUS:"Minus",pg.K_KP_PLUS:"Plus",pg.K_KP_MINUS:"Minus"}
                if e.key==pg.K_t:
                    self.action("Zeitraffer")
                elif e.key in commands:
                    self.action(commands[e.key])
        elif e.type==pg.MOUSEWHEEL and self.dialog=="Chat":
            self.scroll_chat(e.y*3)
        elif e.type==pg.MOUSEWHEEL and self.dialog=="Schiff":
            self.ship_page-=e.y
        elif e.type==pg.MOUSEWHEEL and self.dialog=="Verstorbene":
            self.dead_page-=e.y
        elif e.type == pg.MOUSEWHEEL and not self.dialog and self.map.bounds.collidepoint(self.mouse):
            self.follow=False
            self.map.zoom_at(1.28**e.y,self.mouse)
            self.drag=None
        elif e.type == pg.MOUSEMOTION:
            self.mouse = e.pos
            if self.map.orbit and not self.dialog and e.buttons[0]:
                cam=self.map
                cam.globe.motion(e.pos,cam.bounds.center,orbit.radius(cam),
                                 cam.display_zoom>=orbit.FLAT_ZOOM)
                if cam.globe.grab and cam._transition:
                    # Auch der Rest des laufenden Zooms folgt dem gegriffenen Punkt.
                    cam._pivot=e.pos
                cam.sync_focus()
            elif self.drag is not None and not self.dialog and e.buttons[0]:
                if self.map_press:
                    if math.dist(self.drag,e.pos)<=5:
                        return
                    self.map_press=None
                self.follow=False
                self.map.pan(self.drag[0]-e.pos[0],self.drag[1]-e.pos[1])
                self.drag=e.pos
        elif e.type == pg.MOUSEBUTTONUP:
            if e.button==1 and self.map_press:
                cmd,self.map_press=self.map_press,None
                if self.drag and math.dist(self.drag,e.pos)<=5 and not self.dialog:
                    self.action(cmd)
            self.drag = None
            if self.map.orbit and e.button==1 and self.map.globe.release(e.pos):
                if not self.dialog and self.near_islands(e.pos):
                    self.action("Insel")
        elif e.type == pg.MOUSEBUTTONDOWN:
            self.mouse = e.pos
            for r,action in self.buttons:
                if r.collidepoint(e.pos):
                    if e.button == 1 and action is not None and action!="Rucksack":
                        self.action(action)
                    return
            if self.dialog or not self.map.bounds.collidepoint(e.pos):
                return
            if self.map.orbit:
                if e.button==1:
                    self.map.globe.menu=False
                    self.map.globe.press(e.pos)
                return
            if e.button == 3:
                if self.chosen.carrying:
                    pt=self.map.meters(e.pos)
                    if self.chosen.forest:
                        pt=(pt[0]-OFFSET,pt[1])
                    if self.chosen.cave==self.map.cave and (not self.map.cave or self.chosen.depth==self.map.depth):
                        if not self.world.command(self.chosen,"Ziel",pt):
                            self.chat=False
                    return
                wolf=self.map.wolf_at(e.pos)
                if wolf:
                    if not self.world.command(self.chosen,"Wolf",wolf):
                        self.chat=False
                    return
                horse=self.map.horse_at(e.pos)
                if horse and not self.chosen.horse:
                    if not self.world.command(self.chosen,"Aufsteigen",horse):
                        self.chat=False
                    return
                body=self.map.body_at(e.pos) or self.map.grave_at(e.pos)
                if body and not self.map.ladder_at(e.pos):
                    if body.buried_by and not body.stocked:
                        return
                    if not self.world.command(self.chosen,"Durchsuchen" if body.stocked else "Begraben",body):
                        self.chat=False
                    return
                boat=self.map.boat_at(e.pos)
                if boat and boat is not self.chosen.boat:
                    if not self.world.command(self.chosen,"Einsteigen",boat):
                        self.chat=False
                    return
                stack=inv.ground_at(self.map,e.pos)
                if stack and not (self.map.cave and (self.map.ladder_at(e.pos) or self.map.ore_at(e.pos))):
                    if not self.world.command(self.chosen,"Aufheben",stack):
                        self.chat=False
                    return
                if self.map.cave and self.chosen.cave and self.map.depth==self.chosen.depth:
                    ladder=self.map.ladder_at(e.pos)
                    if ladder:
                        if self.world.command(self.chosen,*ladder):
                            self.follow=True
                        else:
                            self.chat=False
                    else:
                        self.mine_click(self.map.meters(e.pos),self.map.ore_at(e.pos))
                elif not self.map.cave and not self.chosen.cave:
                    pt=self.map.meters(e.pos)
                    local=(pt[0]-OFFSET,pt[1])
                    ledge=self.map.ledge_at(e.pos)
                    if self.world.time<self.world.wreck_until and wreck_at(self.map,e.pos):
                        self.action("Befehl Wrack")
                    elif self.chosen.summit:
                        if not self.world.command(self.chosen,"Ziel",local if self.chosen.forest else pt):
                            self.chat=False
                    elif ledge and ledge.forest==self.chosen.forest:
                        self.action("Befehl Hochklettern")
                    elif self.chosen.forest and terrain(*pt)!="Meer":
                        if not self.world.command(self.chosen,"Heimfahrt",pt):
                            self.chat=False
                    elif not self.world.command(self.chosen,"Ziel",local if self.chosen.forest else pt):
                        self.chat=False
                else:
                    self.world.log("Wähle die Ebene der Figur oder „Folgen“.")
                    self.chat=False
            elif e.button == 1:
                if not self.map.cave and (cmd:=self.map.menu_at(e.pos)):
                    self.map_press=cmd
                    self.drag=e.pos
                    return
                if (body:=self.map.body_at(e.pos)):
                    self.body_view=body
                    self.dialog="Leiche"
                    self.drag=None
                    return
                if not self.map.cave and (house:=self.map.house_at(e.pos)):
                    self.house_view=house
                    self.dialog="Hausblick"
                    self.drag=None
                    return
                p=self.map.person_at(e.pos)
                if p is not None and p.needs.alive:
                    self.chosen = p
                    self.page=3*(self.roster().index(p)//3)
                    return
                self.drag = e.pos

    def tick(self,dt):
        self.map.advance_zoom(dt)
        if self.pan_keys and not self.dialog:
            move=sum((pg.Vector2(PAN_KEYS[key]) for key in self.pan_keys),pg.Vector2())
            if move:
                self.follow=False
                move.scale_to_length(min(self.map.bounds.size)*.65*dt)
                self.map.pan(*move)
        if (self.dialog in (None,"Chat","Hausblick","Dorfleben","Vorräte","Werft","KI")
                and self.speed_edit is None and not self.paused and not self.world.over):
            if self.world.ki:
                self.world.ki.tick(self.world,self.speed)
            self.anim += dt
            before=self.world.thunder_count
            wreck=self.world.wreck
            unterwegs=self.world.werft.phase=="Auf See"
            tempo=1 if self.speed>10 and self.world.ki and self.world.ki.beraet else self.speed
            self.world.advance(dt*tempo,stop_at_wreck=self.pause_on_wreck,stop_at_ship=self.pause_on_ship,
                               stop_at_vote=bool(self.world.ki and tempo>10))
            if self.pause_on_ship and not unterwegs and self.world.werft.phase=="Auf See":
                self.paused=True
                self.action("Werft zeigen")
                self.drag=None
            elif self.pause_on_wreck and self.world.wreck is not wreck:
                self.paused=True
                self.action("Riff zeigen")
                self.drag=None
            self.map.flash=max(0,self.map.flash-dt*3)
            if self.world.thunder_count!=before and self.anim-self.last_thunder>=4:
                self.last_thunder=self.anim
                self.map.flash=0 if self.paused else .75
        if self.map.orbit:
            if self.speed>=60 and not self.paused and not self.world.over and not self.dialog:
                self.map.globe.quality_delay=.4
            self.map.globe.advance(dt,round(orbit.sky_time(self.world.time)*1440)/1440)
            self.map.sync_focus()

    def run(self):
        clock = pg.time.Clock()
        self.draw()
        while True:
            elapsed = min(.25, clock.tick(60)/1000)
            for e in pg.event.get():
                if e.type == pg.QUIT:
                    return
                self.handle(e)
            self.tick(elapsed)
            self.draw()
            pg.display.flip()


if __name__ == "__main__":
    import sys
    with_ai="--klassisch" not in sys.argv and (PROGRAM.is_file() or "--ministral" in sys.argv)
    worker=Worker() if with_ai else None
    try:
        game=Game(worker=worker)
        if "--erde" in sys.argv:
            game.action("Erde")
            game.action("Planeten")
        game.run()
    finally:
        if worker:
            worker.close()
        pg.quit()
