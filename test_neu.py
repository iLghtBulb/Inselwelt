"""Integrationstests für Bergbau, Schmiede, Natur und Überfahrten ohne Grafikfenster."""

import math
import unittest
from test_boote import moor, pilot
from collections import Counter
from unittest.mock import patch

from ausruestung import DURABILITY, IRON
from hoehle import ENTRY
from insel import CAVE, RADIUS
from natur import LANDING, global_pos, mature_time
from regeln import DAY
from simulation import World
from waldinsel import DOCK
from werkstatt import Node


class Spielwelt(unittest.TestCase):
    def setUp(self):
        self.welt = World(seed=27)
        for figur in self.welt.people:
            figur.manual = True
        self.figur = self.welt.people[0]

    def arbeitsbeginn(self, auftrag, dauer):
        """Erst zum Ziel laufen, danach die eigentliche Arbeitszeit überprüfen."""
        w, p = self.welt, self.figur
        self.assertTrue(w.command(p, auftrag), auftrag)
        for _ in range(300):
            if p.work:
                break
            w.advance(1)
        self.assertEqual(p.work, dauer, auftrag)


class WerkzeugTests(Spielwelt):
    def betreten(self):
        w, p = self.welt, self.figur
        p.pos = CAVE
        self.assertTrue(w.command(p, "Höhle"))
        w.advance(1)
        self.assertTrue(p.cave)

    def test_abbau_braucht_spitzhacke_auch_mit_fackel_und_axt(self):
        w, p = self.welt, self.figur
        self.betreten()
        p.bag.update(Fackel=1, Axt=1)
        for auftrag in ("Fund", "Stein", "Kohle", "Eisen", "Gold", "Wand", "Schacht"):
            with self.subTest(auftrag=auftrag):
                self.assertFalse(w.command(p, auftrag))
                self.assertIsNone(p.goal)
                self.assertFalse(p.work)
        self.assertTrue(w.command(p, "Verlassen"))
        w.advance(1)
        self.assertFalse(p.cave)
        p.bag.update(Holz=1, Stein=2)
        self.arbeitsbeginn("Spitzhacke", 26)
        w.advance(26)
        self.assertEqual(p.bag, Counter(Spitzhacke=1, Axt=1, Fackel=1))
        self.betreten()
        self.arbeitsbeginn("Kohle", 120)
        quelle = p.target
        menge = quelle.remaining
        self.assertIn(menge, range(2, 5))
        w.advance(119.75)
        self.assertEqual((p.bag["Kohle"], quelle.remaining, p.wear["Spitzhacke"]), (0, menge, 0))
        w.advance(.25)
        self.assertEqual((p.bag["Kohle"], quelle.remaining), (1, menge-1))
        self.assertIn(quelle, w.exposed(0))
        self.assertEqual(p.wear["Spitzhacke"], 1)

    def test_eisenspitzhacke_halbiert_abbauzeit_und_verschleisst_pro_auftrag(self):
        w, p = self.welt, self.figur
        self.betreten()
        p.bag.update(Eisenspitzhacke=1, Fackel=1)
        # Die Wand direkt am Eingang enthält garantiert Kohle.
        auftraege = (("Wand", 30), ("Kohle", 60), ("Eisen", 90), ("Schacht", 15))
        for nummer, (auftrag, dauer) in enumerate(auftraege, 1):
            self.arbeitsbeginn(auftrag, dauer)
            if auftrag == "Kohle":
                self.assertTrue(p.target.vein)
                self.assertEqual(p.target.remaining, 3)
            w.advance(dauer - .25)
            self.assertEqual(p.wear["Eisenspitzhacke"], nummer - 1)
            w.advance(.25)
            self.assertEqual(p.wear["Eisenspitzhacke"], nummer)
            if auftrag == "Wand":
                self.assertEqual(p.bag["Kohle"], 0)
        self.assertEqual((p.bag["Eisen"], p.bag["Kohle"]), (1, 1))
        self.assertEqual(len(w.mine.floors[0].dug), 1)
        self.assertEqual(p.depth, 1)
        self.assertEqual(p.bag["Fackel"], 0)

    def test_letzter_einsatz_liefert_ertrag_danach_zaehlt_das_ersatzwerkzeug(self):
        w, p = self.welt, self.figur
        self.betreten()
        p.bag.update(Spitzhacke=1, Eisenspitzhacke=1)
        for name in p.bag:
            p.wear[name] = DURABILITY[name] - 1
        self.arbeitsbeginn("Kohle", 60)
        kohle = p.target
        vorher = kohle.remaining
        w.advance(60)
        self.assertEqual((p.bag["Kohle"], kohle.remaining), (1, vorher-1))
        self.assertFalse(kohle.depleted)
        self.assertEqual(p.bag["Eisenspitzhacke"], 0)
        self.assertEqual(p.bag["Spitzhacke"], 1)
        self.arbeitsbeginn("Stein", 360)
        quelle = p.target
        w.advance(359)
        self.assertEqual((p.bag["Spitzhacke"], p.bag["Stein"], quelle.remaining), (1, 0, 0))
        w.advance(1)
        self.assertEqual(p.bag["Stein"], 1)
        self.assertEqual(p.bag["Spitzhacke"], 0)
        self.assertIn(quelle.remaining, range(5, 10))
        self.assertFalse(quelle.depleted)
        self.assertFalse(p.wear)
        self.assertFalse(w.command(p, "Eisen"))
        self.assertFalse(w.command(p, "Wand"))

    def test_geroell_liefert_steine_fuer_die_erste_spitzhacke(self):
        w, p = self.welt, self.figur
        fels = min((n for n in w.nodes if n.kind == "Stein" and not n.cave and not n.loose),
                   key=lambda n: math.dist(n.pos, p.pos))
        p.pos = fels.pos
        self.arbeitsbeginn("Stein", 6)
        geroell = p.target
        self.assertTrue(geroell.loose)
        self.assertIsNot(geroell, fels)
        self.assertEqual(p.pos, geroell.pos)
        w.advance(5.75)
        self.assertEqual(p.bag["Stein"], 0)
        self.assertFalse(geroell.depleted)
        w.advance(.25)
        self.assertEqual(p.bag["Stein"], 6)
        self.assertTrue(geroell.depleted)
        self.assertFalse(p.wear)
        for n in w.nodes:
            if n.loose:
                n.depleted = True
        self.assertFalse(w.command(p, "Stein"))
        self.assertEqual((fels.depleted, fels.remaining), (False, 0))
        p.bag["Holz"] = 1
        self.arbeitsbeginn("Spitzhacke", 26)
        w.advance(26)
        self.assertEqual(p.bag, Counter(Spitzhacke=1, Stein=4))
        self.assertTrue(w.command(p, "Stein"))
        self.assertFalse(p.target.loose)

    def test_abbau_abbrechen_und_mit_anderer_spitzhacke_fortsetzen(self):
        w, p = self.welt, self.figur
        fels = next(n for n in w.nodes if n.kind == "Stein" and not n.cave and not n.loose)
        p.pos = fels.pos
        p.bag.update(Spitzhacke=1, Eisenspitzhacke=1)
        p.wear["Eisenspitzhacke"] = 49
        self.arbeitsbeginn("Stein", 240)
        self.assertIs(p.target, fels)
        w.advance(239.75)
        self.assertTrue(w.command(p, "Ziel", p.pos))
        w.advance(1)
        self.assertEqual((p.bag["Stein"], fels.remaining, p.wear["Eisenspitzhacke"]), (0, 0, 49))
        self.arbeitsbeginn("Stein", 240)
        w.advance(240)
        self.assertEqual(p.bag, Counter(Stein=1, Spitzhacke=1))
        self.assertFalse(p.wear)
        rest = fels.remaining
        self.assertIn(rest, range(5, 10))
        self.arbeitsbeginn("Stein", 360)
        self.assertIs(p.target, fels)
        w.advance(359.75)
        self.assertEqual((fels.remaining, p.bag["Stein"], p.wear["Spitzhacke"]), (rest, 1, 0))
        w.advance(.25)
        self.assertEqual((fels.remaining, p.bag["Stein"], p.wear["Spitzhacke"]), (rest-1, 2, 1))

    def test_restvorrat_gehoert_zur_fundstelle_und_bleibt_beim_personenwechsel(self):
        w, p = self.welt, self.figur
        self.betreten()
        p.bag["Eisenspitzhacke"] = 1
        self.arbeitsbeginn("Stein", 240)
        fund = p.target
        w.advance(239.75)
        self.assertEqual((fund.remaining, p.bag["Stein"], p.wear["Eisenspitzhacke"]), (0, 0, 0))
        w.advance(.25)
        self.assertEqual((p.bag["Stein"], p.wear["Eisenspitzhacke"]), (1, 1))
        rest = fund.remaining
        self.assertIn(rest, range(5, 10))
        q = w.people[1]
        q.pos = CAVE
        q.bag["Spitzhacke"] = 1
        self.assertTrue(w.command(q, "Höhle"))
        w.advance(1)
        self.assertTrue(w.command(q, "Fund", fund.pos))
        self.assertIs(q.target, fund)
        self.assertFalse(w.command(p, "Fund", fund.pos))
        w.advance(400)
        self.assertEqual((q.bag["Stein"], q.wear["Spitzhacke"]), (1, 1))
        self.assertEqual(fund.remaining, rest-1)
        self.assertFalse(fund.depleted)

    def test_wandmaterial_und_dauer_gehoeren_zur_jeweiligen_ebene(self):
        w, p = self.welt, self.figur
        self.betreten()
        p.bag.update(Spitzhacke=1, Fackel=2)
        # Beim Startwert 27 liegt in beiden unteren Ebenen Stein direkt
        # unter der Kohlewand des Eingangs. Die Koordinaten sind identisch.
        wand = (0, 152)
        for tiefe, werkzeug, dauer in ((0, "Spitzhacke", 60), (1, "Spitzhacke", 360),
                                       (2, "Eisenspitzhacke", 240)):
            with self.subTest(ebene=tiefe):
                if tiefe:
                    self.assertTrue(w.command(p, "Ziel", ENTRY))
                    w.advance(20)
                    self.assertEqual(p.pos, ENTRY)
                    self.arbeitsbeginn("Schacht", 30)
                    w.advance(30)
                self.assertEqual(p.depth, tiefe)
                if tiefe == 2:
                    p.bag["Eisenspitzhacke"] = 1
                vorher = p.wear[werkzeug]
                steine = p.bag["Stein"]
                ebene = w.mine.floors[tiefe]
                self.arbeitsbeginn("Wand", dauer)
                self.assertEqual(p.target, wand)
                w.advance(dauer-.25)
                self.assertNotIn(wand, ebene.dug)
                self.assertFalse(ebene.walkable(*wand))
                self.assertEqual((p.wear[werkzeug], p.bag["Stein"]), (vorher, steine))
                w.advance(.25)
                self.assertEqual(p.wear[werkzeug], vorher+1)
                self.assertEqual((p.bag["Kohle"], p.bag["Stein"]), (0, tiefe))
                adern = [n for n in w.exposed(0) if n.vein]
                self.assertEqual([(n.kind, n.remaining) for n in adern], [("Kohle", 3)])
                if tiefe:
                    self.assertNotIn(adern[0], w.exposed(tiefe))
                self.assertIn(wand, ebene.dug)
                self.assertTrue(ebene.walkable(*wand))
                self.assertIsNone(ebene.dig(wand))
                for darunter in w.mine.floors[tiefe+1:]:
                    self.assertNotIn(wand, darunter.dug)

    def test_alle_eisenrezepte_brauchen_die_fertige_schmiede(self):
        w, p = self.welt, self.figur
        schmied = w.people[1]
        schmied.bag.update(Stein=8, Holz=5, Kohle=2)
        schmied.pos = (p.pos[0] + 20, p.pos[1])
        self.assertTrue(w.command(schmied, "Schmiede"))
        w.move(schmied, 0)
        self.assertEqual(schmied.work, 90)
        w.advance(89)
        self.assertIsNone(w.forge)
        for name, (kosten, _, _) in IRON.items():
            p.bag = Counter(kosten)
            self.assertFalse(w.command(p, name), name)
            self.assertEqual(p.bag, Counter(kosten))
        w.advance(1)
        self.assertEqual(w.forge, schmied.pos)
        self.assertEqual(schmied.bag, Counter())
        self.assertNotEqual(p.pos, w.forge)
        for name, (kosten, dauer, _) in IRON.items():
            with self.subTest(rezept=name):
                p.bag = Counter(kosten)
                p.bag["Eisen"] -= 1
                self.assertFalse(w.command(p, name))
                p.bag["Eisen"] += 1
                self.arbeitsbeginn(name, dauer)
                self.assertEqual(p.pos, w.forge)
                w.advance(dauer - 1)
                self.assertEqual(p.bag, Counter(kosten))
                w.advance(1)
                self.assertEqual(p.bag, Counter({name: 1}))
                self.assertTrue(p.mind.knows(name))


class NaturTests(Spielwelt):
    def test_beeren_sind_ein_viertelbarren_und_zaehlen_zum_tageslimit(self):
        w, p = self.welt, self.figur
        self.arbeitsbeginn("Beeren", 4)
        busch = p.target
        w.advance(3)
        self.assertFalse(busch.depleted)
        self.assertEqual(p.needs.eaten, 0)
        w.advance(1)
        self.assertTrue(busch.depleted)
        self.assertEqual(p.needs.eaten, .25)
        p.needs.eat(4.5)
        self.arbeitsbeginn("Beeren", 4)
        self.assertIsNot(p.target, busch)
        w.advance(4)
        self.assertEqual(p.needs.eaten, 5)
        self.assertEqual(w.chest.food, 0)
        self.assertFalse(w.command(p, "Beeren"))
        p.needs.drink("Bach")
        w.advance(DAY - w.time)
        self.assertEqual(p.needs.required, 1)
        self.assertTrue(w.command(p, "Beeren"))
        self.assertIsNot(p.target, busch)

    def test_donner_ohne_brand_an_der_wahrscheinlichkeitsgrenze(self):
        w = self.welt
        w.change_weather("Gewitter")
        with patch.object(w.random, "random", return_value=.001):
            w.advance(1)
        self.assertEqual(w.thunder_count, 1)
        self.assertFalse(w.fires)
        self.assertFalse(any(n.depleted for n in w.nodes + w.forest_nodes))

    def test_brand_trifft_nur_einmal_und_nur_auf_der_richtigen_insel(self):
        w = self.welt
        ohne, mit, fern = w.people
        baum = next(n for n in w.nodes if n.kind == "Holz")
        ohne.pos = mit.pos = fern.pos = baum.pos
        mit.bag["Eisenpanzer"] = 1
        fern.forest = True
        w.change_weather("Gewitter")
        with patch.object(w.random, "random", return_value=.00099), \
                patch.object(w.random, "choice", return_value=(baum, False)):
            w.advance(1)
        self.assertEqual(w.thunder_count, 1)
        self.assertTrue(baum.depleted)
        self.assertEqual([brand.pos for brand in w.fires], [baum.pos])
        w.change_weather("Sonnig")
        w.advance(74)
        self.assertTrue(w.fires)
        self.assertEqual([p.needs.hearts for p in w.people], [1, 2, 2])
        self.assertEqual(mit.wear["Eisenpanzer"], 1)
        w.advance(1)
        self.assertFalse(w.fires)
        self.assertTrue(baum.depleted)

    def test_panzer_wehrt_den_letzten_haiangriff_vor_dem_bruch_ab(self):
        w, p = self.welt, self.figur
        p.bag["Eisenpanzer"] = 1
        p.wear["Eisenpanzer"] = DURABILITY["Eisenpanzer"] - 1
        p.pos = (RADIUS + 29, 0)
        with patch.object(w.random, "random", return_value=0) as wurf:
            self.assertTrue(w.command(p, "Ziel", (RADIUS + 35, 0)))
            w.advance(15)
            self.assertEqual(p.needs.hearts, 2)
            self.assertEqual(p.bag["Eisenpanzer"], 0)
            self.assertEqual(wurf.call_count, 1)
            self.assertTrue(w.command(p, "Ziel", (RADIUS - 1, 0)))
            w.advance(75)
            self.assertTrue(w.command(p, "Ziel", (RADIUS + 35, 0)))
            w.advance(75)
            self.assertEqual(wurf.call_count, 2)
        self.assertFalse(p.needs.alive)

    def test_gefaellter_baum_liefert_samen_setzling_ueberdauert_schaltjahr(self):
        w, p = self.welt, self.figur
        w.time = 730 * DAY + 120
        self.assertEqual(w.date[:2], (3, 1))
        self.assertFalse(w.command(p, "Pflanzen"))
        p.bag.update(Eisenaxt=1, Hacke=1)
        self.arbeitsbeginn("Holz", 2)
        baum = p.target
        w.advance(2)
        self.assertEqual(p.bag["Samen"], 1)
        self.assertEqual(p.wear["Eisenaxt"], 1)
        self.arbeitsbeginn("Pflanzen", 6)
        w.advance(6)
        self.assertEqual(p.bag["Samen"], 0)
        self.assertEqual(p.wear["Hacke"], 1)
        self.assertNotIn(baum, w.nodes)
        pflanze, = w.growing
        self.assertEqual((pflanze.kind, pflanze.pos), ("Setzling", baum.pos))
        self.assertEqual(pflanze.matures, w.time + 731 * DAY)
        w.time = pflanze.matures - 2
        w.advance(1)
        self.assertEqual(pflanze.kind, "Setzling")
        w.advance(1)
        self.assertEqual(w.date[:2], (5, 1))
        self.assertFalse(w.growing)
        self.assertTrue(w.command(p, "Holz"))
        self.assertIs(p.target, pflanze)

    def test_pflanzen_am_schalttag_reift_am_letzten_tag_des_zieljahres(self):
        w, p = self.welt, self.figur
        w.time = 1460 * DAY + 120
        self.assertEqual(w.date[:2], (4, 366))
        p.bag["Samen"] = 1
        self.assertFalse(w.command(p, "Pflanzen"))
        self.assertEqual(p.bag["Samen"], 1)
        self.assertFalse(w.growing)
        # Winterboden verhindert das Pflanzen. Den Kalendergrenzfall mit
        # einem bereits gesetzten Baum im Wachstumsplan getrennt prüfen.
        pflanze = Node(p.pos, "sapling", .85, matures=mature_time(w.time))
        w.nodes.append(pflanze)
        w.growing.append(pflanze)
        uhrzeit = w.time % DAY
        w.time = pflanze.matures - 1
        self.assertEqual(pflanze.kind, "Setzling")
        w.advance(1)
        self.assertEqual(w.date[:2], (6, 365))
        self.assertEqual(w.time % DAY, uhrzeit)
        self.assertEqual(pflanze.kind, "Holz")

    def test_pflanzen_ohne_hacke_erst_wieder_im_fruehling(self):
        w, p = self.welt, self.figur
        w.time = 1461 * DAY - 1
        p.bag["Samen"] = 1
        p.needs.eat(3)
        p.needs.drink("Bach")
        self.assertFalse(w.command(p, "Pflanzen"))
        w.advance(1)
        self.assertEqual(w.date[:2], (5, 1))
        self.arbeitsbeginn("Pflanzen", 15)
        w.advance(15)
        pflanze, = w.growing
        self.assertEqual((pflanze.pos, pflanze.matures), (p.pos, w.time + 730*DAY))
        self.assertEqual(p.bag["Samen"], 0)


class UeberfahrtTests(Spielwelt):
    def test_automatik_holt_auch_mit_holz_im_gepaeck_eine_neue_ladung(self):
        w, p = self.welt, self.figur
        p.pos = LANDING
        moor(w,p)
        p.bag["Holz"]=2
        p.needs.eat(3)
        p.needs.drink("Bach")
        self.assertTrue(w.command(p, "Waldinsel", auto=True))
        for _ in range(500):
            w.advance(1)
            if p.mind.knows("Waldinsel") and not p.forest and not p.aboard and p.pos==LANDING:
                break
        self.assertTrue(p.mind.knows("Waldinsel"))
        self.assertEqual(p.pos, LANDING)
        self.assertEqual(sum(n.depleted for n in w.forest_nodes), 1)
        self.assertIn(p.bag["Holz"], range(6, 10))

    def test_nur_mit_boot_holz_holen_und_zurueckbringen(self):
        w, p = self.welt, self.figur
        p.pos = LANDING
        self.assertFalse(w.command(p, "Waldinsel"))
        self.assertIsNone(p.goal)
        moor(w,p)
        self.assertFalse(w.command(p, "Heimfahrt"))
        self.assertTrue(w.command(p, "Waldinsel"))
        w.advance(16)
        self.assertTrue(p.aboard)
        self.assertFalse(p.swimming)
        self.assertFalse(w.command(p, "Ziel", LANDING))
        self.assertFalse(w.command(p, "Boot nutzen"))
        strecke = math.dist(LANDING, global_pos(DOCK, True))
        self.assertEqual(strecke, 531)
        # Der Weg über den Steg braucht zusätzliche Zeit vor und nach der Überfahrt.
        w.advance(148)
        self.assertEqual(p.pos, p.boat.pos)
        self.assertTrue(p.aboard)
        w.advance(35)
        self.assertEqual(p.pos, DOCK)
        self.assertTrue(p.forest)
        self.assertFalse(p.aboard)
        self.assertFalse(w.command(p, "Waldinsel"))
        self.assertFalse(w.command(p, "Ziel", (0, 900)))
        self.arbeitsbeginn("Holz", 16)
        baum = p.target
        self.assertIn(baum, w.forest_nodes)
        w.advance(16)
        self.assertTrue(baum.depleted)
        self.assertFalse(any(n.depleted for n in w.nodes))
        self.assertIn(p.bag["Holz"], range(4, 8))
        self.assertEqual(p.bag["Samen"], 1)
        gepaeck = p.bag.copy()
        self.assertTrue(w.command(p, "Heimfahrt"))
        w.advance(math.ceil(math.dist(baum.pos, DOCK)/2) + strecke/3 + 55)
        self.assertEqual(p.pos, LANDING)
        self.assertFalse(p.forest or p.aboard or p.swimming)
        self.assertEqual(p.bag, gepaeck)
        self.assertEqual(p.needs.hearts, 2)


if __name__ == "__main__":
    unittest.main()
