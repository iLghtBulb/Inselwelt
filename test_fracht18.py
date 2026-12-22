"""Getrennte Kapazitäten und echter Bestand im Laderaum auf beiden Seiten des Meeres."""
from collections import Counter
import math
import unittest

import fernreise as reise
import fracht
import inventar16 as inv
from ausruestung import left
from regeln import DAY
from simulation import World, Animal


class LaderaumTests(unittest.TestCase):
    def setUp(self):
        w=self.w=World(338)
        p=self.p=w.people[0]
        for q in w.people:
            q.manual=True
        v=w.werft
        v.holz,v.stoff=100,400
        v.site=reise.site(w)
        p.pos=v.pos
        v.schiff=self.b=reise.build(w,p,v.site)
        w.chest_pos=(0,120)
        self.assertTrue(fracht.docked(self.b))

    def move(self,art,name,n=None,out=False):
        return fracht.transfer(self.w,self.b,self.p,art,name,n,out)

    def test_limit_pro_stapel_und_nachfuellen(self):
        p,b,w=self.p,self.b,self.w
        p.bag.update(Holz=49,Weizensamen=1250,Maissamen=1000,Stein=4,Faden=3000)
        inv.limit(w,p)
        self.assertEqual(self.move("Waren","Holz"),49)
        self.assertEqual(self.move("Waren","Weizensamen",310),310)
        self.assertEqual(b.cargo.slots,50)
        self.assertEqual(self.move("Waren","Maissamen"),0)
        self.assertEqual(self.move("Waren","Stein"),0)
        self.assertEqual(self.move("Waren","Weizensamen"),690)
        self.assertEqual(self.move("Waren","Weizensamen"),0)
        self.assertEqual(b.cargo.goods,Counter(Weizensamen=1000,Holz=49))
        self.assertEqual(self.move("Waren","Holz",1,True),1)
        self.assertEqual(self.move("Waren","Faden"),1000)
        self.assertEqual(p.bag["Faden"],2000)
        self.assertEqual(b.cargo.slots,50)
        self.assertEqual(self.move("Waren","Holz",99,True),48)
        self.assertEqual(self.move("Waren","Faden",None,True),1000)
        self.assertEqual(self.move("Waren","Weizensamen",None,True),1000)
        self.assertEqual(b.cargo.slots,0)
        self.assertEqual(inv.inventory(w,p),Counter(Holz=49,Weizensamen=1250,
                                                   Maissamen=1000,Stein=4,Faden=3000))

    def test_futter_und_fleisch_sind_keine_waren_oder_tiere(self):
        w,b,p=self.w,self.b,self.p
        p.bag.update(Stein=50,Mais=510,Futter=13)
        p.cargo="Schaf"
        w.chest.food=230_000
        inv.limit(w,p)
        self.assertEqual(self.move("Waren","Stein"),50)
        self.assertEqual(self.move("Waren","Mais"),0)
        self.assertEqual(self.move("Essen","Mais"),510)
        self.assertEqual(self.move("Essen","Proviant"),230_013)
        self.assertEqual(b.cargo.food,230_013)
        self.assertEqual(w.chest.food,0)
        self.assertEqual(self.move("Essen","Schaf"),1)
        self.assertFalse(p.cargo)
        self.assertEqual(self.move("Tiere","Schaf",1),1)
        self.assertEqual(len(b.cargo.animals),1)
        self.assertEqual(b.cargo.slots,50)
        self.assertEqual(fracht.listing(w,b,p,"Essen",True),Counter(Mais=510,Proviant=230_013,Schaf=1))
        self.assertEqual(self.move("Essen","Proviant",None,True),230_013)
        self.assertEqual(w.chest.food,230_013)
        self.assertEqual(self.move("Essen","Proviant",None,True),0)

    def test_werkzeuge_verschleiss_und_eigentuemer(self):
        p,w=self.p,self.w
        p.bag.update(Spitzhacke=3)
        p.wear["Spitzhacke"]=5
        p.spare_wear["Spitzhacke"]=[2,4]
        inv.limit(w,p)
        self.assertEqual(len(p.piles),2)
        self.assertEqual(self.move("Waren","Spitzhacke"),3)
        self.assertFalse(p.bag["Spitzhacke"] or p.piles or p.staged or w.ground)
        self.assertFalse(p.wear or p.spare_wear)
        self.assertEqual(self.move("Waren","Spitzhacke",None,True),3)
        self.assertEqual(sorted(stack.wear for stack in w.ground),[2,4,5])
        self.assertTrue(inv.pickup(w,p,next(s for s in w.ground if s.wear==5)))
        self.assertEqual(left(p,"Spitzhacke"),1)

    def test_kein_fernzugriff_auf_andere_leute_oder_hinterlassenschaften(self):
        w,p,b=self.w,self.p,self.b
        q=w.people[1]
        q.pos=p.pos
        q.bag.update(Gold=4)
        inv.limit(w,q)
        inv._put(w,p,"Gold",2,w.chest_pos)
        inv._put(w,p,"Gold",3,p.pos)
        inv._put(w,p,"Gold",5,(550,300))
        self.assertEqual(self.move("Waren","Gold"),5)
        self.assertEqual(q.bag["Gold"],4)
        self.assertEqual(q.staged["Gold"],3)
        b.pos,b.shore=reise.ANKER,reise.HAFEN
        p.bag.update(Gold=1)
        self.assertEqual(self.move("Waren","Gold"),0)
        self.assertEqual(self.move("Waren","Gold",None,True),5)
        self.assertEqual(w.ground[-1].area,"Kontinent")
        self.assertEqual(w.ground[-1].pos,reise.HAFEN)
        b.shore,b.pos=w.werft.site
        self.assertEqual(self.move("Waren","Gold"),1)
        self.assertEqual(q.bag["Gold"],4)

    def test_fuenfzig_gleiche_tiere_ohne_verlust(self):
        w,b=self.w,self.b
        w.animals=[Animal("Kuh",(150,100),0) for _ in range(52)]
        before={id(a) for a in w.animals}
        remaining=w.animals[-1]
        remaining.hp=.5
        self.assertEqual(self.move("Tiere","Kuh"),50)
        self.assertEqual(len(w.animals),2)
        self.assertIs(w.animals[1],remaining)
        self.assertEqual(self.move("Tiere","Kuh",1),0)
        self.assertEqual(len(b.cargo.animals),50)
        self.assertEqual(b.cargo.slots,0)
        b.pos,b.shore=reise.ANKER,reise.HAFEN
        self.assertEqual(self.move("Tiere","Kuh",51,True),50)
        self.assertEqual(len({a.home for a in w.fjord_animals}),50)
        self.assertEqual(self.move("Tiere","Kuh"),50)
        b.shore,b.pos=w.werft.site
        self.assertEqual(self.move("Tiere","Kuh",None,True),50)
        self.assertEqual(len(w.animals),52)
        self.assertEqual({id(a) for a in w.animals},before)
        self.assertFalse(w.fjord_animals or b.cargo.animals)
        self.assertEqual(remaining.hp,.5)

    def test_gerittene_und_verfolgte_tiere_bleiben(self):
        w,p=self.w,self.p
        animals=[a for a in w.animals if a.species=="Pferd"]
        animals[0].rider=p
        w.people[1].target=animals[1]
        self.assertEqual(self.move("Tiere","Pferd"),len(animals)-2)
        self.assertTrue(all(any(x is a for a in w.animals) for x in animals[:2]))

    def test_nur_grosse_schiffe_nur_am_steg(self):
        w,p,b=self.w,self.p,self.b
        p.bag.update(Eisen=5)
        b.large=False
        self.assertFalse(fracht.docked(b))
        self.assertFalse(self.move("Waren","Eisen"))
        b.large=True
        b.pos=(-10200,0)
        self.assertFalse(fracht.docked(b))
        self.assertFalse(self.move("Waren","Eisen"))
        self.assertEqual(p.bag["Eisen"],5)
        b.shore,b.pos=w.werft.site
        self.assertEqual(self.move("Waren","Eisen",-3),0)
        self.assertEqual(self.move("Waren","Eisen",1.25),0)
        self.assertEqual(self.move("Waren","Eisen",99),5)
        self.assertEqual(p.bag["Eisen"],0)

    def test_ladung_bei_fahrt_und_landgang(self):
        w,p,b=self.w,self.p,self.b
        w.people=[p]
        w.weather_until=math.inf
        w.chest.food=200
        sheep=Animal("Schaf",p.pos,0,born=w.time)
        sheep.wool_at=w.time+2*DAY
        w.animals=[sheep]
        self.assertEqual(self.move("Tiere","Schaf"),1)
        self.assertEqual(self.move("Essen","Proviant"),200)
        p.bag["Werkholz"]=2
        self.assertEqual(self.move("Waren","Werkholz"),2)
        self.assertTrue(w.command(p,"Einsteigen",b))
        w.advance(28)
        self.assertTrue(w.command(p,"Überfahrt"))
        self.assertFalse(fracht.docked(b))
        self.assertEqual(self.move("Waren","Werkholz",None,True),0)
        self.assertEqual(b.cargo.food+b.voyage.food+p.needs.eaten,200)
        w.advance(2*DAY)
        self.assertIsNotNone(b.driver)
        self.assertNotIn(sheep,w.animals)
        for _ in range(DAY):
            w.advance(1)
            if not p.aboard:
                break
        self.assertFalse(p.aboard)
        self.assertEqual(b.pos,reise.ANKER)
        self.assertTrue(fracht.docked(b))
        self.assertEqual(self.move("Tiere","Schaf",1,True),1)
        self.assertIs(w.fjord_animals[0],sheep)
        self.assertEqual(self.move("Waren","Werkholz",1,True),1)
        self.assertEqual(w.ground[-1].area,"Kontinent")
        self.assertEqual(self.move("Essen","Proviant",7,True),7)
        self.assertEqual(self.move("Essen","Proviant"),7)
        self.assertEqual(self.move("Tiere","Schaf"),1)
        self.assertTrue(w.command(p,"Überfahrt"))
        b.pos=p.pos=w.werft.site[1]
        reise.arrive(w,p)
        self.assertTrue(fracht.docked(b))
        self.assertEqual(self.move("Waren","Werkholz",None,True),1)
        self.assertEqual(w.ground[-1].area,"Hauptinsel")
        self.assertEqual(self.move("Tiere","Schaf",None,True),1)
        self.assertIs(w.animals[0],sheep)
        self.assertFalse(w.fjord_animals or b.cargo.animals)
        self.assertEqual(sheep.hp,1)
        self.assertIsNotNone(sheep.trail)
        self.assertLess(math.dist(sheep.position(w.time),b.shore),160)
        self.assertEqual(b.cargo.food,191)
        w.advance(DAY)
        self.assertFalse(sheep.young)


if __name__=="__main__":
    unittest.main()
