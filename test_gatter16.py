"""Rechteckige Weiden, Futter und die Durchgänge für Tiere und Wölfe."""
import math
import unittest

from gehege import close_fence, free_pasture
from inventar16 import bait, carried, drop, drop_food, eat_bait, limit, pickup
from regeln import ESSENSLIMIT
from simulation import World, Animal
from tierwege import between
from werkstatt import Fence
from woelfe import Wolf, blocked


class TorTests(unittest.TestCase):
    def setUp(self):
        w=self.w=World(338)
        for p in w.people:
            p.manual=True
            p.needs.eat(3)
            p.needs.drink("Bach")
        self.f=Fence.rectangle((-500,100),(-494,103))
        self.p=w.people[0]
        self.p.pos=self.f.pos
        self.a=Animal("Schaf",(-497,80),1)
        w.animals=[self.a]
        w.chest.food=4

    def test_plan_mit_material_vor_ort(self):
        w,p,f=self.w,self.p,self.f
        self.assertEqual((f.size,f.length,f.capacity),((6,3),18,18))
        self.assertEqual(f,Fence.rectangle((-494,103),(-500,100)))
        self.assertFalse(w.command(p,"Zaun",f))
        p.bag["Holz"]=36
        self.assertTrue(drop(w,p,"Holz",36))
        p.pos=(-565,102)
        self.assertTrue(w.command(p,"Zaun",f))
        w.advance(93)
        self.assertFalse(w.fences)
        w.advance(5)
        self.assertEqual(w.fences,[f])
        self.assertFalse(w.ground)
        self.assertTrue(f.closed)
        self.assertFalse(free_pasture(w,Fence.rectangle((-501,100),(-420,104))))

    def test_keine_beschraenkung_auf_feste_masse(self):
        f=Fence.rectangle((-500,100),(-325,153))
        self.assertTrue(free_pasture(self.w,f))
        self.assertEqual(f.length,456)
        self.assertFalse(Fence.rectangle((-500,100),(-500,153)))
        self.assertFalse(free_pasture(self.w,Fence.rectangle((-1999,0),(-1000,10))))

    def test_herde_umgeht_ein_grosses_gehege(self):
        w=World(338)
        a=w.animals[0]
        old=a.trail
        x,y=between(*old.points[:2],.5)
        f=Fence.rectangle((x-20,y-12),(x+20,y+12))
        self.assertTrue(free_pasture(w,f))
        close_fence(w,f)
        self.assertIsNot(old,a.trail)
        self.assertFalse(any(f.blocks(p,q) for p,q in zip(a.trail.points,a.trail.points[1:])))
        self.assertIs(World(338).animals[0].trail,old)

    def test_tor_ist_der_einzige_zugang(self):
        f=self.f
        self.assertTrue(blocked(f.pos,(-497,110),[f]))
        f.opened=True
        self.assertFalse(blocked(f.pos,(-497,110),[f]))
        self.assertFalse(blocked(f.pos,(-499,110),[f]))
        self.assertTrue(blocked((-499,101),(-499,110),[f]))
        self.assertTrue(blocked((-500,98),(-500,109),[f]))
        self.assertTrue(blocked((-497,80),(-497,150),[f]))
        self.assertTrue(blocked((-550,102),(-490,102),[f]))

    def test_wolf_muss_zum_offenen_tor_und_kann_nicht_durch_die_wand_beissen(self):
        w,f,a=self.w,self.f,self.a
        a.home=f.pos
        close_fence(w,f)
        f.opened=True
        wolf=Wolf((-497,80),(-497,99),prey=a)
        wolf.caught_at=w.time-30
        w._bite_animal(wolf,f.pos)
        self.assertTrue(a.alive)
        self.assertIsNone(wolf.caught_at)
        for _ in range(12):
            last=wolf.pos
            wolf.walk(f.pos,2.5,1,[],w)
            self.assertFalse(f.blocks(last,wolf.pos))
        self.assertEqual(wolf.pos,f.gate)
        f.opened=False
        self.assertFalse(w._huntable(a))

    def test_futter_am_boden_lockt_tier_durch_das_offene_tor(self):
        w,p,f,a=self.w,self.p,self.f,self.a
        close_fence(w,f)
        self.assertTrue(drop_food(w,p,f.pos))
        w.advance(6)
        self.assertEqual(a.position(w.time),a.home)
        self.assertTrue(w.command(p,"Gatter",f))
        last=a.position(w.time)
        for _ in range(32):
            w.advance(1)
            now=a.position(w.time)
            self.assertLess(math.dist(last,now),13.51)
            self.assertFalse(blocked(last,now,[f]))
            last=now
        self.assertIs(a.pen,f)
        self.assertFalse(list(bait(w)))
        self.assertTrue(w.command(p,"Gatter",f))
        w.advance(90)
        self.assertTrue(f.closed)
        self.assertIs(a.pen,f)
        self.assertFalse(w._huntable(a))
        self.assertTrue(w.command(p,"Gatter",f))
        w.advance(75)
        self.assertIsNone(a.pen)
        self.assertTrue(w._huntable(a))

    def test_lockfutter_auftrag_und_automatisches_schliessen(self):
        w,p,f,a=self.w,self.p,self.f,self.a
        close_fence(w,f)
        self.assertTrue(w.command(p,"Lockfutter",f,auto=True))
        w.advance(2)
        self.assertEqual(w.chest.food,3)
        self.assertTrue(f.opened)
        w.advance(38)
        self.assertTrue(f.closed)
        self.assertIs(a.pen,f)
        self.assertFalse(list(bait(w)))

    def test_entferntes_futter_lockt_nicht_mehr(self):
        w,p,f,a=self.w,self.p,self.f,self.a
        close_fence(w,f)
        self.assertTrue(w.command(p,"Lockfutter",f))
        w.advance(3)
        self.assertTrue(a.pen_trip)
        self.assertTrue(eat_bait(w,next(bait(w))))
        w.advance(26)
        self.assertIsNone(a.pen)
        self.assertIsNone(a.pen_trip)

    def test_kein_futter_kein_zutritt(self):
        w,p,f,a=self.w,self.p,self.f,self.a
        close_fence(w,f)
        w.chest.food=0
        self.assertFalse(w.command(p,"Lockfutter",f))
        self.assertTrue(w.command(p,"Gatter",f))
        w.advance(90)
        self.assertTrue(f.opened)
        self.assertIsNone(a.pen)
        self.assertEqual(a.position(w.time),a.home)

    def letztes_futter_aufheben(self):
        w,p,f=self.w,self.p,self.f
        w.chest_pos=(-470,110)
        w.chest.food=1
        w.animals=[]
        close_fence(w,f)
        self.assertTrue(w.command(p,"Lockfutter",f))
        w.advance(2)
        self.assertEqual(w.chest.food,0)
        self.assertTrue(pickup(w,p,next(bait(w))))
        self.assertEqual(carried(p)["Futter"],1)
        self.assertFalse(list(bait(w)))

    def test_aufgehobener_barren_erneut_als_lockfutter(self):
        w,p,f=self.w,self.p,self.f
        self.letztes_futter_aufheben()
        self.assertTrue(w.command(p,"Lockfutter",f))
        w.advance(2)
        self.assertEqual(w.chest.food,0)
        self.assertEqual(carried(p)["Futter"],0)
        self.assertEqual([s.count for s in bait(w)],[1])

    def test_aufgehobenen_barren_essen_und_tageslimit_beachten(self):
        w,p=self.w,self.p
        self.letztes_futter_aufheben()
        p.needs.eaten=ESSENSLIMIT
        self.assertFalse(w.command(p,"Essen"))
        self.assertEqual(carried(p)["Futter"],1)
        p.needs.eaten=0
        self.assertTrue(w.command(p,"Essen"))
        self.assertEqual(p.needs.eaten,1)
        self.assertEqual(carried(p)["Futter"],0)
        self.assertEqual(w.chest.food,0)
        self.assertFalse(w.command(p,"Essen"))

    def test_aufgehobener_barren_bei_hunger_in_automatik(self):
        w,p=self.w,self.p
        self.letztes_futter_aufheben()
        p.needs.eaten=0
        self.assertTrue(w.command(p,"Auto"))
        self.assertEqual(p.needs.eaten,1)
        self.assertEqual(carried(p)["Futter"],0)

    def test_aufgehobenes_futter_zurueck_ins_lager(self):
        w,p=self.w,self.p
        self.letztes_futter_aufheben()
        p.cargo="Fisch"
        self.assertTrue(w.command(p,"Lager"))
        self.assertEqual(w.chest.food,0)
        w.advance(26)
        self.assertEqual(w.chest.food,1)
        self.assertEqual(carried(p)["Futter"],0)
        self.assertEqual(p.cargo,"Fisch")

    def test_ausgelagertes_futter_bleibt_am_boden(self):
        w,p,f=self.w,self.p,self.f
        self.letztes_futter_aufheben()
        p.bag["Axt"]=1
        limit(w,p)
        self.assertEqual(p.staged["Futter"],1)
        self.assertFalse(w.command(p,"Essen"))
        self.assertFalse(w.command(p,"Lockfutter",f))
        self.assertTrue(w.command(p,"Lager"))
        w.advance(26)
        self.assertEqual(w.chest.food,0)
        self.assertEqual([s.count for s in bait(w)],[1])


if __name__=="__main__":
    unittest.main()
