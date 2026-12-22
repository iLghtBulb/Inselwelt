"""Fjordland westlich der Inseln. Karte in Metern, Höhenmodell in Kilometern."""
import math
from functools import lru_cache

import numpy as np

RADIUS=6_371_000
# Am Ostufer berührt ein kleines Kap die 100-km-Linie zur Westküste.
KAP=-101_032
FAKTOR=1.041
MITTE=(-3_040_000,-315_000)
BREITE=9_000_000
WASSER,STRAND,GRAS,STEPPE,WALD,BERG,SCHNEE,SAND,SEE,TAIGA=range(10)
NAMEN=("Meer","Strand","Grasland","Steppe","Wald","Gebirge","Schneegipfel","Wüste","See","Taiga")
FARBEN=np.array([(20,102,129),(235,205,136),(130,169,82),(183,169,87),
                  (54,121,73),(139,124,111),(229,238,238),(223,166,83),
                  (53,141,174),(59,106,95)],np.float32)
# Die großen Seen und die Höhenzüge bestimmen auch die Verteilung der Tiere.
BECKEN=((-3520,430,200,125),(-1720,-835,148,222),(-2320,88,254,99),
        (-3800,-1185,117,185),(-980,65,112,65),(-3010,-1920,190,144),
        (-2950,1550,98,67),(-2110,1740,112,75))


def moeglich(x,y):
    return -8_000_000<x<=KAP and abs(y)<5_000_000


def modell(x,y,lib=math):
    """Skalare Werte für Spielfiguren und dasselbe Höhenmodell für Bildausschnitte."""
    sin,cos,hyp=lib.sin,lib.cos,lib.hypot
    minimum=min if lib is math else lib.minimum
    maximum=max if lib is math else lib.maximum
    u=(x-KAP)/(1000*FAKTOR)
    v=y/(1000*FAKTOR)
    a,b=(u+2940)/3130,(v+315)/2570
    t=math.atan2(b,a) if lib is math else np.arctan2(b,a)
    r=(1+.125*cos(3*t-.5)+.113*sin(5*t+1.85)+.076*sin(7*t+2.8)
       +.055*cos(10*t+.7)+.035*sin(13*t-1.6)+.026*sin(23*t))
    # Durchbrochene Küste mit Fjorden und einer Halbinsel im Südosten.
    gross=sin(u*.009+sin(v*.011)*1.3)+cos(.015*v+.006*u)
    fein=(sin(u*.044+v*.035+gross*2)+sin(v*.056-.032*u+sin(v*.023)*2.1)
          +cos(v*.12+u*.16+gross*4))
    detail=sin(u*1.9-v*1.4+fein)+cos(v*3.1+u*1.1+gross)
    falten=gross*37+fein*9+detail*1.6
    kueste=(r-hyp(a,b))*2470+falten
    kueste=maximum(kueste,(1-hyp((u+1370)/650,(v-1650)/910))*730+falten)
    kueste=minimum(kueste,(hyp((u+4420)/565,(v+2420)/1020)-1)*620+falten)
    # Nichts ragt näher als das Kap an die Inseln heran.
    kap=-u-(v*v/(abs(v)+360))*(.36+.13*cos(v*.03)+.08*sin(v*.05)+.03*cos(v*.68))
    # Die Wellenlinie am Anleger trifft bei v = 0 den nächsten Punkt.
    kap-=.020*(1-cos(21*v+sin(v*46)))+.004*(1-cos(111*v))+.8*(1-cos(.87*v))
    kueste=minimum(kueste,kap)
    lake=10000.
    for cx,cy,w,h in BECKEN:
        if lib is math and (abs(u-cx)>w*1.6 or abs(v-cy)>h*1.6):
            continue
        d=(hyp((u-cx)/w,(v-cy)/h)-1)*min(w,h)+fein*6+detail*1.2
        lake=minimum(lake,d)
    # Zwei gefaltete Gebirgsketten und ein Hochland am Nordrand.
    grat=u+4550-.30*v-275*sin(v*.0021)-91*sin(v*.007)
    kamm=u+1630-.18*v+390*sin(v*.0017+1)
    hoehe=maximum(1-abs(grat+falten)/620,1-abs(kamm-falten)/390-abs(v+960)/6300)
    hoehe=maximum(hoehe,1-abs(v+2270+.17*(u+2950)+falten)/450-abs(u+2750)/4600)
    hoehe=hoehe+.096*gross+.052*fein+.022*detail
    wald=(sin(u*.0031+v*.0008)+cos(v*.0035)+gross*.52+fein*.15)
    trocken=1-hyp((u+2840)/1290,(v-930)/712)+.067*gross+.024*fein
    kalt=-v+gross*137+fein*43
    steppe=(u>-2910+150*gross)&(v>30+130*gross+55*fein)
    baum=(wald>.35)|(kalt>1280)|(u>-545+125*gross+45*fein)
    if lib is math:
        code=(WASSER if kueste<0 else STRAND if kueste<.055 else SEE if lake<0 else
              SCHNEE if hoehe>1.02 or kalt>3020 else BERG if hoehe>.65 else
              SAND if trocken>0 else TAIGA if kalt>1500 else WALD if baum else
              STEPPE if steppe or trocken>-.48 else GRAS)
    else:
        code=np.select((kueste<0,kueste<.055,lake<0,(hoehe>1.02)|(kalt>3020),hoehe>.65,
                        trocken>0,kalt>1500,baum,steppe|(trocken>-.48)),
                       (WASSER,STRAND,SEE,SCHNEE,BERG,SAND,TAIGA,WALD,STEPPE),GRAS).astype(np.uint8)
    return code,kueste,lake,hoehe,gross,fein


@lru_cache(maxsize=16384)
def biome(x,y):
    return modell(x,y)[0] if moeglich(x,y) else WASSER


def punkt(u,v):
    return round(KAP+u*1000*FAKTOR),round(v*1000*FAKTOR)


def flaeche(schritt=16000):
    """Fläche auf der Kugel in Quadratkilometern, ohne die Binnenseen."""
    x=np.arange(-8_000_000,KAP,schritt,dtype=float)[None,:]
    y=np.arange(-5_000_000,5_000_000,schritt,dtype=float)[:,None]
    code=modell(x,y,np)[0]
    return float((np.cos(y/RADIUS)*((code!=WASSER)&(code!=SEE))).sum()*(schritt/1000)**2)
