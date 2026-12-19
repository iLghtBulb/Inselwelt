"""Die Wand kann nur durchs Klettern überwunden werden."""
import os
import unittest
from unittest.mock import patch

from klettern import ROCK, CLIFF, CLIMBS, climb_position
from natur import global_pos
from simulation import World


class Klettern(unittest.TestCase):
    def ready(self,ledge):
        w = World(61)
        p = w.people[2]
        p.forest = ledge.forest
        p.pos = ledge.foot
        for person in w.people:
            person.manual = True
        return w,p

    def test_aufstieg_und_abstieg(self):
        for ledge in (ROCK,CLIFF):
            w,p = self.ready(ledge)
            self.assertFalse(w.command(p,"Ziel",ledge.top))
            self.assertFalse(w.command(p,"Hinunterklettern"))
            self.assertTrue(w.command(p,"Hochklettern"))
            w.advance(1)
            self.assertEqual(p.work,CLIMBS["Hochklettern"])
            self.assertFalse(p.swimming)
            w.advance(10)
            self.assertEqual(climb_position(p),tuple((a+b)/2 for a,b in zip(ledge.top,ledge.foot)))
            w.advance(10)
            self.assertIs(p.summit,ledge)
            self.assertEqual(p.pos,ledge.top)
            self.assertFalse(p.swimming)
            self.assertFalse(w.command(p,"Holz"))
            self.assertTrue(w.command(p,"Ziel",(ledge.top[0]+8,ledge.top[1])))
            w.advance(4)
            self.assertIs(p.summit,ledge)
            self.assertTrue(w.command(p,"Hinunterklettern"))
            w.advance(1 + CLIMBS["Hinunterklettern"])
            self.assertTrue(p.needs.alive)
            self.assertIsNone(p.summit)
            self.assertEqual(p.pos,ledge.foot)
            self.assertEqual(p.swimming,not p.forest)

    def test_absturz_auch_mit_panzer(self):
        for ledge in (ROCK,CLIFF):
            w,p = self.ready(ledge)
            p.bag["Eisenpanzer"] = 1
            self.assertTrue(w.command(p,"Hochklettern"))
            w.advance(21)
            self.assertTrue(w.command(p,"Ziel",(ledge.top[0]+150,ledge.top[1])))
            w.advance(30)
            self.assertFalse(p.needs.alive)
            self.assertEqual(len(w.bodies),1)
            body = w.bodies[0]
            self.assertEqual(body.pos,ledge.foot)
            self.assertEqual(body.forest,ledge.forest)
            self.assertEqual(body.bag["Eisenpanzer"],1)
            self.assertFalse(any(q.mind.knows_death(p.name) for q in w.people))

    def test_neugier_und_sicherer_rueckweg(self):
        for ledge in (ROCK,CLIFF):
            w,p = self.ready(ledge)
            p.needs.water,p.needs.eaten = 1,3
            if ledge.forest:
                self.assertTrue(w.command(p,"Auto"))
            else:
                self.assertTrue(w.command(p,"Erkunden",auto=True))
            self.assertEqual(p.task,"Hochklettern")
            w.advance(21)
            self.assertIs(p.summit,ledge)
            self.assertIn(ledge.name,p.mind.learned)
            w.advance(40)
            self.assertIsNone(p.summit)
            self.assertEqual(p.pos,ledge.foot)
            self.assertTrue(p.needs.alive)

    def test_automatik_unterbricht_keinen_aufstieg(self):
        w,p = self.ready(ROCK)
        self.assertTrue(w.command(p,"Hochklettern"))
        w.advance(15)
        self.assertTrue(w.command(p,"Auto"))
        self.assertEqual(p.work,6)
        w.advance(6)
        self.assertIs(p.summit,ROCK)
        self.assertTrue(w.command(p,"Auto"))
        self.assertEqual(p.task,"Hinunterklettern")
        w.advance(16)
        self.assertIsNone(p.summit)
        self.assertTrue(p.needs.alive)

    def test_boot_faehrt_um_den_felsen(self):
        w,p = self.ready(ROCK)
        from test_boote import pilot
        p.pos = (-670,-217)
        pilot(w,p)
        goal = (-482,-217)
        self.assertTrue(w.command(p,"Ziel",goal))
        for _ in range(110):
            w.advance(1)
            self.assertFalse(ROCK.contains(p.pos))
        self.assertEqual(p.pos,goal)
        self.assertTrue(p.needs.alive)

    def test_anklicken_in_jeder_zoomstufe(self):
        from karte import Map
        cam = Map()
        for ledge in (ROCK,CLIFF):
            cam.focus.update(global_pos(ledge.pos,ledge.forest))
            for cam.zoom in (1,5,12,48):
                self.assertIs(cam.ledge_at(cam.pixel(cam.focus)),ledge)
                self.assertIs(cam.ledge_at(cam.pixel(global_pos(ledge.top,ledge.forest))),ledge)
        cam.cave = True
        self.assertIsNone(cam.ledge_at(cam.bounds.center))

    @patch.dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    def test_rechtsklick_abstieg_und_absturz(self):
        from spiel import Game, font, pg
        font.cache_clear()
        self.addCleanup(pg.quit)
        self.addCleanup(font.cache_clear)
        g = Game((1050,680),338)
        def click(point,button):
            g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=button,pos=point))
        for ledge in (ROCK,CLIFF):
            g.reset(338)
            p = g.chosen
            p.forest,p.pos = ledge.forest,ledge.foot
            g.map.zoom = 8
            g.map.focus.update(global_pos(ledge.pos,p.forest))
            g.draw()
            click(g.map.bounds.center,3)
            self.assertEqual(p.task,"Hochklettern")
            g.world.advance(21)
            g.draw()
            self.assertIs(p.summit,ledge)
            rect = next(box for box,action in g.buttons if action=="Befehl Hinunterklettern")
            self.assertTrue(g.map.bounds.contains(rect))
            click(rect.center,1)
            self.assertEqual(p.task,"Hinunterklettern")
            g.world.advance(16)
            self.assertIsNone(p.summit)
            g.draw()
            click(g.map.bounds.center,3)
            g.world.advance(21)
            g.draw()
            click((g.map.bounds.centerx+200,g.map.bounds.centery),3)
            g.world.advance(40)
            self.assertFalse(p.needs.alive)


if __name__ == "__main__":
    unittest.main()
