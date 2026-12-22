"""Wohnrecht, gemeinsame Kiste, Stapel und Werkzeugverschleiß."""
from collections import Counter
import unittest

from ausruestung import held, left, use
import inventar16 as inv
from lager24 import ablage, einlagern, nehmen, ort, verfuegbar
from simulation import World
from werkstatt import House


class LagerTests(unittest.TestCase):
    def setUp(self):
        w=self.w=World(338)
        p,q,r=w.people
        w.chest_pos=p.pos=q.pos=r.pos=(100,120)
        self.h=House(p.pos,q.name,w.time,resident=p.name)
        w.houses.append(self.h)

    def test_privates_fach_gehoert_nur_der_festen_person(self):
        w,h=self.w,self.h
        p,q,r=w.people
        q.inside=h
        h.inside.add(q.name)
        p.bag["Gold"]=1
        q.bag["Holz"]=1
        self.assertTrue(einlagern(w,p,True,"Gold"))
        gold,=ablage(w,p,True)
        self.assertNotIn(gold,w.ground)
        self.assertFalse(inv.pay(w,p,{"Gold":1}))
        for gast in (q,r):
            self.assertIsNone(ablage(w,gast,True))
            self.assertFalse(nehmen(w,gast,True,gold))
            self.assertFalse(nehmen(w,gast,False,gold))
        self.assertFalse(einlagern(w,q,True,"Holz"))
        h.resident=q.name
        self.assertIsNone(ablage(w,p,True))
        self.assertEqual(ablage(w,q,True),[])
        self.assertFalse(nehmen(w,q,True,gold))
        self.assertTrue(einlagern(w,q,True,"Holz"))
        h.resident=p.name
        self.assertEqual(ablage(w,p,True),[gold])
        self.assertTrue(nehmen(w,p,True,gold))
        self.assertFalse(nehmen(w,p,True,gold))
        self.assertEqual(p.bag["Gold"],1)

    def test_standort_reichweite_und_ausgeschiedene(self):
        w,p=self.w,self.w.people[0]
        self.assertEqual(ort(w,p,True),p.pos)
        self.h.roof=""
        self.assertIsNone(ablage(w,p,True))
        w.chest_pos=None
        self.assertIsNone(ablage(w,p,False))
        self.h.roof="Ziegel"
        w.chest_pos=self.h.pos
        p.pos=(150,120)
        self.assertEqual(ablage(w,p,True),[])
        p.bag["Wolle"]=1
        self.assertTrue(einlagern(w,p,False,"Wolle"))
        wolle,=ablage(w,p,False)
        for feld,wert in (("pos",(150.01,120)),("cave",True),("forest",True),("boat",object())):
            alt=getattr(p,feld)
            setattr(p,feld,wert)
            self.assertIsNone(ablage(w,p,True))
            self.assertFalse(nehmen(w,p,False,wolle))
            setattr(p,feld,alt)
        p.needs.hearts=0
        self.assertIsNone(ablage(w,p,False))
        self.assertFalse(nehmen(w,p,False,wolle))

    def test_nur_eigene_nahe_stapel_ohne_bootsladung(self):
        w=self.w
        p,q,_=w.people
        w.collect(p,"Holz",7)
        w.collect(q,"Stein",5)
        p.freight["Eisen"]=p.bag["Eisen"]=3
        inv._put(w,p,"Kohle",10,p.pos)
        p.bag["Holz"]+=4
        fern=inv._put(w,p,"Holz",4,(151,120),owner=p)
        self.assertEqual(verfuegbar(w,p),Counter(Holz=7))
        self.assertFalse(einlagern(w,p,False,"Holz",8))
        self.assertFalse(einlagern(w,p,False,"Stein"))
        self.assertTrue(einlagern(w,p,False,"Holz",4))
        self.assertEqual((p.bag["Holz"],p.staged["Holz"],held(p,"Holz")),(7,6,1))
        self.assertTrue(einlagern(w,p,False,"Holz",3))
        self.assertEqual(p.piles,[fern])
        holz,=ablage(w,q,False)
        q.bag["Rucksack"]=1
        self.assertTrue(nehmen(w,q,False,holz,7))
        self.assertFalse(nehmen(w,p,False,holz))
        self.assertEqual((q.bag["Holz"],q.bag["Stein"],p.bag["Holz"]),(7,5,4))
        self.assertEqual(inv.carried(p),Counter())

    def test_angebrochene_buendel_bei_1000_voll(self):
        w=self.w
        p,q,_=w.people
        w.collect(p,"Weizensamen",2070)
        self.assertTrue(einlagern(w,p,False,"Weizensamen",2070))
        samen,=ablage(w,q,False)
        q.bag["Weizensamen"]=990
        self.assertTrue(nehmen(w,q,False,samen,2070))
        self.assertEqual((q.bag["Weizensamen"],samen.count),(1000,2060))
        self.assertFalse(nehmen(w,q,False,samen,2060))
        q.bag["Rucksack"]=1
        self.assertTrue(nehmen(w,q,False,samen,2060))
        self.assertEqual((q.bag["Weizensamen"],inv.slots(q)),(3060,4))
        self.assertEqual(ablage(w,p,False),[])

    def test_verschleiss_am_boden_in_hand_und_an_ersatzwerkzeug(self):
        w=self.w
        p,q,_=w.people
        p.bag["Spitzhacke"]=3
        p.wear["Spitzhacke"]=5
        p.spare_wear["Spitzhacke"]=[2,2]
        inv.limit(w,p)
        self.assertTrue(einlagern(w,p,False,"Spitzhacke",3))
        self.assertFalse(p.piles or p.wear or p.spare_wear)
        stapel=sorted(ablage(w,q,False),key=lambda s:-s.wear)
        self.assertEqual([(s.wear,s.count) for s in stapel],[(5,1),(2,2)])
        q.bag["Rucksack"]=1
        self.assertTrue(nehmen(w,q,False,stapel[0]))
        self.assertTrue(nehmen(w,q,False,stapel[1],2))
        self.assertEqual(left(q,"Spitzhacke"),1)
        self.assertTrue(use(q,"Spitzhacke"))
        self.assertEqual(left(q,"Spitzhacke"),4)
        self.assertEqual(q.spare_wear["Spitzhacke"],[2])

    def test_essen_hat_nur_einen_oeffentlichen_vorrat(self):
        w=self.w
        p,q,_=w.people
        w.chest.food=1.5
        w.collect(p,"Futter",4)
        self.assertTrue(einlagern(w,p,True,"Futter",2))
        self.assertTrue(einlagern(w,p,False,"Futter",2))
        futter,=ablage(w,q,False)
        self.assertEqual((futter.count,w.chest.food),(3,3.5))
        w.chest.feed(p.needs,2)
        self.assertEqual(futter.count,1)
        self.assertFalse(nehmen(w,p,True,futter))
        self.assertTrue(nehmen(w,q,False,futter,3))
        self.assertFalse(nehmen(w,q,False,futter))
        self.assertEqual((w.chest.food,q.bag["Futter"]),(.5,1))
        privat,=ablage(w,p,True)
        self.assertEqual(privat.count,2)

    def test_ausruestung_und_beute(self):
        w=self.w
        p,q,_=w.people
        p.warm=True
        p.bag.update(Rucksack=1,Winterkleidung=1,Holz=5)
        self.assertTrue(einlagern(w,p,True,"Winterkleidung"))
        self.assertFalse(p.warm)
        self.assertTrue(einlagern(w,p,True,"Rucksack"))
        self.assertEqual((inv.slots(p),p.staged["Holz"]),(1,4))
        q.cargo="Fisch"
        self.assertTrue(einlagern(w,q,False,"Fisch"))
        fisch,=ablage(w,p,False)
        self.assertFalse(q.cargo)
        self.assertFalse(nehmen(w,p,False,fisch))
        self.assertTrue(einlagern(w,p,False,"Holz",5))
        self.assertTrue(nehmen(w,p,False,fisch))
        self.assertEqual(p.cargo,"Fisch")
