"""Vollständige Weiderunden einschließlich aller Plätze für Jungtiere."""
import math
import unittest

import wege
from insel import water
from simulation import World
from tierwege import PLACES, between, herd_trail


class HerdenwegeTests(unittest.TestCase):
    def test_jede_etappe_meidet_baumstaemme_und_bleibt_an_land(self):
        world=World(338)
        trunks=[box for box in wege.obstacles(world) if getattr(box.owner,"kind",None)=="Holz"]
        self.assertTrue(trunks)
        for species in ("Kuh","Schaf","Pferd"):
            for slot in range(len(PLACES)):
                with self.subTest(tier=species,platz=slot):
                    trail=herd_trail(species,slot)
                    self.assertEqual(trail.points[0],trail.points[-1])
                    for a,b,start,end in zip(trail.points,trail.points[1:],trail.times,trail.times[1:]):
                        self.assertGreater(end,start)
                        self.assertLessEqual(math.dist(a,b),10*(end-start))
                        self.assertFalse(any(t.crosses(a,b) for t in trunks),(a,b))
                        n=max(1,math.ceil(math.dist(a,b)/4))
                        self.assertFalse(any(water(*between(a,b,i/n)) for i in range(n+1)),(a,b))


if __name__=="__main__":
    unittest.main()
