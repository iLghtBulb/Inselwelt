"""Das Klippenriff bleibt bei unterschiedlichen Kameramaßstäben am selben Ort."""
from types import SimpleNamespace
import unittest


class RiffgrafikTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import karte
        import riff
        cls.karte = karte
        cls.riff = riff
        cls.pg = karte.pg
        cls.pg.font.init()

    @classmethod
    def tearDownClass(cls):
        cls.karte.font.cache_clear()
        cls.pg.font.quit()

    def setUp(self):
        self.cam = self.karte.Map()
        self.world = SimpleNamespace(time=50, wreck_until=0)

    def picture(self, t=0):
        s = self.pg.Surface(self.cam.bounds.size,self.pg.SRCALPHA)
        self.cam.labels.clear()
        self.riff.draw_reef(s,self.cam,self.world,t)
        return s

    def test_sichtbar_im_ueberblick_und_ausserhalb_des_bootswegs(self):
        x,y = self.riff.CENTER
        self.assertFalse(self.riff.contains((x,0)))
        self.assertLess(x,0)
        self.assertGreater(y,0)
        rect = self.picture().get_bounding_rect()
        self.assertTrue(self.cam.bounds.contains(rect))
        self.assertTrue(rect.collidepoint(self.cam.pixel(self.riff.CENTER)))
        self.assertEqual(self.cam.labels,[])
        self.cam.show_places = True
        self.picture()
        self.assertEqual(self.cam.labels[0][0],"Klippenriff")

    def test_wrack_verschwindet_und_wellen_bleiben_in_bewegung(self):
        def pixels(t=0):
            return self.pg.image.tobytes(self.picture(t),"RGBA")
        initial = pixels()
        self.assertNotEqual(initial,pixels(.5))
        self.world.wreck_until = 60
        self.assertNotEqual(initial,pixels())
        self.world.time = 60
        self.assertEqual(initial,pixels())

    def test_zoom_bildausschnitt_und_mine(self):
        self.cam.focus.update(self.riff.CENTER)
        previous = 0
        for zoom in (1,2,4):
            self.cam.zoom = zoom
            width = self.picture().get_bounding_rect().width
            self.assertGreater(width,previous)
            previous = width
        self.assertEqual(self.cam.labels[0][0],"Klippenriff")
        self.cam.zoom = 48
        self.world.wreck_until = 99
        self.assertTrue(self.picture().get_bounding_rect().collidepoint(self.cam.bounds.center))
        self.cam.focus.update(self.riff.ROCKS[-1][:2])
        self.assertTrue(self.picture().get_bounding_rect())
        self.cam.cave = True
        self.assertFalse(self.picture().get_bounding_rect())

    def test_rumpf_und_klickposition_in_jedem_massstab(self):
        from riffweg import ROUTE, CENTER
        self.world.wreck_until = 99
        for zoom in (1,2.2,5,8,24,48):
            if zoom>1:
                self.cam.focus.update(CENTER)
            self.cam.zoom=zoom
            self.cam.clamp()
            image=self.picture()
            keel=self.cam.pixel(CENTER)
            self.assertTrue(self.riff.wreck_at(self.cam,keel))
            self.assertEqual(image.get_at(keel).a,255)
            for wp in ROUTE[:-1]:
                self.assertFalse(self.riff.wreck_at(self.cam,self.cam.pixel(wp)))
                if zoom<=5:
                    self.assertTrue(self.cam.bounds.collidepoint(self.cam.pixel(wp)))
        self.cam.cave=True
        self.assertFalse(self.riff.wreck_at(self.cam,keel))

    def test_sichtbare_felsen_und_kollision_liegen_uebereinander(self):
        from riffweg import ROCKS, collision
        self.cam.focus.update(-820,740)
        self.cam.zoom=2.2
        image=self.picture()
        for x,y,w,h,lean in ROCKS:
            pixel=self.cam.pixel((x+lean*.4,y-h*.4))
            self.assertTrue(self.cam.bounds.collidepoint(pixel))
            self.assertEqual(image.get_at(pixel).a,255)
            self.assertTrue(collision((x,y),self.cam.meters(pixel)))
        for wreck in (True,False):
            self.assertEqual(self.riff.reef_icon(82,wreck).size,(82,82))


if __name__ == "__main__":
    unittest.main()
