import math, random
from engine import adj, mix
from base_facade import facade, glass, shelf, lease, construction


def boba(c):
    facade(c, '#e8f5e9', '#7cb342', 'BOBA & MATCHA', sign_col='#ffffff', awning=('#aed581', '#ffffff'), door=False, win=(10, 33, 86, 56))
    for i, (x, tea) in enumerate(zip((14, 32, 50, 68), ('#a5d6a7', '#d7b899', '#f8bbd0', '#ce93d8'))):
        c.rect(x, 35, x + 14, 50, '#fffdf7', r=1)
        c.poly([(x + 4, 38), (x + 10, 38), (x + 9.3, 47.5), (x + 4.7, 47.5)], tea, a=0.95)
        for k in range(4): c.circ(x + 5.3 + k * 1.1, 46.6 - (k % 2) * 0.6, 0.55, '#3e2723', kind='detail')
        c.ell(x + 3.6, 37, x + 10.4, 39, '#ffffff', a=0.9)
        c.line([(x + 8, 38), (x + 9.5, 34.5)], 0.6, ['#ec407a', '#26a69a', '#7e57c2', '#ffb300'][i])
    c.rect(4, 58, 92, 79, '#a5d6a7')
    c.rect(3, 56, 93, 59, '#fffdf7')
    for x in range(8, 90, 8): c.rect(x, 62, x + 4, 76, adj('#a5d6a7', l=0.88), kind='detail', r=0.5)
    c.rect(20, 50, 30, 56, '#f8bbd0', r=0.8); c.rect(21, 51, 29, 53, '#ffffff', kind='glow')
    c.circ(72, 52.5, 3.2, '#c5e1a5'); c.rect(68.8, 52.5, 75.2, 56, '#c5e1a5')
    c.text(48, 67.5, 'tea time', 4.0, '#ffffff', kind='text')


def bakery(c):
    win = facade(c, '#fff3e0', '#f48fb1', 'SWEET BAKERY', sign_col='#ffffff', awning=('#f8bbd0', '#ffffff'))
    for row, y in enumerate((44, 56)):
        c.rect(11, y + 1, 59, y + 2.4, '#d7a86e')
        for k in range(6):
            x = 14 + k * 7.6
            if row == 0:
                c.poly([(x - 2.2, y - 1.5), (x + 2.2, y - 1.5), (x + 1.6, y + 1), (x - 1.6, y + 1)], '#d7a86e')
                c.circ(x, y - 2.6, 2.4, ['#f8bbd0', '#ffffff', '#ce93d8', '#fff59d', '#b2dfdb', '#ffccbc'][k])
                c.circ(x, y - 4.7, 0.6, '#e53935', kind='detail')
            else:
                c.ell(x - 2.8, y - 2.6, x + 2.8, y + 1.2, ['#d7a86e', '#ffe0b2', '#f8bbd0'][k % 3])
    c.rect(20, 61, 50, 72, '#f8bbd0', r=0.8)
    c.rect(22, 63, 48, 70, '#ffffff', r=3)
    c.text(35, 66.6, 'BENTO CAKE', 2.6, '#ec407a', kind='detail')
    c.rect(52, 66, 58, 72, '#fff59d', r=0.6)
    glass(c, win)
    c.rect(86, 64, 94, 79, '#f48fb1', r=0.6); c.text(90, 68, 'NEW', 1.8, '#ffffff', kind='detail')


def nails(c):
    win = facade(c, '#fce4ec', '#ec407a', 'NAIL STUDIO', sign_col='#ffffff', awning=('#f06292', '#fce4ec'))
    c.rect(12, 48, 58, 51, '#f8bbd0')
    c.rect(14, 51, 17, 72, '#f8bbd0'); c.rect(53, 51, 56, 72, '#f8bbd0')
    cols = ['#e91e63', '#9c27b0', '#00bcd4', '#ffeb3b', '#212121', '#ff7043', '#a5d6a7', '#ce93d8']
    for k, col in enumerate(cols):
        x = 14 + k * 5.4
        c.rect(x, 40, x + 3, 47.6, col, r=0.5, a=0.95)
        c.rect(x + 0.5, 37.4, x + 2.5, 40.2, '#424242', r=0.3)
    for k, col in enumerate(['#e91e63', '#00bcd4', '#212121', '#ffeb3b', '#9c27b0']):
        x = 26 + k * 4.2
        c.rect(x, 56, x + 3, 61, col, r=1.4)
        c.ell(x + 0.6, 56.4, x + 1.6, 58, '#ffffff', kind='detail', a=0.6)
    c.text(35, 66, 'MIX & MATCH', 2.8, '#ec407a', kind='detail')
    c.poly([(42, 34), (43, 36.5), (45.5, 37), (43, 38), (42, 40.5), (41, 38), (38.5, 37), (41, 36.5)], '#fff59d', kind='glow')
    glass(c, win)


def skincare(c):
    win = facade(c, '#f1f8e9', '#80cbc4', 'GLOW SKIN', sign_col='#ffffff')
    for row, y in enumerate((45, 58, 71)):
        c.rect(11, y, 59, y + 1.4, '#ffffff')
        for k in range(7):
            x = 13 + k * 6.6; col = ['#ffe0e6', '#e0f7fa', '#fff9c4', '#f3e5f5', '#dcedc8', '#ffccbc', '#e1f5fe'][(k + row) % 7]
            kind = (k + row) % 3
            if kind == 0:
                c.rect(x, y - 7, x + 3.4, y, col, r=0.8); c.rect(x + 0.8, y - 9, x + 2.6, y - 7, '#b0bec5', r=0.3)
            elif kind == 1:
                c.rect(x - 0.4, y - 4, x + 4, y, col, r=1.4); c.rect(x - 0.6, y - 5, x + 4.2, y - 3.6, '#f8bbd0', r=0.6)
            else:
                c.poly([(x, y), (x + 3.6, y), (x + 3, y - 8), (x + 0.6, y - 8)], col); c.circ(x + 1.8, y - 8.6, 0.8, '#80cbc4')
    c.circ(48, 38, 2.4, '#fff59d', kind='glow')
    glass(c, win)


def perfume(c):
    win = facade(c, '#f3e5f5', '#6a1b9a', 'PARFUM', sign_col='#ffd54f')
    c.rect(18, 58, 52, 74, '#4a148c', r=0.8)
    c.rect(18, 56, 52, 58.5, '#ffd54f')
    bottles = [('#f48fb1', 'heart'), ('#ce93d8', 'round'), ('#ffe082', 'tall'), ('#80deea', 'round'), ('#ef9a9a', 'heart')]
    for k, (col, shp) in enumerate(bottles):
        x = 22 + k * 6.5
        if shp == 'heart':
            c.multi([('ell', (x - 2.6, 47, x + 0.4, 51)), ('ell', (x - 0.4, 47, x + 2.6, 51)), ('poly', [(x - 2.5, 50), (x + 2.5, 50), (x, 55)])], col, spec=True)
        elif shp == 'round': c.circ(x, 51.5, 3.2, col, spec=True)
        else: c.rect(x - 1.8, 46, x + 1.8, 55.5, col, r=0.8, spec=True)
        c.rect(x - 0.8, 43, x + 0.8, 46.4, '#ffd54f', r=0.3)
        c.circ(x, 42.6, 0.9, '#ffd54f')
    c.arc(36, 34, 46, 44, 200, 340, 0.35, '#e1bee7', kind='detail')
    for (x, y) in ((40, 36), (44, 38.5), (37.5, 38.6)): c.circ(x, y, 0.5, '#ffffff', kind='glow')
    glass(c, win)


def salon(c):
    win = facade(c, '#fbe9e7', '#d84315', 'HAIR SALON', sign_col='#fff3e0', awning=('#ff8a65', '#fbe9e7'))
    for x in (14, 37):
        c.ell(x, 34, x + 17, 50, '#ffe0b2'); c.ell(x + 1.4, 35.4, x + 15.6, 48.6, '#e1f5fe', kind='glass')
        c.rect(x + 2, 52, x + 15, 60, '#ec407a', r=2); c.rect(x + 3.5, 60, x + 13.5, 62, '#bdbdbd')
        c.line([(x + 8.5, 62), (x + 8.5, 70)], 1.2, '#9e9e9e'); c.ell(x + 4.5, 69.5, x + 12.5, 72, '#757575')
    c.rect(60.5, 40, 62.5, 62, '#ffffff')
    for k in range(5): c.line([(60.5, 41 + k * 4.4), (62.5, 43.5 + k * 4.4)], 0.6, '#e53935', kind='detail')
    for k, col in enumerate(['#3e2723', '#fdd835', '#f48fb1', '#b39ddb']):
        c.circ(17 + k * 5, 75.5, 1.6, col)
    glass(c, win)


def boutique(c):
    win = facade(c, '#fde4ec', '#e75480', 'COQUETTE', sign_col='#ffffff', awning=('#f8a5c2', '#ffffff'))
    c.line([(13, 43), (37, 43)], 0.6, '#d4af37', kind='detail')
    for x, col in zip(range(15, 37, 4.4 and 4), ['#f8bbd0', '#ffffff', '#f48fb1', '#fff9c4', '#e1bee7', '#ffcdd2']):
        c.line([(x, 43), (x, 44.4)], 0.3, '#999', kind='detail')
        c.poly([(x - 1.8, 44.4), (x + 1.8, 44.4), (x + 2.6, 54), (x - 2.6, 54)], col)
        c.poly([(x, 45.4), (x - 1, 44.8), (x - 1, 46)], '#e75480', kind='detail'); c.poly([(x, 45.4), (x + 1, 44.8), (x + 1, 46)], '#e75480', kind='detail')
    c.line([(13, 43), (13, 73)], 0.6, '#d4af37', kind='detail'); c.line([(37, 43), (37, 73)], 0.6, '#d4af37', kind='detail')
    for mx, dcol in ((45, '#f8bbd0'), (53, '#ffffff')):
        c.circ(mx, 37.5, 2, '#f5e6da')
        c.poly([(mx - 2.6, 42), (mx + 2.6, 42), (mx + 1.4, 50), (mx + 4.8, 63), (mx - 4.8, 63), (mx - 1.4, 50)], dcol)
        c.poly([(mx, 44), (mx - 1.8, 43), (mx - 1.8, 45)], '#e75480', kind='detail'); c.poly([(mx, 44), (mx + 1.8, 43), (mx + 1.8, 45)], '#e75480', kind='detail')
        c.line([(mx, 63), (mx, 71)], 0.6, '#d4af37', kind='detail'); c.rect(mx - 3, 71, mx + 3, 72.5, '#d4af37', r=0.5)
    for x, col in ((16, '#f48fb1'), (23, '#fff'), (30, '#e1bee7')): c.rect(x, 68, x + 4.5, 70.5, col, r=1.0)
    glass(c, win)
    c.multi([('poly', [(48, 25.5), (42.5, 22.5), (42.5, 28.5)]), ('poly', [(48, 25.5), (53.5, 22.5), (53.5, 28.5)])], '#e75480')


def charms(c):
    win = facade(c, '#fff8e1', '#c9a227', 'CHARMS & GOLD', sign_col='#ffffff')
    for x0 in (12, 36):
        c.rect(x0, 56, x0 + 22, 74, '#fff3e0', r=0.8)
        c.rect(x0 + 1, 50, x0 + 21, 57, '#e0f2fe', kind='glass', a=0.7)
        c.rect(x0 + 1, 56, x0 + 21, 57, '#c9a227', kind='detail')
    for i, x in enumerate((15, 21, 27, 39, 45, 51)):
        c.arc(x - 1.6, 51.5, x + 1.6, 54.7, 0, 360, 0.5, '#d4af37', kind='detail')
        c.circ(x, 51.4, 0.9, ['#f48fb1', '#80deea', '#ffffff', '#ce93d8', '#a5d6a7', '#ffd54f'][i], kind='glow')
    c.poly([(28, 37), (36, 37), (39, 48), (25, 48)], '#f5e6da'); c.rect(30, 34, 34, 38, '#f5e6da')
    c.arc(27.5, 34, 36.5, 44, 20, 160, 0.5, '#d4af37', kind='detail')
    for k in range(5):
        a = math.radians(30 + k * 30); c.circ(32 + 4.3 * math.cos(a), 39 + 4.6 * math.sin(a), 0.8, ['#f48fb1', '#80deea', '#ffd54f', '#ce93d8', '#a5d6a7'][k], kind='detail')
    for (x, y) in ((16, 38), (48, 40), (54, 36), (20, 45)):
        c.poly([(x, y - 2), (x + 0.5, y - 0.5), (x + 2, y), (x + 0.5, y + 0.5), (x, y + 2), (x - 0.5, y + 0.5), (x - 2, y), (x - 0.5, y - 0.5)], '#fff7cc', kind='glow')
    glass(c, win)


def blindbox(c):
    win = facade(c, '#ede7f6', '#7e57c2', 'MYSTERY BOX', sign_col='#fff59d', awning=('#b39ddb', '#ffffff'))
    rnd = random.Random(9)
    for row, y in enumerate((44, 57, 70)):
        c.rect(11, y, 59, y + 1.3, '#ffffff')
        for k in range(6):
            x = 13 + k * 7.6; col = rnd.choice(['#f48fb1', '#80deea', '#fff59d', '#c5e1a5', '#ce93d8', '#ffab91'])
            if (k + row) % 3 == 1:
                c.circ(x + 2.6, y - 3.4, 2.6, col); c.circ(x + 1, y - 6, 0.9, col); c.circ(x + 4.2, y - 6, 0.9, col)
                c.circ(x + 1.8, y - 3.8, 0.35, '#212121', kind='detail'); c.circ(x + 3.4, y - 3.8, 0.35, '#212121', kind='detail')
            else:
                c.rect(x, y - 6.5, x + 5.4, y, col, r=0.4); c.text(x + 2.7, y - 3.2, '?', 4, '#ffffff', kind='detail')
    c.circ(48, 37, 2.6, '#fff59d', kind='glow')
    glass(c, win)


def florist(c):
    win = facade(c, '#f1f8e9', '#66bb6a', 'BLOOM', sign_col='#ffffff', awning=('#81c784', '#ffffff'))
    rnd = random.Random(2)
    for k in range(4):
        x = 15 + k * 11
        c.poly([(x - 3, 74), (x + 3, 74), (x + 3.8, 64), (x - 3.8, 64)], ['#8d6e63', '#ffcc80', '#b0bec5', '#f8bbd0'][k])
        for j in range(7):
            fx, fy = x + rnd.uniform(-4, 4), 54 + rnd.uniform(-6, 6)
            c.line([(x, 64), (fx, fy)], 0.3, '#558b2f', kind='detail')
            col = rnd.choice(['#f48fb1', '#fff176', '#ce93d8', '#ffffff', '#ff8a65', '#ef5350'])
            for a in range(5): c.circ(fx + 1.1 * math.cos(a * 1.26), fy + 1.1 * math.sin(a * 1.26), 0.9, col)
            c.circ(fx, fy, 0.6, '#fdd835', kind='detail')
    for k in range(6):
        x = 13 + k * 8; c.line([(x, 33), (x, 38 + (k % 2) * 3)], 0.25, '#558b2f', kind='detail')
        c.ell(x - 1.6, 37 + (k % 2) * 3, x + 1.6, 41 + (k % 2) * 3, '#a5d6a7')
    glass(c, win)
    for x in (86, 3): c.rect(x, 68, x + 7, 79, '#8d6e63', r=0.6)
    for x in (89.5, 6.5):
        for a in range(6): c.circ(x + 2.5 * math.cos(a), 64 + 2 * math.sin(a), 1.6, '#f48fb1')


def stationery(c):
    win = facade(c, '#fffde7', '#26a69a', 'PAPER & PEN', sign_col='#ffffff', awning=('#80cbc4', '#fffde7'))
    for k, col in enumerate(['#f8bbd0', '#b3e5fc', '#fff59d', '#c5e1a5', '#d1c4e9']):
        x = 13 + k * 6.2
        c.rect(x, 38, x + 5, 48, col, r=0.4); c.rect(x + 0.8, 40, x + 4.2, 42, '#ffffff', kind='detail')
    for k in range(9):
        x = 14 + k * 2.2; c.rect(x, 52, x + 1.2, 62, ['#ef5350', '#ffa726', '#ffee58', '#66bb6a', '#42a5f5', '#7e57c2', '#ec407a', '#26c6da', '#8d6e63'][k], r=0.4)
    c.rect(13, 62, 35, 64, '#8d6e63', r=0.4)
    for k in range(3):
        x = 39 + k * 0.6; y = 52 + k * 0.6
        c.rect(x, y, x + 16, y + 10, ['#fff', '#fce4ec', '#e3f2fd'][k], r=0.3)
    c.poly([(42, 55.2), (50, 59), (58, 55.2)], '#e0e0e0', kind='detail')
    c.multi([('ell', (48.4, 57, 50.2, 58.8)), ('ell', (49.8, 57, 51.6, 58.8)), ('poly', [(48.5, 58.3), (51.5, 58.3), (50, 60.2)])], '#ef5350')
    c.text(47, 69, 'PEN PALS', 3.0, '#26a69a', kind='detail')
    glass(c, win)


def books(c):
    win = facade(c, '#efebe9', '#5d4037', 'BOOK NOOK', sign_col='#ffe0b2', awning=('#a1887f', '#efebe9'))
    rnd = random.Random(4)
    cols = ['#f48fb1', '#ce93d8', '#90caf9', '#a5d6a7', '#ffe082', '#ffab91', '#b39ddb', '#80cbc4']
    for row, y in enumerate((44, 56)):
        c.rect(11, y + 0.5, 59, y + 2.2, '#8d6e63')
        x = 12
        while x < 57:
            w = rnd.choice([1.6, 2, 2.4]); h = rnd.choice([7, 8, 9])
            c.rect(x, y + 0.5 - h, x + w, y + 0.5, rnd.choice(cols)); x += w + 0.2
    c.rect(14, 62, 30, 73, '#ce93d8', r=3); c.rect(15.5, 60, 28.5, 66, '#e1bee7', r=2.5)
    c.circ(22, 65, 1.2, '#fff59d', kind='detail')
    c.line([(44, 62), (44, 73)], 0.6, '#6d4c41'); c.ell(40, 59, 48, 63, '#fff59d', kind='glow', a=0.9)
    c.poly([(48, 66), (56, 64), (56, 70), (48, 72)], '#f48fb1'); c.text(52, 68.2, 'TOP', 1.8, '#ffffff', kind='detail')
    glass(c, win)


def crystals(c):
    win = facade(c, '#ede7f6', '#311b92', 'MOON & CRYSTAL', sign_col='#e1bee7')
    c.rect(10, 33, 60, 74, '#311b92', kind='glass', a=0.35)
    for (x, y, h, col) in ((16, 70, 10, '#ce93d8'), (22, 70, 14, '#b39ddb'), (28, 70, 8, '#f8bbd0'), (40, 70, 12, '#80deea'), (47, 70, 9, '#ce93d8'), (53, 70, 13, '#b2ebf2')):
        c.poly([(x - 2.2, y), (x + 2.2, y), (x + 1.6, y - h * 0.75), (x, y - h), (x - 1.6, y - h * 0.75)], col, spec=True)
    c.rect(11, 70, 59, 72, '#7e57c2')
    c.circ(34, 44, 5, '#fff9c4', kind='glow'); c.circ(36.4, 42.4, 4.4, '#311b92')
    for (x, y) in ((18, 38), (24, 44), (48, 37), (54, 45), (44, 49)):
        c.poly([(x, y - 1.5), (x + 0.4, y - 0.4), (x + 1.5, y), (x + 0.4, y + 0.4), (x, y + 1.5), (x - 0.4, y + 0.4), (x - 1.5, y), (x - 0.4, y - 0.4)], '#fff59d', kind='glow')
    for k, sym in enumerate('ABC'):
        c.circ(30 + k * 5, 57, 2, '#ede7f6'); c.text(30 + k * 5, 57.2, ['*', '+', 'o'][k], 2.4, '#7e57c2', kind='detail')
    glass(c, win)


def catcafe(c):
    win = facade(c, '#fff3e0', '#ff8a65', 'CAT CAFE', sign_col='#ffffff', awning=('#ffab91', '#fff3e0'))
    c.rect(11, 64, 59, 66, '#a1887f'); c.rect(14, 66, 16, 74, '#a1887f'); c.rect(54, 66, 56, 74, '#a1887f')
    def cat(x, y, col, s=1.0):
        c.ell(x - 4 * s, y - 3 * s, x + 4 * s, y + 2 * s, col)
        c.circ(x + 3.2 * s, y - 4 * s, 2.6 * s, col)
        c.poly([(x + 1.2 * s, y - 5.6 * s), (x + 1.8 * s, y - 8 * s), (x + 3 * s, y - 6.2 * s)], col)
        c.poly([(x + 3.6 * s, y - 6.2 * s), (x + 4.8 * s, y - 8 * s), (x + 5.3 * s, y - 5.6 * s)], col)
        c.circ(x + 2.4 * s, y - 4.2 * s, 0.35, '#212121', kind='detail'); c.circ(x + 4.2 * s, y - 4.2 * s, 0.35, '#212121', kind='detail')
        c.line([(x - 4 * s, y), (x - 6.5 * s, y - 3 * s)], 0.9 * s, col)
    cat(22, 62, '#ffb74d'); cat(44, 62, '#9e9e9e', 0.9); cat(30, 47, '#fafafa', 0.8)
    c.rect(24, 48, 38, 50, '#a1887f'); c.rect(30, 50, 32, 64, '#a1887f')
    c.rect(36, 58, 40, 63.6, '#ffffff', r=0.5); c.ell(36, 57, 40, 58.6, '#8d6e63')
    c.circ(53, 41, 3, '#fff59d', kind='glow')
    glass(c, win)


def photobooth(c):
    win = facade(c, '#fce4ec', '#ff4081', 'PHOTO STICKER', sign_col='#ffffff', awning=('#ff80ab', '#ffffff'))
    for x0, col in ((12, '#80deea'), (35, '#ce93d8')):
        c.rect(x0, 36, x0 + 22, 74, col, r=1.5)
        c.rect(x0 + 2, 38, x0 + 20, 54, '#ffffff', r=1)
        c.rect(x0 + 4, 40, x0 + 18, 52, '#fce4ec', kind='glow')
        c.multi([('ell', (x0 + 7, 43, x0 + 11, 47)), ('ell', (x0 + 10.6, 43, x0 + 14.6, 47)), ('poly', [(x0 + 7.2, 46), (x0 + 14.4, 46), (x0 + 10.8, 50.5)])], '#ff4081')
        c.rect(x0 + 2, 56, x0 + 20, 72, adj(col, l=0.85), r=1)
        for k in range(3): c.line([(x0 + 4 + k * 6, 57), (x0 + 4 + k * 6, 71)], 0.4, '#ffffff', kind='detail', a=0.7)
    for k in range(4):
        x = 15 + k * 11; c.rect(x, 33.5, x + 4, 36.5, ['#fff59d', '#80deea', '#f48fb1', '#a5d6a7'][k], r=0.4, kind='detail')
    glass(c, win)


def studio(c):
    win = facade(c, '#f3e5f5', '#ab47bc', 'GLOW STUDIO', sign_col='#ffffff')
    c.rect(12, 35, 26, 48, '#f8bbd0', r=0.5)
    c.text(19, 39, 'PILATES', 2.2, '#ab47bc', kind='detail'); c.text(19, 42.6, 'YOGA', 2.2, '#ab47bc', kind='detail'); c.text(19, 46, 'DANCE', 2.2, '#ab47bc', kind='detail')
    c.rect(30, 62, 50, 66, '#ce93d8', r=1)
    c.line([(31, 62), (31, 56)], 0.6, '#9e9e9e', kind='detail'); c.line([(49, 62), (49, 56)], 0.6, '#9e9e9e', kind='detail')
    c.rect(36, 60, 44, 62, '#f8bbd0', r=0.6)
    c.poly([(12, 72), (26, 72), (28, 74), (10, 74)], '#80cbc4')
    c.rect(13, 62, 25, 66, '#b39ddb', r=2)
    for k, col in enumerate(['#f48fb1', '#ce93d8', '#80deea']):
        c.rect(52 + k * 2.4, 64, 53.8 + k * 2.4, 72, col, r=0.4)
    c.circ(40, 42, 4.4, '#e1bee7'); c.circ(40, 42, 2, '#f3e5f5')
    glass(c, win)
    c.multi([('poly', [(48, 25.5), (42.5, 22.5), (42.5, 28.5)]), ('poly', [(48, 25.5), (53.5, 22.5), (53.5, 28.5)])], '#ffffff', a=0.0)


def entrance(c):
    """atrium entrance with big glass doors (W=96,H=80)"""
    c.rect(2, 6, 94, 79, '#ffffff')
    c.rect(1, 3, 95, 7, '#e0e0e0')
    c.rect(12, 9, 84, 22, '#ff80ab', r=3)
    c.text(48, 15.6, 'WELCOME', 8.4, '#ffffff', kind='text')
    c.chord(18, 24, 78, 64, 180, 360, '#e1f5fe', kind='glass')
    for k in range(5): c.line([(48, 44), (48 + 30 * math.cos(math.radians(180 + k * 45)), 44 + 20 * math.sin(math.radians(180 + k * 45)))], 0.5, '#bdbdbd', kind='detail')
    c.rect(18, 44, 78, 79, '#b3e5fc', kind='glass')
    for x in (18, 33, 48, 63, 78): c.line([(x, 44), (x, 79)], 0.8, '#bdbdbd', kind='detail')
    for x in (30.5, 35.5, 60.5, 65.5): c.rect(x, 58, x + 1.0, 66, '#e0e0e0')
    c.rect(6, 40, 14, 79, '#f8bbd0', r=1); c.rect(82, 40, 90, 79, '#f8bbd0', r=1)
    for x in (10, 86):
        for a in range(7): c.circ(x + 3 * math.cos(a), 36 + 2.4 * math.sin(a), 2.0, '#81c784')
        c.circ(x, 34, 1.2, '#f48fb1')


STORES = [('boba', boba), ('bakery', bakery), ('nails', nails), ('skincare', skincare), ('perfume', perfume),
          ('salon', salon), ('boutique', boutique), ('charms', charms), ('blindbox', blindbox), ('florist', florist),
          ('stationery', stationery), ('books', books), ('crystals', crystals), ('catcafe', catcafe),
          ('photobooth', photobooth), ('studio', studio), ('lease', lease), ('construction', construction), ('entrance', entrance)]
