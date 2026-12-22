"""Von der fertig ausgerüsteten Werft ohne Spielerbefehle nach Fjordland und heim."""
import math
import unittest

import fernreise
from regeln import DAY
from simulation import World


class BesatzungTests(unittest.TestCase):
    def setUp(self):
        w=World(338)
        w.weather_until=math.inf
        w.people=w.people[:2]
        p,q=w.people
        for person in (p,q):
            person.needs.eat(3)
            person.needs.drink("Bach")
        yard=w.werft
        yard.phase="Vorbereitung"
        yard.next=0
        yard.site=fernreise.site(w)
        yard.holz,yard.stoff=100,400
        yard.proviant=2*fernreise.PROVIANT
        p.pos=yard.pos
        q.pos=yard.pos[0]+90,yard.pos[1]
        yard.schiff=fernreise.build(w,p,yard.site)
        self.assertIsNotNone(yard.schiff)
        self.w=w

    def test_eine_person_bricht_ab_kein_proviant_verloren(self):
        w=self.w
        p,q=w.people
        b=w.werft.schiff
        w.advance(4)
        self.assertIs(p.boat,b)
        self.assertFalse(q.aboard)
        self.assertTrue(w.command(q,"Ziel",q.pos))
        w.advance(5)
        self.assertEqual(w.werft.phase,"Vorbereitung")
        self.assertEqual(w.werft.proviant,2*fernreise.PROVIANT)
        self.assertIsNone(b.voyage)
        self.assertFalse(b.occupants)
        self.assertFalse(w.boarding(b))
        self.assertEqual((b.shore,b.pos),w.werft.site)

    def test_zwei_selbststaendige_reisende_besuchen_das_kap(self):
        w=self.w
        p,q=w.people
        yard=w.werft
        b=yard.schiff
        # Die erste Person muss auf die zweite warten. Niemand startet allein.
        w.advance(4)
        self.assertIsNone(b.voyage)
        self.assertEqual(yard.proviant,2*fernreise.PROVIANT)
        w.advance(500)
        self.assertEqual(set(b.occupants),{p,q})
        self.assertFalse(p.manual or q.manual)
        self.assertIsNotNone(b.voyage)
        self.assertFalse(b.voyage.returning)
        self.assertEqual(yard.proviant,0)
        self.assertEqual(w.chest.food,0)
        self.assertEqual({name for _,name,_,_ in yard.messages},{p.name,q.name})
        self.assertTrue(any("Fjordland" in text for _,_,_,text in yard.messages))
        self.assertTrue(all(msg in w.messages for msg in yard.messages))

        def warte_auf(phase,tage):
            bis=w.time+tage*DAY
            while w.time<bis and not w.over and yard.phase!=phase:
                w.advance(30)
            self.assertEqual(yard.phase,phase,(yard.hinweis,p.job,q.job))

        warte_auf("Am Ostkap",fernreise.TAGE)
        self.assertFalse(b.occupants)
        self.assertEqual((b.shore,b.pos),(fernreise.HAFEN,fernreise.ANKER))
        self.assertEqual(set(b.visitors),{p,q})
        warte_auf("Heimfahrt",3)
        self.assertTrue(b.voyage.returning)
        self.assertEqual(set(b.occupants),{p,q})
        warte_auf("Zurück",fernreise.TAGE)
        self.assertEqual((b.shore,b.pos),yard.site)
        self.assertIsNone(b.voyage)
        self.assertFalse(b.occupants)
        for person in (p,q):
            self.assertFalse(person.manual)
            self.assertEqual(person.needs.hearts,2)
            self.assertLess(math.dist(person.pos,yard.pos),150)


if __name__=="__main__":
    unittest.main()
