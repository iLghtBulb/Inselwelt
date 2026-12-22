"""Weitere Weiden, Lockfutter und die erneute Nutzung gesattelter Pferde."""
import unittest
from types import SimpleNamespace

from gehege import expand_pasture, gate_tick, hunt_stock, next_pasture
from inventar16 import bait, inventory
from regeln import DAY
from reiten import available, riding_stop
from simulation import World, Animal
from werkstatt import Fence, House, Node


class WeidenTests(unittest.TestCase):
    def setUp(self):
        self.w=w=World(338)
        for p in w.people:
            p.manual=True
            p.needs.eat(3)
            p.needs.drink("Bach")
        self.p=p=w.people[0]
        p.pos=(-497,100)
        w.chest.food=40
        w.houses=[House((-90,i*100),q.name,0) for i,q in enumerate(w.people)]
        w.animals=[Animal("Kuh",(-497+7*i,100),i) for i in range(7)]

    def test_weitere_weide_nach_dem_ersten_gatter(self):
        w,p=self.w,self.p
        w.fences=[Fence((-300,190),8,"Schaf")]
        self.assertEqual(next_pasture(w),"Kuh")
        p.bag["Holz"]=16
        sense=SimpleNamespace(carrying=False,child=False,hungry=False,thirsty=False,
                              night=False,low=False,my_house=True,flame=True,bag=inventory(w,p))
        self.assertTrue(expand_pasture(w,p,sense,"Erkunden"))
        self.assertIsNone(next_pasture(w))
        w.move(p,0)
        self.assertEqual((p.task,p.work),("Zaun",40))
        w.advance(40)
        self.assertEqual(p.bag["Holz"],0)
        sheep,cows=w.fences
        self.assertEqual((sheep.species,cows.species,cows.capacity),("Schaf","Kuh",4))
        self.assertEqual(sum(a.pen is cows for a in w.animals),4)
        self.assertFalse(any(w._huntable(a) for a in w.animals if a.pen))
        self.assertIsNone(next_pasture(w))

    def test_freie_plaetze_mit_der_passenden_tierart_besetzen(self):
        w,p=self.w,self.p
        f=Fence(p.pos,8,"Kuh",flock_time=0)
        w.fences.append(f)
        for i,a in enumerate(w.animals[:2]):
            a.pen,a.pen_slot=f,i
        sheep=Animal("Schaf",(-497,103),0)
        w.animals.append(sheep)
        p.manual=False
        gate_tick(w,1)
        self.assertEqual(p.task,"Lockfutter")
        w.move(p,0)
        self.assertEqual(w.chest.food,39)
        self.assertTrue(f.opened)
        p.manual=True
        w.advance(50)
        self.assertTrue(f.closed)
        self.assertEqual(sum(a.pen is f for a in w.animals),3)
        self.assertIsNone(sheep.pen)
        self.assertFalse(list(bait(w)))

    def test_jagd_laesst_zuchtpaare_in_beiden_gattern_am_leben(self):
        w,p=self.w,self.p
        w.animals=w.animals[:4]
        p.bag["Speer"]=1
        for i in (0,2):
            f=Fence((-497,100+i*50),8,"Kuh",flock_time=0)
            w.fences.append(f)
            for a in w.animals[i:i+2]:
                a.pen=f
        self.assertEqual(w.count("Kuh"),4)
        self.assertLessEqual(hunt_stock(w,"Kuh"),2)
        self.assertFalse(w.command(p,"Kuh",auto=True))
        w.animals.append(Animal("Kuh",(-478,111),1))
        self.assertGreater(hunt_stock(w,"Kuh"),2)
        self.assertTrue(w.command(p,"Kuh",auto=True))
        self.assertIs(p.target,w.animals[-1])

    def test_drittes_jahr_auf_dem_weg_zur_arbeit_aufsteigen(self):
        w,p=self.w,self.p
        w.time=730*DAY+140
        p.manual=False
        p.pos=(0,0)
        tree=Node((-180,0),"tree1",1)
        w.nodes=[tree]
        horse=Animal("Pferd",(-40,0),0,saddled=True)
        w.animals=[horse]
        w.move(p,1)
        self.assertEqual(p.task,"Holz")
        self.assertIs(p.target,tree)
        self.assertIs(p.ride_pickup,horse)
        self.assertFalse(available(w,w.people[1],horse))
        w.move(p,1)
        self.assertIs(p.horse,horse)
        self.assertIs(horse.rider,p)
        self.assertEqual(p.goal,tree.pos)
        self.assertEqual(p.task,"Holz")
        self.assertIs(p.target,tree)
        w.move(p,1)
        self.assertEqual(p.pos,(-90,0))
        self.assertFalse(p.bag["Sattel"])

    def test_reservierung_faellt_beim_zielwechsel_weg(self):
        w,p=self.w,self.p
        p.pos=(0,0)
        horse=Animal("Pferd",(-25,0),0,saddled=True)
        w.animals=[horse]
        p.go("Geht",(-235,0),"Erkunden")
        riding_stop(w,p)
        self.assertIsNone(p.ride_pickup)
        p.manual=False
        riding_stop(w,p)
        self.assertIs(p.ride_pickup,horse)
        p.go("Trinken")
        self.assertTrue(available(w,w.people[1],horse))
        self.assertIsNone(p.ride_pickup)

    def test_automatik_laesst_zwei_freie_pferde(self):
        w,p=self.w,self.p
        w.animals=[Animal("Pferd",(-490,110),0),Animal("Pferd",(-478,111),1)]
        p.bag["Sattel"]=1
        self.assertFalse(w.command(p,"Aufsteigen",auto=True))
        self.assertTrue(w.command(p,"Aufsteigen",w.animals[0]))


if __name__=="__main__":
    unittest.main()
