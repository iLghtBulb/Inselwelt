"""Kugel und Himmelsgewölbe rasterisieren. Nur die beiden Texturen sind vorgezeichnet."""
from functools import lru_cache
import math
from pathlib import Path

import numpy as np
import pygame as pg
import fernkarte

from weltblick import focal

ASSETS = Path(__file__).with_name("assets")


@lru_cache(maxsize=1)
def clouds():
    image = pg.image.load(ASSETS/"wolken.png")
    return pg.surfarray.array3d(image)[:, :, 0].T.copy()


@lru_cache(maxsize=1)
def panorama():
    surface = pg.image.load(ASSETS/"sternenkarte.jpg").convert()
    return pg.surfarray.array2d(surface).T.copy()


def resolution(size, max_pixels):
    scale = min(1., math.sqrt(max_pixels / (size[0]*size[1])))
    return tuple(max(1, round(d*scale)) for d in size)


def axes(size, scale):
    w, h = size
    return ((np.arange(w, dtype=np.float32)[None, :] - w//2)/scale,
            (h//2 - np.arange(h, dtype=np.float32)[:, None])/scale)


def coordinates(x, y, z, lat, shape):
    """Von der Kamerabasis auf eine längentreue Textur mit dem Nordpol oben."""
    h, w = shape
    c, s = math.cos(lat), math.sin(lat)
    u = np.arctan2(x, z*c - y*s)*(w/math.tau) + w/2
    v = h/2 - np.arcsin(np.clip(y*c + z*s, -1., 1.))*(h/math.pi)
    # Der Längengrad bestimmt lediglich einen zyklischen Spaltenversatz.
    return np.minimum(v.astype(np.int32), h-1)*w, u.astype(np.int32)


def sample(texture, indices, lon):
    v, u = indices
    w = texture.shape[1]
    cols = u + round(lon*w/math.tau)
    if w & (w-1):
        cols %= w
    else:
        cols &= w-1
    return texture.ravel()[v + cols]


@lru_cache(maxsize=2)
def directions(size, lat):
    x, y = axes(size, focal(size))
    angle = np.sqrt(x*x + y*y)
    scale = np.sin(angle)/np.maximum(angle, 1.e-6)
    return coordinates(x*scale, y*scale, -np.cos(angle), lat, panorama().shape)


def stars(size, lon, lat, fast):
    dims = resolution(size, 340000 if fast else 2100000)
    pixels = sample(panorama(), directions(dims, lat), lon)
    image = pg.Surface(dims)
    pg.surfarray.blit_array(image, pixels.T)
    return image if dims == size else pg.transform.smoothscale(image, size)


@lru_cache(maxsize=2)
def normals(size, radius):
    x, y = axes(size, radius)
    r = np.sqrt(x*x + y*y)
    z = np.sqrt(np.maximum(0., 1. - r*r))
    gap = np.maximum(0., r - 1.)
    alpha = (.75*np.exp(-gap*140) + .25*np.exp(-gap*33))*np.clip((1.10 - r)*30, 0., 1.)
    return x, y, z, (1-z)**3.6, np.exp(-np.abs(r-1)*111), (alpha*255).astype(np.uint8)


@lru_cache(maxsize=2)
def cloud_map(size, radius, lat):
    x, y, z, *_ = normals(size, radius)
    return coordinates(x, y, z, lat, clouds().shape)


def globe(size, radius, lon, lat, sun, fast):
    """Nur den sichtbaren Ausschnitt berechnen, auch bei starkem Zoom."""
    side = math.ceil(radius*1.1)*2
    dest = min(size[0], side), min(size[1], side)
    dims = resolution(dest, 147000 if fast else 890000)
    rad = radius*dims[0]/dest[0]
    x, y, z, rim, edge, alpha = normals(dims, rad)
    cloud = sample(clouds(), cloud_map(dims, rad, lat), lon).astype(np.float32)/255
    sx, sy, sz = sun
    light = sx*x + sy*y + sz*z
    day = np.sqrt(np.clip(light+.085, 0., 1.))
    white = cloud*np.sqrt(np.clip(light+.17, 0., 1.))
    # Sonnenreflex auf dem Meer und Streuung in der dünnen Luft am Horizont.
    half = max(1.e-6, math.sqrt(2 + 2*sz))
    spark = np.clip((light+z)/half, 0., 1.)**52 * day
    haze = np.sqrt(np.clip((light+.42)*1.15, 0., 1.))
    ocean = (1-cloud)*(1 - .34*np.roll(cloud, (2, 3), axis=(0, 1)))
    rgba = np.empty((*z.shape, 4), dtype=np.uint8)
    for k, (night, water, sky, shine, snow, air, halo) in enumerate((
        (2, 7, 0, 152, 238, 30, 118),
        (9, 77, 95, 155, 244, 115, 156),
        (25, 129, 128, 138, 248, 183, 197)
    )):
        sea = night + day*(water + sky*(1-z)) + shine*spark
        rgb = sea*ocean + (night+9)*cloud + snow*white
        rgb += air*rim*(.17+.83*haze) + halo*edge*haze
        rgba[..., k] = np.clip(rgb, 0, 255)
    fernkarte.globe_land(coordinates(x,y,z,lat,(32768,65536)),lon,day,cloud,rgba)
    rgba[..., 3] = alpha
    image = pg.image.frombuffer(rgba, dims, "RGBA")
    return image if dest == dims else pg.transform.smoothscale(image, dest)


@lru_cache(maxsize=24)
def sunlight(diameter):
    """Kleine Sonnenscheibe mit hellem Kern und nach außen abfallendem Streulicht."""
    r = max(1., diameter/2)
    width = max(101, round(r*38)*2+1)
    x, y = axes((width, width), r)
    d = np.sqrt(x*x + y*y)
    rays = (.5 + .5*np.cos(np.arctan2(y, x)*10))**20
    glow = 1.8*np.exp(-d*.49) + (.36+.085*rays)*np.exp(-d*.115) + .06*np.exp(-d*.05)
    color = np.minimum(255, glow[..., None]*np.float32((255, 169, 75)))
    color[d <= 1.] = (255, 255, 247)
    return pg.image.frombuffer(color.astype(np.uint8), (width, width), "RGB")


def light(screen, point, obj, size):
    if obj.name == "Sonne":
        image = sunlight(round(focal(size)*obj.durchmesser, 1))
        screen.blit(image, image.get_rect(center=point), special_flags=pg.BLEND_RGB_ADD)
        return
    # In diesem Blickwinkel ist kein Planet groß genug für eine sichtbare Scheibe.
    # Wie bei einem Stern verteilt sich das Licht eines hellen Punktes über Nachbarpixel.
    intensity = min(1., max(.18, .77 - obj.helligkeit*.078))
    radius = round(3 + 7*intensity)
    glow = pg.Surface((2*radius+1, 2*radius+1))
    for k in range(radius, 0, -1):
        amount = intensity**2 * (1.65/(k*k) + .12*(1-k/radius))
        pg.draw.circle(glow, tuple(min(255, round(v*amount)) for v in obj.farbe), (radius, radius), k)
    glow.set_at((radius, radius), tuple(round(v*min(1., .48+intensity)) for v in obj.farbe))
    screen.blit(glow, glow.get_rect(center=point), special_flags=pg.BLEND_RGB_ADD)
