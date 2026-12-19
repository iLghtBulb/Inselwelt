"""Tests der Siedlung vom Arbeitsauftrag bis zum fertigen Erzeugnis."""
import math
import unittest

from insel import water
from regeln import DAY, calendar
from siedlung import ACTIONS, HINTS, harvest_time, roof_expiry
from simulation import World
from werkstatt import House


class KalenderTests(unittest.TestCase):
    def test_jede_aussaat_wird_im_spaetsommer_des_folgejahrs_reif(self):
        jahresanfang = 0
        for jahr in range(1, 10):
            tage = 366 if jahr % 4 == 0 else 365
            for tag in (1, 100, 200, 274):
                saeen = (jahresanfang + tag - 1) * DAY + 580
                reife = harvest_time(saeen)
                self.assertEqual(reife, (jahresanfang + tage + 159) * DAY)
                datum = calendar(reife // DAY)
                self.assertEqual((datum[0], datum[1], datum[3]), (jahr + 1, 160, "Sommer"))
            jahresanfang += tage

    def test_dachalter_ueber_schaltjahre(self):
        start = 2 * DAY + 333.5
        self.assertEqual(roof_expiry(start, "Schilf"), start + (5*365 + 1)*DAY)
        self.assertEqual(roof_expiry(start, "Ziegel"), start + (10*365 + 2)*DAY)
        schalttag = 1460 * DAY
        ziel = roof_expiry(schalttag, "Schilf")
        self.assertEqual(calendar(ziel // DAY)[:2], (9, 365))


class SiedlungsTests(unittest.TestCase):
    def setUp(self):
        self.welt = World(seed=42)
        self.welt.weather_until = math.inf
        for p in self.welt.people:
            p.manual = True
        self.figur = self.welt.people[0]

    def zeitpunkt(self, tag):
        self.welt.time = tag * DAY + 180
        self.welt.settlement_tick()

    def auftrag(self, aktion, dauer=None):
        """Nur die Anreise überspringen, die echte Arbeitszeit im Spiel durchlaufen."""
        w, p = self.welt, self.figur
        self.assertTrue(w.command(p, aktion), aktion)
        p.pos = p.goal = p.waypoints[-1] if p.waypoints else p.goal
        p.waypoints.clear()
        w.move(p, 0)
        self.assertGreater(p.work, 0)
        if dauer is not None:
            self.assertEqual(p.work, dauer)
        w.advance(p.work)
        self.assertEqual(p.work, 0)

    def test_freie_ernteplaetze_und_fruehling(self):
        w, p = self.welt, self.figur
        self.assertEqual(ACTIONS, set(HINTS))
        self.assertTrue(w.reeds and w.flowers)
        self.assertFalse(any(water(*ort) for ort in w.reeds + w.flowers))
        schilf, blumen = len(w.reeds), len(w.flowers)
        andere = w.people[1]
        andere.pos = p.pos
        self.assertTrue(w.command(andere, "Schilf"))
        reserviert = andere.target
        # Die zweite Figur erhält ein anderes Bündel.
        self.auftrag("Schilf")
        self.assertIn(reserviert, w.reeds)
        self.assertEqual(len(w.reeds), schilf - 1)
        self.assertEqual(p.bag["Schilf"], 3)
        self.auftrag("Blumen")
        self.assertEqual((len(w.flowers), p.bag["Blumen"]), (blumen-1, 1))
        self.zeitpunkt(300)
        self.assertFalse(w.flowers)
        self.zeitpunkt(365)
        self.assertEqual((len(w.reeds), len(w.flowers)), (schilf, blumen))

    def test_saeen_kostet_genau_50_samen_und_einen_hackeneinsatz(self):
        w, p = self.welt, self.figur
        p.bag["Weizensamen"] = 50
        self.assertFalse(w.command(p, "Säen"))
        p.bag.update(Hacke=1, Eisenhacke=1)
        p.bag["Weizensamen"] = 49
        self.assertFalse(w.command(p, "Säen"))
        p.bag["Weizensamen"] = 100
        self.assertEqual(w.settlement_plan(p), "Säen")
        self.auftrag("Säen", 20)
        self.auftrag("Säen", 20)
        self.assertEqual(p.bag["Weizensamen"], 0)
        self.assertEqual((p.wear["Hacke"], p.wear["Eisenhacke"]), (0, 2))
        self.assertEqual(len(w.fields), 2)
        self.assertGreaterEqual(math.dist(w.fields[0].pos, w.fields[1].pos), 1)
        self.assertFalse(w.command(p, "Ernten"))

    def test_vom_feld_bis_zum_brot(self):
        w, p = self.welt, self.figur
        p.bag.update(Weizensamen=50, Hacke=1, Stein=12)
        self.auftrag("Säen", 20)
        feld = w.fields[0]
        w.time = feld.ripe - 1
        self.assertFalse(w.command(p, "Ernten"))
        w.time = feld.ripe
        w.settlement_tick()
        self.auftrag("Ernten")
        self.assertFalse(w.fields)
        self.assertEqual(p.bag["Weizen"], 1)
        self.assertFalse(w.command(p, "Mahlen"))
        self.auftrag("Mühle")
        self.assertEqual((w.mill, p.bag["Stein"]), (p.pos, 10))
        self.auftrag("Mahlen")
        self.assertEqual((p.bag["Weizen"], p.bag["Mehl"]), (0, 1))
        self.assertFalse(w.command(p, "Ofen"))
        w.fire_pos = (-118, 72)
        self.auftrag("Ofen")
        self.assertTrue(w.oven)
        self.assertEqual(p.bag["Stein"], 0)
        self.auftrag("Wasser holen")
        self.assertEqual(p.bag["Wasser"], 1)
        self.assertFalse(w.command(p, "Brot"))
        w.chest_pos = (-76, 80)
        self.assertFalse(w.command(p, "Brot"))
        w.fire = True
        self.auftrag("Brot")
        self.assertEqual((p.bag["Mehl"], p.bag["Wasser"]), (0, 0))
        self.assertEqual(w.chest.food, 2)
        self.assertFalse(w.command(p, "Brot"))

    def test_ausgegangenes_feuer_verbraucht_keine_zutaten(self):
        w, p = self.welt, self.figur
        w.oven = w.fire = True
        w.fire_pos = p.pos
        w.chest_pos = (0, 0)
        p.bag.update(Mehl=1, Wasser=1)
        self.assertTrue(w.command(p, "Brot"))
        w.move(p, 0)
        w.fire = False
        w.advance(p.work)
        self.assertEqual((p.bag["Mehl"], p.bag["Wasser"], w.chest.food), (1, 1, 0))

    def test_dachbruch_und_erneuerung_mit_beiden_materialien(self):
        w, p = self.welt, self.figur
        haus = House(p.pos, p.name, w.time + 5*DAY)
        w.houses.append(haus)
        w.settlement_tick()
        self.assertEqual(haus.expires, roof_expiry(haus.finished, "Schilf"))
        w.time = haus.expires - .5
        p.inside = haus
        haus.inside.add(p.name)
        self.assertIn(haus, w.homes)
        w.advance(.5)
        self.assertNotIn(haus, w.homes)
        self.assertIsNone(p.inside)
        self.assertFalse(haus.roof or haus.inside)
        p.bag.update(Schilf=2, Kohle=1)
        self.auftrag("Schilfdach")
        self.assertEqual(haus.roof, "Schilf")
        self.assertEqual(p.bag["Schilf"], 0)
        self.assertIn(haus, w.homes)
        self.assertFalse(w.command(p, "Ziegel"))
        w.fire_pos = w.chest_pos = p.pos
        w.oven = w.fire = True
        self.auftrag("Ziegel")
        self.assertEqual((p.bag["Kohle"], p.bag["Ziegel"]), (0, 2))
        self.auftrag("Ziegeldach")
        self.assertEqual(haus.roof, "Ziegel")
        self.assertEqual(haus.expires, roof_expiry(w.time, "Ziegel"))
        self.assertEqual(p.bag["Ziegel"], 0)

    def test_iglus_nur_im_winter_und_mit_schaufel(self):
        w, p = self.welt, self.figur
        p.bag.update(Schaufel=1, Weizensamen=50, Hacke=1)
        self.assertFalse(w.command(p, "Iglu"))
        self.zeitpunkt(300)
        self.assertFalse(w.command(p, "Säen"))
        p.bag["Schaufel"] = 0
        self.assertFalse(w.command(p, "Iglu"))
        p.bag["Schaufel"] = 1
        self.auftrag("Iglu", 6)
        p.bag["Eisenschaufel"] = 1
        self.auftrag("Iglu", 3)
        self.assertEqual((p.wear["Schaufel"], p.wear["Eisenschaufel"]), (1, 1))
        self.assertEqual(len(w.igloos), 2)
        self.zeitpunkt(365)
        self.assertFalse(w.igloos)

    def test_brunnen_und_turm(self):
        w, p = self.welt, self.figur
        p.bag.update(Holz=10, Stein=7)
        self.auftrag("Brunnen")
        self.assertEqual(w.wells, [p.pos])
        self.auftrag("Wasser holen")
        self.assertEqual(w.wells, [p.pos])
        self.assertEqual(p.bag["Wasser"], 1)
        self.auftrag("Turm")
        self.assertEqual(w.towers, [p.pos])
        self.assertNotEqual(w.towers, w.wells)
        self.assertEqual((p.bag["Holz"], p.bag["Stein"]), (0, 0))


if __name__ == "__main__":
    unittest.main()
