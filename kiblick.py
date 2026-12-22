"""Pläne und persönliche Erfahrungen der fünf KI-Bewohner in der laufenden Runde."""
import pygame as pg

from karte import font, grave_sprite, icon, write


CARD = "#1a3842"
TEXT, PALE, MINT, GOLD = "#f2fbf6", "#aac7ca", "#69e5bd", "#ffcd76"


def _line(screen, text, x, y, width, color, size=14, bold=False):
    """Freie Modelltexte dürfen auch bei langen Wörtern nicht aus der Karte ragen."""
    text = " ".join(text.replace("\0", " ").split())
    face = font(size, bold)
    if face.size(text)[0] > width:
        lo, hi = 0, len(text)
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if face.size(text[:mid] + "…")[0] <= width:
                lo = mid
            else:
                hi = mid
        text = text[:lo].rstrip() + "…"
    write(screen, text, (x, y), size, color, bold)


def popup(game, r):
    s, ai = game.screen, game.world.ki
    x, y, right = r.left + 22, r.top + 65, r.right - 22
    active = ai.enabled and ai.online
    color = MINT if active else GOLD
    pg.draw.circle(s, color, (x + 13, y + 13), 5)
    _line(s, ai.status, x + 28, y + 13, r.width - 222, color, 16, True)
    if not ai.enabled:
        hint = "Die Bewohner arbeiten weiter. Neue Beschlüsse warten auf die KI."
    elif getattr(ai,"rat",None) and ai.rat.aktuell:
        hint = ai.rat.status
    elif getattr(ai,"fast",False):
        hint = "Bis 10× plant jede KI auch eigene Arbeiten. Bei Beratungen gilt vorübergehend 1×."
    elif ai.seconds > 0:
        duration = f"{ai.seconds:.1f}".replace(".", ",")
        hint = f"Letzte Antwort in {duration} s  ·  Jeder Bewohner merkt sich seine Erfahrungen."
    else:
        hint = "Jeder Bewohner merkt sich seine eigenen Erfahrungen in dieser Runde."
    _line(s, hint, x + 28, y + 37, r.width - 222, PALE, 13)
    game.button((right - 136, y + 6, 136, 36),
                "KI pausieren" if ai.enabled else "KI fortsetzen", "KI wechseln",
                selected=not ai.enabled)

    for i, person in enumerate(ai.founders):
        memory = ai.memory[person]
        top = y + 61 + i * 92
        card = pg.Rect(x, top, right - x, 84)
        alive = person.needs.alive
        busy = active and ai.busy == person.name and alive and not person.manual
        pg.draw.rect(s, "#20434b" if busy else CARD, card, border_radius=10)
        if busy:
            pg.draw.rect(s, MINT, card, 2, border_radius=10)
        if alive:
            icon(s, person.sprite + "0", (x + 33, top + 42), 46)
        else:
            s.blit(grave_sprite(person.sprite, 36, False), (x + 15, top + 24))

        left = x + 66
        name = write(s, person.name, (left, top + 18), 17, person.color, True)
        title = write(s, person.personality.title, (name.right + 10, top + 19), 13, PALE)
        state = ("Verstorben" if not alive else "Manuell" if person.manual else
                 "Überlegt …" if busy else "")
        if state:
            write(s, state, (title.right + 14, top + 19), 13, MINT if busy else GOLD, True)
        answers = "1 Antwort" if memory.answers == 1 else f"{memory.answers} Antworten"
        learned = "1 Erfahrung" if memory.done == 1 else f"{memory.done} Erfahrungen"
        write(s, answers + "  ·  " + learned, (right - 15, top + 19), 13, PALE, False, "midright")
        for label, value, offset in (("Plan", memory.plan, 43), ("Zuletzt", memory.last, 65)):
            write(s, label, (left, top + offset), 13, PALE, True)
            _line(s, value or "–", left + 69, top + offset, right - left - 84,
                  TEXT if label == "Plan" else "#bce4d9")
