"""Entscheidung im Dorf, Zusammenarbeit und Zeitraffer der Fjordlandreise."""
import os
import unittest
from unittest.mock import patch

import expedition
import fernreise
from regeln import DAY
from simulation import World
from werkstatt import House


class WerftTests(unittest.TestCase):
    def setUp(self):
        w=self.w=World(338)
        self.v=w.werft
        w.chest_pos=(0,120)
        w.chest.food=41
        for p in w.people:
            p.wait=500
            p.needs.eat(3)
            p.needs.drink("Bach")

    def dorf(self):
        w=self.w
        w.forge=(25,25)
        for i,p in enumerate(w.people):
            w.houses.append(House((i*90,160),p.name,w.time,resident=p.name))
        self.v.next=w.time

    def test_erster_vorschlag_ohne_schmiede_wird_vertagt(self):
        w,v=self.w,self.v
        v.next=w.time
        w.advance(150)
        self.assertEqual(v.phase,"Idee")
        self.assertFalse(any(v.stimmen.values()))
        self.assertGreaterEqual(len(v.stimmen),2)
        self.assertTrue(any("Schmiede" in line[-1] for line in v.messages))
        self.assertEqual(w.chest.food,41)
        self.assertIsNone(v.site)
        self.dorf()
        w.advance(150)
        self.assertTrue(v.aktiv)
        self.assertGreaterEqual(sum(v.stimmen.values()),2)
        self.assertTrue(v.pos)
        self.assertTrue(all(m in w.messages and m in w.council_messages for m in v.messages))
        self.assertTrue(any("400" in line[-1] for line in v.messages))
        self.assertEqual(v.proviant+w.chest.food,41)
        self.assertGreaterEqual(w.chest.food,21)

    def test_manuell_und_kind_stimmen_nicht_ab(self):
        self.dorf()
        w,v=self.w,self.v
        w.people[0].manual=True
        w.people[1].born=w.time
        w.advance(150)
        self.assertFalse(v.stimmen)
        self.assertFalse(v.aktiv)

    def test_scheren_spinnen_und_naehen_aus_einem_gemeinsamen_vorrat(self):
        self.dorf()
        w,v=self.w,self.v
        v.phase="Vorbereitung"
        v.maschine=(50,100)
        v.holz,v.stoff=100,399
        p,q,r=w.people
        p.bag["Schere"]=1
        w.time=120*DAY+240
        w.decide(p)
        self.assertTrue(p.werftschur)
        p.pos=p.target.position(w.time)
        p.waypoints.clear()
        w.move(p,0)
        w.move(p,10)
        self.assertEqual((v.schuren,v.wolle,v.bedarf),(1,1,0))
        self.assertEqual(p.bag["Wolle"],0)
        q.pos=w.chest_pos
        w.decide(q)
        self.assertEqual(q.task,"Segelgarn")
        w.move(q,0)
        w.move(q,239)
        self.assertEqual(v.faden,0)
        w.move(q,1)
        self.assertEqual((v.wolle,v.faden),(0,1000))
        r.pos=v.maschine
        w.decide(r)
        self.assertEqual(r.task,"Stoff")
        w.move(r,0)
        w.move(r,180)
        self.assertEqual((v.faden,v.stoff),(0,400))
        w.decide(p)
        self.assertEqual(p.task,"Großschiff")

    def test_abgeben_nur_bis_zum_bedarf(self):
        w,v=self.w,self.v
        p=w.people[0]
        v.holz=98
        v.stoff=398
        p.bag.update(Holz=5,Werkholz=6,Wolle=2,Faden=1500,Stoff=1)
        self.assertTrue(w.command(p,"Werft beliefern"))
        self.assertEqual((v.holz,v.werkholz,v.wolle,v.faden,v.stoff),(100,4,0,1000,399))
        self.assertEqual((p.bag["Holz"],p.bag["Werkholz"],p.bag["Wolle"],p.bag["Faden"]),(3,2,2,500))
        self.assertFalse(w.command(p,"Werft beliefern"))
        self.assertTrue(w.command(p,"Segelgarn"))
        self.assertEqual(p.task,"Faden")

    def test_kein_garn_aus_leerem_lager(self):
        w,v=self.w,self.v
        p,q=w.people[:2]
        self.assertFalse(w.command(p,"Segelgarn"))
        v.wolle=1
        p.pos=w.chest_pos
        self.assertTrue(w.command(p,"Segelgarn"))
        self.assertFalse(w.command(q,"Segelgarn"))
        w.move(p,0)
        w.move(p,240)
        self.assertEqual((v.faden,v.wolle),(1000,0))
        self.assertFalse(w.command(p,"Segelgarn"))

    def test_reisende_werden_nicht_im_dorf_gesucht(self):
        w,v=self.w,self.v
        v.crew=tuple(w.people[:2])
        w.time=10*DAY
        w.missing_tick()
        self.assertFalse(w.searches)
        self.assertFalse(w.search_messages)


class WerftAnzeigeTests(unittest.TestCase):
    def test_zeitraffer_stoppt_beim_ablegen_und_folgt_dem_schiff(self):
        with patch.dict(os.environ,SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy"):
            import spiel
            spiel.font.cache_clear()
            try:
                g=spiel.Game((1050,680),338)
                w=g.world
                g.draw()
                g.action("Fjordland")
                g.draw()
                self.assertIn("Werft",[cmd for _,cmd in g.buttons])
                g.handle(spiel.pg.event.Event(spiel.pg.KEYDOWN,key=spiel.pg.K_ESCAPE))
                g.handle(spiel.pg.event.Event(spiel.pg.KEYDOWN,key=spiel.pg.K_v))
                g.draw()
                self.assertEqual(g.dialog,"Werft")
                self.assertFalse(g.pause_on_ship)
                g.action("Abfahrtspause")
                v=w.werft
                v.phase="Vorbereitung"
                v.site=fernreise.site(w)
                v.holz,v.stoff,v.proviant,v.next=100,400,162,0
                w.people=w.people[:2]
                for p in w.people:
                    p.pos=v.pos
                    p.needs.eat(3)
                    p.needs.drink("Bach")
                v.schiff=fernreise.build(w,p,v.site)
                g.speed=6000
                g.tick(.2)
                self.assertEqual(v.phase,"Auf See")
                self.assertTrue(g.paused and g.follow)
                self.assertIsNone(g.dialog)
                self.assertIs(g.chosen,v.schiff.driver)
                self.assertLess(w.time,200)
                g.draw()
                g.action("Werft")
                g.draw()
                self.assertIn("Werft zeigen",[key for _,key in g.buttons])
            finally:
                spiel.font.cache_clear()
                spiel.pg.quit()


if __name__=="__main__":
    unittest.main()
