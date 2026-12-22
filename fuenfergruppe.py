"""Weitere Gründer für eine neue Runde mit fünf selbstständigen Bewohnern."""
from regeln import DAWN


def erweitern(world):
    """Die normale Dreiergruppe bleibt erhalten, wenn diese Funktion nicht aufgerufen wird."""
    from simulation import COLORS, NAMES, Explorer

    if world.time != DAWN or len(world.people) != 3:
        return
    # World.family zählt alle auf der Insel Geborenen ab der vierten Figur mit.
    # Die ersten beiden Namen sind damit belegt, das nächste Kind erhält den dritten.
    for role, pos, color in ((0, (-82, -57), "#e8acff"), (1, (-135, 210), "#84e9ae")):
        sprite, _ = COLORS[role]
        world.people.append(Explorer(NAMES[role], sprite, color, pos, role))

    for index, (when, message) in enumerate(world.events):
        if message == "Alle drei spüren Hunger und Durst.":
            world.events[index] = (when, "Alle fünf spüren Hunger und Durst.")
            break
