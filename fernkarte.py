"""Relief von Fjordland und ortsfeste, ungespiegelte Meeresströmungen."""
from functools import lru_cache
import math
import numpy as np
import pygame as pg
import festland as land

N=160
STEP=8000
LEFT,TOP=-8_000_000,-5_000_000


def noise(x,y,span):
    """Stetige Übergänge zwischen unabhängig gefärbten Gitterpunkten."""
    x,y=x/span,y/span
    i,j=np.floor(x),np.floor(y)
    u,v=x-i,y-j
    u,v=u*u*(3-2*u),v*v*(3-2*v)
    def val(a,b):
        q=np.sin(a*132.137+b*339.21)*37702.97
        return q-np.floor(q)-.5
    return ((1-v)*((1-u)*val(i,j)+u*val(i+1,j))
            +v*((1-u)*val(i,j+1)+u*val(i+1,j+1)))


def colors(x,y,step):
    codes,d,lake,h,g,f=land.modell(x,y,np)
    rgb=land.FARBEN[codes]
    # Westlicht auf Bergrücken, Felsinseln im Schnee und verschieden helle Dünen.
    relief=np.clip((np.gradient(h,axis=1)+np.gradient(h,axis=0)*.6)
                   *max(.6,10000/step)**.55,-.4,.4)
    mountain=(codes==land.BERG)|(codes==land.SCHNEE)
    u,v=x/1000,y/1000
    dunes=np.sin(v*.27+u*.14+g*1.9+np.sin(.064*u))
    tone=np.where(mountain,relief*128+f*5,
                  np.where(codes==land.SAND,dunes*(8 if step<3500 else 2)+g*6,relief*18+g*6+f*2))
    tone=np.where(codes==land.SEE,-np.clip(lake,-30,0)*.6+f*2,tone)
    if step<=2000:
        q=noise(x,y,step*9)
        tone+=q*13+noise(x,y,step*2.4)*9
        if step<=64:
            tone+=noise(x,y,95)*13
            if mountain.any():
                # Kurze Felsrücken mit beleuchteter Westseite und Schattenfugen.
                ridge=np.abs(noise(x,y,103)+.42*noise(x,y,38)+.19*noise(x,y,16))
                slope=np.gradient(ridge,axis=1)+.72*np.gradient(ridge,axis=0)
                tone+=mountain*np.clip(26-85*ridge+2050*slope/step,-51,49)
            if (codes==land.SAND).any():
                dune=np.sin(.074*y+.028*x+noise(x,y,160)*4.7+noise(x,y,68))
                tone+=(codes==land.SAND)*(dune*10+np.where(dune<-.93,-10,0))
            if (codes==land.SEE).any():
                tone+=(codes==land.SEE)*noise(x*.32,y,13)*23
    rgb=rgb+tone[:,:,None]
    # Schmale helle Uferkante, auch auf der Übersicht erkennbar.
    surf=np.minimum(d,lake)
    rim=np.clip(1-np.abs(surf)/max(.009,step*.0013),0,1)
    beach=np.where((surf<0)[:,:,None],[48,193,192],[239,212,153])
    rgb+=(beach-rgb)*rim[:,:,None]*.83
    return rgb,d


@lru_cache(maxsize=1)
def atlas():
    """Nur die Kontinentregion puffern, nicht den ganzen Planeten."""
    result=np.zeros((1250,1000,3),np.uint8)
    x=LEFT+STEP*np.arange(1000)[None,:]
    for row in range(0,1250,100):
        y=TOP+STEP*np.arange(row-1,min(row+100,1250)+1)[:,None]
        rgb,d=colors(x,y,STEP)
        rgb[d<0]=0
        result[row:row+100]=np.clip(rgb[1:-1],0,255)
    return result


def globe_land(indices,lon,light,cloud,rgba):
    """Die identischen Küsten und Gebirge unter Wolken und Tagesschatten."""
    rows,cols=indices
    x=((cols+round(lon*65536/math.tau))%65536-32768)*(math.tau*land.RADIUS/65536)+540
    y=(rows//65536-16384)*(math.tau*land.RADIUS/65536)
    i,j=np.nonzero((x>LEFT)&(x<0)&(np.abs(y)<-TOP))
    if not i.size:
        return
    terrain=atlas()[((y[i,j]-TOP)/STEP).astype(int),((x[i,j]-LEFT)/STEP).astype(int)]
    keep=terrain[:,1]>0
    i,j=i[keep],j[keep]
    amount=(1-.84*cloud[i,j,None])
    top=terrain[keep]*(.19+.86*light[i,j,None])
    rgba[i,j,:3]=np.clip(rgba[i,j,:3]*(1-amount)+top*amount,0,255)


def sea(x,y,step):
    # Die gleichen großräumigen Strömungen bleiben beim Zoomen an ihrem Ort.
    u=x+14500*np.sin(y/32000+np.sin(x/21000))+3800*np.cos(y/6600-x/12400)
    v=y+11200*np.cos(x/43000+y/36000)+1900*np.sin(x/3900+y/7500)
    z=noise(u,v,42300)*34+noise(u,v,13200)*18
    if step<4500:
        z+=noise(u,v,3870)*13+noise(x,y,step*2.5)*4
    if step<=512:
        z+=noise(u,v,1020)*7+noise(u,v,317)*5
    bands=np.maximum(0,1-np.abs(z-6)*.52)**2
    z=z+bands*5
    return np.stack((19+.41*z,99+z,128+1.12*z),axis=-1)


@lru_cache(maxsize=150)
def tile(i,j,step,land_only):
    x=((i*N+np.arange(-1,N+1))[None,:]+.5)*step
    y=((j*N+np.arange(-1,N+1))[:,None]+.5)*step
    possible=(x.min()<land.KAP+step and x.max()>LEFT and y.min()<-TOP and y.max()>TOP)
    if not possible and land_only:
        return None
    if possible:
        rgb,d=colors(x,y,step)
        if land_only:
            if (d<-.064).all():
                return None
            rgba=np.empty((*d.shape,4),np.uint8)
            surf=np.clip(1+d/.064,0,1)[:,:,None]
            coast=np.array([20,102,129])+(np.array([46,207,191])-[20,102,129])*surf
            coast+=np.maximum(0,1+d[:,:,None]/.006)*np.array([151,46,49])
            rgb=np.where((d<0)[:,:,None],coast,rgb)
            rgba[:,:,:3]=np.clip(rgb,0,255)
            rgba[:,:,3]=np.clip((d+.064)*18000,0,255)
            return pg.image.frombuffer(rgba[1:-1,1:-1].copy(),(N,N),"RGBA")
        if (d<0).any():
            water=sea(x,y,step)
            mask=np.clip(1+d/max(.04,step*.003),0,1)[:,:,None]
            rgb=np.where((d<0)[:,:,None],water*(1-mask)+rgb*mask,rgb)
    else:
        rgb=sea(x,y,step)
    raw=np.clip(rgb[1:-1,1:-1],0,255).astype(np.uint8)
    return pg.image.frombuffer(raw,(N,N),"RGB").convert()


def draw(surface,focus,scale,box,land_only=False,fast=False,detail=False):
    # Jede Stufe setzt sich aus fest verankerten Kacheln zusammen.
    pixel=max(2.8 if land_only else 4.,math.sqrt(box.w*box.h/220000))
    if detail:
        pixel=1.1
    step=2**round(math.log2(pixel*(2 if fast else 1)/scale))
    side=N*step
    cx,cy=focus
    x0=math.floor((cx-box.width/(2*scale))/side)
    y0=math.floor((cy-box.height/(2*scale))/side)
    for i in range(x0,math.ceil((cx+box.width/(2*scale))/side)+1):
        left=box.centerx+round((i*side-cx)*scale)
        if left>=box.right:
            break
        w=box.centerx+round(((i+1)*side-cx)*scale)-left
        for j in range(y0,math.ceil((cy+box.height/(2*scale))/side)+1):
            top=box.centery+round((j*side-cy)*scale)
            if top>=box.bottom:
                break
            pic=tile(i,j,step,land_only)
            if pic is not None:
                h=box.centery+round(((j+1)*side-cy)*scale)-top
                method=pg.transform.scale if land_only else pg.transform.smoothscale
                surface.blit(method(pic,(w,h)),(left,top))
