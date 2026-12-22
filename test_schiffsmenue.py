"""Fahrt und Beladung über die tatsächlichen Tasten und Schaltflächen."""
import os
import unittest
from unittest.mock import patch

import fernreise
import inventar16
from simulation import Explorer, COLORS


class SchiffsmenueTests(unittest.TestCase):
    def setUp(self):
        env=patch.dict(os.environ,SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy")
        env.start()
        self.addCleanup(env.stop)
        import spiel
        self.pg=spiel.pg
        self.addCleanup(spiel.pg.quit)
        self.addCleanup(spiel.font.cache_clear)
        spiel.font.cache_clear()
        self.g=spiel.Game((1050,680),338)
        self.w=self.g.world
        self.g.draw()

    def key(self,key):
        self.g.handle(self.pg.event.Event(self.pg.KEYDOWN,key=key))
        self.g.draw()

    def click(self,cmd):
        buttons={c:r for r,c in self.g.buttons if isinstance(c,str)}
        self.assertIn(cmd,buttons)
        self.g.handle(self.pg.event.Event(self.pg.MOUSEBUTTONDOWN,button=1,pos=buttons[cmd].center))
        self.g.draw()

    def ship(self):
        w=self.w
        v=w.werft
        v.site=fernreise.site(w)
        v.phase="Vorbereitung"
        v.holz,v.stoff,v.proviant=100,400,162
        w.chest_pos=(0,120)
        for q in w.people:
            q.manual=True
            q.pos=v.pos
            q.needs.drink("Bach")
            q.needs.eat(3)
        v.schiff=fernreise.build(w,w.people[0],v.site)
        self.g.draw()
        self.key(self.pg.K_l)
        return v.schiff

    def test_vor_dem_bau_und_ablagen(self):
        self.key(self.pg.K_b)
        self.assertTrue(self.g.map.show_ground)
        self.key(self.pg.K_i)
        self.key(self.pg.K_b)
        self.assertFalse(self.g.map.show_ground)
        self.key(self.pg.K_i)
        self.key(self.pg.K_l)
        self.assertEqual(self.g.dialog,"Schiff")
        self.click("Werft")
        self.assertEqual(self.g.dialog,"Werft")
        self.click("Schiff")
        self.key(self.pg.K_l)
        self.assertIsNone(self.g.dialog)

    def test_volle_ladeliste_und_start(self):
        w,g=self.w,self.g
        b=self.ship()
        p=w.people[0]
        p.bag.update(Holz=70,Leder=11,Weizensamen=18000,Stoff=4,Faden=12000,Eisen=7,Stein=3)
        inventar16.limit(w,p)
        w.chest.food=999999
        self.click("Schiff Tab Waren")
        self.click("Schiff Weiter")
        self.assertEqual(g.ship_page,1)
        g.handle(self.pg.event.Event(self.pg.MOUSEWHEEL,y=1))
        g.draw()
        self.click("Schiff Menge Alle")
        self.click("Schiff Laden Holz")
        self.assertEqual(b.cargo.slots,50)
        self.assertEqual(p.bag["Holz"],20)
        self.click("Schiff Menge 10")
        self.click("Schiff Entladen Holz")
        self.assertEqual(b.cargo.slots,40)
        self.click("Schiff Laden Holz")
        self.click("Schiff Tab Tiere")
        self.click("Schiff Menge 1")
        self.click("Schiff Laden Kuh")
        self.assertEqual(len(b.cargo.animals),1)
        self.click("Schiff Tab Essen")
        self.click("Schiff Menge Alle")
        self.click("Schiff Laden Proviant")
        self.assertEqual((b.cargo.slots,b.cargo.food,w.chest.food),(50,999999,0))
        self.click("Schiff Tab Personen")
        self.click("Schiff Alle")
        now=w.time
        g.tick(0.1)
        self.assertEqual(w.time,now)
        self.click("Zu")
        w.advance(25)
        self.assertEqual(len(b.occupants),3)
        self.key(self.pg.K_l)
        self.click("Schiff Start")
        self.assertTrue(g.follow)
        self.assertIs(g.chosen,b.driver)
        self.assertIsNotNone(b.voyage)
        self.key(self.pg.K_l)
        self.click("Schiff Tab Essen")
        self.assertNotIn("Schiff Entladen Proviant",[cmd for _,cmd in g.buttons])

    def test_platz_hundert_auf_letzter_seite(self):
        w,g=self.w,self.g
        b=self.ship()
        for i in range(3,101):
            q=Explorer("Gast"+str(i+1),*COLORS[i%3],b.shore)
            q.manual=True
            w.people.append(q)
        self.click("Schiff Alle")
        self.click("Zu")
        w.advance(25)
        self.key(self.pg.K_l)
        self.assertEqual(len(b.occupants),100)
        g.handle(self.pg.event.Event(self.pg.MOUSEWHEEL,y=-20))
        g.draw()
        self.assertEqual(g.ship_page,16)
        self.assertNotIn("Schiff Ein 100",[cmd for _,cmd in g.buttons])
        self.click("Schiff Folgen 99")
        self.assertIs(g.chosen,b.occupants[99])
        self.assertTrue(g.follow)

