"""Design tokens for the ant farm, taken from the approved demo."""


def _rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _rgbs(*hs):
    return tuple(_rgb(h) for h in hs)


WORLD = {
    "sky": _rgb("#6fa8dc"),
    "grass": _rgbs("#4f8f3a", "#5fa046"),
    "topsoil": _rgbs("#3f2a1a", "#382416"),
    "dirt": _rgbs("#5e3f27", "#563922", "#664630"),
    "clay": _rgbs("#6f4d33", "#68472f"),
    "stone": _rgbs("#7d7872", "#6b665f"),
    "spoil": _rgbs("#4d3524", "#6e4b31", "#80603f"),   # from topsoil, dirt, clay
    "tunnel": _rgb("#b3916a"),
    "tunnel_edge": _rgb("#987552"),
    # A sealed old hollow (phase 18 block 1, look A): dusty, darker than the nest.
    "hollow": _rgb("#8f7459"), "hollow_edge": _rgb("#795d44"),
    # Food on the surface (phase 5 block 1, option B).
    "seed": _rgb("#c9a66b"), "seed_shade": _rgb("#8f6d3e"), "seed_hi": _rgb("#ecd6a2"),
    "grub": _rgb("#e6d7a8"), "grub_shade": _rgb("#bfae80"), "grub_dark": _rgb("#7a6a4a"),
    "honeydew": _rgb("#e8c45a"), "honeydew_shade": _rgb("#b98f2a"),
    "honeydew_hi": _rgb("#fff3c0"),
    # A honeypot ant's belly (phase 19 block 3, look A), dark rim to shine.
    "pot": _rgbs("#8f6414", "#c98f1f", "#eab63a", "#ffd869", "#fff6cf"),
    "prey": _rgb("#8a3b22"),     # a forager's prey bit (phase 3 block 2, option B)
    # Plants on the back layer (phase 8 block 2, option D): blade shades dark to light.
    "blade": _rgbs("#3f7a2e", "#4f8f3a", "#5fa046", "#6fb052"),
    "clover": _rgb("#4c8a3c"), "clover_hi": _rgb("#6aa857"),
    "stalk": _rgb("#5b8c3a"), "moss": _rgb("#3d6b2c"),
    # Shrubs and their roots (phase 11 block 1).
    "shrub_bark": _rgb("#6b4a30"), "shrub_stem": _rgb("#5d7432"),
    "shrub_leaf": _rgbs("#3f7f2f", "#55993c", "#6fb04f"),
    "aphid": _rgbs("#a8d67a", "#c4e59a"),     # aphids on a stem: body, highlight (phase 11 block 2)
    "root": _rgbs("#7a5634", "#8f6a45"),
}

# Season looks (phase 14 block 2), from docs/design/phase-14-seasons.png. Summer is WORLD itself.
SEASON_WORLD = {
    "spring": {
        "grass": _rgbs("#69a83a", "#86c24a"),
        "blade": _rgbs("#4f8a2c", "#69a83a", "#86c24a", "#a6d862"),
        "clover": _rgb("#69a83a"), "clover_hi": _rgb("#9ccf56"), "stalk": _rgb("#69a83a"),
        "shrub_stem": _rgb("#5f8a34"), "shrub_leaf": _rgbs("#4f8a2c", "#78b542", "#a6d862")},
    "autumn": {
        "grass": _rgbs("#9a7a2e", "#c09a3c"),
        "blade": _rgbs("#6e5a24", "#9a7a2e", "#c09a3c", "#d8b85a"),
        "clover": _rgb("#b4552a"), "clover_hi": _rgb("#dc9234"), "stalk": _rgb("#9a7a2e"),
        "shrub_stem": _rgb("#7a4a28"), "shrub_leaf": _rgbs("#8a3a1e", "#c2672b", "#e4a83a")},
    "winter": {
        "grass": _rgbs("#787e6c", "#959a88"),
        "blade": _rgbs("#5f6656", "#787e6c", "#959a88", "#b2b5a6"),
        "clover": _rgb("#787e6c"), "clover_hi": _rgb("#a2a693"), "stalk": _rgb("#787e6c"),
        "shrub_stem": _rgb("#5f6656"), "shrub_leaf": _rgbs("#5f6656", "#878c7a", "#b2b5a6")},
}
# Day sky (top, low) where it differs from SKY["day"].
SEASON_DAY = {"spring": _rgbs("#78aedf", "#9bc6eb"), "winter": _rgbs("#9fbbd3", "#b1c7d9")}
_WORLDS = {}


def world(season):
    """The world palette of a season: WORLD itself in summer and for unknown names."""
    if season not in SEASON_WORLD:
        return WORLD
    if season not in _WORLDS:
        _WORLDS[season] = {**WORLD, **SEASON_WORLD[season]}
    return _WORLDS[season]


# Snow, frost and fallen autumn leaves (phase 14 block 3).
SNOW = {"body": _rgb("#f4f8fa"), "shade": _rgb("#d6e0ea"), "top": _rgb("#ffffff"),
        "frost": _rgb("#e6eef4")}
FALLEN = _rgbs("#c8642a", "#d88e2e", "#a8442a", "#e0b040")

# Spring flowers (option C): white first, then yellow.
FLOWER = {"petal": _rgbs("#f4f0e0", "#f2d04a"), "heart": _rgbs("#f2d04a", "#c8902a")}

# On-screen text: the end card (phase 3 block 5, layout A).
UI = {
    "panel": _rgb("#15171c"),
    "text": _rgb("#d8dce4"),
    "dim": _rgb("#969ca8"),
    "accent": _rgb("#b3916a"),
    "trail": (120, 255, 120),     # the --trails check overlay
}

# Wind (phase 11 block 4, from docs/design/phases-9-11-sheets.py)
# The followed ant's caption and outline (phase 13 block 1).
FOLLOW = {
    "role": (236, 214, 162), "step": (226, 220, 204), "rim": (30, 20, 12),
    "shadow": (12, 8, 5, 170), "ring": (236, 214, 162), "ring_dark": (28, 18, 10),
}

# The event sign: ink on wood, and light words on a dark board when a threat is close
SIGN = {
    "calm": {"wood": _rgb("#9a7046"), "edge": _rgb("#5c3e24"), "grain": _rgbs("#a37a4e", "#90683f"),
             "name": _rgb("#241409"), "text": _rgb("#2e1c0e")},
    "warn": {"wood": _rgb("#4a2818"), "edge": _rgb("#c8642a"), "grain": _rgbs("#532e1c", "#422214"),
             "name": _rgb("#ffc46a"), "text": _rgb("#f6dcae")},
    "nail": _rgb("#34302c"), "open_s": 30.0,
}

WIND = {
    "leaf": _rgbs("#8a9a3a", "#b08a3a", "#5fa046"),
    "settled": _rgb("#7a7a3a"),
    "fluff": (226, 226, 218),
    "fluff_hi": (250, 250, 244),
}

# Phase 17 block 1: puddles (body, light top row) and dew (drop, white spot)
WATER = {"body": _rgb("#6aa3cf"), "top": _rgb("#d4ebf8"),
         "dew": _rgb("#a9d3ee"), "hi": _rgb("#ffffff")}

SKY = {
    "night": _rgbs("#0b1030", "#1a2350"),
    "twilight": _rgbs("#1a2350", "#3a3d6a"),
    "sunrise": _rgbs("#e3906a", "#f2c48a"),
    "sunset": _rgbs("#d9785a", "#f0b27a"),
    "day": _rgbs("#6fa8dc", "#a9d0ef"),
    "star": _rgb("#e8ecff"),
    "cloud": _rgb("#ffffff"),
    "gloom": _rgb("#7a8088"),
    "rain_cloud": _rgb("#5d636c"),
    "drop": _rgb("#c8d4e0"),
}

SPECIES = {
    "lasius_niger": {
        "worker": {
            "body": _rgb("#1a1310"),     # gaster and head
            "thorax": _rgb("#2b211b"),
            "sheen": _rgb("#4e4038"),
            "leg": _rgb("#3d2e25"),
            # Just out of the cocoon; darkens to the colours above over CALLOW_D colony days.
            "callow": {"body": _rgb("#8c6c55"), "thorax": _rgb("#9c7c64"),
                       "sheen": _rgb("#b4957c"), "leg": _rgb("#8a705c")},
        },
        "queen": {
            "body": _rgb("#2a1c14"),
            "dark": _rgb("#1a110c"),
            "sheen": _rgb("#5a4436"),
        },
        "wing": _rgb("#d8e4ee"),
        # Winged male (phase 15 block 1): body, head, antenna, eye.
        "male": {"M": _rgb("#181210"), "H": _rgb("#221a16"), "A": _rgb("#3d2e25"),
                 "e": _rgb("#3c3430")},
        # Refuse (phase 3 block 3, from the approved demo). A body dries to "dead" after DRY_D.
        "dead": {"body": _rgb("#4a3f37"), "thorax": _rgb("#544840"),
                 "sheen": _rgb("#6e6258"), "leg": _rgb("#5e5249")},
        "case": {"case": _rgb("#ece0c4"), "case_shade": _rgb("#cdb994")},
        "husk": {"husk": _rgb("#5e2a18"), "husk_shade": _rgb("#7a3a24")},
        "brood": {
            "egg": _rgb("#f6f1e2"), "egg_shade": _rgb("#ddd3b8"),
            "larva": _rgb("#f1ead6"), "larva_shade": _rgb("#d6c8a4"), "gut": _rgb("#b59c70"),
            "cocoon": _rgb("#e2cfa6"), "cocoon_shade": _rgb("#c8b088"),
            "meconium": _rgb("#5b4330"),
        },
    },
}

# Passing creatures (phase 11 block 3), from docs/design/phases-9-11-sheets.py.
CREATURE = {
    "springtail": {"a": _rgb("#8f8a7a"), "l": _rgb("#6e6a5e")},
    "woodlouse": {"g": _rgb("#5f6266"), "h": _rgb("#787c82"), "a": _rgb("#4a4c50"),
                  "l": _rgb("#3c3d40")},
    "ladybird": {"r": _rgb("#c8321e"), "k": _rgb("#141010"), "w": _rgb("#f0ece0"),
                 "l": _rgb("#1a1414"), "v": _rgb("#ced2dc")},
    "beetle": {"b": _rgb("#15161a"), "s": _rgb("#3a3f52"), "t": _rgb("#202126"),
               "a": _rgb("#2a2b30"), "l": _rgb("#26272c")},
}

# The hunting spider (phase 16 block 1), look A of docs/design/phase-16-spider-sheet.py: body
# letters, then the near legs, their knees and the far legs.
SPIDER = {"b": _rgb("#6b5138"), "t": _rgb("#3a2a1c"), "h": _rgb("#5a4330"), "s": _rgb("#a08660"),
          "u": _rgb("#46331f"), "k": _rgb("#0c0a08"), "e": _rgb("#d8d2b8"), "p": _rgb("#7a5e40"),
          "leg": _rgb("#6e5238"), "joint": _rgb("#3f2d1e"), "far": _rgb("#3b2c1f")}

# The digging beetle (phase 16 block 4), look A: body, sheen, violet edge, head, jaws, belly, legs.
INTRUDER = {"b": _rgb("#1b1a22"), "s": _rgb("#4b4a66"), "v": _rgb("#54407c"), "h": _rgb("#15141a"),
            "j": _rgb("#7a4a2a"), "u": _rgb("#0e0d12"), "leg": _rgb("#2a2530")}

# Big prey (phase 16 block 3): top, body, under, head, mark.
BIG_PREY = {
    kind: dict(zip(("top", "body", "under", "head", "mark"), (_rgb(c) for c in cols)))
    for kind, cols in (
        ("caterpillar", ("#a9c25a", "#7f9c3c", "#566d29", "#5a3a1e", "#d9d58a")),
        ("grub", ("#f0e6c8", "#d9cba4", "#a89a76", "#8a4a1e", "#8b8474")),
        ("worm", ("#d79a8c", "#b06e62", "#7d4a42", "#a05c52", "#e0b09c")))}

# Pieces of food in the nest (phase 19 block 2, pile A): skin, body, last row, cut, spot, leg.
PIECES = {
    kind: dict(zip("tbofmk", (_rgb(c) for c in cols)))
    for kind, cols in (
        ("caterpillar", ("#a9c25a", "#7f9c3c", "#566d29", "#e6e3a6", "#d9d58a", "#566d29")),
        ("worm", ("#d79a8c", "#b06e62", "#7d4a42", "#f0c8b8", "#e0b09c", "#7d4a42")),
        ("grub", ("#f0e6c8", "#d9cba4", "#a89a76", "#fffbe8", "#8b8474", "#a89a76")),
        ("insect", ("#b8935a", "#8a6a3a", "#5a4326", "#e6d7a8", "#b8935a", "#3a2a18")))}
PIECES["seed"] = {"h": WORLD["seed_hi"], "S": WORLD["seed"], "s": WORLD["seed_shade"]}

ACTIVE_SPECIES = "lasius_niger"
