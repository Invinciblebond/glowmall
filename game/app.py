"""Glow Mall application: device-aware layout, main loop, HUD, navigation, modals, saving."""
import asyncio, json, math, time
import pygame
from . import sim as G, data as D
from . import platform_io as IO
from .assets import Assets
from .ui import UI, C, money, WORLD, HUD, PANEL, MODAL, TOP, mixc
from .world import World, WORLD_H, LOT0, LOT_W, lot_x, door_x, GF_FEET, UF_FEET
from .audio import Audio
from . import panels
from .target import TARGET

NAV = [('build', 'Mall', 'home'), ('finance', 'Money', 'chart'), ('cities', 'Cities', 'pin'), ('trends', 'Trends', 'trend'),
       ('studio', 'Studio', 'dumbbell'), ('style', 'Style', 'hanger'), ('decor', 'Decor', 'palette'), ('goals', 'Goals', 'goals'),
       ('photo', 'Photo', 'camera'), ('settings', 'Settings', 'gear')]
PHONE_NAV = ['build', 'finance', 'style', 'goals', 'more']
SPEEDS = [0, 1, 2, 4]
MIN_PER_SEC = 4.0


class App:
    def __init__(self):
        pygame.init()
        IO.set_page_background('#fde4ec'); IO.set_title('Glow Mall')
        self.dev = IO.device_info()
        self.res_scale = 1.0
        self.screen = pygame.display.set_mode(self.logical_size(self.dev))
        pygame.display.set_caption('Glow Mall')
        self.assets = Assets()
        self.ui = UI(self.screen, self.assets)
        self.ui.touch = self.dev['touch']
        self.S, loaded, raw_err = self.load()
        self.sim = G.Sim(self.S)
        self.world = World(self)
        self.sim.visit_hook = self.world.visit_hook
        self.audio = Audio(self.S['settings'])
        self.panel = None; self.sel_lot = None; self.tabs = {}; self.toasts = []; self.modal = None
        self.speed_i = 1; self.zoomed = False; self.focus_floor = 0
        self.photo = None; self.workout = None; self.more_open = False
        self.save_t = 0.0; self.saves = 0; self.size_t = 0.0; self.vis_t = 0.0; self.was_hidden = False
        self.frame_times = []; self.low_q = False; self.fps = 60.0; self.skip_night = False
        self.decor_slot = None; self.style_cat = 0; self.pending_confirm = None
        self.layout()
        self.world.center_on(48 + 100)
        if not loaded:
            self.modal = dict(kind='welcome')
        else:
            away = time.time() - self.S.get('last_real', time.time())
            gain = G.offline_progress(self.S, away)
            if gain: self.modal = dict(kind='offline', gain=gain, hours=min(8, away / 3600))
        if raw_err: self.toast('Your save could not be read, started fresh. Backup kept.', 'cloud')
        if not IO.storage_ok(): self.toast('Private browsing: progress may not save!', 'lock')

    # ------------------------------------------------------------ device + layout
    def logical_size(self, dev):
        """Render size. Layout is designed around a 720 px short side (self.k); the frame is then drawn at the
        screen's real pixel density (self.r, up to a pixel budget) so text and art stay sharp instead of being
        stretched by the browser."""
        w, h = dev['css_w'], dev['css_h']
        k = 720.0 / max(1, min(w, h))
        if dev['kind'] == 'desktop' and min(w, h) > 720: k = max(k, 720.0 / min(w, h))
        lw, lh = w * k, h * k
        cap = 1760
        if max(lw, lh) > cap: f = cap / max(lw, lh); lw *= f; lh *= f; k *= f
        # real pixels: CSS size x devicePixelRatio, capped by a pixel budget for smooth frame rates
        dpr = max(1.0, float(dev.get('dpr', 1.0) or 1.0))
        budget = 2.6e6 if dev['kind'] == 'desktop' else 2.2e6
        r = min((w * dpr) / max(1, lw), (budget / max(1, lw * lh)) ** 0.5)
        r = max(1.0, r) * getattr(self, 'res_scale', 1.0)
        self.r = r; self.k = k * r
        return int(lw * r), int(lh * r)

    def layout(self):
        W, H = self.screen.get_size(); d = self.dev
        factor = {'desktop': 1.0, 'tablet': 1.12, 'phone': 1.12}[d['kind']]
        if d['kind'] == 'desktop':   # laptops and monitors: grow the UI with the window (1.0 at 1280x720, up to 1.25)
            factor = max(1.0, min(1.25, min(d['css_w'] / 1280, d['css_h'] / 720)))
        self.ui.scale = self.k * factor
        s = self.ui.s
        self.portrait = H > W * 1.05
        self.sheet_mode = self.portrait
        self.compact = W < s(560)
        self.hud_h = s(96) if self.compact else s(62)
        if self.portrait:
            self.nav = pygame.Rect(0, H - s(72), W, s(72)); self.rail = False
        else:
            self.nav = pygame.Rect(0, self.hud_h, s(82), H - self.hud_h); self.rail = True
        self.hud = pygame.Rect(0, 0, W, self.hud_h)
        top = self.hud_h; left = self.nav.right if self.rail else 0; bottom = self.nav.top if not self.rail else H
        if self.sheet_mode:
            ph = int((bottom - top) * (0.62 if d['kind'] == 'phone' else 0.52))
            self.panel_rect = pygame.Rect(0, bottom - ph, W, ph)
        else:
            pw = min(s(440), int((W - left) * 0.5))
            self.panel_rect = pygame.Rect(W - pw, top, pw, H - top)
        self.update_view()

    def update_view(self):
        W, H = self.screen.get_size()
        top = self.hud_h; left = self.nav.right if self.rail else 0; bottom = self.nav.top if not self.rail else H
        right = self.panel_rect.left if (self.panel and not self.sheet_mode) else W
        self.world.set_view(pygame.Rect(left, top, right - left, bottom - top), self.panel_rect if self.panel else None, self.portrait)

    def check_resize(self):
        d = IO.device_info()
        if (d['css_w'], d['css_h']) != (self.dev['css_w'], self.dev['css_h']):
            self.dev = d; self.apply_size()

    def apply_size(self):
        self.screen = pygame.display.set_mode(self.logical_size(self.dev))
        self.ui.screen = self.screen; self.ui._shadow.clear(); self.ui.invalidate(); self.ui._masks.clear()
        self.world.bg = None; self._dim = None
        self.layout()

    # ------------------------------------------------------------ save / load
    def load(self):
        raw = IO.storage_get(IO.SAVE_KEY); err = False
        for key in (IO.SAVE_KEY, IO.BACKUP_KEY):
            raw = IO.storage_get(key)
            if not raw: continue
            try:
                S = G.migrate(json.loads(raw)); return S, True, err
            except Exception as e:
                IO.log('save corrupt', key, e); err = True
        return G.new_game(), False, err

    def save(self, force=False):
        if not self.S['settings'].get('autosave', True) and not force: return
        self.S['last_real'] = time.time()
        data = json.dumps(self.S, separators=(',', ':'))
        ok = IO.storage_set(IO.SAVE_KEY, data)
        self.saves += 1
        if self.saves % 6 == 1: IO.storage_set(IO.BACKUP_KEY, data)
        return ok

    # ------------------------------------------------------------ helpers
    def toast(self, text, icon='sparkle', sound=None):
        self.toasts.append([text, icon, 0.0]); del self.toasts[:-4]
        if sound: self.audio.sfx(sound)

    def result(self, res, good='sparkle', sound='pop'):
        ok, msg = res
        self.toast(msg, good if ok else 'emote_angry', sound if ok else 'error')
        if ok: self.save()
        return ok

    def open_panel(self, name):
        if name == 'photo':
            self.panel = None; self.photo = dict(frame=0, filter=0, shot=None, hide=False); self.update_view(); return
        if name == 'more': self.more_open = not self.more_open; return
        self.more_open = False
        self.panel = None if self.panel == name else name
        self.ui.scroll_to_top(('panel', name))
        self.audio.sfx('click', 0.6)
        self.update_view()

    def select_lot(self, i):
        self.sel_lot = i; self.panel = 'store'; self.more_open = False
        self.ui.scroll_to_top(('panel', 'store'))
        n = self.world.n_lots(); fl = 1 if i >= n else 0
        self.focus_floor = fl
        self.update_view()
        self.world.center_on(lot_x(i, n) + 48)
        self.world.walk_player_to(door_x(i, n) - 18, fl)
        self.audio.sfx('pop', 0.7)

    def confirm(self, text, fn, yes='Yes'):
        self.modal = dict(kind='confirm', text=text, fn=fn, yes=yes)

    def speed(self):
        return SPEEDS[self.speed_i]

    # ------------------------------------------------------------ main loop
    async def run(self):
        clock = pygame.time.Clock()
        last = time.time()
        while True:
            now = time.time(); dt = min(0.1, now - last); last = now
            events = pygame.event.get()
            for e in events:
                if e.type == pygame.QUIT:
                    self.save(True); pygame.quit(); return
                if e.type in (pygame.VIDEORESIZE, getattr(pygame, 'WINDOWRESIZED', -1)): self.size_t = 1
            pc = time.perf_counter; t0 = pc()
            self.ui.begin(events, dt)
            self.handle_keys()
            self.update(dt); t1 = pc()
            self.draw(dt); t2 = pc()
            pygame.display.flip(); t3 = pc()
            self.prof = [p * 0.95 + q * 0.05 for p, q in zip(getattr(self, 'prof', [0, 0, 0]), (t1 - t0, t2 - t1, t3 - t2))]
            self.perf(dt)
            clock.tick(60)
            await asyncio.sleep(0)

    def perf(self, dt):
        self.frame_times.append(dt); del self.frame_times[:-90]
        self._perf_log = getattr(self, '_perf_log', 0) + dt
        if self._perf_log > 20:
            self._perf_log = 0; pr = getattr(self, 'prof', [0, 0, 0]); wp = getattr(self.world, 'prof', {})
            IO.log(f"fps {self.fps:.1f} agents {len(self.world.agents)} low={self.low_q} size={self.screen.get_size()} upd {pr[0]*1000:.1f} draw {pr[1]*1000:.1f} flip {pr[2]*1000:.1f} | " + ' '.join(f"{k} {v*1000:.1f}" for k, v in wp.items()))
        avg = sum(self.frame_times) / len(self.frame_times); self.fps = 1 / max(1e-3, avg)
        q = self.S['settings']['quality']
        low = q == 'low' or (q == 'auto' and len(self.frame_times) >= 90 and avg > 0.034)
        if q == 'auto' and self.low_q and avg < 0.018: low = False
        if low != self.low_q:
            self.low_q = low
            self.world.max_agents = 22 if low else 40; self.world.anim_fx = not low
            if low and self.res_scale > 0.7 and q == 'auto':   # slow device: render fewer pixels, browser scales up
                self.res_scale = 0.75 if self.r > 1.2 else 0.85; self.apply_size(); self.frame_times.clear()

    def handle_keys(self):
        for k in self.ui.keys:
            if k == pygame.K_SPACE: self.speed_i = 0 if self.speed_i else 1
            elif k in (pygame.K_1, pygame.K_2, pygame.K_3): self.speed_i = {pygame.K_1: 1, pygame.K_2: 2, pygame.K_3: 3}[k]
            elif k == pygame.K_ESCAPE:
                if self.photo: self.photo = None
                elif self.modal and self.modal['kind'] in ('confirm', 'text'): self.close_modal()
                else: self.panel = None; self.update_view()
            elif k == pygame.K_LEFT: self.world.cam -= 120
            elif k == pygame.K_RIGHT: self.world.cam += 120
            elif k == pygame.K_f: self.open_panel('finance')
            elif k == pygame.K_b: self.open_panel('build')
            elif k == pygame.K_p: self.open_panel('photo')

    def update(self, dt):
        S = self.S
        self.size_t += dt
        if self.size_t > 0.5: self.size_t = 0; self.check_resize()
        self.vis_t += dt
        if self.vis_t > 1.0:
            self.vis_t = 0
            hidden = IO.visibility_hidden()
            if hidden and not self.was_hidden: self.save(True)
            self.was_hidden = hidden
        blocking = self.modal is not None or self.workout is not None
        spd = 0 if blocking else self.speed()
        if spd:
            mins = dt * MIN_PER_SEC * spd
            if not G.is_open(S):
                mins *= 6 if not self.skip_night else 40
            self.sim.advance(mins)
            if self.skip_night and G.OPEN_H - 0.5 <= G.hour(S) < G.OPEN_H: self.skip_night = False
        for ev in self.sim.events:
            if ev[0] == 'toast': self.toast(ev[1], ev[2], ev[3] if len(ev) > 3 else None)
            elif ev[0] == 'dayend':
                self.modal = dict(kind='dayend', s=ev[1]); self.audio.sfx('levelup', 0.7); self.save(True)
        self.sim.events.clear()
        # world input
        wc = self.ui.world_click()
        if wc and not self.photo: self.world_click(wc)
        if self.ui.down and self.ui.owner == WORLD and self.ui.dragged and not self.photo or (self.photo and self.ui.down and self.ui.dragged):
            self.world.cam -= self.ui.drag_delta[0]; self.world.cam_v = -self.ui.drag_delta[0] * 0.5
        if self.ui.wheel and self.ui.hover_owner == WORLD:
            self.world.cam -= self.ui.wheel * self.ui.s(50)
        if self.ui.pinch:
            want = self.ui.pinch > 1.0
            if want != self.zoomed and abs(self.ui.pinch - 1) > 0.05: self.zoomed = want; self.update_view()
        self.world.update(dt, spd if not self.workout else 0)
        for t in self.toasts: t[2] += dt
        self.toasts = [t for t in self.toasts if t[2] < 3.6]
        if self.workout:
            self.workout['t'] += dt
            if self.workout['t'] > 4.2:
                self.result(self.sim.workout(self.workout['key']), 'confidence', 'levelup'); self.workout = None
        h = G.hour(S)
        if self.workout: track = 'studio'
        elif 19.5 <= h or h < 6.5: track = 'night'
        else: track = 'day'
        self.audio.music(track)
        crowd = min(1.0, len(self.world.agents) / 25) * 0.55 if G.is_open(S) else 0.0
        self.audio.update(dt, {'crowd': crowd, 'rain': 0.45 if S['weather'] == 'rain' else 0.0})
        self.save_t += dt
        if self.save_t > 15: self.save_t = 0; self.save()

    def world_click(self, pos):
        h = self.world.hit(pos)
        if not h: return
        S = self.S; C = S['cities'][S['active_city']]
        if h[0] == 'lot':
            lot = C['lots'][h[1]]
            if lot['floor'] == 1 and not C['upper']:
                cost = D.UPPER_FLOOR_COST * G.city_def(S['active_city'])['rent']
                self.confirm(f"Open the 2nd floor for {money(cost, False)}? It adds {self.world.n_lots()} new lots.",
                             lambda: self.result(G.open_upper(S, S['active_city']), 'build', 'build'), 'Open it!')
            else: self.select_lot(h[1])
        elif h[0] == 'decor':
            self.decor_slot = h[1]; self.panel = 'decor'; self.update_view(); self.audio.sfx('pop', 0.6)
        elif h[0] == 'atrium':
            self.rename()
        elif h[0] == 'entrance':
            self.world.player['wave'] = 1.6; self.audio.sfx('door', 0.5)
        elif h[0] == 'floor':
            self.world.walk_player_to(h[1], h[2]); self.focus_floor = h[2]

    def rename(self, back=None):
        def done(v):
            if v and v.strip():
                self.S['mall_name'] = v.strip()[:22]; self.save(); self.toast('Mall renamed!', 'sparkle', 'sparkle')
            if back: self.modal = back
        self.text_modal('Name your mall', self.S['mall_name'], done, placeholder='Glow Mall', cancel=(lambda: setattr(self, 'modal', back)) if back else None)

    def text_modal(self, title, value, on_done, multiline=False, readonly=False, placeholder='', note='', ok='Save', cancel=None):
        self.close_modal()
        f = IO.DomField(value, multiline, readonly, placeholder)
        self.modal = dict(kind='text', title=title, field=f, fn=on_done, multiline=multiline, readonly=readonly, note=note, ok=ok, cancel=cancel, placed=None)

    def close_modal(self):
        m = self.modal
        if m:
            for k in ('field', 'img'):
                if m.get(k): m[k].close()
        self.modal = None

    # ------------------------------------------------------------ drawing
    def draw(self, dt):
        ui = self.ui; scr = self.screen
        scr.fill((252, 228, 238))
        ui.layer = WORLD
        self.world.draw(scr)
        if self.photo:
            panels.photo_mode(self); return
        if self.workout:
            panels.workout_overlay(self); return
        ui.layer = HUD
        ui.cached('hud', self.hud, self.draw_hud, 1.0)
        ui.cached('nav', self.nav, self.draw_nav, 2.0)
        self.draw_floating()
        ui.layer = PANEL
        if self.panel:
            panels.draw_panel(self, self.panel_rect)
        if self.more_open: self.draw_more()
        panels.tutorial_hint(self)
        ui.layer = MODAL
        if self.modal: panels.draw_modal(self)
        ui.layer = TOP
        self.draw_toasts()

    def draw_hud(self):
        ui = self.ui; s = ui.s; S = self.S; r = self.hud
        ui.region(r)
        pygame.draw.rect(self.screen, C['white'], r)
        pygame.draw.line(self.screen, C['line'], (0, r.bottom - 1), (r.right, r.bottom - 1), max(1, s(1.5)))
        pad = s(12)
        row1 = pygame.Rect(r.x, r.y, r.w, s(62) if not self.compact else s(48))
        # cash + sparkles
        x = pad
        ui.icon('coin', x + s(14), row1.centery, 26)
        ui.text(money(S['cash']), x + s(32), row1.centery - s(8), 19 if not self.compact else 17, C['text'], 'bold', 'midleft')
        nw = G.net_worth(S)
        ui.text(f"Net worth {money(nw)}", x + s(32), row1.centery + s(11), 10.5, C['muted'], 'medium', 'midleft')
        x += s(150) if not self.compact else s(140)
        ui.icon('sparkle', x + s(10), row1.centery, 22)
        ui.text(str(S['sparkles']), x + s(26), row1.centery, 16, C['pink_d'], 'bold', 'midleft')
        x += s(70)
        # bars (energy/confidence)
        if not self.compact:
            for icon, val, col in (('energy', S['energy'], C['gold']), ('confidence', S['confidence'], C['pink'])):
                ui.icon(icon, x + s(10), row1.centery, 20)
                ui.progress((x + s(24), row1.centery - s(5), s(70), s(10)), val / 100, col)
                x += s(104)
        # right side: clock + weather + speed
        h = G.hour(S); hh = int(h); mm = int((h - hh) * 60) // 10 * 10
        ampm = 'am' if hh < 12 else 'pm'; h12 = hh % 12 or 12
        clock = f"{h12}:{mm:02d}{ampm}"
        sp_w = s(42) * 4 + s(8)
        rx = r.right - pad - sp_w
        if self.compact:
            row2 = pygame.Rect(r.x, row1.bottom, r.w, r.h - row1.h)
            sx0 = r.right - pad - sp_w; sy = row2.centery
        else:
            sx0 = rx; sy = row1.centery
        self.speed_rect = pygame.Rect(sx0, sy - s(18), s(44) * 4 - s(4), s(36))
        for i, (ic, sp) in enumerate((('pause', 0), ('play', 1), ('fast', 2), ('fast', 3))):
            br = pygame.Rect(sx0 + i * s(44), sy - s(18), s(40), s(36))
            kind = 'primary' if self.speed_i == sp else 'ghost'
            if ui.button(br, '', kind, icon=None, radius=12):
                self.speed_i = sp; self.audio.sfx('click', 0.5)
            glyph = ['II', '>', '>>', '>>>'][i]
            ui.text(glyph, br.centerx, br.centery + (s(2) if ui.holding(br) else 0), 13, C['white'] if kind == 'primary' else C['text'], 'bold', 'center')
        cx = (sx0 - s(14)) if not self.compact else r.right - pad
        weather_icon = {'sunny': 'sun', 'cloudy': 'cloud', 'rain': 'rain', 'snow': 'snow'}.get(S['weather'], 'sun')
        if h >= 20 or h < 6: weather_icon = 'moon' if S['weather'] == 'sunny' else weather_icon
        tx = cx if not self.compact else r.right - pad
        anchor_y = row1.centery
        ui.text(clock, tx - s(30), anchor_y - s(8), 16, C['text'], 'bold', 'midright')
        ui.text(f"Day {G.day(S) + 1} · {G.season(S)} {G.season_day(S)}", tx - s(30), anchor_y + s(11), 10.5, C['muted'], 'medium', 'midright')
        ui.icon(weather_icon, tx - s(13), anchor_y, 24)
        if self.compact:
            row2 = pygame.Rect(r.x, row1.bottom, r.w, r.h - row1.h)
            x = pad
            for icon, val, col in (('energy', S['energy'], C['gold']), ('confidence', S['confidence'], C['pink'])):
                ui.icon(icon, x + s(10), row2.centery, 18)
                ui.progress((x + s(22), row2.centery - s(4), s(52), s(9)), val / 100, col)
                x += s(84)

    def draw_floating(self):
        ui = self.ui; s = ui.s; S = self.S; r = self.hud
        if not G.is_open(S) and not self.modal:
            br = pygame.Rect(0, 0, s(230), s(40)); br.midtop = (self.world.view.centerx, r.bottom + s(10))
            ui.region(br)
            if ui.button(br, 'Mall closed · Skip to morning' if not self.skip_night else 'Fast-forwarding...', 'dark', size=12.5, radius=20):
                self.skip_night = True; self.speed_i = max(1, self.speed_i)
        if self.zoom_button(): pass

    def zoom_button(self):
        ui = self.ui; s = ui.s; v = self.world.view
        c = (v.right - s(30), v.bottom - s(30)) if not (self.panel and self.sheet_mode) else (v.right - s(30), self.panel_rect.top - s(30))
        if ui.icon_button(c, 'plus' if not self.zoomed else 'minus', 42, 'secondary'):
            self.zoomed = not self.zoomed; self.update_view()
        c2 = (c[0] - s(50), c[1])
        if ui.icon_button(c2, 'heart', 42, 'primary'):
            self.world.center_on(self.world.player['x']); self.world.player['wave'] = 1.5
        return False

    def draw_nav(self):
        ui = self.ui; s = ui.s; r = self.nav
        ui.region(r)
        pygame.draw.rect(self.screen, C['white'], r)
        items = [n for n in NAV] if self.rail else [next((n for n in NAV if n[0] == k), ('more', 'More', 'sparkle')) for k in PHONE_NAV]
        if self.rail:
            pygame.draw.line(self.screen, C['line'], (r.right - 1, r.y), (r.right - 1, r.bottom), max(1, s(1.5)))
            ih = min(s(64), r.h // len(items))
            for i, (key, label, icon) in enumerate(items):
                br = pygame.Rect(r.x + s(6), r.y + s(6) + i * ih, r.w - s(12), ih - s(4))
                self.nav_item(br, key, label, icon)
        else:
            pygame.draw.line(self.screen, C['line'], (0, r.y), (r.right, r.y), max(1, s(1.5)))
            iw = r.w / len(items)
            for i, (key, label, icon) in enumerate(items):
                br = pygame.Rect(int(r.x + i * iw) + s(4), r.y + s(5), int(iw) - s(8), r.h - s(10))
                self.nav_item(br, key, label, icon)

    def nav_item(self, br, key, label, icon):
        ui = self.ui; s = ui.s
        active = self.panel == key or (key == 'more' and self.more_open) or (key == 'build' and self.panel == 'store')
        ui.region(br)
        if not hasattr(self, 'nav_rects'): self.nav_rects = {}
        self.nav_rects[key] = pygame.Rect(br)
        if active: ui.rect(br, C['pink2'], 16)
        elif ui.hovered(br): ui.rect(br, C['panel2'], 16)
        ui.icon(icon, br.centerx, br.centery - s(9), 26)
        ui.text(label, br.centerx, br.centery + s(15), 10.5, C['pink_d'] if active else C['muted'], 'bold' if active else 'medium', 'center')
        badge = None
        if key == 'goals': badge = sum(1 for g in self.S['goals'] if g['done'] and not g['claimed']) or None
        if badge:
            pygame.draw.circle(self.screen, C['red'], (br.centerx + s(14), br.centery - s(19)), s(8))
            ui.text(str(badge), br.centerx + s(14), br.centery - s(19), 9.5, C['white'], 'bold', 'center')
        if ui.clicked(br): self.open_panel(key)

    def draw_more(self):
        ui = self.ui; s = ui.s
        items = [n for n in NAV if n[0] not in PHONE_NAV]
        cols = 3; cw = s(104); rows = (len(items) + cols - 1) // cols
        r = pygame.Rect(0, 0, cw * cols + s(24), rows * s(96) + s(24)); r.midbottom = (self.nav.centerx, self.nav.top - s(10))
        ui.card(r, radius=24); ui.region(r)
        for i, (key, label, icon) in enumerate(items):
            br = pygame.Rect(r.x + s(12) + (i % cols) * cw, r.y + s(12) + (i // cols) * s(96), cw - s(8), s(88))
            ui.region(br)
            if ui.hovered(br): ui.rect(br, C['panel2'], 18)
            ui.icon(icon, br.centerx, br.centery - s(12), 34)
            ui.text(label, br.centerx, br.centery + s(24), 12, C['text'], 'bold', 'center')
            if ui.clicked(br): self.more_open = False; self.open_panel(key)

    def draw_toasts(self):
        ui = self.ui; s = ui.s
        y = self.hud.bottom + s(58)
        for text, icon, t in self.toasts:
            a = min(1, t * 5, (3.6 - t) * 3)
            w = min(self.world.view.w - s(20), ui.T.width(text, ui.fs(13.5), 'medium') + s(64))
            r = pygame.Rect(0, 0, w, s(44)); r.midtop = (self.world.view.centerx, y - int((1 - a) * s(16)))
            ui.card(r, C['white'], 22)
            ui.icon(icon, r.x + s(24), r.centery, 24)
            ui.text(text, r.x + s(44), r.centery, 13.5, C['text'], 'medium', 'midleft', maxw=r.w - s(54))
            y += s(52)


async def main():
    app = App()
    await app.run()
