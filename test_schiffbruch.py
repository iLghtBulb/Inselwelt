"""Sturm, Riffschaden, Wissensaustausch und Bedienung der neuen Dorfansicht."""
import os
import unittest
from test_boote import moor, pilot
from unittest.mock import patch

from insel import terrain
from natur import LANDING, OFFSHORE
from regeln import DAY
from schiffbruch import DRIFT_TIME, WRECK_CHANCE
from riffweg import BEACH, CENTER, ROUTE, contains, collision
from simulation import World, Explorer, COLORS
from werkstatt import RECIPES


def shipwreck(w):
    w.change_weather("Gewitter")
    with patch.object(w.sea_random,"random",return_value=0):
        w.advance(1)


class SeaTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        for p in self.w.people:
            p.manual=True

    def test_sichere_route_und_schaden_nur_bei_felskontakt(self):
        w=self.w
        self.assertEqual(terrain(*CENTER),"Meer")
        self.assertEqual(terrain(*BEACH),"Strand")
        self.assertFalse(contains(LANDING) or contains(OFFSHORE))
        p=w.people[0]
        p.pos=ROUTE[-2]
        pilot(w,p)
        w.command(p,"Ziel",CENTER)
        w.advance(30)
        self.assertTrue(contains(p.pos))
        self.assertEqual(p.needs.hearts,2)
        self.assertEqual(p.pos,CENTER)
        w.command(p,"Ziel",BEACH)
        w.advance(150)
        self.assertEqual(p.needs.hearts,1)
        self.assertIsNone(p.goal)
        self.assertFalse(collision(p.pos,p.pos))
        w.command(p,"Ziel",BEACH)
        w.advance(5)
        self.assertFalse(p.needs.alive)
        self.assertEqual(w.bodies[0].name,p.name)

    def test_nur_ein_versuch_je_gewitter(self):
        w=self.w
        with patch.object(w.sea_random,"random",return_value=WRECK_CHANCE) as roll:
            w.storm_at_sea()
            roll.assert_not_called()
            w.change_weather("Gewitter")
            w.advance(200)
            roll.assert_called_once()
            self.assertIsNone(w.drifter)
            self.assertFalse(w.ship_log)
            w.change_weather("Regen")
            w.change_weather("Gewitter")
            w.advance(2)
            self.assertEqual(roll.call_count,2)

    def test_ankunft_mit_wissen_und_echtem_gepaeck_auch_bei_vollem_dorf(self):
        for size in (1,3,24):
            with self.subTest(bevoelkerung=size):
                w=World(338)
                w.people=w.people[:size]
                for i in range(3,size):
                    w.people.append(Explorer("Gast"+str(i),*COLORS[1],(-208,82)))
                for p in w.people:
                    p.manual=True
                w.time=(5*365+100)*DAY+150
                shipwreck(w)
                p=w.drifter
                self.assertIsNotNone(p)
                self.assertEqual(p.pos,CENTER)
                w.advance(DRIFT_TIME/2)
                self.assertNotEqual(p.pos,CENTER)
                self.assertEqual(len(w.people),size)
                w.advance(DRIFT_TIME/2)
                self.assertIsNone(w.drifter)
                self.assertIs(w.people[-1],p)
                self.assertEqual(p.pos,BEACH)
                self.assertGreaterEqual(p.bag["Gold"],1)
                self.assertGreaterEqual(p.bag["Eisen"],2)
                self.assertEqual(p.bag[p.trade[0]],1)
                self.assertTrue(p.arrived)
                self.assertFalse(p.parents)
                self.assertFalse(p.manual)
                self.assertTrue(w.wreck_until>w.time)
                for q in w.people:
                    for name in p.trade[1]:
                        self.assertEqual(q.mind.recipes[name],RECIPES[name].cost)
                self.assertNotIn(p.trade[0],w.people[0].bag)
                self.assertIn(p.trade[2],[entry[3] for entry in w.messages])
                self.assertEqual(len(w.ship_log),1)
                w.advance(30)
                self.assertNotIn(p.name,w.searches)

    def test_treibgut_erreicht_strand_auch_beim_tod_des_letzten_einwohners(self):
        w=self.w
        shipwreck(w)
        for p in w.people:
            w.death(p,"Test")
        self.assertFalse(w.over)
        w.advance(DRIFT_TIME)
        self.assertTrue(w.people[-1].needs.alive)
        self.assertEqual(len(w.people),4)


class VillageUITests(unittest.TestCase):
    def test_dorfleben_und_zum_riff_springen(self):
        os.environ.setdefault("SDL_VIDEODRIVER","dummy")
        os.environ.setdefault("SDL_AUDIODRIVER","dummy")
        from spiel import Game,pg
        g=Game((1050,680),338)
        self.addCleanup(pg.quit)
        w=g.world
        w.death(w.people[0],"Test")
        g.draw()
        self.assertIs(g.roster()[0],w.people[1])
        def click(action):
            button=next(rect for rect,cmd in g.buttons if cmd==action)
            g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=button.center))
            g.draw()
        click("Dorfleben")
        self.assertEqual(g.dialog,"Dorfleben")
        shipwreck(w)
        g.draw()
        w.advance(DRIFT_TIME)
        g.draw()
        click("Riff zeigen")
        self.assertIsNone(g.dialog)
        self.assertEqual(tuple(g.map.focus),CENTER)
        self.assertFalse(g.map.cave)
