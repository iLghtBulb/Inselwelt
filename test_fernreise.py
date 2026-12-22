"""Von der Hauptinsel nach Fjordland, inklusive Rückfahrt und Tagesbedarf."""
import math
import unittest

from boote import Boat, EAST, LAKE_PORTS, PORTS, waterfront
from fernreise import ANKER, HAFEN, PROVIANT, SPEED, build, remaining, site, start
from regeln import DAY
from simulation import World


class FernreiseTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.p,self.q,self.r=self.w.people
        for person in self.w.people:
            person.manual=True
        self.w.chest.food=2*PROVIANT

    def einsteigen(self,port=EAST,mitfahrer=False,gross=True):
        w,p,q=self.w,self.p,self.q
        b=Boat(port[1],False,port[0],p.name,large=gross)
        w.boats.append(b)
        for person in ((p,q) if mitfahrer else (p,)):
            person.pos=port[0]
            self.assertTrue(w.command(person,"Einsteigen",b))
        w.advance(31)
        self.assertIs(p.boat,b)
        return b

    def test_keine_fernfahrt_vom_binnensee_oder_zu_fuss(self):
        w,p=self.w,self.p
        self.assertFalse(start(w,p))
        self.einsteigen(LAKE_PORTS[0])
        self.assertFalse(start(w,p))
        self.assertEqual(w.chest.food,2*PROVIANT)

    def test_kleinboot_kann_nicht_zum_kap(self):
        w,p=self.w,self.p
        b=self.einsteigen(gross=False)
        self.assertFalse(w.command(p,"Überfahrt"))
        self.assertIsNone(b.voyage)
        self.assertEqual(w.chest.food,2*PROVIANT)
        self.assertIsNone(waterfront((HAFEN[0]+10,0),False))

    def test_kleine_boote_halten_werft_frei(self):
        from bootsplatz import choose_site
        w,p=self.w,self.p
        w.werft.site=EAST
        self.assertNotEqual(w.free_berth(),EAST)
        w.werft.site=None
        w.werft.site=choose_site(w,p)
        self.assertGreaterEqual(math.dist(choose_site(w,p)[1],w.werft.site[1]),50)

    def test_bauauftrag_kein_zweites_schiff_aus_demselben_vorrat(self):
        from expedition import DAUER
        w,p,q=self.w,self.p,self.q
        yard=w.werft
        yard.site=site(w)
        p.pos=q.pos=yard.pos
        yard.holz,yard.stoff=100,399
        self.assertFalse(w.command(p,"Großschiff"))
        yard.stoff+=1
        self.assertTrue(w.command(p,"Großschiff"))
        self.assertFalse(w.command(q,"Großschiff"))
        w.advance(DAUER["Großschiff"]-1)
        self.assertFalse(w.boats)
        self.assertEqual((yard.holz,yard.stoff),(100,400))
        w.advance(2)
        self.assertEqual(w.boats,[yard.schiff])
        self.assertTrue(yard.schiff.large)
        self.assertEqual((yard.holz,yard.stoff),(0,0))
        self.assertFalse(w.command(q,"Großschiff"))

    def test_stapellauf_nur_am_freien_bauplatz_mit_allem_material(self):
        w,p,q=self.w,self.p,self.q
        platz=site(w)
        self.assertIsNotNone(platz)
        shore,anchor=platz
        w.werft.site,w.werft.holz,w.werft.stoff=platz,100,400
        self.assertIsNone(build(w,p,platz))
        p.pos=q.pos=shore
        klein=Boat(anchor,False,shore,p.name)
        w.boats.append(klein)
        self.assertIsNone(build(w,p,platz))
        self.assertNotEqual(site(w),platz)
        w.boats.remove(klein)
        for holz,stoff in ((99,400),(100,399)):
            w.werft.holz,w.werft.stoff=holz,stoff
            self.assertIsNone(build(w,p,platz))
            self.assertEqual((w.werft.holz,w.werft.stoff),(holz,stoff))
        w.werft.holz,w.werft.stoff=103,405
        b=build(w,p,platz)
        self.assertTrue(b.large)
        self.assertEqual((b.shore,b.pos),platz)
        self.assertEqual((w.werft.holz,w.werft.stoff),(3,5))
        self.assertIsNone(build(w,q,platz))
        self.assertEqual(w.boats,[b])
        self.assertIsNone(w.boat_for(p,shared=True))
        self.assertFalse(w.boat_expected())
        self.assertFalse(w.seat_available(p,b,mode="Waldinsel"))
        self.assertTrue(w.command(p,"Einsteigen",b))
        self.assertTrue(w.command(q,"Einsteigen",b))
        w.advance(25)
        self.assertEqual(b.occupants,(p,q))
        self.assertFalse(w.command(p,"Ziel",(0,0)))
        self.assertFalse(w.command(p,"Waldinsel"))
        self.assertTrue(start(w,p))
        self.assertAlmostEqual(SPEED*3600/1852,45)
        self.assertAlmostEqual(remaining(p),100,delta=.1)

    def test_abfahrt_ohne_proviant_veraendert_nichts(self):
        w,p=self.w,self.p
        b=self.einsteigen(mitfahrer=True)
        w.werft.proviant=PROVIANT
        w.chest.food-=PROVIANT+1
        self.assertFalse(w.command(p,"Überfahrt"))
        self.assertIsNone(b.voyage)
        self.assertEqual((w.werft.proviant,w.chest.food),(PROVIANT,PROVIANT-1))
        self.assertEqual(b.pos,EAST[1])
        w.chest.food+=2
        self.assertTrue(w.command(p,"Überfahrt"))
        self.assertEqual((w.werft.proviant,w.chest.food),(0,1))
        self.assertFalse(w.command(p,"Überfahrt"))
        self.assertEqual((w.werft.proviant,w.chest.food),(0,1))

    def test_zwei_reisende_eine_ration_pro_tag_hin_und_zurueck(self):
        w,p,q=self.w,self.p,self.q
        b=self.einsteigen(mitfahrer=True)
        self.assertTrue(w.command(q,"Überfahrt"))
        self.assertEqual(w.chest.food,0)
        self.assertGreaterEqual(remaining(p),100)
        self.assertEqual(remaining(q),remaining(p))
        self.assertFalse(w.command(p,"Ziel",(0,0)))
        self.assertFalse(w.command(q,"Aussteigen"))
        for hin in (True,False):
            zeit=remaining(p)*1000/SPEED
            startzeit=w.time
            water=b.voyage.water
            w.advance(DAY)
            self.assertAlmostEqual(remaining(p),remaining(q))
            self.assertEqual(b.pos,p.pos)
            self.assertEqual(b.pos,q.pos)
            self.assertNotEqual(b.pos,ANKER)
            self.assertEqual(b.voyage.water,water-2)
            w.advance(zeit-DAY-10)
            for _ in range(25):
                if not p.aboard:
                    break
                w.advance(1)
            self.assertFalse(p.aboard or q.aboard)
            self.assertLess(abs(w.time-startzeit-zeit),10)
            self.assertEqual((p.needs.hearts,q.needs.hearts),(2,2))
            self.assertEqual((p.missed_nights,q.missed_nights),(0,0))
            if hin:
                self.assertEqual((p.pos,q.pos,b.shore,b.pos),(HAFEN,HAFEN,HAFEN,ANKER))
                self.assertFalse(w.seat_available(self.r,b))
                self.assertIsNone(w.boat_for(self.r,shared=True))
                q.pos=(HAFEN[0]-400,0)
                self.assertFalse(start(w,p))
                q.pos=(HAFEN[0]-180,0)
                p.pos=(HAFEN[0]-155,41)
                self.assertTrue(start(w,p))
                self.assertEqual((p.task,q.task),("Zum Ostkap","Zum Ostkap"))
                w.advance(8.5)
                self.assertEqual(p.pos,HAFEN)
                self.assertNotEqual(q.pos,HAFEN)
                w.advance(.5)
                self.assertEqual(b.occupants,(p,q))
                self.assertEqual(w.chest.food,0)
        self.assertEqual((p.pos,q.pos,b.shore,b.pos),(EAST[0],EAST[0],EAST[0],EAST[1]))
        self.assertIsNone(b.voyage)
        self.assertIsNone(b.origin)
        self.assertTrue(w.seat_available(p,b))

    def test_alle_ausgangshaefen_haben_einen_kurs(self):
        from fernreise import _route
        for _,anchor in PORTS[False]:
            route=_route(anchor)
            self.assertTrue(route)
            self.assertEqual((route[0],route[-1]),(anchor,ANKER))
            self.assertGreaterEqual(sum(math.dist(a,b) for a,b in zip(route,route[1:])),100000)


if __name__=="__main__":
    unittest.main()
