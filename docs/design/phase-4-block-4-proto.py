"""Mockup of terrain looks A (today), B (merged edges + outline), C (dither), phase 4 block 4.
Run: SDL_VIDEODRIVER=dummy python3 docs/design/phase-4-block-4-proto.py FOLDER"""
import sys, json
sys.path.insert(0, '/home/pi/modules')
import numpy as np, pygame
from modules.antfarm import state, palette, edges as E, world as W
from modules.antfarm.render import build_lut
S = (sys.argv[1] if len(sys.argv) > 1 else '.') + '/'   # folder with data/antfarm/save.json; images go here
d = json.load(open(S + 'data/antfarm/save.json'))
w, col, _ = state.restore(d)
cells, shade = w.cells, w.shade
H, Wd = cells.shape
lut = build_lut(palette.WORLD)
sky = np.array(palette.WORLD['sky'], np.uint8)

def paint(mat2, shade2):
    rgb = lut[mat2, shade2].copy()
    rgb[mat2 == W.AIR] = sky
    return rgb

# A: today's look (the edge layer)
mA, sA = E.build(cells, shade)
A = paint(mA, sA)

# B and C: Terraria-style merging between solid materials
rng = np.random.default_rng(7)
def noise(scale, amp):
    g = rng.uniform(-1, 1, (480 // scale + 2, 800 // scale + 2))
    ys = np.arange(480) / scale; xs = np.arange(800) / scale
    y0 = ys.astype(int); x0 = xs.astype(int); fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
    a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; c = g[y0 + 1][:, x0]; e = g[y0 + 1][:, x0 + 1]
    return amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + e * fx) * fy)
wx = noise(5, 2.2) + noise(2, 0.8)          # pixels
wy = noise(5, 2.2) + noise(2, 0.8)
py, px = np.mgrid[0:480, 0:800]
sx = np.clip(((px + wx) // 2).astype(int), 0, Wd - 1)
sy = np.clip(((py + wy) // 2).astype(int), 0, H - 1)
solid = lambda m: (m != W.AIR) & (m != W.TUNNEL) & (m != E.LINE)
warped_m = cells[sy, sx]; warped_s = shade[sy, sx]
use = solid(mA) & solid(warped_m)            # open edges stay exactly as today
mB = np.where(use, warped_m, mA).astype(mA.dtype)
sB = np.where(use, warped_s, sA).astype(sA.dtype)
tex = rng.integers(0, 3, (480, 800)).astype(sA.dtype)   # per-pixel texture variants
sB = np.where(solid(mB) & (mB != W.SPOIL), tex, sB)

def outline(mat):
    rgb = paint(mat, sB).astype(np.int16)
    s = solid(mat)
    # a darker rim on the "harder" side where two solid materials meet
    hard = {W.STONE: 5, W.CLAY: 4, W.DIRT: 3, W.TOPSOIL: 2, W.SPOIL: 1, W.GRASS: 0}
    rank = np.zeros_like(mat, dtype=np.int8)
    for k, v in hard.items(): rank[mat == k] = v
    edge = np.zeros(mat.shape, bool)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        nb = np.roll(np.roll(mat, dy, 0), dx, 1); nr = np.roll(np.roll(rank, dy, 0), dx, 1)
        edge |= s & solid(nb) & (nb != mat) & (rank > nr)
    rgb[edge] = rgb[edge] * 0.72
    # a soft dark rim on soil touching open space, and a highlight on stone tops
    openn = ~s
    rim = np.zeros(mat.shape, bool)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        rim |= s & np.roll(np.roll(openn, dy, 0), dx, 1)
    rgb[rim & (mat != W.GRASS)] = rgb[rim & (mat != W.GRASS)] * 0.8
    top = (mat == W.STONE) & (np.roll(mat, 1, 0) != W.STONE)
    rgb[top] = np.minimum(255, rgb[top] * 1.18)
    return rgb.clip(0, 255).astype(np.uint8)

B = outline(mB)
# C: dither instead of the outline: a checkered band where materials meet
mC = mB.copy()
band = np.zeros(mB.shape, bool)
for dy, dx in ((0, 2), (2, 0), (0, -2), (-2, 0)):
    nb = np.roll(np.roll(mB, dy, 0), dx, 1)
    pick = solid(mB) & solid(nb) & (nb != mB) & (((px + py) % 2) == 0) & ~band
    mC[pick] = nb[pick]; band |= pick
C = paint(mC, sB)
rimC = outline(mC)  # keep the open-edge rim and stone highlight
C = np.where(np.repeat(band[..., None], 3, 2), C, rimC)

pygame.init()
def save(arr, name):
    pygame.image.save(pygame.surfarray.make_surface(arr.swapaxes(0, 1)), S + name)
def crop(arr, x, y, w=200, h=120, z=4):
    return arr[y:y + h, x:x + w].repeat(z, 0).repeat(z, 1)
for k, arr in (('A', A), ('B', B), ('C', C)):
    save(arr, f'blend-{k}-full.png')
    save(crop(arr, 40, 60), f'blend-{k}-nest4x.png')       # nest, layers, stones
    save(crop(arr, 560, 180), f'blend-{k}-deep4x.png')     # dirt, clay and stones
# one sheet: rows A, B, C; columns nest 4x and deep 4x (each 800x480) scaled to half
sheet = pygame.Surface((800, 1440 + 40))
sheet.fill((21, 23, 28))
font = pygame.font.Font(None, 26)
for i, k in enumerate('ABC'):
    for j, part in enumerate(('nest4x', 'deep4x')):
        im = pygame.image.load(S + f'blend-{k}-{part}.png')
        sheet.blit(pygame.transform.scale(im, (400, 240)), (j * 400, i * 490 + 30))
    label = {'A': 'A  today', 'B': 'B  merged edges + outline', 'C': 'C  merged edges + dither'}[k]
    sheet.blit(font.render(label, True, (216, 220, 228)), (8, i * 490 + 6))
pygame.image.save(sheet, S + 'blend-sheet.png')
print('ok')
