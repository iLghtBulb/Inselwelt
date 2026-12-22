"""Ein Blick ins ausgewählte Haus. Die Ansicht ändert weder Tür noch Bewohner."""
from functools import lru_cache
import math
import random

import pygame as pg

from jahreszeiten import sleeping
from karte import dressed, font, icon, write
from regeln import DAY, phase
from simulation import ADULT, describe_time


INK, DARK, WOOD, HONEY = "#301e2b", "#70383a", "#a85737", "#df8d4a"
MINT, GOLD, PALE = "#69e5bd", "#ffcd76", "#aac7ca"
RUGS = (("#7b283b", "#ba3a41", "#ed7355"),
        ("#1e404e", "#26687a", "#55b6b0"),
        ("#52325b", "#884572", "#d17980"))


def _outdoors(season, light, weather):
    sky = pg.Surface((224, 116))
    night = light == "Nacht"
    winter = season == "Winter"
    top, bottom = {
        "Tag": ("#4897d5", "#c5f8ee"), "Nacht": ("#142043", "#586899"),
        "Sonnenaufgang": ("#7b84c7", "#ffdab0"), "Abend": ("#925781", "#ffba74"),
    }[light]
    if not night and weather != "Sonnig":
        top, bottom = "#567994", "#bed3dc"
    for y in range(46):
        sky.fill(pg.Color(top).lerp(bottom, y / 45), (0, y, 224, 1))
    rng = random.Random(12)
    if night:
        for _ in range(75):
            sky.set_at((rng.randrange(224), rng.randrange(32)), "#ffeeb8")
    else:
        for x in range(4, 224, 39):
            y = rng.randrange(10, 25)
            for dx, dy, w in [(0, 0, 17), (4, -2, 8), (9, -4, 5)]:
                sky.fill("#e1eef2", (x + dx, y + dy, w, 3 - dy))
    pg.draw.circle(sky, "#fffad8", (68, 23), 5)
    if night:
        pg.draw.circle(sky, "#39416d", (66, 21), 4)
    for i, y in enumerate((34, 39, 45)):
        color = ("#6d8795", "#506e81", "#305e6b")[i] if not night else ("#344468", "#263857", "#1a2a3e")[i]
        for x in range(-10, 235, 13):
            pg.draw.polygon(sky, color, [(x-17,y+2),(x,y-rng.randrange(3,14)),(x+17,y+2)])
        sky.fill(color, (0,y,224,10))
    green = "#589252" if season != "Herbst" else "#cf762f"
    sky.fill("#92ba52" if not winter else "#e2f5ff", (0,46,224,70))
    for x in (4,20,43,51,83,98,126,133,157,173,189,207,218):
        y = rng.randrange(40, 50)
        sky.fill(DARK, (x-1, y - 10, 3, 13))
        for i in range(3):
            j = y - 5 * i
            pg.draw.polygon(sky, "#255e52", [(x-8+i,j), (x,j-11), (x+8-i,j)])
            pg.draw.polygon(sky, "#ecf6f7" if winter else green,
                            [(x-7+i,j-2), (x,j-11), (x+4-i,j-5)])
    if night:
        sky.fill("#657cc0", (0, 28, 224, 88), special_flags=pg.BLEND_RGB_MULT)
    if weather in ("Schnee", "Gewitter", "Regen"):
        for _ in range(170):
            x, y = rng.randrange(224), rng.randrange(57)
            if weather == "Schnee":
                sky.set_at((x,y), "#ffffff")
            else:
                pg.draw.line(sky, "#91c0de", (x,y), (x-1,y+2))
    return sky


def _board(s, x, y, w, h):
    """Holz mit Lichtkante und Schattenfuge."""
    s.fill(INK, (x,y,w,h))
    s.fill(DARK, (x+1,y+1,w-2,h-2))
    s.fill(WOOD, (x+1,y+1,w-3,h-3))
    s.fill(HONEY, (x+1,y+1,w-3 if w>h else 1,1 if w>h else h-3))


def _window(s, outside, x):
    _board(s,x-3,13,39,31)
    area = pg.Rect(x,16,33,24)
    s.blit(outside, area, area)
    for offset in (10,22):
        s.fill(DARK,(x+offset,16,2,24))
        s.fill(HONEY,(x+offset,16,1,24))
    s.fill(DARK,(x,26,33,2))
    _board(s,x-5,40,43,5)


def _door(s, outside, opened):
    _board(s,93,12,38,46)
    _board(s,90,10,44,6)
    _board(s,90,54,44,5)
    if opened:
        area = pg.Rect(97,16,30,38)
        s.blit(outside, area, area)
        pg.draw.polygon(s, INK, [(95,15),(105,10),(105,57),(95,54)])
        _board(s,96,15,8,39)
        handle = 103
    else:
        for i in range(5):
            _board(s,97+6*i,16,7,38)
        for y in (20,45):
            _board(s,96,y,32,5)
            for x in (98,124):
                s.fill("#f3b35f",(x,y+2,1,1))
        handle = 121
    pg.draw.circle(s,INK,(handle,36),3)
    pg.draw.circle(s,"#ef9b27",(handle,36),2)
    s.fill("#fff599",(handle-1,35,2,2))


def _lantern(s, x):
    s.fill(INK, (x,8,1,14))
    s.fill(INK, (x-4,20,9,13))
    s.fill("#c25c28",(x-3,21,7,10))
    s.fill("#ffa928",(x-2,23,5,7))
    s.fill("#fffacb",(x-1,24,3,6))
    s.fill(INK,(x-5,21,11,2))
    s.fill(HONEY,(x-4,21,8,1))
    for radius in range(24,0,-1):
        glow = pg.Surface((2*radius+1, 2*radius+1))
        pg.draw.circle(glow, (3,2,0), (radius,radius), radius)
        s.blit(glow,(x-radius,26-radius),special_flags=pg.BLEND_RGB_ADD)


def _plant(s, x, y):
    s.fill(INK,(x-4,y-6,9,6))
    s.fill("#b54532",(x-3,y-5,7,4))
    s.fill(HONEY,(x-3,y-5,2,3))
    s.fill("#f28044",(x-5,y-7,11,2))
    for dx, dy in ((-6,-10),(6,-13),(-2,-15),(1,-10)):
        pg.draw.line(s,"#395133",(x,y-8),(x+dx,y+dy),2)
        pg.draw.ellipse(s,"#5b9435",(x+dx-3,y+dy-2,6,4))
        s.fill("#acda48",(x+dx-1,y+dy-2,2,2))


def _furniture(s, colors, has_food):
    deep, main, trim = colors
    # Der gewebte Teppich lässt in der Mitte Platz für die Bewohner.
    for x in range(54,174,3):
        s.fill("#eeb676",(x,66,2,45))
    for i,c in enumerate((DARK,deep,trim,"#ffcf78",deep,main)):
        s.fill(c,(52+i,68+i,122-2*i,41-2*i))
    for y in (77,99):
        for x in range(63,166,10):
            pg.draw.polygon(s,trim,[(x-4,y),(x,y-3),(x+4,y),(x,y+3)])
            s.fill("#ffdc99",(x-1,y-1,3,3))
    for x in (71,112,153):
        for r,c in ((11,deep),(9,trim),(7,main),(4,"#ffe2a5"),(2,deep)):
            pg.draw.polygon(s,c,[(x-r,88),(x,88-r),(x+r,88),(x,88+r)])
    # Bett, Steppdecke, Kissen.
    s.fill(DARK,(8,58,37,32))
    _board(s,11,42,33,28)
    for x in (10,40):
        _board(s,x,40,5,25)
    s.fill(INK,(12,51,31,31))
    s.fill("#e6bc98",(13,52,29,25))
    s.fill("#fff2cc",(14,52,26,10))
    for x in (15,28):
        s.fill("#d29a7e",(x,51,12,7))
        s.fill("#fffced",(x,50,11,6))
    s.fill(deep,(12,60,31,19))
    s.fill(main,(14,60,27,17))
    for j in range(3):
        for i in range(5):
            if (i+j)%2:
                s.fill(trim,(15+5*i,61+5*j,5,5))
    s.fill("#ffe8b7",(13,59,29,2))
    _board(s,11,77,33,9)
    for x in (10,40):
        _board(s,x,75,5,14)
    # Buchbord und Blumen.
    for x in (12,186):
        _board(s,x,30,26,5)
        for i,c in enumerate((deep,trim,"#43696c","#ffd47b")):
            h = 6 + (i*3)%5
            s.fill(INK,(x+2+i*3,29-h,4,h+1))
            s.fill(c,(x+3+i*3,30-h,2,h))
            s.fill("#efb56f",(x+3+i*3,27,2,1))
        _plant(s,x+20,30)
    icon(s,"chest",(198,57),32)
    # Tisch und Hocker.
    for x in (179,206):
        _board(s,x,92,6,15)
    _board(s,176,81,39,17)
    _board(s,176,80,39,9)
    s.fill("#f8b263",(178,82,35,2))
    if has_food:
        icon(s,"bread",(188,83),18)
    _plant(s,206,86)


def _site(s):
    for x in (12,78,147,204):
        _board(s,x,3,9,55)
    for x in (17,151):
        for color,dy in ((INK,0),(HONEY,-1)):
            pg.draw.line(s,color,(x,54+dy),(x+52,9+dy),5)
    _board(s,6,6,212,7)
    _board(s,6,29,212,6)
    for x in (62,80):
        pg.draw.line(s,INK,(x,9),(x-25,96),5)
        pg.draw.line(s,HONEY,(x,9),(x-25,96),3)
    for i in range(9):
        _board(s,59-i*3,13+i*10,19,4)
    for x,y in ((141,70),(157,70),(149,63),(166,80),(182,80),(174,73)):
        icon(s,"log",(x,y),24)
    for i in range(3):
        _board(s,78+3*i,78+6*i,48,7)


@lru_cache(maxsize=24)
def _room(season, light, weather, opened, building, roof, accent, has_food):
    outside = _outdoors(season, light, weather)
    s = outside.copy()
    rng = random.Random(133)
    if not building:
        s.fill(INK,(0,0,224,58))
        for y in range(5,54,7):
            _board(s,2,y,220,8)
            for _ in range(16):
                s.fill("#874637",(rng.randrange(2,208),y+4,rng.randrange(3,10),1))
        _board(s,0,51,224,8)
        _window(s,outside,45)
        _window(s,outside,146)
        _door(s,outside,opened)
        _board(s,1,1,222,9)
        for x in (2,82,135,214):
            _board(s,x,2,7,56)
        if not roof:
            s.blit(outside,(58,0),(58,0,102,11))
    s.fill(DARK,(0,58,224,58))
    for j,y in enumerate(range(58,116,7)):
        for x in range(-((j*13)%43),224,43):
            s.fill(rng.choice(("#b6653d","#c2733f","#bc6b39")),(x,y,42,6))
            s.fill("#eb994a",(x,y,41,1))
            s.fill("#965034",(x+rng.randrange(3,23),y+3,12,1))
            s.fill(DARK,(x+1,y+2,1,1))
    if building:
        _site(s)
    else:
        _furniture(s,RUGS[accent],has_food)
        if light == "Nacht":
            s.fill("#bbbed5",special_flags=pg.BLEND_RGB_MULT)
        if roof:
            for x in (86,138):
                _lantern(s,x)
        else:
            for _ in range(13):
                x,y = rng.randrange(48,170),rng.randrange(62,107)
                pg.draw.line(s,DARK,(x,y),(x+10,y-4),3)
                pg.draw.line(s,HONEY,(x,y-1),(x+10,y-5))
    for x in (0,217):
        _board(s,x,55,7,61)
    _board(s,0,111,224,6)
    return pg.transform.scale(s,(672,348))


def residents(world, house):
    return [p for p in world.people if p.inside is house and p.needs.alive]


def _bedroll(p, size):
    """Ein zusammengerolltes Kissen und eine Decke in der Farbe der Figur."""
    image = pg.Surface((32,32),pg.SRCALPHA)
    image.fill(INK,(4,2,24,30))
    image.fill("#ffe8c8",(5,3,22,17))
    image.fill("#f3ba83",(6,5,20,13))
    figure = dressed(p,32)
    image.blit(figure,(0,0),(0,0,32,14))
    image.blit(figure,(8,14),(8,14,17,5))
    # Geschlossene Augen und ein heller Saum über der Steppdecke.
    image.fill(figure.get_at((18,15)),(19,14,2,3))
    image.fill(INK,(19,15,3,1))
    image.fill(p.color,(5,19,22,12))
    image.fill("#fffaf0",(5,19,22,3))
    image.fill("#fff1d2",(5,27,22,1))
    for x in (8,15,22):
        image.fill("#fff1d2",(x,24,3,2))
    return pg.transform.scale(image,(size,size))


def _people(s, room, world, people):
    if not people:
        return
    rows = math.ceil(len(people)/6)
    night = phase(world.time)[0] == "Nacht"
    for i,p in enumerate(people):
        row, col = divmod(i,6)
        cols = min(6,len(people)-6*row)
        x = room.centerx + round((col-(cols-1)/2)*min(93,420/cols))
        y = room.top+291 if rows == 1 else room.top+204+round(row*113/(rows-1))
        size = min(108,485//cols,191//rows)
        if world.time - p.born < ADULT:
            size = round(size*.77)
        asleep = night and sleeping(p)
        figure = _bedroll(p,size) if asleep else dressed(p,size)
        if x > room.centerx:
            figure = pg.transform.flip(figure,True,False)
        s.blit(figure,figure.get_rect(midbottom=(x,y)))
        if asleep and rows<3:
            write(s,"Zz",(x+size//3,y-size),16,"#fff9c4",True,"center")


def draw_house(game, house, r):
    """Die Schaltflächen wechseln nur die Ansicht oder pausieren das Spiel."""
    s, w = game.screen, game.world
    game.button((r.right-230,r.top+19,94,34),"Weiter" if game.paused else "Pause","Pause",game.paused)
    ready = house.ready(w.time)
    building = w.time < house.finished
    people = residents(w,house)
    accent = sum(map(ord,house.owner)) % len(RUGS)
    image = _room(w.date[3],phase(w.time)[0],w.weather,house.opened,building,house.roof,
                  accent, bool(w.chest.food) and ready)
    area = image.get_rect(midtop=(r.centerx,r.top+70))
    pg.draw.rect(s,"#081922",area.inflate(8,8),border_radius=5)
    s.blit(image,area)
    _people(s, area, w, people)
    x, y = area.left, area.bottom+22
    if ready:
        remaining = math.ceil((house.expires-w.time)/DAY) if house.expires else None
        roof = house.roof
        if remaining:
            roof += f" · {remaining} " + ("Tag" if remaining==1 else "Tage")
        facts = (("Tür","Offen" if house.opened else "Geschlossen"), ("Dach",roof),
                 ("Gemeinsamer Vorrat", f"{w.chest.food:g} Barren"), ("Winterkleidung",str(w.coats)))
        for offset, (title, detail) in zip((0,138,353,541),facts):
            write(s,title,(x+offset,y),14,PALE)
            write(s,detail,(x+offset,y+23),17,GOLD if title=="Dach" else MINT,True)
        guests = ", ".join(p.name for p in people if p.name != house.resident)
        summary = "Wohnplatz · " + (house.resident or "frei")
        if house.resident:
            summary += " (zu Hause)" if house.resident in house.inside else " (unterwegs)"
        if guests:
            summary += "     Zu Besuch · " + guests
    elif building:
        days = math.ceil((house.finished-w.time)/DAY)
        progress = max(0,1-(house.finished-w.time)/(5*DAY))
        write(s,"Im Bau",(x,y),17,GOLD,True)
        write(s,f"Noch {days} " + ("Tag" if days==1 else "Tage"),(area.right,y),16,PALE,True,"midright")
        s.fill("#284450",(x,y+19,area.width,8))
        s.fill(GOLD,(x,y+19,round(area.width*progress),8))
        summary = "Nach dem Bau kann das Haus als Unterkunft und Lager dienen."
    else:
        write(s,"Das Dach ist kaputt.",(x,y),17,GOLD,True)
        write(s,"Für ein neues Dach braucht ihr 2 Schilf oder 2 Ziegel.",(x,y+24),16,PALE)
        summary = "Bis zur Reparatur kann hier niemand wohnen."
    if font(16,True).size(summary)[0] <= area.width:
        write(s,summary,(x,y+59),16,bold=True)
    else:
        home, _, visitors = summary.partition("     ")
        write(s,home,(x,y+51),14,bold=True)
        write(s,visitors,(x,y+69),14,bold=True)
    s.fill("#31515a",(x,y+84,area.width,1))
    number = w.houses.index(house)+1
    write(s,f"Haus {number} von {len(w.houses)}   ·   {describe_time(w.time)} Uhr   ·   {w.weather}",
          (x,y+110),15,PALE)
    if len(w.houses)>1:
        game.button((area.right-249,y+93,120,34),"Vorheriges","Haus zurück")
        game.button((area.right-121,y+93,121,34),"Nächstes","Haus weiter")
