"""Erz bleibt nach dem Freilegen in der richtigen Mine, bis es Stück für Stück abgebaut wird."""
import unittest

import hoehle
from simulation import World


class ErzadernTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.p,self.q,_=self.w.people
        for person in self.w.people:
            person.manual=True
            person.cave=True
            person.pos=hoehle.ENTRY
            person.bag["Spitzhacke"]=1

    def beginne(self,p,auftrag,point=None):
        self.assertTrue(self.w.command(p,auftrag,point))
        for _ in range(60):
            self.w.advance(1)
            if p.work:
                return
        self.fail("Kein Arbeitsbeginn für "+auftrag)

    def test_alle_erzarten_erst_nach_abbau_im_gepaeck(self):
        w,p=self.w,self.p
        for tiefe,(art,menge,zeit) in enumerate((("Kohle",3,120),("Eisen",2,180),("Gold",1,300))):
            with self.subTest(ebene=tiefe+1,art=art):
                if tiefe:
                    w.mine.sink(tiefe-1,hoehle.ENTRY)
                p.depth=tiefe
                p.pos=hoehle.ENTRY
                ebene=w.mine.floors[tiefe]
                block,_=ebene.wall(p.pos)
                # Auch für den seltenen Goldfund eine reproduzierbare Testwand.
                ebene._ertrag[block]=(art,menge)
                self.beginne(p,"Wand")
                self.assertEqual(p.work,60)
                self.assertNotIn(block,ebene.veins)
                w.advance(60)
                ader=ebene.veins[block]
                self.assertIn(ader,w.exposed(tiefe))
                self.assertEqual((ader.kind,ader.remaining,p.bag[art]),(art,menge,0))
                self.assertTrue(ader.vein)
                self.beginne(p,art,ader.pos)
                self.assertEqual(p.work,zeit)
                w.advance(zeit-.25)
                self.assertEqual((p.bag[art],ader.remaining),(0,menge))
                w.advance(.25)
                self.assertEqual((p.bag[art],ader.remaining),(1,menge-1))
                self.assertEqual(ader.depleted,menge==1)
                self.assertIsNone(ebene.dig(block))
        self.assertFalse(p.bag["Spitzhacke"])  # drei Wände und drei einzelne Stücke

    def test_abbruch_reservierung_und_anderer_bergarbeiter(self):
        w,p,q=self.w,self.p,self.q
        self.beginne(p,"Wand")
        block=p.target
        w.advance(p.work)
        ader=w.mine.floors[0].veins[block]
        self.beginne(p,"Fund",ader.pos)
        w.advance(118)
        self.assertTrue(w.command(p,"Fund",ader.pos))
        self.assertEqual(p.work,2)
        self.assertFalse(w.command(q,"Fund",ader.pos))
        self.assertTrue(w.command(p,"Ziel",hoehle.ENTRY))
        self.assertEqual((p.wear["Spitzhacke"],p.bag["Kohle"],ader.remaining),(1,0,3))
        q.bag["Eisenspitzhacke"]=1
        for rest in (2,1,0):
            self.beginne(q,"Kohle",ader.pos)
            self.assertEqual(q.work,60)
            w.advance(60)
            self.assertEqual((q.bag["Kohle"],ader.remaining),(3-rest,rest))
            self.assertEqual(ader in w.exposed(0),bool(rest))
        self.assertTrue(ader.depleted)
        self.assertFalse(w.command(p,"Fund",ader.pos))
        self.assertEqual(q.wear["Eisenspitzhacke"],3)

    def test_schacht_ueberlappt_aber_erneuert_keine_ader(self):
        w,p=self.w,self.p
        ebene=w.mine.floors[1]
        ebene._ertrag[(0,136)]=("Gold",1)
        w.mine.sink(0,hoehle.ENTRY)
        p.depth=1
        p.bag["Eisenspitzhacke"]=1
        ader=ebene.veins[(0,136)]
        self.beginne(p,"Gold",ader.pos)
        self.assertEqual(p.work,150)
        w.advance(150)
        self.assertEqual(p.bag["Gold"],1)
        self.assertTrue(ader.depleted)
        self.assertIsNotNone(w.mine.sink(0,(0,124)))
        self.assertIs(ebene.veins[(0,136)],ader)
        self.assertNotIn(ader,w.exposed(1))

    def test_automatik_nutzt_ader_schrittweise(self):
        w,p=self.w,self.p
        w.mine.sink(0,hoehle.ENTRY)
        p.depth=1
        p.needs.drink("Bach")
        p.needs.eat(3)
        p.mine_goal="Erkunden"
        p.mine_steps=4
        ebene=w.mine.floors[1]
        block,_=ebene.wall(p.pos)
        ebene._ertrag[block]=("Gold",1)
        self.beginne(p,"Wand")
        p.manual=False
        w.advance(p.work)
        ader=ebene.veins[block]
        self.assertEqual(p.bag["Gold"],0)
        w.advance(20)
        self.assertIs(p.target,ader)
        self.assertEqual(p.task,"Fund")
        self.assertGreater(p.work,275)
        w.advance(p.work)
        self.assertEqual(p.bag["Gold"],1)
        self.assertNotIn(ader,w.exposed(1))


if __name__=="__main__":
    unittest.main()
