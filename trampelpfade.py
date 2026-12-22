"""Abnutzung des Bodens durch wiederholte Wege, unabhängig von der Kamera."""
from functools import lru_cache
import math

import festland
from insel import terrain
import waldinsel


STEP = 3  # Meter zwischen zwei Einträgen, auch beim Reiten
SIZE = 32
EDGE = STEP * SIZE
PAD = 2  # Nachbarzellen für weiche Übergänge am Rand einer Kachel
WIDTH = SIZE + 2 * PAD
MAX_WEAR = 20
REGROW_DAYS = 3
_FADE = bytes(max(0, i-1) for i in range(256))


@lru_cache(maxsize=65536)
def surface(x, y, forest):
    """Die Waldinsel hat ein eigenes Koordinatensystem."""
    if forest:
        if waldinsel.land(x,y) and not waldinsel.mountainside(x,y):
            return "Waldinsel"
        return None
    kind = terrain(x,y)
    if kind in ("Meer", "See", "Quelle", "Bach", "Furt"):
        return None
    if x <= festland.KAP:
        return "Fjordland"
    return "Sandinsel" if kind == "Sandinsel" else "Mutterinsel"


class Tile:
    def __init__(self):
        self.hits = bytearray(WIDTH * WIDTH)
        self.revision = 0
        self.peak = 0

    def touch(self, x, y):
        index = (y + PAD) * WIDTH + x + PAD
        if self.hits[index] < MAX_WEAR:
            self.hits[index] += 1
            if self.hits[index] > self.peak:
                self.peak = self.hits[index]
            self.revision += 1


def _tiles(index):
    tile, local = divmod(index, SIZE)
    if local < PAD:
        return ((tile,local), (tile-1,local+SIZE))
    if local >= SIZE-PAD:
        return ((tile,local), (tile+1,local-SIZE))
    return ((tile,local),)


class Trails:
    def __init__(self):
        self.areas = {}
        self.until_next = {}

    def walk(self, person, start, end, distance, forest=False):
        """Nur zurückgelegte Meter zählen. Bei kleinen Zeitschritten den Rest mitnehmen."""
        if distance <= 0:
            return
        offset = self.until_next.get(person, STEP/2)
        while offset <= distance:
            f = offset/distance
            x = start[0] + (end[0]-start[0])*f
            y = start[1] + (end[1]-start[1])*f
            i, j = math.floor(x/STEP), math.floor(y/STEP)
            area = surface((i+.5)*STEP, (j+.5)*STEP, forest)
            if area:
                tiles = self.areas.setdefault(area, {})
                for tx, ix in _tiles(i):
                    for ty, iy in _tiles(j):
                        key = tx,ty
                        tile = tiles.get(key)
                        if tile is None:
                            tile = tiles[key] = Tile()
                        tile.touch(ix,iy)
            offset += STEP
        self.until_next[person] = offset-distance

    def dawn(self, day):
        if day % REGROW_DAYS:
            return
        for tiles in self.areas.values():
            for key, tile in list(tiles.items()):
                tile.hits = tile.hits.translate(_FADE)
                tile.peak -= 1
                if tile.peak == 0:
                    del tiles[key]
                tile.revision += 1
