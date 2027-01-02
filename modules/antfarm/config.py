"""Ant farm constants."""

GRID_W = 1200             # phase 8 block 1: three screens wide
GRID_H = 360              # 120 more rows of sky above the old 240
GROUND_W = 400            # width over which the hills keep their old size
GROUND_H = 240            # the old height; terrain fractions below refer to it
SKY_TOP = GRID_H - GROUND_H   # rows added above the old picture (120)
SCALE = 2
COLORKEY = (255, 0, 255)   # transparent colour of sprites and the base surface

# Terrain, as fractions of GROUND_H (rows counted from SKY_TOP) unless noted.
SURFACE_MIN = 0.18
SURFACE_MAX = 0.30
SURFACE_MID = 0.24
MAX_STEP = 1              # cells between neighbouring columns, so ants can walk it
SEAM_BLEND = 40           # columns over which carried-in side land eases to the old edge
TOPSOIL_DEPTH = 17        # rows below the grass row
TOPSOIL_WAVE = 2          # boundary wobble in rows
CLAY_START = 0.82         # fraction of the ground height where clay begins
CLAY_ROW = SKY_TOP + CLAY_START * GROUND_H   # the row where it begins
CLAY_WAVE = 3
STONE_COUNT = 70 * GRID_W // GROUND_W   # same stone density over the wider ground
STONE_RADIUS = (1, 4)     # cells, inclusive range

STATS_INTERVAL = 60.0     # sim seconds

# Sky
SKY_H = SKY_TOP + 72      # rows of gradient: the whole sky; rows below are always ground
STAR_COUNT = 40 * GRID_W // GROUND_W   # same cover in any view
NIGHT_GROUND_DIM = 0.45   # ground is this much darker at full night
LIGHT_LEVELS = 8
SKY_UPDATE_S = 1.0        # real seconds between sun recomputes

# Clouds
MAX_CLOUDS = 12 * GRID_W // GROUND_W   # same cover in any view; full cover needs more clouds; clear 0.2 gives 2
WIND_CLOUD_K = 3.0        # clouds drift 1 + 3 * wind times faster
GLOOM_STEP = 0.05         # gloom rounded to this, so easing rebuilds the gradient at most 20 times
CLOUD_W = (24, 60)          # cells
CLOUD_Y = (3, SKY_TOP + 29)   # top row, over the whole sky
CLOUD_SPEED = (0.2, 0.6)    # cells per real second
DEFAULT_CLOUD_COVER = 0.4

# Ants
WORKER_SPEED = 6.0          # cells per sim second
QUEEN_SPEED = 3.0
QUEEN_WALK_EVERY_S = (120.0, 300.0)   # sim s between the queen's short walks
QUEEN_WALK_CELLS = (3, 8)   # columns a walk goes
QUEEN_WALK_SPEED = 1.5      # cells per sim s (half QUEEN_SPEED)
QUEEN_WALK_MAX_S = 30.0     # a walk ends after this long
SPEED_JITTER = 0.2          # each ant gets a speed factor of 1 +- this
TURN_WEIGHTS = (10.0, 4.0, 1.0, 0.2, 0.05)   # turns of 0, 45, 90, 135, 180 degrees
WALK_BOUT_S = 4.0           # mean walking bout, exponential
PAUSE_S = (0.3, 2.0)        # pause length, uniform
DEAD_END_PAUSE_S = 0.5
TASK_BOUT_S = 8.0           # mean walking bout while going somewhere
TASK_PAUSE_S = (0.2, 0.8)
DIR_HISTORY = 3             # steps averaged for the drawn direction

# Queen founding
QUEEN_FLY_SPEED = 12.0      # cells per sim second
QUEEN_FLY_Y = (SKY_TOP + 8, SKY_TOP + 24)   # start row, over the old picture's sky
QUEEN_ENTER_DELAY_S = (1.0, 4.0)
QUEEN_LAND_MARGIN = 60      # landing x at least this far from both edges
QUEEN_CLEARANCE = 6         # rows kept above the nearby ground in flight
QUEEN_FINAL_CELLS = 8       # last stretch where she drops to the ground
QUEEN_BOB_PERIOD_S = 0.8
WING_FLAP_S = 0.1
QUEEN_LANDED_S = (2.0, 4.0)
QUEEN_SHED_S = (6.0, 10.0)
QUEEN_GROOM_TURN_S = (1.0, 2.5)
QUEEN_SEARCH_S = (30.0, 90.0)
QUEEN_SEARCH_EXTRA_S = 60.0
MAX_TEST_WORKERS = 200

# Navigation
NAV_MAX_DIST = 1560           # GRID_W + GRID_H: home and chamber fields reach the far edges of the surface from the deepest room (phase 9 fix 1)
NAV_REBUILD_S = 0.25
NAV_CACHE = 24


# Nest founding
CHOSEN_S = 2.0
SHAFT_W = 6
SHAFT_DEPTH = 14            # rows from the highest ground to the chamber top
CHAMBER_W = 18
CHAMBER_H = 7
SHAFT_SLANT = 2             # shaft rows per sideways step toward the chamber; 0 = straight
PLUG_ROWS = 2
NEST_SHIFTS = (0, -3, 3, -6, 6, -9, 9, -12, 12)
NEST_MARGIN = 2
KEEP_CLEAR = 2              # columns beside the shaft no grain may enter
QUEEN_REACH = 5
QUEEN_TASK_SPEED = 6.0
DIG_CELL_S = (1.0, 2.0)
HARD_BANDS = (3, 5)         # hard soil bands per world
HARD_BAND_H = (2, 5)        # rows thick
HARD_LEVEL = (0.5, 1.0)
HARD_WAVE = 3.0             # rows of column wobble
HARD_GROW = 4.0             # grow weight divided by 1 + this * hardness
BEND_MAX = 4               # columns a tunnel may step aside round stones
SPUR_AT = 20                # born workers before side passages are cut
SPUR_MAX = 6
SPUR_P = 0.15               # chance per room check when no room is needed
SPUR_LEN = (8, 18)          # columns
SPUR_DOWN = 0.3             # chance the floor steps down in a column
SPUR_TRIES = 8
BACKFILL_IDLE_S = 4320.0    # sim s a spur stays unused (5 colony days) before it may be packed
BACKFILL_P = 0.05           # chance per room check that an idle spur starts to fill
BACKFILL_GAP_S = 45.0       # sim s between two packed cells
BACKFILL_STIM = 0.3         # dig stimulus while a cell is offered
HARD_DIG = 1.0              # dig time times 1 + this * hardness
DROP_S = 0.5
SEALED_REST_S = (5.0, 20.0)

# Spoil
MOUND_DIST = (10, 16)       # cells from the shaft edge
MOUND_MAX_H = 6             # rows above the old ground
SETTLE_STEP_S = 0.04

# Save
SAVE_INTERVAL = 300.0       # sim seconds between saves
SURFACE_PREF = 1.0   # weight multiplier for moves onto cells touching solid; 1.0 = no preference

# Brood and lifecycle (phase 3). Stage lengths in colony days.
LIFE_DAY_BASE = 864.0       # sim seconds per colony day (50x clock, real timings halved)
LIFE_DAY_S = LIFE_DAY_BASE  # divided by --brood-speed for checks
BROOD_STEP_S = 1.0          # sim seconds between brood steps
LAY_START_D = 2.0           # rest after sealing before the first egg
FIRST_CLUTCH = 8
LAY_EVERY_D = (0.6, 1.0)
EAT_EGGS = 2
EAT_DAYS = (9.0, 15.0)
EAT_MIN_EGGS = 7
EGG_D = 15.0
LARVA_D = 18.0
LARVA_FEED_D = 12.0         # days of feeding to reach fed = 1
PUPA_D = 14.0
SECOND_BATCH_D = 34.0
SECOND_BATCH = 4
CALLOW_D = 3.0
CALLOW_LEVELS = 4
LARVA_SIZE_D = (6.0, 12.0)
EGG_COST = 0.02
FEED_COST_D = 0.005         # reserve per larva per colony day (the plan's 0.02 ran out, see decisions)
LAY_MIN_RESERVE = 0.3
FEED_MIN_RESERVE = 0.05
PILE_STAND = (3, 6)         # cells in from the pile anchor where the queen stands
PILE_W = 20                 # screen pixels

# phase 11 block 8, brood look
COCOON_TONES = (0.0, 0.4, 0.8)      # silk shade mixes (index kept in a brood item's "tone")
COCOON_SHAPE_PICK = (0, 0, 1, 2, 3, 4, 5)   # shape 0 twice: today's cocoon stays common
BROOD_REACH = 7             # px, a worker's height: the top of a heap above the floor
HEAP_NEAR = 14              # cells in from the pile anchor that the pupa centre may use
BROOD_STRAY_P = 1 / 7       # share of larvae that lie on their own
HEAP_SPREAD = {"pupa": 6, "larva": 10, "egg": 3}   # px, gauss spread times an item's spot
LARVA_OFF = 20              # px from the pupa centre towards the entry
EGG_OFF = 8                 # px beyond the pupa heap's wall-side edge
BROOD_ANIM_MAX = 3          # items moving at once
BROOD_ANIM_CHECK_S = 0.5
WRIGGLE_RATE = 1 / 40       # per s, a larva starts a wriggle
WRIGGLE_HUNGRY = 3          # times the rate for a hungry larva
WRIGGLE_S = 1.2
ANIM_SWAP_S = 0.3
TWITCH_RATE = 1 / 900       # per s, a pupa twitches on its own
TWITCH_NEAR_P = 0.25        # chance per pass of a worker within TWITCH_NEAR cells
TWITCH_NEAR = 3
TWITCH_S = 0.6
LAY_S = (6.0, 10.0)
TEND_S = (8.0, 20.0)

# Open colony and roles (phase 3 block 2). Days are colony days.
OPEN_AGE_D = 1.0            # first nanitic's age before opening starts
ROLE_CHECK_S = (60.0, 180.0)  # sim s until a worker re-picks its role
NURSE_AGE_D = 20.0          # under this: nurse first
DIG_AGE_D = 40.0            # under this: dig first; over: forage first
THETA_PREF = 0.2
THETA_OTHER = 0.6
KEEN_SHARE = 0.3            # share of workers that are keen diggers
KEEN_STEP = 0.381966        # golden step: spreads keen workers evenly over hatch order
THETA_KEEN = 0.1            # dig threshold of a keen digger
KEEN_SLACK = 1.6            # the others' dig threshold is this many times as high
NURSE_LARVAE = 4
FEED_BOOST = 3.0            # a nurse at the pile feeds this many times the plain rate (nurses are there part of the time)
COURT_N = (2, 4)            # tenders round the queen, fewest and most
COURT_PER = 12              # workers per tender
COURT_DX = (4, 8)           # columns from the queen: near and far slots
COURT_S = (60.0, 180.0)     # a tender stays this long
GROOM_S = (2.0, 5.0)        # sim s between grooming twitches
PREY_MAX_S = 60.0           # longest a forager stands at the pile feeding larvae from a prey bit
FEED_MAX_S = 60.0           # longest a nurse feeds at the pile or waits at the queen in one go
QUEEN_FEED_AT = 0.9         # reserve below which nurses feed the queen
QUEEN_MEAL = 0.02           # most a nurse gives the queen in one meal
NURSE_CROP = 0.02           # food a nurse takes into its crop at the store (the same as FOOD_LOAD)
LAY_OPEN_D = (0.5, 1.0)
FOOD_MAX = 3.0              # colony store; a bigger buffer for bad spells (phase 5 block 4)
FOOD_TREND_D = 5.0          # days the food in and use rates are smoothed over
LAY_MARGIN_D = 0.02         # food per day the intake must exceed need by before the queen lays
FOOD_SURPLUS = 0.9          # store at this share of FOOD_MAX counts as near full: intake gets FULL_HEADROOM
FULL_HEADROOM = 1.15        # near full store: intake counts this many times what is measured
BROOD_PER_WORKER = 0.4      # brood allowed per worker ...
BROOD_BASE = 8              # ... plus this many (so a small colony cannot stack up brood)
RAMP_MIN = 1.0              # share of that allowance a colony of no workers gets; 1.0 = ramp off by the owner's choice (2026-12-20), 0.5 halved growth
RAMP_N = 40                 # workers at which the allowance is whole
LAY_FOOD_MIN = 0.5          # store at least this full to lay in an open colony
FOOD_LOAD = 0.02
SEARCH_S = (120.0, 300.0)
FORAGE_RANGE = 90           # cells each side of the entrance: the floor of the forage range
FORAGE_PER_WORKER = 2.0     # range cells per worker (phase 8 fix 3)
FORAGE_MAX = 200            # the range never goes past this
FORAGE_STEP = 10            # the range moves in steps, so few out fields are built
# Foraging trips (phase 9 fix 1): no reach limit, a trip ends by its timer
SCOUT_P = 0.125             # chance a trip is a scout trip (1 in 8, phase 9 fix 2) ...
SCOUT_TIME = (2.0, 3.0)     # ... searching this many times as long
SCOUT_FAR = (300, 700)      # cells from the entrance a scout passes food and trails by before it takes food (phase 9 fix 2)
FORAGE_BASE = 0.15          # forage stimulus floor while the nest is open: steady traffic outside even with a full store (phase 9 fix 1)
SIDE_KEEP = 0.8             # chance a forager keeps its side of the entrance on a new trip

# Food on the surface (phase 5 block 1). Kind: (loads, spawn weight, what a forager carries).
FOOD_KINDS = {"seed": (1, 0.40, "seed"), "insect": (6, 0.25, "prey"),
              "honeydew": (8, 0.35, "crop")}
# Big prey (phase 16 block 3): a body that crawls, is bitten to death and lies as a food item.
# Kind: (loads, half its length in cells, cells per sim s, coming weight). Apart from
# FOOD_KINDS, so spawns and taps never pick one. All provisional (overnight).
BIG_PREY = {"caterpillar": (16, 8, 1.0, 0.6), "grub": (12, 5, 0.4, 0.4),
            "worm": (20, 11, 0.6, 1.0)}     # the worm only when wet
# Food spawns over the whole surface (phase 8 fix 3) at the density it had within 80 cells
# of the entrance: 8 items and one spawn per 200 sim s per FOOD_REF_SPAN cells.
FOOD_REF_SPAN = 161         # the old spawn span, 2 x 80 + 1 cells
FOOD_SPAN = GRID_W - 7      # x from 3 to GRID_W - 4
FOOD_ITEMS_MAX = 8 * FOOD_SPAN // FOOD_REF_SPAN
FOOD_EVERY_S = 200.0 * FOOD_REF_SPAN / FOOD_SPAN   # mean sim s between spawns (sim clock)
FOOD_GAP = 4                # cells between items
FOOD_TOUCH = 1              # cells, both axes, between an ant and an item
FOOD_LIFE_D = 3.0           # base colony days before an untouched item spoils
FOOD_TRIES = 12
# Tap to drop food (phase 5 block 3)
FOOD_TAP_WAIT_S = 0.45      # real s after a tap; just over the gesture DOUBLE_S of 0.40
FOOD_TAP_BELOW = 2          # cells under the surface a tap may be and still drop food
FOOD_DROP_MAX = 4           # dropped items on the surface at once
# The store as pieces (phase 19 block 2).
STORE_HEIGHT = 0.5          # share of the room's height the pile may reach
STORE_HEIGHT_WALL = 0.75    # the same next to a wall
STORE_TRIES = 16            # columns tried for a piece
HEAP_WIDE = 18              # px, spread of those columns round the middle of the room
HEAP_SLOPE = 0.55           # px a piece may lie higher for every px nearer the middle
STORE_SLIDE = 16            # px a piece may slide downhill
HONEY_MAX = 1.5             # honeydew the colony can keep (a winter eats about 0.034 food an ant)
PIECE_CELLS = 11            # room cells a piece takes, for the store's limit (measured: 8.8 to 12.1)
HONEY_DROPS = 8             # golden drops in the food room for HONEY_MAX honeydew
# Honeypot ants (phase 19 block 3), all provisional.
POT_MOST = 5                # honeypots at most; five full ones hold HONEY_MAX
POT_PER = 8                 # born workers for each one
POT_MAX = 0.3               # food in a full belly (15 loads)
POT_R = 5                   # px radius of a full belly
POT_CHECK_S = 30.0          # sim s between checks
POT_WALK_S = 300.0          # sim s to reach its place
POT_WAIT_S = 30.0           # sim s a visitor waits in the room
POT_SIP = 0.002             # food a sim s from the drops
POT_MOUTH = (3, 1)          # columns and rows from the grip to the visitor
POT_FROM = 25               # born workers before a tall room is dug for them
POT_ROOM = 600              # its cells
PIECE_SPRITES = 256         # drawn pieces kept
FOOD_ANT = 0.034            # food an ant eats in a winter (2.64 for 78 ants)
NEED_SPARE = 1.2            # the store the colony wants, as a multiple of that
PANTRY_FULL_S = 600.0       # sim s without a place before another food room is planned
FED_NEAR = (12, 8)          # columns and rows round a carrier whose load found no place: it feeds them
STORE_CELLS = 11            # columns of the founding chamber that take food, from the shaft

# Trails (phase 5 block 2). Sim s, cells, or strength units.
PHER_MAX = 4.0
PHER_LAY = 1.0              # laid per cell at the food
PHER_LAY_HALF_S = 60.0      # laid amount halves for each 60 s of the trip home
PHER_FAR_HALF_S = 180.0     # ... and each 180 s for a load taken past SCOUT_FAR[0] cells out (phase 9 fix 2)
PHER_HALF_S = 200.0         # grid half-life
PHER_RAIN_WASH = 4.0        # rain shortens it: half-life / (1 + this * rain), 5 times as fast at full rain
PHER_SPREAD = 0.08          # share passed to the four neighbours per step
PHER_STEP_S = 2.0           # sim s between grid steps
PHER_FLOOR = 0.01
PHER_SENSE = 0.05
PHER_K = 0.3                # Deneubourg: c**n / (c**n + k**n)
PHER_N = 2
PHER_HUNGER_MIN = 0.6       # follow factor at hunger 0; 1.0 at hunger 1
PHER_LIBERTY_MAX = 0.6
PHER_RECHECK_S = 30.0
PHER_LEAVE_S = 600.0        # mean sim s before a follower of liberty 1 drifts off
PHER_FOLLOW_S = 120.0       # search time a follower is given at least
IDLE_S = (10.0, 40.0)
SETTLE_SAMPLE = 14         # chamber cells an ant arriving at its room weighs for a resting spot
SETTLE_R = 5               # columns either side counted as crowding a spot
SETTLE_RY = 3              # rows either side counted as crowding a spot
HEAP_CLEAR = (3, 4)        # columns before and past the brood heap where nobody rests
BROOD_UP = 4               # rows a nurse's place on the back wall lies over a brood item
BROOD_HEAD = 3             # rows over that place that must be chamber too (room for the body)
PLACE_GAP = (3, 3)         # columns and rows another ant's place must be away for one to be free
HOME_REST = 0.4            # the queen's room's share when a resting ant picks a room
SETTLE_MAX_S = 30.0        # sim s an ant walks to its spot before resting where it is

# Hunger, death and the midden (phase 3 block 3). Days are colony days.
WORKER_LIFE_D = (90.0, 150.0)   # nanitics half
STARVE_D = 8.0              # base days (LIFE_DAY_BASE) from full to starved
EAT_AT = 0.3                # hunger at which a worker goes to eat
MEAL_FOOD = 0.05            # food (or reserve) per full meal
CLEAN_N = 4                 # refuse items inside that make the clean stimulus 1
DUMP_P = 0.03               # drop chance per sim s outside, alone
DUMP_NEAR_P = 0.5           # drop chance per sim s near dropped refuse
MIDDEN_NEAR = 3             # cells
DUMP_MAX_S = 120.0          # sim s outside before dropping anyway
FALLEN_CARRY_S = 10.0       # a body picked up outside is carried this long first
DRY_D = 3.0                 # a body draws dried after this
# Food passed mouth to mouth (phase 9 block 1). Sim seconds, cells and food units.
SHARE_CHECK_S = 1.0         # how often the contact pass runs
SHARE_DX = 7                # columns apart for a contact (about a body length)
SHARE_DY = 2                # rows apart for a contact
SHARE_MIN = 0.002           # crop a donor needs to give
SHARE_AT = 0.15             # hunger at which a nestmate is fed
CROP_KEEP = 0.005           # a fed nestmate keeps this much more to pass on
SHARE_S = 3.0               # both ants stand still this long in a share
ASK_S = 1.0                 # both ants stand still this long in an empty ask
ASK_MAX = 2                 # nestmates a hungry ant asks before eating at the store
DECAY_D = {"body": 10.0, "case": 3.0, "husk": 3.0}   # owner 2026-12-09: was 30, 10, 10
WINGS_D = 10.0              # the queen's shed wings fade after this (they stayed for good before)
REFUSE_MAX = 20             # dropped refuse items at most (owner 2026-12-09: was 60)
REFUSE = ("body", "case", "husk")

# New chambers and brood by stage (phase 3 block 4). Cells unless noted.
ROOM_ANT = 16               # room needed per born worker (6 until 2026-12-09, 10 until 2026-12-23: roomier nest)
ROOM_BROOD = 2              # per brood item
ROOM_QUEEN = 20
ROOM_FILL = 0.8             # plan a chamber when need passes this share of the room
ROOM_CHECK_S = 30.0         # sim s between checks
ROOM_MAX = 10               # new chambers at most (8 until 2026-12-23)
ROOM_W = (18, 28)
PUPA_ROOM_W = (14, 18)      # a small chamber for pupae in a young nest
ROOM_H = (4, 6)
TUNNEL_W = 4
ROOM_DROP = (9, 16)         # tunnel rows down
ROOM_SLANT = (2, 4)         # tunnel rows per sideways step
ROOM_BESIDE = (6, 12)       # sideways tunnel length
ROOM_BESIDE_DROP = (0, 2)   # rows the beside chamber floor sits below its parent's
ROOM_KINDS = {"chain": 1.0, "branch": 1.0, "beside": 1.0}
ROOM_TRIES = 12
ROOM_GAP = 3                # solid cells kept from other open cells
ROOM_EDGE = 3               # columns kept from the screen edges
ROOM_TOP = 12               # chamber top rows below the surface, at least
ROOM_CLAY = 2               # rows kept above the clay start
EXIT_AT = (40, 55)          # born workers for the first and the second extra entrance
EXIT_MAX = 3                # extra entrances
EXIT_DEPTH = 46             # rows from the surface to the room top, at most
EXIT_GAP = 22               # columns between an exit's keep and any other entrance's keep
EXIT_KEEP = 1               # keep columns each side of an exit
EXIT_TRIES = 40             # room tops tried per plan
EXIT_RETRY_S = 600.0        # sim s before the next plan after a failed one
ROOM_FRINGE = 3             # steps of loose open cells counted as part of a room
EXIT_MOUND_DIST = (1, 2)    # spoil columns beyond the keep
EXIT_MOUND_H = 3            # cone height above the old ground, rows
MOUTH_DEPTH = (3, 4)        # rows from the lowest ground beside a climb down to its throat
MOUTH_STEEP = 0.35          # sideways cells per row on the steep side of a mouth
MOUTH_SHALLOW = (0.6, 1.5)  # the same on the shallow side, drawn per mouth
MOUTH_W_MAX = 12            # a mouth row is never wider
MOUTH_LIP_HIGH = (2, 3)     # spoil lip on the steep side, rows
MOUTH_LIP_LOW = 1           # on the shallow side; never 0
LOOSE_P = 0.15              # chance a pellet is dropped further out
LOOSE_DIST = (5, 12)        # columns past the keep for such a pellet
# Climbs (phase 11 block 9, provisional): extra entrances.
CLIMB_SEG = (3, 6)          # rows between two lean draws
CLIMB_LEAN = (0.6, 0.2, 0.2)  # weights: the main way, straight up, the other way
CLIMB_EVERY = (1, 4)        # rows per sideways step
CLIMB_LEN = 48              # rows plus sideways columns, at most
CLIMB_ROOF = 4              # rows under the ground where the entrance and heap checks happen
CROSS_DIP = (1, 3)          # rows below the rim an ant climbs down to get across an entrance
CROSS_DEEP = 4              # deeper than this below the rim an ant walks out instead
ROOM_PATH_MAX = 220         # estimated walk from the entrance to a far end (140 until 2026-12-23: wider chambers)
DIG_ROOM_STIM = 0.6
ROOM_STOP = 0.6             # a growing room is finished once crowding falls under this
ROOM_MIN_CELLS = 120        # chamber cells a growing room has before ROOM_STOP counts
# Grown chambers (phase 10 block 1): a seed blob, then diggers pick wall cells by weight.
GROW_SEED = (5, 3)          # seed blob width and height
GROW_LOBE = 1.0             # how much recent digging next to a cell raises its weight
GROW_EXP = 4                # steepness of the pull toward the planned ellipse (3 in the sheet: galleries only 3:1)
GROW_DECAY = 0.985          # dig marks fade by this per dig
GALLERY_DEPTH = 45          # a seed above this many rows below the surface grows a gallery
GALLERY_HALF = ((36, 50), (3.0, 4.0))   # half width and half height ranges, long and flat
HALL_HALF = ((14, 19), (8.0, 10.0))     # rounder brood hall, deeper
PANTRY_N = 15               # born workers before the pantry is planned
PANTRY_HALF = (12, 3.0)     # half size of the pantry chamber
SMALL_HALF = (8, 3.5)       # half size of the small pupa room
PUPA_ROOM_CELLS = 90        # target cells of the small room for pupae in a young nest
DIG_FACES = 3
PILE_CAP = 12               # brood items per pile before nurses use the next chamber

# Queen death and the end of a colony (phase 3 block 5).
QUEEN_LIFE_D = (365.0, 730.0)   # owner: raise later when more is going on
HEIR_AFTER_D = 1.0         # colony days between the queen's death and the takeover (overnight)
END_S = 3600.0              # sim s the end card shows
HISTORY_MAX = 100           # colonies kept in colonies.jsonl

# Deaths from each individual's state, with chances (phase 3 block 6). Days are colony
# days; a rate is the chance per day as in brood.chance. Planner values, block 7 tunes.
LARVA_STARVE_D = 6.0        # days from fed to fully hungry, a larva
LARVA_SATED_D = 1.0         # days of feeding that take a larva's hunger from 1 to 0
LARVA_DIE_D = 1.0           # larva death rate at hunger 1
LARVA_DANGER = 0.5          # larval hunger from which a death chance starts; fed first
LARVA_FOOD_BACK = 0.004     # food (or reserve) back from a starved larva
BROOD_NEGLECT_D = 4.0       # days untended to full neglect, eggs and pupae
BROOD_ROT_D = 0.5           # egg or pupa death rate at full neglect
QUEEN_UPKEEP_D = 0.002      # the queen's reserve cost per base day (LIFE_DAY_BASE)
QUEEN_LOW = 0.1             # reserve below which the queen may starve
FOOD_SPARE = 0.2            # colony food kept back before the queen is fed (block 7)
BROOD_PER_NURSE = 8         # brood items per nurse before the queen pauses laying
COLONY_MAX = 120            # safety limit, workers plus brood: laying stops, nothing is lost
QUEEN_DIE_D = 0.2           # queen death rate at reserve 0
WORKER_HUNGRY = 0.7         # worker hunger from which death is possible
WORKER_DIE_D = 1.0          # worker death rate at hunger 1 (then certain)

# Camera (phase 4 block 1). Frame pixels; whole zoom steps.
CAM_ZOOM_MAX = 4
CAM_IDLE_S = 30.0        # back to auto after this long without a touch
CAM_EASE_S = 0.5         # time constant of the ease toward the target
CAM_STEP_S = 0.3         # while easing back, the zoom moves one step this often
CAM_PINCH_STEP = 1.4     # pinch growth for one zoom step up (1/1.4 for one down)

# Auto director events: kind -> (weight, decay in sim s, zoom). Later phases add kinds here.
CAM_EVENTS = {
    "arrive": (10.0, 120.0, 2),
    "lay": (4.0, 60.0, 3),
    "hatch": (6.0, 90.0, 3),
    "prey": (7.0, 60.0, 2),
    "dig": (2.0, 60.0, 3),
    "refuse": (3.0, 60.0, 2),
    "end": (100.0, 3600.0, 1),
    "drop": (8.0, 60.0, 2),
    "trail": (5.0, 90.0, 2),
    "rain": (9.0, 120.0, 2),
    "storm": (12.0, 180.0, 1),    # wide: the whole sky and farm
    "wind": (6.0, 90.0, 2),
    "plug": (9.0, 120.0, 3),
    "unplug": (6.0, 90.0, 3),
    "share": (4.0, 60.0, 3),
    "feed": (3.0, 60.0, 2),
    "home": (3.0, 60.0, 2),
    "exit": (6.0, 90.0, 2),
    "aphids": (3.0, 60.0, 3),
    "drink": (3.0, 60.0, 3),      # phase 17 block 1
    "flood": (11.0, 120.0, 3),    # phase 17 block 2, provisional overnight
    "hollow": (11.0, 120.0, 3),   # phase 18 block 1: a break-in, provisional overnight
    "spider": (8.0, 90.0, 3),     # phase 16 block 1, provisional overnight
    "creature": (5.0, 90.0, 3),   # phase 11 block 3, provisional overnight
    "chase": (5.0, 60.0, 3),
    "raid": (11.0, 60.0, 3),      # phase 16 block 2: the spider's first leap
    "hunt": (9.0, 90.0, 3),       # phase 16 block 3: the third ant on a big prey
    "felled": (7.0, 60.0, 3),     # it is dead
    "beetle": (9.0, 90.0, 3),     # phase 16 block 4: it starts to dig
    "breakin": (12.0, 60.0, 3),   # it reaches the room
    "worm": (7.0, 90.0, 3),       # phase 18 block 2: a third of its way dug, provisional overnight
    "swarm": (11.0, 180.0, 2),    # phase 15 block 1: the flight day
    "pair": (10.0, 60.0, 3),
    "return": (10.5, 90.0, 3),     # phase 15 block 3: a queen joins the nest
    "heir": (9.0, 90.0, 3),        # phase 15 block 4: she takes over
}
CAM_EVENTS_MAX = 24
CAM_MERGE_CELLS = 24     # same kind this close in cells, on both axes, is one event
CAM_PREEMPT = ("end", "arrive", "drop", "storm", "hatch", "raid", "breakin",
               "swarm", "spider", "beetle")   # cut in without waiting for the hold

# The auto director (sim s unless noted)
CAM_HOLD_S = 20.0        # a shot lasts at least this
CAM_WIDE_S = 30.0        # a wide shot lasts at least this
CAM_WIDE_EVERY = 3       # close-ups between wide shots
CAM_MIN_SCORE = 1.0
CAM_REPEAT_S = 300.0     # a kind shot this recently scores CAM_REPEAT_K times as much
CAM_REPEAT_K = 0.25
CAM_DIRECT_S = 0.5       # sim s between director steps
CAM_FOLLOW_BOX = 0.5     # middle part of the view a followed ant may move in
CAM_FOLLOW_ZOOM = 3      # following one ant with a caption (phase 13)
CAM_FOLLOW_S = (60.0, 120.0)
CAM_FOLLOW_FIRST_S = 120.0   # no follow this soon after a start
CAM_FOLLOW_GAP_S = 600.0     # nor this soon after the last one ended
CAM_FOLLOW_ANT_BOX = 0.2     # recentre when the followed ant leaves this middle part
CAM_FOLLOW_REST_S = 12.0     # a resting ant ends the follow after this long
CAM_FOLLOW_LOST_S = 4.0      # a dead ant's place is held this long
CAM_FOLLOW_CUT = ("end", "arrive", "drop", "storm", "spider", "raid", "beetle", "breakin",
                  "swarm")   # the only cuts into a follow

# The event sign (owner, 2027-01-02), sim s
SIGN_QUIET_S = 600.0         # a threat this near: the first, quiet hint
SIGN_CLOSE_S = 180.0         # ... and the clear one
SIGN_LOOK_S = 1.0            # between two looks at the colony
SIGN_FLASH_S = 180.0         # a sudden event stays on the board this long
NEWS_MAX = 40                # news kept in the save
NEWS_ROWS = 6                # ... and shown on the list
CAPTION_MIN_S = 2.0          # a caption stays at least this long
CAPTIONS_MAX = 32            # cached caption surfaces

# Rounded edges (phase 4 block 3): the ground is drawn at 2 px per cell from an edge layer.
EDGE_LINE = True         # option D: a darker wall line on the tunnel side; False gives option C
EDGE_TILE = 16           # tile side in cells (1200x360 is 75 by 23 tiles, the last row 8 cells)
EDGE_PAD = 3             # cells of context read around a tile
EDGE_FULL = 60           # more tiles than this at once: one full build instead

# Weather (phase 7 block 1): simulated weather on the sky clock, deterministic from seed and date.
WEATHER_STATES = ("clear", "cloudy", "rain", "wind")
WEATHER_START = {"clear": 0.5, "cloudy": 0.3, "wind": 0.2}   # state at local midnight, never rain
WEATHER_NEXT = {                 # next-state weights; rain only ever follows cloudy
    "clear": {"cloudy": 0.65, "wind": 0.35},
    "cloudy": {"rain": 0.45, "clear": 0.4, "wind": 0.15},
    "rain": {"cloudy": 0.75, "wind": 0.25},
    "wind": {"clear": 0.5, "cloudy": 0.5},
}
WEATHER_DUR_H = {"clear": (1.0, 5.0), "cloudy": (1.0, 3.0),   # segment length in hours
                 "rain": (0.3, 1.5), "wind": (0.5, 2.0)}
WEATHER_STRENGTH = {"rain": (0.3, 1.0), "wind": (0.5, 1.0)}   # other states 0
WEATHER_LOOK = {"clear": (0.2, 0.0), "cloudy": (0.75, 0.25),  # (cloud cover, gloom)
                "rain": (1.0, 0.7), "wind": (0.45, 0.1)}
WEATHER_EASE_S = 600.0     # sky-clock s for a full 0 to 1 change of cover, gloom, rain, wind
PRE_RAIN_S = 1200.0        # clouds thicken and darken this long before rain
WET_UP_S = 1800.0          # full rain soaks the soil in this long
WET_DRY_S = 10800.0        # soil dries from 1 to 0 in this long
WEATHER_FIXED_STRENGTH = {"rain": 0.8, "wind": 1.0}   # strength under --weather
# Live weather (phase 7 block 4): Open-Meteo samples mapped onto the four states
LIVE_STALE_S = 2400.0      # wall s without a good sample before the simulated weather returns
LIVE_SKEW_S = 900.0        # a sample up to this far in the future still counts (clock skew)
LIVE_CLOUDY_PCT = 60       # cloud cover percent that reads as cloudy
LIVE_WIND_KMH = 30.0       # mean wind for the wind state
LIVE_GUST_KMH = 45.0       # or gusts this strong
# Warmth (phase 10 block 2): the air and the sun send brood up to a warm gallery and back
WARM_C = 20.0              # warm turns on at this air temperature (C) with sun >= WARM_SUN
COOL_C = 15.0              # and off below this
WARM_SUN = 0.5             # sun strength (daylight x clear sky) that warms the nest
NIGHT_SUN = 0.15           # warm turns off under this
TEMP_MONTH_C = (2.0, 3.0, 6.0, 10.0, 14.0, 17.0, 19.0, 19.0, 16.0, 11.0, 6.0, 3.0)  # mid-latitude north, Jan to Dec
TEMP_DAY_AMP = 5.0         # day swing: low near 05:00, high near 15:00
TEMP_DAY_JITTER = (-3.0, 3.0)   # a seeded offset per day
TEMP_RAIN_DROP = 3.0       # degrees off at full rain
TEMP_LAT = 50.0            # latitude when none is known
HOME_MOVE_N = 20           # workers before the queen can move her pile deeper
HOME_DEEPER = 15           # a hall must lie this many rows below the home floor
HOME_MOVE_MAX_S = 600.0    # the queen gives up a move after this long
CARRY_MAX = 3              # eggs and larvae carried at once
WARM_ROWS = 45             # a warm gallery tops within this many rows of the surface
WARM_CAP = 12              # brood items on the warm room, in flight counted
LIVE_THUNDER = (95, 96, 99)
LIVE_DRIZZLE = (51, 53, 55, 56, 57)
LIVE_CLOUDY_CODES = (2, 3, 45, 48, 71, 73, 75, 77, 85, 86)   # fog and snow show as cloudy
WIND_SLANT = 0.5           # screen px sideways per px fallen at wind 1

# Rain drops and wet soil (phase 7 block 1, looks A)
RAIN_DROPS_MAX = 90
RAIN_FALL_PX_S = 300.0     # screen px a real second
RAIN_DROP = (1, 4)         # drop w, h in screen px
WET_DARK = {"grass": 0.30, "topsoil": 0.30, "spoil": 0.30}   # darkening at wet 1; dirt, clay stay
WET_STEPS = 4              # wetness steps for the colour table

# Rain shelter and the storm plug (phase 7 block 2; rain is the eased weather rain, 0 to 1)
WASH_RAIN = 0.2             # eased rain from which the spoil mound washes (as SHELTER_RAIN)
WASH_S = 15.0               # sim s of full rain per moved grain; rain 0.5 takes 30 s
STEP_MAX = 2                # an ant keeps the floor pose beside a step this many rows tall or less
RELAX_MAX = 8               # spoil grains per sim s that slide off a 2-row step (the mound relaxes)
SLIDE_STEP = 2              # a grain slides to a neighbour whose landing cell is this many rows lower
SHELTER_RAIN = 0.2          # eased rain at which the shelter starts; drops show from about here
SHELTER_END_RAIN = 0.1      # the shelter ends below this; the gap stops flicker
SHELTER_MAX_S = 5400.0      # sim s one shelter may last: fast-forward and --weather rain
                            # hold rain far longer than the colony can wait
SHELTER_BRAVE_HUNGER = 0.7  # a worker this hungry with the store below one meal ends it
STORM_AT = 0.7              # rain strength from which rain is a storm
PLUG_RAIN = 0.5             # eased rain at which a storm plug starts
PLUG_ANTS = 2               # workers that plug and unplug the entrance
PLUG_HOLD_S = 120.0         # sim s after the shelter ends before the plug is opened
WIND_EVENT_AT = 0.8         # wind for a strong-wind director event

# Blended terrain (phase 4 block 4): solid materials merge with a wobbling line, as in Terraria.
BLEND_WARP = 1.5         # edge wobble in cells (noise amplitudes 2.2 and 0.8 px)
BLEND_OUTLINE = 0.72     # colour factor on the harder side where two solid materials meet
BLEND_RIM = 0.8          # colour factor on solid pixels touching open space (not grass)
BLEND_STONE_HI = 1.18    # colour factor on stone with a non-stone pixel above

# Plants on a back layer (phase 8 block 2, option D: true scale). Counts per 400 columns;
# sizes in cells (a cell is 2 frame px); all from the world seed, nothing is saved.
PLANT_CLUMPS_PER_400 = 11     # grass clumps, one per stratified slot
PLANT_CLUMP_BLADES = (2, 5)   # blades in a clump
PLANT_BLADE_W = (3, 9)        # clump blade width at the base
PLANT_BLADE_H = (60, 130)     # clump blade height
PLANT_TUFTS_PER_400 = 22      # short thin tufts
PLANT_TUFT_H = (4, 12)        # tuft blade height
PLANT_LOW_PER_400 = 3         # clover patches and dandelion leaf rosettes
PLANT_EDGE = 6                # no roots this close to the world's sides
# Shrubs (phase 11 block 1; values provisional overnight, see docs/owner-review.md).
SHRUBS_PER_400 = 1.25         # 4 on 1200 columns
SHRUB_GAP = 160               # columns between shrub bases
SHRUB_BUSH_H = (150, 210)     # frame px, base to top leaf
SHRUB_SAPLING_H = (240, 320)
SHRUB_TWIGS_H = (130, 190)
SHRUB_ROOT_DEPTH = (50, 90)   # frame px down
SHRUB_ROOT_SPREAD = (60, 100) # frame px half width
SHRUB_ROOTS = (6, 10)         # main roots

# Aphids and climbing (phase 11 block 2; provisional overnight, see docs/owner-review.md)
APHID_CLUSTERS = 6            # per 1200 columns, on blades and shrub stems
APHID_N = (5, 9)              # aphids in a cluster
APHID_AT = (0.45, 0.8)        # cluster height as a share of the stem length
APHID_DEW_MAX = 4             # honeydew loads a cluster holds
APHID_DEW_S = 240.0           # sim s for one load to come back
CLIMB_P = 0.04                # chance per stem visit that a searcher climbs
CLIMB_SPEED = 6.0             # frame px per sim s (half a walker's 12)
CLIMB_TO = (0.3, 0.9)         # share of the stem length a climber on a bare stem goes up
CLIMB_WAIT_S = (2.0, 6.0)     # sim s at the top before coming down
MILK_S = 6.0                  # sim s to stroke the aphids for one load

# Passing creatures (phase 11 block 3; numbers provisional overnight, owner-review.md).
CREATURES_ON = True
CREATURE_GAP_S = (900.0, 1800.0)    # sim s between two creatures (2 to 4 per real hour)
CREATURE_FIRST_S = (300.0, 900.0)   # before the first after a start or load
# kind: weight, speed (cells per sim s; ladybird: ground speed), walk distance in cells
CREATURE_KINDS = {
    "springtail": {"w": 0.35, "speed": 4.0, "dist": (40, 120)},
    "woodlouse": {"w": 0.25, "speed": 0.8, "dist": (30, 80)},
    "ladybird": {"w": 0.2, "speed": 1.0, "dist": (10, 30)},
    "beetle": {"w": 0.2, "speed": 9.0, "dist": (150, 400)},
}
SPRINGTAIL_REST_S = (1.0, 4.0)
SPRINGTAIL_HOP = (3, 8)             # cells per hop
SPRINGTAIL_HOP_PX = 10              # frame px peak of a hop
SPRINGTAIL_TOUCH = 2                # cells
SPRINGTAIL_CATCH_P = 0.5
LADYBIRD_STAY_S = (120.0, 300.0)
LADYBIRD_FLY_S = 2.0
LADYBIRD_CLIMB_PX = 4.0             # frame px per sim s up a stem
LADYBIRD_FLY_PX = 20.0              # frame px per sim s in flight
BEETLE_AVOID = 6                    # cells ahead of a beetle where a searcher turns
CREATURE_WIDTHS = {"springtail": 9, "woodlouse": 25, "ladybird": 16, "beetle": 32}  # frame px

# The hunting spider's look and gait (phase 16 block 1, look A of the demo), frame px.
# hips: x from the body centre, front to back; feet: where each foot rests; thigh and shin:
# leg parts; ride: hip height over the ground; step: body travel per swing; hip_row and
# centre: the body grid's row and column at the hip point.
SPIDER_LOOK = {"hips": (6, 4, 1, -1), "feet": (21, 11, -8, -17), "thigh": 13, "shin": 16,
               "ride": 6, "step": 9.0, "lift": 5.0, "hip_row": 5, "centre": 12}
GAIT_SWING_S = 0.22      # a foot swings at least this fast, real s
GAIT_REACH = 0.85          # a foot lands within this share of thigh plus shin from its hip
GAIT_SPOT_SCAN = 40        # px searched for a landing place (past a 12 cell mouth)
GAIT_NEED = 0.45         # a group steps once a foot is this share of a step from its place
GAIT_EASE_S = 0.12       # body height and tilt follow the ground over this
GAIT_TILT_MAX = 30.0     # degrees
GAIT_TILT_STEP = 7.5
GAIT_LEAP_PX = 7.0           # height of a leap

# The hunting spider (phase 16 block 1: it only walks); every number provisional (overnight).
SPIDER_ON = True
SPIDER_MIN_WORKERS = 40
SPIDER_FIRST_S = (3600.0, 10800.0)    # sim s before the first after a start or load
SPIDER_GAP_S = (18000.0, 36000.0)   # sim s between two visits
SPIDER_SPEED = (10.0, 16.0)         # cells per sim s, a new one for each run
SPIDER_RUN_S = (1.5, 4.0)
SPIDER_STOP_S = (1.0, 6.0)
SPIDER_EDGE = 30                    # cells past the world's edge where it starts and ends
SPIDER_NEAR = 60                    # cells from the entrance where the camera is told
SPIDER_AVOID = 14                   # cells ahead where a searcher turns (front feet reach 11)
SPIDER_MIX = 0x5B1D

# Hunting (phase 16 block 2); every number provisional (overnight).
SPIDER_SEE = 40                     # cells on either side in which it picks prey
SPIDER_LOOK_S = 0.5
SPIDER_STALK_SPEED = 5.0            # cells per sim s
SPIDER_STALK_S = 8.0
SPIDER_LEAP = 13                    # cells from the prey where it leaps
SPIDER_LEAP_S = 0.33
SPIDER_CATCH_P = 0.4
SPIDER_LEAPS_MAX = 3
SPIDER_KILLS_MAX = 2
SPIDER_EAT_S = (12.0, 25.0)
SPIDER_REST_S = (8.0, 20.0)         # before it looks for prey again
SPIDER_STRIKE_S = 5.0               # how often it strikes back at a biter

# The alarm (phase 16 block 2); every number provisional (overnight).
ALARM_R0 = 8.0                      # cells: a new puff's reach
ALARM_GROW = 3.0                    # cells per sim s
ALARM_R = 30.0
ALARM_HALF_S = 12.0                 # its strength halves in this
ALARM_FLOOR = 0.05                  # a weaker puff is gone
ALARM_SENSE = 0.15
ALARM_RELAY = 0.6                   # an ant's own puff, times what it sensed
ALARM_APART = 8.0                   # no new puff this near a young one
ALARM_YOUNG_S = 5.0
ALARM_MAX = 12
ALARM_CHECK_S = 0.5
ALARM_DEPTH = 12                    # rows under the surface an ant still senses it
ALARM_RUN_S = (6.0, 15.0)
ALARM_PACE = 1.8
ALARM_TURN_S = 0.6

# Big prey (phase 16 block 3); every number provisional (overnight). The table is BIG_PREY.
BIG_ON = True
BIG_MIN_WORKERS = 25
BIG_FIRST_S = (1800.0, 5400.0)      # sim s before the first after a start or load
BIG_GAP_S = (5400.0, 10800.0)       # sim s between two
BIG_NEAR = 30                       # cells from the entrance it keeps at least when it comes
BIG_STAY_S = 1200.0                 # sim s after which it digs in, unless bitten
BIG_DIG_S = 6.0                     # sim s to come up and to dig in
BIG_WET_S = 3600.0                  # sim s after rain in which a worm may come
BIG_MIX = 0xB169
BIG_FOES = 10                       # ants biting at once
BIG_GRIP_P = 0.7                    # an ant passing by grabs on, one roll per ant and prey
BIG_GRIP_S = 180.0
BIG_BITE = 0.006                    # life per biting ant and sim s
BIG_HEAL = 0.012                    # life back per sim s
BIG_HOLD_S = 45.0                   # sim s after the last bite before it crawls on
BIG_THRASH_S = 4.0
BIG_THRASH_P = 0.5                  # chance it throws one biter off
BIG_SLOTS = (1.0, -1.0, 0.6, -0.6, 0.2, -0.2, 0.8, -0.8, 0.4, -0.4)    # shares of half
BIG_THROW = (4, 9)                  # cells outside the body where a thrown ant lands
BIG_ALONE_S = 3.0                   # biting this long with too few, an ant fetches help
BIG_ENOUGH = 6
BIG_REPORT_S = 6.0                  # sim s between two ants leaving for help

# Defence against the spider (phase 16 block 2); every number provisional (overnight).
ATTACK_P_OLD = 0.6                  # an ant of DIG_AGE_D or more attacks with this chance
ATTACK_P = 0.25
ATTACK_MAX = 10
ATTACK_S = 25.0
ATTACK_SLOTS = (6, -6, 9, -9, 3, -3, 12, -12, 15, -15)     # columns from the spider
ATTACK_LEAVE = 20                   # a fleeing spider farther than this is let go
BITE_REACH = 10                     # columns
BITE_ROWS = 4
BITE_NERVE = 0.03                   # per biting ant and sim s
BITE_FRAME_S = 0.3                  # a biting ant's frame flips this often
SPIDER_TURN_S = 0.6
SPIDER_FLEE_SPEED = 16.0            # cells per sim s
SPIDER_STRIKE_P = 0.25

# Wind (phase 11 block 4); every number provisional (overnight, owner review)
PUDDLE_W = (4, 24)           # phase 17 block 1: width of a dip that holds water, columns
PUDDLE_FROM = 0.4            # soil wetness at and below which the dips are dry
PUDDLE_FULL = 0.9            # and from which they are full
PUDDLE_STEPS = 6
PUDDLE_WASTE = 3             # waste items on a dip that keep it dry
DEW_MIX = 0xD0E5
DEW_STEPS = 4
DEW_LOW_P = 0.6              # share of tufts with a drop an ant reaches
DEW_LOW_PX = (4, 8)          # its height up the blade, frame px
THIRST_S = 864.0             # sim s from not thirsty to fully thirsty
DRINK_AT = 0.4               # thirst from which an ant at water drinks
SIP_S = (4.0, 10.0)          # sim s of a drink, longer the thirstier
SIP_GAP = 4                  # columns between two ants drinking above ground
SIP_EVENT_S = 60.0           # at most one camera event in this long
DEW_DRY_ELEV = 12.0          # phase 17 block 1: the dew is gone once the sun is this high
DEW_COVER = 0.6              # more cloud than this and no dew forms
DEW_FORM_S = 7200.0          # sim s from dry to full dew
DEW_DRY_S = 7200.0           # sim s from full dew to dry
SWAY_MIN = 0.3                      # wind from which plants sway; under it they draw as today
SWAY_WIND_STEP = 0.25               # the wind is rounded to this for the sway frames
SWAY_FRAMES = 4                     # cached flora frames in a sway cycle
SWAY_STEP_S = 0.4                   # real s per sway frame
SWAY_PX = 6.0                       # blade tip lean at wind 1, frame px
SWAY_SHRUB_K = 0.5                  # shrubs sway this share of a blade
DRIFT_MIN = 0.5                     # wind from which leaves and fluff drift
DRIFT_MAX = 8                       # in the air at once
DRIFT_STEP_S = 0.3                  # real s between two leaf moves; provisional overnight, phase 11 block 5 (0.2 gave draw2 +28 percent in wind, 0.3 +15)
DRIFT_GAP_S = 2.4                   # real s between two at wind 1 (times 0.5 to 1.5, over wind)
FLUFF_SHARE = 0.33                  # share of drifting things that are seed fluff
LEAF_PX_S = (22.0, 5.0)             # frame px per real s at wind 1: east, down
FLUFF_PX_S = (30.0, 1.5)
LEAF_STAY_S = 40.0                  # a settled leaf stays, then fades
LEAF_FADE_S = 20.0
SETTLED_MAX = 12


# World traits (phase 11 block 6, provisional overnight): each world rolls these once from its seed
TRAITS_ON = True
TRAIT_EXIT_WEIGHTS = (1, 3, 3, 2)   # weights for 0, 1, 2, 3 extra entrances
TRAIT_EXIT_FIRST = (30, 60)         # born workers when the first entrance opens
TRAIT_EXIT_STEP = (10, 25)          # born workers between entrances
TRAIT_CLIMB_P = (0.02, 0.06)        # searcher climb chance per stem visit
TRAIT_FOLLOW_CLIMB = (0.4, 1.0)     # trail follower climb chance per stem visit
TRAIT_PANTRY_BASE = (4, 7)          # pantry heap bottom row
TRAIT_PANTRY_HW = (10, 14)          # pantry half width
TRAIT_GALLERY_DEPTH = (30, 60)      # rows below the surface where halls turn to galleries
TRAIT_GROW_EXP = (3.5, 5.0)         # steepness of the pull toward the planned ellipse
# phase 11 block 7, provisional overnight
TRAIT_LAY_PACE = (0.85, 1.2)        # times the open-colony laying interval
TRAIT_SCOUT_P = (0.08, 0.18)        # chance a trip is a scout trip
TRAIT_TRIP_LEN = (0.85, 1.2)        # times the search time of a trip
TRAIT_KEEN_SHARE = (0.2, 0.4)       # share of hatched workers that are keen diggers

# phase 12 block 1, worker poses (draw only, provisional overnight)
POSE_CHECK_S = 0.5        # s between looks for ants that start a pose
POSE_MAX = 4              # animated poses at once (a groom counts 2)
POSE_RATE = 1 / 30        # per s, per standing eligible ant
POSE_KIND_W = (("idle", 3), ("clean", 2))
POSE_LOW_P = 0.15         # per check, a resting floor ant settles low
POSE_LOW_MAX = 6          # low rests at once
POSE_LOW_S = (8.0, 30.0)  # s a low rest lasts
GROOM_CELLS = 9           # farthest columns apart for a groom pair
GROOM_P = 0.05            # per check, a resting floor ant with a partner starts grooming
POSE_MARGIN_PX = 16       # frame px around the view where poses may start

# phase 12 block 3, surface (provisional overnight)
SP_CROUCH_S = 0.4         # s before its hop that a resting springtail crouches
LB_OPEN_S = 0.5           # s before it flies that a waiting ladybird opens its wing cases
APHID_SHIFT_MAX = 1       # shifted aphids per cluster
APHID_SHIFT_RATE = 1 / 8  # per s, per cluster in view, an aphid shifts a pixel
APHID_SHIFT_S = (1.0, 2.0)  # s a shift lasts

# phase 12 block 2, queen and brood (provisional overnight)
EMERGE_S = 6.0            # sim s a new worker stands still while it comes out of its cocoon
HATCH_CAM_S = 900.0       # sim s between hatch events for the director
QPOSE_RATE = 1 / 40       # per s, a resting queen starts cleaning her antenna
NURSE_CELLS = 6           # farthest columns ahead of a callow for a nurse that tears the silk

# Snow and leaves (phase 14 block 3)
SNOW_PX = (3, 7)              # snow depth per column, frame px
SNOW_STEP_P = 0.35            # chance per column that the depth steps by one
FLAKE_FALL_PX_S = 40.0        # screen px a real second
FLAKE_WIND_PX_S = 30.0        # sideways px a real second at wind 1
FLAKE_SIZE = 2
FLAKE_SWAY_PX_S = 8.0         # a flake's own side to side drift
FALLEN_PER_400 = 30           # lying autumn leaves per 400 columns
FALLEN_PX = (6, 3)            # a lying leaf, frame px (option B)
LEAF_FALL_GAP_S = 8.0         # real s between two falling leaves from the shrubs

# Season look (phase 14 block 2)
FLOWERS_PER_400 = 30          # spring flowers per 400 columns
FLOWER_H = (6, 26)            # stalk length, frame px
FLOWER_WHITE = 0.6            # share of white flowers, the rest yellow

# Seasons (phase 14 block 1)
SEASONS_ON = True
SEASON_DAYS = (("spring", 82), ("summer", 148), ("autumn", 86), ("winter", 49))  # colony days
SEASON_START_D = 82.0       # day of the year at colony time 0: the first day of summer
LAY_STOP_D = 30.0           # laying stops and larvae are held this long before winter
WINTER_PACE = 0.1           # hunger, ageing and brood run at this share in winter
WINTER_REST = 6.0           # rests are this many times longer in winter

# The beetle's burrow (phase 16 block 4)
BURROW_R = 3                        # cells: radius of the disc it digs
BURROW_LEN = (12, 80)               # cells from the surface to the break-in
BURROW_NEAR = (12, 110)             # columns from the entrance where it may start
BURROW_ANGLE = (35, 70)             # degrees below the ground
BURROW_HEAP = 14                    # cells that come out as grains
BURROW_GAP_S = 6.0                  # sim s between two packed cells
BURROW_STIM = 0.6                   # dig stimulus while a cell is offered
BURROW_OPEN_S = 3600.0              # sim s after which it closes by itself

# The digging beetle (phase 16 block 4)
BEETLE_ON = True
BEETLE_MIN_WORKERS = 50
BEETLE_FIRST_S = (10800.0, 25200.0)  # sim s before the first after a start or load
BEETLE_GAP_S = (43200.0, 86400.0)    # sim s between two visits
BEETLE_TRIES = 40                    # lines tried, one a sim second
BEETLE_RETRY_S = 1800.0              # wait when none of them fits
BEETLE_MIX = 0xBEE7
BEETLE_LEN = 15                      # cells
BEETLE_SPEED = 9.0                   # cells per sim s on the grass
BEETLE_DIG = 1.0                     # cells per sim s through soft soil
BEETLE_BITE_S = 1.5                  # it digs in bites
BEETLE_CRAWL = 3.0                   # cells per sim s in the room
BEETLE_FLEE_SPEED = 12.0
BEETLE_STAY_S = 90.0
BEETLE_KILLS_MAX = 1
BEETLE_BROOD_MAX = 3
BEETLE_EAT_S = 15.0
BEETLE_STRIKE_S = 8.0
BEETLE_STRIKE_P = 0.25
BEETLE_PUFF_S = 10.0                 # alarm scent at its head this often inside
BEETLE_BITE_NERVE = 0.01             # per biting ant and sim s
BEETLE_FIGHT_S = 60.0                # an ant gives up after this
BEETLE_FEAR = 40                     # rows below its room in which brood is carried off
BEETLE_CARRIERS = 8

# The flight day (phase 15 block 1); every number provisional (overnight). Times are sim s.
# Winged brood (phase 15 block 2, all numbers provisional)
WINGED_ON = True
WINGED_MIN_WORKERS = 50
WINGED_FOOD = 1.5                   # colony food needed to choose a larva
WINGED_SHARE = 0.22                 # winged ants a year per born worker ...
WINGED_MAX = 24                     # ... at most
WINGED_GAP_D = 2.0                  # colony days between two choices
WINGED_CHECK_S = 60
WINGED_LARVA_D = {"queen": 24.0, "male": 18.0}
WINGED_EATS = {"queen": 3, "male": 1}
WINGED_ROAM_P = 0.05                # chance of another room when a rest is over
WINGED_DEMO = (3, 5)                # --winged: queens, males waiting at once

FLIGHT_ON = True
FLIGHT_FROM_D = 40              # colony day of summer from which the flight may start
FLIGHT_DAY = 0.8                # daylight needed (0 to 1, clouds not counted)
FLIGHT_LATE_D = 70                  # summer day from which winged brood no longer holds it
FLIGHT_WAIT_S = (600.0, 5400.0)     # of allowed time before it starts
FLIGHT_MIX = 0xF1E5
FLIGHT_QUEENS = (5, 8)
FLIGHT_MALES = (10, 16)
FLIGHT_GUESTS = (12, 18)        # males from elsewhere
FLIGHT_OUT_S = (4.0, 9.0)       # between two coming out
FLIGHT_LOST_S = 240.0           # still in the nest after this: taken away
FLIGHT_DEMO_GAP_S = 10.0        # --flight: from one flight to the next
FLIGHT_STEMS = 3
FLIGHT_STEM_MIN = 100           # px long a stem must be
FLIGHT_NEAR = 75                # columns from the entrance a stem may stand
FLIGHT_PERCH = (50.0, 110.0)    # px up a blade a queen takes off from
FLIGHT_BEAT_S = (3.0, 6.0)      # beating her wings before take-off
FLIGHT_SPEED = (24.0, 34.0)     # px a sim s
FLIGHT_BOX = (160, (60, 210))   # px to each side of the entrance, px up from the surface
FLIGHT_SWARM_UP = 60            # rows above the surface the camera looks at the swarm
FLIGHT_GUEST_S = (2.0, 5.0)
FLIGHT_COURT_S = (15.0, 40.0)
FLIGHT_MATE_S = (8.0, 14.0)
FLIGHT_QUEEN_S = 150.0          # in the air without a mate: she leaves
FLIGHT_MALE_S = (90.0, 180.0)
FLIGHT_MAX_S = 900.0
FLIGHT_BEAT_FPS = 12            # wing beat frames a second (drawing)

# Queens that come back (phase 15 block 3)
RETURN_MAX = 2                      # queens that come back per flight
EXTRA_QUEENS_MAX = 3                # extra queens living at once
RETURN_NEAR = (8, 20)               # columns past the keep where she lands
RETURN_RESERVE = 0.7                # her reserve on arrival, so nurses come soon
COURT_EXTRA = 2                     # tenders by an extra queen

# Controlled flooding (phase 17 block 2), all provisional overnight
FLOOD_WORKERS = 50                  # born workers a colony needs
FLOOD_DEMO_WORKERS = 20             # with --flood
FLOOD_RAIN_S = 3600                 # s of full rain that fill the soil
FLOOD_DRY = 0.5                     # lost per dry second
FLOOD_SHARE = 0.10                  # most of the room cells under water
FLOOD_MIN_ROWS = 2                  # fewer rows: no flood
FLOOD_WET = 2                       # rows the water takes without waiting for queen and brood
FLOOD_ROW_S = 90                    # sim s per row
FLOOD_WAIT_S = 900                  # blocked this long: it soaks away
FLOOD_STAND_S = (900, 3600)         # least and most sim s it stands
FLOOD_SOAK_S = 7200                 # sim s to soak away
FLOOD_TRY_S = 60                    # sim s between looks whether one starts
FLOOD_CARRIERS = 4                  # ants carrying brood out

# Old hollows (phase 18 block 1), all provisional overnight
HOLLOWS_ON = True                     # new worlds get them
HOLLOW_N = (0, 5)                     # hollows of a world
HOLLOW_KINDS = ("root", "burrow", "cave")
HOLLOW_NEAR = 120                     # columns from the queen's landing column, at most
HOLLOW_DEPTH = (30, 70)               # rows under the surface for the middle; no cell above 30
HOLLOW_GAP = 12                       # columns or rows between two hollows
HOLLOW_TRIES = 40                     # places tried for one
HOLLOW_SEEDS = (2, 4)
HOLLOW_MIX = 0x401E
HOLLOW_EXPLORERS = 4
HOLLOW_EXPLORE_S = (40.0, 80.0)
HOLLOW_LOOK_S = (1.5, 5.0)
HOLLOW_AGAIN_S = 60.0                 # sim s before one more ant goes for the seeds
HOLLOW_ROOM_CELLS, HOLLOW_ROOM_COLS = 90, 14     # smaller opened hollows stay plain holes

# The earthworm in the soil (phase 18 block 2), all provisional overnight
WORMS_ON = True                       # new worlds get them
WORM_MIX = 0x3041
WORM_FIRST_S = (7200.0, 21600.0)      # sim s before the first after a start or load
WORM_GAP_S = (43200.0, 86400.0)       # sim s between two visits
WORM_TRIES, WORM_RETRY_S = 60, 1800.0  # routes tried, one a sim second
WORM_NEAR = 90                        # columns from the entrance of the highest point of a route
WORM_DEPTH = (35, 105)                # rows under the surface of that point
WORM_SPAN = (50, 120)                 # columns from there to where it comes from and goes to
WORM_LEVEL = 60                       # columns, at most, it goes level beside the nest
WORM_TOP = 25                         # rows under the surface that stay whole
WORM_TURN = 0.09                      # radians it can turn per cell
WORM_VISIT_P, WORM_KEPT = 0.5, 3      # aims at the nest; most stumps it may leave
WORM_LEN = 20                         # cells
WORM_DIG, WORM_BITE_S, WORM_BACK = 0.4, 2.0, 1.0  # cells a sim s, bite, cells a sim s back
WORM_STAND_S, WORM_FALL_S, WORM_KEEP = 3600.0, 4.0, 30
WORM_FALL_N = 4                           # cells at once of an opened tunnel
WORM_CHECK_S = 60.0                       # sim s between looks at a finished stump
WORM_DEMO_GAP_S, WORM_DEMO_STAND_S = 30.0, 60.0
