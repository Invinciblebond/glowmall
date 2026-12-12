"""Layered dress-up character renderer (stylized style).
Every frame is drawn as separate parts so outfits/hair/skin can be mixed at runtime.
Tinted categories are rendered in light grey and multiplied by a colour in-game."""
import math
from engine import adj

GREY = '#f0f0f0'
SKINS = ['#f6d3b6', '#e8b48c', '#c98d62', '#9a6342', '#6b4029']
HAIRS = ['long', 'bun', 'ponytail', 'afro', 'bob', 'pigtails', 'short']
TOPS = ['tee', 'puff', 'hoodie', 'cardigan', 'crop', 'dress']
BOTTOMS = ['jeans', 'skirt', 'shorts', 'flare']
SHOES = ['sneakers', 'boots']
ACCS = ['none', 'bow', 'glasses', 'headband', 'beret', 'tote']
CATS = {'skin': SKINS, 'hair': HAIRS, 'top': TOPS, 'bottom': BOTTOMS, 'shoes': SHOES, 'acc': ACCS}
TINTED = {'hair', 'top', 'bottom', 'shoes'}

H_DEF, FEET = 44.0, 46.0


def metrics(st, H=None):
    H = H or H_DEF
    hh = H * st.hr; hw = hh * st.hwr; nk = st.nk
    rest = H - hh - nk; torso = rest * 0.47; legs = rest - torso
    return dict(H=H, hh=hh, hw=hw, nk=nk, torso=torso, legs=legs, sw=st.sw, hipw=st.sw * 0.78, aw=st.aw, lw=st.lw)


def front_joints(st, pose, f, t, H=None, cx=16.0):
    M = metrics(st, H)
    legs, torso, sw, hipw = M['legs'], M['torso'], M['sw'], M['hipw']
    bob = [0, -0.6, 0, -0.6][f % 4] if pose == 'walk' else (0.3 if pose == 'idle2' else 0)
    hip_y = FEET - legs + bob
    if pose == 'squat': hip_y += legs * 0.34 * t
    sh_y = hip_y - torso
    armlen = torso * 0.95 + legs * 0.22
    J = dict(M=M, cx=cx, hip_y=hip_y, sh_y=sh_y, head_bot=sh_y - M['nk'] + 0.6, armlen=armlen)
    J['head_top'] = J['head_bot'] - M['hh']
    L = {}
    for side, sg in (('L', -1), ('R', 1)):
        hx = cx + sg * hipw * 0.26; ax, ay = hx, FEET - 1.3
        kx, ky = hx, hip_y + (ay - hip_y) * 0.5
        if pose == 'walk' and ((f % 4 == 1 and side == 'L') or (f % 4 == 3 and side == 'R')):
            ay -= 1.8; ky -= 0.9; ax -= sg * 0.3
        if pose == 'squat':
            kx = hx + sg * 2.6 * t; ky = hip_y + (ay - hip_y) * (0.5 - 0.12 * t); ax = hx + sg * 0.6 * t
        L[side] = [(hx, hip_y + 0.8), (kx, ky), (ax, ay)]
    J['legs'] = L
    A = {}
    for side, sg in (('L', -1), ('R', 1)):
        sx = cx + sg * (sw / 2 - M['aw'] * 0.4); sy = sh_y + M['aw'] * 0.55
        ex, ey = cx + sg * (sw / 2 + 0.2), sy + armlen * 0.48
        hx2, hy = cx + sg * (sw / 2 + 0.5), sy + armlen
        if pose == 'walk':
            if (f % 4 == 1 and side == 'R') or (f % 4 == 3 and side == 'L'): hy -= 1.6; hx2 -= sg * 0.9; ey -= 0.4
            if (f % 4 == 1 and side == 'L') or (f % 4 == 3 and side == 'R'): hy -= 0.4; hx2 += sg * 0.5
        if pose == 'idle2': hx2 += sg * 0.3; hy -= 0.4
        if pose == 'wave' and side == 'R':
            ex, ey = cx + sw / 2 + 2.2, sy + 1.0; hx2, hy = cx + sw / 2 + 3.0, J['head_top'] + 2
        if pose == 'squat':
            ex = cx + sg * (sw / 2 + 0.8); ey = sy + armlen * 0.35
            hx2 = cx + sg * (1.2 + 2.2 * (1 - t)); hy = sy + armlen * (0.45 - 0.1 * t)
        if pose == 'curl':
            ex, ey = cx + sg * (sw / 2 + 0.6), sy + armlen * 0.46
            L2 = armlen * 0.52; ang = t * math.pi * 0.9
            hx2 = ex - sg * math.sin(ang) * 1.2; hy = ey + L2 * math.cos(ang) * (1 - 0.15 * t)
            if t >= 0.99: hy = ey - L2 * 0.75; hx2 = ex - sg * 0.8
        if pose == 'stretch':
            top = J['head_top'] - 2.0
            hy = (sy + armlen * 0.6) * (1 - t) + top * t
            hx2 = cx + sg * ((sw / 2 + 3.5) * (1 - t) + 0.9 * t)
            ex = cx + sg * ((sw / 2 + 2.2) * (1 - t) + (sw / 2 - 0.2) * t); ey = (sy + 2) * (1 - t) + (sh_y - 3.5) * t
        A[side] = [(sx, sy), (ex, ey), (hx2, hy)]
    J['arms'] = A
    return J


def side_joints(st, f, run=False, H=None, cx=15.0, ground=FEET):
    M = metrics(st, H)
    legs, torso = M['legs'], M['torso']
    if run:
        seq = [(38, 8, -30, -65), (6, -8, -4, -50), (-30, -65, 38, 8)]
        tA, sA, tB, sB = seq[f % 3]; bob = [-1.2, 0, -1.2][f % 3]; lean = 2.0
    else:
        seq = [(18, 6, -18, -24), (2, -3, -10, -40), (-18, -24, 18, 6), (-10, -40, 2, -3)]
        tA, sA, tB, sB = seq[f % 4]; bob = [0, -0.6, 0, -0.6][f % 4]; lean = 0.4
    hip_y = ground - legs + bob + (0.6 if run else 0); sh_y = hip_y - torso
    hip = (cx, hip_y + 0.6); Lt, Ls = legs * 0.5, legs * 0.48
    def leg(ta, sa):
        k = (hip[0] + Lt * math.sin(math.radians(ta)), hip[1] + Lt * math.cos(math.radians(ta)))
        ang = ta + sa if sa < 0 else ta
        return [hip, k, (k[0] + Ls * math.sin(math.radians(ang)), k[1] + Ls * math.cos(math.radians(ang)))]
    armlen = torso * 0.95 + legs * 0.22
    shoulder = (cx + lean * 0.8, sh_y + M['aw'] * 0.6)
    bend = 80 if run else 15
    def arm(ang):
        e = (shoulder[0] + armlen * 0.5 * math.sin(math.radians(ang)), shoulder[1] + armlen * 0.5 * math.cos(math.radians(ang)))
        a2 = ang + bend
        return [shoulder, e, (e[0] + armlen * 0.5 * math.sin(math.radians(a2)), e[1] + armlen * 0.5 * math.cos(math.radians(a2)))]
    hcx = cx + lean
    hb = (hcx - M['hw'] / 2, sh_y - M['nk'] + 0.6 - M['hh'], hcx + M['hw'] / 2, sh_y - M['nk'] + 0.6)
    return dict(M=M, cx=cx, lean=lean, hip_y=hip_y, sh_y=sh_y, near=leg(tA, sA), far=leg(tB, sB),
                nearA=arm(-tA * 1.1), farA=arm(-tB * 1.1), hb=hb, hcx=hcx)


def hair_cap(c, box, col, depth=0.32, fringe='straight', ext=0.5, side_drop=0.15):
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rw, rh = (x1 - x0) / 2 + ext, (y1 - y0) / 2 + ext
    pts = [(cx + rw * math.cos(math.radians(-22 + i * 5.6)), cy - rh * math.sin(math.radians(-22 + i * 5.6))) for i in range(41)]
    pts[0] = (pts[0][0], cy + rh * side_drop); pts[-1] = (pts[-1][0], cy + rh * side_drop)
    fy = y0 + (y1 - y0) * depth
    for i in range(8):
        x = x0 - 0.2 + (x1 - x0 + 0.4) * i / 7
        if fringe == 'straight': y = fy + (0.5 if i % 2 else 0)
        elif fringe == 'side': y = fy - (y1 - y0) * 0.12 + (y1 - y0) * 0.22 * (i / 7) ** 1.4
        else: y = fy - (y1 - y0) * 0.1 * (1 - abs(i / 7 - 0.4) * 2.2)
        pts.append((x, y))
    c.poly(pts, col)


# ------------------------------------------------------------------ FRONT
def draw_front(c, st, O, pose='walk', f=0, t=0.0, H=None):
    """O: dict skin(hex), hair(style), top, bottom, shoes, acc. Parts set via c.cur."""
    J = front_joints(st, pose, f, t, H)
    M = J['M']; cx = J['cx']; skin = O['skin']
    hh, hw = M['hh'], M['hw']
    hb = (cx - hw / 2, J['head_top'], cx + hw / 2, J['head_bot'])
    x0, y0, x1, y1 = hb
    hs = O['hair']; top = O['top']; bot = O['bottom']
    sh_y, hip_y, sw, hipw = J['sh_y'], J['hip_y'], M['sw'], M['hipw']
    # under (props)
    c.cur = 'under'
    if pose == 'squat': c.poly([(3, 45.5), (29, 45.5), (31, 47.6), (1, 47.6)], '#c4b5fd')
    if pose == 'stretch': c.poly([(3, 45.5), (29, 45.5), (31, 47.6), (1, 47.6)], '#99f6e4')
    # hair back
    c.cur = 'hairback'
    if hs == 'long': c.rect(x0 - 0.8, y0 + hh * 0.25, x1 + 0.8, sh_y + M['torso'] * 0.55, GREY, r=hw * 0.3)
    if hs == 'afro': c.circ(cx, y0 + hh * 0.42, min(hw * 0.74, hh * 0.62), GREY)
    if hs == 'ponytail': c.ell(x1 - 0.6, y0 + hh * 0.3, x1 + 2.2, y0 + hh * 1.25, GREY)
    if hs == 'pigtails':
        for sg in (-1, 1):
            c.ell(cx + sg * (hw / 2 + 0.3) - 1.4, y0 + hh * 0.45, cx + sg * (hw / 2 + 0.3) + 1.4, y0 + hh * 1.3, GREY)
    if hs == 'bob': c.rect(x0 - 0.9, y0 + hh * 0.2, x1 + 0.9, y1 + 0.6, GREY, r=hw * 0.35)
    # legs
    c.cur = 'legs'
    for side in 'LR': c.limb(J['legs'][side], M['lw'] * 0.88, skin)
    c.cur = 'bottom'
    if bot in ('jeans', 'flare'):
        for side in 'LR':
            Lg = J['legs'][side]; c.limb(Lg, M['lw'], GREY)
            if bot == 'flare':
                (kx, ky), (ax, ay) = Lg[1], Lg[2]
                c.poly([(kx - M['lw'] / 2, ky), (kx + M['lw'] / 2, ky), (ax + M['lw'] * 0.85, ay + 0.6), (ax - M['lw'] * 0.85, ay + 0.6)], GREY)
    elif bot == 'shorts':
        for side in 'LR':
            h_, k_ = J['legs'][side][0], J['legs'][side][1]
            c.limb([h_, (h_[0] + (k_[0] - h_[0]) * 0.6, h_[1] + (k_[1] - h_[1]) * 0.6)], M['lw'] + 0.6, GREY)
    c.cur = 'shoes'
    for side, sg in (('L', -1), ('R', 1)):
        ax, ay = J['legs'][side][2]
        if O['shoes'] == 'boots': c.rect(ax - 1.9, ay - 5.0, ax + 1.9, ay + 0.5, GREY, r=0.6)
        c.rect(ax - 2.1 + sg * 0.2, ay - 0.9, ax + 2.1 + sg * 0.2, ay + 1.7, GREY, r=0.9)
    # body skin (neck + midriff)
    c.cur = 'body'
    c.rect(cx - 1.3, J['head_bot'] - 1.2, cx + 1.3, sh_y + 1.0, adj(skin, l=0.92))
    c.poly([(cx - sw / 2 + 1.4, sh_y + 0.5), (cx + sw / 2 - 1.4, sh_y + 0.5), (cx + hipw / 2 - 0.3, hip_y + 1.2), (cx - hipw / 2 + 0.3, hip_y + 1.2)], skin)
    c.cur = 'waist'
    if bot in ('jeans', 'flare', 'shorts'):
        c.rect(cx - hipw / 2 + 0.1, hip_y - 0.2, cx + hipw / 2 - 0.1, hip_y + 2.2, GREY)
        c.rect(cx - hipw / 2 + 0.2, hip_y + 0.4, cx + hipw / 2 - 0.2, hip_y + 1.2, adj(GREY, l=0.82), kind='detail')
    elif bot == 'skirt':
        L_ = M['legs'] * 0.36
        c.poly([(cx - hipw / 2 + 0.2, hip_y - 0.6), (cx + hipw / 2 - 0.2, hip_y - 0.6), (cx + hipw / 2 + 2.2, hip_y + L_), (cx - hipw / 2 - 2.2, hip_y + L_)], GREY)
        for k in (-1, 0, 1): c.line([(cx + k * 1.6, hip_y + 0.4), (cx + k * 2.4, hip_y + L_ - 0.3)], 0.25, adj(GREY, l=0.8), kind='detail')
    # torso
    c.cur = 'torso'
    tb = hip_y + 1.6 if top not in ('crop',) else hip_y - M['torso'] * 0.32
    if top == 'hoodie': c.ell(cx - sw * 0.38, sh_y - 1.4, cx + sw * 0.38, sh_y + 1.6, adj(GREY, l=0.86))
    if top == 'dress':
        c.poly([(cx - hipw / 2 + 0.3, hip_y - 1), (cx + hipw / 2 - 0.3, hip_y - 1), (cx + hipw / 2 + 2.8, hip_y + M['legs'] * 0.5), (cx - hipw / 2 - 2.8, hip_y + M['legs'] * 0.5)], GREY)
    c.poly([(cx - sw / 2 + 1.2, sh_y), (cx + sw / 2 - 1.2, sh_y), (cx + sw / 2, sh_y + 1.6), (cx + hipw / 2, tb),
            (cx - hipw / 2, tb), (cx - sw / 2, sh_y + 1.6)], GREY)
    if top in ('tee', 'crop', 'puff', 'dress'):
        c.chord(cx - 1.8, sh_y - 1.2, cx + 1.8, sh_y + 1.6, 0, 180, skin if top != 'tee' else adj(skin, l=0.92), kind='detail')
    if top == 'hoodie':
        c.rect(cx - sw * 0.28, hip_y - M['torso'] * 0.35, cx + sw * 0.28, hip_y + 0.8, adj(GREY, l=0.88), kind='detail', r=0.6)
        for sg in (-1, 1): c.line([(cx + sg * 0.8, sh_y + 0.4), (cx + sg * 0.9, sh_y + 3.0)], 0.25, '#ffffff', kind='detail')
    if top == 'cardigan':
        c.line([(cx, sh_y + 0.6), (cx, tb - 0.4)], 0.35, adj(GREY, l=0.7), kind='detail')
        for k in range(3): c.circ(cx + 0.6, sh_y + 2.2 + k * M['torso'] * 0.24, 0.32, adj(GREY, l=0.6), kind='detail')
    if top in ('puff', 'dress'):
        for sg in (-1, 1): c.poly([(cx, sh_y + 2.2), (cx + sg * 1.8, sh_y + 1.2), (cx + sg * 1.8, sh_y + 3.2)], adj(GREY, l=0.75), kind='detail')
        c.circ(cx, sh_y + 2.2, 0.5, adj(GREY, l=0.7), kind='detail')
    # arms
    c.cur = 'arms'
    for side in 'LR': c.limb(J['arms'][side], M['aw'] * 0.86, skin)
    c.cur = 'sleeves'
    for side in 'LR':
        A = J['arms'][side]; s0, e0, h0 = A
        if top in ('hoodie', 'cardigan'):
            hx_, hy_ = h0; ex_, ey_ = e0
            hh2 = (ex_ + (hx_ - ex_) * 0.8, ey_ + (hy_ - ey_) * 0.8)
            c.limb([s0, e0, hh2], M['aw'], GREY)
        elif top in ('tee', 'dress'):
            c.limb([s0, (s0[0] + (e0[0] - s0[0]) * 0.55, s0[1] + (e0[1] - s0[1]) * 0.55)], M['aw'] + 0.4, GREY)
        elif top == 'puff':
            c.circ(s0[0] + (e0[0] - s0[0]) * 0.25, s0[1] + (e0[1] - s0[1]) * 0.25, M['aw'] * 0.85, GREY)
    c.cur = 'hands'
    for side in 'LR':
        hx_, hy_ = J['arms'][side][2]; c.circ(hx_, hy_, M['aw'] * 0.58, skin)
    # head
    c.cur = 'head'
    c.ell(x0 - 0.7, y0 + hh * 0.42, x0 + 1.0, y0 + hh * 0.68, adj(skin, l=0.95))
    c.ell(x1 - 1.0, y0 + hh * 0.42, x1 + 0.7, y0 + hh * 0.68, adj(skin, l=0.95))
    c.rect(x0, y0, x1, y1, skin, r=0.45 * min(hw, hh))
    ey = y0 + hh * 0.56; ex = hw * 0.22
    for sg in (-1, 1):
        x = cx + sg * ex
        c.ell(x - 0.6, ey - 0.8, x + 0.6, ey + 0.8, '#2a1d1a', kind='detail')
        c.circ(x - 0.15, ey - 0.3, 0.22, '#ffffff', kind='detail')
        c.line([(x - 0.85, ey - 1.55), (x + 0.8, ey - 1.7 - 0.1 * sg)], 0.32, '#4a2f25', kind='detail')
        c.line([(x + sg * 0.45, ey - 0.75), (x + sg * 0.95, ey - 1.05)], 0.22, '#2a1d1a', kind='detail')
        c.ell(x - 1.1 + sg * 0.3, ey + 1.1, x + 0.7 + sg * 0.3, ey + 1.8, '#ff9eb0', kind='detail', a=0.55)
    c.arc(cx - 0.9, ey + 0.8, cx + 0.9, ey + 2.2, 20, 160, 0.32, '#b8505a', kind='detail')
    # hair front
    c.cur = 'hairfront'
    if hs in ('long', 'bob'):
        hair_cap(c, hb, GREY, 0.3, 'part', side_drop=0.4)
        if hs == 'long':
            for xx in (x0 + 0.3, x1 - 0.3): c.limb([(xx, y0 + hh * 0.4), (xx + (0.2 if xx < cx else -0.2), y1 + hh * 0.18)], hw * 0.2, GREY)
    elif hs == 'bun':
        c.circ(cx, y0 - 0.5, hh * 0.24, GREY); hair_cap(c, hb, GREY, 0.26, 'part')
    elif hs in ('ponytail',): hair_cap(c, hb, GREY, 0.3, 'side')
    elif hs == 'pigtails':
        hair_cap(c, hb, GREY, 0.28, 'straight')
        for sg in (-1, 1): c.circ(cx + sg * hw * 0.42, y0 + 0.2, hh * 0.18, GREY)
    elif hs == 'afro':
        for i in range(7):
            a = math.radians(200 - i * 36.6)
            c.circ(cx + hw * 0.52 * math.cos(a), y0 + hh * 0.28 - hh * 0.35 * math.sin(a), hw * 0.25, GREY)
    elif hs == 'short': hair_cap(c, hb, GREY, 0.28, 'side')
    # accessories
    c.cur = 'acc'
    acc = O.get('acc', 'none')
    if acc == 'bow':
        bx, by = cx + hw * 0.32, y0 + 0.4
        c.poly([(bx, by), (bx - 2.4, by - 1.4), (bx - 2.4, by + 1.4)], '#ff6fa5'); c.poly([(bx, by), (bx + 2.4, by - 1.4), (bx + 2.4, by + 1.4)], '#ff6fa5')
        c.circ(bx, by, 0.65, '#ff4f8e')
    elif acc == 'glasses':
        gy = ey; r = 1.05
        for sg in (-1, 1): c.arc(cx + sg * ex - r, gy - r, cx + sg * ex + r, gy + r, 0, 360, 0.3, '#3b2a2a', kind='detail')
        c.line([(cx - ex + r, gy), (cx + ex - r, gy)], 0.28, '#3b2a2a', kind='detail')
    elif acc == 'headband':
        c.arc(x0 - 0.5, y0 - 0.5, x1 + 0.5, y0 + hh * 0.9, 200, 340, 0.8, '#a78bfa')
    elif acc == 'beret':
        c.ell(x0 - 1.0, y0 - 1.6, x1 + 0.6, y0 + 2.4, '#c2185b'); c.circ(cx + 0.5, y0 - 1.6, 0.5, '#c2185b')
    elif acc == 'tote' and pose in ('walk', 'idle2'):
        hx_, hy_ = J['arms']['L'][2]
        c.line([(hx_ + 0.6, J['sh_y'] + 0.8), (hx_ + 0.2, hy_ - 1.0)], 0.3, '#a16207', kind='detail')
        c.rect(hx_ - 2.6, hy_ - 1.4, hx_ + 1.4, hy_ + 3.8, '#fde68a', r=0.5)
        c.circ(hx_ - 0.6, hy_ + 1.2, 0.8, '#fb7185', kind='detail')
    # held
    c.cur = 'held'
    if pose == 'curl':
        for side in 'LR':
            hx_, hy_ = J['arms'][side][2]
            c.rect(hx_ - 2.2, hy_ - 0.3, hx_ + 2.2, hy_ + 0.3, '#9ca3af', kind='detail')
            c.rect(hx_ - 2.8, hy_ - 1.3, hx_ - 1.4, hy_ + 1.3, '#f472b6', r=0.4); c.rect(hx_ + 1.4, hy_ - 1.3, hx_ + 2.8, hy_ + 1.3, '#f472b6', r=0.4)
    if pose == 'wave':
        pass


# ------------------------------------------------------------------ SIDE (facing right)
def draw_side(c, st, O, f=0, run=False, H=None):
    J = side_joints(st, f, run, H, cx=13 if run else 15, ground=44.6 if run else FEET)
    M = J['M']; skin = O['skin']; top = O['top']; bot = O['bottom']; hs = O['hair']
    hh, hw = M['hh'], M['hw']; x0, y0, x1, y1 = J['hb']; cx = J['cx']; lean = J['lean']
    sh_y, hip_y = J['sh_y'], J['hip_y']
    dk = lambda col: adj(col, l=0.8)
    c.cur = 'under'
    if run:
        c.poly([(1, 44.5), (27, 44.5), (28, 47.5), (2, 47.5)], '#4b5563')
        c.rect(2, 44.6, 27, 45.6, '#6b7280', kind='detail')
        c.line([(26, 45), (28.5, 27)], 1.1, '#f9a8d4')
        c.rect(25, 23, 31, 28, '#831843', r=0.6); c.rect(25.7, 23.7, 30.3, 26.4, '#fbcfe8', kind='glow')
    c.cur = 'hairback'
    if hs == 'long': c.rect(x0 - 1.0, y0 + hh * 0.3, x0 + hw * 0.55, sh_y + M['torso'] * 0.5, GREY, r=hw * 0.25)
    if hs == 'ponytail': c.limb([(x0 + 0.5, y0 + hh * 0.35), (x0 - 1.8, y0 + hh * 0.7), (x0 - 1.2, y0 + hh * 1.1)], hw * 0.22, GREY)
    if hs == 'afro': c.circ(J['hcx'] - hw * 0.12, y0 + hh * 0.42, min(hw * 0.72, hh * 0.62), GREY)
    if hs == 'bob': c.rect(x0 - 0.9, y0 + hh * 0.2, x0 + hw * 0.7, y1 + 0.5, GREY, r=hw * 0.3)
    if hs == 'pigtails': c.ell(x0 - 1.4, y0 + hh * 0.45, x0 + 1.4, y0 + hh * 1.3, GREY)
    def leg_parts(Lg, far):
        c.cur = 'farlegs' if far else 'legs'
        c.limb(Lg, M['lw'] * 0.88, dk(skin) if far else skin)
        c.cur = 'farbottom' if far else 'bottom'
        col = adj(GREY, l=0.82) if far else GREY
        if bot in ('jeans', 'flare'):
            c.limb(Lg, M['lw'], col)
            if bot == 'flare':
                (kx, ky), (ax, ay) = Lg[1], Lg[2]
                c.poly([(kx - M['lw'] / 2, ky), (kx + M['lw'] / 2, ky), (ax + M['lw'] * 0.8, ay + 0.5), (ax - M['lw'] * 0.8, ay + 0.5)], col)
        elif bot == 'shorts':
            h_, k_ = Lg[0], Lg[1]
            c.limb([h_, (h_[0] + (k_[0] - h_[0]) * 0.6, h_[1] + (k_[1] - h_[1]) * 0.6)], M['lw'] + 0.6, col)
        c.cur = 'farshoes' if far else 'shoes'
        ax, ay = Lg[2]
        if O['shoes'] == 'boots': c.rect(ax - 1.6, ay - 5.0, ax + 1.8, ay + 0.5, col, r=0.6)
        c.rect(ax - 1.4, ay - 1.0, ax + 3.0, ay + 1.4, col, r=0.9)
    def arm_parts(A, far):
        c.cur = 'fararm' if far else 'arms'
        c.limb(A, M['aw'] * 0.86, dk(skin) if far else skin)
        c.cur = 'farsleeve' if far else 'sleeves'
        col = adj(GREY, l=0.82) if far else GREY
        s0, e0, h0 = A
        if top in ('hoodie', 'cardigan'):
            c.limb([s0, e0, (e0[0] + (h0[0] - e0[0]) * 0.8, e0[1] + (h0[1] - e0[1]) * 0.8)], M['aw'], col)
        elif top in ('tee', 'dress'):
            c.limb([s0, ((s0[0] + e0[0]) / 2, (s0[1] + e0[1]) / 2)], M['aw'] + 0.4, col)
        elif top == 'puff':
            c.circ(s0[0] + (e0[0] - s0[0]) * 0.25, s0[1] + (e0[1] - s0[1]) * 0.25, M['aw'] * 0.85, col)
        c.cur = 'farhand' if far else 'hands'
        c.circ(h0[0], h0[1], M['aw'] * 0.58, dk(skin) if far else skin)
    arm_parts(J['farA'], True)
    leg_parts(J['far'], True)
    leg_parts(J['near'], False)
    tw = M['sw'] * 0.58
    c.cur = 'body'
    c.rect(J['hcx'] - 1.2, y1 - 1.2, J['hcx'] + 1.2, sh_y + 1, adj(skin, l=0.92))
    c.poly([(cx - tw / 2 + lean * 0.8 + 0.3, sh_y + 0.4), (cx + tw / 2 + lean * 0.8 - 0.3, sh_y + 0.4), (cx + tw / 2 - 0.3, hip_y + 1.2), (cx - tw / 2 + 0.3, hip_y + 1.2)], skin)
    c.cur = 'waist'
    if bot == 'skirt':
        c.poly([(cx - tw / 2, hip_y - 0.6), (cx + tw / 2, hip_y - 0.6), (cx + tw / 2 + 2.2, hip_y + M['legs'] * 0.36), (cx - tw / 2 - 1.8, hip_y + M['legs'] * 0.36)], GREY)
    elif bot in ('jeans', 'flare', 'shorts'):
        c.rect(cx - tw / 2, hip_y - 0.4, cx + tw / 2, hip_y + 2.2, GREY)
    c.cur = 'torso'
    tb = hip_y + 1.6 if top != 'crop' else hip_y - M['torso'] * 0.32
    if top == 'dress':
        c.poly([(cx - tw / 2, hip_y - 1), (cx + tw / 2, hip_y - 1), (cx + tw / 2 + 2.4, hip_y + M['legs'] * 0.5), (cx - tw / 2 - 2.0, hip_y + M['legs'] * 0.5)], GREY)
    c.poly([(cx - tw / 2 + lean * 0.8, sh_y), (cx + tw / 2 + lean * 0.8, sh_y), (cx + tw / 2, tb), (cx - tw / 2, tb)], GREY)
    if top == 'hoodie': c.ell(cx - tw / 2 - 0.8 + lean, sh_y - 1.5, cx + 0.5 + lean, sh_y + 2.0, adj(GREY, l=0.86))
    c.cur = 'head'
    c.rect(x0, y0, x1, y1, skin, r=0.45 * min(hw, hh))
    c.circ(x1 - 0.1, y0 + hh * 0.68, 0.55, adj(skin, l=0.92), kind='detail')
    ey = y0 + hh * 0.56; ex = x1 - hw * 0.22
    c.ell(ex - 0.5, ey - 0.75, ex + 0.5, ey + 0.75, '#2a1d1a', kind='detail')
    c.circ(ex - 0.1, ey - 0.3, 0.2, '#ffffff', kind='detail')
    c.line([(ex - 0.8, ey - 1.5), (ex + 0.7, ey - 1.6)], 0.3, '#4a2f25', kind='detail')
    c.ell(ex - 1.6, ey + 1.1, ex + 0.1, ey + 1.8, '#ff9eb0', kind='detail', a=0.55)
    c.ell(x0 + hw * 0.32, y0 + hh * 0.45, x0 + hw * 0.52, y0 + hh * 0.7, adj(skin, l=0.93))
    c.cur = 'hairfront'
    cxh, cyh = (x0 + x1) / 2, (y0 + y1) / 2; rw, rh = hw / 2 + 0.5, hh / 2 + 0.5
    if hs == 'afro':
        for i in range(6):
            a = math.radians(60 + i * 30)
            c.circ(cxh + hw * 0.45 * math.cos(a), cyh - hh * 0.38 * math.sin(a), hw * 0.26, GREY)
    else:
        pts = [(cxh + rw * math.cos(math.radians(55 + i * 175 / 30)), cyh - rh * math.sin(math.radians(55 + i * 175 / 30))) for i in range(31)]
        pts += [(x0 + hw * 0.35, y0 + hh * 0.42), (x0 + hw * 0.62, y0 + hh * 0.3), (x1 - hw * 0.05, y0 + hh * 0.28)]
        c.poly(pts, GREY)
        if hs == 'bun': c.circ(x0 + hw * 0.3, y0 + 0.2, hh * 0.22, GREY)
        if hs == 'pigtails': c.circ(x0 + hw * 0.3, y0 + 0.4, hh * 0.18, GREY)
    c.cur = 'acc'
    acc = O.get('acc', 'none')
    if acc == 'bow':
        bx, by = x0 + hw * 0.35, y0 + 0.6
        c.poly([(bx, by), (bx - 2.2, by - 1.3), (bx - 2.2, by + 1.3)], '#ff6fa5'); c.poly([(bx, by), (bx + 2.2, by - 1.3), (bx + 2.2, by + 1.3)], '#ff6fa5')
        c.circ(bx, by, 0.6, '#ff4f8e')
    elif acc == 'glasses': c.arc(ex - 1.1, ey - 1.0, ex + 1.1, ey + 1.0, 0, 360, 0.3, '#3b2a2a', kind='detail')
    elif acc == 'headband': c.arc(x0 - 0.4, y0 - 0.5, x1 + 0.4, y0 + hh * 0.9, 200, 330, 0.8, '#a78bfa')
    elif acc == 'beret': c.ell(x0 - 1.4, y0 - 1.6, x1 + 0.2, y0 + 2.4, '#c2185b')
    arm_parts(J['nearA'], False)
    if acc == 'tote' and not run:
        c.cur = 'acc2'
        hx_, hy_ = J['nearA'][2]
        c.rect(hx_ - 2.0, hy_ - 0.6, hx_ + 2.0, hy_ + 4.2, '#fde68a', r=0.5)
        c.circ(hx_, hy_ + 1.8, 0.8, '#fb7185', kind='detail')


FRONT_ORDER = ['under', 'hairback', 'legs', 'bottom', 'shoes', 'body', 'waist', 'torso', 'arms', 'sleeves', 'hands', 'head', 'hairfront', 'acc', 'held']
SIDE_ORDER = ['under', 'hairback', 'fararm', 'farsleeve', 'farhand', 'farlegs', 'farbottom', 'farshoes', 'legs', 'bottom', 'shoes',
              'body', 'waist', 'torso', 'head', 'hairfront', 'acc', 'arms', 'sleeves', 'hands', 'acc2']
PART_CAT = {'under': None, 'held': None, 'hairback': 'hair', 'hairfront': 'hair', 'legs': 'skin', 'farlegs': 'skin', 'body': 'skin', 'arms': 'skin',
            'fararm': 'skin', 'hands': 'skin', 'farhand': 'skin', 'head': 'skin', 'bottom': 'bottom', 'farbottom': 'bottom', 'waist': 'bottom',
            'shoes': 'shoes', 'farshoes': 'shoes', 'torso': 'top', 'sleeves': 'top', 'farsleeve': 'top', 'acc': 'acc', 'acc2': 'acc'}

# frames: name -> (view, pose, f, t, H)
FRAMES = {}
for i in range(4): FRAMES[f'walk{i}'] = ('side', 'walk', i, 0, None)
FRAMES['idle0'] = ('front', 'walk', 0, 0, None)
FRAMES['idle1'] = ('front', 'idle2', 0, 0, None)
FRAMES['wave'] = ('front', 'wave', 0, 0, None)
for i, t in enumerate((0, 0.5, 1)):
    FRAMES[f'pilates{i}'] = ('front', 'squat', 0, t, 38)
    FRAMES[f'curl{i}'] = ('front', 'curl', 0, t, 38)
    FRAMES[f'yoga{i}'] = ('front', 'stretch', 0, t, 38)
    FRAMES[f'run{i}'] = ('side', 'run', i, 0, 39)
