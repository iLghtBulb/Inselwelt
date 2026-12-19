"""Kleine Sandbank nördlich des Kanals. Alle Punkte sind globale Kartenmeter."""
from functools import lru_cache
import math

CENTER=(1175,-1000)
TILT=-.34
_C,_S=math.cos(TILT),math.sin(TILT)


def edge(angle,offset=0):
    """Die Landzunge im Osten und eine kleine südliche Bucht teilen sich einen Umriss."""
    r=(1+.115*math.cos(3*angle+.9)+.055*math.sin(5*angle+.12)
       -.035*math.cos(7*angle)+.021*math.sin(11*angle+.28)+.014*math.cos(17*angle))
    a,b=111*math.cos(angle),68*math.sin(angle)
    m=r+offset/math.hypot(a,b)
    return CENTER[0]+m*(a*_C-b*_S),CENTER[1]+m*(a*_S+b*_C)


def angle_at(dx,dy):
    return math.atan2((dy*_C-dx*_S)*111,(dx*_C+dy*_S)*68)


def land(x,y):
    dx,dy=x-CENTER[0],y-CENTER[1]
    if abs(dx)>141 or abs(dy)>117:
        return False
    px,py=edge(angle_at(dx,dy))
    return dx*dx+dy*dy<=(px-CENTER[0])**2+(py-CENTER[1])**2


def _segments():
    a,b=edge(0)
    for i in range(1,241):
        x,y=edge(math.tau*i/240)
        u,v=x-a,y-b
        yield a,b,u,v,u*u+v*v,min(x,a),max(x,a),min(y,b),max(y,b)
        a,b=x,y


_SEGMENTS=tuple(_segments())


def distance(x,y):
    """Auch von der Sandbank aus beginnt das Haigebiet erst in 30 m Entfernung."""
    best=math.inf
    for px,py,u,v,l2,left,right,top,bottom in _SEGMENTS:
        dx=left-x if x<left else x-right if x>right else 0
        dy=top-y if y<top else y-bottom if y>bottom else 0
        if dx*dx+dy*dy>=best:
            continue
        dx,dy=x-px,y-py
        t=max(0,min(1,(dx*u+dy*v)/l2))
        best=min(best,(dx-u*t)**2+(dy-v*t)**2)
    return math.sqrt(best)*(-1 if land(x,y) else 1)


@lru_cache(maxsize=1)
def risk_line():
    points=[]
    for i in range(121):
        lo,hi=30,70
        for _ in range(8):
            mid=(lo+hi)*.5
            point=edge(math.tau*i/120,mid)
            if distance(*point)<30:
                lo=mid
            else:
                hi=mid
        points.append(point)
    return points


def path(a,b):
    """Bei einer Bucht trocken über den Sandrücken gehen."""
    n=math.ceil(math.dist(a,b))
    for i in range(1,n):
        if not land(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n):
            return (CENTER,)
    return ()


BERTHS=tuple((edge(i*math.tau/16,-8),edge(i*math.tau/16,13)) for i in range(16))
BUOYS=tuple(edge(i*math.tau/12,46) for i in range(12))
