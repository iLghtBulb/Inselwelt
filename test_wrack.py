"""Selbstständige Schatzsuche, Steuerung und einmalige Beute pro Schiff."""
from boote import COVE
from test_boote import moor
import os
import unittest
from unittest.mock import patch

from regeln import DAY
from riffweg import BEACH, CENTER, ROUTE, collision
from schiffbruch import DRIFT_TIME, SALVAGE, SEARCH_TIME
from simulation import World
from test_schiffbruch import shipwreck


def prepare(w):
    for p in w.people:
        p.manual=True
    shipwreck(w)
    w.advance(DRIFT_TIME)
    w.change_weather("Sonnig")
    w.people[-1].manual=True
    p=w.people[0]
    p.pos=BEACH
    p.needs.eat(3)
    p.needs.drink("Bach")
    return p


class SalvageTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.p=prepare(self.w)
        moor(self.w,self.p,COVE)

    def test_auto_hin_und_zurueck_durch_die_fahrrinne(self):
        w,p=self.w,self.p
        loot=w.wreck.cargo.copy()
        self.assertIn(loot["Gold"],range(2,6))
        self.assertIn(loot["Eisen"],range(3,7))
        self.assertEqual(len(loot),3)
        w.command(p,"Auto")
        self.assertIs(w.salvager(),p)
        self.assertFalse(p.manual)
        self.assertFalse(p.aboard)
        self.assertFalse(w.command(p,"Boot nutzen"))
        for goal in (*ROUTE,*ROUTE[-2::-1]):
            for _ in range(90):
                before=p.pos
                w.advance(1)
                self.assertFalse(collision(before,p.pos))
                if p.pos==goal:
                    break
            self.assertEqual(p.pos,goal)
            if goal==CENTER:
                self.assertEqual(p.work,SEARCH_TIME)
                self.assertFalse(p.bag["Gold"])
                w.advance(SEARCH_TIME-1)
                self.assertFalse(p.bag["Gold"])
                w.advance(1)
                self.assertEqual(p.bag,loot)
                self.assertFalse(w.wreck.cargo)
                self.assertTrue(any("aus dem Wrack" in m[3] for m in w.messages))
        self.assertFalse(p.aboard)
        self.assertEqual(p.needs.hearts,2)
        self.assertNotIn(p.task,SALVAGE)
        self.assertIsNone(w.salvager())

    def test_baut_boot_aus_vorhandenem_holz(self):
        w,p=self.w,self.p
        self.w.boats.clear()
        p.bag["Holz"]=30
        w.command(p,"Auto")
        self.assertEqual(p.task,"Boot")
        w.advance(80)
        self.assertEqual(p.bag["Holz"],0)
        self.assertEqual(p.bag["Boot"],0)
        self.assertEqual(len(w.boats),1)
        self.assertIs(w.salvager(),p)

    def test_oststeg_bleibt_fuer_die_rueckfahrt_frei(self):
        from boote import EAST
        w,p=self.w,self.p
        w.boats.clear()
        p.pos=EAST[0]
        boat=moor(w,p,EAST)
        self.assertTrue(w.command(p,"Wrack"))
        w.advance(35)
        self.assertIs(boat.driver,p)
        self.assertEqual(boat.pos,p.pos)
        self.assertNotEqual(w.free_berth(),EAST)
        w.advance(1900)
        self.assertEqual(w.wreck.recovered_by,p.name)
        self.assertEqual((p.pos,boat.pos),EAST)
        self.assertIsNone(boat.driver)
        self.assertFalse(p.aboard)
        self.assertNotIn("Boot",p.bag)

    def test_zwei_interessenten_nur_eine_ladung(self):
        w,p=self.w,self.p
        q=w.people[1]
        q.pos=BEACH
        self.assertIs(w.boat_for(q),w.boats[0])
        self.assertTrue(w.command(p,"Wrack"))
        self.assertFalse(w.command(q,"Wrack"))
        w.advance(400)
        self.assertFalse(w.command(q,"Wrack"))
        self.assertFalse(w.command(p,"Wrack"))
        self.assertEqual(w.wreck.recovered_by,p.name)
        self.assertFalse(q.bag["Gold"])
        self.assertEqual(p.pos,BEACH)

    def test_sinkt_waehrend_der_suche(self):
        w,p=self.w,self.p
        p.pos=CENTER
        boat=w.boats[0]
        boat.home,boat.pos=boat.pos,CENTER
        boat.driver,p.boat=p,boat
        self.assertTrue(w.command(p,"Wrack"))
        w.advance(1)
        self.assertEqual(p.work,SEARCH_TIME)
        w.wreck_until=w.time+5
        w.advance(200)
        self.assertFalse(p.bag["Gold"])
        self.assertFalse(p.aboard)
        self.assertEqual(p.pos,BEACH)
        self.assertFalse(w.command(p,"Wrack"))

    def test_keine_fremde_ladung_bei_zweitem_sturm(self):
        w,p=self.w,self.p
        w.command(p,"Wrack")
        for _ in range(165):
            w.advance(1)
            if p.work:
                break
        old=w.wreck
        self.assertTrue(p.work)
        shipwreck(w)
        self.assertIsNot(old,w.wreck)
        w.advance(30)
        self.assertTrue(w.wreck.cargo)
        self.assertFalse(p.bag["Gold"])
        self.assertEqual(p.task,"Rückfahrt")

    def test_manuell_eingreifen_und_erneut_ansteuern(self):
        w,p=self.w,self.p
        w.command(p,"Wrack")
        w.advance(8)
        self.assertTrue(w.command(p,"Ziel",p.pos))
        self.assertIsNone(w.salvager())
        self.assertTrue(w.command(p,"Wrack"))
        w.advance(400)
        self.assertEqual(p.needs.hearts,2)
        self.assertEqual(p.pos,BEACH)
        self.assertTrue(p.bag["Gold"])

    def test_zeitraffer_und_mitternacht(self):
        w,p=self.w,self.p
        w.time=DAY-85
        w.command(p,"Auto")
        self.assertEqual(p.task,"Zur Küste")
        w.advance(6000/4)
        self.assertEqual(w.wreck.recovered_by,p.name)
        self.assertFalse(p.aboard)
        self.assertEqual(p.needs.hearts,2)

    def game(self):
        os.environ.setdefault("SDL_VIDEODRIVER","dummy")
        os.environ.setdefault("SDL_AUDIODRIVER","dummy")
        from spiel import Game,pg
        g=Game((1050,680),338)
        self.addCleanup(pg.quit)
        g.draw()
        return g

    def test_pause_beim_ersten_donner_auch_im_zeitraffer(self):
        g=self.game()
        w=g.world
        g.action(6000)
        self.assertFalse(g.pause_on_wreck)
        g.action("Dorfleben")
        g.draw()
        self.assertIn("Wrackpause",[cmd for _,cmd in g.buttons])
        g.action("Wrackpause")
        w.change_weather("Gewitter")
        with patch.object(w.sea_random,"random",return_value=0):
            g.tick(.25)
        self.assertTrue(g.paused)
        self.assertIsNone(g.dialog)
        self.assertEqual(w.time,w.wreck_time)
        self.assertEqual(tuple(g.map.focus),CENTER)
        g.action(10)
        g.tick(.2)
        self.assertFalse(g.paused)
        self.assertEqual(w.time,w.wreck_time+2)

    def test_dorfleben_folgen_und_rechtsklick(self):
        from spiel import pg
        from riff import wreck_at
        g=self.game()
        p=prepare(g.world)
        moor(g.world,p,COVE)
        g.action("Riff zeigen")
        g.draw()
        pixel=g.map.pixel(CENTER)
        self.assertTrue(wreck_at(g.map,pixel))
        g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=3,pos=pixel))
        self.assertIs(g.world.salvager(),p)
        g.action("Dorfleben")
        g.draw()
        btn=next(rect for rect,cmd in g.buttons if cmd=="Fahrt ansehen")
        g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=btn.center))
        self.assertTrue(g.follow)
        self.assertIs(g.chosen,p)
        self.assertIsNone(g.dialog)
        g.world.advance(400)
        g.action("Dorfleben")
        g.draw()
        self.assertNotIn("Befehl Wrack",[cmd for _,cmd in g.buttons])
