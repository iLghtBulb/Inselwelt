"""Drehbare Ozeanwelt. Equirektanguläre Wolkendichte für alle Blickrichtungen."""
import numpy as np
from PIL import Image

if __package__:
    from .kosmos import ASSETS, clamp
else:
    from kosmos import ASSETS, clamp


WIDTH,HEIGHT=3072,1536


def blend(a,b,t):
    s=clamp((t-a)/(b-a))
    return s*s*(3-2*s)


def clouds():
    rng=np.random.default_rng(535638)
    x=np.linspace(-180,180,WIDTH,dtype=np.float32)[None,:]
    y=np.linspace(90,-90,HEIGHT,dtype=np.float32)[:,None]
    phi=np.radians(x)
    lat=np.radians(y)
    u,v=np.broadcast_arrays(x,y)
    u,v=u.copy(),v.copy()

    def field(a,b,base,falloff=.68,levels=6,stretch=1):
        # Wie im Wolkenfeld aus kosmos.py, hier mit periodischen Stützstellen
        # beidseits der Datumsgrenze. Der Mittelwert an der Naht bleibt stetig.
        ix=np.rint((a/360+.5)*WIDTH).astype(np.int32)%WIDTH
        iy=np.rint((.5-b/180)*HEIGHT).astype(np.int32).clip(0,HEIGHT-1)
        total=np.zeros_like(u)
        for i in range(levels):
            w=base<<i
            h=round(w*stretch/2)
            samples=rng.standard_normal((h,w),dtype=np.float32)
            padded=np.pad(samples,((0,0),(2,2)),mode="wrap")
            image=Image.fromarray(padded).resize((WIDTH,HEIGHT),Image.Resampling.BICUBIC,
                                                box=(2,0,w+2,h))
            total+=falloff**i*np.asarray(image)[iy,ix]
        return total

    # Breitenabhängige Höhenwinde und wandernde Fronten der gemäßigten Zonen.
    jet=3.4*np.sin(phi*4+np.sin(6*lat))+1.9*np.sin(phi*8+3*lat)
    u+=.75*field(x,y,36,.57,5)
    v+=.56*field(x,y,39,.51,5)
    # Lokaler Wirbel in der Tangentialebene. Die Gegenhemisphäre dreht entgegengesetzt.
    def vortex(cx,cy,width,strength):
        c=np.float32(np.cos(np.radians(cy)))
        dx=((u-cx+180)%360-180)*c
        dy=v-cy
        r2=(dx*dx+dy*dy)/width**2
        inside=r2<7
        angle=np.float32(-np.sign(cy)*strength)*(np.exp(-r2[inside])-.00091)
        cosine,sine=np.cos(angle)-1,np.sin(angle)
        u[inside]+=(cosine*dx[inside]-sine*dy[inside])/c
        v[inside]+=sine*dx[inside]+cosine*dy[inside]

    for cy in (-46,46):
        for i in range(10):
            vortex(-176+36*i+rng.uniform(-7,7),cy+rng.uniform(-10,10),
                   rng.uniform(7,14),rng.uniform(1.6,3.8))
    for center in ((-35,19,10,5.4),(88,17,7,5.2),(151,-25,11,4.1),
                   (26,-28,14,2.4),(-110,-19,8,4.6)):
        vortex(*center)
    u+=4.2*np.sin(np.radians(v)*8)
    v+=3.5*np.sin(np.radians(u)*4+np.sin(np.radians(v)*6))
    u+=1.65*field(u,v,22,.55,5)
    v+=1.28*field(u,v,26,.55,5)
    wet=field(u,v,18,.66,6,1.7)
    fronts=field(u,v,32,.73,7,2.1)
    wisps=field(u,v,48,.64,5,4.1)
    fine=field(x,y,140,.86,5,1.2)
    # Nahe den Polen vermeidet die Projektion auf die Äquatorebene zusammengedrückte Streifen.
    cap=blend(57,80,np.abs(y))
    px=np.cos(phi)*np.cos(lat)*57+53*np.sign(y)
    py=np.sin(phi)*np.cos(lat)*57
    polar=field(px,py,33,.73,7)
    polar+=.48*field(py,px,130,.75,5)
    # In der Konvergenzzone kompakte Quellwolken, in den Subtropen Lücken,
    # weiter polwärts ausgedehntere Bänder aus dünnen und dichten Schichten.
    tropics=np.exp(-((y-3.5*np.sin(3*phi)-2*np.cos(5*phi))/7.5)**2)
    storm_belt=np.exp(-((np.abs(y)-48+jet)/16)**2)
    density=.33*fronts+.16*wisps+.17*wet+.145*fine
    density+=.23*storm_belt+.27*tropics-.25
    cloud=clamp(density)*(.78+.22*clamp(.65+.2*wet))
    cloud+=.24*clamp(.38*wisps+.28*fronts+.31)*(.56+.44*storm_belt)
    cloud=(1-cap)*clamp(cloud)+cap*clamp(.24+.27*polar)
    # Die Inselgruppe liegt in einer natürlichen Lücke um 0° Länge und Breite.
    distance=.6*np.hypot(x,y)+.4*np.maximum(np.abs(x),np.abs(y))
    cloud*=blend(14.55,20,distance+np.clip(wet,-2,2))
    pixels=np.rint(255*clamp(cloud)).astype(np.uint8)
    pixels[:,-1]=pixels[:,0]
    return Image.fromarray(pixels)


if __name__=="__main__":
    clouds().save(ASSETS/"wolken.png")
