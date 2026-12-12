import math, random
from engine import adj

# ------------------------------------------------------------ PETS (24x20 units, facing right)
def pet_cat(col, ear_in='#ffb6c1'):
    def f(c, frame):
        if frame == 'sit':
            c.ell(6, 8, 16, 19, col); c.circ(14, 7, 4.2, col)
            c.line([(6.5, 17), (2, 13), (3, 10)], 1.4, col)
        else:
            up = 1 if frame == 'walk1' else 0
            for x, d in ((7, up), (10, -up), (15, -up), (18, up)): c.limb([(x, 13), (x + d * 0.8, 18.6)], 1.7, adj(col, l=0.92))
            c.ell(4, 8, 20, 15, col)
            c.line([(5, 10), (1.5, 6 - up), (2.4, 3.5)], 1.4, col)
            c.circ(19, 7.4, 4.2, col)
        hx, hy = (14, 7) if frame == 'sit' else (19, 7.4)
        c.poly([(hx - 3.4, hy - 2), (hx - 2.8, hy - 6.4), (hx - 0.6, hy - 3.4)], col)
        c.poly([(hx + 0.6, hy - 3.4), (hx + 2.8, hy - 6.4), (hx + 3.4, hy - 2)], col)
        c.poly([(hx - 2.7, hy - 2.7), (hx - 2.4, hy - 5), (hx - 1.3, hy - 3.4)], ear_in, kind='detail')
        c.circ(hx - 1.3, hy - 0.2, 0.55, '#212121', kind='detail'); c.circ(hx + 1.5, hy - 0.2, 0.55, '#212121', kind='detail')
        c.circ(hx + 0.1, hy + 1.2, 0.45, '#f06292', kind='detail')
    return f

def pet_bunny(col):
    def f(c, frame):
        hop = -2 if frame == 'walk1' else 0
        if frame == 'sit': hop = 0
        c.ell(4, 9 + hop, 17, 19 + hop, col)
        c.circ(4.2, 13 + hop, 2, '#ffffff')
        c.circ(16, 9 + hop, 4.2, col)
        c.ell(12.6, -1.6 + hop, 15.4, 8 + hop, col); c.ell(15.6, -1.2 + hop, 18.4, 8 + hop, col)
        c.ell(13.4, 0 + hop, 14.6, 6 + hop, '#ffb6c1', kind='detail'); c.ell(16.4, 0.4 + hop, 17.6, 6 + hop, '#ffb6c1', kind='detail')
        c.circ(17.6, 8.6 + hop, 0.6, '#212121', kind='detail'); c.circ(19.6, 10 + hop, 0.45, '#f06292', kind='detail')
        c.ell(13, 17 + hop, 18, 19.4 + hop, adj(col, l=0.92))
    return f

def pet_puppy(col, ear):
    def f(c, frame):
        up = 1 if frame == 'walk1' else 0
        if frame == 'sit':
            c.ell(5, 8, 16, 19, col); c.limb([(13, 13), (13.5, 19)], 1.8, col)
        else:
            for x, d in ((7, up), (10, -up), (15, -up), (18, up)): c.limb([(x, 13), (x + d * 0.8, 18.6)], 1.9, adj(col, l=0.92))
            c.ell(4, 8, 20, 15, col)
        c.line([(5, 10), (2.5, 6 + up)], 1.4, col)
        hx, hy = (14, 6.6) if frame == 'sit' else (19, 7)
        c.circ(hx, hy, 4.4, col)
        c.ell(hx + 1.6, hy + 0.4, hx + 6.0, hy + 3.4, adj(col, l=1.08))
        c.circ(hx + 5.4, hy + 1.2, 0.8, '#212121', kind='detail')
        c.ell(hx - 4.4, hy - 3, hx - 1.4, hy + 3, ear)
        c.circ(hx + 0.8, hy - 0.8, 0.6, '#212121', kind='detail')
        c.rect(hx - 2.6, hy + 3.2, hx + 1.4, hy + 4.4, '#ec407a', r=0.4, kind='detail')
    return f

PETS = {'cat_ginger': pet_cat('#ffb74d'), 'cat_grey': pet_cat('#b0bec5'), 'bunny': pet_bunny('#fafafa'),
        'puppy': pet_puppy('#e0b67a', '#a1773f'), 'cat_black': pet_cat('#3e3a46', '#f48fb1')}

# ------------------------------------------------------------ DECOR (size, fn)
def bench(c):
    c.shadow(16, 29, 14, 1.4)
    for x in (5, 27): c.rect(x - 1, 17, x + 1, 29.5, '#d4af37')
    for k in range(3): c.rect(2, 9 + k * 3.2, 30, 11.4 + k * 3.2, '#f8bbd0', r=0.6)
    c.rect(1.5, 19.5, 30.5, 22, '#f48fb1', r=0.6)

def plant(c):
    c.shadow(16, 30, 8, 1.3)
    for a in range(-70, 75, 22):
        r = math.radians(a); x, y = 16 + 10 * math.sin(r), 14 - 9 * math.cos(r)
        c.poly([(16, 18), (x - 1.8, y), (x, y - 2), (x + 1.8, y)], '#43a047' if a % 44 == 0 else '#66bb6a')
    for (x, y, r) in ((12, 12, 4.5), (20, 11, 4.5), (16, 8, 5), (16, 15, 5)): c.circ(x, y, r, '#81c784')
    for (x, y) in ((11, 9), (21, 13), (16, 5)): c.circ(x, y, 1.2, '#f48fb1', kind='detail')
    c.poly([(9, 18), (23, 18), (21, 30), (11, 30)], '#fce4ec'); c.rect(8.2, 17, 23.8, 19.6, '#f8bbd0', r=0.5)

def palm(c):
    c.shadow(16, 30, 7, 1.2)
    c.limb([(16, 28), (15, 20), (16.5, 10), (16, 7)], 2.0, '#a1887f')
    for a in (-160, -125, -90, -55, -20, 200):
        r = math.radians(a); ex, ey = 16 + 13 * math.cos(r), 11 + 6 * math.sin(r); mx, my = 16 + 7 * math.cos(r), 6 + 7 * math.sin(r)
        c.poly([(16, 6.5), (mx, my - 1.4), (ex, ey), (mx, my + 1.2), (16, 7.5)], '#4caf50')
    c.rect(9, 24, 23, 30, '#ffffff', r=1); c.rect(8, 23, 24, 25, '#f8bbd0', r=0.6)

def fountain(c):  # 48x40
    c.shadow(24, 38, 23, 1.6)
    c.ell(1, 26, 47, 39, '#f8bbd0'); c.ell(3.5, 27.5, 44.5, 36, '#81d4fa', kind='glow')
    c.rect(21.5, 14, 26.5, 31, '#fce4ec'); c.ell(12, 12, 36, 18, '#f8bbd0'); c.ell(14, 12.8, 34, 16, '#b3e5fc', kind='glow')
    c.line([(24, 13), (24, 4)], 0.8, '#e1f5fe', kind='glow')
    for sg in (-1, 1):
        c.arc(24 + sg * 4 - 5, 3, 24 + sg * 4 + 5, 15, 200 if sg < 0 else 270, 270 if sg < 0 else 340, 0.5, '#e1f5fe', kind='glow')
        c.arc(24 + sg * 12 - 7, 13, 24 + sg * 12 + 7, 32, 200 if sg < 0 else 270, 270 if sg < 0 else 340, 0.5, '#e1f5fe', kind='glow')
    c.circ(24, 3.2, 1.2, '#ffffff', kind='glow')

def balloons(c):
    c.shadow(16, 30, 5, 1.0); c.rect(13, 26, 19, 30, '#f8bbd0', r=0.6)
    for (x, y, col) in ((10, 7, '#f48fb1'), (16, 4.5, '#ce93d8'), (22, 7.5, '#fff59d'), (13, 12, '#80deea'), (19.5, 12.5, '#ffffff')):
        c.line([(x, y + 4), (16, 26)], 0.2, '#9e9e9e', kind='detail')
        c.ell(x - 3, y - 3.8, x + 3, y + 3.8, col, spec=True)
        c.multi([('ell', (x - 1.8, y - 1.6, x, y + 0.2)), ('ell', (x - 0.2, y - 1.6, x + 1.6, y + 0.2)), ('poly', [(x - 1.7, y - 0.6), (x + 1.5, y - 0.6), (x - 0.1, y + 1.4)])], '#ffffff', kind='detail', a=0.5)

def lamp(c):
    c.shadow(16, 30, 5, 1.0)
    c.rect(15, 6, 17, 29, '#d4af37'); c.rect(12, 28, 20, 30, '#b8941f', r=0.6)
    c.circ(16, 5, 5, '#fff7cc', kind='glow', a=0.25)
    c.poly([(12, 4), (20, 4), (18.5, 8), (13.5, 8)], '#d4af37'); c.ell(13, 3, 19, 7, '#fff3b0', kind='glow')
    c.poly([(11, 4), (21, 4), (16, 0.5)], '#f48fb1')

def arch(c):  # 48x48 flower arch photo spot
    c.shadow(24, 46, 22, 1.6)
    c.arc(4, 2, 44, 70, 180, 360, 3.4, '#ffffff')
    rnd = random.Random(5)
    for i in range(30):
        a = math.radians(180 + i * 6.2)
        x, y = 24 + 20 * math.cos(a), 36 + 34 * math.sin(a)
        if y > 44: continue
        c.circ(x + rnd.uniform(-1, 1), y + rnd.uniform(-1, 1), rnd.uniform(1.8, 2.6), rnd.choice(['#f48fb1', '#ffffff', '#f8bbd0', '#ce93d8', '#fff59d']))
        if i % 3 == 0: c.ell(x - 2, y + 1, x + 1, y + 3, '#81c784')
    c.rect(2, 42, 10, 47, '#f8bbd0', r=0.8); c.rect(38, 42, 46, 47, '#f8bbd0', r=0.8)
    c.multi([('ell', (19, 18, 24.4, 23.4)), ('ell', (23.6, 18, 29, 23.4)), ('poly', [(19.2, 21.6), (28.8, 21.6), (24, 27.4)])], '#ff4f8e', kind='glow')

def neon_heart(c):
    c.rect(2, 4, 30, 26, '#3a1a3a', r=2)
    c.multi([('ell', (6, 7, 16.4, 17.4)), ('ell', (15.6, 7, 26, 17.4)), ('poly', [(6.4, 14), (25.6, 14), (16, 24)])], '#ff4fd8', kind='glow')
    c.multi([('ell', (8.4, 9.4, 14.6, 15.4)), ('ell', (17.4, 9.4, 23.6, 15.4)), ('poly', [(8.8, 13.6), (23.2, 13.6), (16, 21)])], '#3a1a3a')

def teddy(c):
    c.shadow(16, 30, 11, 1.4); t = '#d7b899'
    c.circ(9, 5, 3, t); c.circ(23, 5, 3, t); c.circ(16, 10, 7.4, t)
    c.ell(6, 15, 26, 30, t); c.ell(3, 17, 10, 25, t); c.ell(22, 17, 29, 25, t)
    c.ell(7, 25, 13, 30.5, t); c.ell(19, 25, 25, 30.5, t)
    c.ell(12.6, 10.6, 19.4, 15, '#f5e6da', kind='detail')
    c.circ(13, 8.6, 0.8, '#3e2723', kind='detail'); c.circ(19, 8.6, 0.8, '#3e2723', kind='detail'); c.circ(16, 11.8, 0.9, '#3e2723', kind='detail')
    c.poly([(16, 15.5), (12, 13.6), (12, 17.4)], '#f48fb1'); c.poly([(16, 15.5), (20, 13.6), (20, 17.4)], '#f48fb1')
    c.ell(11, 19, 21, 27, '#f5e6da', kind='detail')

def cafe_table(c):
    c.shadow(16, 30, 14, 1.3)
    for sg in (-1, 1):
        x = 16 + sg * 11
        c.rect(x - 3, 12, x + 3, 14, '#f48fb1', r=0.5)
        c.arc(x - 3, 3, x + 3, 14, 180, 360, 0.6, '#d4af37')
        c.line([(x - 2.4, 14), (x - 2.6, 29)], 0.6, '#d4af37'); c.line([(x + 2.4, 14), (x + 2.6, 29)], 0.6, '#d4af37')
    c.rect(15.3, 16, 16.7, 29, '#d4af37'); c.rect(12, 28.5, 20, 30, '#d4af37', r=0.5)
    c.ell(7, 13, 25, 17.5, '#ffffff')
    c.rect(11, 10.5, 13.6, 14.4, '#fce4ec', r=0.3); c.circ(19, 13.6, 1.8, '#f8bbd0')

def bow_statue(c):
    c.shadow(16, 30, 9, 1.2)
    c.rect(10, 22, 22, 30, '#ffffff', r=0.6); c.rect(9, 21, 23, 23, '#f8bbd0', r=0.5)
    c.poly([(16, 11), (4, 4), (4, 18)], '#ff80ab'); c.poly([(16, 11), (28, 4), (28, 18)], '#ff80ab')
    c.poly([(15, 12), (11, 21), (14, 21)], '#ff80ab'); c.poly([(17, 12), (21, 21), (18, 21)], '#ff80ab')
    c.circ(16, 11, 2.6, '#ff4f8e')

def chandelier(c):
    c.line([(16, 0), (16, 6)], 0.4, '#d4af37', kind='detail')
    c.ell(6, 6, 26, 12, '#d4af37')
    for k in range(7):
        x = 7 + k * 3
        c.line([(x, 11), (x, 15 + (k % 2) * 3)], 0.25, '#fff9c4', kind='detail')
        c.poly([(x, 15 + (k % 2) * 3), (x + 1, 17 + (k % 2) * 3), (x, 19 + (k % 2) * 3), (x - 1, 17 + (k % 2) * 3)], '#e1f5fe', kind='glow')
    for x in (8, 16, 24): c.circ(x, 5.5, 1.4, '#fff3b0', kind='glow')

def escalator(c):  # 64x152: side view, bottom landing on the ground walkway, top landing at the upper deck
    BX, BY, TX, TY = 8, 142, 54, 22          # step surface: bottom start -> top end
    n = 14; dx = (TX - BX) / n; dy = (BY - TY) / n
    # truss (body under the steps) with flat landings at both ends
    c.poly([(0, BY), (BX, BY), (TX, TY), (64, TY), (64, TY + 13), (TX + 5, TY + 13), (BX + 5, BY + 10), (0, BY + 10)], '#f3e5f5')
    c.line([(0, BY + 10), (BX + 5, BY + 10), (TX + 5, TY + 13), (64, TY + 13)], 1.0, '#ce93d8', kind='detail')
    c.line([(0, BY + 5), (BX + 2.5, BY + 5), (TX + 2.5, TY + 6.5), (64, TY + 6.5)], 1.3, '#f48fb1', kind='detail')
    # steps: a staircase profile sitting on the incline, grey treads with yellow safety edges
    prof = [(BX, BY)]
    for k in range(n):
        x0 = BX + k * dx; y0 = BY - k * dy
        prof += [(x0, y0 - dy), (x0 + dx, y0 - dy)]
    c.poly(prof + [(TX, TY)], '#cfd8dc', kind='detail')
    for k in range(n):
        x0 = BX + k * dx; y0 = BY - (k + 1) * dy
        c.line([(x0, y0), (x0 + dx, y0)], 0.7, '#ffd54f', cap=False, kind='detail')
        c.line([(x0, y0), (x0, y0 + dy)], 0.4, '#90a4ae', cap=False, kind='detail')
    c.rect(0, BY - 1, BX + 1, BY + 1, '#b0bec5', kind='detail')
    c.rect(TX - 1, TY - 1, 64, TY + 1, '#b0bec5', kind='detail')
    # glass balustrade above the steps and the pink handrail along its top
    H = 15
    c.poly([(0, BY), (BX, BY), (TX, TY), (64, TY), (64, TY - H), (TX, TY - H), (BX, BY - H), (0, BY - H)], '#e1f5fe', a=0.45, kind='glass')
    c.line([(BX + 3, BY - 3), (TX - 2, TY + 6)], 0.5, '#ffffff', kind='detail')
    c.line([(0, BY - H), (BX, BY - H), (TX, TY - H), (64, TY - H)], 2.4, '#f06292')
    c.line([(0, BY - H + 1.3), (BX, BY - H + 1.3), (TX, TY - H + 1.3), (64, TY - H + 1.3)], 0.5, '#ad1457', cap=False, kind='detail')
    for x in (2, 62): c.rect(x - 1, TY - H if x > 32 else BY - H, x + 1, TY if x > 32 else BY, '#f8bbd0', kind='detail')

DECOR = {'bench': ((32, 32), bench), 'plant': ((32, 32), plant), 'palm': ((32, 32), palm), 'fountain': ((48, 40), fountain),
         'balloons': ((32, 32), balloons), 'lamp': ((32, 32), lamp), 'arch': ((48, 48), arch), 'neon_heart': ((32, 30), neon_heart),
         'teddy': ((32, 32), teddy), 'cafe_table': ((32, 32), cafe_table), 'bow_statue': ((32, 32), bow_statue),
         'chandelier': ((32, 22), chandelier), 'escalator': ((64, 152), escalator)}

# ------------------------------------------------------------ THEME TILES
THEMES = {
    'pastel': dict(floor=('#fde4ec', '#ffffff'), wall='#fff0f6', trim='#f8a5c2', accent='#ff80ab', pattern='stripes', stripe='#fde4ec'),
    'glam': dict(floor=('#f7f3ee', '#efe7dc'), wall='#fbf6ef', trim='#d4af37', accent='#c9a227', pattern='panels', stripe='#f1e6d2'),
    'cafe': dict(floor=('#c69c72', '#b88a5e'), wall='#fff8ee', trim='#8d6e63', accent='#a1887f', pattern='wainscot', stripe='#e9d8c4'),
    'vamp': dict(floor=('#2b1a24', '#3a2230'), wall='#3d1f2e', trim='#8e2440', accent='#c2185b', pattern='damask', stripe='#4a2638'),
}

def floor_tile(theme):
    T = THEMES[theme]; a, b = T['floor']
    def f(c):
        if theme == 'cafe':
            for k in range(4):
                c.rect(0, k * 4, 16, k * 4 + 4, [a, b, a, b][k], flat=True)
                c.line([(0, k * 4 + 3.9), (16, k * 4 + 3.9)], 0.2, '#8d6e63', kind='detail', cap=False)
                x = (k * 7) % 14 + 1; c.line([(x, k * 4), (x, k * 4 + 4)], 0.2, '#8d6e63', kind='detail', cap=False)
        else:
            for i in range(2):
                for j in range(2): c.rect(i * 8, j * 8, i * 8 + 8, j * 8 + 8, a if (i + j) % 2 == 0 else b, flat=True)
            if theme == 'glam':
                c.line([(0, 4), (6, 7), (16, 3)], 0.15, '#d8cbb6', kind='detail', a=0.8)
                c.rect(0, 0, 16, 0.25, '#d4af37', kind='detail', a=0.7); c.rect(0, 0, 0.25, 16, '#d4af37', kind='detail', a=0.7)
            if theme == 'vamp':
                c.line([(0, 6), (9, 9), (16, 5)], 0.15, '#5a3346', kind='detail', a=0.8)
    return f

def wall_tile(theme):
    T = THEMES[theme]
    def f(c):
        c.rect(0, 0, 32, 32, T['wall'], flat=True)
        if T['pattern'] == 'stripes':
            for k in range(4): c.rect(k * 8, 0, k * 8 + 4, 32, T['stripe'], kind='detail')
            for k in range(4): c.circ(k * 8 + 6, 6 + (k % 2) * 16, 0.7, '#ffffff', kind='detail')
        elif T['pattern'] == 'panels':
            c.rect(3, 3, 29, 29, T['stripe'], kind='detail'); c.rect(4, 4, 28, 28, T['wall'], kind='detail')
            c.rect(3, 3, 29, 3.4, T['trim'], kind='detail', a=0.6)
        elif T['pattern'] == 'wainscot':
            c.rect(0, 18, 32, 32, '#d7b899', kind='detail'); c.rect(0, 17, 32, 18.4, T['trim'], kind='detail')
            for k in range(4): c.rect(k * 8 + 1.5, 20, k * 8 + 6.5, 30, '#c9a982', kind='detail')
            for k in range(3): c.circ(6 + k * 10, 8, 1.2, ['#f8bbd0', '#c5e1a5', '#ffe082'][k], kind='detail', a=0.8)
        else:
            for (x, y) in ((8, 8), (24, 24), (24, 8), (8, 24)):
                c.poly([(x, y - 4), (x + 3, y), (x, y + 4), (x - 3, y)], T['stripe'], kind='detail')
                c.circ(x, y, 1, T['trim'], kind='detail', a=0.7)
    return f

def rail_tile(theme):
    T = THEMES[theme]
    def f(c):
        c.rect(0, 2, 32, 12, '#e1f5fe', kind='glass', a=0.55)
        c.rect(0, 0, 32, 2, T['trim']); c.rect(15.4, 2, 16.6, 12, T['trim'], kind='detail')
        c.rect(0, 11, 32, 12, adj(T['trim'], l=0.8), kind='detail')
    return f

# ------------------------------------------------------------ ICONS (16x16)
def _heart(c, x0, y0, s, col, kind='body', **kw):
    c.multi([('ell', (x0, y0, x0 + s * 0.55, y0 + s * 0.55)), ('ell', (x0 + s * 0.45, y0, x0 + s, y0 + s * 0.55)),
             ('poly', [(x0 + s * 0.04, y0 + s * 0.38), (x0 + s * 0.96, y0 + s * 0.38), (x0 + s * 0.5, y0 + s * 0.95)])], col, kind=kind, **kw)

def _star(c, cx, cy, r, col, **kw):
    pts = [(cx + (r if i % 2 == 0 else r * 0.45) * math.cos(math.radians(-90 + i * 36)), cy + (r if i % 2 == 0 else r * 0.45) * math.sin(math.radians(-90 + i * 36))) for i in range(10)]
    c.poly(pts, col, **kw)

def _sparkle(c, x, y, r, col, **kw):
    c.poly([(x, y - r), (x + r * 0.25, y - r * 0.25), (x + r, y), (x + r * 0.25, y + r * 0.25), (x, y + r), (x - r * 0.25, y + r * 0.25), (x - r, y), (x - r * 0.25, y - r * 0.25)], col, **kw)

ICONS = {
 'coin': lambda c: (c.circ(8, 8, 6.6, '#ffc107', spec=True), c.circ(8, 8, 4.8, '#ffd54f'), c.text(8, 8.3, '$', 6.4, '#e65100', kind='detail')),
 'sparkle': lambda c: (_sparkle(c, 7, 8, 6.5, '#ff80ab'), _sparkle(c, 12.6, 3.6, 2.6, '#ce93d8')),
 'energy': lambda c: c.poly([(9.5, 0.5), (3, 9), (7.5, 9), (6, 15.5), (13, 6.5), (8.5, 6.5)], '#ffca28', spec=True),
 'confidence': lambda c: (_heart(c, 1, 1.5, 14, '#ff4f8e', spec=True), _sparkle(c, 12.5, 3, 2.2, '#ffffff', kind='detail')),
 'star': lambda c: _star(c, 8, 8.6, 7, '#ffca28', spec=True),
 'calendar': lambda c: (c.rect(1.5, 2.5, 14.5, 14.5, '#ffffff', r=1.2), c.rect(1.5, 2.5, 14.5, 6, '#ff80ab', r=1.2), c.text(8, 10.4, '7', 5, '#ec407a', kind='detail')),
 'gear': lambda c: (c.multi([('poly', [(8 + 7.2 * math.cos(math.radians(a)), 8 + 7.2 * math.sin(math.radians(a))) for a in range(0, 360, 30)])], '#b39ddb'), c.circ(8, 8, 2.2, '#f3e5f5', kind='detail')),
 'chart': lambda c: (c.rect(1, 1, 15, 15, '#ffffff', r=1.2), [c.rect(2.8 + k * 3, 13.5 - h, 4.8 + k * 3, 13.5, ['#f48fb1', '#ce93d8', '#80deea', '#a5d6a7'][k], kind='detail') for k, h in enumerate((4, 7, 5, 10))]),
 'pin': lambda c: (c.multi([('ell', (2.5, 1, 13.5, 12)), ('poly', [(3.5, 9), (12.5, 9), (8, 15.5)])], '#ff4f8e'), c.circ(8, 6.4, 2.2, '#ffffff', kind='detail')),
 'hanger': lambda c: (c.arc(6, 1, 10, 5, 180, 90, 0.7, '#8d6e63'), c.line([(8, 5), (1.5, 11), (14.5, 11), (8, 5)], 0.9, '#d4af37'), c.rect(3, 11, 13, 15, '#f8bbd0', r=0.6)),
 'dumbbell': lambda c: (c.rect(4, 7, 12, 9, '#bdbdbd'), c.rect(1, 4, 4.4, 12, '#f48fb1', r=0.8), c.rect(11.6, 4, 15, 12, '#f48fb1', r=0.8)),
 'staff': lambda c: (c.circ(8, 5, 3.2, '#f6d3b6'), c.chord(2.5, 9, 13.5, 20, 180, 360, '#ce93d8'), c.chord(4.6, 1.4, 11.4, 6.4, 180, 360, '#6d4c41')),
 'trend': lambda c: (c.multi([('ell', (3, 5, 13, 15.5)), ('poly', [(3.4, 10), (6, 3), (8, 6), (10, 0.5), (12.6, 10)])], '#ff7043'), c.ell(5.8, 9, 10.2, 15, '#ffca28', kind='detail')),
 'goals': lambda c: (c.rect(2, 1, 14, 15, '#ffffff', r=1.2), [c.rect(4, 4 + k * 3.6, 6, 6 + k * 3.6, '#ff80ab', kind='detail') for k in range(3)], [c.rect(7.4, 4.6 + k * 3.6, 12, 5.4 + k * 3.6, '#bdbdbd', kind='detail') for k in range(3)]),
 'camera': lambda c: (c.rect(1, 4, 15, 14, '#ce93d8', r=1.6), c.rect(5, 2.4, 10, 5, '#ce93d8', r=0.6), c.circ(8, 9, 3.4, '#ffffff'), c.circ(8, 9, 2, '#7e57c2', kind='detail')),
 'build': lambda c: (c.line([(4, 14), (10.5, 5.5)], 1.4, '#a1887f'), c.poly([(7, 2), (12, 0.8), (15, 4.5), (13.5, 6), (11, 4.5), (8.5, 5.5)], '#f48fb1')),
 'music': lambda c: (c.line([(6, 12), (6, 2.5), (14, 1), (14, 10.5)], 1.0, '#7e57c2', cap=False), c.ell(2, 10, 7, 14, '#7e57c2'), c.ell(10, 8.6, 15, 12.6, '#7e57c2')),
 'play': lambda c: c.poly([(4, 2), (14, 8), (4, 14)], '#ffffff', kind='detail'),
 'pause': lambda c: (c.rect(3.5, 2.5, 6.8, 13.5, '#ffffff', kind='detail', r=0.6), c.rect(9.2, 2.5, 12.5, 13.5, '#ffffff', kind='detail', r=0.6)),
 'fast': lambda c: (c.poly([(1.5, 3), (8, 8), (1.5, 13)], '#ffffff', kind='detail'), c.poly([(8, 3), (14.5, 8), (8, 13)], '#ffffff', kind='detail')),
 'close': lambda c: (c.line([(4, 4), (12, 12)], 1.6, '#ffffff', kind='detail'), c.line([(12, 4), (4, 12)], 1.6, '#ffffff', kind='detail')),
 'plus': lambda c: (c.line([(8, 3), (8, 13)], 1.8, '#ffffff', kind='detail'), c.line([(3, 8), (13, 8)], 1.8, '#ffffff', kind='detail')),
 'minus': lambda c: c.line([(3, 8), (13, 8)], 1.8, '#ffffff', kind='detail'),
 'back': lambda c: c.line([(10, 3), (5, 8), (10, 13)], 1.8, '#ffffff', kind='detail'),
 'lock': lambda c: (c.arc(4, 1, 12, 10, 180, 360, 1.4, '#bdbdbd'), c.rect(2.5, 6.5, 13.5, 15, '#ffca28', r=1.2), c.circ(8, 10.2, 1.2, '#6d4c41', kind='detail')),
 'upgrade': lambda c: (c.circ(8, 8, 7, '#66bb6a'), c.poly([(8, 3), (13, 9), (10, 9), (10, 13), (6, 13), (6, 9), (3, 9)], '#ffffff', kind='detail')),
 'box': lambda c: (c.rect(1.5, 4, 14.5, 15, '#d7a86e', r=0.4), c.rect(6.6, 4, 9.4, 15, '#f5deb3', kind='detail'), c.poly([(1.5, 4), (4, 1), (12, 1), (14.5, 4)], '#e0b77e')),
 'megaphone': lambda c: (c.poly([(2, 6), (11, 1.5), (11, 14.5), (2, 10)], '#ff80ab'), c.rect(11, 5, 14, 11, '#ce93d8', r=0.8), c.rect(3, 10, 6, 14.5, '#ce93d8', r=0.6)),
 'bank': lambda c: (c.poly([(1, 6), (8, 1), (15, 6)], '#b39ddb'), [c.rect(2.5 + k * 3.2, 7, 4.5 + k * 3.2, 13, '#ede7f6') for k in range(4)], c.rect(1, 13, 15, 15, '#b39ddb')),
 'sun': lambda c: ([c.line([(8 + 5 * math.cos(a * 0.785), 8 + 5 * math.sin(a * 0.785)), (8 + 7.4 * math.cos(a * 0.785), 8 + 7.4 * math.sin(a * 0.785))], 1.0, '#ffb300') for a in range(8)], c.circ(8, 8, 4, '#ffca28', spec=True)),
 'moon': lambda c: (c.circ(8, 8, 6.4, '#fff59d', kind='glow'), c.circ(10.6, 5.8, 5.2, '#000000', kind='detail', a=0.0)),
 'rain': lambda c: (c.multi([('ell', (2, 3, 9, 9)), ('ell', (6, 1, 14, 9)), ('rect', (3, 6, 13, 10))], '#b3e5fc'), [c.line([(4 + k * 3.5, 11.5), (3 + k * 3.5, 15)], 0.6, '#4fc3f7', kind='detail') for k in range(3)]),
 'snow': lambda c: [c.line([(8 + 6.5 * math.cos(a * 1.047), 8 + 6.5 * math.sin(a * 1.047)), (8 - 6.5 * math.cos(a * 1.047), 8 - 6.5 * math.sin(a * 1.047))], 0.9, '#b3e5fc') for a in range(3)],
 'leaf': lambda c: (c.multi([('ell', (2, 2, 14, 14))], '#ff8a65'), c.line([(3, 13), (12, 4)], 0.5, '#bf360c', kind='detail')),
 'flower': lambda c: ([c.circ(8 + 3.6 * math.cos(a * 1.257), 8 + 3.6 * math.sin(a * 1.257), 3, '#f48fb1') for a in range(5)], c.circ(8, 8, 2.2, '#ffd54f')),
 'paw': lambda c: (c.ell(4.5, 7.5, 11.5, 14.5, '#ce93d8'), [c.circ(x, y, 1.7, '#ce93d8') for (x, y) in ((3.4, 5.8), (6.4, 3), (9.6, 3), (12.6, 5.8))]),
 'palette': lambda c: (c.ell(1, 2, 15, 14, '#fff3e0'), [c.circ(x, y, 1.4, col, kind='detail') for (x, y, col) in ((5, 6, '#f48fb1'), (8.5, 4.6, '#ce93d8'), (11.6, 6.4, '#80deea'), (5, 10, '#ffd54f'))]),
 'cloud': lambda c: (c.multi([('ell', (1, 5, 8, 12)), ('ell', (5, 2, 13, 11)), ('ell', (9, 6, 15.5, 12.5)), ('rect', (3, 8, 13, 12.5))], '#e1f5fe'), c.poly([(8, 6), (10.6, 9), (9, 9), (9, 11.5), (7, 11.5), (7, 9), (5.4, 9)], '#4fc3f7', kind='detail')),
 'bag': lambda c: (c.arc(4.5, 1.5, 11.5, 9, 180, 360, 0.8, '#ec407a'), c.rect(2, 5.5, 14, 14.5, '#f48fb1', r=1.4), c.circ(8, 9.6, 1.4, '#ffffff', kind='detail')),
 'home': lambda c: (c.poly([(1, 8), (8, 1.5), (15, 8)], '#ff80ab'), c.rect(3, 7.5, 13, 15, '#fce4ec'), c.rect(6.6, 10, 9.4, 15, '#ce93d8', kind='detail')),
 'heart': lambda c: _heart(c, 1, 1.5, 14, '#ff4f8e', spec=True),
 'emote_money': lambda c: (c.multi([('ell', (0.5, 0.5, 15.5, 12)), ('poly', [(4, 10), (8, 10), (3, 15.5)])], '#ffffff'), c.text(8, 6.4, '$', 7.4, '#43a047', kind='text')),
 'emote_love': lambda c: (c.multi([('ell', (0.5, 0.5, 15.5, 12)), ('poly', [(4, 10), (8, 10), (3, 15.5)])], '#ffffff'), _heart(c, 4.2, 2.6, 7.6, '#ff4f8e')),
 'emote_angry': lambda c: (c.multi([('ell', (0.5, 0.5, 15.5, 12)), ('poly', [(4, 10), (8, 10), (3, 15.5)])], '#ffffff'), c.text(8, 6.4, '!', 8, '#e53935', kind='text')),
 'emote_sad': lambda c: (c.multi([('ell', (0.5, 0.5, 15.5, 12)), ('poly', [(4, 10), (8, 10), (3, 15.5)])], '#ffffff'), c.text(8, 6.4, '...', 5.4, '#7986cb', kind='text')),
 'emote_star': lambda c: (c.multi([('ell', (0.5, 0.5, 15.5, 12)), ('poly', [(4, 10), (8, 10), (3, 15.5)])], '#ffffff'), _star(c, 8, 6.4, 4, '#ffca28')),
 'emote_bag': lambda c: (c.multi([('ell', (0.5, 0.5, 15.5, 12)), ('poly', [(4, 10), (8, 10), (3, 15.5)])], '#ffffff'), c.rect(5, 4.4, 11, 9.4, '#f48fb1', r=0.6), c.arc(6.5, 2.4, 9.5, 6, 180, 360, 0.4, '#ec407a', kind='detail')),
}
