"""Wohnplätze, Saatgut und die Maisküche vom Auftrag bis zum Vorrat."""
import math
import unittest

from regeln import DAY, NIGHT
from simulation import World
from werkstatt import House
from inventar16 import inventory


class FeldhausTests(unittest.TestCase):
    def setUp(self):
        self.w = World(seed=338)
        self.w.weather_until = math.inf
        self.p = self.w.people[0]
        for p in self.w.people:
            p.manual = True

    def inventar(self):
        return inventory(self.w,self.p)

    def auftrag(self, task):
        w,p = self.w,self.p
        self.assertTrue(w.command(p,task),task)
        p.goal = p.pos = p.waypoints[-1] if p.waypoints else p.goal
        p.waypoints.clear()
        w.move(p,0)
        self.assertGreater(p.work,0)
        w.advance(p.work)
        self.assertEqual(p.work,0)

    def test_weizen_zehnfache_saat_pro_feld(self):
        w,p = self.w,self.p
        p.bag.update(Weizensamen=100,Hacke=1)
        for _ in range(2):
            self.auftrag("Säen")
        self.assertEqual(self.inventar()["Weizensamen"],0)
        w.time = max(f.ripe for f in w.fields)
        w.settlement_tick()
        self.auftrag("Ernten")
        self.assertEqual(self.inventar()["Weizensamen"],500)
        self.auftrag("Ernten")
        bag = self.inventar()
        self.assertEqual((bag["Weizen"],bag["Weizensamen"]),(2,1000))
        self.assertFalse(w.command(p,"Ernten"))

    def test_mais_von_der_wiese_bis_zum_lager(self):
        w,p = self.w,self.p
        vorher = len(w.wild_corn)
        self.auftrag("Mais sammeln")
        self.assertEqual(len(w.wild_corn),vorher-1)
        self.assertEqual(self.inventar()["Mais"],2)
        self.assertEqual(w.settlement_plan(p),"Mais entkörnen")
        self.auftrag("Mais entkörnen")
        bag = self.inventar()
        self.assertEqual((bag["Maissamen"],bag["Mais"]),(20,1))
        self.assertFalse(w.command(p,"Mais säen"))
        p.bag.update(Hacke=1)
        self.assertEqual(w.settlement_plan(p),"Mais säen")
        self.auftrag("Mais säen")
        self.assertEqual(w.fields[0].crop,"Mais")
        self.assertEqual(self.inventar()["Maissamen"],0)
        self.assertFalse(w.command(p,"Ernten"))
        w.time = w.fields[0].ripe
        w.settlement_tick()
        self.auftrag("Ernten")
        self.assertEqual(self.inventar()["Mais"],5)
        self.assertEqual(len(w.wild_corn),vorher-1)
        w.fire_pos = p.pos
        w.fire = True
        w.chest_pos = (-126,83)
        p.bag["Eisen"] = 1
        self.assertFalse(w.command(p,"Kessel"))
        w.forge = (-174,93)
        self.auftrag("Kessel")
        self.assertFalse(w.command(p,"Mais kochen"))
        self.auftrag("Wasser holen")
        self.auftrag("Mais kochen")
        bag = self.inventar()
        self.assertEqual((bag["Mais"],bag["Wasser"],bag["Kessel"],w.chest.food),(4,0,1,2))

    def test_ofen_ersetzt_keine_feuerstelle(self):
        w,p = self.w,self.p
        w.fire_pos = (-205,82)
        w.chest_pos = (-126,83)
        w.fire = True
        p.bag.update(Stein=13, Kohle=1, Wasser=1, Kessel=1, Mais=1)
        self.auftrag("Ofen")
        self.assertFalse(w.command(p,"Mais kochen"))
        self.auftrag("Feuer")
        self.assertNotEqual(w.fire_pos,w.cookfire)
        w.fire = False
        self.assertFalse(w.command(p,"Mais kochen"))
        w.fire = True
        self.auftrag("Mais kochen")
        self.assertEqual(p.pos,w.cookfire)
        self.assertEqual(w.chest.food,2)
        self.assertEqual(self.inventar()["Stein"],0)
        self.assertTrue(w.oven)

    def test_wohnungen_bleiben_beim_besuch_erhalten(self):
        w = self.w
        a,b,c = w.people
        w.time = DAY - NIGHT
        w.houses = [House(p.pos,p.name,0) for p in (a,b)]
        w.settlement_tick()
        self.assertEqual([h.resident for h in w.homes],[a.name,b.name])
        self.assertFalse(w.command(c,"Wohnen"))
        self.assertIn("belegt",w.family_status())
        w.houses.append(House(c.pos,c.name,0))
        w.chest.food = 60
        w.meetings = {a:w.houses[0], b:w.houses[0]}
        for p in (a,b):
            p.urge = 1
            p.needs.drink("Bach")
            p.needs.eat(3)
            p.pos = a.pos
            self.assertTrue(w.command(p,"Wohnen"))
            w.move(p,0)
        self.assertEqual(len(w.people),3)
        self.assertIs(a.inside,b.inside)
        self.assertIsNot(w.home_for(a),w.home_for(b))
        w.houses.append(House((-211,212),a.name,0))
        w.family(w.houses[0])
        self.assertEqual(len(w.people),4)
        self.assertEqual([h.resident for h in w.homes],[p.name for p in w.people])

    def test_wohnung_wird_erst_nach_meldung_frei(self):
        w,p = self.w,self.p
        house = House(p.pos,p.name,0)
        w.houses.append(house)
        w.settlement_tick()
        p.needs.hearts = 0
        w.assign_homes()
        self.assertEqual(house.resident,p.name)
        w.reported_deaths.add(p.name)
        w.settlement_tick()
        self.assertEqual(house.resident,w.people[1].name)


if __name__ == "__main__":
    unittest.main()
