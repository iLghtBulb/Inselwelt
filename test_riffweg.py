"""Küstenverlauf, Durchfahrten und Felskontakt in globalen Metern."""
import math
import unittest

from insel import offshore, terrain
from riffweg import BEACH, CENTER, ROCKS, ROUTE, collision, contains, outline


class RiffwegTests(unittest.TestCase):
    def test_suedwestkueste_und_landepunkt(self):
        self.assertFalse(contains(BEACH))
        self.assertTrue(contains(CENTER))
        self.assertLess(offshore(*BEACH), -2)
        self.assertEqual(terrain(*BEACH),"Strand")
        self.assertEqual(terrain(*CENTER), "Meer")
        for rock in ROCKS:
            x,y = rock[:2]
            self.assertTrue(-1250 < x < 0 < y < 1250)
            for corner in outline(rock):
                self.assertTrue(contains(corner))
                self.assertGreater(offshore(*corner), 30)

    def test_hinweg_und_rueckweg_frei(self):
        self.assertEqual((ROUTE[0],ROUTE[-1]),(BEACH,CENTER))
        self.assertTrue(collision(BEACH,CENTER))
        self.assertTrue(collision(CENTER,BEACH))
        self.assertFalse(collision(CENTER,CENTER))
        for a,b in zip(ROUTE,ROUTE[1:]):
            self.assertFalse(collision(a,b))
            self.assertFalse(collision(b,a))
            length = math.ceil(math.dist(a,b))
            for i in range(1,length+1):
                p = (a[0]+(b[0]-a[0])*i/length,a[1]+(b[1]-a[1])*i/length)
                if math.dist(p,BEACH)>12:
                    self.assertEqual(terrain(*p),"Meer")
                if math.dist(p,BEACH)>30:
                    self.assertTrue(contains(p))

    def test_jeder_sichtbare_fels_ist_ein_hindernis(self):
        for x,y,w,h,_ in ROCKS:
            self.assertTrue(collision((x,y),(x,y)))
            self.assertTrue(collision((x-w,y-h/2),(x+w,y-h/2)))
            self.assertTrue(collision((x,y+h),(x,y-h)))
        # Ganz im Norden liegt eine einzelne Nadel. Auch bei einer schnellen
        # Durchfahrt mit beiden Endpunkten im freien Wasser trifft das Boot sie.
        a,b = (-1230,360),(-1100,360)
        self.assertFalse(collision(a,a))
        self.assertFalse(collision(b,b))
        self.assertTrue(collision(a,b))
        self.assertTrue(collision((-1190,347),(-1150,347)))
        self.assertFalse(collision((-1190,337),(-1150,337)))
        self.assertFalse(collision((989,0),(1520,0)))


if __name__ == "__main__":
    unittest.main()
