"""Kleine Pixelzeichnungen und nach Tiefe sortierte Landschaft von Fjordland."""
from functools import lru_cache
import math
import pygame as pg
import fernkarte
import festland as land
import wildnis as wild

PATTERNS={
"corn":((".........00.....",".......00440....","......054520....",".....04545420...","....054545420...","....045454120...","...054545420.00.","...045454120060.",".00545451200660.",".06045412006710.",".0670412067610..","..06702067610...","...067067610....","....0666610.....","...0711000......","....00.........."),
       ("#242535","#325337","#c37914","#ad5f26","#ffc333","#fff49b","#65a941","#acd54a")),
"kettle":(("......0000......","....00111100....","...01......10...","..01........10..","..0..........0..",".00000000000000.","0045555555555400","0300000000000030","0024433333333200",".02443222222220.",".02432222222110.",".02222222221110.","..022222211110..","...0111111110...","...0000000000..."),
          ("#191931","#29394e","#485365","#778399","#d9dece","#5bc5e4")),
"bear":(("...............00..00..","........0000..02300230.","....000033330023332230.","...0334434433334444330.","..034444443333333320300",".0333333333332333334550","02333333333332223334510","0233323333333222233300.","02333222233322222220...","0122222222222222220....",".01222000012222210.....",".01220.120.1220210.....",".01220.110.1220010.....",".011100.00.0111000.....","..0000.....00000......."),
        ("#241c2a","#382330","#593634","#855039","#a36b43","#d59c66")),
"bison":(("..........0000..........","........00344300........",".......03444433300...0..","...00003433333333300050.","..034443322323222330550.",".0333332222222222221500.","03233223222222212222220.","020332222212122212202220","010222222221222121222440",".10222222212221211221430",".0012222212121111111000.","...02220001221101010....","...02020..012100.0......","...01010..011010........","...01010..010010........","...00000..000000........"),
        ("#231d30","#352333","#573035","#875039","#b57142","#f9ebb1")),
"goat":(("..............00.00...",".............04.0440..","..............040040..","...............04440..","..0...........0022220.",".03000000000003233330.",".023333333333333332030","..03233323332333233310","..0223233233333220020.","..022222322233220..20.","..012222222222120..0..","..012100000122120.....","..02010....02020......","..01010....01010......","..00000....00000......"),
        ("#282337","#51424a","#bdb6a9","#fbf1d8","#8e755f")),
"bird":((".....00...........","...0030...........",".003320.....00000.","033320...0033320..",".02220000332200...","..0223333330000...","...00223222210440.","..0220000000000...","..000............."),
        ("#1e2a41","#455673","#a8c4c6","#f6f7e1","#ffa534")),
"cactus":(("......00.....",".....0230....",".....0230.00.","..00.02300230.",".023002300230.",".023002300230.",".02300232230.",".0230022000..","..0233220....","...000220....",".....0220....",".....0220....",".....0120....",".....0120....","....011110..."),
          ("#513d32","#276047","#398659","#8cc35c"))
}


@lru_cache(maxsize=12)
def art(name):
    rows,colors=PATTERNS[name]
    pic=pg.Surface((max(map(len,rows)),len(rows)),pg.SRCALPHA)
    for y,row in enumerate(rows):
        for x,key in enumerate(row):
            if key!=".":
                pic.set_at((x,y),colors[int(key)])
    return pic


IMAGES={"Kuh":("cow",51),"Bison":("bison",67),"Pferd":("horse",71),"Schaf":("sheep",40),
        "Barbar":("barbar",41),"Ziege":("goat",42),"Ente":("duck",30),"Bär":("bear",60),
        "Wolf":("wolf",47),"Vogel":("bird",25),"Beeren":("berries",32),"Fels":("rock",29),
        "Kaktus":("cactus",28),"Gras":("reeds",17),"Blumen":("flowers",16),
        "Baum":("tree0",53),"Tanne":("tree1",54)}
FRAMES=("cow","sheep","duck","barbar","fox","sky","sun")


def draw(s,cam,w,t):
    from karte import sprite,wolf_sprite,SEASONS
    scale=cam.scale
    unit=cam.icon_scale
    rx,ry=cam.bounds.w/(2*scale),cam.bounds.h/(2*scale)
    cx,cy=cam.focus
    # Immer nur das Sichtfeld auswerten. Im Fernblick genügt das Relief.
    if cx-rx>land.KAP or cx+rx<-8_000_000 or abs(cy)>5_000_000+ry:
        return
    season=SEASONS[w.date[3]]
    # Den Boden und alle unbeweglichen Objekte pro Blickrichtung nur einmal aufbauen.
    # Baumkronen bleiben für die Tiefensortierung von den Bodendetails getrennt.
    key=(cx,cy,tuple(cam.bounds),scale,season,cam.orbit,tuple(w.picked))
    cached=getattr(cam,"_fjord_scene",None)
    if cached and cached[0]==key:
        _,ground,stationary,boxes,moving=cached
        cam._scene.extend(stationary)
        cam.wild_boxes.extend(boxes)
    else:
        ground=pg.Surface(s.size,pg.SRCALPHA)
        ground.set_clip(cam.bounds)
        if not cam.orbit:
            fernkarte.draw(ground,cam.focus,scale,cam.bounds,True)
        moving=[]
    target=ground
    mx,my=cam.bounds.center
    def pixel(pos):
        return mx+round((pos[0]-cx)*scale),my+round((pos[1]-cy)*scale)
    def place(pos,img,size,text,left=False,phase=0,tree=False,bird=False):
        x,y=pixel(pos)
        width=max(3,round(size*unit))
        if not cam.bounds.inflate(width*3,width*3).collidepoint(x,y):
            return
        frame=int(w.time*.55+phase)%2
        if img=="wolf":
            pic=wolf_sprite(width,frame,left)
        else:
            if img in FRAMES: img+=str(frame)
            if tree and season!="spring": img+="_"+season
            pic=sprite(img,width)
            if left:
                pic=pg.transform.flip(pic,True,False)
        rect=pic.get_rect(midbottom=(x,y+round(pic.height*.12)))
        if not tree and not bird:
            pg.draw.ellipse(target,"#152839" if img.startswith("duck") else "#484e38",
                            (x-width*.34,y-width*.065,width*.7,max(1,width*.12)))
        cam._place(y if not bird else cam.bounds.bottom+1,pic,rect,tree)
        if text:
            cam.wild_boxes.append((rect,text))
    # Lesbare Grasbüschel, Dünenkanten und Lichtreflexe auch weit im Landesinneren.
    biome=land.biome(cx,cy)
    if biome and (not cached or cached[0]!=key):
        color={land.BERG:"#82726a",land.SCHNEE:"#c2d7e1",land.SAND:"#f2c37b",
               land.SEE:"#74c9df",land.GRAS:"#a0bd67",land.STEPPE:"#d9bf67"}.get(biome,"#548e54")
        step=max(8,2**round(math.log2(30/scale)))
        for i in range(math.floor((cx-rx)/step),math.ceil((cx+rx)/step)):
            for j in range(math.floor((cy-ry)/step),math.ceil((cy+ry)/step)):
                value=(i*53273+j*113251+i*j*1951)&65535
                pt=((i+(value%137)/137)*step,(j+(value%217)/217)*step)
                if cx>land.KAP-rx-200 and land.biome(*pt)!=biome:
                    continue
                x,y=pixel(pt)
                line=4+value%9 if biome in (land.SAND,land.SEE) else 2+value%4
                pg.draw.line(ground,color,(x,y),(x+line,y if line>5 else y-1),1+value%2)
    visible=set()
    def show(o):
        state=w.chases.get(o)
        if state and state.hp<=0 or o in w.picked: return
        pt=state.pos if state else o.at(w.time)
        if abs(cx-pt[0])>rx+95 or abs(cy-pt[1])>ry+95: return
        img,size=IMAGES[o.kind]
        text=o.kind
        if o.kind in wild.DANGERS:
            _,hit,hp=wild.DANGERS[o.kind]
            text+=f" · {state.hp if state else hp:g} ♥ · Treffer −{hit} ♥".replace(".",",")
        elif o.kind=="Beeren":
            text+=" · ¼ Barren"
        left=math.cos(w.time*.057+o.phase)<0 if o.kind=="Vogel" else math.sin(w.time*.037+o.phase)>0
        place(pt,img,size*o.size,text,o.kind in wild.ANIMALS and left,o.phase,img.startswith("tree"),o.kind=="Vogel")
    if not cached or cached[0]!=key:
        if scale>=.115 and rx<=5000 and ry<=5000:
            for obj in wild.around(cam.focus,rx,ry):
                if obj.kind in wild.ANIMALS:
                    moving.append(obj)
                elif scale>=.24 or obj.phase<=1.3:
                    show(obj)
        cam._fjord_scene=(key,ground,tuple(cam._scene),tuple(cam.wild_boxes),moving)
    s.blit(ground,cam.bounds,cam.bounds)
    cam.trail_layer.draw(s,cam,w,"Fjordland",season)
    target=s
    if scale<.115:
        return
    for obj in moving:
        if obj in w.chases: visible.add(obj)
        show(obj)
    for obj in w.chases:
        if obj not in visible: show(obj)
    for animal in w.fjord_animals:
        if not animal.alive:
            continue
        img,size=IMAGES[animal.species]
        # Eine kleine Bewegung auf der Weide, der Abladeplatz bleibt derselbe.
        x,y=animal.home
        a=w.time*.055+animal.offset
        place((x+2*math.cos(a),y+math.sin(a)),img,size*(.64 if animal.young else 1),
              animal.species+" · vom Schiff",math.sin(a)>0,animal.offset)
    for v in w.villages:
        x,y=v.pos
        if abs(x-cx)>rx+220 or abs(y-cy)>ry+180: continue
        name=v.name
        if v.hostile:
            for a,b in ((-75,-52),(5,-28),(93,-40),(-37,54)):
                place((x+a,y+b),"tent",72,name+" · Barbaren")
            place((x+44,y+30),"fire"+str(int(t*4)%3),41,"Lagerfeuer")
            continue
        buildings=((-88,-43,"thatch"),(-14,-63,"house"),(65,-55,"thatch"),(15,9,"well"))
        if v.pos!=wild.PORT:
            buildings=((-79,-73,"house"),(-4,-39,"thatch"),(82,-72,"house"),(26,3,"well"),(131,-24,"mill"))
        for a,b,img in buildings:
            place((x+a,y+b),img,93 if img!="well" else 45,name+" · "+("Brunnen" if img=="well" else "Wohnhaus"))
        # Die Feldfrüchte folgen der jährlichen Ernte. Feste Pfade der Bauern verbinden Feld und Weide.
        def area(dx,dy,ww,hh):
            p=cam.pixel((x+dx,y+dy))
            return pg.Rect(*p,max(3,round(ww*scale)),max(3,round(hh*scale)))
        field=area(-130,6,104,75)
        pg.draw.rect(s,"#834b2b",field,border_radius=4)
        cam.wild_boxes.append((field,f"{name} · {v.harvests} Ernten · {v.grain} Vorräte"))
        for j in range(4):
            row=area(-127,10+j*18,98,12)
            pg.draw.rect(s,"#a66437",row,border_radius=2)
            for i in range(6):
                if w.date[3]=="Winter": continue
                img="corn" if j%2 else "wheat"
                place((x-119+16*i,y+21+j*18),img,20 if w.date[3]=="Frühling" else 29,
                      name+" · "+("Mais" if j%2 else "Weizen")+f" · {v.harvests} Ernten")
        pasture=area(36,7,104,82)
        pg.draw.rect(s,"#88ac53",pasture,border_radius=3)
        pg.draw.rect(s,"#5c372b",pasture,max(1,round(4*unit)),3)
        pg.draw.rect(s,"#c49454",pasture,max(1,round(1.7*unit)),3)
        for i in range(6):
            for j in range(5):
                if i not in (0,5) and j not in (0,4): continue
                post=area(34+20.8*i,3+20.5*j,4,6)
                pg.draw.rect(s,"#643d26",post)
                pg.draw.rect(s,"#e1ba76",(post.x,post.y,post.w,post.h*.45))
        for i in range(v.cattle):
            a=(56+31*(i%3) if v.cattle>4 else 65+43*(i%2))+4*math.cos(.052*w.time+i)
            b=(29+26*(i//3) if v.cattle>4 else 33+37*(i//2))+5*math.sin(.04*w.time+i)
            place((x+a,y+b),"sheep" if i%2 else "cow",35 if i<4 else 26,
                  f"{name} · {v.cattle} Tiere · {v.cattle-4} Jungtiere",i%2)
        for i,img in enumerate(("fox","sun","sky")):
            angle=w.time*.022+i*2.15
            a=(-74,15,-9)[i]+(37,6,9)[i]*math.sin(angle)
            b=(41,56,35)[i]+(19,22,32)[i]*math.cos(angle+i)
            role=("Pflegt die Felder","Hütet die Herde","Holt Wasser")[i]
            place((x+a,y+b),img,39,name+" · "+role,math.cos(angle)<0,i)
        if v.pos==wild.PORT:
            for j in range(9):
                rect=area(land.KAP-x-45+j*6,-8,6,17)
                pg.draw.rect(s,"#724531",rect)
                pg.draw.rect(s,"#d4a364",rect.inflate(-1,-2))
        if scale>.5 or cam.show_places:
            cam.label(name+" · "+str(v.cattle)+" Tiere",*cam.pixel((x,y-125)),"#ffdf95",13)
