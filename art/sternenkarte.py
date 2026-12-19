"""Erfundener Sternenhimmel für eine drehbare Kamera. Winkel in Grad."""
import numpy as np
from PIL import Image

if __package__:
    from .kosmos import clamp, save, tint
else:
    from kosmos import clamp, save, tint


W,H=4096,2048


def layers(rng,scale,falloff=.65,levels=6,stretch=1):
    """Zwei umlaufende Randspalten versorgen den bikubischen Filter an der Naht."""
    out=np.zeros((H,W),np.float32)
    for i in range(levels):
        nx=scale<<i
        ny=round(nx*stretch/2)
        grid=rng.standard_normal((ny,nx),dtype=np.float32)
        field=Image.fromarray(np.pad(grid,((0,0),(2,2)),mode="wrap"))
        out+=falloff**i*np.asarray(field.resize((W,H),Image.Resampling.BICUBIC,
                                                box=(2,0,nx+2,ny)))
    return out


def stars(rng,sky,wide,light):
    """Gleiche Dichte je Raumwinkel, in Polnähe horizontal entzerrte Sterne."""
    palette=np.float32(((.68,.78,1),(.89,.94,1),(1,.83,.62),(1,.96,.88)))
    x=rng.integers(0,W,92000)
    dec=np.arcsin(rng.uniform(-1,1,len(x)))
    y=np.int32(H*(.5-dec/np.pi))
    keep=rng.random(len(x))<.37+.4*wide[y,x]+.32*light[y,x]
    x,y,c=x[keep],y[keep],np.cos(dec[keep])
    rgb=palette[rng.integers(0,len(palette),len(x))]
    power=58+rng.exponential(90,len(x))
    rgb*=power[:,None]

    # Kleine Sterne mit einem feinen Saum für die Vergrößerung.
    tiny=(np.arange(len(x))>=1150)&(c>.43)
    xx,yy=x[tiny],y[tiny]
    for v in range(-1,2):
        for u in range(-2,3):
            shine=np.exp(-((u*c[tiny])**2+v*v)/.48)
            np.add.at(sky,(yy+v,(xx+u)%W),rgb[tiny]*shine[:,None])
    for i in np.flatnonzero(~tiny):
        bright=i<1150
        radius=10 if bright else 2
        rx=min(W//2-1,int(np.ceil(radius/c[i])))
        u=np.arange(-rx,rx+1,dtype=np.float32)[None,:]
        v=np.arange(max(-radius,-y[i]),min(radius+1,H-y[i]),dtype=np.int32)[:,None]
        r=(u*c[i])**2+v*v
        if bright:
            shine=np.exp(-r/1.6)+.12*np.exp(-r/15)+.025*np.exp(-r/50)
            if power[i]>300:
                shine+=.27*np.exp(-r/12)*((np.abs(u*c[i])<.5)|(v==0))
        else:
            shine=np.exp(-r/.48)
        sky[y[i]+v,(x[i]+u.astype(np.int32))%W]+=shine[...,None]*rgb[i]


def generate():
    rng=np.random.default_rng(535638)
    ra=(np.arange(W,dtype=np.float32)[None,:]+.5)*(360/W)-180
    dec=90-(np.arange(H,dtype=np.float32)[:,None]+.5)*(180/H)
    taper=clamp((90-np.abs(dec))/26)
    n=layers(rng,13,.62)*taper
    h=layers(rng,34,.69)*taper
    mid=35*np.cos(np.deg2rad(ra+20))
    d=mid-dec+2.35*n+.64*h
    # Verzerrte Wolken liegen parallel zum geschwungenen Staubband.
    u=np.int32((ra+180+.014*180*n)*(W/360))%W
    v=np.int32(np.clip((90+d)*H/180,0,H-1))
    cloud=layers(rng,25,.74,7,2)[v,u]
    del u,v
    core=np.exp(-(np.sin(np.deg2rad(ra-25)*.5)/.275)**2)
    band=np.exp(-(d/13.8)**2)
    wide=np.exp(-(d/27.5)**2)*taper
    lane=np.exp(-((d+.6+1.25*cloud)/2.8)**2)
    dust=clamp(.65*lane+.15*n-.23*cloud+.1*h+.21)
    light=(.2+.49*core+.17*cloud+.085*h)*band*(1-.82*dust)
    sky=tint(clamp(.58+.12*n+.052*h),(9,14,34))
    sky+=(1,3,11)
    sky+=tint(wide*clamp(.68+.11*n+.1*h),(19,31,63))
    sky+=tint(np.maximum(0,light),(100,89,116))
    sky+=tint((light+.22*band)*core,(95,52,5))
    sky+=tint(wide*clamp(.19*n+.21*h+.18),(30,10,26))
    sky+=tint(clamp(cloud*.29)*band,(0,9,24))
    grains=rng.standard_exponential((H,W),dtype=np.float32)*.68
    sky+=tint(grains*(.8*taper+22*clamp(light)+4*wide),(1,.96,.93))
    stars(rng,sky,wide,light)
    save("sternenkarte.jpg",sky)


if __name__=="__main__":
    generate()
