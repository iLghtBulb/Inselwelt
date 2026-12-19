"""Erzeugt den Blick aus dem All. Nur für die Grafikentwicklung: NumPy und Pillow."""
from pathlib import Path

import numpy as np
from PIL import Image


ASSETS=Path(__file__).resolve().parents[1]/"assets"
rng=np.random.default_rng(535638)


def grid(width,height):
    y,x=np.mgrid[0:height,0:width].astype(np.float32)
    return (x+.5)/width,(y+.5)/height


def noise(x,y,sx,sy=None):
    """Verzerrbares, mehrstufiges Wert-Rauschen."""
    data=rng.standard_normal((sy or sx,sx),dtype=np.float32)
    field=Image.fromarray(data).resize((2048,2048),Image.Resampling.BICUBIC)
    return np.asarray(field)[(y*2048).astype(np.int32)%2048,(x*2048).astype(np.int32)%2048]


def layers(x,y,base,falloff=.62,levels=6,stretch=1):
    return sum(falloff**i*noise(x,y,base<<i,round(stretch*base)<<i) for i in range(levels))


def tint(light,color):
    return light[...,None]*np.float32(color)


def clamp(x):
    return np.clip(x,0,1)


def save(name,rgb,alpha=None):
    if alpha is not None:
        rgb=np.dstack((rgb,alpha*255))
    img=Image.fromarray(np.uint8(np.clip(rgb,0,255)))
    if name.endswith(".jpg"):
        img.save(ASSETS/name,quality=95,subsampling=0)
    else:
        img.save(ASSETS/name)


def space():
    # Dunkle Staubbänder vor dem hellen Sternenband, leicht geschwungen.
    x,y=grid(2048,1536)
    n=layers(x,y,7)
    h=layers(x,y,17,.69,6)
    d=y-.51+.83*(x-.5)-.45*(x-.48)**2
    d+=.018*n+.005*h
    cloud=layers(x+.015*n,d+.5,11,.74,7,2)
    core=np.exp(-((x-.811)/.15)**2)
    band=np.exp(-(d/.125)**2)
    wide=np.exp(-(d/.25)**2)
    lane=np.exp(-((d+.005+.011*cloud)/.025)**2)
    dust=clamp(.65*lane+.15*n-.23*cloud+.1*h+.21)
    light=(.2+.49*core+.17*cloud+.085*h)*band*(1-.82*dust)
    sky=tint(clamp(.58+.12*n+.052*h),(9,14,34))+(1,3,11)
    sky+=tint(wide*clamp(.68+.11*n+.1*h),(19,31,63))
    sky+=tint(np.maximum(0,light),(100,89,116))
    sky+=tint((light+.22*band)*core,(95,52,5))
    sky+=tint(wide*clamp(.19*n+.21*h+.18),(30,10,26))
    sky+=tint(clamp(cloud*.29)*band,(0,9,24))
    # Das Licht dicht beieinander stehender Sterne geht in einen feinen Schimmer über.
    grains=rng.exponential(.68,x.shape).astype(np.float32)
    sky+=tint(grains*(.8+22*clamp(light)+4*wide),(1,.96,.93))
    colors=np.float32(((.68,.78,1),(.89,.94,1),(1,.83,.62),(1,.96,.88)))
    for i in range(33000):
        cx=int(rng.integers(10,2038))
        cy=int(rng.integers(10,1526))
        if rng.random()>.3+.45*wide[cy,cx]+.3*light[cy,cx]:
            continue
        shade=colors[rng.integers(4)]
        brightness=75+rng.exponential(93)
        if i>700:
            sky[cy,cx]+=shade*brightness
            continue
        u,v=np.mgrid[-9:10,-9:10].astype(np.float32)
        r=u*u+v*v
        shine=np.exp(-r/1.6)+.12*np.exp(-r/15)+.025*np.exp(-r/50)
        if brightness>300:
            shine+=.27*np.exp(-r/12)*((u==0)|(v==0))
        sky[cy-9:cy+10,cx-9:cx+10]+=tint(shine*brightness,shade)
    save("milchstrasse.jpg",sky)


def ocean():
    x,y=grid(1280,1024)
    n=layers(x,y,7,.6)
    u=x+.033*layers(x,y,5,.5)
    v=y+.026*n
    current=layers(u,v,8,.61,6,2)
    curl=layers(u,v,12,.54,6,3)
    deep=np.hypot((x-.52)*1.3,y-.47)
    sea=tint(1-deep,(11,47,45))+(6,49,82)
    sea+=tint(.11*current+.085*n,(6,40,44))
    sea+=tint(clamp((curl-.7)*.4),(4,16,15))
    front=layers(x+.017*current,y+.009*n,14,.77,7,2)
    deck=clamp((.88*front+.23*curl-.43)*.67)*clamp((deep-.125)*2.5)
    sea+=tint(deck**1.4,(119,102,88))
    save("ozean.jpg",sea)


def planet():
    # Kugeloberfläche in einem quadratischen Bild mit einem schmalen Saum für die Atmosphäre.
    x,y=grid(1536,1536)
    x,y=(x-.5)*2.25,(y-.5)*2.25
    r=np.hypot(x,y)
    z=np.sqrt(clamp(1-r*r))
    sun=-.75*x-.415*y+.514*z
    day=clamp(sun+.09)
    # Wolkenfelder zur Horizontlinie hin verkürzen, um mehrere Tiefdruckgebiete drehen.
    k=np.arcsin(clamp(r))*.312/r
    u,v=x*k+.5,y*k+.5
    for a,b,w,c in ((.301,.452,.061,4.1),(.61,.34,.089,-1.7),(.448,.696,.058,-2.8),
                    (.691,.556,.093,1.3),(.377,.215,.07,1.5),(.17,.61,.055,2.1)):
        dx,dy=u-a,v-b
        angle=c*np.exp(-(dx*dx+dy*dy)/w**2)
        co,si=np.cos(angle),np.sin(angle)
        u,v=a+co*dx-si*dy,b+si*dx+co*dy
    n=layers(u,v,15,.53,5)
    u+=.009*n
    v+=.008*layers(u,v,11,.51,5)+.003*np.sin(52*u)
    clouds=layers(u,v,25,.75,6,2)
    cirrus=layers(u,v,38,.68,5,4)
    fine=layers(x*.34+.5,y*.34+.5,92,.88,5,1.5)
    cloud=clamp(.41*clouds+.16*cirrus+.14*fine-.18)
    cloud*=.8+.2*np.sin(v*56+1.9)
    cloud+=.22*clamp(.37*cirrus+.31)
    cloud=clamp(cloud)*clamp(r*6-.25)
    shade=np.roll(cloud,(3,6),axis=(0,1))
    ripple=layers(u,v,9,.62,5)
    glint=clamp(-.433*x-.238*y+.869*z)**48
    sea=tint(day**.72,(8,77,123))+np.float32((2,10,26))
    sea+=tint((1-z)**1.1*day**.54,(0,112,148))
    sea+=tint(glint*(.86+.25*ripple+.11*fine),(134,148,141))
    sea+=tint(ripple*day,(2,6,6))
    sea*=1-.44*shade[...,None]
    clouds=tint(clamp(sun+.175)**.58,(229,233,238))+np.float32((7,13,24))
    clouds+=tint(clamp(.16*clouds[:,:,0]/255+.17*n)*day,(27,23,16))
    world=sea+(clouds-sea)*cloud[...,None]
    rim=clamp((sun+.42)*1.15)**.6
    world+=tint((1-z)**3.6*(.22+.78*rim),(24,108,170))
    world+=tint(np.exp(-np.abs(1-r)*111)*rim,(104,148,173))
    halo=tint(.26+.74*rim,(49,168,255))
    outside=clamp((r-1)*680)
    world+=(halo-world)*outside[...,None]
    gap=np.maximum(r-1,0)
    opacity=(.75*np.exp(-gap*140)+.25*np.exp(-gap*33))*clamp((1.12-r)*50)
    save("ozeanwelt.png",world,opacity)


if __name__=="__main__":
    space()
    ocean()
    planet()
