"""Offline-Vergleich mit beobachtbaren Planetenstellungen und Winkeldurchmessern."""
from datetime import datetime
import math
import unittest

from sonnensystem import himmel


def laenge(objekt):
    x, y, _ = objekt.richtung
    return math.degrees(math.atan2(y, x))


class SonnensystemTests(unittest.TestCase):
    def test_geozentrische_richtungen_und_winkel(self):
        namen = ("Sonne", "Merkur", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptun")
        for tage in (-500_000, -9210, 0, 25.25, 365.25, 36525, 360_000, 900_000):
            bild = himmel(tage)
            self.assertIsInstance(bild, tuple)
            self.assertEqual(tuple(objekt.name for objekt in bild), namen)
            for objekt in bild:
                self.assertAlmostEqual(math.hypot(*objekt.richtung), 1, places=12)
                self.assertTrue(0 < objekt.distanz < 33)
                self.assertTrue(0 < objekt.durchmesser < .01)
                self.assertEqual(len(objekt.farbe), 3)
                self.assertTrue(all(isinstance(x, int) and 0 <= x <= 255 for x in objekt.farbe))
                self.assertTrue(math.isfinite(objekt.helligkeit))

    def test_jahreszeiten_und_fruehlingspunkt(self):
        # Bei den jahreszeitlichen Eckpunkten zeigt die Sonne nacheinander
        # ungefähr nach +X, +Y, -X, -Y der Ekliptik J2000.
        for tage, winkel in ((0, 0), (93, 90), (186, 180), (276, -90)):
            sonne = himmel(tage)[0]
            self.assertAlmostEqual(laenge(sonne), winkel, delta=1)
            self.assertLess(abs(sonne.richtung[2]), .001)
            self.assertAlmostEqual(math.degrees(sonne.durchmesser), .533, delta=.011)
            self.assertAlmostEqual(sonne.helligkeit, -26.74, delta=.04)
        self.assertAlmostEqual(laenge(himmel(.5)[0])-laenge(himmel(0)[0]), .5, delta=.01)

    def test_konjunktionen_maerz_2025(self):
        # https://wessex-astro.org.uk/wp-content/uploads/2025/03/Wessex_Sky_Notes_March_2025.pdf
        # Saturn am 12., Venus am 23. und Merkur am 24. März nahe der Sonne.
        for tag, index in ((12, 5), (23, 2), (24, 1)):
            objekte = himmel(tag-20)
            self.assertAlmostEqual(laenge(objekte[0]), laenge(objekte[index]), delta=1)
        venus = himmel(3)[2]
        self.assertLess(venus.distanz, .29)
        self.assertAlmostEqual(math.degrees(math.asin(venus.richtung[2])), 8.4, delta=.2)

    def test_jupiter_im_jahr_2026(self):
        # https://in-the-sky.org/findercharts/07jupiter_2026_1_cmyk.pdf
        for monat, groesse, mag in ((1, 45.4, -2.7), (4, 38, -2.2), (7, 31, -1.8), (10, 32.6, -1.9)):
            tage = (datetime(2026, monat, 1) - datetime(2025, 3, 20, 12)).total_seconds() / 86400
            jupiter = himmel(tage)[4]
            self.assertAlmostEqual(math.degrees(jupiter.durchmesser)*3600, groesse, delta=.25)
            self.assertAlmostEqual(jupiter.helligkeit, mag, delta=.1)

    def test_scheinbare_groesse_folgt_dem_abstand(self):
        for jetzt, spaeter in zip(himmel(0), himmel(116.5)):
            with self.subTest(objekt=jetzt.name):
                r1 = jetzt.distanz * math.sin(jetzt.durchmesser / 2)
                r2 = spaeter.distanz * math.sin(spaeter.durchmesser / 2)
                self.assertAlmostEqual(r1, r2, places=13)
                self.assertNotEqual(jetzt.distanz, spaeter.distanz)

    def test_tabellenwechsel_ohne_sprung(self):
        for jahr in (1800, 1805, 2045, 2050, 3000):
            t = (jahr-2000)*365.25 - 9210
            for a, b in zip(himmel(t-.0001), himmel(t+.0001)):
                self.assertLess(math.dist(a.richtung, b.richtung), .00002)


if __name__ == "__main__":
    unittest.main()
