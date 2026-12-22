"""Fjordlands Maßstab, Flächen, Tiere, Küstenbesuch und Kameraziele."""
import math
import os
import unittest
from unittest.mock import patch

import numpy as np

from fernkarte import sea
import festland as land
import insel
from regeln import DAY
from simulation import World
import wildnis as wild


class FjordlandTests(unittest.TestCase):
    def test_massstab_und_biome(self):
        self.assertAlmostEqual(-insel.coast(math.pi)-land.KAP,100_000)
        self.assertEqual(insel.terrain(land.KAP,0),"Strand")
        self.assertEqual(insel.terrain(land.KAP+1,0),"Meer")
        self.assertAlmostEqual(land.flaeche(35000),24_700_000,delta=170_000)
        for (_,pt,_),expected in zip(wild.SITES,(land.WALD,land.GRAS,land.STEPPE,
                land.WALD,land.BERG,land.SAND,land.SEE,land.TAIGA)):
            self.assertEqual(land.biome(*pt),expected)
            self.assertEqual(insel.terrain(*pt),land.NAMEN[expected])
        for _,pt,_ in wild.VILLAGES:
            self.assertFalse(insel.water(*pt))

    def test_karte_und_simulation_haben_gleiche_biome(self):
        xs=np.linspace(-7_500_000,0,65)
        ys=np.linspace(-4_700_000,4_700_000,45)
        expected=land.modell(xs[None,:],ys[:,None],np)[0]
        actual=np.array([[land.biome(x,y) for x in xs] for y in ys])
        np.testing.assert_array_equal(expected,actual)

    def test_kein_gespiegeltes_oder_wiederholtes_meer(self):
        x=np.arange(128)[None,:]*125+3_610_000
        y=np.arange(96)[:,None]*125-1_975_000
        first=sea(x,y,125)
        self.assertGreater(first.std(axis=(0,1)).mean(),.5)
        for other in (first[::-1],first[:,::-1],sea(x+16_000,y,125),sea(x,y+12_000,125)):
            self.assertGreater(np.abs(first-other).mean(),.5)
        np.testing.assert_array_equal(first,sea(x,y,125))

    def test_herden_und_orten_bleiben_beim_kameraschwenk_erhalten(self):
        for i,kinds in ((2,{"Bison","Pferd"}),(3,{"Wolf","Bär","Beeren"}),
                        (4,{"Ziege"}),(6,{"Vogel","Ente"}),(8,{"Barbar"})):
            center=wild.SITES[i][1]
            animals=list(wild.around(center,200,200))
            self.assertTrue(kinds<={o.kind for o in animals})
            wild.region.cache_clear()
            self.assertEqual(list(wild.around(center,200,200)),animals)
            for duck in (o for o in animals if o.kind=="Ente"):
                self.assertEqual(land.biome(*duck.at(71)),land.SEE)

    def test_besucher_essen_und_erhalten_mais(self):
        w=World(338)
        p,q,r=w.people
        q.manual=r.manual=True
        p.pos=land.KAP-6,0
        self.assertFalse(p.swimming)
        w.advance(170)
        self.assertEqual(p.bag["Mais"],1)
        self.assertEqual((p.needs.eaten,p.needs.water),(3,1))
        self.assertTrue(w.command(p,"Ziel",wild.PORT))
        self.assertFalse(w.command(p,"Ziel",(0,0)))
        self.assertFalse(w.command(q,"Ziel",wild.PORT))
        w.advance(150)
        self.assertEqual(p.pos,wild.PORT)
        self.assertEqual(p.bag["Mais"],1)

    def test_bauern_ernten_und_zuechten_ohne_zuschauer(self):
        w=World(338)
        village=w.villages[0]
        before=(village.cattle,village.grain)
        w.time=165*DAY
        wild.dawn(w)
        wild.dawn(w)
        self.assertEqual(village.harvests,1)
        self.assertGreater(village.cattle,before[0])
        self.assertGreater(village.grain,before[1])
        self.assertTrue(any(v.hostile for v in w.villages))

    def test_baer_langsamer_als_wolf_und_staerker(self):
        wolf,bear=(wild.DANGERS[k] for k in ("Wolf","Bär"))
        self.assertLess(bear[0],wolf[0])
        self.assertGreater(bear[1],wolf[1])
        for kind,hp in (("Wolf",1),("Bär",0)):
            w=World(338)
            p=w.people[0]
            p.manual=True
            center=wild.SITES[3][1]
            enemy=next(o for o in wild.around(center,90,90) if o.kind==kind)
            a=enemy.at(w.time)
            p.pos=(a[0]+22,a[1])
            wild.hunt(w,p,1)
            self.assertLess(math.dist(w.chases[enemy].pos,p.pos),22)
            p.pos=w.chases[enemy].pos
            w.time+=1
            wild.hunt(w,p,1)
            self.assertEqual(p.needs.hearts,hp)
            self.assertEqual(bool(w.bodies),not hp)


class AtlasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env=patch.dict(os.environ,SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy")
        cls.env.start()
        import spiel
        cls.spiel=spiel
        spiel.font.cache_clear()

    @classmethod
    def tearDownClass(cls):
        cls.spiel.font.cache_clear()
        cls.spiel.pg.quit()
        cls.env.stop()

    def test_atlas_und_tasten_bewegen_nur_die_kamera(self):
        pg=self.spiel.pg
        game=self.spiel.Game((1050,680),338)
        game.paused=True
        game.draw()
        start=game.chosen.pos
        for key,panel in ((pg.K_i,"Inventar"),(pg.K_g,"Fjordland")):
            game.handle(pg.event.Event(pg.KEYDOWN,key=key))
            game.draw()
            self.assertEqual(game.dialog,panel)
            game.action("Zu")
        for i,(_,pt,_) in enumerate(wild.SITES):
            game.action("Gebiet "+str(i))
            game.draw()
            self.assertLess(math.dist(pt,game.map.focus),.01)
            self.assertTrue(game.map.wild_boxes)
            self.assertEqual(game.chosen.pos,start)
        game.action("Insel")
        game.draw()
        self.assertEqual(game.map.focus,(540,0))
        self.assertFalse(game.map.wild_boxes)


if __name__=="__main__":
    unittest.main()
