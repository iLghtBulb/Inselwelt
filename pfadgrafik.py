"""Trampelpfade auf der Bodenkarte. Das Spielgeschehen verändert sich beim Zeichnen nicht."""
from functools import lru_cache

import numpy as np
import pygame as pg

from trampelpfade import EDGE, STEP, WIDTH, surface


def _interpolate(data):
    """Vom verdichteten Raster auf ein Pixel pro Meter, einschließlich der Ränder."""
    i, r = np.divmod(np.arange(EDGE) + (STEP+1)//2, STEP)
    f = r.astype(np.float32)/STEP
    along = data[:,i]*(1-f) + data[:,i+1]*f
    return along[i,:]*(1-f[:,None]) + along[i+1,:]*f[:,None]


@lru_cache(maxsize=128)
def _grain(tx,ty):
    # Gleiche Grashalme und Kiesel bei jedem Zoom, unabhängig vom Spielzufall.
    rng = np.random.default_rng((tx*73856093 ^ ty*19349663) & 0xffffffff)
    return rng.random((EDGE,EDGE),dtype=np.float32)


def _paint(tile,area,tx,ty,season):
    # Das Gewicht der Nachbarn verbindet auch schräg versetzte Schritte.
    hits = np.frombuffer(tile.hits, np.uint8).reshape(WIDTH, WIDTH)
    if tile.peak < 3:
        return None
    rows = (hits[:-2] + 2*hits[1:-1] + hits[2:]).astype(np.float32)
    strength = (rows[:,:-2] + 2*rows[:,1:-1] + rows[:,2:])/8
    if strength.max() < 4:
        return None
    noise = _grain(tx,ty)
    wear = _interpolate(strength) + (noise-.5)*1.6
    opacity = np.clip((wear-4.8)*.16, 0, .93)
    # Der Rand der Spur endet am Wasser, selbst wenn der letzte Schritt direkt am Ufer lag.
    ys,xs = np.nonzero(opacity)
    if not len(xs):
        return None
    forest = area=="Waldinsel"
    for y,x in zip(ys.tolist(),xs.tolist()):
        if surface(tx*EDGE+x+.5, ty*EDGE+y+.5, forest) != area:
            opacity[y,x] = 0
    if area=="Sandinsel":
        rim,center = (162,109,66),(216,165,94)
    elif season=="winter":
        rim,center = (91,118,143),(171,187,190)
    else:
        rim,center = (129,93,55),(212,165,103)
    bare = np.clip((wear-7)/7,0,1)
    flecks = (noise-.5)*25 + (noise>.955)*24 - (noise<.05)*13
    pixels = np.empty((EDGE,EDGE,4),np.uint8)
    for k in range(3):
        pixels[:,:,k] = rim[k] + (center[k]-rim[k])*bare + flecks
    pixels[:,:,3] = opacity*255
    return pg.image.frombytes(pixels.tobytes(),(EDGE,EDGE),"RGBA")


class TrailLayer:
    def __init__(self):
        self.cache = {}

    def draw(self,screen,cam,world,area,season):
        tiles = world.trails.areas.get(area,{})
        previous = self.cache.get(area,{})
        visible = self.cache[area] = {}
        if cam.scale < .105:
            return
        for (tx,ty),tile in tiles.items():
            if tile.peak < 3:
                continue
            x,y = cam.pixel((tx*EDGE,ty*EDGE))
            right,bottom = cam.pixel(((tx+1)*EDGE,(ty+1)*EDGE))
            rect = pg.Rect(x,y,right-x,bottom-y)
            if not rect.colliderect(cam.bounds):
                continue
            key = tile, tile.revision, season
            old = previous.get((tx,ty))
            if old and old[0]==key:
                _,texture,scaled = old
            else:
                texture = _paint(tile,area,tx,ty,season)
                scaled = None
            if texture is not None:
                if rect.w>768:
                    # In Nahansicht nur den sichtbaren Teil der Kachel vergrößern.
                    part = rect.clip(cam.bounds).move(-x,-y)
                    left,top = part.left*EDGE//rect.w,part.top*EDGE//rect.h
                    right = (part.right*EDGE+rect.w-1)//rect.w
                    bottom = (part.bottom*EDGE+rect.h-1)//rect.h
                    source = texture.subsurface((left,top,right-left,bottom-top))
                    a,b = cam.pixel((tx*EDGE+left,ty*EDGE+top))
                    c,d = cam.pixel((tx*EDGE+right,ty*EDGE+bottom))
                    screen.blit(pg.transform.scale(source,(c-a,d-b)),(a,b))
                    scaled = None
                else:
                    if scaled is None or scaled.size!=rect.size:
                        resize = pg.transform.smoothscale if rect.w<EDGE else pg.transform.scale
                        scaled = resize(texture,rect.size)
                    screen.blit(scaled,rect)
            visible[tx,ty] = key,texture,scaled
