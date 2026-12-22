"""Minenlogik ohne Grafikfenster prüfen. Start mit python -m unittest test_bergbau."""
import math
import unittest

from bergbau import BLOCK, LEVELS, Mine
from hoehle import ENTRY, FELDER, _feld


class BergbauTests(unittest.TestCase):
    def setUp(self):
        self.mine = Mine(734)
        self.oben, self.mitte, self.unten = self.mine.floors

    def test_am_anfang_nur_der_eingang_hell(self):
        self.assertEqual((LEVELS, BLOCK), (3, 8))
        self.assertEqual(self.oben.cells, FELDER)
        for tiefe, ebene in enumerate(self.mine.floors):
            self.assertEqual(ebene.depth, tiefe)
            self.assertIsInstance(ebene.light, bytes)
            self.assertIsInstance(ebene.cells, bytes)
            self.assertEqual(len(ebene.light), 360 * 360)
            self.assertFalse(ebene.up or ebene.down or ebene.dug or ebene.torches)
            if tiefe:
                self.assertEqual(ebene.cells, bytes(360 * 360))
                self.assertEqual(ebene.light, bytes(360 * 360))
                self.assertIsNone(ebene.wall(ENTRY))
                self.assertFalse(ebene.place(ENTRY))
        licht = self.oben.light
        self.assertEqual(licht[_feld(*ENTRY)], 255)
        self.assertGreater(licht[_feld(0, 115)], licht[_feld(0, 100)])
        self.assertTrue(self.oben.lit(0, 82))
        self.assertFalse(self.oben.lit(0, 81))

    def test_dunkle_wege_werden_nicht_benutzt(self):
        ebene = self.oben
        self.assertTrue(ebene.walkable(0, 0))
        self.assertFalse(ebene.lit(0, 0))
        self.assertEqual(ebene.route(ENTRY, (0, 0)), [])
        self.assertIsNone(ebene.wall((0, 0)))
        self.assertTrue(ebene.place((0, 0)))
        self.assertTrue(ebene.lit(0, 0))
        self.assertEqual(ebene.route(ENTRY, (0, 0)), [])  # Dunkle Lücke zwischen den Lichtkreisen.
        self.assertFalse(ebene.place((.5, .2)))
        self.assertEqual(ebene.revision, 1)

    def test_erster_block_liefert_genau_einmal_kohle(self):
        ebene = self.oben
        block, zugang = ebene.wall(ENTRY)
        self.assertTrue(ebene.route(ENTRY, zugang))
        self.assertFalse(ebene.walkable(*block))
        self.assertEqual(ebene.dig(block), ("Kohle", 3))
        self.assertIn(block, ebene.dug)
        self.assertTrue(ebene.route(ENTRY, block))
        self.assertIsNone(ebene.dig(block))
        self.assertEqual(ebene.revision, 1)

    def test_schacht_oeffnet_neun_bloecke_mit_einer_fackel(self):
        pos = (1.2, 135.7)
        self.assertEqual(self.mine.sink(0, pos), pos)
        self.assertEqual(self.oben.down, {pos})
        self.assertEqual(self.mitte.up, {pos})
        self.assertEqual(self.mitte.torches, [pos])
        self.assertEqual(len(self.mitte.dug), 9)
        self.assertEqual(self.mitte.cells.count(1), 9 * BLOCK**2)
        self.assertTrue(self.mitte.lit(*pos))
        self.assertIsNone(self.mine.sink(0, pos))
        self.assertIsNone(self.mine.sink(0, ENTRY))  # Derselbe Block.
        self.assertEqual((self.oben.revision, self.mitte.revision), (1, 1))
        self.assertEqual(self.mine.sink(1, pos), pos)
        self.assertEqual(self.unten.up, {pos})
        self.assertEqual(self.unten.torches, [pos])
        self.assertIsNone(self.mine.sink(2, pos))
        self.assertFalse(self.unten.down)

    def test_kein_abbau_im_dunkeln_oder_ausserhalb(self):
        for pos in ((0, 0), (0, 159), (-181, 137), (180, 0)):
            self.assertIsNone(self.mine.sink(0, pos))
            self.assertIsNone(self.oben.dig(pos))
        self.assertIsNone(self.mine.sink(-1, ENTRY))
        self.assertIsNone(self.mine.sink(1, ENTRY))
        self.assertFalse(self.oben.place((180, 0)))
        self.assertFalse(self.oben.place((0, 159)))
        self.assertEqual(self.oben.revision, 0)

    def test_gezielter_abbau_und_fackelreichweite(self):
        self.mine.sink(0, ENTRY)
        ebene = self.mitte
        self.assertTrue(ebene.lit(12, 136))  # Stirnseite sichtbar, dahinter Fels.
        self.assertFalse(ebene.lit(13, 136))
        block, zugang = ebene.wall((12, 136))
        self.assertEqual(block, (16, 136))
        self.assertTrue(ebene.route(ENTRY, zugang))
        self.assertIsNone(ebene.dig((24, 136)))
        for x in (16, 24, 32, 40):
            self.assertIsNotNone(ebene.dig((x, 136)))
        self.assertTrue(ebene.lit(43, 137))
        self.assertFalse(ebene.lit(44, 137))
        self.assertIsNone(ebene.dig((48, 136)))
        self.assertTrue(ebene.place((32, 136)))
        self.assertIsNotNone(ebene.dig((48, 136)))
        self.assertTrue(ebene.route(ENTRY, (48, 136)))

    def test_ebene_drei_braucht_licht_auf_der_wandkante(self):
        self.mine.sink(0, ENTRY)
        self.mine.sink(1, ENTRY)
        ebene = self.unten
        self.assertEqual(ebene.torches, [ENTRY])
        for x in (16, 24, 32, 40):
            kante = (x-4, 136)
            self.assertTrue(ebene.lit(*kante))
            block, stand = ebene.wall(kante)
            self.assertTrue(ebene.lit(*stand))
            self.assertIsNotNone(ebene.dig(block))
        self.assertFalse(ebene.lit(44, 136))
        self.assertIsNone(ebene.wall((44, 136)))
        self.assertIsNone(ebene.dig((48, 136)))
        self.assertTrue(ebene.place((32, 136)))
        self.assertIsNotNone(ebene.dig((48, 136)))

    def test_fels_wirft_schatten_weg_fuehrt_um_die_ecke(self):
        self.mine.sink(0, ENTRY)
        ebene = self.mitte
        ziel = (24, 144)
        for block in ((16, 136), (24, 136), ziel):
            self.assertIsNotNone(ebene.dig(block))
        self.assertTrue(ebene.walkable(*ziel))
        self.assertFalse(ebene.lit(*ziel))
        self.assertEqual(ebene.route(ENTRY, ziel), [])
        self.assertTrue(ebene.place((24, 136)))
        weg = ebene.route(ENTRY, ziel)
        self.assertGreater(len(weg), 1)
        self.assertEqual(weg[-1], ziel)
        start = ENTRY
        for ende in weg:
            n = math.ceil(math.dist(start, ende) * 10)
            for i in range(n + 1):
                x, y = (a + (b-a)*i/n for a,b in zip(start, ende))
                self.assertTrue(ebene.walkable(x, y) and ebene.lit(x, y))
            start = ende

    def test_vorkommen_unabhaengig_von_abbaufolge(self):
        def ertraege(bloecke):
            mine = Mine(342)
            mine.sink(0, ENTRY)
            return {block: mine.floors[1].dig(block) for block in bloecke}

        bloecke = [(16, 136), (-16, 136), (0, 152), (0, 120)]
        ausbeute = ertraege(bloecke)
        self.assertEqual(ausbeute, ertraege(reversed(bloecke)))
        for stoff, menge in ausbeute.values():
            self.assertIn(stoff, ("Stein", "Kohle", "Eisen", "Gold"))
            self.assertGreater(menge, 0)


if __name__ == "__main__":
    unittest.main()
