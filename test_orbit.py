"""Karte, Ozean und Weltraum ohne sichtbares Fenster."""
import os
import math
import unittest
from unittest.mock import patch


class OrbitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env=patch.dict(os.environ,SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy")
        cls.env.start()
        import spiel
        spiel.font.cache_clear()
        cls.spiel=spiel

    @classmethod
    def tearDownClass(cls):
        cls.spiel.font.cache_clear()
        cls.spiel.pg.quit()
        cls.env.stop()

    def setUp(self):
        self.g=self.spiel.Game((1050,680),338)
        self.cam=self.g.map
        self.g.paused=True
        self.g.draw()

    def click(self,button,position):
        pg=self.spiel.pg
        self.g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=button,pos=position))
        self.g.handle(pg.event.Event(pg.MOUSEBUTTONUP,button=button,pos=position))
        self.g.draw()

    def press(self,action):
        self.click(1,next(r.center for r,a in self.g.buttons if a==action))

    def wheel(self,steps):
        self.g.mouse=self.cam.bounds.center
        pg=self.spiel.pg
        self.g.handle(pg.event.Event(pg.MOUSEWHEEL,y=steps))
        self.g.tick(.3)
        self.g.draw()

    def test_mausrad_bis_zum_planeten_und_zurueck(self):
        self.assertTrue(self.cam.pick_points)
        self.g.follow=True
        for _ in range(13):
            self.wheel(-1)
        self.assertTrue(self.cam.orbit)
        self.assertFalse(self.g.follow)
        self.assertAlmostEqual(self.cam.zoom,self.spiel.orbit.MIN_ZOOM)
        self.assertAlmostEqual(self.cam.display_zoom,self.cam.zoom)
        self.assertEqual(self.cam.focus,(540,0))
        for targets in (self.cam.person_boxes,self.cam.pick_points,self.cam.horse_boxes,
                        self.cam.boat_boxes,self.cam.grave_boxes,self.cam.house_boxes):
            self.assertFalse(targets)
        for _ in range(11):
            self.wheel(1)
        self.assertFalse(self.cam.orbit)
        self.assertEqual(self.cam.zoom,1.)
        self.assertTrue(self.cam.pick_points)

    def test_flug_auch_in_pause_und_kein_laufbefehl_im_all(self):
        self.cam.zoom=48
        self.press("Erde")
        self.g.tick(.4)
        self.assertTrue(self.cam.zoom<self.cam.display_zoom<1)
        self.g.tick(.8)
        self.g.draw()
        self.assertAlmostEqual(self.cam.display_zoom,self.spiel.orbit.MIN_ZOOM)
        x,y=self.cam.bounds.center
        # Kleine grüne Heimat in einem blauen Ozean, Sterne außerhalb des Planeten.
        center=[self.g.screen.get_at((x+i,y+j)) for i in range(-3,4) for j in range(-2,3)]
        self.assertTrue(any(c.g>c.b for c in center))
        sea=self.g.screen.get_at((x,y+65))
        self.assertGreater(sea.b,sea.r)
        sky=[self.g.screen.get_at((i,j)).b for j in range(y-25,y+25) for i in range(20,65)]
        self.assertLess(min(sky),50)
        self.assertGreater(max(sky)-min(sky),20)
        with patch.object(self.g.world,"command") as command:
            self.click(3,(x,y))
            self.click(3,(x+240,y))
            command.assert_not_called()
        self.press("Orte")
        self.assertTrue(self.cam.show_places)
        self.click(1,(x,y))
        self.assertFalse(self.cam.orbit)
        self.assertEqual(self.cam.zoom,1.)

    def test_knopfe_und_minenzoom(self):
        self.press("Minus")
        self.assertTrue(self.cam.orbit)
        self.press("Plus")
        self.assertEqual(self.cam.zoom,1)
        self.press("Erde")
        self.press("Mitte")
        self.assertFalse(self.cam.orbit)
        self.press("Erde")
        self.press("Höhlenblick")
        self.assertTrue(self.cam.cave)
        self.assertFalse(self.cam.orbit)
        self.wheel(-45)
        self.assertEqual(self.cam.zoom,1)
        self.wheel(45)
        self.assertEqual(self.cam.zoom,12)
        self.press("Insel")
        self.assertEqual(self.cam.zoom,1)

    def earth(self):
        self.press("Erde")
        self.g.tick(1)
        self.g.draw()
        return self.cam.globe

    def drag(self,start,end):
        pg=self.spiel.pg
        self.g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=start))
        self.g.handle(pg.event.Event(pg.MOUSEMOTION,pos=end,buttons=(1,0,0)))
        self.g.handle(pg.event.Event(pg.MOUSEBUTTONUP,button=1,pos=end))
        self.g.tick(.3)
        self.g.draw()

    def test_drag_from_home_and_click_moving_island(self):
        view=self.earth()
        start=self.cam.bounds.center
        end=start[0]+82,start[1]-53
        before=self.g.world.time
        self.drag(start,end)
        self.assertTrue(self.cam.orbit)
        self.assertEqual(self.g.world.time,before)
        self.assertLess(view.lon,0)
        self.assertLess(view.lat,0)
        self.assertFalse(self.g.near_islands(start))
        self.assertEqual(self.spiel.orbit.island_point(self.cam),end)
        self.click(1,end)
        self.assertFalse(self.cam.orbit)

    def test_backside_does_not_open_map_and_marker_finds_home(self):
        view=self.earth()
        x,y=self.cam.bounds.center
        self.drag((x-255,y+10),(x+245,y+10))
        self.assertIsNone(self.spiel.orbit.island_point(self.cam))
        self.assertFalse(self.g.near_islands((x,y)))
        self.click(1,(x,y))
        self.assertTrue(self.cam.orbit)
        self.press("Orte")
        self.g.tick(.8)
        self.g.draw()
        self.assertEqual((view.lon,view.lat),(0.,0.))
        self.assertTrue(self.cam.show_places)
        self.assertTrue(self.g.near_islands((x,y)))

    def test_each_body_can_be_found_and_has_a_label(self):
        view=self.earth()
        for name in ("Sonne","Merkur","Venus","Mars","Jupiter","Saturn","Uranus","Neptun"):
            with self.subTest(name=name):
                self.press("Planeten")
                self.press("Blick "+name)
                self.g.tick(1.)
                self.g.draw()
                self.assertEqual(view.target,name)
                self.assertFalse(view.menu)
                self.assertIn(name,[obj.name for _,obj in view.labels])
                for i,(rect,obj) in enumerate(view.labels):
                    self.assertTrue(self.cam.bounds.contains(rect))
                    self.assertTrue(all(not rect.colliderect(r) for r,_ in view.labels[:i]))
                for obj,point in view.visible:
                    self.assertGreater(math.dist(point,(self.cam.bounds.w//2,self.cam.bounds.h//2)),
                                       self.spiel.orbit.radius(self.cam))
        x,y=self.cam.bounds.center
        self.drag((x,y),(x+20,y+30))
        self.assertIsNone(view.target)

    def test_clock_moves_sky_and_earth_can_hide_sun(self):
        view=self.earth()
        self.assertIn("Sonne",[o.name for o,_ in view.visible])
        self.g.world.time=1380 # 23:36 Uhr, Blick auf die Nachtseite
        self.g.draw()
        self.assertNotIn("Sonne",[o.name for o,_ in view.visible])
        self.press("Planeten")
        self.press("Blick Sonne")
        self.g.tick(1.)
        self.g.draw()
        old=view.lon
        self.assertIn("Sonne",[o.name for o,_ in view.visible])
        self.g.world.time+=350
        self.g.tick(.2)
        self.g.draw()
        self.assertNotEqual(view.lon,old)
        self.assertIn("Sonne",[o.name for o,_ in view.visible])

    def test_vertical_drag_and_return_to_map(self):
        view=self.earth()
        x,y=self.cam.bounds.center
        self.drag((x,y),(x,y+420))
        self.assertAlmostEqual(view.lat,math.pi/2)
        self.wheel(4)
        self.g.tick(1.)
        self.assertAlmostEqual(view.lat,0.)
        self.wheel(12)
        self.assertFalse(self.cam.orbit)
        self.assertTrue(self.cam.pick_points)


if __name__=="__main__":
    unittest.main()
