"""Vermisste werden nach der letzten Begegnung gesucht, auch bei unbekanntem Tod."""
import unittest
from test_boote import moor, pilot

import hoehle
from fundstuecke import REPORT_DELAY
from insel import CAVE
from natur import LANDING
from regeln import DAY, DAWN, NIGHT
from simulation import Explorer, World
from vermisst import MISSING_AFTER
from waldinsel import DOCK
from werkstatt import House


class VermisstTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.a,self.b,self.c=self.w.people
        self.c.manual=True
        for p in self.w.people:
            p.needs.eat(3)
            p.needs.drink("Bach")

    def treffen(self):
        self.a.pos=self.b.pos=self.c.pos=(-510,100)
        self.w.missing_tick()
        self.a.pos,self.b.pos=(-240,100),(-220,100)

    def drei_tage_spaeter(self):
        self.w.time+=3*DAY
        self.w.missing_tick()

    def test_drei_tage_dann_chat_und_getrennte_suchwege(self):
        w,a,b,c=self.w,self.a,self.b,self.c
        self.treffen()
        letzte_position=c.pos
        c.pos=(-680,160)
        w.time+=3*DAY-1
        w.missing_tick()
        self.assertFalse(w.searches or w.search_messages)
        # Die beiden stehen nach der nächsten Prüfung für die Suche bereit.
        a.wait=b.wait=35
        w.advance(40)
        self.assertEqual(MISSING_AFTER,3*DAY)
        self.assertEqual(set(w.searches),{c.name})
        spur=w.searches[c.name].trail
        self.assertEqual((spur.time,spur.pos),(DAWN,letzte_position))
        chat=list(reversed(w.search_messages))
        self.assertEqual({line[1] for line in chat[:2]},{a.name,b.name})
        self.assertIn(c.name,chat[0][3])
        self.assertIn("Westwiese",chat[1][3])
        self.assertTrue(all(line in w.messages for line in chat))
        self.assertEqual((a.task,b.task),("Suchen","Suchen"))
        self.assertEqual((a.target,b.target),(c.name,c.name))
        self.assertIn(letzte_position,(a.goal,b.goal))
        self.assertNotEqual(a.goal,b.goal)
        self.assertNotIn(c.pos,(a.goal,b.goal))
        w.advance(30)
        self.assertEqual(chat,list(reversed(w.search_messages)))

    def test_juengster_kontakt_verschiebt_die_suche_fuer_alle(self):
        w,a,b,c=self.w,self.a,self.b,self.c
        self.treffen()
        w.time+=DAY
        b.pos=c.pos=(-55,-551)
        w.missing_tick()
        b.pos=a.pos
        c.pos=(-680,160)
        w.time+=2*DAY
        w.missing_tick()
        self.assertFalse(w.searches)
        w.time+=DAY
        w.missing_tick()
        self.assertEqual(w.searches[c.name].trail,b.mind.sightings[c.name])
        self.assertIn("Hügel",w.searches[c.name].trail.place)

    def test_lebend_gefunden_beendet_beide_suchwege(self):
        w,a,b,c=self.w,self.a,self.b,self.c
        self.treffen()
        self.drei_tage_spaeter()
        w.advance(10)
        self.assertEqual((a.task,b.task),("Suchen","Suchen"))
        w.advance(105)
        self.assertFalse(w.searches)
        self.assertTrue(all(p.task!="Suchen" for p in (a,b)))
        self.assertIn("gefunden",w.search_messages[0][3])
        self.assertIn(c.name,w.search_messages[0][3])
        self.assertIn(c.name,a.mind.sightings)
        w.advance(20)
        self.assertEqual(sum("gefunden" in msg[3] for msg in w.search_messages),1)

    def test_unbekannter_tod_erst_suchen_dann_fund_weitererzaehlen(self):
        w,a,b,c=self.w,self.a,self.b,self.c
        self.treffen()
        w.death(c,"Test")
        self.drei_tage_spaeter()
        self.assertIn(c.name,w.searches)
        self.assertFalse(any("tot" in msg[3] for msg in w.search_messages))
        for _ in range(160):
            w.advance(1)
            if a.mind.knows_death(c.name):
                break
        self.assertTrue(a.mind.knows_death(c.name))
        w.advance(REPORT_DELAY-1)
        self.assertIn(c.name,w.searches)
        self.assertFalse(b.mind.knows_death(c.name))
        w.advance(1)
        self.assertTrue(b.mind.knows_death(c.name))
        self.assertNotIn(c.name,w.searches)
        self.assertIn("tot",w.search_messages[0][3])
        self.assertNotEqual(b.task,"Suchen")
        a.pos=b.pos
        # Auch eine neu hinzugekommene Person darf den Fall nicht neu eröffnen.
        w.people.append(Explorer("Nika",a.sprite,a.color,a.pos,born=w.time))
        self.drei_tage_spaeter()
        self.assertNotIn(c.name,w.searches)

    def test_ohne_spur_erneut_an_anderen_orten_suchen(self):
        w,a,b,c=self.w,self.a,self.b,self.c
        b.pos=a.pos
        self.drei_tage_spaeter()
        self.assertIsNone(w.searches[c.name].trail)
        self.assertTrue(w.search_trip(a) and w.search_trip(b))
        erste_ziele={a.goal,b.goal}
        a.go("Wartet")
        b.go("Wartet")
        w.time+=DAY
        w.missing_tick()
        self.assertTrue(w.search_trip(a) and w.search_trip(b))
        self.assertFalse(erste_ziele & {a.goal,b.goal})
        self.assertEqual(sum("gesehen?" in msg[3] for msg in w.search_messages),1)

    def test_mehrere_faelle_kommen_abwechselnd_dran(self):
        w,a,b,c=self.w,self.a,self.b,self.c
        c.manual=False
        self.drei_tage_spaeter()
        self.assertGreaterEqual(len(w.searches),2)
        faelle=set(w.searches)
        gesucht=set()
        for _ in range(3):
            for p in w.people:
                if w.search_trip(p):
                    gesucht.add(p.target)
                    p.go("Wartet")
            w.time+=DAY
            w.missing_tick()
        self.assertTrue(faelle<=gesucht)

    def test_versorgung_und_manueller_auftrag_haben_vorrang(self):
        w,a,b,c=self.w,self.a,self.b,self.c
        self.treffen()
        b.manual=True
        self.drei_tage_spaeter()
        self.assertEqual(set(w.searches[c.name].assigned),{a.name})
        a.cargo="Schaf"
        self.assertFalse(w.search_trip(a))
        a.cargo=""
        a.needs.water=0
        self.assertFalse(w.search_trip(a))
        a.needs.drink("Bach")
        w.time=4*DAY-NIGHT+1
        self.assertFalse(w.search_trip(a))
        w.time=4*DAY+DAWN
        self.assertTrue(w.search_trip(a))
        self.assertTrue(w.command(a,"Ziel",(-270,100)))
        c.pos=b.pos
        w.missing_tick()
        self.assertNotIn(c.name,w.searches)
        self.assertEqual((a.task,a.goal),("Ziel",(-270,100)))

    def test_sichtkontakt_respektiert_haus_insel_ebene_und_dunkelheit(self):
        w,a,b=self.w,self.a,self.b
        a.pos=b.pos
        a.inside=House(a.pos,a.name,0)
        w.record_sightings([a,b])
        self.assertNotIn(b.name,a.mind.sightings)
        a.inside=None
        a.forest=True
        w.record_sightings([a,b])
        self.assertNotIn(b.name,a.mind.sightings)
        a.forest=False
        a.cave=b.cave=True
        a.pos=b.pos=hoehle.ENTRY
        b.depth=1
        w.record_sightings([a,b])
        self.assertNotIn(b.name,a.mind.sightings)
        b.depth=0
        a.pos=b.pos=(0,-160)
        w.record_sightings([a,b])
        self.assertNotIn(b.name,a.mind.sightings)
        # Beleuchtet und nah, aber ohne direkte Sicht um eine Ecke.
        a.pos,b.pos=(-50,115),(-47,111)
        self.assertGreater(len(w.mine.floors[0].route(a.pos,b.pos)),1)
        w.record_sightings([a,b])
        self.assertNotIn(b.name,a.mind.sightings)
        a.pos=b.pos=hoehle.ENTRY
        w.record_sightings([a,b])
        self.assertTrue(a.mind.sightings[b.name].cave)
        self.assertTrue(b.mind.sightings[a.name].cave)

    def test_suche_im_haus_nach_letzter_sichtung_dort(self):
        w,a,b,c=self.w,self.a,self.b,self.c
        house=House((-510,100),c.name,0,False,{a.name,c.name})
        w.houses.append(house)
        a.pos=c.pos=house.pos
        a.inside=c.inside=house
        w.missing_tick()
        w.leave(a)
        house.opened=False
        a.pos=b.pos=(-240,100)
        self.drei_tage_spaeter()
        w.advance(12)
        self.assertIn(c.name,w.searches)
        self.assertIsNone(a.inside)
        w.advance(4)
        self.assertIs(a.inside,house)
        self.assertIn(a.name,house.inside)
        self.assertNotIn(c.name,w.searches)
        self.assertIn("im Haus",w.search_messages[0][3])

    def test_suche_in_der_mine(self):
        w,a,b,c=self.w,self.a,self.b,self.c
        a.cave=c.cave=True
        a.pos=c.pos=hoehle.ENTRY
        w.missing_tick()
        a.cave=False
        a.pos=b.pos=CAVE
        self.drei_tage_spaeter()
        self.assertTrue(w.searches[c.name].trail.cave)
        w.advance(10)
        self.assertTrue(a.cave)
        self.assertNotIn(c.name,w.searches)
        self.assertIn("Mine",w.search_messages[0][3])

    def test_suche_mit_boot_bis_zur_waldinsel(self):
        w,a,b,c=self.w,self.a,self.b,self.c
        a.forest=c.forest=True
        a.pos=c.pos=DOCK
        w.missing_tick()
        a.forest=False
        a.pos=b.pos=LANDING
        moor(w,a)
        self.drei_tage_spaeter()
        self.assertTrue(w.searches[c.name].trail.forest)
        for _ in range(250):
            w.advance(1)
            if c.name not in w.searches:
                break
        self.assertTrue(a.forest)
        self.assertNotIn(c.name,w.searches)
        self.assertIn("Waldinsel",w.search_messages[0][3])
        self.assertIn("gefunden",w.search_messages[0][3])
