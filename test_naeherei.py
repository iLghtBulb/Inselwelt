"""Schur, Garn und Arbeit an der gemeinsam genutzten Nähmaschine."""
import unittest

import wege
from inventar16 import carried, drop, limit, pickup, slots
from simulation import Animal, World


class SchneidereiTests(unittest.TestCase):
    def setUp(self):
        self.w = World(338)
        self.p,self.q,_ = self.w.people
        for person in self.w.people:
            person.manual=True

    def maschine(self):
        w,p=self.w,self.p
        p.bag["Werkholz"]=4
        limit(w,p)
        self.assertTrue(w.command(p,"Nähmaschine"))
        w.move(p,0)
        self.assertEqual(p.work,60)
        w.move(p,60)
        self.assertEqual(w.werft.maschine,p.pos)
        self.assertEqual(p.bag["Werkholz"],0)

    def test_schur_und_fadenbuendel(self):
        w,p=self.w,self.p
        self.maschine()
        self.assertFalse(w.command(p,"Wolle"))
        p.bag["Schere"]=1
        self.assertTrue(w.command(p,"Wolle"))
        animal=p.target
        p.pos=animal.position(w.time)
        p.waypoints.clear()
        w.move(p,0)
        w.move(p,10)
        self.assertEqual(p.bag["Wolle"],1)
        self.assertEqual(p.wear["Schere"],1)
        self.assertTrue(w.command(p,"Faden"))
        w.move(p,0)
        self.assertEqual(p.work,240)
        w.move(p,239)
        self.assertEqual(p.bag["Faden"],0)
        w.move(p,1)
        self.assertEqual(p.bag["Wolle"],0)
        self.assertEqual(carried(p)["Faden"],1000)
        self.assertEqual(slots(p),1)
        self.assertTrue(drop(w,p,"Faden",1000))
        self.assertTrue(pickup(w,p,w.unowned[0]))
        self.assertEqual(carried(p)["Faden"],1000)
        self.assertTrue(w.command(p,"Stoff"))
        for _ in range(500):
            w.move(p,1)
            if p.work:
                break
        self.assertEqual(p.pos,w.werft.maschine)
        self.assertEqual(p.work,180)
        w.move(p,180)
        self.assertEqual(carried(p)["Stoff"],1)
        self.assertEqual(p.bag["Faden"],0)

    def test_kein_garn_durch_jagd(self):
        w,p=self.w,self.p
        p.bag["Eisenschwert"]=1
        self.assertTrue(w.command(p,"Schaf"))
        animal=p.target
        p.pos=animal.position(w.time)
        p.waypoints.clear()
        w.move(p,0)
        w.move(p,5)
        self.assertFalse(animal.alive)
        self.assertEqual(p.bag["Wolle"]+w.werft.wolle,0)

    def test_nachwachsende_wolle_reicht_fuer_ein_schiff(self):
        w,p=self.w,self.p
        self.maschine()
        schaf=Animal("Schaf",p.pos,0)
        w.animals=[schaf]
        scheren=0
        for i in range(400):
            if not p.bag["Schere"]:
                scheren+=1
                p.bag["Schere"]=1
                limit(w,p,"Schere")
            for task,seconds in (("Wolle",10),("Faden",240),("Stoff",180)):
                self.assertTrue(w.command(p,task))
                w.move(p,0)
                self.assertEqual(p.work,seconds)
                w.time+=seconds
                w.move(p,seconds)
            self.assertEqual(p.bag["Stoff"],i+1)
            self.assertEqual(p.bag["Faden"]+p.bag["Wolle"],0)
            # Nur die Arbeit simulieren, die Zeit bis kurz vor der nächsten Schur überspringen.
            w.time=schaf.wool_at-1
            self.assertFalse(w.command(p,"Wolle"))
            w.time+=1
        self.assertTrue(schaf.alive)
        self.assertEqual(scheren,14)

    def test_nur_eine_maschine_auf_freiem_baugrund(self):
        w,p,q=self.w,self.p,self.q
        p.bag["Werkholz"]=3
        self.assertFalse(w.command(p,"Nähmaschine"))
        self.maschine()
        x,y=p.pos
        self.assertFalse(wege.free_position(w,(x,y-8)))
        self.assertTrue(wege.free_position(w,(x,y)))
        self.assertFalse(wege.buildable(w,p.pos,"Haus"))
        q.bag["Werkholz"]=4
        self.assertFalse(w.command(q,"Nähmaschine"))
        self.assertEqual(q.bag["Werkholz"],4)
        self.assertTrue(wege.buildable(w,q.pos,"Haus"))
        w.werft.site=(q.pos,(0,0))
        self.assertFalse(wege.buildable(w,q.pos,"Haus"))

    def test_einzeln_und_erst_nach_drei_minuten(self):
        w,p,q=self.w,self.p,self.q
        q.bag["Faden"]=1000
        self.assertFalse(w.command(q,"Stoff"))
        self.maschine()
        p.bag["Faden"]=999
        self.assertFalse(w.command(p,"Stoff"))
        p.bag["Faden"]+=1
        self.assertTrue(w.command(p,"Stoff"))
        w.move(p,0)
        self.assertEqual(p.work,180)
        self.assertFalse(w.command(q,"Stoff"))
        w.move(p,179)
        self.assertFalse(w.command(p,"Stoff"))
        self.assertEqual(p.work,1)
        self.assertEqual(p.bag["Stoff"],0)
        self.assertEqual(p.bag["Faden"],1000)
        w.move(p,1)
        self.assertEqual(p.bag["Faden"],0)
        self.assertEqual(carried(p)["Stoff"],1)
        self.assertEqual(w.werft.stoff,0)
        self.assertTrue(w.command(q,"Stoff"))
        self.assertEqual((q.waypoints or [q.goal])[-1],w.werft.maschine)

    def test_werft_baut_und_naeht_mit_gemeinsamem_vorrat(self):
        w,p=self.w,self.p
        yard=w.werft
        w.chest_pos=p.pos
        yard.werkholz=4
        self.assertTrue(w.command(p,"Nähmaschine",auto=True))
        for _ in range(300):
            w.move(p,1)
            if yard.maschine is not None:
                break
        self.assertEqual(yard.maschine,p.pos)
        self.assertNotEqual(yard.maschine,w.chest_pos)
        self.assertEqual(yard.werkholz,0)
        yard.faden=400_000-1
        for _ in range(399):
            self.assertTrue(w.command(p,"Stoff",auto=True))
            w.move(p,0)
            self.assertEqual(p.work,180)
            w.move(p,180)
        self.assertFalse(w.command(p,"Stoff",auto=True))
        self.assertEqual((yard.stoff,yard.faden),(399,999))
        yard.faden+=1
        self.assertTrue(w.command(p,"Stoff",auto=True))
        w.move(p,0)
        w.move(p,180)
        self.assertEqual((yard.stoff,yard.faden),(400,0))
        self.assertEqual(p.bag["Stoff"],0)

    def test_handauftrag_mischt_vorraete_ohne_verlust(self):
        w,p=self.w,self.p
        p.bag["Werkholz"]=1
        w.werft.werkholz=4
        self.assertTrue(w.command(p,"Nähmaschine"))
        w.move(p,0)
        w.move(p,60)
        self.assertEqual((p.bag["Werkholz"],w.werft.werkholz),(0,1))
        p.bag["Faden"]=800
        w.werft.faden=200
        self.assertTrue(w.command(p,"Stoff"))
        w.move(p,0)
        w.werft.faden-=1
        w.move(p,180)
        self.assertEqual((p.bag["Faden"],w.werft.faden,p.bag["Stoff"]),(800,199,0))
        w.werft.faden+=2
        self.assertTrue(w.command(p,"Stoff"))
        w.move(p,0)
        w.move(p,180)
        self.assertEqual((p.bag["Faden"],w.werft.faden,p.bag["Stoff"]),(0,1,1))


if __name__=="__main__":
    unittest.main()
