"""Lesbarkeit und Klickziele auf den beiden Karten bei wechselndem Maßstab."""
import os
import unittest
from unittest.mock import patch


class ZoomTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = patch.dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
        cls.env.start()
        import spiel
        # pygame.quit() anderer Testklassen macht zuvor geladene Schriften ungültig.
        spiel.font.cache_clear()
        cls.spiel = spiel

    @classmethod
    def tearDownClass(cls):
        cls.spiel.font.cache_clear()
        cls.spiel.pg.quit()
        cls.env.stop()

    def test_gruppe_bleibt_einzeln_anklickbar(self):
        game = self.spiel.Game((1050, 680), 338)
        cam = game.map
        for person in game.world.people:
            person.pos = (-70, -12)
        cam.focus.update(game.chosen.pos)
        width = 0
        for zoom in (1, 2, 5, 12, 48):
            cam.zoom = zoom
            game.draw()
            self.assertEqual(len(cam.pick_points), len(game.world.people))
            for x, y, person in cam.pick_points:
                self.assertIs(cam.person_at((x, y)), person)
            body = cam.person_boxes[0][0]
            self.assertGreater(body.width, width)
            width = body.width
            if zoom == 1:
                # In der Übersicht hat nur die ausgewählte Figur ein Schild.
                self.assertEqual(len(cam.person_boxes), len(cam.pick_points) + 1)
                self.assertIs(cam.person_at(cam.person_boxes[-1][0].center), game.chosen)

    def test_wache_bleibt_zwischen_zwei_angreifern_sichtbar(self):
        from natur import global_pos
        game=self.spiel.Game((1050,680),338)
        w,cam=game.world,game.map
        guard=w.guards[0]
        center=global_pos(guard.pos,True)
        cam.focus.update(center)
        for p in w.people[1:]:
            p.forest=True
            p.pos=guard.pos
            p.bag["Speer"]=1
            self.assertTrue(w.command(p,"Angreifen"))
        for zoom in (1,5,12):
            cam.zoom=zoom
            game.draw()
            x,y=cam.pixel(center)
            self.assertIsNone(cam.person_at((x,y)))
            positions=[px for px,_,p in cam.pick_points if p.forest]
            self.assertLess(min(positions),x)
            self.assertGreater(max(positions),x)

    def test_erz_und_leiter_schrumpfen_mit_ihren_klickzielen(self):
        game = self.spiel.Game((1050, 680), 338)
        cam = game.map
        game.world.mine.sink(0, self.spiel.hoehle.ENTRY)
        game.action("Höhlenblick")
        cam.focus.update(0, 125)
        ladder_width = ore_width = 0
        for zoom in (1, 2, 4, 8, 12):
            cam.zoom = zoom
            game.draw()
            ladder, action, point = cam.ladders[0]
            ore, node = cam.ore_boxes[0]
            self.assertEqual(cam.ladder_at(ladder.center), (action, point))
            self.assertIs(cam.ore_at(ore.center), node)
            self.assertGreater(ladder.width, ladder_width)
            self.assertGreater(ore.width, ore_width)
            ladder_width, ore_width = ladder.width, ore.width
            if zoom == 1:
                self.assertEqual(sum(n is node for _, n in cam.ore_boxes), 1)
