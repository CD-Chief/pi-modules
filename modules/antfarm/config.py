"""Ant farm constants."""

GRID_W = 400
GRID_H = 240
SCALE = 2
COLORKEY = (255, 0, 255)   # transparent colour of sprites and the base surface

# Terrain, as fractions of the grid height unless noted.
SURFACE_MIN = 0.18
SURFACE_MAX = 0.30
SURFACE_MID = 0.24
MAX_STEP = 1              # cells between neighbouring columns, so ants can walk it
TOPSOIL_DEPTH = 17        # rows below the grass row
TOPSOIL_WAVE = 2          # boundary wobble in rows
CLAY_START = 0.82         # fraction of the height where clay begins
CLAY_WAVE = 3
STONE_COUNT = 70
STONE_RADIUS = (1, 4)     # cells, inclusive range

STATS_INTERVAL = 60.0     # sim seconds

# Sky
SKY_H = 72                # rows of gradient; rows below are always ground
STAR_COUNT = 40
NIGHT_GROUND_DIM = 0.2    # ground is this much darker at full night
LIGHT_LEVELS = 8
SKY_UPDATE_S = 1.0        # real seconds between sun recomputes

# Clouds
MAX_CLOUDS = 8
CLOUD_W = (24, 60)          # cells
CLOUD_Y = (3, 29)           # top row
CLOUD_SPEED = (0.2, 0.6)    # cells per real second
DEFAULT_CLOUD_COVER = 0.4
