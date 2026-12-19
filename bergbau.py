"""Drei Minenebenen mit abbaubaren Wänden und Licht, ohne Grafikabhängigkeit."""
from collections import deque
from functools import lru_cache
import math
import random

import hoehle
from werkstatt import Node

LEVELS = 3
BLOCK = 8
_N = hoehle.EDGE * 2
_HALB = BLOCK // 2
# Eine Schicht Fels bleibt ringsum stehen. So endet jede Suche vor dem Kartenrand.
_GRENZE = hoehle.EDGE - BLOCK - _HALB
_ACHSEN = range(-_GRENZE, _GRENZE + 1, BLOCK)
ORE_IMAGES = {"Kohle":"coal", "Eisen":"iron", "Gold":"gold"}


def _mitte(pos):
    return tuple(math.floor((v + _HALB) / BLOCK) * BLOCK for v in pos)


def _punkt(i):
    return i % _N - hoehle.EDGE + .5, i // _N - hoehle.EDGE + .5


def _innen(x, y):
    return -hoehle.EDGE <= x < hoehle.EDGE and -hoehle.EDGE <= y < hoehle.EDGE


def _vorkommen(rng, depth):
    wurf = rng.random()
    if wurf < .003:
        return "Gold", 1
    if wurf < .08 + .04 * depth:
        return "Eisen", rng.randint(1, 3)
    if wurf < .28 + .04 * depth:
        return "Kohle", rng.randint(2, 4)
    # Den bisherigen Zufallszug beibehalten, damit bei gleichem Startwert
    # alle Erzadern an denselben Stellen auf den drei Ebenen bleiben.
    rng.randint(6, 10)
    return "Stein", 1


@lru_cache(maxsize=2)
def _strahlen(radius):
    """Einmal die Rasterwege vom Ursprung zum Lichtkreis vorbereiten.

    An einer diagonalen Ecke müssen beide Zwischenfelder frei sein.
    """
    strahlen = []
    for achse in (-1, 1, -_N, _N):
        quer = _N if abs(achse) == 1 else 1
        for steigung in range(-radius, radius+1):
            seitlich = quer if steigung >= 0 else -quer
            x = y = 0
            strahl = []
            while True:
                # Welchen Rand des nächsten Quadratmeters trifft der Strahl zuerst?
                tx = (2*x + 1) * abs(steigung)
                ty = (2*y + 1) * radius
                x += tx <= ty
                y += ty <= tx
                dist = math.hypot(x, y)
                if dist > radius:
                    break
                i = x * achse + y * seitlich
                ecke = (i - achse, i - seitlich) if tx == ty else None
                strahl.append((i, ecke, max(1, round(255 * (1 - dist/radius)))))
            strahlen.append(strahl)
    return strahlen


class Floor:
    def __init__(self, depth, rng, graves=()):
        self.depth = depth
        self.graves = graves
        self._grave_key = None
        self.cells = hoehle.FELDER if depth == 0 else bytes(_N * _N)
        self.torches = []
        self.up = set()
        self.down = set()
        self.dug = set()
        self.veins = {}
        self.revision = 0
        self._ertrag = {(x, y): _vorkommen(rng, depth) for y in _ACHSEN for x in _ACHSEN}
        self._beleuchten()
        if depth == 0:
            # Die erste zugängliche Kohleader ermöglicht eigene Fackeln.
            erste_wand, _ = self.wall(hoehle.ENTRY)
            self._ertrag[erste_wand] = ("Kohle", 3)

    def _beleuchten(self):
        hell = bytearray(_N * _N)
        frei = bytearray(_N * _N)
        waende = set()
        quellen = [(pos, 43) for pos in self.torches]
        if self.depth == 0:
            quellen.append((hoehle.ENTRY, 55))
        for pos, radius in quellen:
            ursprung = hoehle._feld(*pos)
            hell[ursprung] = 255
            frei[ursprung] = 1
            for strahl in _strahlen(radius):
                for delta, ecke, licht in strahl:
                    if ecke and (not self.cells[ursprung+ecke[0]] or not self.cells[ursprung+ecke[1]]):
                        break
                    i = ursprung + delta
                    if licht > hell[i]:
                        hell[i] = licht
                    if self.cells[i] == 0:
                        waende.add(i)
                        break
                    if self.cells[i] == 1:
                        frei[i] = 1
        self.light = bytes(hell)
        self._wege = bytes(frei)
        # Nur beleuchtete Vorderkanten, die sich vom Boden aus bearbeiten lassen.
        self._zugang = {}
        for i in sorted(waende):
            block = _mitte(_punkt(i))
            if block in self._ertrag:
                for schritt in hoehle._SCHRITTE:
                    if frei[i+schritt]:
                        self._zugang.setdefault(block, set()).add(i+schritt)

    def walkable(self, x, y):
        return _innen(x, y) and self.cells[hoehle._feld(x, y)] == 1

    def lit(self, x, y):
        return _innen(x, y) and self.light[hoehle._feld(x, y)] > 0

    def _footprint(self, pos):
        x,y = pos
        # Die Sohle der Grabgrafik ist rund drei Meter breit und zwei tief.
        return {hoehle._feld(i,j)
                for i in range(math.floor(x)-1,math.floor(x)+2)
                for j in (round(y)-1,round(y))
                if self.walkable(i,j) and self.lit(i,j)}

    def _paths(self, start=None):
        """Nur die Wegmaske ändern. Fels, Vorkommen und Licht bleiben erhalten."""
        if not self.graves:
            return self._wege
        positions = tuple(g.pos for g in self.graves if g.cave and g.depth==self.depth and self.lit(*g.pos))
        if not positions:
            return self._wege
        key = self.revision,positions
        if key != self._grave_key:
            self._grave_key = key
            raster = bytearray(self._wege)
            self._stones = [self._footprint(pos) for pos in positions]
            for stone in self._stones:
                for index in stone:
                    raster[index] = 0
            self._with_graves = bytes(raster)
        if start is not None:
            origin = hoehle._feld(*start)
            if not self._with_graves[origin] and self._wege[origin]:
                # Wer am neu angelegten Grab steht, kann aus dem Umriss
                # hinaustreten. Alle anderen Grabstellen bleiben gesperrt.
                raster = bytearray(self._with_graves)
                for stone in self._stones:
                    if origin in stone:
                        for index in stone:
                            raster[index] = self._wege[index]
                return bytes(raster)
        return self._with_graves

    def can_bury(self, pos):
        """Die neue Stelle darf keinen Lichtweg in zwei Sackgassen teilen."""
        if not self.walkable(*pos) or not self.lit(*pos):
            return False
        if not self.depth and math.dist(hoehle.ENTRY,pos)<3:
            return False
        if any(math.dist(pos,p)<3 for p in self.up|self.down):
            return False
        cells = self._footprint(pos)
        raster = self._paths()
        if any(not raster[i] for i in cells):
            return False
        border = {i+d for i in cells for d in hoehle._SCHRITTE
                  if raster[i+d] and i+d not in cells}
        if not border:
            return False
        pending = deque([border.pop()])
        seen = cells | set(pending)
        while pending and border:
            i = pending.popleft()
            for d in hoehle._SCHRITTE:
                j = i+d
                if raster[j] and j not in seen:
                    border.discard(j)
                    seen.add(j)
                    pending.append(j)
        return not border

    def gravestep(self, start):
        """Ein freier Rücktritt nach einer Bestattung im Stollen."""
        raster = self._paths()
        for r in (3,2,1):
            for dx,dy in ((0,-r),(0,r),(-r,0),(r,0),(r,r),(-r,r),(-r,-r),(r,-r)):
                pt = start[0]+dx,start[1]+dy
                if (self.walkable(*pt) and raster[hoehle._feld(*pt)]
                        and hoehle._gerade(start,pt,self._paths(start))):
                    return pt
        return None

    def grave_blocks(self, start, end):
        if not self.graves:
            return False
        raster = self._paths(start)
        return raster is not self._wege and not hoehle._gerade(start,end,raster)

    def route(self, start, end):
        """Nur zusammenhängende, beleuchtete Felder benutzen, auch beim Abkürzen."""
        start, end = tuple(start), tuple(end)
        if not all(self.walkable(*p) and self.lit(*p) for p in (start, end)):
            return []
        raster = self._paths(start)
        if not raster[hoehle._feld(*end)]:
            return []
        if hoehle._gerade(start, end, raster):
            return [end]
        i, ziel = hoehle._feld(*start), hoehle._feld(*end)
        richtung = hoehle._wegweiser(ziel, raster)
        if not richtung[i]:
            return []
        weg = []
        anker = start
        vorher = _punkt(i)
        while i != ziel:
            i -= hoehle._SCHRITTE[richtung[i] - 1]
            punkt = _punkt(i)
            if not hoehle._gerade(anker, punkt, raster):
                weg.append(vorher)
                anker = vorher
            vorher = punkt
        if not hoehle._gerade(anker, end, raster):
            weg.append(vorher)
        return weg + [end]

    def place(self, pos):
        pos = tuple(pos)
        if not self.walkable(*pos) or any(hoehle._feld(*t) == hoehle._feld(*pos) for t in self.torches):
            return False
        self.torches.append(pos)
        self._beleuchten()
        self.revision += 1
        return True

    def wall(self, pos):
        """Liefert den abbaubaren Block und einen freien Standplatz davor."""
        if not _innen(*pos):
            return None
        raster = self._paths(pos)
        if self.walkable(*pos):
            if not self.lit(*pos):
                return None
            erreichbar = hoehle._wegweiser(hoehle._feld(*pos), raster)
            kandidaten = sorted(self._zugang, key=lambda p: math.dist(pos, p))
        else:
            # Bei gezieltem Klick zählt die angeklickte Wand, nicht ein Nachbarblock.
            block = _mitte(pos)
            if block not in self._zugang or self.cells[hoehle._feld(*pos)] != 0:
                return None
            erreichbar = None
            kandidaten = [block]
        for block in kandidaten:
            orte = [_punkt(i) for i in self._zugang[block] if raster[i] and (erreichbar is None or erreichbar[i])]
            if orte:
                return block, min(orte, key=lambda p: math.dist(p, pos))
        return None

    def _oeffnen(self, bloecke):
        # Bei überlappenden Schächten den Restvorrat jedes Blocks erhalten.
        neu = set(bloecke) - self.dug
        vorher = self.cells
        boden = bytearray(self.cells)
        for x, y in neu:
            self.dug.add((x, y))
            ecke = hoehle._feld(x - _HALB, y - _HALB)
            for zeile in range(BLOCK):
                i = ecke + zeile * _N
                # Unterirdische Wasserbecken bleiben erhalten.
                boden[i:i+BLOCK] = boden[i:i+BLOCK].replace(b"\0", b"\1")
        self.cells = bytes(boden)
        self._beleuchten()
        for block in sorted(neu):
            stoff, anzahl = self._ertrag[block]
            if stoff not in ORE_IMAGES:
                continue
            # Bei einer angeschnittenen Kammer oder am Rand des Lichtkegels
            # kann die Blockmitte im Wasser oder bereits im Dunkeln liegen.
            x,y = block
            felder = [(x+dx,y+dy) for dx in range(-_HALB,_HALB)
                      for dy in range(-_HALB,_HALB) if not vorher[hoehle._feld(x+dx,y+dy)]]
            if felder:
                # Die Leiter und die dort platzierte Fackel sollen das Erz nicht verdecken.
                leitern=[pt for pt in self.up if math.dist(block,pt)<10]
                def rang(pt):
                    abstand=min((math.dist(pt,l) for l in leitern),default=6)
                    verdeckt=any(abs(pt[0]-lx)<5 and -7<pt[1]-ly<2 for lx,ly in leitern)
                    return not self._wege[hoehle._feld(*pt)], verdeckt, -min(5,abstand), math.dist(pt,block)
                pos = min(felder,key=rang)
                self.veins[block] = Node(pos,ORE_IMAGES[stoff],.86,cave=True,remaining=anzahl,vein=True)
        self.revision += 1

    def stone_wall(self, center):
        """Nur die gerade zugängliche Wand bestimmt die Dauer des Abbaus."""
        center = tuple(center)
        return center in self._zugang and center not in self.dug and self._ertrag[center][0] == "Stein"

    def dig(self, center):
        """Öffnet den Block und meldet das Material. Erz bleibt als Ader auf der Ebene."""
        center = tuple(center)
        if center not in self._zugang or center in self.dug:
            return None
        self._oeffnen([center])
        return self._ertrag[center]


class Mine:
    def __init__(self, seed, graves=()):
        rng = random.Random(seed)
        self.floors = [Floor(depth, rng, graves) for depth in range(LEVELS)]

    def sink(self, depth, pos):
        """Ein Schacht verbindet zwei Ebenen genau an der Position der Figur."""
        if not 0 <= depth < LEVELS - 1:
            return None
        oben, unten = self.floors[depth:depth+2]
        pos = tuple(pos)
        if not oben.walkable(*pos) or not oben.lit(*pos):
            return None
        x, y = _mitte(pos)
        if max(abs(x), abs(y)) + BLOCK > _GRENZE or any(math.dist(pos,s)<12 for s in oben.down):
            return None
        oben.down.add(pos)
        oben.revision += 1
        unten.up.add(pos)
        if not any(hoehle._feld(*t) == hoehle._feld(*pos) for t in unten.torches):
            unten.torches.append(pos)
        unten._oeffnen([(x+dx, y+dy) for dx in (-BLOCK, 0, BLOCK) for dy in (-BLOCK, 0, BLOCK)])
        return pos
