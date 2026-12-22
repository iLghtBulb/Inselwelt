"""Von der Inselgruppe über Fjordland und den offenen Ozean bis zur ganzen Welt."""
import math
import fernkarte
import festland

import pygame as pg

from insel import MAP_EDGE
from natur import OFFSET
import riff
import sandgrafik
import waldinsel
import globusgrafik
from weltblick import Globe, ephemeris, equatorial, local, project, sky_time, wrap


WORLD_RADIUS=festland.RADIUS
MIN_ZOOM=.353*2390/WORLD_RADIUS
FLAT_ZOOM=.0018
HOME_X=540


def zoom_step(zoom,factor):
    """Über dem Ozean weitere Schritte, an den Inseln fein dosieren."""
    split=math.sqrt(.10)
    dial=(zoom if zoom>=1 else math.sqrt(zoom) if zoom>=.10 else split*(zoom/.10)**.22)
    v=dial*factor
    if abs(v-1)<1e-6:
        return 1.
    value=v if v>=1 else v*v if v>=split else .10*(v/split)**(1/.22)
    return max(MIN_ZOOM,min(48.,value))


def blend(a,b,x):
    t=max(0,min(1,(x-a)/(b-a)))
    return t*t*(3-2*t)


def radius(cam,zoom=None):
    z=cam.display_zoom if zoom is None else zoom
    globe=min(cam.bounds.size)*.353/MIN_ZOOM
    flat=cam.base_scale*WORLD_RADIUS
    return z*(globe+(flat-globe)*blend(.0005,FLAT_ZOOM,z))


def zoom_center(cam,old,new,mouse):
    """Beim Zoomen bleibt der gewählte Punkt der Oberfläche unter der Maus."""
    if old==new:
        return
    dx,dy=mouse[0]-cam.bounds.centerx,cam.bounds.centery-mouse[1]
    view=cam.globe
    r0,r1=radius(cam,old),radius(cam,new)
    if math.hypot(dx,dy)>=min(r0,r1):
        return  # Der Zeiger liegt im Himmel.
    # Geografische Position unter dem Zeiger vor dem Zoom.
    x,y=dx/r0,dy/r0
    if old>=FLAT_ZOOM:
        lon,lat=view.lon+x,view.lat+y
    else:
        z=math.sqrt(max(0.,1-x*x-y*y))
        c,s=math.cos(view.lat),math.sin(view.lat)
        lon=view.lon+math.atan2(x,z*c-y*s)
        lat=math.asin(max(-1.,min(1.,y*c+z*s)))
    # In der Nahansicht ist die Karte eben. Für die Kugel die Projektion
    # rückwärts lösen, damit auch ein Zoom nahe dem Horizont das Ziel trifft.
    x,y=dx/r1,dy/r1
    if new>=FLAT_ZOOM:
        view.lon,view.lat=wrap(lon-x),wrap(lat-y)
        return
    if abs(lat)>math.pi/2:
        lat=math.copysign(math.pi-abs(lat),lat)
        lon+=math.pi
    z=math.sqrt(max(0.,1-x*x-y*y))
    ratio=math.sin(lat)/math.hypot(z,y)
    if abs(ratio)>1+1e-10:
        return
    angle=math.asin(max(-1.,min(1.,ratio)))
    offset=math.atan2(y,z)
    choices=(angle-offset,wrap(math.pi-angle-offset))
    tilts=[a for a in choices if abs(a)<=math.pi/2]
    if tilts:
        view.lat=min(tilts,key=lambda a:abs(a-view.lat))
        view.lon=wrap(lon-math.atan2(x,z*math.cos(view.lat)-y*math.sin(view.lat)))


def island_point(cam,*,offscreen=False):
    lon,lat=cam.globe.lon,cam.globe.lat
    x,y,z=local((1.,0.,0.),lon,lat)
    if cam.display_zoom>=FLAT_ZOOM:
        x,y=-lon,-lat
    elif z<=0:
        return None
    r=radius(cam)
    pos=cam.bounds.centerx+round(r*x),cam.bounds.centery-round(r*y)
    return pos if offscreen or cam.bounds.collidepoint(pos) else None


def background(cam,days,fast):
    area=cam.bounds.size
    zoom=cam.display_zoom
    image=pg.Surface(area)
    view=cam.globe
    view.visible=[]
    r=radius(cam)
    lon,lat=view.lon,view.lat
    if zoom>=FLAT_ZOOM:
        fernkarte.draw(image,cam.focus,cam.scale,image.get_rect(),fast=fast)
    else:
        objects,meridian=ephemeris(days)
        angle=lon+meridian
        if r<math.hypot(*area)*.51:
            image.blit(globusgrafik.stars(area,angle,lat,fast),(0,0))
            for obj in objects:
                pos=project(local(equatorial(obj),angle,lat),area)
                if pos is None or not image.get_rect().collidepoint(pos):
                    continue
                if math.dist(pos,image.get_rect().center)<=r:
                    continue
                globusgrafik.light(image,pos,obj,area)
                view.visible.append((obj,pos))
        sun=local(equatorial(objects[0]),angle,lat)
        globe=globusgrafik.globe(area,r,lon,lat,sun,fast)
        image.blit(globe,globe.get_rect(center=image.get_rect().center))
    return image


def lands(world,sprite,season):
    """Aktuelle Küsten und Baumkronen ohne groß bleibende Spielfiguren."""
    for forest,center,edge in ((False,(0,0),MAP_EDGE),(True,(OFFSET,0),waldinsel.EDGE)):
        pic=sprite(("forest_" if forest else "")+season)
        patch=pg.transform.smoothscale(pic,(edge//2,edge//2))
        if not forest:
            reefs=riff._tile(0)
            pos=tuple(round((d+edge)/4) for d in riff._ORIGIN)
            patch.blit(pg.transform.smoothscale(reefs,(reefs.width//4,reefs.height//4)),pos)
        for node in world.forest_nodes if forest else world.nodes:
            if not node.name.startswith("tree") or node.depleted:
                continue
            name=node.name+("_"+season if season!="spring" else "")
            art=sprite(name,max(1,round(12*node.factor)))
            x,y=node.pos
            patch.blit(art,art.get_rect(midbottom=(round((x+edge)/4),round((y+edge)/4))))
        yield center,edge*2,patch
    yield sandgrafik.CENTER,sandgrafik.W*2,sandgrafik.strand()


def draw_space(screen,cam,world,sprite,season,t):
    zoom=cam.display_zoom
    box=cam.bounds
    scale=cam.base_scale*zoom
    data=(season,world.revision)
    if getattr(cam,"_coast_key",None)!=data:
        cam._coasts=list(lands(world,sprite,season))
        cam._coast_key=data
    view=cam.globe
    fast=bool(cam._transition or view.flight or view.quality_delay)
    days=round(sky_time(world.time)*1440)/1440 if zoom<FLAT_ZOOM else 0
    scene=(box.size,zoom,view.lon,view.lat,days,fast)
    if getattr(cam,"_orbit_key",None)!=scene:
        cam._orbit_image=background(cam,days,fast)
        cam._orbit_key=scene
    screen.blit(cam._orbit_image,box)
    if zoom>.15 and cam.focus.x-box.w/(2*scale)>fernkarte.land.KAP:
        cam.waves(screen,t,scale)
    center=island_point(cam,offscreen=True)
    if center is None:
        return
    if scale*2500<3:
        pg.draw.circle(screen,"#8ed670",center,2)
        return
    lon,lat=(0.,0.) if zoom>=FLAT_ZOOM else (view.lon,view.lat)
    squeeze=math.cos(lon)*math.cos(lat)
    for (x,y),length,patch in cam._coasts:
        width=round(length*scale*math.cos(lon))
        if width<1:
            continue
        point=(center[0]+round((x-HOME_X)*scale*math.cos(lon)),
               center[1]+round((y*math.cos(lat)+(x-HOME_X)*math.sin(lon)*math.sin(lat))*scale))
        height=round(length*scale*math.cos(lat)*patch.height/patch.width)
        if height<1 or squeeze<.01:
            continue
        target=pg.Rect(0,0,width,height)
        target.center=point
        if target.colliderect(box):
            tile=pg.transform.smoothscale(patch,target.size)
            screen.blit(tile,target)


def location(screen,cam,highlight):
    """Der Ort ist auf der Kugel nur wenige Pixel groß. Auf Wunsch einen Suchkreis zeigen."""
    if not highlight and not cam.show_places:
        return
    center=island_point(cam)
    if center is None:
        return
    span=cam.base_scale*cam.display_zoom
    rx,ry=max(13,round(1810*span)),max(13,round(1170*span))
    rect=pg.Rect(0,0,2*rx,2*ry)
    rect.center=center
    for i in range(4):
        a=i*math.pi/2
        pg.draw.arc(screen,"#fff4af",rect,a-.38,a+.38,2)


def _intersects(a,b,c,d):
    def side(p,q,t):
        return (q[0]-p[0])*(t[1]-p[1])-(q[1]-p[1])*(t[0]-p[0])
    return side(a,b,c)*side(a,b,d)<0 and side(c,d,a)*side(c,d,b)<0


def _label_positions(point,glyph):
    x,y=point
    for direction in (1,-1):
        for gap in (19,42,70,95):
            for dy in (-20,20,-42,42,0,-66,66,-92,92,-118,118):
                area=glyph.get_rect(centery=y+dy).inflate(10,6)
                area.x=x+gap if direction==1 else x-gap-area.w
                end=(area.left if direction==1 else area.right,area.centery)
                yield math.hypot(gap,dy)+(16 if dy==0 else 0),area,end
    for dy in (-24,24,-46,46,-72,72,-100,100):
        for dx in (0,-12,12):
            area=glyph.get_rect(centerx=x+dx).inflate(10,6)
            area.y=y+dy if dy>0 else y+dy-area.h
            yield math.hypot(dx,dy)+10,area,(area.centerx,y+dy)


def names(screen,cam,font,controls):
    """Namen neben den Lichtpunkten platzieren. Bei einer Konjunktion Platz lassen."""
    box=cam.bounds
    view=cam.globe
    view.labels=[]
    frame=box.inflate(-18,-16)
    if not view.visible:
        return []
    obstacles=controls+[pg.Rect(box.centerx-64,box.y+13,128,40),
                        pg.Rect(box.centerx-166,box.bottom-52,332,36)]
    points=[(obj,(x+box.x,y+box.y)) for obj,(x,y) in view.visible]
    taken=[pg.Rect(x-8,y-8,17,17) for _,(x,y) in points]
    lines=[]
    for obj,point in sorted(points,key=lambda pair:(pair[0].name!=view.target,pair[0].helligkeit)):
        if any(rect.collidepoint(point) for rect in obstacles):
            continue
        chosen=obj.name==view.target
        is_sun=obj.name=="Sonne"
        color="#74f6d2" if chosen else "#ffe599" if is_sun else "#ecf6ff"
        face=font(15 if chosen or is_sun else 14,True)
        glyph=face.render(obj.name,True,color)
        candidates=[]
        for cost,area,end in _label_positions(point,glyph):
            if not frame.contains(area) or area.collidelist(obstacles+taken)!=-1:
                continue
            if math.dist(area.center,box.center)<radius(cam)+area.w/2:
                cost+=70
            if any(rect.clipline(point,end) for rect in taken[:len(points)] if not rect.collidepoint(point)):
                cost+=90
            if any(rect.clipline(point,end) for rect,_ in view.labels) or any(area.clipline(a,b) for a,b in lines):
                cost+=400
            if any(_intersects(a,b,point,end) for a,b in lines):
                cost+=125
            candidates.append((cost,area,end))
        if not candidates:
            continue
        _,rect,end=min(candidates,key=lambda item:item[0])
        lines.append((point,end))
        taken.append(rect.inflate(3,3))
        view.labels.append((rect,obj))
        tone="#68d9c0" if chosen else "#d7b272" if is_sun else "#839cb8"
        start=pg.Vector2(point).move_towards(end,8 if is_sun else 5)
        pg.draw.aaline(screen,tone,start,end)
        shadow=face.render(obj.name,True,"#030c20")
        for dx,dy in ((-1,0),(1,0),(0,1),(0,-1),(0,2)):
            screen.blit(shadow,shadow.get_rect(center=rect.move(dx,dy).center))
        screen.blit(glyph,glyph.get_rect(center=rect.center))
    return view.labels
