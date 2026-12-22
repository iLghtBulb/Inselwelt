"""Jagd, Gefahren auf der Waldinsel und Absprachen der Figuren ohne Grafik testen."""

import math
import unittest

from ausruestung import DURABILITY
from insel import LAKES, terrain
from kampf import damage
from regeln import DAY
from simulation import World
from waldinsel import GEYSER, TENTS, VILLAGE


class InselweltTest(unittest.TestCase):
    def setUp(self):
        self.welt = World(seed=73)
        self.figur = self.welt.people[0]
        for p in self.welt.people:
            p.manual = True

    def auf_waldinsel(self, ort):
        self.figur.forest = True
        self.figur.pos = ort

    def neuer_tag(self):
        for p in self.welt.people:
            p.needs.eat(3)
            p.needs.drink("Bach")
        self.welt.advance(DAY - self.welt.time % DAY)


class TierTests(InselweltTest):
    def test_enten_je_see_und_auswachsen_nach_zwei_tagen(self):
        w = self.welt
        # Dieser Test verfolgt dieselben Jungtiere bis zum Auswachsen.
        # Ein sattes Rudel lässt auch das Kalb auf der freien Weide am Leben.
        w.fed_until = 3*DAY
        enten = [a for a in w.animals if a.species == "Ente"]
        for x, y, *_ in LAKES:
            self.assertEqual(sum(math.dist((x, y), a.home) < 110 for a in enten), 3)
        for a in enten:
            self.assertEqual(a.hp, 1)
            self.assertFalse(a.young)
            for sekunde in range(0, DAY, 60):
                self.assertEqual(terrain(*a.position(sekunde)), "See")
        self.neuer_tag()
        junge = [a for a in w.animals if a.young]
        self.assertCountEqual([a.species for a in junge], ["Ente", "Ente", "Kuh", "Schaf"])
        self.neuer_tag()
        self.assertTrue(all(a.young and a.hp == .5 for a in junge))
        self.neuer_tag()
        for a in junge:
            self.assertFalse(a.young)
            self.assertEqual(a.hp, 3 if a.species == "Kuh" else 1)
        self.assertEqual(w.count("Ente"), 8)

    def test_eine_einzige_ente_im_see_zeugt_keinen_nachwuchs(self):
        w = self.welt
        x, y, *_ = LAKES[0]
        gruppe = [a for a in w.animals if a.species == "Ente" and math.dist(a.home, (x, y)) < 110]
        for ente in gruppe[1:]:
            ente.alive = False
        self.neuer_tag()
        self.assertEqual(w.count("Ente"), 5)
        self.assertTrue(all(math.dist(a.home, (x, y)) >= 110 for a in w.animals
                            if a.species == "Ente" and a.young))

    def test_entenjagd_mit_bogen_und_gebratene_beute(self):
        w, p = self.welt, self.figur
        ente = next(a for a in w.animals if a.species == "Ente")
        p.pos = ente.position(w.time)
        self.assertFalse(w.command(p, "Ente"))
        p.bag["Bogen"] = 1
        self.assertTrue(w.command(p, "Ente"))
        self.assertIs(p.target, ente)
        w.advance(10)
        self.assertFalse(ente.alive)
        self.assertEqual((ente.hp, p.cargo, p.wear["Bogen"]), (0, "Ente", 1))
        self.assertEqual(w.count("Ente"), 5)
        self.assertFalse(w.command(p, "Schaf"))
        w.fire_pos = w.chest_pos = (-218, 75)
        w.fire = True
        self.assertTrue(w.command(p, "Lager"))
        w.advance(900)
        self.assertEqual((p.cargo, w.chest.food, p.needs.hearts), ("", 4, 2))

    def test_waffenschaden(self):
        for waffe, schaden in (("Steinschwert", .5), ("Axt", .5), ("Speer", .5),
                               ("Bogen", 1), ("Eisenspeer", 1), ("Eisenaxt", 1),
                               ("Eisenschwert", 1.5)):
            with self.subTest(waffe=waffe):
                self.assertEqual(damage(waffe), schaden)

    def test_waffenbruch_unterbricht_jagd_und_verletzung_bleibt(self):
        w, p = self.welt, self.figur
        kuh = next(a for a in w.animals if a.species == "Kuh")
        self.assertEqual(kuh.hp, 3)
        p.pos = kuh.position(w.time)
        p.bag["Steinschwert"] = 1
        p.wear["Steinschwert"] = DURABILITY["Steinschwert"] - 1
        self.assertTrue(w.command(p, "Kuh"))
        w.advance(20)
        self.assertEqual(kuh.hp, 2.5)
        self.assertTrue(kuh.alive)
        self.assertFalse(p.cargo or p.weapon or p.task)
        p.pos = kuh.position(w.time)
        p.bag["Eisenschwert"] = 1
        self.assertTrue(w.command(p, "Kuh"))
        self.assertIs(p.target, kuh)
        w.advance(30)
        self.assertFalse(kuh.alive)
        self.assertEqual((kuh.hp, p.cargo, p.wear["Eisenschwert"]), (0, "Kuh", 2))


class WaldinselTests(InselweltTest):
    def test_barbaren_bewachen_die_zelte_und_koennen_besiegt_werden(self):
        w, p = self.welt, self.figur
        self.assertEqual([g.home for g in w.guards], list(TENTS))
        self.assertEqual({g.weapon for g in w.guards}, {"Axt", "Schwert"})
        self.assertTrue(all(g.hp == 2 for g in w.guards))
        self.assertFalse(w.command(p, "Angreifen"))
        gegner = w.guards[0]
        self.auf_waldinsel(gegner.pos)
        self.assertFalse(w.command(p, "Angreifen"))
        p.bag["Eisenschwert"] = 1
        self.assertTrue(w.command(p, "Angreifen"))
        self.assertIs(p.target, gegner)
        w.advance(3)
        self.assertEqual((gegner.hp, p.needs.hearts), (.5, 2))
        w.advance(1)
        self.assertEqual(p.needs.hearts, 1)
        w.advance(20)
        self.assertEqual((gegner.hp, p.wear["Eisenschwert"]), (0, 2))
        self.assertTrue(p.needs.alive)
        self.assertFalse(p.task)
        self.assertTrue(w.command(p, "Angreifen"))
        self.assertIsNot(p.target, gegner)

    def test_panzer_schuetzt_bis_zum_bruch_und_wache_trifft_nicht_staendig(self):
        w, p = self.welt, self.figur
        self.auf_waldinsel(w.guards[1].pos)
        p.bag["Eisenpanzer"] = 1
        p.wear["Eisenpanzer"] = DURABILITY["Eisenpanzer"] - 1
        w.advance(4)
        self.assertEqual((p.bag["Eisenpanzer"], p.needs.hearts), (0, 2))
        w.advance(5)
        self.assertEqual(p.needs.hearts, 2)
        w.advance(1)
        self.assertEqual(p.needs.hearts, 1)
        w.advance(6)
        self.assertFalse(p.needs.alive)
        self.assertFalse(w.command(p, "Saatgut"))

    def test_saatgut_ist_begrenzt_und_der_fund_wird_nur_einmal_gemeldet(self):
        w, p = self.welt, self.figur
        self.assertFalse(w.command(p, "Saatgut"))
        self.auf_waldinsel(VILLAGE)
        vorher = len(w.messages)
        self.assertEqual(w.seeds_left, 4)
        for i in range(4):
            self.assertTrue(w.command(p, "Saatgut"))
            w.move(p, 0)
            self.assertEqual(p.work, 8)
            w.advance(7)
            self.assertEqual(p.bag["Weizensamen"], 50 * i)
            w.advance(1)
            self.assertEqual(p.bag["Weizensamen"], 50 * (i + 1))
            self.assertEqual(w.seeds_left, 3 - i)
        self.assertFalse(w.command(p, "Saatgut"))
        self.assertEqual(len(w.messages), vorher + 1)
        self.assertIn("Weizensamen", w.messages[0][3])
        self.assertTrue(p.mind.knows("Weizensamen"))
        for q in w.people[1:]:
            self.assertTrue(q.mind.knows("Saat gefunden"))
            self.assertEqual(q.bag["Weizensamen"], 0)

    def test_letzte_saatgutportion_nicht_doppelt_vergeben(self):
        w = self.welt
        w.seeds_left = 1
        for p in w.people:
            p.forest = True
            p.pos = VILLAGE
            w.command(p, "Saatgut")
        w.advance(10)
        self.assertEqual(w.seeds_left, 0)
        self.assertCountEqual([p.bag["Weizensamen"] for p in w.people], [50, 0, 0])

    def test_geysir_kostet_pro_betreten_ein_herz(self):
        w, p = self.welt, self.figur
        x, y = GEYSER
        self.auf_waldinsel((x + 16, y))
        w.advance(5)
        self.assertEqual(p.needs.hearts, 2)
        self.assertTrue(w.command(p, "Ziel", GEYSER))
        w.advance(1)
        self.assertEqual(p.needs.hearts, 1)
        self.assertTrue(p.in_geyser)
        self.assertIn("Geysir", w.messages[0][3])
        w.advance(20)
        self.assertEqual(p.needs.hearts, 1)
        self.assertTrue(w.command(p, "Ziel", (x + 16, y)))
        w.advance(8)
        self.assertFalse(p.in_geyser)
        self.assertTrue(w.command(p, "Ziel", GEYSER))
        w.advance(1)
        self.assertFalse(p.needs.alive)


class ChatTests(InselweltTest):
    def test_wasserfund_informiert_nur_lebende_und_erscheint_einmal(self):
        w = self.welt
        a, b, c = w.people
        w.death(c, "Test")
        vorher = len(w.messages)
        self.assertTrue(w.command(a, "Trinken"))
        w.advance(500)
        self.assertTrue(a.mind.knows("Trinkwasser"))
        self.assertTrue(b.mind.knows("Trinkwasser"))
        self.assertFalse(c.mind.knows("Trinkwasser"))
        zeit, name, farbe, text = next(row for row in w.messages if "Bach" in row[3])
        self.assertLessEqual(zeit, w.time)
        self.assertEqual((name, farbe), (a.name, a.color))
        self.assertIn("Bach", text)
        w.learn(a, "Trinkwasser")
        w.learn(b, "Trinkwasser")
        # Auf diesem Weg zum Bach kommt Mira auch an Lios Leiche vorbei.
        neue=list(w.messages)[:len(w.messages)-vorher]
        self.assertEqual(len(neue),2)
        self.assertEqual(sum("Bach" in text for _,_,_,text in neue),1)
        self.assertEqual(sum("Lio tot" in text for _,_,_,text in neue),1)
        self.assertEqual(b.mind.deaths[w.bodies[0]][0],a.name)

    def test_hilferuf_startet_jagd_und_laesst_manuelle_figur_in_ruhe(self):
        w = self.welt
        a, b, c = w.people
        b.bag["Bogen"] = c.bag["Bogen"] = 1
        c.manual = False
        vorher = len(w.messages)
        w.ask_food(a, w.people)
        self.assertFalse(b.task)
        self.assertEqual(c.task, "Jagd")
        self.assertEqual((w.messages[1][1], w.messages[0][1]), (a.name, c.name))
        w.ask_food(a, w.people)
        self.assertEqual(len(w.messages), vorher + 2)


if __name__ == "__main__":
    unittest.main()
