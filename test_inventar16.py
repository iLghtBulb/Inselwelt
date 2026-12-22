"""Traglast, Eigentum an Bodenstapeln und Verwendung in der Simulation."""
from collections import Counter
import unittest

from ausruestung import best, held, left, use
from inventar16 import (backpack, bait, capacity, carried, drop, eat_bait, equip,
                        inventory, limit, mine_cart, nearby, pay, pickup, retrieve, slots)
from simulation import World


class InventarTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.p,self.q,_=self.w.people
        self.q.pos=self.p.pos

    def test_schwert_ein_platz_und_keine_ferne_waffe(self):
        p,w=self.p,self.w
        p.bag.update(Steinschwert=1,Eisenschwert=2,Holz=6)
        limit(w,p)
        self.assertEqual(carried(p),Counter(Eisenschwert=1,Holz=1))
        self.assertEqual((slots(p),capacity(p)),(1,1))
        self.assertEqual(sum(s.count for s in w.ground),7)
        self.assertFalse(pickup(w,p,next(s for s in w.ground if s.name=="Steinschwert")))
        self.assertTrue(drop(w,p,"Eisenschwert"))
        p.pos=(999,999)
        self.assertIsNone(p.weapon)
        self.assertFalse(equip(w,p,"Steinschwert"))

    def test_rucksack_hat_acht_zusaetzliche_plaetze_und_nur_ein_schwert(self):
        p,w=self.p,self.w
        p.bag["Leder"]=2
        limit(w,p)
        self.assertFalse(backpack(w,p))
        p.bag["Leder"]+=1
        limit(w,p)
        self.assertTrue(w.command(p,"Rucksack"))
        self.assertFalse(backpack(w,p))
        self.assertEqual(p.bag["Leder"],0)
        p.bag.update(Holz=10,Steinschwert=2)
        limit(w,p)
        self.assertEqual((slots(p),capacity(p),held(p,"Steinschwert")),(9,9,1))
        self.assertTrue(drop(w,p,"Rucksack"))
        self.assertEqual((slots(p),capacity(p)),(1,1))
        self.assertEqual(sum(s.count for s in w.ground if s.name=="Holz"),9)
        pack=next(s for s in w.ground if s.name=="Rucksack")
        self.assertTrue(pickup(w,self.q,pack))
        self.assertEqual(capacity(self.q),9)

    def test_tausend_samen_pro_platz_ohne_mischen(self):
        w,p,q=self.w,self.p,self.q
        p.bag.update(Weizensamen=1999,Maissamen=500)
        limit(w,p)
        self.assertEqual(carried(p),Counter(Weizensamen=1000))
        self.assertTrue(drop(w,p,"Weizensamen",5))
        stack=next(s for s in w.ground if s.owner is p and s.name=="Weizensamen")
        self.assertTrue(pickup(w,p,stack))
        self.assertEqual((held(p,"Weizensamen"),stack.count),(1000,994))
        self.assertTrue(pickup(w,q,stack))
        self.assertEqual(q.bag["Weizensamen"],994)
        self.assertFalse(pickup(w,q,next(s for s in w.ground if s.name=="Maissamen")))
        self.assertEqual(p.bag["Weizensamen"],1000)

    def test_verschleiss_an_jedem_werkzeug(self):
        w,p,q=self.w,self.p,self.q
        p.bag.update(Spitzhacke=2)
        p.wear["Spitzhacke"]=5
        p.spare_wear["Spitzhacke"]=[2]
        limit(w,p)
        self.assertEqual(left(p,"Spitzhacke"),1)
        self.assertTrue(pickup(w,q,w.ground[0]))
        self.assertEqual(left(q,"Spitzhacke"),4)
        self.assertTrue(drop(w,q,"Spitzhacke"))
        self.assertIsNone(best(q,"Spitzhacke"))
        self.assertTrue(use(p,"Spitzhacke"))
        self.assertTrue(pickup(w,p,w.ground[0]))
        self.assertEqual(left(p,"Spitzhacke"),4)

    def test_jagdbeute_belegt_den_platz_und_kann_abgelegt_werden(self):
        w,p,q=self.w,self.p,self.q
        p.bag.update(Angel=1)
        p.cargo="Fisch"
        limit(w,p)
        self.assertEqual((held(p,"Angel"),slots(p)),(0,1))
        self.assertTrue(drop(w,p,"Fisch"))
        self.assertFalse(p.cargo)
        self.assertTrue(equip(w,p,"Angel"))
        fish=next(bait(w))
        self.assertFalse(pickup(w,p,fish))
        self.assertTrue(pickup(w,q,fish))
        self.assertEqual(q.cargo,"Fisch")
        self.assertTrue(drop(w,q,"Fisch"))
        fish=next(bait(w))
        self.assertTrue(eat_bait(w,fish))
        self.assertFalse(eat_bait(w,fish))

    def test_bau_nur_mit_vorraeten_auf_derselben_insel(self):
        w,p=self.w,self.p
        w.collect(p,"Holz",30)
        p.pos=(400,-50)
        self.assertEqual(inventory(w,p)["Holz"],30)
        p.forest=True
        self.assertEqual(inventory(w,p)["Holz"],1)
        self.assertFalse(pay(w,p,{"Holz":30}))
        p.forest=False
        p.pos=(-100_000,0)
        self.assertEqual(inventory(w,p)["Holz"],1)
        p.pos=(400,-50)
        self.assertTrue(pay(w,p,{"Holz":30}))
        self.assertFalse(w.ground or carried(p) or p.staged)

    def test_erz_nur_mit_der_lore_nach_oben(self):
        w,p=self.w,self.p
        p.cave=True
        p.depth=1
        p.bag["Spitzhacke"]=1
        w.collect(p,"Eisen",4)
        self.assertEqual(inventory(w,p)["Eisen"],4)
        p.depth=0
        self.assertFalse(inventory(w,p)["Eisen"])
        mine_cart(w,p,1)
        self.assertEqual(inventory(w,p)["Eisen"],4)
        p.cave=False
        self.assertFalse(inventory(w,p)["Eisen"])
        mine_cart(w,p,0)
        self.assertEqual(inventory(w,p)["Eisen"],4)

    def test_beim_tod_bleiben_stapel_an_ihrem_ort(self):
        w,p,q=self.w,self.p,self.q
        w.collect(p,"Holz",7)
        p.pos=(300,-123)
        w.death(p,"Test")
        self.assertEqual(w.bodies[0].bag,Counter(Holz=1))
        pile=next(nearby(w,q))
        self.assertIsNone(pile.owner)
        self.assertEqual(pile.count,6)
        self.assertTrue(pickup(w,q,pile))
        self.assertEqual((q.bag["Holz"],pile.count),(1,5))

    def test_eigenes_werkzeug_wird_vor_ort_geholt(self):
        w,p=self.w,self.p
        p.bag.update(Hacke=1,Schaufel=1)
        limit(w,p,"Hacke")
        source=p.pos
        p.pos=(source[0]+100,source[1])
        p.needs.eat(3)
        p.needs.drink("Bach")
        self.assertFalse(equip(w,p,"Schaufel"))
        self.assertTrue(retrieve(w,p,"Schaufel"))
        self.assertEqual(p.task,"Werkzeug holen")
        self.assertFalse(held(p,"Schaufel"))
        p.waypoints.clear()
        p.pos=source
        w.arrive(p)
        self.assertTrue(held(p,"Schaufel"))
        self.assertFalse(held(p,"Hacke"))

    def test_wrackladung_bleibt_bis_zum_aussteigen_im_boot(self):
        from test_boote import moor
        from boote import COVE
        from test_wrack import prepare
        w=self.w
        p=prepare(w)
        moor(w,p,COVE)
        loot=w.wreck.cargo.copy()
        self.assertTrue(w.command(p,"Wrack"))
        for _ in range(1200):
            w.advance(1)
            if p.freight:
                break
        self.assertTrue(p.aboard)
        self.assertEqual(p.freight,loot)
        self.assertFalse(carried(p))
        for _ in range(1200):
            if not p.freight:
                break
            w.advance(1)
        self.assertFalse(p.freight)
        self.assertFalse(p.aboard)
        self.assertEqual(p.bag,loot)
        self.assertLessEqual(slots(p),1)
        self.assertTrue(p.piles)

    def test_menue_rucksack_ablegen_und_aufheben(self):
        import os
        os.environ.setdefault("SDL_VIDEODRIVER","dummy")
        os.environ.setdefault("SDL_AUDIODRIVER","dummy")
        from spiel import Game,pg
        game=Game((1050,680),338)
        self.addCleanup(pg.quit)
        p=game.chosen
        p.bag["Leder"]=3
        limit(game.world,p)
        game.action("Inventar")
        game.popup()
        self.assertIn("Inventar Nähen",[cmd for _,cmd in game.buttons])
        game.action("Inventar Nähen")
        game.popup()
        self.assertEqual(capacity(p),9)
        game.action("Inventar Weg Rucksack")
        game.popup()
        self.assertEqual(capacity(p),1)
        self.assertIn("Inventar Nehmen 0",[cmd for _,cmd in game.buttons])
        game.action("Inventar Nehmen 0")
        self.assertEqual(capacity(p),9)


if __name__=="__main__":
    unittest.main()
