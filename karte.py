"""Kamera, Inselgrafik und bewegte Figuren. Alle Wege der Simulation sind in Metern."""
from functools import lru_cache
import math
from pathlib import Path
import random

import pygame as pg

import hoehle
import orbit
import festland
from fernreise import HOLZ, STOFF
import schiffgrafik
from ausruestung import held
from inventargrafik import draw_ground
from reitgrafik import goods, horse, mount, ridden
from friedhofgrafik import draw_cemeteries
from wege import BUILDINGS, GRAVE, HOUSE, TENT, TREE
from kleidergrafik import equipment_icon, outfit
import waldinsel
from felsgrafik import draw_ledges
from riff import draw_reef
from sandgrafik import draw_sand
from pfadgrafik import TrailLayer
from riffweg import contains as on_reef
from schiffbruch import SALVAGE
from klettern import ROCK, CLIFF, climb_position
from natur import LANDING, OFFSET, global_pos
from insel import CAVE, HILL, LAKES, MAP_EDGE, SOURCE, coast, shark_radius, terrain, water
from simulation import ADULT
from tierwege import FLIGHT_SECONDS, flight_elapsed
from regeln import phase

ASSETS = Path(__file__).with_name("assets")
SEASONS = {"Frühling": "spring", "Sommer": "summer", "Herbst": "autumn", "Winter": "winter"}
SEA = "#146681"

# Kanten, Schatten, Bruchflächen und helle Reflexe der einzelnen Erzstücke.
ORE_COLORS = {
    "Kohle": ("#090f1d","#141e32","#243450","#4e6483","#90b5d5","#cff1ff"),
    "Eisen": ("#391a27","#782b26","#b6462e","#ed7143","#ffba84","#ffe1c1"),
    "Gold":  ("#46241c","#975116","#dc8705","#ffc21c","#fff27d","#ffffd5"),
}


@lru_cache(maxsize=192)
def ore_sprite(kind, count, vein, width):
    """Einzelne Kristalle auf einer Gesteinsspalte oder als lose Brocken."""
    colors=ORE_COLORS[kind]
    surface=pg.Surface((40,32),pg.SRCALPHA)
    if vein:
        points=[(5,22),(13,15),(21,13),(28,5)][:count]
    else:
        points=[(5,14),(14,10),(21,15),(12,18)][:count]
    # Ein dunkler Saum hebt die farbigen Facetten vom warmen Fackellicht ab.
    for x,y in points:
        pg.draw.ellipse(surface,(39,20,25,142),(x-3,y+4,17,6))
    if vein:
        x,y=points[-1]
        pg.draw.lines(surface,colors[0],False,[(x+6,y+1),(x+8,y-2),(x+11,y-2)],2)
        pg.draw.line(surface,colors[3],(x+7,y),(x+9,y-2))
        pg.draw.line(surface,colors[0],(x+8,y-1),(x+7,y-3))
        pg.draw.lines(surface,colors[0],False,[(1,31),(2,29),(5,30),(7,28)],2)
        pg.draw.line(surface,colors[3],(3,29),(6,29))
    for x,y in sorted(points,key=lambda pt:pt[1]):
        def face(color,*corners):
            pg.draw.polygon(surface,colors[color],[(x+i,y+j) for i,j in corners])
        face(0,(-1,4),(2,0),(7,-1),(10,2),(11,6),(8,9),(1,9),(-1,7))
        face(1,(0,4),(3,1),(8,1),(10,5),(8,8),(2,8),(0,7))
        face(2,(1,4),(4,2),(8,2),(6,7),(2,7))
        face(3,(1,4),(3,1),(7,1),(8,3),(5,5))
        face(4,(1,4),(3,1),(6,1),(3,4))
        pg.draw.line(surface,colors[5],(x+3,y+1),(x+5,y+1))
        pg.draw.line(surface,colors[4],(x+9,y+4),(x+8,y+6))
    art=surface.subsurface(surface.get_bounding_rect())
    return pg.transform.scale(art,(width,round(width*art.height/art.width)))


@lru_cache(maxsize=256)
def sprite(name, width=0, flip=False):
    if width:
        original = sprite(name)
        return pg.transform.scale(original, (width, round(width * original.height / original.width)))
    if flip:
        return pg.transform.flip(sprite(name), True, False)
    if name in ("shears", "coat"):
        return equipment_icon(name)
    if name in ("saddle","leather"):
        return goods(name)
    if name=="horse":
        return horse()
    if name in ("knarr","sewing","cloth") or name.startswith("shipyard"):
        return schiffgrafik.art(name)
    if name in ("corn","kettle","bison","goat","bear","bird","cactus"):
        from fjordgrafik import art
        return art(name)
    return pg.image.load(ASSETS / (name + ".png")).convert_alpha()


@lru_cache(maxsize=256)
def _dressed(name, width, frame, armor, warm):
    base = name + str(frame)
    if not armor and not warm:
        return sprite(base, width)
    if width and width != 32:
        return pg.transform.scale(_dressed(name, 32, frame, armor, warm), (width, width))
    return outfit(sprite(base), name, frame, armor, warm)


def dressed(p, width, frame=0):
    return _dressed(p.sprite, width, frame, bool(held(p,"Eisenpanzer")), p.warm)


def icon(screen, name, center, width, left=False):
    surface = sprite(name, width)
    if left:
        surface = pg.transform.flip(surface, True, False)
    screen.blit(surface, surface.get_rect(center=center))


@lru_cache(maxsize=4)
def pixel_art(rows,colors):
    surface=pg.Surface((len(rows[0]),len(rows)),pg.SRCALPHA)
    for y,row in enumerate(rows):
        for x,key in enumerate(row):
            if key!=".":
                surface.set_at((x,y),colors[int(key)])
    return surface


@lru_cache(maxsize=80)
def duckling(size,frame,left):
    rows=("..........0000....",
          ".........033330...",
          "........03443330..",
          "........03333030..",
          "........0233303500",
          "........0223335550",
          ".....00002222200..",
          "..000344333220....",
          "00332333333330....",
          ".0222322233320....",
          "..01122222210.....",
          "...001111100......",
          ".66..00000.666...." if frame else "...660000066...66.",
          "....6666666......." if frame else ".66.....66666.....")
    art=pixel_art(rows,("#352640","#b36826","#f3ab2c","#ffdc4e","#fffaac","#ff802d","#a7e9f2"))
    return pg.transform.scale(pg.transform.flip(art,left,False),(size,round(size*14/18)))


@lru_cache(maxsize=96)
def mooring_flag(size,color):
    """Die Farbe des Wimpels zeigt, wer diesen Liegeplatz gewählt hat."""
    art=pixel_art(("......000.......",
                   "......030000....",
                   "......02444000..",
                   "......0244444400",
                   "......02444000..",
                   "......02000.....",
                   "......020.......",
                   "......020.......",
                   ".....00000......",
                   "....0344420.....",
                   "...033333330....",
                   "...044444410....",
                   ".55.0111110.55..",
                   "5...5000005...5.",
                   "..55.......55...",
                   ".....55555......"),
                  ("#192335","#884332","#d18b44","#fff3c1",color,"#99f3f4"))
    return pg.transform.scale(art,(size,size))


@lru_cache(maxsize=1)
def satchel():
    return pixel_art(("....00000....","...0233320...","..000000000..",
                      ".04444443330.","0433333333320","0322222222210",
                      "0221100011120","0111055501110","0211054501120",
                      "0232100012320","0232222222320",".01111111110.","..000000000.."),
                     ("#271c30","#71362a","#b36430","#dc8a38","#ffbf58","#fff098"))


@lru_cache(maxsize=160)
def fallen_sprite(name,width,stocked):
    figure=pg.transform.rotate(sprite(name+"0"),90)
    figure.fill((189,186,193) if stocked else (141,146,153),special_flags=pg.BLEND_RGB_MULT)
    figure=figure.subsurface(figure.get_bounding_rect())
    base=pg.Surface((40,32),pg.SRCALPHA)
    pg.draw.ellipse(base,(11,22,32,115),(1,15,37,13))
    base.blit(figure,figure.get_rect(center=(17,15)))
    if stocked:
        base.blit(satchel(),(26,17))
    return pg.transform.scale(base,(width,round(width*.8)))


@lru_cache(maxsize=128)
def carried_sprite(name,width,left):
    """Der Verstorbene liegt im Arm des Trägers, mit dem Kopf an der Schulter."""
    art=pg.Surface((32,17),pg.SRCALPHA)
    figure=pg.transform.rotate(sprite(name+"0"),77)
    figure.fill((169,177,188),special_flags=pg.BLEND_RGB_MULT)
    figure=figure.subsurface(figure.get_bounding_rect(min_alpha=100))
    art.blit(pg.transform.scale(figure,(27,16)),(3,0))
    for x,y in ((11,12),(24,10)):
        art.fill("#241f36",(x-1,y-1,5,5))
        art.fill("#f3af7b",(x,y,3,3))
        art.fill("#ffe1a3",(x,y,2,1))
    return pg.transform.scale(pg.transform.flip(art,left,False),(width,max(4,round(width*17/32))))


@lru_cache(maxsize=100)
def airborne_duck(size,frame,left):
    """Der Körper bleibt waagerecht, nur die Flügel ändern ihren Winkel."""
    art=pg.Surface((36,36),pg.SRCALPHA)
    art.blit(sprite("duck0"),(2,0),pg.Rect(0,0,32,24))
    joint=(16,18)
    tip=((5,2),(4,5),(4,9),(3,13),(3,17),(4,22),(5,26),(6,29),(8,31))[frame]
    x,y=tip
    sign=1 if frame<5 else -1
    edge=((x,y),(x+8,y+sign),(20,18),joint,(x+3,y+sign*7))
    pg.draw.polygon(art,"#3d3049",edge)
    pg.draw.polygon(art,"#bca689",((x+2,y+2*sign),(x+7,y+2*sign),(19,18),(16,18)))
    pg.draw.line(art,"#fff8df",(x+1,y+sign),(x+7,y+sign),2)
    return pg.transform.scale(pg.transform.flip(art,left,False),(size,size))


@lru_cache(maxsize=160)
def grave_sprite(name,width,stocked):
    """Ein kleiner Grabstein mit persönlicher Blüte und eingemeißeltem Zeichen."""
    if width<=6:
        small=pixel_art((".111.","01210","01110","01110","03330"),
                        ("#29263c","#e5eef5","#66718a","#ab794e"))
        return pg.transform.scale(small,(width,width))
    stone=pixel_art((".......0000000.......",
                     ".....00666666500.....",
                     "....0655555555420....",
                     "...065544444444320...",
                     "...054444444444320...",
                     "..06544444444444310..",
                     *("..05444444444444310..",)*8,
                     "..05444334444443310..",
                     "..04333333333333210..",
                     ".0665555555555554310.",
                     "054444444444444433210",
                     "043333333333333322110",
                     "022222222222222211110",
                     ".0000000000000000000."),
                    ("#212138","#393752","#555674","#8489a3","#b2bfd2","#d6e0e6","#f7faf1"))
    mark=(("....00...",".00.000..","..000000.","...000000","..00.0000",".00.1000.","00...11..","1........")
          if name=="barbar" else
          (".000.000.","0000.0000","000000000","100000001",".1000001.","..10001..","...101...","....1...."))
    art=pg.Surface((32,32),pg.SRCALPHA)
    pg.draw.ellipse(art,(14,23,34,120),(0,19,32,13))
    pg.draw.ellipse(art,"#492e3e",(1,18,30,12))
    pg.draw.ellipse(art,"#996044",(2,18,28,10))
    pg.draw.ellipse(art,"#cd935c",(3,18,25,8))
    art.blit(stone,(5,2))
    art.blit(pixel_art(mark,("#4a4b67","#d9e2e8")),(10,7))
    bloom={"fox":"#ff7778","sky":"#6edbff","sun":"#ffd05b"}.get(name,"#e8defc")
    art.blit(pixel_art(("..12.....","011110...","..21...00",".003.0330",
                        "..033330.","...0330..","....00..."),
                       ("#23323d",bloom,"#fff4c0","#6da740")),(3,19))
    pg.draw.line(art,"#edb974",(12,25),(16,25))
    if stocked:
        art.blit(satchel(),(19,18))
    return pg.transform.scale(art,(width,width))


@lru_cache(maxsize=48)
def font(size, bold=False):
    family = "segoeuib" if bold else "segoeui"
    windows = Path("C:/Windows/Fonts") / (family + ".ttf")
    if windows.exists():
        return pg.font.Font(windows, size)
    return pg.font.SysFont("DejaVu Sans,Arial", size, bold=bold)


def write(screen, text, position, size=15, color="#f0faf4", bold=False, anchor="midleft"):
    rendered = font(size, bold).render(str(text), True, color)
    box = rendered.get_rect(**{anchor: position})
    screen.blit(rendered, box)
    return box


def badge(screen, text, x, y, color="#f7fcff", size=13):
    glyphs = font(size, True).render(text, True, color)
    rect = glyphs.get_rect(center=(round(x), round(y)))
    pg.draw.rect(screen, "#13313a", rect.inflate(14, 6), border_radius=6)
    screen.blit(glyphs, rect)


def arrow(screen, x, y, color):
    pg.draw.polygon(screen, color, [(x-5, y), (x+5, y), (x, y+5)])


@lru_cache(maxsize=96)
def wolf_sprite(width,frame,left):
    head=("..................0...0.....",
          ".................030.030....",
          ".................0430340....",
          "...............0034244430...",
          "..............02333443320...",
          ".....00000000032334440620...",
          "....03223444443324444333000.",
          "..0033222233333324444555501.",
          ".0322003322233332245555550..",
          "03320.0322222223334545000...",
          "0320..0332233333344540......",
          "010...023355555544540.......",
          ".0.....0331000013340........")
    legs=(("......03100...010240........",
           ".....030.01...010240........",
           ".....020.011..011030........",
           ".....0220.00..0000320......."),
          (".......0210....02130........",
           "........0310...0310.........",
           "........02100..02010........",
           "........02200..03200........"))
    art=pixel_art(head+legs[frame],("#171829","#34364a","#535771","#858faa",
                                    "#becfdf","#ecede3","#ffb043"))
    return pg.transform.flip(pg.transform.scale(art,(width,max(5,round(width*.61)))),left,False)


class Map:
    def __init__(self):
        self.zoom = 1.0
        self._transition = None
        self.globe = orbit.Globe()
        self.focus = pg.Vector2(orbit.HOME_X,0)
        self.bounds = pg.Rect(0, 0, 970, 760)
        self.cave = False
        self.forest = False
        self.depth = 0
        self.mine_key = None
        self.flash = 0
        self.risk_line = None
        self.attack=None
        self.attack_time=0
        self.layers = {}
        self.trail_layer = TrailLayer()
        self.pick_points = []
        self.person_boxes = []
        self.body_boxes = []
        self.grave_boxes = []
        self.boat_boxes = []
        self.ship_masks = {}
        self.guard_boxes = []
        self.house_boxes = []
        self.menu_boxes = []
        self.wolf_boxes = []
        self.horse_boxes = []
        self._scene = []
        self.labels = []
        self.structures = []
        self.ladders = []
        self.ore_boxes = []
        rng = random.Random(305)
        self.swells = [(rng.random(), rng.random(), rng.random() * 6.28, rng.randint(5, 14)) for _ in range(175)]
        self.clouds = [(rng.uniform(-1, 1), rng.uniform(0, 1), rng.randrange(60, 130)) for _ in range(9)]
        self.show_places = False
        self.show_risk = False
        self.show_ground = False

    @property
    def base_scale(self):
        # Bei 1× bleiben Riff und Sandinsel frei von den Kartenleisten.
        return min(self.bounds.width/3930,self.bounds.height/2870)

    @property
    def scale(self):
        if self.cave:
            return min(self.bounds.size)*self.zoom/388
        return self.base_scale*self.display_zoom

    @property
    def icon_scale(self):
        """Symbole folgen dem Kartenmaßstab, in Nahansicht wächst die Grafik langsamer."""
        scale=self.scale
        limit=7.5 if self.cave else .45
        return scale if scale<=limit else limit*(1+math.log(scale/limit))

    def label(self,text,x,y,color="#f7fcff",size=12):
        """Ortsangaben erst zeichnen, wenn alle Figuren und Gebäude platziert sind."""
        rect=pg.Rect((0,0),font(size,True).size(text)).inflate(16,8)
        rect.center=(x,y)
        if self.bounds.contains(rect):
            self.labels.append((text,rect,color,size))

    def person_at(self,point):
        """Auf die sichtbare Figur oder ihr Namensschild klicken."""
        for box,person in reversed(self.person_boxes):
            if box.collidepoint(point):
                return person
        return None

    def body_at(self,point):
        return next((body for rect,body in reversed(self.body_boxes) if rect.collidepoint(point)),None)

    def grave_at(self,point):
        return next((grave for rect,grave in reversed(self.grave_boxes) if rect.collidepoint(point)),None)

    def menu_at(self,point):
        """Treffer am gezeichneten Objekt, unabhängig von Zoom und Kartenausschnitt."""
        for rect,boat in reversed(self.boat_boxes):
            if boat.large and rect.collidepoint(point):
                mask=self.ship_masks.get(boat)
                if mask is None or mask.get_at((point[0]-rect.x,point[1]-rect.y)):
                    return "Schiff"
        for rect,cmd in reversed(self.menu_boxes):
            if rect.collidepoint(point):
                return cmd

    def boat_at(self,point):
        crew=self.person_at(point)
        if crew and crew.boat:
            return crew.boat
        for rect,boat in reversed(self.boat_boxes):
            if rect.collidepoint(point):
                mask=self.ship_masks.get(boat)
                if mask is None or mask.get_at((int(point[0])-rect.x,int(point[1])-rect.y)):
                    return boat
        return None

    def guard_at(self,point):
        return next((guard for rect,guard in reversed(self.guard_boxes) if rect.collidepoint(point)),None)

    def wolf_at(self,point):
        return next((wolf for rect,wolf in reversed(self.wolf_boxes) if rect.collidepoint(point)),None)

    def horse_at(self,point):
        return next((horse for rect,horse in reversed(self.horse_boxes) if rect.collidepoint(point)),None)

    def _place(self,depth,surface,rect,canopy=False):
        if self.bounds.colliderect(rect):
            self._scene.append((depth,surface,rect,canopy))

    def _paint_scene(self,screen,chosen):
        """Alle Füße und Stämme auf derselben Bodenlinie vergleichen."""
        selected=next((r for r,p in self.person_boxes if p is chosen),None)
        batch=[]
        for depth,img,rect,canopy in sorted(self._scene,key=lambda item:item[0]):
            if canopy and selected and rect.colliderect(selected) and depth>=selected.bottom:
                # Nur die Krone über der ausgewählten Figur etwas durchsichtig machen.
                img=img.copy()
                img.set_alpha(126)
            batch.append((img,rect))
        screen.blits(batch,doreturn=False)
        self._scene.clear()

    def ledge_at(self,point):
        if self.cave or not self.bounds.collidepoint(point):
            return None
        x,y=self.meters(point)
        if ROCK.contains((x,y)):
            return ROCK
        if CLIFF.contains((x-OFFSET,y)):
            return CLIFF

    def house_at(self, point):
        return next((house for rect, house in reversed(self.house_boxes) if rect.collidepoint(point)), None)

    def pixel(self, pos):
        return (round(self.bounds.centerx + (pos[0] + (OFFSET if self.forest else 0) - self.focus.x) * self.scale),
                round(self.bounds.centery + (pos[1] - self.focus.y) * self.scale))

    def meters(self, pos):
        return (self.focus.x + (pos[0] - self.bounds.centerx) / self.scale,
                self.focus.y + (pos[1] - self.bounds.centery) / self.scale)

    def home(self):
        self.zoom = 1.0
        self._transition=None
        self.globe = orbit.Globe()
        self._orbit_key=None
        self._orbit_image=None
        self.focus.update(0 if self.cave else orbit.HOME_X, 0)

    @property
    def orbit(self):
        return not self.cave and self.zoom<1

    @property
    def display_zoom(self):
        if not self.orbit or not self._transition or self._transition[1]!=self.zoom:
            return self.zoom
        start,target,elapsed=self._transition
        duration=.10+min(.81,.14*abs(math.log(target/start)))
        return start*(target/start)**orbit.blend(0,duration,elapsed)

    def advance_zoom(self,dt):
        if self._transition:
            previous=self.display_zoom
            start,target,elapsed=self._transition
            self._transition=(start,target,elapsed+dt)
            if not self.orbit or math.isclose(self.display_zoom,target):
                self._transition=None
            if self.orbit:
                orbit.zoom_center(self,previous,self.display_zoom,self._pivot)
                self.sync_focus()

    def sync_focus(self):
        self.focus.update(orbit.HOME_X+self.globe.lon*orbit.WORLD_RADIUS,
                          -self.globe.lat*orbit.WORLD_RADIUS)

    @property
    def open_sea(self):
        return (not self.cave and
                (abs(self.focus.x-orbit.HOME_X)>2800+self.bounds.w/(2*self.scale)
                 or abs(self.focus.y)>1600+self.bounds.h/(2*self.scale)))

    def coordinates(self,point):
        lon=math.degrees((point[0]-orbit.HOME_X)/orbit.WORLD_RADIUS)
        lat=math.degrees(-point[1]/orbit.WORLD_RADIUS)
        if abs(lat)>90:
            lat=math.copysign(180-abs(lat),lat)
            lon=math.remainder(lon+180,360)
        coords=f"{abs(lat):.3f}° {'N' if lat>=0 else 'S'}   {abs(lon):.3f}° {'O' if lon>=0 else 'W'}"
        return coords.replace(".",",")

    def ocean_label(self):
        bio=festland.biome(*self.focus)
        name="Fjordland · "+festland.NAMEN[bio] if bio else "Ozean"
        return name+" · "+self.coordinates(self.focus)+" · Pos1 zu den Inseln"

    def pan(self,dx,dy):
        """Kamera um Bildschirmpixel verschieben, unabhängig von der Spielzeit."""
        if self.orbit:
            self.globe.target=self.globe.flight=self.globe.grab=None
            self.globe.quality_delay=.14
            self.globe.shift(dx,dy,orbit.radius(self),self.display_zoom>=orbit.FLAT_ZOOM)
            self.sync_focus()
        else:
            self.focus+=pg.Vector2(dx,dy)/self.scale
            self.clamp()

    def zoom_at(self, factor, mouse):
        if self.cave:
            fixed=self.meters(mouse)
            self.zoom=min(12.,max(1.,self.zoom*factor))
            self.focus+=pg.Vector2(fixed)-self.meters(mouse)
            if self.zoom==1:
                self.home()
            self.clamp()
            return
        target=orbit.zoom_step(self.zoom,factor)
        if target==self.zoom:
            return
        start=self.display_zoom
        if self.orbit and math.dist(mouse,self.bounds.center)>=orbit.radius(self):
            mouse=self.bounds.center
        if not self.orbit:
            self.globe.lon=(self.focus.x-orbit.HOME_X)/orbit.WORLD_RADIUS
            self.globe.lat=-self.focus.y/orbit.WORLD_RADIUS
        elif 1<=target<=1.25:
            target=1.
        self.globe.target=self.globe.flight=self.globe.grab=None
        self._transition=None
        self.zoom=target
        if self.orbit:
            self._pivot=tuple(mouse)
            self._transition=(min(1.,start),target,0.)
        else:
            self.globe.menu=False
            self._orbit_key=self._orbit_image=None
        orbit.zoom_center(self,start,self.display_zoom,mouse)
        self.sync_focus()

    def clamp(self):
        if self.cave:
            edge=hoehle.EDGE
            self.focus.x=min(edge,max(-edge,self.focus.x))
            self.focus.y=min(edge,max(-edge,self.focus.y))
        else:
            circumference=math.tau*orbit.WORLD_RADIUS
            self.focus.x=orbit.HOME_X+math.remainder(self.focus.x-orbit.HOME_X,circumference)
            self.focus.y=math.remainder(self.focus.y,circumference)

    def look_below(self, depth=0, pos=None):
        self.cave=True
        self.forest=False
        self.depth=depth
        self.zoom=4.0 if not depth else 9.0
        self.focus.update(pos or hoehle.ENTRY)
        if not depth:
            # Unterhalb der Treppe bleibt Platz für die erste Ader und ihren Fortschritt.
            self.focus.y-=2

    def rock_image(self, floor):
        """Die Grafik verwendet dieselbe Lichtkarte wie die Wegsuche."""
        key=(floor, floor.revision)
        if self.mine_key!=key:
            self.mine_key=key
            side=hoehle.EDGE*2
            image=sprite("solid" if floor.depth else "underground").convert()
            for x,y in floor.dug:
                patch=pg.Rect((x+hoehle.EDGE-4)*2,(y+hoehle.EDGE-4)*2,16,16)
                if floor.depth:
                    image.blit(sprite("floor"),patch,patch)
                else:
                    for j in range(patch.top,patch.bottom,2):
                        for i in range(patch.left,patch.right,2):
                            if hoehle.FELDER[(j//2)*side+i//2]==0:
                                image.blit(sprite("floor"),(i,j),(i,j,2,2))
            # Helle Abbruchkanten machen die Stellen sichtbar, an denen gegraben werden kann.
            for i,value in enumerate(floor.light):
                if value and floor.cells[i]==0:
                    x,y=2*(i%side),2*(i//side)
                    image.fill(("#cca584","#e2bf8e","#907767")[(x+y*5)%3],(x,y,2,2))
                    if floor.depth:
                        for delta,dx,dy in ((1,1,0),(-1,-1,0),(side,0,1),(-side,0,-1)):
                            if floor.cells[i+delta]==1:
                                d=((i*317)^(i//side*73))%9
                                image.fill("#3b3038",(x+dx*2,y+dy*2,2,2))
                                image.fill(("#6b5551","#887065","#56474f")[d%3],
                                           (x+dx*3,y+dy*3,2+abs(dx)*d,2+abs(dy)*d))
            shade=pg.image.frombytes(floor.light,(side,side),"P")
            palette=[(0,0,0)]
            for i in range(1,256):
                intensity=(i/255)**.58
                palette.append((min(255,round(323*intensity)),round(245*intensity),round(196*intensity)))
            shade.set_palette(palette)
            for tx,ty in floor.torches:
                pos=(round((tx+hoehle.EDGE)*2),round((ty+hoehle.EDGE)*2))
                halo=pg.Surface((132,132))
                for r in range(66,0,-2):
                    f=(1-r/66)**2
                    pg.draw.circle(halo,(int(124*f),int(53*f),int(9*f)),(66,66),r)
                image.blit(halo,(pos[0]-66,pos[1]-66),special_flags=pg.BLEND_RGB_ADD)
            image.blit(pg.transform.scale(shade.convert(),image.size),(0,0),special_flags=pg.BLEND_RGB_MULT)
            self.rock_map=image
        return self.rock_map

    def lamp(self,screen,pos,t,underground):
        x,y=self.pixel(pos)
        size=max(5,round((3 if underground else 40)*self.icon_scale))
        if not self.bounds.inflate(2*size,2*size).collidepoint(x,y):
            return
        if underground:
            x+=round(size*.76)
        else:
            glow=pg.Surface((size*4,size*4),pg.SRCALPHA)
            for i in range(16,0,-1):
                pg.draw.circle(glow,(255,164,50,5*(17-i)),(size*2,size*2),i*size//8)
            screen.blit(glow,(x-size*2,y-size*2))
        icon(screen,"torch"+str(int(t*5)%2),(x,y-size*.34),size)

    def ladder_at(self,point):
        for box,action,pos in reversed(self.ladders):
            if box.collidepoint(point):
                return action,pos
        return None

    def ore_at(self,point):
        for box,node in reversed(self.ore_boxes):
            if box.collidepoint(point) and not node.depleted:
                return node
        return None

    def deposits(self,screen,world):
        """Nur beleuchtete Funde zeichnen. Die Anzeige folgt dem Restvorrat."""
        workers={id(p.target):p for p in world.people if p.cave and p.depth==self.depth
                 and p.needs.alive and p.task=="Fund" and p.work}
        miners={p.pos for p in world.people if p.cave and p.depth==self.depth and p.needs.alive}
        unit=self.icon_scale
        labels=[]
        for node in world.exposed(self.depth):
            x,y=self.pixel(node.pos)
            if not self.bounds.inflate(240,260).collidepoint(x,y):
                continue
            worker=workers.get(id(node))
            kind=node.kind
            if kind in ORE_COLORS:
                count=node.remaining
                width=max(5,round((3.5+count*.85)*unit))
                art=ore_sprite(kind,count,node.vein,width)
                rect=art.get_rect(center=(x,y))
                if node.pos in miners:
                    rect.top=y+2
                screen.blit(art,rect)
                self.ore_boxes.append((rect.inflate(2,2),node))
                bottom=rect.bottom
                text=f"{kind} ×{count}"
                color=ORE_COLORS[kind][4]
            else:
                bottom=y
                text=kind
                color="#ebeee5"
            if unit>=5 or (worker and unit>=4):
                labels.append((node,worker,x,bottom,text,color))

        # Bei dichter Belegung bleiben arbeitende Figuren und ihre Fortschritte sichtbar.
        used=[r for r,node in self.ore_boxes]
        size=round(5.5*unit)
        for pos in miners:
            x,y=self.pixel(pos)
            used.append(pg.Rect(x-size//2,y-size-22,size,size+22))
        for node,worker,x,bottom,text,color in sorted(labels,key=lambda entry:entry[1] is None):
            glyphs=font(min(13,9+round(unit*.4)),True).render(text,True,color)
            rect=glyphs.get_rect(midtop=(x,bottom+5)).inflate(12,6)
            if worker:
                rect.height+=6
            elif rect.collidelist(used)>=0:
                continue
            used.append(rect)
            pg.draw.rect(screen,"#13313a",rect,border_radius=5)
            screen.blit(glyphs,(rect.left+6,rect.top+3))
            if worker:
                progress=1-worker.work/world.mining_duration(worker,"Fund",node)
                line=pg.Rect(rect.x+5,rect.bottom-7,rect.width-10,4)
                pg.draw.rect(screen,"#42606b",line,border_radius=2)
                line.width=round(line.width*max(0,min(1,progress)))
                pg.draw.rect(screen,"#69e5bd",line,border_radius=2)
            if node.kind in ORE_COLORS:
                self.ore_boxes.append((rect,node))

    def tunnels(self,screen,world,t,chosen):
        floor=world.mine.floors[self.depth]
        unit=self.icon_scale
        if self.depth==0 and unit>=4:
            x,y=self.pixel(hoehle.ENTRY)
            nearby=any(p.cave and p.depth==0 and p.needs.alive and
                       math.dist(self.pixel(p.pos),(x,y))<125 for p in world.people)
            badge(screen,"Ausgang",x-round(11*unit) if nearby else x,y+round(3*unit),"#ffde8c",12)
        for pt in floor.torches:
            self.lamp(screen,pt,t,True)
        self.deposits(screen,world)
        self.remains(screen,world)
        draw_ground(screen,self,world)
        self.figures(screen,world,t,chosen)
        # Schacht und Rückweg können am gleichen Punkt liegen. Beide bleiben anklickbar.
        size=max(10,round(3.9*unit))
        for spots,ico,action,side in ((floor.up,"climb","Hinauf",-1),(floor.down,"ladder","Hinab",1)):
            for pt in sorted(spots):
                x,y=self.pixel(pt)
                rect=pg.Rect(0,0,size,size)
                rect.center=(x+side*(size//2+max(2,round(unit))),y)
                if not self.bounds.colliderect(rect):
                    continue
                pg.draw.line(screen,"#ffcf77",(x,y),rect.center,1 if size<20 else 2)
                pg.draw.rect(screen,"#112b34",rect,border_radius=size//6)
                pg.draw.rect(screen,"#ffcf77",rect,1,border_radius=size//6)
                icon(screen,ico,rect.center,size-2 if size<20 else size-4)
                self.ladders.append((rect,action,pt))
        if chosen.cave and chosen.depth==self.depth and chosen.task=="Wand":
            rect=pg.Rect(0,0,round(8*self.scale),round(8*self.scale))
            rect.center=self.pixel(chosen.target)
            pg.draw.rect(screen,"#fcbf65",rect,2)
            icon(screen,"pick",rect.center,round(3*unit))

    def _bodenobjekte(self,world,origin):
        """Freizuhaltende Flächen im sichtbaren Kartenausschnitt."""
        if self.cave or self.forest:
            return []
        rects=[]
        for pt,width in ((world.fire_pos,74 if world.oven else 54),
                         (world.cookfire,54),(world.chest_pos,48),(world.forge,96)):
            if pt is not None:
                x,y=pg.Vector2(self.pixel(pt))-origin
                size=max(6,round(width*self.icon_scale))
                box=pg.Rect(0,0,size,size)
                box.midbottom=(x,y+size//4)
                rects.append(box)
        return rects

    def draw_base(self, screen, world):
        """Beim Zoomen wird nur der sichtbare Kartenausschnitt vergrößert."""
        season = 'underground' if self.cave else SEASONS[world.date[3]]
        edge = hoehle.EDGE if self.cave else waldinsel.EDGE if self.forest else MAP_EDGE
        texture="forest_"+season if self.forest else season
        floor = world.mine.floors[self.depth] if self.cave else None
        key = (self.bounds.size, self.pixel((0, 0)), self.zoom, texture, world.revision,
               (floor, floor.revision) if floor else None,
               world.fire_pos,world.cookfire,world.oven,world.chest_pos,world.forge)
        cache=self.layers.get(self.forest)
        if not cache or key!=cache[0]:
            area = self.bounds
            layer = pg.Surface(area.size, pg.SRCALPHA if self.forest else 0)
            if not self.forest:
                layer.fill("#000000" if self.cave else SEA)
            origin = pg.Vector2(area.topleft)
            image = self.rock_image(floor) if self.cave else sprite(texture)
            pixels = 2 * edge * self.scale
            rect = pg.Rect(pg.Vector2(self.pixel((-edge, -edge))) - origin, (round(pixels), round(pixels)))
            visible = rect.clip(layer.get_rect())
            if visible.width > 0 and visible.height > 0:
                ratio = image.width / pixels
                part = pg.Rect(round((visible.x - rect.x) * ratio), round((visible.y - rect.y) * ratio),
                               max(1, round(visible.w*ratio)), max(1, round(visible.h*ratio)))
                part = part.clip(image.get_rect())
                if part.width and part.height:
                    layer.blit(pg.transform.scale(image.subsurface(part), visible.size), visible)
            foreground=[]
            details=[]
            pieces = [] if self.cave or self.forest else world.decor.copy()
            if not self.cave and not self.forest:
                pieces.extend((*pt,"reeds",1.02) for pt in world.reeds)
                pieces.extend((*pt,"flowers",.34) for pt in world.flowers)
            nodes = world.exposed(self.depth) if self.cave else world.forest_nodes if self.forest else world.nodes
            for node in nodes:
                if self.cave and node.kind in ORE_COLORS:
                    continue
                if node.kind=="Beeren" and node.depleted:
                    pieces.append((*node.pos, "bush", node.factor))
                if node.cave==self.cave and (not node.depleted or node.stump_until>world.time):
                    pieces.append((*node.pos, "stump" if node.depleted else node.name, node.factor))
            unit=self.icon_scale
            frei=self._bodenobjekte(world,origin)
            staemme=[]
            buesche=[]
            reste=[]
            for x,y,name,factor in sorted(pieces,key=lambda pt:pt[1]):
                point = pg.Vector2(self.pixel((x, y))) - origin
                if name.startswith("tree") and season!="spring":
                    name += "_" + season
                base = sprite(name)
                mult = .24 if self.cave else (1.54 if name.startswith("tree") else 1.38)
                size = max(4, round(base.width * factor * mult * unit))
                if name.startswith("tree"):
                    # Der sichtbare Stamm ist etwa ein Sechstel der Baumkrone.
                    size=max(size,round(10*TREE[0]*factor*self.scale))
                rect=pg.Rect(0,0,size,round(size*base.height/base.width))
                rect.midbottom=point
                if not rect.colliderect(layer.get_rect()):
                    continue
                if name=="stump":
                    reste.append((base,rect))
                    continue
                if not self.cave and name in ("bush","berries","rock"):
                    buesche.append((base,rect))
                    continue
                surface=pg.transform.scale(base,rect.size)
                if name.startswith("tree"):
                    fuss=pg.Rect(0,0,max(3,round(size*.43)),max(3,round(rect.h*.30)))
                    fuss.midbottom=rect.midbottom
                    staemme.append(fuss)
                    foreground.append((surface,rect,True))
                else:
                    details.append((surface,rect.move(area.topleft)))
            # Steine und Büsche behalten ihren Standort. Bei engen Abständen
            # verkleinern wir beide, damit keiner seinen Nachbarn verdeckt.
            if buesche:
                orte=[r.midbottom for _,r in buesche]
                for i,(base,r) in enumerate(buesche):
                    x,y=orte[i]
                    breite=r.w
                    for j,(u,v) in enumerate(orte):
                        if i!=j and abs(u-x)<breite and abs(v-y)<r.h:
                            breite=min(breite,max(abs(u-x)-1,int(.9*abs(v-y))))
                    for fuss in staemme+frei:
                        if r.colliderect(fuss):
                            breite=min(breite,max(2*(abs(fuss.centerx-x)-fuss.w//2-1),y-fuss.bottom-1))
                    if breite<r.w:
                        breite=max(4,r.w//2,breite)
                        r.size=breite,max(3,round(breite*base.height/base.width))
                        r.midbottom=(x,y)
                    # Nur das Bild etwas neben den Stamm setzen, wenn der
                    # Rohstoff sonst selbst in der Nahansicht verdeckt wäre.
                    for fuss in staemme:
                        if r.colliderect(fuss):
                            links=r.copy()
                            rechts=r.copy()
                            links.right=fuss.left-2
                            rechts.left=fuss.right+2
                            for platz in sorted((links,rechts),key=lambda q: abs(q.centerx-x)):
                                if (abs(platz.centerx-x)<=fuss.w and platz.collidelist(frei)==-1
                                        and platz.collidelist(staemme)==-1):
                                    r=platz
                                    break
                    foreground.append((pg.transform.scale(base,r.size),r,False))
                    frei.append(r)
            frei.extend(staemme)
            for base,r in reste:
                # Ein Stumpf ist kein Rohstoff. Auf bebautem oder zu dicht
                # bewachsenem Boden entfällt er, ohne den Baum zurückzusetzen.
                if r.collidelist(frei)==-1:
                    details.append((pg.transform.scale(base,r.size),r.move(area.topleft)))
                    frei.append(r)
            if not self.cave and not self.forest:
                pt=pg.Vector2(self.pixel(CAVE))-origin
                item=sprite("cave",round(164*unit))
                details.append((item,item.get_rect(midbottom=(pt.x,pt.y+item.height*.15)).move(area.topleft)))
            self.layers[self.forest]=(key,layer,foreground,details)
        _,ground,trees,details=self.layers[self.forest]
        screen.blit(ground,self.bounds)
        if not self.cave:
            self.trail_layer.draw(screen,self,world,"Waldinsel" if self.forest else "Mutterinsel",season)
        screen.blits(details,doreturn=False)
        for surface,local,canopy in trees:
            rect=local.move(self.bounds.topleft)
            self._place(rect.bottom,surface,rect,canopy)

    def breach(self,screen,point,fraction,species,left):
        """Kurzer Sprung mit Wellenringen an den beiden Kontaktpunkten."""
        size=max(5,round((84 if species=="shark" else 38)*self.icon_scale))
        x,y=self.pixel(point)
        if not self.bounds.inflate(4*size,4*size).collidepoint(x,y):
            return
        sign=-1 if left else 1
        u=min(1,fraction/.8)
        height=4*u*(1-u)
        for when,side in ((0,-1),(.8,1)):
            age=(fraction-when)*5
            if 0<=age<1:
                cx=x+sign*size*.62*side
                r=max(3,round(size*(.28+age*.53)))
                pg.draw.ellipse(screen,"#76dbd9",(cx-r,y-r//4,2*r,max(2,r//2)),1)
                for i in (-2,-1,1,2):
                    dx=i*r*.4
                    dy=r*(3-abs(i))*age*(1-age)
                    pg.draw.circle(screen,"#c4f9ef",(cx+dx,y-dy),max(1,size//31))
        if u<1:
            art=sprite(species+str(int(u*5)%2),size)
            art=pg.transform.rotate(art,(1-2*u)*(23 if species=="shark" else 53))
            if left:
                art=pg.transform.flip(art,True,False)
            a=x+sign*(u-.5)*size*1.24
            b=y+size*(.32-height*(.64 if species=="shark" else 1.15))
            old=screen.get_clip()
            screen.set_clip(old.clip((old.left,old.top,old.width,max(0,y-old.top+1))))
            screen.blit(art,art.get_rect(center=(a,b)))
            screen.set_clip(old)

    def waves(self,screen,t,scale):
        """Ortsfeste Wellen, beim Zoomen allmählich feinere Kämme einblenden."""
        b=self.bounds
        level=math.log2(1024/scale)
        fraction=level-math.floor(level)
        fade=orbit.blend(.15,.55,self.display_zoom)
        for i,weight in enumerate((1-fraction,fraction)):
            if weight*fade<.03:
                continue
            span=2**(math.floor(level)+i)*scale
            dx=b.centerx-self.focus.x*scale
            dy=b.centery-self.focus.y*scale
            for u,v,angle,width in self.swells:
                phase=t*.7+angle
                size=width*span/1024
                x0=round((u*span+dx+size*.22*math.sin(phase)+45)%span)-45
                y0=round((v*span+dy+5)%span)-5
                tone=weight*fade*(.65+.35*math.sin(2*phase))
                light=(20+round(48*tone),102+round(67*tone),129+round(60*tone))
                dark=(20-round(7*tone),102-round(15*tone),129-round(11*tone))
                for x in range(x0,b.right,round(span)):
                    for y in range(y0,b.bottom,round(span)):
                        if math.hypot(self.focus.x+(x-b.centerx)/scale,self.focus.y+(y-b.centery)/scale)<1100:
                            continue
                        pg.draw.line(screen,dark,(x+3,y+3),(x+size+2,y+3),2)
                        pg.draw.lines(screen,light,False,[(x,y+1),(x+size*.36,y),(x+size,y)],2)
                        if width>10:
                            pg.draw.line(screen,light,(x+size*.65,y+5),(x+size*1.35,y+5))

    def ocean(self, screen, t):
        self.waves(screen,t,self.scale)
        # Die Sprünge verbrauchen keine Zufallszahlen der Spielwelt.
        jump=int(t//5.7)
        age=t%5.7-2.8
        if 0<=age<1.25:
            turn=.34+jump*2.39996
            r=coast(turn)+91+(jump*103%166)
            pt=math.cos(turn)*r,math.sin(turn)*r
            if terrain(*pt)=="Meer" and not waldinsel.land(pt[0]-OFFSET,pt[1]):
                self.breach(screen,pt,age/1.25,"fish",jump%2==1)
        if self.show_risk:
            if not self.risk_line:
                angles = [i*math.tau/360 for i in range(361)]
                self.risk_line = [(math.cos(a)*shark_radius(a),math.sin(a)*shark_radius(a)) for a in angles]
            for i in range(0,360,4):
                pg.draw.lines(screen,"#ff786b",False,[self.pixel(pt) for pt in self.risk_line[i:i+3]],2)

    @property
    def pen_scale(self):
        # Ein Platz pro Quadratmeter. Auch die Tiere im Gatter benutzen
        # diesen Symbolmaßstab, damit sie sich nicht gegenseitig verdecken.
        return max(self.scale,38*self.icon_scale)

    def village(self,screen,world):
        unit=self.icon_scale
        def place(pt,name,w,footprint=HOUSE,menu=None):
            rx,_=BUILDINGS.get("oven" if name=="kiln" else name,footprint)
            # Im Überblick bleiben Gebäude erkennbar. Aus der Nähe bestimmt
            # ihr tatsächlicher Grundriss die Breite, die Tür steht am Südrand.
            width=max(round(w*unit*.60),round(2.35*rx*self.scale))
            img=sprite(name,width)
            x,y=self.pixel(pt)
            rect=img.get_rect(midbottom=(x,y+img.height*.12))
            self._place(y,img,rect)
            self.structures.append(rect)
            if menu:
                hit=rect.inflate(max(0,20-rect.w),max(0,20-rect.h))
                self.menu_boxes.append((hit,menu))
            return rect.bottom+12
        for name,spots,width,label in (("tower",world.towers,99,"Aussichtsturm"),
                ("well",world.wells,66,"Brunnen"),("igloo",world.igloos,81,"Iglu"),
                ("mill",[world.mill] if world.mill else [],62,"Mühle")):
            for pt in spots:
                bottom=place(pt,name,width)
                if self.show_places or unit>=.9:
                    self.label(label,self.pixel(pt)[0],bottom,"#d4eee5")
        yard=world.werft
        if yard.maschine:
            bottom=place(yard.maschine,"sewing",54)
            if self.show_places or unit>=.9:
                self.label("Nähmaschine",self.pixel(yard.maschine)[0],bottom,"#ffdd8e")
        if yard.pos:
            # Der Liegeplatz ist 42 m westlich. Die Werft steht landeinwärts.
            built=any(b.large for b in world.boats)
            stage=0 if built else int(yard.holz>0)+int(yard.holz>=HOLZ)+int(yard.stoff>=STOFF//2)
            pt=(yard.pos[0]+8,yard.pos[1])
            bottom=place(pt,"shipyard"+str(stage),52,(13.5,8),"Werft")
            if self.show_places or unit>=.9:
                title="Werft" if built else f"Werft · {yard.holz}/{HOLZ} Holz · {yard.stoff}/{STOFF} Stoff"
                self.label(title,self.pixel(pt)[0],bottom,"#ffdd8e")
        for pt in world.wild_corn:
            x,y=self.pixel(pt)
            icon(screen,"corn",(x,y),max(4,round(29*unit)))
            if self.show_places or unit>=.9:
                self.label("Wildmais",x,y+round(17*unit)+10,"#ffdd8e")
        labelled=set()
        for field in world.fields:
            x,y=self.pixel(field.pos)
            size=max(2,min(round(30*unit),round(6*self.scale)))
            pg.draw.rect(screen,"#7f482d",(x-size//2,y-size//3,size,2*size//3),border_radius=3)
            if field.ripe<=world.time:
                icon(screen,"corn" if field.crop=="Mais" else "wheat",(x,y-size//3),size)
            else:
                for i in range(-1,2):
                    for j in range(-1,2):
                        point=(x+i*size//4,y+j*size//5)
                        pg.draw.line(screen,"#b6d84e",point,(point[0]+1,point[1]-size//6),max(1,size//12))
            key=field.crop,field.ripe
            if unit>=.9 and key not in labelled and self.bounds.collidepoint(x,y):
                labelled.add(key)
                self.label(field.crop+" reif" if field.ripe<=world.time else
                      f"{field.crop} · {math.ceil((field.ripe-world.time)/1740)} Tage",x,y+size//3+14,"#ffdd8e")
        if world.oven:
            place(world.fire_pos,"kiln",74)
        if world.forge:
            bottom=place(world.forge,"forge",96)
            if self.show_places or unit>=.9:
                self.label("Schmiede",self.pixel(world.forge)[0],bottom,"#ffcc7b")
        if world.chest_pos:
            bottom=place(world.chest_pos,"chest",48,menu="Inventar Kiste")
            if self.show_places:
                self.label("Kiste",self.pixel(world.chest_pos)[0],bottom)
        if world.ki and (world.bauwahl or world.bauplatz):
            orte={"Bauplatz":world.bauplatz} if world.bauplatz else world.bauwahl
            farbe="#76ffcd" if world.bauplatz else "#ffda84"
            for name,ort in orte.items():
                x,y=self.pixel(ort)
                breite,hoehe=(max(4,round(radius*2*self.scale)) for radius in HOUSE)
                grund=pg.Rect(x-breite//2,y-hoehe,breite,hoehe)
                if not grund.colliderect(self.bounds):
                    continue
                pg.draw.rect(screen,"#203134",grund,3)
                pg.draw.rect(screen,farbe,grund,1)
                if self.show_places or unit>=.9:
                    self.label(name,x,y+14,farbe)
        for h in world.houses:
            if h.ready(world.time):
                name="thatch" if h.roof=="Schilf" else "house"
                bottom=place(h.pos,name+("_open" if h.opened else ""),107)
            elif not h.roof:
                bottom=place(h.pos,"ruin",107)
            else:
                bottom=place(h.pos,"building",95)
            click = self.structures[-1].copy()
            padding = round(click.height * (.23 if not h.roof else .05))
            click.y += padding
            click.height -= padding
            self.house_boxes.append((click, h))
            if self.show_places or unit>=.9:
                x,y=self.pixel(h.pos)
                label=(h.owner+" · "+("offen" if h.opened else "zu")) if h.ready(world.time) else "Noch "+str(math.ceil((h.finished-world.time)/1740))+" Tage"
                if not h.roof:
                    label="Dach kaputt"
                elif unit>1.15 and h.ready(world.time) and h.expires:
                    label+=f" · {h.roof} · {math.ceil((h.expires-world.time)/1740)} T."
                if h.inside:
                    label+=f" · {len(h.inside)} im Haus"
                self.label(label,x,bottom,"#ffe5ac")
        from gatterui import draw_fences
        draw_fences(self,screen,world)

    def climate(self, screen, world, t):
        b = self.bounds
        unit=self.icon_scale
        name, progress = phase(world.time)
        dark = {"Sonnenaufgang": 1-progress, "Tag": 0, "Abend": progress, "Nacht": 1}[name]
        overlay = pg.Surface(b.size, pg.SRCALPHA)
        if world.weather != "Sonnig":
            overlay.fill((28, 54, 84, 55 if world.weather == "Bewölkt" else 86))
            for u, v, radius in self.clouds:
                x = (b.w + 420) * ((u + t*.014) % 1) - 210
                for offset, size in [(-1,.8), (0,1.3), (1.2,.9)]:
                    a = pg.Rect(0,0,radius*size*2,radius*size)
                    a.center = (x + offset * radius, b.h*v)
                    pg.draw.ellipse(overlay, (26,48,74,83 if world.weather == "Bewölkt" else 100), a)
            screen.blit(overlay, b)
        if dark > 0:
            overlay.fill((10,20,65, round(158*dark)))
            screen.blit(overlay,b)
            if name != "Nacht":
                overlay.fill((255,137,55, round(75*math.sin(progress*math.pi))))
                screen.blit(overlay,b)
        for pt in (world.fire_pos,world.cookfire):
            if not pt:
                continue
            x,y=self.pixel(pt)
            if world.fire and dark>.1:
                radius=round(120*unit)
                light=pg.Surface((2*radius,2*radius),pg.SRCALPHA)
                for i in range(10,0,-1):
                    pg.draw.circle(light,(255,156,56,round(dark*(118-11*i))),(radius,radius),radius*i//10)
                screen.blit(light,(x-radius,y-radius))
            oven=world.oven and pt==world.fire_pos
            if not oven or world.fire:
                size=round((23 if oven else 54)*unit)
                icon(screen,"fire"+str(int(t*5)%3) if world.fire else "fire_off",(x,y-size//3),size)
                if pt==world.cookfire:
                    icon(screen,"kettle",(x,y-size*2//3),max(5,size//2))
        for fire in world.fires:
            x,y=self.pixel(global_pos(fire.pos,fire.forest))
            size=round(74*unit)
            for i,dx in enumerate((-.3,.3,0)):
                icon(screen,"fire"+str((int(t*6)+i)%3),(x+int(dx*size),y-int(.3*size)),size)
            self.label("Brand!",x,y-size,"#ff876d")
        for torch in world.torches:
            self.lamp(screen,torch,t,False)
        if self.flash>0:
            overlay.fill((197,216,255,int(90*self.flash)))
            screen.blit(overlay,b)
        if world.weather=="Schnee":
            for i in range(310):
                x=b.left+(239*i+10*math.sin(i+t)+t*18)%b.w
                y=b.top+(i*479+(38+i%35)*t+i*i)%b.h
                pg.draw.circle(screen,"#f4fcff",(x,y),1+i%2)
        if world.weather in ("Regen","Gewitter"):
            for i in range(280):
                x = b.left + (239*i - t*170) % b.w
                y = b.top + (i*479 + 600*t + i*i) % b.h
                pg.draw.line(screen, "#a9d2dc", (x,y), (x-3, y+9))

    def _figure_positions(self,world,width,chosen=None):
        """Mehrere Figuren am gleichen Ort zu kleinen, einzeln anklickbaren Gruppen anordnen."""
        groups=[]
        engaged=set()
        for p in world.people:
            if not p.needs.alive or p.cave!=self.cave or p.inside:
                continue
            if self.cave and (p.depth!=self.depth or not world.mine.floors[self.depth].lit(*p.pos)):
                continue
            if p.boat is not None:
                # Die Sitzplätze folgen dem Rumpf, auch beim Wenden und beim Inselwechsel.
                b=p.boat
                x,y=self.pixel(global_pos(b.pos,b.forest))
                hull=self._boat_size(b)
                side=(-1 if b.driver is p else 1)*(-1 if b.facing_left else 1)
                if b.large:
                    # Auf Deck sieht man die Person am Steuer und die ausgewählte
                    # Begleitung. Alle weiteren Namen stehen in der Schiffsliste.
                    guest=chosen if chosen and chosen.boat is b and chosen is not b.driver else b.passenger
                    if p is b.driver or p is guest:
                        yield x+side*round(.19*hull),y,p,max(5,round(.25*hull)),len(b.occupants)
                    continue
                if b.passenger:
                    x+=side*max(2,round(.18*hull))
                size=max(5,round(hull*(.46 if b.passenger else .57)))
                yield x,y+round(.065*hull),p,size,len(b.occupants)
                continue
            center=pg.Vector2(self.pixel(global_pos(climb_position(p),p.forest)))
            if p.task=="Angreifen" and p.target and math.dist(p.pos,p.target.pos)<=9:
                # Die Wache bleibt zwischen ihren Angreifern sichtbar, auch in der Übersicht.
                side=1 if p.target.pos in engaged else -1
                engaged.add(p.target.pos)
                center.x+=side*width*.91
            members=[p]
            while True:
                cols=math.ceil(math.sqrt(len(members)))
                rows=math.ceil(len(members)/cols)
                spacing=width*min(.84,1.8/cols)
                area=pg.Rect(0,0,spacing*cols,spacing*rows*1.08)
                area.center=center
                overlap=next((group for group in groups if area.colliderect(group[0])),None)
                if overlap is None:
                    break
                groups.remove(overlap)
                _,other,people,_=overlap
                center=center.lerp(other,len(people)/(len(people)+len(members)))
                members=people+members
            groups.append((area,center,members,spacing))
        for _,(cx,cy),members,spacing in groups:
            cols=math.ceil(math.sqrt(len(members)))
            rows=math.ceil(len(members)/cols)
            for i,p in enumerate(members):
                row,col=divmod(i,cols)
                count=min(cols,len(members)-row*cols)
                x=round(cx+(col-(count-1)/2)*spacing)
                y=round(cy+(row-(rows-1)/2)*spacing)
                size=(width if len(members)==1 else spacing)*(.78 if world.time-p.born<ADULT else 1)
                yield x,y,p,max(6,round(size)),len(members)

    def figures(self, screen, world, t, chosen):
        self.pick_points.clear()
        unit=self.icon_scale
        width=max(9,round((5.5 if self.cave else 74)*unit))
        labels=[]
        for x,y,p,size,count in self._figure_positions(world,width,chosen):
            boating=p.boat is not None
            if p is chosen and p.goal is not None and (p.manual or self.zoom > 1.2) and (not boating or p.boat.driver is p):
                route=p.task in SALVAGE
                color="#ffdb83" if route else p.color
                start=pg.Vector2(self.pixel(global_pos(p.boat.pos,p.boat.forest))) if boating else pg.Vector2(x,y)
                for pt in ([p.goal,*p.waypoints] if route else [p.goal]):
                    end=pg.Vector2(self.pixel(global_pos(pt,p.forest)))
                    line=self.bounds.clipline(start,end)
                    if line:
                        a,b=map(pg.Vector2,line)
                        steps=max(1,round(a.distance_to(b)/10))
                        for i in range(steps):
                            pg.draw.circle(screen,color,a.lerp(b,i/steps),2 if size>30 or route else 1)
                    start=end
                pg.draw.circle(screen,color,end,min(8,max(3,size//6)),2)
            frame = int(p.distance/2.5) % 2 if p.goal and not boating else 0
            if p.on_rock and p.work:
                frame = int(p.work*2) % 2
            offset = round(min(3,size*.065) * math.sin(4*t)) if p.swimming else 0
            radius=max(2,round(size*.14))
            if p is chosen and boating and p.boat.large:
                # Die Deckplanken würden den üblichen Auswahlkreis verdecken.
                base=self.pixel(p.boat.pos)[1]+round(self._boat_size(p.boat)*.18)
                pg.draw.ellipse(screen,"#fff5b4",(x-size*.47,base-radius,size*.94,2*radius+1),2 if radius>=4 else 1)
            elif p is chosen:
                pg.draw.ellipse(screen, "#fff5b4", (x-size*.47,y-radius,size*.94,2*radius+1), 2 if radius>=4 else 1)
            s = dressed(p,size,frame)
            facing=p.boat.facing_left if boating else p.facing_left
            if p.task=="Angreifen" and p.target and math.dist(p.pos,p.target.pos)<=9:
                facing=x>self.pixel(global_pos(p.target.pos,True))[0]
            if p.horse:
                step=int(p.distance*1.6)%4 if p.goal else 0
                s=ridden(dressed(p,32),round(size*1.26),step,int(p.horse.offset),facing)
            elif facing:
                s = pg.transform.flip(s, True, False)
            if p.swimming:
                s = s.subsurface((0,0,size,round(size*.66)))
                pg.draw.ellipse(screen,"#abfff2",(x-size*.4,y-radius,size*.8,2*radius+1),1)
            rect=s.get_rect(midbottom=(x,y+offset+round(size*.07)))
            if self.cave:
                screen.blit(s,rect)
            else:
                self._place(y,s,rect)
            if p.carrying:
                bundle=carried_sprite(p.carrying.sprite,size,facing)
                at=bundle.get_rect(midbottom=(x,y+round(size*.07)))
                if self.cave:
                    screen.blit(bundle,at)
                else:
                    self._place(y,bundle,at)
            self.pick_points.append((*rect.center,p))
            trim=.26 if boating else .14
            self.person_boxes.append((rect.inflate(-round(size*trim),0),p))
            if (p is chosen and (not self.cave or unit>=4)) or (self.zoom>=1.8 and size>=35 and count<=3):
                labels.append((p,rect))
        if not self.cave:
            self._paint_scene(screen,chosen)
            self.climate(screen,world,t)
        # Namensschilder erscheinen bei Platz. Die Auswahl hat Vorrang.
        used=[r for r,_ in self.person_boxes+self.ore_boxes+self.body_boxes+self.grave_boxes]
        for p,body in sorted(labels,key=lambda entry:entry[0] is not chosen):
            small=body.width<35
            size=11 if small else 13
            rect=pg.Rect((0,0),font(size,True).size(p.name)).inflate(12,5)
            rect.midbottom=(body.centerx,body.top-3)
            if p.boat:
                # Namensschilder sitzen über den Rudern, außerhalb der Gesichter.
                b=p.boat
                x,y=self.pixel(global_pos(b.pos,b.forest))
                hull=self._boat_size(b)
                clearance=round(hull*.76) if b.large else hull//2
                rect.bottom=min(rect.bottom,y-clearance-3)
                if b.passenger:
                    rect.centerx=x+(1 if body.centerx>x else -1)*max(abs(body.centerx-x),rect.width//2+3)
            if p is not chosen and rect.collidelist(used)>=0:
                continue
            if p is chosen:
                for other,_ in sorted(self.person_boxes,key=lambda pair: -pair[0].y):
                    if rect.colliderect(other):
                        rect.bottom=other.top-3
            used.append(rect)
            self.person_boxes.append((rect,p))
            badge(screen,p.name,*rect.center,p.color,size)
            if not small:
                arrow(screen,rect.centerx,rect.bottom,p.color)

    def _marker_rect(self,rect,occupied):
        """Bei mehreren Funden vom gemeinsamen Ort aus den nächsten freien Platz suchen."""
        if not self.bounds.colliderect(rect):
            return None
        if rect.collidelist(occupied)<0:
            return rect
        for radius in range(1,len(occupied)+2):
            for dx in range(radius,-radius-1,-1):
                dy=radius-abs(dx)
                for row in (dy,-dy) if dy else (0,):
                    area=rect.move(dx*rect.width,row*rect.height)
                    if self.bounds.contains(area) and area.collidelist(occupied)<0:
                        return area
        return None

    def remains(self,screen,world):
        unit=self.icon_scale
        floor=world.mine.floors[self.depth] if self.cave else None
        occupied=[r for r,_ in self.ore_boxes]
        bodies=max(11,round((6 if self.cave else 74)*unit))
        graves=max(3,round(4*unit if self.cave else 4*GRAVE[0]*self.scale))
        for objects,boxes,draw,width,rise in (
                (world.bodies,self.body_boxes,fallen_sprite,bodies,.16),
                (world.graves,self.grave_boxes,grave_sprite,graves,-.24)):
            for item in objects:
                if self.cave!=item.cave or item.carrier:
                    continue
                if floor and (self.depth!=item.depth or not floor.lit(*item.pos)):
                    continue
                x,y=self.pixel(global_pos(item.pos,item.forest))
                picture=draw(item.sprite,width,item.stocked)
                rect=picture.get_rect(center=(x,y+round(width*rise)))
                if boxes is self.body_boxes:
                    if floor and (item.pos in floor.down or item.pos in floor.up):
                        rect.top=y+max(6,round(unit*2.5))
                    rect=self._marker_rect(rect,occupied)
                if rect and self.bounds.colliderect(rect):
                    if self.cave:
                        screen.blit(picture,rect)
                    else:
                        self._place(y,picture,rect)
                    boxes.append((rect,item))
                    occupied.append(rect)

    def _boat_size(self,boat):
        # Rumpf und beide Sitzplätze verwenden denselben Maßstab.
        if boat.large:
            return max(16,round(min(156*self.icon_scale,64*self.scale)))
        size=max(10,round(min(100*self.icon_scale,40*self.scale)))
        if not boat.forest and on_reef(boat.pos):
            size=min(size,max(9,round(38*self.scale)))
        return size

    def _boat_sites(self,screen,world,chosen):
        size=max(8,round(min(16*self.scale,32*self.icon_scale)))
        for p in world.people if self.show_places else (chosen,):
            if not p or not p.needs.alive or p.task!="Boot" or not p.target:
                continue
            shore,anchor=p.target[1]
            x,y=self.pixel(global_pos(anchor,p.forest))
            flag=mooring_flag(size,p.color)
            screen.blit(flag,flag.get_rect(center=(x,y-size//5)))
            if self.show_places or size>=16:
                title="Bootsbau · "+p.name
                side=1 if anchor[0]>=shore[0] else -1
                offset=(size+font(12,True).size(title)[0])//2+12
                self.label(title,x+side*offset,y,p.color)

    def _boat(self,screen,boat,t=0):
        size=self._boat_size(boat)
        if boat.large:
            x,y=self.pixel(global_pos(boat.pos,boat.forest))
            sailing=boat.driver and (boat.driver.goal is not None or not boat.shore or boat.driver.task=="Fernfahrt")
            frame=int(t*4)%4 if sailing else -1
            rig,hull,mask=schiffgrafik.layers(size,boat.facing_left,frame)
            rect=rig.get_rect(midtop=(x,y-round(size*70/96)))
            if self.bounds.colliderect(rect):
                # Die Figuren sitzen hinter der vorderen Bordwand und vor dem Mast.
                self._place(y-1,rig,rect)
                self._place(y+1,hull,rect)
                self.boat_boxes.append((rect,boat))
                self.ship_masks[boat]=mask
                if self.show_places or self.icon_scale>=.9:
                    self.label(f"Großschiff · {len(boat.occupants)}/{boat.capacity}",x,rect.bottom+12,"#ffe5ac")
            return
        art=sprite("boat",size)
        if boat.facing_left:
            art=pg.transform.flip(art,True,False)
        rect=art.get_rect(center=self.pixel(global_pos(boat.pos,boat.forest)))
        if self.bounds.colliderect(rect):
            screen.blit(art,rect)
            self.boat_boxes.append((art.get_bounding_rect(min_alpha=96).move(rect.topleft),boat))
            if not boat.driver and self.show_places:
                self.label("Boot · 0/2",rect.centerx,rect.bottom+12,"#ffe5ac")

    def guards(self,screen,world,t):
        unit=self.icon_scale
        for g in world.guards:
            if g.hp<=0:
                continue
            x,y=self.pixel(global_pos(g.pos,True))
            size=round(53*unit)
            frame=int(t*4+g.home[0])%2 if g.goal or g.fighting or g.task=="Fällt Baum" else 0
            center=(x,y-size//3)
            self._prop("barbar"+str(frame),center,size,y,g.facing_left)
            self.guard_boxes.append((pg.Rect(x-size//2,center[1]-size//2,size,size),g))
            side=-1 if g.facing_left else 1
            item="log" if g.job=="Zum Zelt" else "axe" if g.weapon=="Axt" else "sword"
            self._prop(item,(x+side*size*.33,y-size*.34),round(size*.59),y,g.facing_left)
            if unit>=.65 or g.hp<2:
                self.health(screen,x,y+size//6,g.hp,2,depth=y)

    def volcano(self,screen,world,t):
        """Zeltlager und Dampfquelle in lokalen Koordinaten der Waldinsel."""
        unit=self.icon_scale
        for g in world.guards:
            x,y=self.pixel(g.home)
            tent=sprite("tent",max(min(round(77*unit),28),round(2.35*TENT[0]*self.scale)))
            self._place(y,tent,tent.get_rect(midbottom=(x,y+round(tent.height*.09))))
        x,y=self.pixel(waldinsel.GEYSER)
        size=round(79*unit)
        icon(screen,"geyser",(x,y-size//8),size)
        for i in range(17):
            f=(t*1.2+i/17)%1
            r=max(1,int((1-f*.68)*size*.069))
            dx=math.sin(i*19)*size*(.04+f*f*.27)
            dy=size*(f*1.35-f*f*.7)*(.75+.25*math.sin(t*2))
            pg.draw.circle(screen,("#ceffff","#67f1fd","#f8ffff")[i%3],(x+dx,y-dy),r)
        if self.show_places:
            for pt,label in ((waldinsel.VOLCANO,"Vulkan"),(waldinsel.CLIFF,"Klippe"),
                             (waldinsel.GEYSER,"Geysir"),(waldinsel.DOCK,"Steg"),
                             ((-42,235),"Zeltlager")):
                x,y=self.pixel(pt)
                self.label(label,x,y+10,"#ffe39e")

    def _prop(self,name,center,width,depth,left=False):
        img=sprite(name,max(2,width))
        if left:
            img=pg.transform.flip(img,True,False)
        self._place(depth,img,img.get_rect(center=center))

    def health(self,screen,x,y,hp,limit,maximum=None,depth=None):
        width=round(40*self.icon_scale)
        if maximum is not None:
            width=min(width,maximum)
        height=min(6,max(2,width//8))
        bar=pg.Surface((width+2,height+2))
        bar.fill("#273c40")
        bar.fill("#ff8164",(1,1,round(width*hp/limit),height))
        self._place(depth if depth is not None else y,bar,bar.get_rect(midtop=(x,y-1)))

    def render(self, screen, world, t, chosen):
        self.person_boxes.clear()
        self.body_boxes.clear()
        self.grave_boxes.clear()
        self.boat_boxes.clear()
        self.ship_masks.clear()
        self.guard_boxes.clear()
        self.wolf_boxes.clear()
        self.horse_boxes.clear()
        self._scene.clear()
        self.house_boxes.clear()
        self.menu_boxes.clear()
        self.wild_boxes=[]
        self.labels.clear()
        self.structures.clear()
        self.ladders.clear()
        self.ore_boxes.clear()
        if world.shark_attack is not self.attack:
            self.attack=world.shark_attack
            self.attack_time=t
        screen.set_clip(self.bounds)
        if self.orbit:
            self.pick_points.clear()
            draw_season=SEASONS[world.date[3]]
            orbit.draw_space(screen,self,world,sprite,draw_season,t)
            if self.display_zoom>=.30 and self.focus.x-self.bounds.w/(2*self.scale)<festland.KAP:
                from fjordgrafik import draw
                draw(screen,self,world,t)
                self._paint_scene(screen,chosen)
            screen.set_clip(None)
            return
        if self.open_sea:
            screen.fill(SEA,self.bounds)
            self.waves(screen,t,self.scale)
            if self.focus.x-self.bounds.w/(2*self.scale)<festland.KAP:
                from fjordgrafik import draw
                draw(screen,self,world,t)
            draw_ground(screen,self,world)
            for boat in world.boats:
                self._boat(screen,boat,t)
            self.remains(screen,world)
            self.figures(screen,world,t,chosen)
            for text,rect,color,size in self.labels:
                badge(screen,text,*rect.center,color,size)
            screen.set_clip(None)
            return
        self.draw_base(screen, world)
        if self.cave:
            self.tunnels(screen,world,t,chosen)
            screen.set_clip(None)
            return
        self.ocean(screen,t)
        self.forest=True
        self.draw_base(screen,world)
        self.volcano(screen,world,t)
        self.forest=False
        draw_reef(screen,self,world,t)
        draw_sand(screen,self,t)
        self.trail_layer.draw(screen,self,world,"Sandinsel",SEASONS[world.date[3]])
        if self.attack and 0<=t-self.attack_time<1.4:
            self.breach(screen,self.attack[1],(t-self.attack_time)/1.4,"shark",self.attack[1][0]>0)
        draw_ledges(screen,self,world,t,chosen)
        draw_cemeteries(screen,self,world)
        unit=self.icon_scale
        for node in world.growing:
            if unit>=.9:
                x,y=self.pixel(global_pos(node.pos,node in world.forest_nodes))
                self.label("Noch "+str(math.ceil((node.matures-world.time)/1740))+" Tage",x,y+12,"#cbef88")
        self.village(screen,world)
        draw_ground(screen,self,world)
        for i,a in enumerate(world.animals):
            if a.alive and not a.rider:
                running=a.escape and a.escape.until>world.time
                frame = int(t*(4 if running else 1.3) + i) % 2
                pos = self.pixel(a.position(world.time))
                name,width = {"Kuh":("cow",51),"Schaf":("sheep",40),"Ente":("duck",30),"Pferd":("horse",77)}[a.species]
                size = max(4,round(width * unit * (.64 if a.young else 1)))
                if a.pen and not a.pen_trip:
                    from gatterui import plot_animal
                    pos,size=plot_animal(self,a.pen,a.position(world.time),a.young)
                left=a.facing_left(world.time)
                if a.flying(world.time):
                    elapsed=flight_elapsed(a.home,world.time)
                    height=min(1,elapsed/20,(FLIGHT_SECONDS-elapsed)/20)
                    wing=round(4+4*math.cos(15*t+i))
                    duck=airborne_duck(size,wing,left)
                    shade=pg.Rect(0,0,max(4,round(size*.66)),max(2,size//6))
                    shade.center=(pos[0]+round(height*size/6),pos[1]+round((.28+.65*height)*size))
                    pg.draw.ellipse(screen,"#293e47",shade)
                    self._place(math.inf,duck,duck.get_rect(center=pos))
                    continue
                if a.species=="Pferd":
                    stride=int((8 if running else 4)*t+i)%4 if a.escape or math.dist(a.position(world.time),a.position(world.time+.5))>.15 else 0
                    img=mount(size,stride,a.saddled,int(a.offset)%3,left)
                    rect=img.get_rect(midbottom=(pos[0],pos[1]+round(size*.07)))
                    self._place(pos[1],img,rect)
                    self.horse_boxes.append((rect,a))
                elif a.species=="Ente" and a.young:
                    duck=duckling(max(6,size),frame,left)
                    self._place(pos[1],duck,duck.get_rect(center=pos))
                else:
                    center=pos if a.pen or a.species=="Ente" else (pos[0],round(pos[1]-size*.31))
                    self._prop(name+str(frame),center,size,pos[1],left)
                if running and unit>1:
                    self.label("Flieht",pos[0],pos[1]+round(size*.18)+19,"#ffe3a1")
                limit=.5 if a.young else a.adult_hp
                if a.hp<limit or self.show_places and unit>1 and not a.pen:
                    bottom=pos[1]+round(size*(.48 if a.species=="Ente" else .18))
                    self.health(screen,pos[0],bottom,a.hp,limit,size,depth=pos[1])
        self._boat_sites(screen,world,chosen)
        for boat in world.boats:
            self._boat(screen,boat,t)
        if world.drifter:
            p=world.drifter
            x,y=self.pixel(p.pos)
            size=max(10,round(65*unit))
            y+=round(min(size*.05,4)*math.sin(t*3))
            for j in (0,1):
                icon(screen,"log",(x,y+size*j//10),round(size*1.1))
            castaway=dressed(p,size)
            screen.blit(castaway,castaway.get_rect(midbottom=(x,y+size//10)))
            self.label(p.name+" · Treibgut",x,y-size-12,"#ffd375")
        for i,wolf in enumerate(world.wolves):
            x,y=self.pixel(wolf.pos)
            size=max(9,round(56*unit))
            art=wolf_sprite(size,int(t*4+i)%2,wolf.left)
            pg.draw.ellipse(screen,"#1d2634",(x-size*.32,y-size*.04,size*.64,max(2,size*.1)))
            hit=art.get_rect(center=(x,y-round(size*.26)))
            self._place(y,art,hit)
            self.wolf_boxes.append((hit.inflate(5,6),wolf))
            if wolf.hp<wolf.max_hp or unit>1:
                self.health(screen,x,hit.bottom+3,wolf.hp,wolf.max_hp,size,depth=y)
            if unit>.9:
                self.label(wolf.label,x,hit.bottom+20,"#ffcc7b")
        self.remains(screen,world)
        self.guards(screen, world, t)
        if self.show_places:
            for pos, name in [(LANDING,"Zur Waldinsel"), (HILL,"Hügel"), (CAVE,"Höhle"), (SOURCE,"Quelle"),
                              (LAKES[0],"Westsee"), (LAKES[1],"Ostsee"),
                              ((495,-444),"Wald"), ((-570,153),"Westwiese"),
                              ((-65,550),"Südwiese"), ((702,607),"Strand"), ((270,818),"Bach")]:
                x,y = self.pixel(pos)
                self.label(name,x,y)
        self.figures(screen, world, t, chosen)
        used=[r for r,_ in self.person_boxes+self.body_boxes+self.grave_boxes+self.guard_boxes+self.boat_boxes]+self.structures
        for text,rect,color,size in self.labels:
            if rect.collidelist(used)<0:
                used.append(rect)
                badge(screen,text,*rect.center,color,size)
        screen.set_clip(None)
