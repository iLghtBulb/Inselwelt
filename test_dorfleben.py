"""Nachwuchs und Bevölkerung auch nach vielen Jahren und Todesmeldungen."""
import unittest
from regeln import DAY, NIGHT
from simulation import World, Explorer, COLORS
from werkstatt import House


class FamilyTests(unittest.TestCase):
    def setUp(self):
        w=self.w=World(338)
        w.time=(1461+144)*DAY+DAY-NIGHT
        w.weather_until=w.time+DAY
        w.people=[Explorer("Alt"+str(i),*COLORS[0],(0,0)) for i in range(31)]
        for p in w.people:
            p.needs.hearts=0
            w.reported_deaths.add(p.name)
        a=self.a=Explorer("Sami3",*COLORS[1],(-208,82))
        b=self.b=Explorer("Levi2",*COLORS[2],(-255,150))
        w.people.extend((a,b))
        w.houses=[House((-195+i*45,150),"Alt"+str(i),10*DAY) for i in range(6)]
        w.chest_pos=(-230,72)
        w.chest.food=154
        w.fire_pos=(-200,90)
        w.fire=True
        for p in (a,b):
            p.urge=1
            p.needs.eat(3)
            p.needs.drink("Bach")
            p.bag.update(Axt=2)

    def test_zwei_von_33_im_fuenften_jahr(self):
        w,a,b=self.w,self.a,self.b
        self.assertEqual(w.date[:2],(5,145))
        self.assertEqual(w.mouths_for(a),2)
        self.assertEqual(w.stock_days(b),154/6)
        self.assertFalse(a.mind.deaths)
        w.advance(2)
        self.assertEqual(a.task,"Wohnen")
        self.assertIs(a.target,b.target)
        w.advance(NIGHT-3)
        self.assertEqual(len(w.people),34)
        baby=w.people[-1]
        self.assertEqual(baby.parents,(a.name,b.name))
        self.assertIs(a.inside,b.inside)
        self.assertIs(baby.inside,a.inside)
        self.assertEqual(w.mouths_for(baby),3)
        self.assertTrue(any("Kind" in m[3] for m in w.messages))

    def test_weder_unbekannte_tote_noch_barbaren_abziehen(self):
        w=self.w
        w.reported_deaths.remove("Alt1")
        w.reported_deaths.add("Barbar")
        self.assertEqual(w.mouths_for(self.b),3)

    def test_kein_ausweichen_auf_nahe_verwandte(self):
        self.a.parents=("Nika","Jona")
        for parents in (("Nika","Tara"),("Sami3","Finn")):
            self.b.parents=parents
            self.assertIn("verwandt",self.w.family_status())
            self.w.advance(120)
            self.assertFalse(self.w.meetings)
            self.assertEqual(len(self.w.people),33)

    def test_kein_eingriff_in_manuellen_auftrag(self):
        w,a=self.w,self.a
        self.assertTrue(w.command(a,"Ziel",(-310,120)))
        w.advance(10)
        self.assertTrue(a.manual)
        self.assertEqual(a.task,"Ziel")
        self.assertNotIn(a,w.meetings)

    def test_schiffbruch_eroeffnet_wieder_eine_familiengruendung(self):
        from test_schiffbruch import shipwreck
        w=self.w
        self.a.parents=self.b.parents=("Jona","Nika")
        w.time-=450
        w.missing_tick()
        self.assertIn("verwandt",w.family_status())
        shipwreck(w)
        newcomer=w.drifter
        w.advance(10*DAY)
        self.assertIn(newcomer,w.people)
        baby=w.people[-1]
        self.assertIn(newcomer.name,baby.parents)
        self.assertTrue({self.a.name,self.b.name}.intersection(baby.parents))
        self.assertGreaterEqual(baby.born-newcomer.arrived,7*DAY)

    def test_erst_genug_vorrat_und_freies_haus(self):
        w,a,b=self.w,self.a,self.b
        w.chest.food=17
        for h in w.houses[:-1]:
            h.last_birth=int(w.time//DAY)
        a.wait=b.wait=1000
        w.advance(30)
        self.assertFalse(w.meetings)
        w.chest.food=18
        w.advance(210)
        self.assertIs(a.inside,w.houses[-1])
        self.assertEqual(len(w.people),34)

    def test_erneut_pruefen_wenn_essen_nachts_ankommt(self):
        w=self.w
        house=w.houses[0]
        for p in (self.a,self.b):
            p.inside=house
            p.pos=house.pos
            p.manual=True
            house.inside.add(p.name)
        w.chest.food=17
        w.advance(50)
        self.assertEqual(len(w.people),33)
        w.chest.food=18
        w.advance(30)
        self.assertEqual(len(w.people),34)
