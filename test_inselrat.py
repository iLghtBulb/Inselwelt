"""Entscheidungen, echte Vorbereitung und gemeinsame Fahrt im Inselrat."""
import unittest
from test_boote import moor, pilot

from charakter import personality_for
from inselrat import armed
from natur import LANDING, global_pos
from regeln import DAY
from simulation import World


class InselratTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.mira,self.finn,self.lio=self.w.people

    def discover(self,food=40):
        self.w.chest.food=food
        for p in self.w.people:
            p.wait=250
            p.bag["Speer"]=1
            p.needs.eat(3)
            p.needs.drink("Bach")
        self.w.report_camp(self.lio)
        self.w.advance(120)

    def test_persoenlichkeiten_und_einfluss_der_gruppe(self):
        self.assertEqual([p.personality.title for p in self.w.people],
                         ["Friedlich","Vorsichtig","Neugierig"])
        kind=personality_for("Nika",("Mira","Finn"))
        self.assertEqual(kind,personality_for("Nika",("Mira","Finn")))
        self.assertNotEqual(kind,personality_for("Sami",("Mira","Finn")))
        situation=dict(food_days=3,healthy=True,equipped=True,attacked=False,danger=False)
        self.assertFalse(self.finn.personality.vote(volunteers=0,**situation)[0])
        self.assertTrue(self.finn.personality.vote(volunteers=1,**situation)[0])
        self.assertFalse(self.mira.personality.vote(volunteers=2,**situation)[0])

    def test_keine_debatte_vor_entdeckung(self):
        self.w.advance(DAY)
        self.assertFalse(self.w.council_messages)
        self.assertEqual(self.w.council.stage,"unbekannt")

    def test_kein_zwang_bei_mangel_und_keine_endlose_wiederholung(self):
        self.discover(food=0)
        c=self.w.council
        self.assertEqual(c.stage,"abwarten")
        self.assertFalse(any(c.votes.values()))
        self.assertFalse(c.crew)
        self.w.time=c.next_meeting
        self.w.council_tick()
        self.assertEqual(c.stage,"abwarten")
        self.w.time=c.next_meeting
        self.w.chest.food=40
        self.w.council_tick()
        self.assertEqual(c.stage,"Beratung")

    def test_kein_einsatz_fuer_kinder_oder_manuelle_figuren(self):
        for field,value in (("born",self.w.time),("manual",True)):
            with self.subTest(field=field):
                w=World(338)
                mira,finn,lio=w.people
                setattr(mira,field,value)
                w.chest.food=40
                w.report_camp(lio)
                w.advance(120)
                self.assertEqual(set(w.council.votes),{finn,lio})
                self.assertNotIn(mira,w.council.crew)

    def test_vorbereitung_und_gemeinsamer_start(self):
        self.discover()
        c=self.w.council
        self.assertEqual(c.votes,{self.lio:True,self.mira:False,self.finn:True})
        self.assertEqual(c.stage,"Vorbereitung")
        a,b=c.crew
        for p in c.crew:
            p.pos=LANDING
            p.go("Am Steg",task="Warten")
            p.wait=60
        boat=moor(self.w,a)
        b.bag["Speer"]=0
        self.w.advance(2)
        self.assertFalse(a.aboard)
        b.bag["Speer"]=1
        b.needs.water=0
        self.w.advance(2)
        self.assertFalse(a.aboard)
        b.needs.drink("Bach")
        self.w.change_weather("Gewitter")
        self.w.advance(2)
        self.assertFalse(a.aboard)
        self.w.change_weather("Sonnig")
        self.w.advance(1)
        self.assertEqual(c.stage,"Überfahrt")
        self.assertTrue(all(p.task=="Einsteigen" and armed(p) for p in c.crew))
        self.w.advance(10)
        x1,y1=global_pos(a.pos,a.forest)
        x2,y2=global_pos(b.pos,b.forest)
        self.assertEqual((x1,y1),(x2,y2))
        self.assertEqual(set(boat.occupants),{a,b})
        self.assertEqual(self.w.boats,[boat])
        for _ in range(155):
            self.w.advance(1)
            if c.stage=="Angriff":
                break
        self.assertTrue(a.forest and b.forest)
        self.assertIs(a.target,b.target)
        self.assertIs(a.target,c.opponent)
        self.assertEqual(c.stage,"Angriff")

    def test_gemeinsamer_neubau_kostet_nur_einmal_holz(self):
        w=self.w
        self.finn.bag["Holz"]=31
        self.lio.bag["Holz"]=30
        self.discover()
        self.mira.manual=True
        w.change_weather("Sonnig")
        for i,p in enumerate(w.council.crew):
            p.pos=(880,30+i*10)
            p.wait=0
        w.advance(1)
        self.assertEqual(self.finn.task,"Boot")
        shore,anchor=self.finn.target[1]
        self.assertNotEqual(shore,LANDING)
        for _ in range(250):
            w.advance(1)
            if self.finn.aboard and self.lio.aboard:
                break
        self.assertEqual(len(w.boats),1)
        boat=w.boats[0]
        self.assertEqual(boat.owner,self.finn.name)
        self.assertEqual(boat.home,anchor)
        self.assertEqual(set(boat.occupants),{self.finn,self.lio})
        self.assertEqual((self.finn.bag["Holz"],self.lio.bag["Holz"]),(1,30))

    def test_manueller_auftrag_stoppt_einsatz(self):
        self.discover()
        self.assertTrue(self.w.command(self.finn,"Ziel",(60,-180)))
        ziel=self.finn.goal
        self.w.advance(1)
        self.assertFalse(self.w.council.crew)
        self.assertTrue(self.finn.manual)
        self.assertEqual(self.finn.goal,ziel)

    def test_aus_eigener_kraft_vom_start_bis_zur_rueckkehr(self):
        w=self.w
        self.assertFalse(w.boats)
        # Gemeinschaftlicher Bootsbau, Wetter und Ausrüstung verschieben die
        # erste Überfahrt. Den tatsächlichen Abschluss der Rückkehr prüfen.
        for _ in range(60*4):
            w.advance(DAY/4)
            if w.council.stage=="abwarten" and any("wieder zu Hause" in m[-1] for m in w.council_messages):
                break
        self.assertEqual(len(w.boats),1)
        self.assertIs(w.boat_for(self.finn),w.boats[0])
        self.assertIs(w.boat_for(self.lio),w.boats[0])
        self.assertEqual(sum(g.hp<=0 for g in w.guards),1)
        self.assertTrue(any(body.name=="Barbar" and not body.stocked for body in w.bodies+w.graves))
        self.assertTrue(all(p.needs.alive and not p.forest for p in (self.finn,self.lio)))
        self.assertEqual(w.council.stage,"abwarten")
        messages=[line for _,_,_,line in reversed(w.council_messages)]
        self.assertFalse(any("besiegt" in line or "gestorben" in line for line in messages))
        # Bei Gewitter kann der Rat den Plan ablehnen und Tage später erneut
        # abstimmen. Innerhalb einer Beratung darf sich keine Zeile wiederholen.
        meetings=[]
        for when,_,_,line in reversed(w.council_messages):
            if not meetings or when-meetings[-1][0]>3*DAY:
                meetings.append((when,set()))
            self.assertNotIn(line,meetings[-1][1])
            meetings[-1][1].add(line)
        for text in ("Barbaren","2 dafür","zwei Plätze","Wache","wieder zu Hause"):
            self.assertTrue(any(text in line for line in messages),text)
        self.assertTrue(all(msg in w.messages for msg in w.council_messages))


if __name__=="__main__":
    unittest.main()
