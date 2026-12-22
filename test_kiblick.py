"""KI-Ansicht im kleinsten Spielfenster, ohne Modell oder Netzverbindung."""
import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch


class BlickTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = patch.dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
        env.start()
        cls.addClassCleanup(env.stop)
        import kiblick
        import spiel
        cls.view = kiblick
        cls.spiel = spiel
        spiel.font.cache_clear()
        cls.addClassCleanup(spiel.pg.quit)
        cls.addClassCleanup(spiel.font.cache_clear)

    def test_plan_ergebnis_und_schalter_im_fenster(self):
        from fuenfergruppe import erweitern
        pg = self.spiel.pg
        game = self.spiel.Game((1050, 680), 338)
        erweitern(game.world)
        people = game.world.people
        people[2].manual = True
        people[3].needs.hearts = 0
        memory = {p: SimpleNamespace(plan="Holz", last="Noch offen", answers=1, done=0)
                  for p in people}
        memory[people[0]].plan = "Eine sehr lange Antwort\n" * 50
        memory[people[1]].last = "5 Holz in 52 s"
        ai = SimpleNamespace(online=True, busy="Finn", seconds=3.12,
                             founders=people, memory=memory)
        game.world.ki = ai
        r = pg.Rect(160, 41, 730, 598)
        content = pg.Rect(r.x + 22, r.y + 65, r.w - 44, r.h - 77)
        for enabled, label in ((True, "KI pausieren"), (False, "KI fortsetzen")):
            ai.enabled = enabled
            ai.status = "Läuft lokal" if enabled else "KI pausiert"
            game.buttons.clear()
            texts = []

            def draw(screen, text, *args):
                texts.append(text)
                bounds = self.spiel.write(screen, text, *args)
                self.assertTrue(content.contains(bounds), text)
                return bounds

            with patch.object(self.view, "write", draw), patch.object(game, "button", wraps=game.button) as button:
                self.view.popup(game, r)
            self.assertEqual(button.call_args.args[1], label)
            self.assertEqual(len(game.buttons), 1)
            rect, action = game.buttons[0]
            self.assertEqual(action, "KI wechseln")
            self.assertTrue(content.contains(rect))
            for expected in [ai.status, "5 Holz in 52 s", "Manuell", "Verstorben",
                             *(p.name for p in people)]:
                self.assertIn(expected, texts)
            self.assertEqual("Überlegt …" in texts, enabled)
            self.assertTrue(any(t.endswith("…") and t.startswith("Eine") for t in texts))
