"""Reisen mit mehr als zwei Personen, Verpflegung und Übergabe des Steuers."""
import math
import unittest

from boote import Boat
from fernreise import ANKER, HAFEN, PROVIANT, SPEED, site
from regeln import DAY
from simulation import COLORS, Explorer, World


class GruppenreiseTests(unittest.TestCase):
    def setUp(self):
        w=self.w=World(338)
        shore,anchor=site(w)
        self.b=Boat(anchor,False,shore,"Mira",large=True)
        w.boats.append(self.b)
        w.weather_until=math.inf
        for p in w.people:
            p.pos=shore
            p.manual=True
            p.needs.eat(3)
            p.needs.drink("Bach")

    def besetzen(self,anzahl,automatisch=False):
        w,b=self.w,self.b
        for i in range(len(w.people),anzahl):
            p=Explorer("Gast"+str(i),*COLORS[i%3],b.shore)
            p.manual=True
            p.needs.eat(3)
            p.needs.drink("Bach")
            w.people.append(p)
        for p in w.people:
            if automatisch:
                p.manual=False
            else:
                self.assertTrue(w.command(p,"Einsteigen",b))

    def bis_zum_hafen(self):
        # Alle echten Wegpunkte abfahren, ohne 100-mal die Dorf-KI pro Sekunde zu simulieren.
        w,b=self.w,self.b
        for _ in b.voyage.route[1:]:
            driver=b.driver
            w.move(driver,math.dist(driver.pos,driver.goal)/SPEED+.01)
            self.assertTrue(all(q.pos==b.pos for q in b.occupants))
        self.assertFalse(b.occupants)

    def test_hundert_einschliesslich_steuer_platz_reservieren_und_freigeben(self):
        w,b=self.w,self.b
        self.assertEqual(b.capacity,100)
        self.assertEqual(Boat(b.pos,False,b.shore,b.owner).capacity,2)
        self.besetzen(100)
        extra=Explorer("Gast101",*COLORS[0],b.shore)
        extra.manual=True
        w.people.append(extra)
        self.assertEqual(len(w.boarding(b)),100)
        self.assertFalse(w.command(extra,"Einsteigen",b))
        w.advance(25)
        self.assertEqual(b.occupants,tuple(w.people[:100]))
        self.assertFalse(w.command(extra,"Einsteigen",b))
        self.assertTrue(w.command(w.people[37],"Aussteigen"))
        self.assertTrue(w.command(extra,"Einsteigen",b))
        w.advance(25)
        self.assertFalse(w.people[37].aboard)
        self.assertEqual(len(set(b.occupants)),100)
        self.assertIs(b.occupants[-1],extra)
        self.assertTrue(w.command(b.driver,"Aussteigen"))
        self.assertIs(b.driver,w.people[1])
        self.assertIs(b.passenger,w.people[2])
        self.assertEqual(len(b.occupants),99)

    def test_volle_besatzung_und_freier_essensvorrat_auf_beiden_fahrten(self):
        w,b=self.w,self.b
        self.besetzen(100)
        w.advance(25)
        b.cargo.food=1_000_000
        w.chest.food=30
        w.werft.proviant=162
        self.assertTrue(w.command(w.people[91],"Überfahrt"))
        self.assertEqual(b.voyage.food,100*PROVIANT)
        self.assertEqual(b.cargo.food,1_000_000-100*PROVIANT)
        self.assertEqual((w.chest.food,w.werft.proviant),(30,162))
        w.time=DAY-1
        w.advance(2)
        self.assertTrue(all(p.pos==b.pos and p.needs.eaten==3 and p.needs.water==1 for p in w.people))
        self.assertEqual(b.voyage.food,100*(PROVIANT-3))
        self.bis_zum_hafen()
        self.assertEqual((b.shore,b.pos),(HAFEN,ANKER))
        self.assertEqual(len(b.visitors),100)
        self.assertTrue(all(p.pos==HAFEN and not p.boat for p in w.people))
        self.assertEqual((b.cargo.food,b.voyage.food),(999700,0))
        self.assertTrue(w.command(w.people[65],"Überfahrt"))
        self.assertEqual(len(set(b.occupants)),100)
        self.assertIs(b.driver,w.people[65])
        self.assertEqual(b.voyage.food+b.cargo.food,999700)
        self.bis_zum_hafen()
        self.assertTrue(all(p.pos==b.shore and not p.boat for p in w.people))
        self.assertEqual(b.cargo.food,999700)
        self.assertFalse(b.voyage or b.visitors)

    def test_auto_nutzt_alle_hundert_plaetze_mit_genug_vorrat(self):
        w,b=self.w,self.b
        self.besetzen(100,automatisch=True)
        w.werft.phase="Vorbereitung"
        w.werft.next=0
        w.werft.site=(b.shore,b.pos)
        w.werft.schiff=b
        b.cargo.food=100*PROVIANT
        w.advance(150,stop_at_ship=True)
        self.assertEqual(w.werft.phase,"Auf See")
        self.assertEqual(set(b.occupants),set(w.people))
        self.assertEqual(set(w.werft.crew),set(w.people))
        self.assertFalse(any(q.manual for q in w.people))
        self.assertEqual(b.voyage.food,100*PROVIANT)

    def test_kein_abbuchen_vor_kompletter_besatzung_und_ausreichend_essen(self):
        w,b=self.w,self.b
        p,q,r=w.people
        r.pos=(b.shore[0]+90,b.shore[1])
        self.besetzen(3)
        w.chest.food=PROVIANT
        w.werft.proviant=PROVIANT
        b.cargo.food=PROVIANT
        w.advance(3)
        self.assertFalse(w.command(p,"Überfahrt"))
        self.assertEqual((b.cargo.food,w.chest.food,w.werft.proviant),(PROVIANT,)*3)
        w.advance(60)
        w.chest.food-=1
        self.assertFalse(w.command(p,"Überfahrt"))
        self.assertEqual((b.cargo.food,w.chest.food,w.werft.proviant),(PROVIANT,PROVIANT-1,PROVIANT))
        b.cargo.food+=2
        self.assertTrue(w.command(p,"Überfahrt"))
        self.assertEqual((b.cargo.food,w.chest.food,w.werft.proviant),(0,1,0))

    def test_steuerwechsel_auf_see_und_rueckfahrt_nur_mit_lebenden(self):
        w,b=self.w,self.b
        p,q,r=w.people
        self.besetzen(3)
        w.advance(25)
        w.chest.food=3*PROVIANT
        self.assertTrue(w.command(p,"Überfahrt"))
        w.advance(5)
        dest=p.goal
        w.death(p,"Test")
        self.assertEqual(b.occupants,(q,r))
        self.assertEqual((q.task,q.goal),("Fernfahrt",dest))
        self.assertIs(r.boat,b)
        self.bis_zum_hafen()
        q.pos=HAFEN[0]-25,0
        r.pos=HAFEN[0]-75,0
        self.assertTrue(w.command(q,"Überfahrt"))
        w.advance(2)
        self.assertIsNone(b.driver)
        w.advance(3)
        self.assertEqual(b.occupants,(q,r))
        self.assertTrue(b.voyage.returning)
        self.assertEqual(b.voyage.food,2*PROVIANT)
        self.assertFalse(p.aboard)


if __name__=="__main__":
    unittest.main()
