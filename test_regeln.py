"""Regeltests ohne Grafikfenster. Start im Spielordner mit python -m unittest test_regeln."""

import math
import unittest
from test_boote import moor, pilot
from collections import Counter
from unittest.mock import patch

import hoehle
from insel import (
    CAVE, DRINKING, FISHING, FORDS, HILL, LAKES, MEADOWS,
    RADIUS, SOURCE, brook, coast, drinkable, offshore, river_width, shark_radius, terrain, water,
)
from regeln import DAY, NIGHT, Needs, Stock, calendar, phase
from simulation import World
from werkstatt import House, RECIPES


class ZeitTests(unittest.TestCase):
    def test_tagesphasen(self):
        self.assertEqual(DAY, 29 * 60)
        for start, minuten, name in (
            (0, 2, "Sonnenaufgang"), (2, 15, "Tag"), (17, 2, "Abend"), (19, 10, "Nacht"),
        ):
            with self.subTest(phase=name):
                self.assertEqual(phase(start * 60), (name, 0))
                self.assertEqual(phase(start * 60 + minuten * 30), (name, 0.5))
        self.assertEqual(phase(DAY), ("Sonnenaufgang", 0))

    def test_jahreszeiten_und_schaltjahre(self):
        erster = 0
        for jahr in range(1, 10):
            tage = 366 if jahr % 4 == 0 else 365
            self.assertEqual(calendar(erster), (jahr, 1, tage, "Frühling"))
            self.assertEqual(calendar(erster + tage - 1), (jahr, tage, tage, "Winter"))
            jahreszeiten = [calendar(erster + t)[3] for t in (0, 100, 200, 300)]
            self.assertEqual(jahreszeiten, ["Frühling", "Sommer", "Herbst", "Winter"])
            erster += tage


class VersorgungsTests(unittest.TestCase):
    def test_trinkwasser_und_herzverlust(self):
        figur = Needs()
        self.assertEqual(figur.hearts, 2)
        self.assertFalse(figur.drink("Meer"))
        self.assertTrue(figur.drink("Bach"))
        self.assertFalse(figur.drink("Quelle"))
        self.assertEqual(figur.water, 1)
        self.assertEqual(figur.finish_day(), 1)
        self.assertTrue(figur.drink("Quelle"))
        self.assertEqual(figur.finish_day(), 1)
        self.assertFalse(figur.alive)
        self.assertEqual(figur.finish_day(), 0)
        self.assertEqual(figur.hearts, 0)
        self.assertEqual(Needs().finish_day(), 2)

    def test_essenslimit_und_gutschrift_nur_am_folgetag(self):
        for wunsch, gegessen, bedarf in ((3, 3, 3), (4, 4, 2), (9, 5, 1)):
            with self.subTest(wunsch=wunsch):
                kiste = Stock(food=12)
                figur = Needs()
                self.assertEqual(kiste.feed(figur, wunsch), gegessen)
                self.assertEqual(kiste.food, 12 - gegessen)
                figur.drink("Bach")
                self.assertEqual(figur.finish_day(), 0)
                self.assertEqual((figur.eaten, figur.water, figur.required), (0, 0, bedarf))
                kiste.feed(figur, bedarf)
                figur.drink("Bach")
                self.assertEqual(figur.finish_day(), 0)
                self.assertEqual(figur.required, 3)

    def test_ertrag_und_rohkost(self):
        for tier, roh, gebraten in (("Kuh", 10, 20), ("Schaf", 5, 12), ("Fisch", 0, 3), ("Ente", 2, 4)):
            with self.subTest(tier=tier):
                kiste = Stock()
                figur = Needs()
                self.assertEqual(kiste.harvest(figur, tier, True), gebraten)
                self.assertEqual((kiste.food, figur.hearts), (gebraten, 2))
                self.assertEqual(kiste.harvest(figur, tier, False), roh)
                self.assertEqual(kiste.food + figur.eaten, gebraten + roh)
                self.assertEqual(figur.hearts, 1 if roh else 2)
                figur.eat(5)
                self.assertEqual(kiste.harvest(figur, tier, False), 0)


class WeltTests(unittest.TestCase):
    def setUp(self):
        self.welt = World(seed=17)
        self.figur = self.welt.people[0]

    def nur_manuell(self):
        for p in self.welt.people:
            p.manual = True

    def steinquelle_leeren(self, p, quelle):
        """Alle Einzelaufträge einer Quelle bis zum letzten Stein prüfen."""
        w = self.welt
        vorher = p.bag["Stein"]
        self.assertFalse(quelle.depleted)
        self.assertEqual(quelle.remaining, 0)
        self.assertFalse(quelle.loose)
        for nummer in range(1, 11):
            self.assertIs(p.target, quelle)
            self.assertEqual(p.work, 360)
            # Nur die Arbeit dieser Figur fortsetzen, ohne Tageswechsel oder Hunger.
            w.move(p, 359.75)
            self.assertEqual((p.work, p.bag["Stein"]), (.25, vorher + nummer - 1))
            self.assertFalse(quelle.depleted)
            w.move(p, .25)
            self.assertEqual(p.bag["Stein"], vorher + nummer)
            if nummer == 1:
                gesamt = quelle.remaining + 1
                self.assertIn(gesamt, range(6, 11))
            self.assertEqual(quelle.remaining, gesamt - nummer)
            self.assertEqual(quelle.depleted, nummer == gesamt)
            if quelle.depleted:
                return
            if p.cave:
                self.assertIn(quelle, w.exposed(0))
                self.assertTrue(w.command(p, "Fund", quelle.pos))
            else:
                self.assertTrue(w.command(p, "Stein"))
            w.move(p, 0)
        self.fail("Steinquelle nach zehn Einzelaufträgen noch nicht erschöpft.")

    def tage_vergehen(self, anzahl):
        """Tageswechsel mit gedecktem Bedarf, ohne die Figuren selbst arbeiten zu lassen."""
        for _ in range(anzahl):
            for p in self.welt.people:
                p.needs.eat(p.needs.required)
                p.needs.drink("Bach")
            self.welt.time = (int(self.welt.time // DAY) + 1) * DAY
            self.welt.next_day()
        self.assertTrue(all(p.needs.alive for p in self.welt.people))


class InselTests(WeltTests):
    def test_start_ohne_dorf_und_vorwissen(self):
        w = self.welt
        self.assertEqual(len(w.people), 3)
        self.assertFalse(w.houses or w.stores or w.fences or w.fire)
        self.assertIsNone(w.fire_pos)
        self.assertIsNone(w.chest_pos)
        self.assertEqual(w.chest.food, 0)
        for figur in w.people:
            self.assertFalse(figur.mind.learned or figur.mind.recipes)
            self.assertFalse(figur.bag or figur.cargo or figur.weapon)
            self.assertEqual(figur.needs, Needs())

    def test_landschaft_und_tierbestand(self):
        self.assertEqual(len(LAKES), 2)
        self.assertEqual(len(MEADOWS), 2)
        for x, y, *_ in LAKES:
            self.assertEqual(terrain(x, y), "See")
        for x, y, *_ in MEADOWS:
            self.assertEqual(terrain(x, y), "Wiese")
        for ort, typ in ((CAVE, "Höhle"), (HILL, "Hügel"), (SOURCE, "Quelle"),
                         (FISHING, "Strand"), ((470, -400), "Wald")):
            self.assertEqual(terrain(*ort), typ)
        self.assertEqual({terrain(*ort) for ort in FORDS}, {"Furt"})
        self.assertIn(self.welt.count("Kuh"), range(5, 9))
        self.assertIn(self.welt.count("Schaf"), range(3, 6))

    def test_trockene_ufer_und_trinken(self):
        self.assertTrue(DRINKING)
        for ort in DRINKING:
            self.assertFalse(water(*ort))
            self.assertTrue(drinkable(*ort))
        for ort in (LAKES[0][:2], LAKES[1][:2], (RADIUS + 5, 0)):
            self.assertFalse(drinkable(*ort))
        for p in self.welt.people:
            self.assertTrue(self.welt.command(p, "Trinken"))
            for _ in range(500):
                if p.goal is None:
                    break
                self.welt.move(p, 1)
                self.assertFalse(p.swimming)
            self.assertIn(p.pos, DRINKING)
            self.assertEqual(p.needs.water, 1)
            self.assertTrue(p.mind.knows("Trinkwasser"))

    def test_automatik_versorgt_alle_am_ersten_tag(self):
        kohle = [(n, n.remaining) for n in self.welt.exposed(0) if n.kind == "Kohle"]
        self.welt.advance(DAY - self.welt.time)
        self.assertEqual(self.welt.date[:2], (1, 2))
        self.assertTrue(all(p.needs.hearts == 2 for p in self.welt.people))
        self.assertGreater(self.welt.chest.food, 0)
        self.assertTrue(self.welt.fire)
        self.assertTrue(any(0 <= n.remaining < vorher for n, vorher in kohle))
        self.assertTrue(any(p.mind.knows("Kohle") and p.mind.knows("Feuer") and not p.cave
                            for p in self.welt.people))

    def test_trinkwege_hinter_beiden_seen(self):
        for start in ((-774,-199),(763,208)):
            self.figur.pos=start
            self.figur.needs.water=0
            self.welt.command(self.figur,"Trinken")
            for _ in range(1200):
                if self.figur.goal is None:
                    break
                self.welt.move(self.figur,1)
                self.assertFalse(self.figur.swimming)
            self.assertEqual(self.figur.needs.water,1)

    def test_vom_leeren_start_zum_dorf(self):
        w=World(seed=338)
        anfang=w.time
        w.advance(DAY-anfang)
        self.assertTrue(all(p.needs.hearts==2 for p in w.people))
        w.advance(DAY*59+anfang)
        self.assertTrue(w.stores and w.fire_pos and w.homes and w.fences)
        # Erst das vierte bezugsfertige Haus bietet dem ersten Kind Platz.
        for _ in range(90):
            if len(w.people)>3:
                break
            w.advance(DAY)
        self.assertGreater(len(w.people),3)
        self.assertTrue(any(p.bag["Angel"] for p in w.people))
        self.assertTrue(all(p.mind.recipes for p in w.people[:3]))
        self.assertTrue(any(p.mind.knows("Beeren") for p in w.people))
        self.assertTrue(w.forge and w.growing)
        self.assertTrue(any(n.depleted for n in w.forest_nodes))

    def test_zeitraffer_rechnet_den_tag_genau_einmal_ab(self):
        self.welt.time = DAY - 0.25
        for p in self.welt.people:
            self.welt.command(p, "Ziel", p.pos)
            p.needs.eat(3)
        self.welt.advance(1.5)
        self.assertEqual(self.figur.needs.hearts, 1)
        self.assertEqual(self.figur.needs.eaten, 0)
        self.welt.advance(DAY)
        self.assertTrue(self.welt.over)
        self.assertEqual(self.welt.time, 2 * DAY)

    def test_befehl_betrifft_nur_die_ausgewaehlte_figur(self):
        a, b, c = self.welt.people
        ziele = a.goal, c.goal
        self.welt.command(b, "Ziel", CAVE)
        self.assertEqual(b.goal, CAVE)
        self.assertTrue(b.manual)
        self.assertEqual((a.goal, c.goal), ziele)
        self.assertFalse(a.manual or c.manual)
        self.welt.command(b, "Auto")
        self.assertFalse(b.manual)
        self.welt.death(b, "Test")
        self.welt.command(b, "Ziel", HILL)
        self.assertIsNone(b.goal)

    def test_feuer_und_kiste(self):
        self.nur_manuell()
        p = self.figur
        p.cargo = "Schaf"
        self.assertFalse(self.welt.command(p, "Lager"))
        self.welt.chest_pos = (-120, 75)
        self.assertFalse(self.welt.command(p, "Lager"))
        self.welt.fire_pos = p.pos
        self.welt.command(p, "Lager")
        self.welt.advance(1)
        self.assertEqual((p.cargo, self.welt.chest.food), ("Schaf", 0))
        self.welt.fire = True
        self.welt.command(p, "Lager")
        self.welt.advance(1)
        self.assertEqual((p.cargo, self.welt.chest.food), ("", 12))
        self.welt.command(p, "Essen")
        self.assertEqual(p.needs.eaten, 0)
        self.welt.advance(100)
        self.assertEqual((p.pos, p.needs.eaten, self.welt.chest.food), (self.welt.chest_pos, 1, 11))

    def test_laufen_und_schwimmen(self):
        for start, sekunden, meter in (((0, 0), 1, 20), (LAKES[0][:2], 1, 5), ((RADIUS + 1, 0), 1, 5)):
            with self.subTest(start=start):
                x, y = start
                self.figur.pos = start
                self.welt.command(self.figur, "Ziel", (x + 25, y))
                self.welt.advance(sekunden)
                self.assertEqual(self.figur.pos, (x + meter, y))

    def test_hundert_meter_in_fuenf_sekunden(self):
        for dt in (1, 0.25):
            with self.subTest(dt=dt):
                w = World(338)
                w.nodes.clear()
                p = w.people[0]
                p.pos = (0, 0)
                w.command(p, "Ziel", (-160, 0))
                start = w.time
                for _ in range(round(5 / dt)):
                    w.advance(dt)
                self.assertEqual(p.pos, (-100, 0))
                self.assertEqual(w.time - start, 5)

    def test_tempo_am_bach(self):
        w, p = self.welt, self.figur
        w.nodes.clear()
        ufer = brook(0) - river_width(0)
        p.pos = (ufer - 2, 0)
        p.go("Unterwegs", (ufer + 80, 0), "Ziel")
        w.move(p, 1)
        self.assertAlmostEqual(p.pos[0], ufer + 4.5, delta=0.005)
        w.move(p, 1)
        self.assertAlmostEqual(p.pos[0], ufer + 9.5, delta=0.005)

    def test_haigrenze_folgt_der_kueste(self):
        for i in range(36):
            winkel = i * math.tau / 36
            radius = shark_radius(winkel)
            self.assertGreaterEqual(radius, coast(winkel) + 30 - 1e-8)
            abstand = offshore(radius * math.cos(winkel), radius * math.sin(winkel))
            self.assertAlmostEqual(abstand, 30, delta=.01)

    def test_haie_ein_wurf_pro_meeresausflug(self):
        p = self.figur
        p.pos = (RADIUS + 29, 0)
        with patch.object(self.welt.random, "random", side_effect=[0.8, 0.7999]) as wurf:
            self.welt.command(p, "Ziel", (RADIUS + 35, 0))
            self.welt.move(p, .1)
            wurf.assert_not_called()
            self.welt.move(p, .1)
            wurf.assert_called_once()
            self.assertTrue(p.needs.alive)
            # Im flachen Meer umkehren, ohne an Land zu gehen.
            for radius in (RADIUS + 35, RADIUS + 25, RADIUS + 35, RADIUS):
                self.welt.command(p, "Ziel", (radius, 0))
                self.welt.move(p, 80)
            wurf.assert_called_once()
            self.welt.command(p, "Ziel", (RADIUS + 30, 0))
            self.welt.move(p, 80)
            self.assertEqual(wurf.call_count, 2)
            self.assertFalse(p.needs.alive)

    def test_boot_schuetzt_vor_haien(self):
        w, p = self.welt, self.figur
        self.assertFalse(w.command(p, "Boot nutzen"))
        p.pos = (RADIUS + 29, 0)
        pilot(w,p)
        w.command(p, "Ziel", (RADIUS + 60, 0))
        with patch.object(w.random, "random") as wurf:
            w.move(p, .5)
            wurf.assert_not_called()
        self.assertFalse(p.swimming)
        self.assertEqual(p.pos, (RADIUS + 44, 0))

    def test_gewitter_und_donner(self):
        self.nur_manuell()
        w = self.welt
        w.change_weather("Gewitter")
        w.advance(.9)
        self.assertEqual(w.thunder_count, 0)
        w.advance(.1)
        self.assertEqual(w.thunder_count, 1)
        w.advance(w.thunder_at - w.time)
        self.assertEqual(w.thunder_count, 2)
        w.change_weather("Regen")
        w.advance(150)
        self.assertEqual(w.thunder_count, 2)


class HandwerksTests(WeltTests):
    def setUp(self):
        super().setUp()
        self.nur_manuell()

    def test_schmiederezepte_in_der_werkstatt(self):
        from ausruestung import IRON

        for name, (zutaten, dauer, grafik) in IRON.items():
            with self.subTest(rezept=name):
                rezept = RECIPES[name]
                self.assertEqual((rezept.cost, rezept.seconds, rezept.icon), (zutaten, dauer, grafik))
                vorrat = Counter(zutaten)
                self.assertFalse(rezept.missing(vorrat))
                for stoff in zutaten:
                    fehlt=vorrat.copy()
                    fehlt[stoff]-=1
                    self.assertEqual(rezept.missing(fehlt), Counter({stoff:1}))

    def test_jagd_braucht_waffe_angeln_braucht_angel(self):
        w, p = self.welt, self.figur
        for aktion in ("Kuh", "Schaf", "Ente", "Angeln"):
            self.assertFalse(w.command(p, aktion))
            self.assertIsNone(p.goal)
        for waffe in ("Speer", "Axt", "Spitzhacke", "Hacke", "Bogen", "Steinschwert", "Eisenschwert"):
            p.bag = Counter({waffe: 1})
            self.assertTrue(w.command(p, "Kuh"))
            self.assertTrue(w.command(p, "Schaf"))
            self.assertFalse(w.command(p, "Angeln"))
        p.bag = Counter(Angel=1)
        self.assertFalse(w.command(p, "Kuh"))
        p.pos = FISHING
        self.assertTrue(w.command(p, "Angeln"))
        w.move(p, 0)
        self.assertEqual(p.work, 15)
        w.advance(15)
        self.assertEqual(p.cargo, "Fisch")
        self.assertEqual(p.wear["Angel"], 1)

    def test_material_und_dauer_der_rezepte(self):
        w, p = self.welt, self.figur
        for name, zutaten, dauer in [
            ("Speer", {"Holz": 2, "Stein": 1}, 18),
            ("Axt", {"Holz": 2, "Stein": 2}, 24),
            ("Spitzhacke", {"Holz": 1, "Stein": 2}, 26),
            ("Hacke", {"Holz": 2, "Stein": 1}, 20),
            ("Steinschwert", {"Holz": 1, "Stein": 2}, 24),
            ("Schaufel", {"Holz": 1, "Stein": 1}, 18),
            ("Faden", {"Wolle": 1}, 4 * 60),
            ("Werkholz", {"Holz": 1}, 7 * 60),
            ("Bogen", {"Faden": 1, "Werkholz": 1}, 20),
            ("Angel", {"Faden": 1, "Holz": 1}, 15),
            ("Feuer", {"Stein": 3, "Kohle": 1}, 12),
            ("Fackel", {"Holz": 1, "Kohle": 1}, 8),
            ("Kiste", {"Holz": 3}, 20),
            ("Zaun", {"Holz": 2}, 5),
        ]:
            with self.subTest(rezept=name):
                rezept = RECIPES[name]
                self.assertEqual((rezept.cost, rezept.seconds), (zutaten, dauer))
                for fehlt in zutaten:
                    p.bag = Counter(zutaten)
                    p.bag[fehlt] -= 1
                    self.assertFalse(w.command(p, name))
                p.bag = Counter(zutaten)
                self.assertTrue(w.command(p, name))
                w.move(p, 0)
                self.assertEqual(p.work, dauer)
                w.advance(dauer - .5)
                self.assertFalse(p.mind.knows(name))
                self.assertEqual(p.bag[name], 0)
                w.advance(.5)
                self.assertTrue(p.mind.knows(name))
                self.assertEqual(p.mind.recipes[name], zutaten)
                self.assertTrue(all(p.bag[stoff] == 0 for stoff in zutaten))
                if name not in ("Kiste", "Feuer", "Zaun"):
                    self.assertEqual(p.bag[name], 1000 if name=="Faden" else 1)
        self.assertEqual(w.fire_pos, p.pos)
        self.assertTrue(w.fire)
        self.assertEqual(w.chest_pos, p.pos)
        self.assertFalse(w.fences[0].closed)

    def test_scheren_und_verarbeitung_zum_bogen(self):
        w, p = self.welt, self.figur
        p.bag["Holz"] = 1
        self.assertFalse(w.command(p, "Wolle"))
        p.bag["Schere"] = 1
        self.assertTrue(w.command(p, "Wolle"))
        schaf = p.target
        p.pos = schaf.position(w.time)
        p.waypoints.clear()
        w.move(p, 0)
        w.advance(10)
        self.assertEqual(p.bag["Wolle"], 1)
        self.assertTrue(schaf.alive)
        self.assertEqual(schaf.wool_at, w.time + 2 * DAY)
        for schritt, sekunden in (("Faden", 240), ("Werkholz", 420), ("Bogen", 20)):
            self.assertTrue(w.command(p, schritt))
            w.move(p, 0)
            w.advance(sekunden)
        self.assertEqual(p.bag, Counter(Bogen=1, Schere=1, Faden=999))
        self.assertEqual(p.wear["Schere"], 1)
        self.assertEqual(p.weapon, "Bogen")

    def test_zaun_pro_meter_und_gehege(self):
        w, p = self.welt, self.figur
        p.fence_m = 4
        p.pos = w.animals[0].position(w.time)
        p.bag["Holz"] = 7
        self.assertFalse(w.command(p, "Zaun"))
        p.bag["Holz"] = 8
        self.assertTrue(w.command(p, "Zaun"))
        w.move(p, 0)
        self.assertEqual(p.work, 20)
        w.advance(20)
        self.assertEqual(p.bag["Holz"], 0)
        self.assertTrue(w.fences[0].closed)
        self.assertIs(w.animals[0].pen, w.fences[0])

    def test_baeume_und_steine_bleiben_nach_dem_abbau_erschoepft(self):
        w, p = self.welt, self.figur
        abgebaut = []
        for stoff, werkzeug, anzahl, dauer in (
            ("Holz", "Axt", 0, 16), ("Holz", "Axt", 1, 5),
            ("Stein", "Spitzhacke", 0, 6), ("Stein", "Spitzhacke", 2, 360),
        ):
            with self.subTest(stoff=stoff, werkzeuge=anzahl):
                p.bag = Counter({werkzeug: anzahl})
                quelle = next(n for n in w.nodes if n.kind == stoff and not n.cave
                              and not n.depleted and n.loose == (stoff == "Stein" and not anzahl))
                p.pos = quelle.pos
                self.assertTrue(w.command(p, stoff))
                self.assertIs(p.target, quelle)
                w.move(p, 0)
                self.assertEqual(p.work, dauer)
                if stoff == "Stein" and anzahl:
                    self.steinquelle_leeren(p, quelle)
                    self.assertEqual(p.bag["Spitzhacke"], 1)
                    self.assertEqual(p.wear[werkzeug], p.bag["Stein"] - 6)
                else:
                    w.advance(p.work)
                    self.assertIn(p.bag[stoff], range(4, 8) if stoff == "Holz" else (6,))
                    self.assertEqual(p.wear[werkzeug], anzahl)
                self.assertTrue(quelle.depleted)
                abgebaut.append(quelle)
        self.tage_vergehen(365)
        for quelle in abgebaut:
            self.assertTrue(quelle.depleted)
            p.bag["Spitzhacke"] = int(not quelle.loose)
            p.pos = quelle.pos
            self.assertTrue(w.command(p, quelle.kind))
            self.assertNotEqual(p.target.pos, quelle.pos)

    def test_fackel_an_land_nur_einmal_am_selben_ort(self):
        w, p = self.welt, self.figur
        self.assertFalse(w.command(p, "Aufstellen"))
        p.bag["Fackel"] = 2
        self.assertTrue(w.command(p, "Aufstellen"))
        self.assertFalse(w.command(p, "Aufstellen"))
        p.pos = LAKES[0][:2]
        self.assertFalse(w.command(p, "Aufstellen"))
        self.assertEqual(len(w.torches), 1)
        self.assertEqual(p.bag["Fackel"], 1)


class BewohnerTests(WeltTests):
    def setUp(self):
        super().setUp()
        self.nur_manuell()

    def test_haus_kostet_holz_und_stein_und_braucht_fuenf_tage(self):
        w, p = self.welt, self.figur
        for holz, stein, schilf in ((19, 30, 2), (20, 29, 2), (20, 30, 1)):
            p.bag = Counter(Holz=holz, Stein=stein, Schilf=schilf)
            self.assertFalse(w.command(p, "Haus"))
        p.bag = Counter(Holz=20, Stein=30, Schilf=2)
        self.assertTrue(w.command(p, "Haus"))
        w.move(p, 0)
        haus = w.houses[0]
        self.assertEqual(haus.roof, "Schilf")
        self.assertEqual(p.bag, Counter())
        self.assertEqual(haus.finished, w.time + 5 * DAY)
        w.time = haus.finished - .5
        self.assertFalse(w.homes or w.stores)
        self.assertFalse(w.command(p, "Wohnen"))
        w.advance(.5)
        self.assertEqual(w.homes, [haus])
        self.assertEqual(w.stores, [haus.pos])

    def test_tuer_innen_und_aussen(self):
        w, p = self.welt, self.figur
        haus = House(p.pos, p.name, w.time)
        w.houses.append(haus)
        self.assertTrue(w.command(p, "Tür"))
        w.advance(1)
        self.assertFalse(haus.opened)
        self.assertTrue(w.command(p, "Wohnen"))
        w.advance(1)
        self.assertIs(p.inside, haus)
        self.assertIn(p.name, haus.inside)
        self.assertTrue(haus.opened)
        self.assertTrue(w.command(p, "Tür"))
        self.assertFalse(haus.opened)
        w.command(p, "Ziel", CAVE)
        self.assertTrue(haus.opened)
        self.assertIsNone(p.inside)
        self.assertNotIn(p.name, haus.inside)

    def test_nachwuchs_nur_nachts_mit_zwei_tagesrationen_fuer_alle(self):
        w = self.welt
        a, b = w.people[:2]
        haus = House(a.pos, a.name, w.time)
        w.houses.append(haus)
        # Jedes Familienmitglied hat ein eigenes Haus. Treffen bleiben Besuche.
        w.houses.extend(House((50*i,120),name,w.time)
                        for i,name in enumerate((b.name,w.people[2].name,a.name)))
        w.meetings={a:haus, b:haus}
        for p in (a, b):
            p.pos = haus.pos
            p.urge = 1
            p.needs.eat(3)
            p.needs.drink("Bach")
            w.command(p, "Wohnen")
            w.move(p, 0)
        w.chest.food = 2 * 3 * 4
        w.family(haus)
        self.assertEqual(len(w.people), 3)
        w.time = DAY - NIGHT - 1
        w.chest.food -= 1
        w.advance(1)
        self.assertEqual(len(w.people), 3)
        w.chest.food += 1
        w.family(haus)
        self.assertEqual(len(w.people), 4)
        kind = w.people[-1]
        self.assertEqual(kind.parents, (a.name, b.name))
        self.assertEqual(kind.born, w.time)
        self.assertIs(kind.inside, haus)
        self.assertEqual((a.urge, b.urge), (0, 0))

    def test_tiere_brauchen_zwei_erwachsene_und_haben_bestandsgrenzen(self):
        w = self.welt
        kuehe = [a for a in w.animals if a.species == "Kuh"]
        schafe = [a for a in w.animals if a.species == "Schaf"]
        w.animals = kuehe[:2] + schafe[:2]
        kuehe[0].born = w.time
        schafe[1].alive = False
        w.next_day()
        self.assertEqual((w.count("Kuh"), w.count("Schaf")), (2, 1))
        schafe[1].alive = True
        w.time += 2 * DAY
        w.next_day()
        self.assertEqual((w.count("Kuh"), w.count("Schaf")), (3, 3))
        self.assertEqual(sum(a.born == w.time for a in w.animals), 2)
        for _ in range(16):
            w.time += DAY
            w.next_day()
        self.assertEqual((w.count("Kuh"), w.count("Schaf")), (15, 12))


class HoehlenTests(WeltTests):
    def setUp(self):
        super().setUp()
        self.nur_manuell()
        self.ebene = self.welt.mine.floors[0]
        self.betrete_mine(self.figur)

    def betrete_mine(self, p):
        p.bag['Spitzhacke']=1
        p.pos = CAVE
        self.assertTrue(self.welt.command(p, "Höhle"))
        self.welt.advance(1)
        self.assertTrue(p.cave)
        self.assertEqual((p.depth, p.pos), (0, hoehle.ENTRY))

    def bis_zur_arbeit(self, p):
        for _ in range(100):
            if p.work:
                return
            self.welt.advance(1)
        self.fail(f"{p.name} hat die Arbeit nicht begonnen.")

    def test_zwei_abbauauftraege_reservieren_verschiedene_steine(self):
        w = self.welt
        a, b = w.people[:2]
        self.betrete_mine(b)
        self.assertTrue(w.command(a, "Stein"))
        self.assertFalse(w.command(b, "Fund", a.target.pos))
        self.assertTrue(w.command(b, "Stein"))
        self.assertIsNot(a.target, b.target)
        quellen = a.target, b.target
        w.advance(60)
        for p, quelle in zip((a, b), quellen):
            self.assertIs(p.target, quelle)
            self.assertEqual((p.bag["Stein"], p.wear["Spitzhacke"], quelle.remaining), (0, 0, 0))
        w.advance(360)
        for p, quelle in zip((a, b), quellen):
            self.assertEqual((p.bag["Stein"], p.wear["Spitzhacke"]), (1, 1))
            self.assertIn(quelle.remaining, range(5, 10))
            self.assertFalse(quelle.depleted)

    def test_alle_abbaustellen_ueber_festen_boden_erreichbar(self):
        self.assertGreaterEqual(len(hoehle.MINES), 15)
        self.assertEqual(hoehle.route(hoehle.ENTRY, (180, 0)), [])
        for ziel in hoehle.MINES:
            with self.subTest(ziel=ziel):
                start = hoehle.ENTRY
                weg = hoehle.route(start, ziel)
                self.assertTrue(weg)
                self.assertEqual(weg[-1], ziel)
                for ende in weg:
                    n = max(1, math.ceil(math.dist(start, ende) * 4))
                    for j in range(n + 1):
                        x, y = (a + (b - a) * j / n for a, b in zip(start, ende))
                        self.assertTrue(hoehle.walkable(x, y))
                    start = ende

    def test_funde_am_eingang_bleiben_erschoepft(self):
        w, p = self.welt, self.figur
        self.assertFalse(self.ebene.torches)
        self.assertFalse(w.command(p, "Holz"))
        self.assertFalse(w.command(p, "Ziel", (180, 0)))
        abgebaut = []
        # Höchstens 4 Kohle + 4 Eisen + 10 Stein, ein Einsatz pro Stück.
        p.bag["Spitzhacke"] = 3
        for stoff in ("Kohle", "Eisen", "Stein"):
            with self.subTest(stoff=stoff):
                self.assertTrue(w.command(p, stoff))
                fund = p.target
                self.assertIn(fund, w.exposed(0))
                self.assertEqual(fund.kind, stoff)
                self.bis_zur_arbeit(p)
                self.assertEqual(p.pos, fund.pos)
                self.assertFalse(p.swimming)
                if stoff == "Stein":
                    self.steinquelle_leeren(p, fund)
                else:
                    gesamt = fund.remaining
                    self.assertIn(gesamt, range(2, 5))
                    dauer = {"Kohle": 120, "Eisen": 180}[stoff]
                    for nummer in range(1, gesamt + 1):
                        self.assertIs(p.target, fund)
                        self.assertEqual(p.work, dauer)
                        w.move(p, dauer - .25)
                        self.assertIn(fund, w.exposed(0))
                        self.assertEqual(p.bag[stoff], nummer - 1)
                        self.assertEqual(fund.remaining, gesamt - nummer + 1)
                        w.move(p, .25)
                        self.assertEqual(p.bag[stoff], nummer)
                        self.assertEqual(fund.remaining, gesamt - nummer)
                        self.assertEqual(fund.depleted, nummer == gesamt)
                        if nummer < gesamt:
                            self.assertIn(fund, w.exposed(0))
                            self.assertTrue(w.command(p, "Fund", fund.pos))
                            w.move(p, 0)
                self.assertTrue(fund.depleted)
                abgebaut.append(fund)
        self.assertTrue(w.command(p, "Verlassen"))
        w.advance(100)
        self.assertFalse(p.cave)
        self.assertEqual(p.pos, CAVE)
        self.tage_vergehen(365)
        self.betrete_mine(p)
        for fund in abgebaut:
            self.assertTrue(fund.depleted)
            self.assertNotIn(fund, w.exposed(0))
            self.assertFalse(w.command(p, "Fund", fund.pos))

    def test_dunkle_fundstelle_erst_mit_fackel_erreichbar(self):
        w, p = self.welt, self.figur
        # Hinter dem Westrand des Eingangslichts liegt ein weiteres Kohlevorkommen.
        ziel = (-62, 115)
        fels = (-47, 102)
        self.assertTrue(self.ebene.walkable(*ziel))
        self.assertFalse(self.ebene.lit(*ziel))
        self.assertFalse(self.ebene.walkable(*fels))
        self.assertFalse(self.ebene.lit(*fels))
        self.assertFalse(w.command(p, "Wand", fels))
        for befehl in ("Ziel", "Fund", "Kohle"):
            self.assertFalse(w.command(p, befehl, ziel))
            self.assertIsNone(p.goal)
        self.assertFalse(w.command(p, "Aufstellen"))
        p.bag["Holz"] = 1
        self.assertFalse(w.command(p, "Fackel"))
        self.assertTrue(w.command(p, "Kohle"))
        self.bis_zur_arbeit(p)
        self.assertEqual(p.work, 120)
        w.advance(120)
        kohle = p.bag["Kohle"]
        self.assertEqual(kohle, 1)
        self.assertTrue(w.command(p, "Fackel"))
        w.move(p, 0)
        w.advance(8)
        self.assertEqual(p.bag, Counter(Kohle=kohle - 1, Fackel=1, Spitzhacke=1))
        self.assertTrue(w.command(p, "Ziel", (-35, 114)))
        w.advance(20)
        self.assertFalse(w.command(p, "Fund", ziel))
        self.assertTrue(w.command(p, "Aufstellen"))
        self.assertEqual(p.bag["Fackel"], 0)
        self.assertEqual(self.ebene.torches, [p.pos])
        self.assertFalse(w.torches)
        self.assertTrue(self.ebene.lit(*ziel))
        self.assertTrue(w.command(p, "Wand", fels))
        self.assertTrue(w.command(p, "Fund", ziel))
        self.bis_zur_arbeit(p)
        self.assertEqual(p.work, 120)
        w.advance(120)
        self.assertEqual(p.pos, ziel)
        self.assertEqual(p.bag["Kohle"], kohle)

    def test_wand_wird_einmal_abgebaut_und_begehbar(self):
        w, p = self.welt, self.figur
        q = w.people[1]
        self.betrete_mine(q)
        self.assertTrue(w.command(p, "Wand"))
        wand = p.target
        self.assertFalse(self.ebene.walkable(*wand))
        self.assertFalse(w.command(q, "Wand"))
        self.bis_zur_arbeit(p)
        self.assertEqual(p.work, 60)
        w.advance(59.75)
        self.assertFalse(any(n.vein for n in w.exposed(0)))
        self.assertFalse(self.ebene.walkable(*wand))
        w.advance(.25)
        self.assertEqual(p.bag, Counter(Spitzhacke=1))
        self.assertEqual(p.wear["Spitzhacke"], 1)
        self.assertEqual(q.bag,Counter(Spitzhacke=1))
        self.assertIn(wand, self.ebene.dug)
        ader, = [n for n in w.exposed(0) if n.vein]
        self.assertEqual((ader.kind, ader.remaining), ("Kohle", 3))
        self.assertTrue(self.ebene.lit(*ader.pos))
        self.assertTrue(self.ebene.walkable(*ader.pos))
        self.assertTrue(w.command(p, "Ziel", wand))
        w.advance(10)
        self.assertEqual(p.pos, wand)
        self.assertTrue(w.command(q, "Wand"))
        self.assertNotEqual(q.target, wand)
        self.assertTrue(w.command(q, "Fund", ader.pos))
        self.assertIs(q.target, ader)
        self.assertFalse(w.command(p, "Fund", ader.pos))
        self.bis_zur_arbeit(q)
        self.assertEqual(q.work, 120)
        w.advance(120)
        self.assertEqual((q.bag["Kohle"], q.wear["Spitzhacke"], ader.remaining), (1, 1, 2))
        self.assertIn(ader, w.exposed(0))

    def test_andere_figur_nutzt_leiter_auch_ohne_eigene_fackel(self):
        w, p = self.welt, self.figur
        q = w.people[1]
        self.betrete_mine(q)
        p.bag["Fackel"] = 1
        self.assertTrue(w.command(p, "Schacht"))
        w.advance(62)
        self.assertEqual(self.ebene.down, {hoehle.ENTRY})
        self.assertEqual((p.depth, q.depth), (1, 0))
        for befehl, tiefe in (("Hinab", 1), ("Hinauf", 0)):
            self.assertTrue(w.command(q, befehl))
            w.advance(1)
            self.assertEqual(q.depth, tiefe)
            self.assertEqual(q.bag,Counter(Spitzhacke=1))

    def test_schacht_wird_beim_baubeginn_reserviert(self):
        w,p=self.welt,self.figur
        q=w.people[1]
        self.betrete_mine(q)
        p.bag["Fackel"]=q.bag["Fackel"]=1
        self.assertTrue(w.command(p,"Schacht"))
        self.assertFalse(w.command(q,"Schacht"))
        q.pos=(8,137)
        self.assertFalse(w.command(q,"Schacht"))
        w.advance(65)
        self.assertEqual(len(w.mine.floors[0].down),1)
        self.assertEqual(q.bag["Fackel"],1)

    def test_schacht_leitern_und_rueckweg_ohne_erneuten_abbau(self):
        w, p = self.welt, self.figur
        self.assertFalse(w.command(p, "Hinab"))
        self.assertFalse(w.command(p, "Hinauf"))
        self.assertFalse(w.command(p, "Schacht"))
        p.bag.update(Fackel=3)
        self.assertTrue(w.command(p, "Ziel", (-35, 114)))
        w.advance(30)
        ort = p.pos
        self.assertNotEqual(ort, hoehle.ENTRY)
        for tiefe in (1, 2):
            self.assertTrue(w.command(p, "Schacht"))
            w.move(p, 0)
            self.assertEqual(p.work, 30)
            w.advance(30)
            self.assertEqual((p.depth, p.pos), (tiefe, ort))
            self.assertEqual(p.bag["Fackel"], 3 - tiefe)
            self.assertIn(ort, w.mine.floors[tiefe].torches)
        self.assertFalse(w.command(p, "Schacht"))
        self.assertFalse(w.command(p, "Hinab"))
        vorher = [(f.dug.copy(), f.torches.copy()) for f in w.mine.floors]
        gepaeck = p.bag.copy()
        for befehl, tiefe in (("Hinauf", 1), ("Hinauf", 0), ("Hinab", 1), ("Hinab", 2)):
            self.assertTrue(w.command(p, befehl))
            w.advance(1)
            self.assertEqual((p.depth, p.pos), (tiefe, ort))
            self.assertFalse(w.command(p, "Schacht"))
        self.assertTrue(w.command(p, "Verlassen"))
        w.advance(60)
        self.assertFalse(p.cave)
        self.assertEqual((p.depth, p.pos), (0, CAVE))
        self.assertEqual(p.bag, gepaeck)
        self.assertEqual([(f.dug, f.torches) for f in w.mine.floors], vorher)


if __name__ == "__main__":
    unittest.main()
