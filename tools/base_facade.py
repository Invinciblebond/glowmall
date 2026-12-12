import math
from engine import adj, mix

W, H = 96, 80

def facade(c, wall, accent, sign, sign_col='#ffffff', awning=None, door=True, win=(10, 33, 60, 74), sign_kind='text'):
    c.shadow(48, 79, 46, 1.4, a=0.22)
    c.rect(2, 6, 94, 79, wall)
    for x in (2, 88):
        c.rect(x, 6, x + 6, 79, adj(wall, l=0.86))
        c.rect(x + 0.6, 76, x + 5.4, 79, adj(wall, l=0.7), kind='detail')
    c.rect(1, 3, 95, 7, adj(wall, l=0.72))
    # sign band
    c.rect(9, 9, 87, 21, accent, r=1.5)
    c.text(48, 15.4, sign, min(8.2, 118 / max(1, len(sign))), sign_col, kind=sign_kind)
    for x in range(12, 86, 6):
        c.circ(x, 8.2, 0.5, '#fff3b0', kind='glow')
    if awning:
        a1, a2 = awning
        n = 10
        for i in range(n):
            x0 = 8 + i * 80 / n
            c.poly([(x0, 22.5), (x0 + 8, 22.5), (x0 + 8.6, 28.5), (x0 - 0.6, 28.5)], a1 if i % 2 == 0 else a2, kind='body', flat=True)
        for i in range(n):
            x0 = 8 + i * 80 / n
            c.chord(x0 - 0.6, 26.5, x0 + 8.6, 31, 0, 180, a1 if i % 2 == 0 else a2)
        c.rect(7.4, 22, 88.6, 23.2, adj(a1, l=0.6), kind='detail')
    x0, y0, x1, y1 = win
    c.rect(x0 - 1.4, y0 - 1.4, x1 + 1.4, y1 + 1.4, adj(wall, l=0.55))
    c.rect(x0, y0, x1, y1, '#cfe4ee', kind='glass')
    c.rect(x0, y0 + (y1 - y0) * 0.55, x1, y1, '#bcd3de', kind='glass', a=0.6)
    if door:
        dx0, dx1 = 66, 84
        c.rect(dx0 - 1.2, 33 - 1.2, dx1 + 1.2, 79, adj(wall, l=0.45))
        c.rect(dx0, 33, dx1, 79, '#bcd9e6', kind='glass')
        c.line([(75, 33), (75, 79)], 0.7, adj(wall, l=0.45), cap=False, kind='detail')
        c.rect(72.6, 52, 73.6, 60, '#d9d9d9')
        c.rect(76.4, 52, 77.4, 60, '#d9d9d9')
        c.rect(68, 40, 74, 44, '#e74c3c', r=0.6, kind='detail')
        c.text(71, 42.1, 'OPEN', 2.4, '#ffffff', kind='detail')
    return win


def glass(c, win):
    x0, y0, x1, y1 = win
    c.poly([(x0 + 4, y0), (x0 + 10, y0), (x0 + 2, y1 * 0.5 + y0 * 0.5), (x0, y1 * 0.5 + y0 * 0.5 - 1), (x0, y0 + 4)], '#ffffff', kind='detail', a=0.28)
    c.poly([(x1 - 10, y0), (x1 - 7, y0), (x1 - 20, y1), (x1 - 23, y1)], '#ffffff', kind='detail', a=0.18)


def shelf(c, x0, x1, y, col='#8b5a2b'):
    c.rect(x0, y, x1, y + 1.2, col)


def boutique(c):
    win = facade(c, '#f6e7ea', '#d94f7a', 'BOUTIQUE', awning=('#d94f7a', '#ffffff'))
    # rack
    c.line([(14, 44), (40, 44)], 0.6, '#9a9a9a', kind='detail')
    for x, col in zip(range(16, 40, 5), ['#3c6e71', '#f4a261', '#e76f51', '#264653', '#e9c46a']):
        c.line([(x, 44), (x, 45.5)], 0.3, '#777777', kind='detail')
        c.poly([(x - 2, 45.5), (x + 2, 45.5), (x + 2.6, 47.5), (x + 1.8, 47.5), (x + 1.8, 55), (x - 1.8, 55), (x - 1.8, 47.5), (x - 2.6, 47.5)], col)
def lease(c):
    win = facade(c, '#d9d4cc', '#6b7280', 'FOR LEASE', sign_col='#ffffff', door=False, win=(10, 33, 86, 74))
    c.rect(10, 33, 86, 74, '#c9a66b', kind='body')
    for k in range(5): c.line([(10 + k * 17, 33), (18 + k * 17, 74)], 0.25, '#a8834d', kind='detail', a=0.6)
    c.rect(28, 42, 68, 60, '#ffffff', r=1)
    c.text(48, 47, 'AVAILABLE', 4.2, '#b91c1c', kind='detail')
    c.text(48, 54, '$2500 / MO', 3.0, '#111827', kind='detail')
    c.rect(30, 62, 66, 64, '#b91c1c', kind='detail', a=0.0)
    c.poly([(70, 60), (76, 60), (80, 64), (76, 68), (70, 68)], '#fbbf24')
    c.text(74.5, 64, 'BUY', 2.2, '#111827', kind='detail')


def construction(c):
    c.shadow(48, 79, 46, 1.4, a=0.22)
    c.rect(4, 14, 92, 79, '#cbd5e1')
    for k in range(9): c.line([(6 + k * 10.5, 14), (6 + k * 10.5, 79)], 0.25, '#94a3b8', kind='detail')
    # scaffolding
    for x in (8, 32, 56, 80):
        c.line([(x, 10), (x, 79)], 1.0, '#64748b')
    for y in (10, 34, 58):
        c.rect(6, y, 90, y + 2.2, '#a16207')
    for x0 in (8, 32, 56):
        c.line([(x0, 12), (x0 + 24, 34)], 0.6, '#64748b', kind='detail'); c.line([(x0, 36), (x0 + 24, 58)], 0.6, '#64748b', kind='detail')
    # banner
    c.rect(18, 40, 78, 52, '#facc15', r=0.8)
    c.text(48, 46.2, 'COMING SOON', 5.4, '#111827', kind='detail')
    # hazard barrier
    c.rect(10, 66, 86, 71, '#ffffff')
    for i in range(10):
        x = 10 + i * 8
        c.poly([(x, 66), (x + 4, 66), (x + 1, 71), (x - 3, 71)], '#ef4444', kind='detail')
    c.line([(14, 71), (14, 79)], 1, '#334155'); c.line([(82, 71), (82, 79)], 1, '#334155')
    # cones
    for x in (24, 70):
        c.poly([(x - 3.2, 78.5), (x - 0.8, 70), (x + 0.8, 70), (x + 3.2, 78.5)], '#f97316')
        c.rect(x - 2.2, 73.5, x + 2.2, 75, '#ffffff', kind='detail')
        c.rect(x - 4.2, 78, x + 4.2, 79.5, '#c2410c', r=0.3)
    c.circ(86, 9, 1.4, '#f97316', kind='glow')


