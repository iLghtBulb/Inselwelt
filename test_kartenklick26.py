"""Kartenklicks mit echter Grafik und eine Verfolgung ohne künstlichen Zeitraffer."""
import math
import os
import unittest
from unittest.mock import patch

import fernreise
from boote import Boat
from regeln import DAY, NIGHT
from simulation import World
from woelfe import DENS


class JagdTests(unittest.TestCase):
    def test_wolf_holt_laufenden_bewohner_ein(self):
        for dt in (1, .1):
            with self.subTest(dt=dt):
                w=World(338)
                w.time=DAY-NIGHT-1
                p=w.people[0]
                p.pos=(455,-595)
                w.nodes.clear()
                w.animals.clear()
                w.advance(1)
                wolf=w.wolves[0]
                self.assertIs(wolf.prey,p)
                self.assertEqual(p.task,"Flucht")
                self.assertAlmostEqual(math.dist(DENS[0],wolf.pos),25)
                self.assertAlmostEqual(p.pos[0],475)
                for _ in range(round(12/dt)):
                    w.advance(dt)
                    if p.needs.hearts<2:
                        break
                self.assertEqual(p.needs.hearts,1)
                self.assertGreater(p.pos[0],550)


class KartenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env=patch.dict(os.environ,SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy")
        cls.env.start()
        import spiel
        cls.spiel=spiel

    @classmethod
    def tearDownClass(cls):
        cls.spiel.pg.quit()
        cls.env.stop()

    def klick(self,g,pt):
        pg=self.spiel.pg
        for kind in (pg.MOUSEBUTTONDOWN,pg.MOUSEBUTTONUP):
            g.handle(pg.event.Event(kind,button=1,pos=pt))
        g.draw()

    def test_kiste_aus_der_ferne_und_vor_ort(self):
        g=self.spiel.Game((1300,810),338)
        p,w,c=g.chosen,g.world,g.map
        w.chest_pos=(0,0)
        w.chest.food=31
        p.pos=(-200,0)
        g.draw()
        c.focus.update(w.chest_pos)
        c.zoom=9
        g.draw()
        pt=next(r.center for r,t in c.menu_boxes if t=="Inventar Kiste")
        self.klick(g,pt)
        self.assertEqual(g.dialog,"Inventar")
        self.assertIs(g.inventory_store,False)
        self.assertEqual(g.inventory_items[0].count,31)
        self.assertIn("Inventar Lagerweg",[a for _,a in g.buttons])
        self.assertFalse(any(str(a).startswith("Inventar Entnehmen") for _,a in g.buttons))
        g.action("Zu")
        p.pos=(10,0)
        g.draw()
        self.klick(g,pt)
        self.assertIn("Inventar Entnehmen 0 1",[a for _,a in g.buttons])
        g.action("Inventar Entnehmen 0 1")
        self.assertEqual(w.chest.food,30)
        g.action("Zu")
        g.draw()
        pg=self.spiel.pg
        g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=pt))
        dest=pt[0]+35,pt[1]
        g.handle(pg.event.Event(pg.MOUSEMOTION,buttons=(1,0,0),pos=dest))
        g.handle(pg.event.Event(pg.MOUSEBUTTONUP,button=1,pos=dest))
        self.assertIsNone(g.dialog)

    def test_werft_und_grossschiff(self):
        g=self.spiel.Game((1300,810),338)
        w,p,c=g.world,g.chosen,g.map
        w.werft.site=fernreise.site(w)
        a,b=w.werft.site
        w.werft.schiff=Boat(b,False,a,p.name,large=True)
        w.boats.append(w.werft.schiff)
        g.draw()
        c.focus.update(a)
        c.zoom=9
        g.draw()
        self.klick(g,next(r.center for r,t in c.menu_boxes if t=="Werft"))
        self.assertEqual(g.dialog,"Werft")
        g.action("Zu")
        g.draw()
        rect=next(r for r,o in c.boat_boxes if o.large)
        mask=c.ship_masks[w.werft.schiff]
        pt=next((x,y) for x in range(rect.centerx,rect.right)
                for y in range(rect.centery,rect.bottom) if mask.get_at((x-rect.x,y-rect.y)))
        self.klick(g,pt)
        self.assertEqual(g.dialog,"Schiff")
        self.assertEqual(g.ship_tab,"Personen")

    def test_stumpf_unter_feuer_und_stamm_wird_ausgeblendet(self):
        from werkstatt import Node
        g=self.spiel.Game((1300,810),338)
        w,c=g.world,g.map
        g.draw()
        c.focus.update((0,0))
        c.zoom=9
        w.nodes=[Node((0,0),"tree0",1),Node((10,-4),"rock",1),Node((16,6),"berries",1)]
        w.fire_pos=(-78,0)
        w.fire=True
        w.revision+=1
        g.draw()
        pg=self.spiel.pg
        def bild():
            return pg.image.tobytes(g.screen.subsurface(c.bounds),"RGB")
        vorher=bild()
        for pt in ((-78,2),(1,1)):
            stumpf=Node(pt,"tree0",1)
            w.nodes.append(stumpf)
            w.leave_stump(stumpf)
        w.revision+=1
        g.draw()
        self.assertEqual(bild(),vorher)
        self.assertTrue(all(n.depleted for n in w.nodes[-2:]))
