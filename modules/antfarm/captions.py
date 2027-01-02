"""Words for the followed ant: its job and the step it is at. Read off the ant, no sim change."""
from . import config as C
from . import honeypot as HP
from . import workers as WK

ROLE_WORDS = {"nurse": "Nurse", "dig": "Digger", "forage": "Forager", "clean": "Cleaner",
              "idle": "Worker"}
TRIPS = {"forage": ("out", "search", "trail", "climb", "milk", "prey"),
         "dig": ("go", "face", "dig", "cut", "carry", "pack"),
         "nurse": ("fill", "pile", "feed", "queen", "move")}
CARRY_HOME = {"seed": "carrying a seed home", "prey": "carrying prey home",
              "crop": "carrying honeydew home"}
MOVING = {"egg": "moving an egg", "larva": "moving a larva", "pupa": "moving a cocoon"}
PLAIN = {"eat": "going for a meal", "plug": "closing the entrance",
         "unplug": "opening the entrance again", "settle": "going for a rest",
         "rest": "resting", "go": "heading for the blocked entrance",
         "dig": "digging the entrance open", "face": "heading for the dig", "cut": "digging",
         "carry": "carrying soil out", "pack": "filling in an old tunnel",
         "fill": "fetching food from the store", "feed": "feeding the larvae",
         "queen": "taking food to the queen", "court": "grooming the queen",
         "tend": "tending the brood", "trail": "following a trail", "milk": "milking aphids",
         "alarm": "running in alarm", "attack": "attacking the spider",
         "explore": "exploring an old hollow",
         "report": "fetching help", "fetch": "fetching waste", "corner": "putting waste in a corner"}


BITING = {"caterpillar": "biting a caterpillar", "grub": "biting a beetle grub",
          "worm": "biting an earthworm"}


def trip(a):
    """The kind of ant worth following ("forage", "dig" or "nurse"), else None."""
    if a.role == "test" or a.emerge > 0 or a.role not in TRIPS:
        return None
    if a.task in TRIPS[a.role]:
        return a.role
    if a.role == "forage" and a.task == "home" and a.carrying in WK.FOOD_CARRIES:
        return a.role
    return None


def col_flood(col):
    return getattr(col, "flood", None) is not None


def _step(a, col):
    task = a.task
    pot = getattr(a, "pot", None)
    if pot is not None:
        if (a.x, a.y) != HP.cell(a.target):
            return "going to hang in the food room"
        return "hanging full of honeydew" if pot >= C.POT_MAX / 2 else "waiting to be filled"
    if task == "drink":
        return "filling a honeypot ant" if a.carrying == "crop" else "drinking from a honeypot ant"
    if task == "grip":
        return BITING[col.quarry.kind] if col.quarry is not None else None
    if a.sip > 0:
        return "drinking"
    if a.share_t > 0:
        if task == "feed":
            return "feeding the larvae"
        if a.share_food:
            q = WK.queen_of(col, a.whom) if task == "queen" else None
            if q and abs(a.x - q.x) <= C.SHARE_DX and abs(a.y - q.y) <= C.SHARE_DY:
                return "feeding the queen"
            return "sharing food with a nestmate"
        return "asking a nestmate for food" if task == "eat" else "meeting a nestmate"
    if task == "home":
        if a.carrying in CARRY_HOME:
            return CARRY_HOME[a.carrying]
        return "heading home" if a.y < col.world.surface[a.x] else "going for a rest"
    if task == "pile":
        if a.crop >= C.SHARE_MIN and WK.hungry_larvae(col):
            return "taking food to the larvae"
        return "going to the brood"
    s = getattr(col, "intruder", None)
    if task in ("move", "rescue") and s is not None and s.state in ("dig", "in"):
        return "carrying the brood deeper"
    if col_flood(col) and (task == "rescue" or (task == "move" and a.carrying == "brood")):
        return "carrying the brood up"
    if task == "move":
        return MOVING.get(a.held["stage"]) if a.held else None
    if task == "dump" or (task == "out" and a.role == "clean"):
        return ("carrying out a dead nestmate" if a.carrying in ("body", "body_s")
                else "carrying out waste")
    if task == "out":
        return "heading out to search"
    if task == "search":
        return "scouting far out" if a.far > 0 else "searching for food"
    if task == "climb":
        if a.climb_to > 0:
            return "climbing a stem"
        return "carrying honeydew down" if a.carrying == "crop" else "climbing back down"
    if task == "prey":
        return "feeding prey to the larvae" if a.share_food else "taking prey to the larvae"
    if task == "attack" and col.spider is None and col.intruder is not None:
        return "attacking the beetle"
    if task == "explore":
        holes, i = col.world.hollows, a.target[0]
        if i < len(holes) and holes[i]["kind"] == "worm":
            return "exploring a worm's tunnel"
    return PLAIN.get(task)


def caption(a, col):
    """(role, step), or None when the ant is between tasks."""
    role = "Honeypot" if getattr(a, "pot", None) is not None else ROLE_WORDS.get(a.role)
    step = _step(a, col) if a.task else None
    return (role, step) if role and step else None
