"""Von der freien Herde über Leder und Sattel bis zum Ritt und zum Abstieg."""
import math
import unittest

import wege
from boote import Boat, EAST
from insel import CAVE, brook, river_width, water
from regeln import DAY, RIDE_SPEED
from reiten import FOAL_INTERVAL, HORSE_LIMIT
from simulation import World, Animal
from werkstatt import House, Node, RECIPES
from woelfe import Wolf


class Pferdetests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.p,self.q,_=self.w.people
        for p in self.w.people:
            p.manual=True

    def herde(self):
        return [a for a in self.w.animals if a.species=="Pferd" and a.alive]

    def pferd(self,ort=(0,0)):
        self.w.nodes.clear()
        self.p.pos=ort
        horse=Animal("Pferd",ort,0)
        self.w.animals=[horse]
        return horse

    def aufsteigen(self,ort=(0,0)):
        horse=self.pferd(ort)
        self.p.bag["Sattel"]=1
        self.assertTrue(self.w.command(self.p,"Aufsteigen",horse))
        self.w.advance(1)
        self.assertIs(horse.rider,self.p)
        self.assertIs(self.p.horse,horse)
        self.assertTrue(horse.saddled)
        self.assertEqual(self.p.bag["Sattel"],0)
        return horse

    def test_fohlen_herde_und_eigene_zufallsfolge(self):
        w=self.w
        ohne=World(338)
        ohne.animals=[a for a in ohne.animals if a.species!="Pferd"]
        start=w.count("Pferd")
        self.assertIn(start,(2,3))
        for i in range(1,17):
            for world in (w,ohne):
                world.time=i*DAY
                world.next_day()
            self.assertEqual(w.random.getstate(),ohne.random.getstate())
            if w.time==FOAL_INTERVAL:
                self.assertEqual(w.count("Pferd"),start+1)
                foal=self.herde()[-1]
                self.assertEqual(len(foal.parents),2)
                self.assertIsNot(foal.parents[0],foal.parents[1])
                self.assertTrue(foal.young)
                self.assertLessEqual(min(math.dist(foal.home,a.position(w.time)) for a in foal.parents),24.01)
                self.assertTrue(all(not water(*foal.position(t)) for t in range(w.time,w.time+2*DAY,17)))
            if w.time==FOAL_INTERVAL+2*DAY:
                self.assertFalse(foal.young)
                self.assertEqual(foal.hp,3)
        self.assertEqual(w.count("Pferd"),HORSE_LIMIT)

    def test_ohne_paar_kein_nachwuchs(self):
        self.pferd()
        self.w.time=FOAL_INTERVAL
        self.w.next_day()
        self.assertEqual(self.w.count("Pferd"),1)

    def test_jagd_liefert_genau_ein_leder_pro_kuh_oder_pferd(self):
        w,p=self.w,self.p
        horse=self.pferd()
        w.animals.extend([Animal("Kuh",p.pos,1),Animal("Schaf",p.pos,2)])
        self.assertFalse(w.command(p,"Pferd"))
        p.bag["Eisenschwert"]=1
        w.chest_pos=w.fire_pos=p.pos
        w.fire=True
        for species,leather,food in (("Kuh",1,20),("Schaf",1,32),("Pferd",2,32)):
            self.assertTrue(w.command(p,species))
            w.advance(12)
            self.assertEqual(p.bag["Leder"],leather)
            self.assertEqual(w.chest.food,food)
            self.assertFalse(p.cargo)
        self.assertFalse(horse.alive)
        self.assertFalse(w.command(p,"Pferd"))

    def test_sattel_erst_nach_fertigstellung_und_keine_doppelte_nutzung(self):
        w,p,q=self.w,self.p,self.q
        horse=self.pferd((30,0))
        p.pos=(0,0)
        p.bag["Leder"]=2
        self.assertFalse(w.command(p,"Sattel"))
        self.assertFalse(w.command(p,"Aufsteigen"))
        p.bag["Leder"]+=1
        self.assertTrue(w.command(p,"Sattel"))
        w.advance(RECIPES["Sattel"].seconds)
        self.assertEqual((p.bag["Sattel"],p.bag["Leder"]),(0,3))
        w.advance(1)
        self.assertEqual((p.bag["Sattel"],p.bag["Leder"]),(1,0))
        self.assertTrue(w.command(p,"Aufsteigen"))
        q.bag.update(Sattel=1,Speer=1)
        self.assertFalse(w.command(q,"Aufsteigen",horse))
        self.assertFalse(w.command(q,"Pferd",horse))
        self.assertTrue(w.command(p,"Ziel",p.pos))
        self.assertEqual(p.bag["Sattel"],1)
        self.assertTrue(w.command(p,"Aufsteigen",horse))
        w.advance(20)
        self.assertIs(horse.rider,p)
        self.assertFalse(w.command(q,"Aufsteigen",horse))
        self.assertFalse(w.command(q,"Pferd",horse))

    def test_fohlen_sind_nicht_reitbar(self):
        w,p=self.w,self.p
        w.animals=[Animal("Pferd",p.pos,0,born=w.time)]
        p.bag["Sattel"]=1
        self.assertFalse(w.command(p,"Aufsteigen",w.animals[0]))
        self.assertEqual(p.bag["Sattel"],1)

    def test_tempo_blickrichtung_und_wiederaufsteigen_ohne_zweiten_sattel(self):
        w,p=self.w,self.p
        horse=self.aufsteigen()
        self.assertTrue(w.command(p,"Ziel",(-80,0)))
        w.advance(1)
        self.assertEqual(p.pos,(-RIDE_SPEED,0))
        self.assertEqual(horse.position(w.time),p.pos)
        self.assertTrue(horse.facing_left(w.time))
        self.assertTrue(w.command(p,"Absteigen"))
        self.assertIsNone(horse.rider)
        self.assertIsNone(p.horse)
        self.assertTrue(w.command(p,"Ziel",(0,0)))
        w.advance(1)
        self.assertEqual(p.pos,(-30,0))
        self.assertEqual(horse.position(w.time),(-50,0))
        self.assertTrue(w.command(p,"Aufsteigen"))
        w.advance(11)
        self.assertIs(p.horse,horse)
        self.assertEqual(p.bag["Sattel"],0)

    def test_hindernisse_auch_im_galopp_ueber_zellgrenzen(self):
        w,p=self.w,self.p
        self.aufsteigen((63,-4))
        w.nodes.append(Node((72,0),"tree1",1))
        tree=wege.obstacles(w)[0]
        self.assertTrue(w.command(p,"Ziel",(100,-4)))
        for _ in range(30):
            old=p.pos
            w.advance(1)
            self.assertFalse(tree.crosses(old,p.pos))
        self.assertEqual(p.pos,(100,-4))

    def test_pferd_bleibt_am_ufer_bei_bootsfahrt(self):
        w,p=self.w,self.p
        horse=self.aufsteigen(EAST[0])
        boat=Boat(EAST[1],False,EAST[0],p.name)
        w.boats.append(boat)
        self.assertTrue(w.command(p,"Einsteigen",boat))
        w.advance(30)
        self.assertTrue(p.aboard)
        self.assertIsNone(p.horse)
        self.assertEqual(horse.position(w.time),EAST[0])
        self.assertFalse(w.command(p,"Aufsteigen"))

    def test_galopp_ueberspringt_keinen_bach(self):
        w,p=self.w,self.p
        ufer=brook(0)-river_width(0)
        horse=self.aufsteigen((ufer-8,0))
        p.go("Unterwegs",(ufer+80,0),"Ziel")
        w.move(p,1)
        self.assertIsNone(p.horse)
        self.assertTrue(p.swimming)
        self.assertAlmostEqual(p.pos[0],ufer+4.2,delta=0.005)
        self.assertAlmostEqual(horse.home[0],ufer,delta=0.005)
        self.assertFalse(water(*horse.home))

    def test_abstieg_am_wasser(self):
        w,p=self.w,self.p
        horse=self.aufsteigen(EAST[0])
        self.assertTrue(w.command(p,"Ziel",EAST[1]))
        w.advance(15)
        self.assertTrue(p.swimming)
        self.assertIsNone(p.horse)
        self.assertFalse(water(*horse.position(w.time)))

    def test_abstieg_vor_der_mine(self):
        w,p=self.w,self.p
        horse=self.aufsteigen(CAVE)
        self.assertTrue(w.command(p,"Höhle"))
        w.advance(1)
        self.assertTrue(p.cave)
        self.assertEqual(horse.position(w.time),CAVE)
        self.assertIsNone(p.horse)

    def test_pferd_vor_panzer_und_reiter(self):
        w,p=self.w,self.p
        horse=self.aufsteigen()
        p.bag["Eisenpanzer"]=1
        wolf=Wolf(p.pos,p.pos)
        for hp in (2,1,0):
            w._bite_person(wolf,p)
            self.assertEqual(horse.hp,hp)
            self.assertEqual((p.needs.hearts,p.wear["Eisenpanzer"]),(2,0))
        self.assertFalse(horse.alive or p.horse or horse.rider or horse.saddled)
        self.assertEqual((p.bag["Sattel"],p.bag["Leder"]),(1,0))
        w._bite_person(wolf,p)
        self.assertEqual((p.needs.hearts,p.wear["Eisenpanzer"]),(2,1))
        p.bag.clear()
        w._bite_person(wolf,p)
        self.assertEqual(p.needs.hearts,1)

    def test_reitertod_laesst_pferd_und_sattel_zurueck(self):
        w,p=self.w,self.p
        horse=self.aufsteigen()
        w.death(p,"Test")
        self.assertTrue(horse.alive and horse.saddled)
        self.assertIsNone(horse.rider)
        self.assertIsNone(p.horse)
        self.assertEqual(w.bodies[0].bag["Sattel"],0)

    def test_bewohner_sattelt_und_reitet_selbststaendig(self):
        w,p=self.w,self.p
        w.nodes.clear()
        w.animals=[Animal("Pferd",(20*i,0),i) for i in range(1,4)]
        p.pos=(0,0)
        w.houses.append(House((50,40),p.name,0))
        w.chest.food=90
        w.fire_pos=(18,-25)
        w.fire=True
        p.needs.eat(3)
        p.needs.drink("Bach")
        p.bag.update(Speer=1,Leder=3,Blumen=1)
        self.assertTrue(w.command(p,"Auto"))
        self.assertEqual(p.task,"Sattel")
        for _ in range(42):
            w.advance(1)
            if p.horse:
                break
        self.assertIs(p.horse,w.animals[0])
        self.assertEqual(p.bag["Leder"],0)
        self.assertTrue(p.mind.knows("Reiten"))
        self.assertTrue(any("Sattel" in msg[3] for msg in w.messages))
