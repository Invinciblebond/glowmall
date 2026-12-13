"""The mall view: pre-rendered layers, sky + skyline, day/night lighting, weather, shoppers, player and pet."""
import math, random, time
import pygame
from . import sim as G, data as D
from .assets import random_outfit, UNIT_PX, hexrgb, outfit_key, fast_sprite

SKY_H = 30; UF_TOP = 30; STORE_H = 80; UF_WALK = 110; RAIL_Y = 124; FASCIA = 136; GF_TOP = 146; GF_WALK = 226; WORLD_H = 262
ENTR_X, ESC_X, LOT0, LOT_W = 0, 100, 172, 100
GF_FEET = (236, 252); UF_FEET = (117, 127)
ESC_BOT = (ESC_X + 9, 246); ESC_TOP = (ESC_X + 56, 122)
PEOPLE = 0.85
WHITE = (255, 255, 255)
SCREEN_BG = (252, 228, 238)   # app background colour (shows where the world does not cover the view)
TINT_CHUNK_PX = 250000        # pixels of the night-tinted background rebuilt per frame (spreads a ~4 MP job over frames)
CHAR_BUILD_BUDGET = 0.003     # s per frame for re-tinting shopper sprites after a light change (others keep the last tint)


def world_w(n): return LOT0 + n * LOT_W + 30
def lot_x(i, n): return LOT0 + (i % n) * LOT_W
def door_x(i, n): return lot_x(i, n) + 75


def lerp(a, b, t): return a + (b - a) * t
def mixc(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


SKY_KEYS = [  # hour, top, bottom
    (0, (14, 16, 48), (46, 32, 84)), (5, (24, 22, 64), (80, 54, 110)), (6.5, (255, 154, 162), (255, 214, 186)),
    (8, (126, 196, 255), (214, 236, 255)), (16.5, (120, 186, 250), (220, 236, 255)), (18.5, (255, 132, 132), (255, 196, 150)),
    (20, (60, 44, 110), (170, 96, 150)), (21.5, (18, 20, 56), (52, 36, 92)), (24, (14, 16, 48), (46, 32, 84))]
TINT_KEYS = [(0, (118, 112, 182)), (5.5, (128, 118, 180)), (7, (255, 220, 214)), (8.5, (255, 255, 255)), (17.5, (255, 252, 246)),
             (19.2, (255, 208, 186)), (20.5, (170, 150, 205)), (22, (120, 114, 184)), (24, (118, 112, 182))]


def keyed(keys, h, idx):
    for (h0, *a), (h1, *b) in zip(keys, keys[1:]):
        if h0 <= h <= h1:
            t = (h - h0) / (h1 - h0)
            return mixc(a[idx], b[idx], t) if idx < len(a) else None
    return keys[0][1 + idx]


class Agent:
    __slots__ = ('O', 'x', 'y', 'floor', 'path', 'state', 'lot', 'vip', 't', 'face', 'alpha', 'emote', 'emote_t', 'speed', 'frame_t',
                 'visits', 'lane', 'done', 'wait')

    def __init__(self, O, x, y, lot, vip):
        self.O = O; self.x = x; self.y = y; self.floor = 0; self.path = []; self.state = 'enter'; self.lot = lot; self.vip = vip
        self.t = 0.0; self.face = 1; self.alpha = 0.0; self.emote = None; self.emote_t = 0.0; self.speed = random.uniform(15, 21)
        self.frame_t = random.random(); self.visits = 0; self.lane = random.uniform(0, 1); self.done = False; self.wait = 0.0


class World:
    def __init__(self, app):
        self.app = app; self.A = app.assets
        self.Z = 2.5; self.cam = 0.0; self.cam_v = 0.0; self.vx = 0; self.vy = 0; self.vy_target = 0; self.view = pygame.Rect(0, 0, 10, 10)
        self.bg = None; self.front = None; self.sig = None; self.city = None; self.cur_tint = (255, 255, 255); self._tinted = None
        self._tjob = None; self._spare = None; self._shown = WHITE; self._white = None; self._prev_tint = None; self._sky_t = -1.0
        self.rail = None; self.decor_sprites = []; self.rail_y = 0
        self.agents = []; self.outfits = []; self.rnd = random.Random(5)
        self.player = dict(x=48.0, y=246.0, floor=0, path=[], face=1, frame_t=0.0, moving=False, wave=0.0)
        self.pet = dict(x=30.0, y=248.0, face=1, frame_t=0.0, moving=False)
        self.particles = []; self.clouds = [(random.uniform(0, 1), random.uniform(0.15, 0.7), random.uniform(0.5, 1.2)) for _ in range(6)]
        self.stars = [(random.random(), random.random(), random.random()) for _ in range(70)]
        self.rain = [(random.random(), random.random()) for _ in range(90)]
        self._sky_cache = {}; self._glow = {}; self.flash = 0.0
        self.max_agents = 40; self.anim_fx = True
        self.selected_lot = None; self.highlight_t = 0.0
        self.skyline = {}

    # ------------------------------------------------------------ setup
    def set_view(self, rect, panel_rect=None, portrait=False):
        self.view = pygame.Rect(rect)
        n = self.n_lots()
        fit = self.view.h / WORLD_H
        r = getattr(self.app, 'r', 1.0)   # render pixels per layout pixel (high-DPI)
        z = max(1.2 * r, min(3.0 * r, fit * (1.0 if not self.app.zoomed else 1.35)))
        if portrait: z = min(3.0 * r, max(z, self.view.w / 260))
        if abs(z - self.Z) > 0.01:
            self.Z = z; self.bg = None; self._glow.clear(); self._sky_cache.clear(); self.A.clear_scaled()
        wh = WORLD_H * self.Z
        avail = self.view.h
        if panel_rect and portrait: avail = max(self.view.h * 0.35, panel_rect.top - self.view.top)
        self.vy_target = self.view.top + max(0, (avail - wh) / 2) if wh < avail else self.view.top + min(0, avail - wh)
        if wh > avail and self.app.focus_floor == 1: self.vy_target = self.view.top
        self.vx = self.view.left

    def n_lots(self): return G.city_def(self.app.S['active_city'])['lots']

    def signature(self):
        S = self.app.S; C = S['cities'][S['active_city']]
        lots = tuple((l['store']['type'], l['store']['level'], S['minute'] < l['store']['opened']) if l['store'] else None for l in C['lots'])
        return (S['active_city'], C['theme'], C['upper'], tuple(C['decor']), lots, round(self.Z, 3), S['mall_name'])

    # ------------------------------------------------------------ background render
    def render_layers(self):
        S = self.app.S; ck = S['active_city']; C = S['cities'][ck]; n = self.n_lots(); Z = self.Z
        theme = self.A.themes[C['theme']]
        W, H = int(world_w(n) * Z), int(WORLD_H * Z)
        scr = pygame.display.get_surface()
        bg = pygame.Surface((W, H), 0, scr) if scr else pygame.Surface((W, H))   # display format: no final convert() copy
        sc = Z / UNIT_PX
        wall = self.A.scaled('misc', 'wall/' + C['theme'], sc); ww = wall.get_width()
        tile = pygame.Surface(wall.get_size(), 0, bg); tile.fill((0, 0, 0)); tile.blit(wall, (0, 0))   # wall over black, once
        for x in range(0, W, ww):   # (tiles never overlap, so opaque copies give exactly the blended result)
            for y in range(0, H, wall.get_height()): bg.blit(tile, (x, y))
        floor = self.A.scaled('misc', 'floor/' + C['theme'], sc); fw = floor.get_width()
        for (y0, y1) in ((UF_WALK, FASCIA), (GF_WALK, WORLD_H)):
            for x in range(0, W, fw):
                y = int(y0 * Z)
                while y < y1 * Z: bg.blit(floor, (x, y)); y += floor.get_height()
        trim = hexrgb(theme['trim'])
        # walkway shading
        shade = pygame.Surface((W, int(10 * Z)), pygame.SRCALPHA)
        for i in range(shade.get_height()): pygame.draw.line(shade, (60, 20, 50, int(70 * (1 - i / shade.get_height()))), (0, i), (W, i))
        bg.blit(shade, (0, int(GF_WALK * Z))); bg.blit(shade, (0, int(UF_WALK * Z)))
        # fascia
        pygame.draw.rect(bg, mixc(trim, (255, 255, 255), 0.35), (0, int(FASCIA * Z), W, int((GF_TOP - FASCIA) * Z)))
        pygame.draw.rect(bg, trim, (0, int((GF_TOP - 2.5) * Z), W, int(2.5 * Z)))
        bg.blit(shade, (0, int(GF_TOP * Z)))
        # atrium (above entrance)
        acc = hexrgb(theme['accent'])
        ar = pygame.Rect(int(6 * Z), int((UF_TOP + 8) * Z), int(84 * Z), int(62 * Z))
        pygame.draw.rect(bg, mixc(acc, (255, 255, 255), 0.75), ar, border_radius=int(30 * Z))
        pygame.draw.rect(bg, acc, ar, max(2, int(1.6 * Z)), border_radius=int(30 * Z))
        f = self.A.text.font(int(8 * Z), 'bold'); f2 = self.A.text.font(int(4.2 * Z), 'medium')
        name = S['mall_name'][:18]
        t1 = f.render(name, True, acc)
        if t1.get_width() > ar.w - 10 * Z: t1 = pygame.transform.smoothscale(t1, (int(ar.w - 10 * Z), int(t1.get_height() * (ar.w - 10 * Z) / t1.get_width())))
        bg.blit(t1, t1.get_rect(center=(ar.centerx, ar.centery - 4 * Z)))
        t2 = f2.render(G.city_def(ck)['name'].upper(), True, mixc(acc, (80, 40, 70), 0.3)); bg.blit(t2, t2.get_rect(center=(ar.centerx, ar.centery + 10 * Z)))
        ch = self.A.scaled('misc', 'decor/chandelier', sc); bg.blit(ch, (int(32 * Z), int(SKY_H * Z)))
        # entrance + escalator
        bg.blit(self.A.scaled('store', 'entrance', sc), (int(ENTR_X * Z), int(GF_TOP * Z)))
        esc = self.A.scaled('misc', 'decor/escalator', sc)   # 64x152 units: top landing at the deck, bottom at the walkway
        bg.blit(esc, (int(ESC_X * Z), int((RAIL_Y - 22) * Z)))
        # lots
        for i, lot in enumerate(C['lots']):
            fl = lot['floor']; x = int(lot_x(i, n) * Z); y = int((UF_TOP if fl == 1 else GF_TOP) * Z)
            st = lot['store']
            if fl == 1 and not C['upper']:
                spr = self.A.scaled('store', 'construction', sc).copy(); spr.set_alpha(150); bg.blit(spr, (x, y))
                continue
            if st is None: key = 'lease'
            elif S['minute'] < st['opened']: key = 'construction'
            else: key = st['type']
            bg.blit(self.A.scaled('store', key, sc), (x, y))
            if st and key != 'construction' and st['level'] > 1:
                for k in range(st['level'] - 1):
                    s = self.A.icon('star', int(7 * Z)); bg.blit(s, (x + int((4 + k * 7.5) * Z), y + int(23 * Z)))
        # upper floor lock banner
        if not C['upper']:
            lab = self.A.text.font(int(6 * Z), 'bold').render('2nd floor - tap to open', True, (255, 255, 255))
            bx = int((LOT0 + n * LOT_W / 2) * Z); r = lab.get_rect(center=(bx, int(70 * Z))).inflate(int(10 * Z), int(5 * Z))
            pygame.draw.rect(bg, (230, 90, 150), r, border_radius=int(8 * Z)); bg.blit(lab, lab.get_rect(center=r.center))
        # front layer as small pieces: a rail strip + decor sprites (big alpha blits are slow in WebAssembly)
        rail = self.A.scaled('misc', 'rail/' + C['theme'], sc)
        strip = pygame.Surface((W, rail.get_height()), pygame.SRCALPHA)
        x = int((ESC_X + 56) * Z)
        while x < W: strip.blit(rail, (x, 0)); x += rail.get_width()
        x = 0; left_end = int((ESC_X + 50) * Z)   # railing runs right up to where the escalator rises through the deck
        strip.set_clip(pygame.Rect(0, 0, left_end, rail.get_height()))
        while x < left_end: strip.blit(rail, (x, 0)); x += rail.get_width()
        strip.set_clip(None)
        self.rail = strip.convert_alpha(); self.rail_y = int(RAIL_Y * Z)
        self.decor_sprites = []
        for slot, key in enumerate(C['decor']):
            if not key: continue
            spr = self.A.scaled('misc', 'decor/' + key, sc * 0.9)
            cx = self.decor_x(slot, n) * Z
            self.decor_sprites.append((spr, int(cx - spr.get_width() / 2), int((WORLD_H - 1) * Z - spr.get_height())))
        self.bg = bg if scr and bg.get_bitsize() == scr.get_bitsize() else bg.convert(); self.front = None; self.sig = self.signature(); self.city = ck
        self._tinted = None; self._tjob = None; self._spare = None
        # display copies of the front pieces, RLE-encoded (cheap to blit; the originals stay readable for tinting)
        self._white = (fast_sprite(self.rail.copy()), [(fast_sprite(spr.copy()), x, y) for spr, x, y in self.decor_sprites])

    def _tint_front(self, tint):
        rail = self.rail.copy(); rail.fill(tint, special_flags=pygame.BLEND_RGB_MULT)
        dec = []
        for spr, x, y in self.decor_sprites:
            s2 = spr.copy(); s2.fill(tint, special_flags=pygame.BLEND_RGB_MULT); dec.append((fast_sprite(s2), x, y))
        return fast_sprite(rail), dec

    def tinted(self, tint):
        """bg / rail / decor multiplied by the light colour. Returns (shown_tint, bg, rail, decor).
        A new colour step is built progressively (TINT_CHUNK_PX per frame) into a back buffer while the previous step stays
        on screen, so dusk/dawn no longer cause a full-world copy+multiply hitch every few seconds."""
        if tint == WHITE:
            if self._shown != WHITE: self._prev_tint = self._shown
            self._shown = WHITE; self._tjob = None; self._tinted = None; self._spare = None   # day: free the big buffers
            return (WHITE, self.bg) + self._white
        cur = self._tinted
        if cur and cur[0] == tint:
            if self._tjob is not None: self._spare = self._tjob['bg']; self._tjob = None
            if self._shown != tint: self._prev_tint = self._shown
            self._shown = tint; return cur
        shown_ok = self._shown == WHITE or (cur and cur[0] == self._shown)
        if not shown_ok:   # nothing valid on screen (fresh background, resize): build synchronously
            bg = self.bg.copy(); bg.fill(tint, special_flags=pygame.BLEND_RGB_MULT)
            self._tinted = (tint, bg) + self._tint_front(tint); self._tjob = None; self._prev_tint = self._shown; self._shown = tint
            return self._tinted
        job = self._tjob
        if job is None:
            back = self._spare if self._spare is not None and self._spare.get_size() == self.bg.get_size() else pygame.Surface(self.bg.get_size()).convert()
            self._spare = None
            job = self._tjob = dict(tint=tint, bg=back, x=0)
        W, H = self.bg.get_size(); cols = max(32, TINT_CHUNK_PX // max(1, H))
        r = pygame.Rect(job['x'], 0, min(cols, W - job['x']), H)
        job['bg'].blit(self.bg, r, r); job['bg'].fill(job['tint'], r, special_flags=pygame.BLEND_RGB_MULT)
        job['x'] += cols
        if job['x'] >= W:   # finished: swap it in (the old tinted buffer becomes the next back buffer)
            if cur: self._spare = cur[1]
            t = job['tint']; self._tinted = (t, job['bg']) + self._tint_front(t); self._tjob = None
            self._prev_tint = self._shown; self._shown = t
            return self._tinted
        if self._shown == WHITE: return (WHITE, self.bg) + self._white
        return cur

    def lot_screen_rect(self, i):
        n = self.n_lots(); Z = self.Z
        fl = 1 if i >= n else 0
        return pygame.Rect(int(self.vx + lot_x(i, n) * Z - self.cam), int(self.vy + (UF_TOP if fl else GF_TOP) * Z), int(96 * Z), int(80 * Z))

    def decor_x(self, slot, n):
        if slot == 0: return 48
        return LOT0 + (slot - 1) * LOT_W - 2

    # ------------------------------------------------------------ agents
    def visit_hook(self, ck, lot_i, vip):
        if len(self.agents) >= self.max_agents: return False
        n = self.n_lots()
        if not self.outfits:
            self.outfits = [random_outfit(random.Random(1000 + i), D.PALETTE) for i in range(32)]
        elif self.rnd.random() < 0.05:
            self.outfits[self.rnd.randrange(len(self.outfits))] = random_outfit(self.rnd, D.PALETTE)
        O = self.rnd.choice(self.outfits)
        a = Agent(O, self.rnd.uniform(30, 66), self.rnd.uniform(*GF_FEET), lot_i, vip)
        a.done = outfit_key(O)
        self.route(a, lot_i)
        self.agents.append(a)
        return True

    def route(self, a, lot_i):
        n = self.n_lots(); lot_floor = 1 if lot_i >= n else 0
        tx = door_x(lot_i, n) + self.rnd.uniform(-4, 4)
        ty = lerp(*(UF_FEET if lot_floor else GF_FEET), a.lane)
        a.path = self.path_between(a.x, a.y, a.floor, tx, ty, lot_floor)
        a.state = 'walk'; a.lot = lot_i

    def path_between(self, x, y, fl, tx, ty, tfl):
        pts = []
        if fl != tfl:
            if fl == 0:
                pts += [(ESC_BOT[0], ESC_BOT[1], 0), ('ride', ESC_TOP[0], ESC_TOP[1], 1)]
            else:
                pts += [(ESC_TOP[0], ESC_TOP[1], 1), ('ride', ESC_BOT[0], ESC_BOT[1], 0)]
        pts.append((tx, ty, tfl))
        return pts

    def exit_agent(self, a):
        tx = self.rnd.uniform(34, 62); ty = self.rnd.uniform(*GF_FEET)
        a.path = self.path_between(a.x, a.y, a.floor, tx, ty, 0); a.state = 'leave'

    def step_move(self, ent, dt, speed):
        """moves ent (Agent or dict-like) along ent.path; returns True when path finished"""
        path = ent.path if isinstance(ent, Agent) else ent['path']
        if not path: return True
        p = path[0]
        riding = p[0] == 'ride'
        tx, ty, tfl = (p[1], p[2], p[3]) if riding else p
        x, y = (ent.x, ent.y) if isinstance(ent, Agent) else (ent['x'], ent['y'])
        dx, dy = tx - x, ty - y; d = math.hypot(dx, dy)
        v = speed * (0.55 if riding else 1.0) * dt
        if d <= v:
            x, y = tx, ty; path.pop(0)
            if isinstance(ent, Agent): ent.floor = tfl
            else: ent['floor'] = tfl
        else:
            x += dx / d * v; y += dy / d * v
        face = 1 if dx > 0.3 else (-1 if dx < -0.3 else None)
        if isinstance(ent, Agent):
            ent.x, ent.y = x, y
            if face: ent.face = face
        else:
            ent['x'], ent['y'] = x, y
            if face: ent['face'] = face
        return not path

    def update(self, dt, speed):
        S = self.app.S; ms = min(3.0, max(1.0, speed)) if speed > 0 else 0.0
        if self.sig != self.signature() or self.bg is None: self.render_layers()
        self.vy = lerp(self.vy, self.vy_target, min(1, dt * 8))
        # camera inertia
        if abs(self.cam_v) > 0.1 and not self.app.ui.down:
            self.cam += self.cam_v; self.cam_v *= 0.9
        self.clamp_cam()
        for a in list(self.agents):
            a.frame_t += dt * (8 if ms else 0) * (0.6 + ms * 0.4)
            if a.emote: a.emote_t += dt
            if a.emote_t > 2.2: a.emote = None
            if ms == 0: continue
            if a.state in ('walk', 'leave'):
                a.alpha = min(1, a.alpha + dt * 3)
                if self.step_move(a, dt, a.speed * ms):
                    if a.state == 'walk':
                        a.state = 'inside'; a.wait = self.rnd.uniform(3.0, 6.0)
                    else:
                        a.state = 'fadeout'
            elif a.state == 'inside':
                a.alpha = max(0, a.alpha - dt * 4)
                a.wait -= dt * ms
                if a.wait <= 0:
                    r = G.resolve_visit(S, S['active_city'], a.lot, self.app.sim.rnd, a.vip)
                    a.emote = {'love': 'emote_love', 'buy': 'emote_bag', 'nostaff': 'emote_angry', 'queue': 'emote_angry', 'missing': 'emote_sad',
                               'pricey': 'emote_money', 'browse': None, 'closed': None}.get(r['outcome'])
                    if a.vip and r['sat'] >= 0.72: a.emote = 'emote_star'; self.burst(a.x, a.y - 40, (255, 210, 90), 18)
                    a.emote_t = 0
                    if r['outcome'] in ('love', 'buy') and self.app.audio and self.near_view(a.x): self.app.audio.sfx('coin', 0.18)
                    a.visits += 1
                    if r['spent'] > 0 and a.visits < 3 and self.rnd.random() < 0.3:
                        others = [i for i, l in enumerate(S['cities'][S['active_city']]['lots']) if l['store'] and i != a.lot and S['minute'] >= l['store']['opened']]
                        if others:
                            self.route(a, self.rnd.choice(others)); a.state = 'walk'; continue
                    self.exit_agent(a)
            elif a.state == 'fadeout':
                a.alpha -= dt * 3
                if a.alpha <= 0: self.agents.remove(a)
        # player
        P = self.player
        P['moving'] = bool(P['path'])
        if P['path'] and ms >= 0:
            self.step_move(P, dt, 26)
        P['frame_t'] += dt * 8
        P['wave'] = max(0, P['wave'] - dt)
        # pet follows
        pet = self.pet; tx = P['x'] - 14 * P['face']; ty = P['y'] + 3
        if P['floor'] != pet.get('floor', 0):
            pet['x'], pet['y'], pet['floor'] = tx, ty, P['floor']
        d = math.hypot(tx - pet['x'], ty - pet['y'])
        pet['moving'] = d > 3
        if pet['moving']:
            v = min(d, (24 if d < 40 else 60) * dt)
            pet['x'] += (tx - pet['x']) / d * v; pet['y'] += (ty - pet['y']) / d * v
            pet['face'] = 1 if tx > pet['x'] else -1
        pet['frame_t'] += dt * 6
        # particles
        for p in list(self.particles):
            p[0] += p[2] * dt; p[1] += p[3] * dt; p[4] -= dt
            if p[6] == 'burst': p[3] += 60 * dt
            if p[4] <= 0: self.particles.remove(p)
        if self.anim_fx: self.ambient_particles(dt)
        self.flash = max(0, self.flash - dt * 2)

    def burst(self, x, y, color, n=12):
        for _ in range(n):
            a = self.rnd.uniform(0, math.tau); v = self.rnd.uniform(20, 60)
            self.particles.append([x, y, math.cos(a) * v, math.sin(a) * v - 30, self.rnd.uniform(0.6, 1.2), color, 'burst'])

    def ambient_particles(self, dt):
        S = self.app.S; sn = G.season(S)
        if len([p for p in self.particles if p[6] == 'amb']) < 22 and self.rnd.random() < dt * 6:
            n = self.n_lots(); x = self.rnd.uniform(0, world_w(n)); y = self.rnd.uniform(-10, 60)
            col = {'Spring': (255, 182, 213), 'Summer': (255, 240, 170), 'Autumn': (240, 150, 90), 'Winter': (255, 255, 255)}[sn]
            self.particles.append([x, y, self.rnd.uniform(-8, 8), self.rnd.uniform(6, 14), self.rnd.uniform(8, 16), col, 'amb'])

    def near_view(self, x):
        sx = x * self.Z - self.cam
        return -50 < sx < self.view.w + 50

    def clamp_cam(self):
        maxc = max(0, world_w(self.n_lots()) * self.Z - self.view.w)
        if self.cam < 0: self.cam = 0; self.cam_v = 0
        if self.cam > maxc: self.cam = maxc; self.cam_v = 0

    def center_on(self, wx):
        self.cam = wx * self.Z - self.view.w / 2; self.clamp_cam()

    # ------------------------------------------------------------ input
    def to_world(self, pos):
        return ((pos[0] - self.vx + self.cam) / self.Z, (pos[1] - self.vy) / self.Z)

    def hit(self, pos):
        wx, wy = self.to_world(pos); n = self.n_lots(); C = self.app.S['cities'][self.app.S['active_city']]
        if not self.view.collidepoint(pos): return None
        for slot, key in enumerate(C['decor']):
            if abs(wx - self.decor_x(slot, n)) < 14 and wy > GF_WALK + 8: return ('decor', slot)
        if UF_TOP <= wy < UF_WALK + 4:
            if wx >= LOT0:
                i = int((wx - LOT0) // LOT_W)
                if 0 <= i < n and (wx - LOT0) % LOT_W < 96: return ('lot', n + i)
            if wx < 96: return ('atrium',)
        if GF_TOP <= wy < GF_WALK + 2:
            if wx >= LOT0:
                i = int((wx - LOT0) // LOT_W)
                if 0 <= i < n and (wx - LOT0) % LOT_W < 96: return ('lot', i)
            if wx < 96: return ('entrance',)
        if UF_WALK + 4 <= wy < FASCIA + 2 and wx > ESC_X + 50 and C['upper']: return ('floor', wx, 1)
        if wy >= GF_WALK: return ('floor', wx, 0)
        return None

    def walk_player_to(self, wx, floor, ty=None):
        P = self.player
        if floor == 1 and not self.app.S['cities'][self.app.S['active_city']]['upper']: floor = 0
        ty = ty or (lerp(*(UF_FEET if floor else GF_FEET), 0.6))
        wx = max(12, min(world_w(self.n_lots()) - 12, wx))
        if floor == 1: wx = max(ESC_TOP[0], wx)
        P['path'] = self.path_between(P['x'], P['y'], P['floor'], wx, ty, floor)

    # ------------------------------------------------------------ drawing
    def _p(self, k, t0):
        import time
        t = time.perf_counter(); p = getattr(self, 'prof', None)
        if p is None: p = self.prof = {}
        p[k] = p.get(k, 0) * 0.95 + (t - t0) * 0.05
        return t

    def light_tint(self, h):
        tint = keyed(TINT_KEYS, h, 0)
        soft = mixc(tint, (255, 255, 255), 0.22)
        return tuple(min(255, (c // 8) * 8 + (7 if c > 248 else 0)) for c in soft) if soft != (255, 255, 255) else soft

    def draw(self, screen):
        import time
        S = self.app.S; Z = self.Z; v = self.view; h = G.hour(S); t = time.perf_counter()
        self.draw_backdrop(screen, h); t = self._p('backdrop', t)
        if self.bg is None: return
        tint, bg, rail, decor = self.tinted(self.light_tint(h)); self.cur_tint = tint
        wy = int(self.vy); src = pygame.Rect(int(self.cam), 0, v.w, bg.get_height())
        screen.blit(bg, (v.x, wy), src)
        gap = v.w - (bg.get_width() - int(self.cam))   # world narrower than the view: app background shows on the right
        if gap > 0: screen.fill(SCREEN_BG, (v.right - gap, wy, gap, bg.get_height()))
        t = self._p('bg', t)
        self.draw_sky_band(screen, h, wy); t = self._p('sky', t)
        self.draw_entities(screen, wy); t = self._p('ents', t)
        screen.blit(rail, (v.x, wy + self.rail_y), (int(self.cam), 0, v.w, rail.get_height()))
        for spr, x, y in decor:
            sx = v.x + x - self.cam
            if sx < v.right and sx + spr.get_width() > v.left: screen.blit(spr, (sx, wy + y))
        t = self._p('front', t)
        self.draw_particles(screen, wy, front=True); t = self._p('parts', t)
        raw = keyed(TINT_KEYS, h, 0)
        night = 1 - min(1, (sum(raw) / 3 - 140) / 115) if sum(raw) / 3 < 255 else 0.0
        if night > 0.05: self.draw_lights(screen, wy, max(0, min(1, night)))
        t = self._p('lights', t)
        self.draw_badges(screen, wy); t = self._p('badges', t)
        if self.flash > 0:
            fl = pygame.Surface(v.size); fl.fill((255, 255, 255)); fl.set_alpha(int(self.flash * 200)); screen.blit(fl, v.topleft)

    def gradient(self, kind, size, top, bot, n, rows=None):
        """Vertical sky gradient, pixel-identical to smoothscaling an n-pixel column to `size`, but built as a smoothscaled
        1-px column stretched sideways (nearest) and only `rows` tall: cheap enough to follow the sky colour every frame at
        dusk instead of a full-view smoothscale per colour change. Cached per kind; rebuilt at most ~15x/s while colours move."""
        rows = size[1] if rows is None else max(1, min(size[1], rows))
        c = self._sky_cache.get(kind)
        if c and c[0] == (size, top, bot) and c[1].get_height() >= rows: return c[1]
        if c and c[0][0] == size and c[1].get_height() >= rows and 0 <= self.app.ui.time - c[2] < 1 / 15: return c[1]
        col = pygame.Surface((1, n))
        for i in range(n): col.set_at((0, i), mixc(top, bot, i / (n - 1)))
        col = pygame.transform.smoothscale(col, (1, size[1]))
        s = pygame.transform.scale(col.subsurface((0, 0, 1, rows)), (size[0], rows))
        self._sky_cache[kind] = ((size, top, bot), s, self.app.ui.time)
        return s

    def draw_backdrop(self, screen, h):
        v = self.view
        top, bot = keyed(SKY_KEYS, h, 0), keyed(SKY_KEYS, h, 1)
        top_h = int(self.vy - v.top) + 2
        if self.bg is None: top_h = v.h
        if top_h > 0:
            s = self.gradient('bd', v.size, top, bot, 64, ((top_h + 63) // 64) * 64)
            screen.blit(s, v.topleft, (0, 0, v.w, top_h))
        if self.vy > v.top + 4:
            nightness = max(0, 1 - sum(top) / 3 / 120)
            for (x, y, b) in self.stars:
                if nightness > 0.1 and y * (self.vy - v.top) > 0:
                    c = int(150 + 105 * b * nightness)
                    screen.set_at((int(v.x + x * v.w), int(v.top + y * (self.vy - v.top))), (c, c, min(255, c + 20)))
            self.draw_skyline(screen, nightness)
        if self.bg is not None:   # rows below the world not covered by the floor colour (sub-pixel) show the app background
            y0 = int(self.vy) + self.bg.get_height()
            if y0 < v.bottom: screen.fill(SCREEN_BG, (v.x, y0, v.w, v.bottom - y0))
        if self.vy + WORLD_H * self.Z < v.bottom:
            pygame.draw.rect(screen, (250, 232, 242), (v.x, self.vy + WORLD_H * self.Z, v.w, v.bottom - self.vy - WORLD_H * self.Z))

    def draw_skyline(self, screen, night):
        v = self.view; base = int(self.vy) + 2
        ck = self.app.S['active_city']
        key = (ck, v.w, base, night > 0.3)
        s = self.skyline.get(key)
        if s is None:
            hmax = max(10, base - v.top)
            s = pygame.Surface((v.w, hmax), pygame.SRCALPHA); r = random.Random(ck)
            x = 0
            col = (120, 90, 140) if night < 0.3 else (52, 36, 80)
            while x < v.w:
                bw = r.randint(30, 80); bh = int(hmax * r.uniform(0.2, 0.75))
                pygame.draw.rect(s, col + (150,), (x, hmax - bh, bw, bh), border_top_left_radius=6, border_top_right_radius=6)
                for wy_ in range(hmax - bh + 8, hmax - 6, 12):
                    for wx_ in range(x + 6, x + bw - 6, 11):
                        if r.random() < (0.45 if night > 0.3 else 0.15):
                            pygame.draw.rect(s, (255, 226, 160, 200) if night > 0.3 else (255, 255, 255, 90), (wx_, wy_, 4, 5))
                x += bw + r.randint(2, 14)
            s = fast_sprite(s)   # mostly empty sky between/above the buildings: RLE skips it
            self.skyline = {key: s}
        screen.blit(s, (v.x, base - s.get_height()))

    def draw_sky_band(self, screen, h, wy):
        Z = self.Z; v = self.view
        band = pygame.Rect(v.x, wy, v.w, int(SKY_H * Z))
        top, bot = keyed(SKY_KEYS, h, 0), keyed(SKY_KEYS, h, 1)
        s = self.gradient('band', band.size, top, bot, 32)
        screen.blit(s, band)
        night = max(0, 1 - sum(top) / 3 / 120)
        t = self.app.ui.time
        if night > 0.2:
            for (x, y, b) in self.stars[:40]:
                px = band.x + int((x * band.w * 1.0 + 0) % band.w); py = band.y + int(y * band.h * 0.8)
                tw = 0.6 + 0.4 * math.sin(t * 2 + b * 10)
                c = int(255 * night * tw); screen.set_at((px, py), (c, c, c))
        # sun/moon
        if 6 <= h <= 19:
            f = (h - 6) / 13; cx = band.x + band.w * f; cy = band.y + band.h * (0.9 - 0.7 * math.sin(math.pi * f))
            pygame.draw.circle(screen, (255, 240, 180), (int(cx), int(cy)), int(6 * Z))
        else:
            f = ((h - 19) % 24) / 11; cx = band.x + band.w * f; cy = band.y + band.h * (0.9 - 0.7 * math.sin(math.pi * min(1, f)))
            pygame.draw.circle(screen, (250, 246, 220), (int(cx), int(cy)), int(5 * Z))
            pygame.draw.circle(screen, top, (int(cx + 2 * Z), int(cy - 1.5 * Z)), int(4.4 * Z))
        weather = self.app.S['weather']
        cl = (255, 255, 255) if night < 0.5 else (120, 110, 160)
        if weather in ('cloudy', 'rain', 'snow'):
            cl = mixc(cl, (170, 175, 195), 0.4)
        for i, (cx, cy, sz) in enumerate(self.clouds):
            if weather == 'sunny' and i > 2: break
            x = band.x + ((cx * band.w + t * 6 * sz) % (band.w + 80 * Z)) - 40 * Z
            y = band.y + cy * band.h
            for k in range(3): pygame.draw.circle(screen, cl, (int(x + k * 6 * Z * sz), int(y + (2 if k == 1 else 4) * Z * sz)), int((5 if k == 1 else 4) * Z * sz))
        if weather == 'rain':
            for (rx, ry) in self.rain:
                x = band.x + rx * band.w; y = band.y + ((ry + t * 1.6) % 1) * band.h
                pygame.draw.line(screen, (190, 210, 240), (x, y), (x - 2 * Z, y + 4 * Z), 1)
        if weather == 'snow':
            for (rx, ry) in self.rain[:60]:
                x = band.x + (rx * band.w + math.sin(t + ry * 9) * 6 * Z) % band.w; y = band.y + ((ry + t * 0.2) % 1) * band.h
                pygame.draw.circle(screen, (255, 255, 255), (int(x), int(y)), max(1, int(0.8 * Z)))
        # skylight frame
        acc = hexrgb(self.A.themes[self.app.S['cities'][self.app.S['active_city']]['theme']]['trim'])
        for k in range(0, band.w + int(40 * Z), int(40 * Z)):
            x = band.x + k - int(self.cam % (40 * Z))
            pygame.draw.line(screen, mixc(acc, (255, 255, 255), 0.3), (x, band.y), (x, band.bottom), max(2, int(1.2 * Z)))
        pygame.draw.rect(screen, acc, (band.x, band.bottom - int(2 * Z), band.w, int(2 * Z)))

    def draw_entities(self, screen, wy):
        S = self.app.S; Z = self.Z; v = self.view; n = self.n_lots()
        sc = Z / UNIT_PX * PEOPLE
        ents = []
        for a in self.agents:
            if a.alpha <= 0.02: continue
            sx = a.x * Z - self.cam
            if -60 < sx < v.w + 60: ents.append((a.y, 'a', a))
        P = self.player; ents.append((P['y'], 'p', P))
        if S['pet']: ents.append((self.pet['y'] + 0.1, 'pet', self.pet))
        ents.sort(key=lambda e: e[0])
        fh = 48 * UNIT_PX * sc
        A = self.A; tint = self.cur_tint; prev = self._prev_tint
        clock = time.perf_counter; deadline = clock() + CHAR_BUILD_BUDGET
        for _, kind, e in ents:
            if kind == 'a':
                riding = e.path and e.path[0][0] == 'ride'
                fr = 'idle0' if (riding or e.state == 'inside') else f'walk{int(e.frame_t) % 4}'
                flip = e.face < 0 and fr != 'idle0'
                self.foot_shadow(screen, v.x + e.x * Z - self.cam, wy + e.y * Z, sc)
                if e.alpha < 0.99:   # fading in/out (a few at a time): plain sprite with surface alpha (set, blit, reset: no copy)
                    spr, ox, oy, fw_, fh_ = A.char_fade(e.O, fr, sc, flip=flip, okey=e.done, tint=tint)
                    spr.set_alpha(int(255 * max(0, e.alpha)))
                else:
                    t_ = tint
                    if tint != WHITE and prev and clock() > deadline and not A.has_char_sprite(e.done, fr, sc, flip, tint) \
                            and A.has_char_sprite(e.done, fr, sc, flip, prev):
                        t_ = prev   # light just changed and this frame's re-tint budget is spent: last step's sprite for now
                    spr, ox, oy, fw_, fh_ = A.char_sprite(e.O, fr, sc, flip=flip, okey=e.done, tint=t_)
                x = v.x + e.x * Z - self.cam - fw_ / 2; y = wy + e.y * Z - fh + 2 * sc * UNIT_PX
                screen.blit(spr, (int(x) + ox, int(y) + oy))
                if e.alpha < 0.99: spr.set_alpha(255)
                if e.vip and e.alpha > 0.5:
                    t = self.app.ui.time
                    for k in range(3):
                        a = t * 2 + k * 2.1
                        self.sparkle(screen, v.x + e.x * Z - self.cam + math.cos(a) * 12 * Z, y + 10 * Z + math.sin(a) * 6 * Z, 2.5 * Z)
                if e.emote:
                    t = e.emote_t; ic = self.A.icon(e.emote, int(13 * Z))
                    if t < 2.0:
                        ic2 = ic.copy() if t > 1.6 else ic
                        if t > 1.6: ic2.set_alpha(int(255 * (2.0 - t) / 0.4))
                        screen.blit(ic2, (v.x + e.x * Z - self.cam - ic.get_width() / 2, y - ic.get_height() + 6 * Z - t * 6 * Z))
            elif kind == 'p':
                moving = e['moving']
                fr = f'walk{int(e["frame_t"]) % 4}' if moving else ('wave' if e['wave'] > 0 else ('idle1' if int(self.app.ui.time * 0.7) % 3 == 0 else 'idle0'))
                spr, ox, oy, fw_, fh_ = A.char_sprite(S['outfit'], fr, sc, flip=moving and e['face'] < 0, tint=tint)
                cx = v.x + e['x'] * Z - self.cam
                self.foot_shadow(screen, cx, wy + e['y'] * Z, sc * 1.1)
                screen.blit(spr, (int(cx - fw_ / 2) + ox, int(wy + e['y'] * Z - fh + 2 * sc * UNIT_PX) + oy))
                ic = self.A.icon('heart', int(7 * Z))
                bob = math.sin(self.app.ui.time * 3) * 1.5 * Z
                screen.blit(ic, (cx - ic.get_width() / 2, wy + e['y'] * Z - fh - 2 * Z + bob))
            elif kind == 'pet':
                fr = f'walk{int(e["frame_t"]) % 2}' if e['moving'] else 'sit'
                img = self.A.pet_frame(S['pet'], fr, Z / UNIT_PX * 0.8, flip=e['face'] < 0)
                cx = v.x + e['x'] * Z - self.cam
                self.foot_shadow(screen, cx, wy + e['y'] * Z, sc * 0.7)
                screen.blit(img, (cx - img.get_width() / 2, wy + e['y'] * Z - img.get_height() + 1 * Z))
        self.draw_particles(screen, wy, front=False)

    def foot_shadow(self, screen, cx, cy, sc):
        k = ('sh', round(sc, 3)); s = self._glow.get(k)
        if s is None:
            w = int(40 * sc * UNIT_PX / 3 * 1.0); h = max(3, int(w * 0.28))
            s = pygame.Surface((w, h), pygame.SRCALPHA); pygame.draw.ellipse(s, (60, 20, 50, 55), s.get_rect()); self._glow[k] = s
        screen.blit(s, (cx - s.get_width() / 2, cy - s.get_height() / 2))

    def sparkle(self, screen, x, y, r):
        pts = [(x, y - r), (x + r * 0.3, y - r * 0.3), (x + r, y), (x + r * 0.3, y + r * 0.3), (x, y + r), (x - r * 0.3, y + r * 0.3), (x - r, y), (x - r * 0.3, y - r * 0.3)]
        pygame.draw.polygon(screen, (255, 236, 150), pts)

    def draw_particles(self, screen, wy, front):
        Z = self.Z; v = self.view
        for p in self.particles:
            if (p[6] == 'amb') != front: continue
            x = v.x + p[0] * Z - self.cam; y = wy + p[1] * Z
            if not v.collidepoint(x, y): continue
            if p[6] == 'amb':
                r = max(1, int(1.1 * Z)); y += math.sin(self.app.ui.time + p[0]) * 2 * Z
                pygame.draw.ellipse(screen, p[5], (x, y, r * 2, r * 1.3))
                if p[1] > WORLD_H: p[4] = 0
            else:
                self.sparkle(screen, x, y, 1.8 * Z * max(0.2, p[4]))

    def glow_sprite(self, w, h, color, level):
        k = ('glow', w, h, color, level)
        s = self._glow.get(k)
        if s is None:
            small = pygame.Surface((max(4, w // 6), max(4, h // 6)))
            small.fill((0, 0, 0))
            inner = small.get_rect().inflate(-small.get_width() // 3, -small.get_height() // 3)
            c = tuple(int(ch * level / 4 * 0.38) for ch in color)
            pygame.draw.rect(small, c, inner, border_radius=3)
            s = pygame.transform.smoothscale(small, (w, h))
            s = pygame.transform.smoothscale(pygame.transform.smoothscale(s, (max(2, w // 3), max(2, h // 3))), (w, h))
            # additive blits of pure black change nothing: crop to the lit pixels (~half the area, identical result)
            m = pygame.mask.from_threshold(s, (0, 0, 0, 255), (1, 1, 1, 255)); m.invert()
            rs = m.get_bounding_rects()
            r = rs[0].unionall(rs[1:]) if rs else pygame.Rect(0, 0, 1, 1)
            s = (s.subsurface(r).copy(), r.x, r.y)
            self._glow[k] = s
        return s

    def draw_lights(self, screen, wy, night):
        S = self.app.S; Z = self.Z; v = self.view; n = self.n_lots(); C = S['cities'][S['active_city']]
        level = max(1, min(4, int(night * 4 + 0.5)))
        open_ = G.is_open(S)
        for i, lot in enumerate(C['lots']):
            st = lot['store']
            if not st or S['minute'] < st['opened']: continue
            x = v.x + lot_x(i, n) * Z - self.cam
            if x > v.right or x + 96 * Z < v.left: continue
            y = wy + (UF_TOP if lot['floor'] else GF_TOP) * Z
            col = D.STORE_TYPES[st['type']]['color']
            g, ox, oy = self.glow_sprite(int(88 * Z), int(22 * Z), mixc(col, (255, 255, 255), 0.4), level)
            screen.blit(g, (int(x + 4 * Z) + ox, int(y + 4 * Z) + oy), special_flags=pygame.BLEND_RGB_ADD)
            g, ox, oy = self.glow_sprite(int(60 * Z), int(50 * Z), (255, 214, 150) if open_ else (150, 120, 120), level)
            screen.blit(g, (int(x + 5 * Z) + ox, int(y + 29 * Z) + oy), special_flags=pygame.BLEND_RGB_ADD)
            if open_:
                g, ox, oy = self.glow_sprite(int(80 * Z), int(16 * Z), (255, 190, 150), max(1, level - 1))
                screen.blit(g, (int(x + 8 * Z) + ox, int(y + 78 * Z) + oy), special_flags=pygame.BLEND_RGB_ADD)
        # fascia bulbs
        t = self.app.ui.time; phase = int(t * 2) % 3
        strip = self._glow.get(('bulbs', n, phase))
        if strip is None:   # one blit of a pre-drawn bulb row (per blink phase) instead of ~90 circle calls per frame
            r = max(1, int(0.9 * Z)); W = int(world_w(n) * Z) + 2 * r + 4
            strip = pygame.Surface((W, 2 * r + 3), pygame.SRCALPHA)
            for k in range(0, int(world_w(n)), 9):
                pygame.draw.circle(strip, (255, 230, 170) if (k // 9 + phase) % 3 else (255, 255, 230), (int(k * Z) + r + 1, r + 1), r)
            strip = self._glow[('bulbs', n, phase)] = (fast_sprite(strip), r + 1)
        strip, pad = strip; cam = int(self.cam)
        area = pygame.Rect(cam, 0, v.w + 2 * pad, strip.get_height())
        screen.blit(strip, (v.x - pad, int(wy + (FASCIA + 5) * Z) - pad), area)
        for slot, key in enumerate(C['decor']):
            if key in ('lamp', 'neon_heart', 'fountain'):
                x = v.x + self.decor_x(slot, n) * Z - self.cam
                g, ox, oy = self.glow_sprite(int(40 * Z), int(40 * Z), (255, 120, 200) if key == 'neon_heart' else (255, 220, 160), level)
                screen.blit(g, (int(x - 20 * Z) + ox, int(wy + (WORLD_H - 40) * Z) + oy), special_flags=pygame.BLEND_RGB_ADD)

    def draw_badges(self, screen, wy):
        S = self.app.S; Z = self.Z; v = self.view; n = self.n_lots(); C = S['cities'][S['active_city']]
        t = self.app.ui.time; ui = self.app.ui
        for i, lot in enumerate(C['lots']):
            x = v.x + lot_x(i, n) * Z - self.cam
            if x > v.right or x + 96 * Z < v.left: continue
            y = wy + (UF_TOP if lot['floor'] else GF_TOP) * Z
            st = lot['store']
            if i == self.app.sel_lot and self.app.panel == 'store':
                pygame.draw.rect(screen, (255, 105, 160), (x - 2, y - 2, 96 * Z + 4, 80 * Z + 4), max(2, int(1.2 * Z)), border_radius=int(3 * Z))
            if not st:
                if lot['floor'] == 0 or C['upper']:
                    b = 0.5 + 0.5 * math.sin(t * 3 + i)
                    # above the 'available' placard so its text stays readable
                    cx, cy = int(x + 48 * Z), int(y + 39 * Z)
                    pygame.draw.circle(screen, (255, 255, 255), (cx, cy), int((6.6 + 1.2 * b) * Z))
                    pygame.draw.circle(screen, (255, 105, 160), (cx, cy), int((5.8 + 1.2 * b) * Z))
                    ic = self.A.icon('plus', int(7.5 * Z)); screen.blit(ic, ic.get_rect(center=(cx, cy)))
                continue
            if S['minute'] < st['opened']:
                frac = 1 - (st['opened'] - S['minute']) / 180
                ui.progress((x + 20 * Z, y + 64 * Z, 56 * Z, 5 * Z), frac, (255, 105, 160), (255, 255, 255), 3)
                continue
            bx = x + 90 * Z; by = y + 2 * Z
            alerts = []
            if not st['staff']: alerts.append('staff')
            if any(p['stock'] == 0 for p in st['prods']): alerts.append('box')
            if st['type'] in S['trends']['current']: alerts.append('trend')
            if st['sale_until'] > S['minute']: alerts.append('megaphone')
            if st['hype'] > 0.3: alerts.append('sparkle')
            for k, ic in enumerate(alerts):
                cx, cy = int(bx - k * 11 * Z), int(by + 2 * Z + math.sin(t * 4 + k) * Z)
                pygame.draw.circle(screen, (255, 255, 255), (cx, cy), int(5.2 * Z))
                pygame.draw.circle(screen, (239, 88, 118) if ic in ('staff', 'box') else (255, 105, 160), (cx, cy), int(5.2 * Z), max(1, int(0.8 * Z)))
                s = self.A.icon(ic, int(7 * Z)); screen.blit(s, s.get_rect(center=(cx, cy)))
