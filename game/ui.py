"""Immediate-mode UI toolkit tuned for touch + mouse, drawn with pygame."""
import math
import pygame

C = dict(bg=(255, 246, 250), panel=(255, 255, 255), panel2=(253, 242, 248), line=(246, 218, 233), text=(78, 42, 72), muted=(160, 128, 152),
         pink=(255, 105, 160), pink_d=(230, 72, 132), pink2=(255, 214, 231), lav=(167, 139, 250), lav_d=(139, 108, 232), lav2=(240, 233, 255),
         mint=(94, 214, 170), mint2=(220, 250, 238), gold=(246, 178, 60), gold2=(255, 243, 214), red=(239, 88, 118), red2=(255, 226, 232),
         green=(46, 184, 132), blue=(99, 160, 250), blue2=(226, 238, 255), white=(255, 255, 255), dark=(58, 32, 58), shadow=(170, 90, 140))

WORLD, HUD, PANEL, MODAL, TOP = 0, 1, 2, 3, 4

KINDS = {  # bg, fg, pressed
    'primary': (C['pink'], C['white'], C['pink_d']), 'secondary': (C['lav'], C['white'], C['lav_d']),
    'ghost': (C['panel2'], C['text'], C['pink2']), 'danger': (C['red'], C['white'], (210, 60, 92)),
    'success': (C['green'], C['white'], (34, 150, 106)), 'gold': (C['gold'], C['white'], (220, 150, 40)),
    'white': (C['white'], C['text'], C['pink2']), 'dark': ((92, 58, 92), C['white'], (70, 40, 70)),
}


def money(v, short=True):
    s = '-' if v < 0 else ''; v = abs(v)
    if short and v >= 1e6: return f"{s}${v / 1e6:.2f}M"
    if short and v >= 1e4: return f"{s}${v / 1e3:.1f}k"
    return f"{s}${v:,.0f}"


def lerp(a, b, t): return a + (b - a) * t
def mixc(a, b, t): return tuple(int(lerp(a[i], b[i], t)) for i in range(3))


class UI:
    def __init__(self, screen, assets):
        self.screen = screen; self.A = assets; self.T = assets.text
        self.scale = 1.0
        self.layer = WORLD
        self.regions, self.prev_regions = [], []
        self.mouse = (0, 0); self.down = False; self.press_pos = None; self.pressed = False; self.released = False
        self.release_pos = None; self.dragged = False; self.wheel = 0; self.owner = WORLD; self.hover_owner = WORLD
        self.drag_delta = (0, 0); self.last_mouse = (0, 0); self.click_consumed = False
        self.scrolls = {}; self.clips = []; self._shadow = {}; self.touch = False
        self.sliding = None; self.time = 0.0; self.keys = []
        self.fingers = {}; self.pinch = None
        self._layers = {}; self.input_active = True; self._masks = {}

    def s(self, v): return int(round(v * self.scale))
    def fs(self, v): return max(8, int(round(v * self.scale)))

    # ------------------------------------------------------------ input
    def begin(self, events, dt):
        self.time += dt
        self.prev_regions = self.regions; self.regions = []
        self.pressed = self.released = False; self.wheel = 0; self.keys = []; self.click_consumed = False
        self.drag_delta = (0, 0); self.pinch = None
        sw, sh = self.screen.get_size()
        for e in events:
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                self.down = True; self.pressed = True; self.press_pos = e.pos; self.dragged = False; self.last_mouse = e.pos
                self.owner = self._owner_at(e.pos)
            elif e.type == pygame.MOUSEMOTION:
                self.mouse = e.pos
                if self.down:
                    dx, dy = e.pos[0] - self.last_mouse[0], e.pos[1] - self.last_mouse[1]
                    self.drag_delta = (self.drag_delta[0] + dx, self.drag_delta[1] + dy); self.last_mouse = e.pos
                    if self.press_pos and math.hypot(e.pos[0] - self.press_pos[0], e.pos[1] - self.press_pos[1]) > self.s(9):
                        self.dragged = True
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                self.down = False; self.released = True; self.release_pos = e.pos; self.sliding = None
            elif e.type == pygame.MOUSEWHEEL:
                self.wheel += e.y if abs(e.y) >= abs(e.x) else -e.x
            elif e.type == pygame.KEYDOWN:
                self.keys.append(e.key)
            elif e.type == pygame.FINGERDOWN:
                self.touch = True; self.fingers[e.finger_id] = (e.x * sw, e.y * sh)
            elif e.type == pygame.FINGERMOTION:
                if e.finger_id in self.fingers and len(self.fingers) == 2:
                    ids = list(self.fingers)
                    a0, b0 = self.fingers[ids[0]], self.fingers[ids[1]]
                    d0 = math.dist(a0, b0)
                    self.fingers[e.finger_id] = (e.x * sw, e.y * sh)
                    a1, b1 = self.fingers[ids[0]], self.fingers[ids[1]]
                    d1 = math.dist(a1, b1)
                    if d0 > 1: self.pinch = (self.pinch or 1.0) * (d1 / d0)
                    self.dragged = True
                elif e.finger_id in self.fingers:
                    self.fingers[e.finger_id] = (e.x * sw, e.y * sh)
            elif e.type == pygame.FINGERUP:
                self.fingers.pop(e.finger_id, None)
        self.mouse = pygame.mouse.get_pos() if not self.touch else self.mouse
        self.hover_owner = self._owner_at(self.mouse)
        self.input_active = bool(events and any(e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION, pygame.MOUSEWHEEL,
                                                               pygame.KEYDOWN, pygame.FINGERDOWN, pygame.FINGERUP, pygame.FINGERMOTION) for e in events)) or self.down

    def invalidate(self, key=None):
        if key is None: self._layers.clear()
        else: self._layers.pop(key, None)

    def _mask(self, size, radius, corners):
        k = (size, radius, corners)
        m = self._masks.get(k)
        if m is None:
            m = pygame.Surface(size, pygame.SRCALPHA); m.fill((255, 255, 255, 0))
            tl, tr, bl, br = corners
            pygame.draw.rect(m, (255, 255, 255, 255), m.get_rect(), border_top_left_radius=radius if tl else 0, border_top_right_radius=radius if tr else 0,
                             border_bottom_left_radius=radius if bl else 0, border_bottom_right_radius=radius if br else 0)
            self._masks[k] = m
        return m

    def cached(self, key, rect, draw_fn, period=0.5, radius=0, corners=(0, 0, 0, 0)):
        """Draw an expensive, mostly-static layer only when needed; replay pixels + hit regions otherwise."""
        rect = pygame.Rect(rect).clip(self.screen.get_rect())
        c = self._layers.get(key)
        busy = any(abs(st['v']) > 0.2 for st in self.scrolls.values())
        if c is None or c['rect'] != rect or self.time - c['t'] > period or self.input_active or busy:
            start = len(self.regions)
            draw_fn()
            surf = self.screen.subsurface(rect).copy()
            if radius:
                surf = surf.convert_alpha(); surf.blit(self._mask(rect.size, radius, corners), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            self._layers[key] = dict(surf=surf, rect=rect, t=self.time, regions=self.regions[start:])
        else:
            self.screen.blit(c['surf'], rect); self.regions.extend(c['regions'])

    def _owner_at(self, pos):
        best = WORLD
        for layer, r in self.prev_regions:
            if layer > best and r.collidepoint(pos): best = layer
        return best

    def region(self, rect, layer=None):
        self.regions.append((self.layer if layer is None else layer, pygame.Rect(rect)))

    def _in_clip(self, p):
        return all(c.collidepoint(p) for c in self.clips)

    def clicked(self, rect):
        if not self.released or self.dragged or self.owner != self.layer or self.click_consumed: return False
        if not (rect.collidepoint(self.release_pos) and rect.collidepoint(self.press_pos)): return False
        if not (self._in_clip(self.release_pos)): return False
        self.click_consumed = True
        return True

    def hovered(self, rect):
        return (not self.touch) and self.hover_owner == self.layer and rect.collidepoint(self.mouse) and self._in_clip(self.mouse)

    def holding(self, rect):
        return self.down and not self.dragged and self.owner == self.layer and self.press_pos and rect.collidepoint(self.press_pos) \
            and rect.collidepoint(self.mouse) and self._in_clip(self.press_pos)

    def world_click(self):
        if self.released and not self.dragged and self.owner == WORLD and not self.click_consumed: return self.release_pos
        return None

    # ------------------------------------------------------------ drawing primitives
    def rect(self, r, color, radius=0, width=0):
        pygame.draw.rect(self.screen, color, r, width, border_radius=self.s(radius) if radius else 0)

    def shadow(self, r, radius=16, spread=10, alpha=46):
        r = pygame.Rect(r); sp = self.s(spread)
        k = (r.w, r.h, radius, sp, alpha)
        s = self._shadow.get(k)
        if s is None:
            small = pygame.Surface((max(4, (r.w + sp * 2) // 4), max(4, (r.h + sp * 2) // 4)), pygame.SRCALPHA)
            pygame.draw.rect(small, C['shadow'] + (alpha,), (sp // 4, sp // 4 + 1, max(1, r.w // 4), max(1, r.h // 4)), border_radius=max(1, self.s(radius) // 4))
            s = pygame.transform.smoothscale(small, (r.w + sp * 2, r.h + sp * 2))
            s = pygame.transform.smoothscale(pygame.transform.smoothscale(s, (max(2, s.get_width() // 3), max(2, s.get_height() // 3))), s.get_size())
            if len(self._shadow) > 200: self._shadow.clear()
            self._shadow[k] = s
        self.screen.blit(s, (r.x - sp, r.y - sp + self.s(3)))

    def card(self, r, color=None, radius=18, shadow=True, border=None):
        r = pygame.Rect(r)
        if shadow: self.shadow(r, radius)
        self.rect(r, color or C['panel'], radius)
        self.rect(r, border or C['line'], radius, max(1, self.s(1.2)))
        return r

    def tile(self, r, color=None, radius=18, accent=None):
        """list card: soft gradient, hairline border, small drop shadow"""
        r = pygame.Rect(r); col = color or (253, 244, 249)
        pygame.draw.rect(self.screen, (240, 214, 230), r.move(0, self.s(2)), border_radius=self.s(radius))
        self.screen.blit(self._grad_rect(r.w, r.h, self.s(radius), mixc(col, (255, 255, 255), 0.6), col, C['line'], gloss=False), r)
        return r

    def text(self, txt, x, y, size=15, color=None, weight='regular', anchor='topleft', maxw=None):
        color = color or C['text']
        txt = str(txt)
        surf = self.T.render(txt, self.fs(size), color, weight)
        if maxw and surf.get_width() > maxw:
            while len(txt) > 1 and self.T.width(txt + '...', self.fs(size), weight) > maxw: txt = txt[:-1]
            surf = self.T.render(txt + '...', self.fs(size), color, weight)
        r = surf.get_rect(**{anchor: (int(x), int(y))})
        self.screen.blit(surf, r)
        return r

    def wrap(self, txt, x, y, w, size=14, color=None, weight='regular', line_h=1.3, draw=True):
        words = str(txt).split(' '); lines = []; cur = ''
        f = self.fs(size)
        for wd in words:
            t = (cur + ' ' + wd).strip()
            if self.T.width(t, f, weight) <= w or not cur: cur = t
            else: lines.append(cur); cur = wd
        if cur: lines.append(cur)
        lh = int(f * line_h)
        if draw:
            for i, ln in enumerate(lines): self.text(ln, x, y + i * lh, size, color, weight)
        return len(lines) * lh

    def icon(self, name, x, y, size, anchor='center'):
        s = self.A.icon(name, self.s(size))
        r = s.get_rect(**{anchor: (int(x), int(y))}); self.screen.blit(s, r); return r

    # ------------------------------------------------------------ styled surfaces
    def _grad_rect(self, w, h, radius, top, bot, border=None, gloss=True):
        k = ('g', w, h, radius, top, bot, border, gloss)
        s = self._shadow.get(k)
        if s is None:
            g = pygame.Surface((1, 2)); g.set_at((0, 0), top); g.set_at((0, 1), bot)
            s = pygame.transform.smoothscale(g, (max(1, w), max(1, h))).convert_alpha()
            if gloss and h > 8:
                hl = pygame.Surface((w, max(1, h // 2)), pygame.SRCALPHA); hl.fill((255, 255, 255, 34)); s.blit(hl, (0, 0))
                pygame.draw.line(s, mixc(top, (255, 255, 255), 0.55), (radius, 1), (w - radius, 1), max(1, h // 22))
            m = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.rect(m, (255, 255, 255, 255), m.get_rect(), border_radius=radius)
            s.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            if border: pygame.draw.rect(s, border, s.get_rect(), max(1, self.s(1.5)), border_radius=radius)
            if len(self._shadow) > 400: self._shadow.clear()
            self._shadow[k] = s
        return s

    # ------------------------------------------------------------ widgets
    def button(self, r, label='', kind='primary', icon=None, enabled=True, size=15, radius=14, sub=None):
        r = pygame.Rect(r); self.region(r)
        bg, fg, pr = KINDS[kind]
        if not enabled: bg, fg = mixc(bg, (235, 228, 235), 0.65), mixc(fg, (180, 170, 180), 0.5)
        held = enabled and self.holding(r)
        hov = enabled and self.hovered(r)
        base = pr if held else (mixc(bg, (255, 255, 255), 0.1) if hov else bg)
        dy = self.s(2) if held else 0
        rad = min(self.s(radius), r.h // 2)
        flat = kind in ('ghost', 'white')
        if enabled and not held:
            sh = pygame.Rect(r.x + self.s(1), r.y + self.s(4), r.w - self.s(2), r.h)
            pygame.draw.rect(self.screen, mixc(pr, (255, 255, 255), 0.55) if flat else mixc(pr, (60, 20, 50), 0.15), sh, border_radius=rad)
        rr = r.move(0, dy)
        top = mixc(base, (255, 255, 255), 0.85 if flat else 0.22); bot = mixc(base, (255, 255, 255), 0.35) if flat else mixc(base, (80, 20, 60), 0.1)
        if not enabled: top = bot = base
        self.screen.blit(self._grad_rect(rr.w, rr.h, rad, top, bot, C['line'] if flat else None, gloss=enabled and not flat), rr)
        cx = rr.centerx; cy = rr.centery - (self.s(7) if sub else 0)
        if icon and label:
            tw = self.T.width(label, self.fs(size), 'bold'); isz = size * 1.35
            total = self.s(isz) + self.s(6) + tw
            self.icon(icon, cx - total / 2 + self.s(isz) / 2, cy, isz)
            self.text(label, cx - total / 2 + self.s(isz) + self.s(6), cy, size, fg, 'bold', 'midleft')
        elif icon:
            self.icon(icon, cx, cy, min(r.w, r.h) / self.scale * 0.55)
        else:
            self.text(label, cx, cy, size, fg, 'bold', 'center', maxw=rr.w - self.s(10))
        if sub: self.text(sub, cx, rr.centery + self.s(10), size * 0.72, mixc(fg, bg, 0.25), 'medium', 'center', maxw=rr.w - self.s(8))
        return enabled and self.clicked(r)

    def icon_button(self, center, icon, size=44, kind='white', enabled=True, badge=None):
        r = pygame.Rect(0, 0, self.s(size), self.s(size)); r.center = center
        clicked = self.button(r, '', kind, icon=icon, enabled=enabled, radius=size / 2)
        if badge:
            br = pygame.Rect(0, 0, self.s(18), self.s(18)); br.center = (r.right - self.s(4), r.top + self.s(4))
            pygame.draw.ellipse(self.screen, C['red'], br)
            self.text(str(badge), br.centerx, br.centery, 10, C['white'], 'bold', 'center')
        return clicked

    def progress(self, r, frac, color=None, bg=None, radius=8):
        r = pygame.Rect(r); frac = max(0.0, min(1.0, frac))
        rad = min(self.s(radius), r.h // 2)
        pygame.draw.rect(self.screen, bg or (246, 232, 241), r, border_radius=rad)
        pygame.draw.rect(self.screen, (236, 214, 228), r, 1, border_radius=rad)
        if frac > 0:
            col = color or C['pink']
            fw = max(r.h, int(r.w * frac))
            self.screen.blit(self._grad_rect(fw, r.h, rad, mixc(col, (255, 255, 255), 0.3), mixc(col, (60, 20, 50), 0.08)), r.topleft)

    def stars(self, x, y, rating, size=14, anchor='left'):
        n = 5; w = self.s(size) * n
        if anchor == 'center': x -= w // 2
        for i in range(n):
            f = max(0.0, min(1.0, rating - i))
            ic = 'star' if f >= 0.5 else None
            s = self.A.icon('star', self.s(size))
            if f < 0.5: s = s.copy(); s.set_alpha(60)
            self.screen.blit(s, (x + i * self.s(size), y))
        return w

    def chip(self, x, y, label, color, fg=None, size=11, anchor='topleft', icon=None):
        tw = self.T.width(label, self.fs(size), 'bold')
        pad = self.s(8); isz = self.s(size * 1.3) if icon else 0
        r = pygame.Rect(0, 0, tw + pad * 2 + (isz + self.s(3) if icon else 0), self.s(size * 2))
        setattr(r, anchor, (int(x), int(y)))
        self.rect(r, color, size)
        tx = r.x + pad
        if icon: self.icon(icon, tx + isz / 2, r.centery, size * 1.3); tx += isz + self.s(3)
        self.text(label, tx, r.centery, size, fg or C['white'], 'bold', 'midleft')
        return r

    def toggle(self, r, on):
        r = pygame.Rect(r); self.region(r)
        col = C['mint'] if on else (226, 212, 222)
        self.screen.blit(self._grad_rect(r.w, r.h, r.h // 2, mixc(col, (0, 0, 0), 0.06), mixc(col, (255, 255, 255), 0.2), gloss=False), r)
        kn = pygame.Rect(0, 0, r.h - self.s(6), r.h - self.s(6))
        kn.center = (r.right - r.h // 2 if on else r.left + r.h // 2, r.centery)
        pygame.draw.ellipse(self.screen, (190, 150, 175), kn.move(0, self.s(1.5)))
        pygame.draw.ellipse(self.screen, C['white'], kn)
        return (not on) if self.clicked(r) else on

    def slider(self, r, value, lo=0.0, hi=1.0, sid=None):
        r = pygame.Rect(r); self.region(r)
        t = (value - lo) / (hi - lo)
        track = pygame.Rect(r.x, r.centery - self.s(4), r.w, self.s(8))
        self.progress(track, t, C['pink'])
        kx = r.x + int(r.w * t)
        pygame.draw.circle(self.screen, C['white'], (kx, r.centery), self.s(11))
        pygame.draw.circle(self.screen, C['pink'], (kx, r.centery), self.s(11), max(2, self.s(3)))
        sid = sid or (r.x, r.y)
        if self.pressed and self.owner == self.layer and r.inflate(0, self.s(16)).collidepoint(self.press_pos) and self._in_clip(self.press_pos):
            self.sliding = sid
        if self.sliding == sid and self.down:
            t = max(0.0, min(1.0, (self.mouse[0] - r.x) / max(1, r.w)))
            self.dragged = True
            return lo + (hi - lo) * t
        return value

    def stepper(self, r, label_value, minus_ok=True, plus_ok=True, size=14):
        r = pygame.Rect(r); b = r.h
        self.rect(r, C['white'], b / 2 / self.scale); self.rect(r, C['line'], b / 2 / self.scale, max(1, self.s(1.5)))
        m = self.button((r.x, r.y, b, b), '-', 'primary', enabled=minus_ok, radius=b / 2 / self.scale, size=size * 1.3)
        p = self.button((r.right - b, r.y, b, b), '+', 'primary', enabled=plus_ok, radius=b / 2 / self.scale, size=size * 1.3)
        self.text(label_value, r.centerx, r.centery, size, C['text'], 'bold', 'center', maxw=r.w - 2 * b - self.s(6))
        return (-1 if m else 0) + (1 if p else 0)

    def tabs(self, r, items, active, size=13):
        r = pygame.Rect(r); self.rect(r, (250, 236, 245), r.h / 2 / self.scale); self.rect(r, C['line'], r.h / 2 / self.scale, max(1, self.s(1)))
        n = len(items); w = r.w / n; out = active
        for i, it in enumerate(items):
            tr = pygame.Rect(int(r.x + i * w) + self.s(3), r.y + self.s(3), int(w) - self.s(6), r.h - self.s(6))
            self.region(tr)
            if i == active:
                pygame.draw.rect(self.screen, (236, 150, 190), tr.move(0, self.s(2)), border_radius=tr.h // 2)
                self.screen.blit(self._grad_rect(tr.w, tr.h, tr.h // 2, (255, 140, 186), (238, 84, 146)), tr)
            elif self.hovered(tr): self.rect(tr, (250, 228, 240), tr.h / 2 / self.scale)
            self.text(it, tr.centerx, tr.centery, size, C['white'] if i == active else C['muted'], 'bold' if i == active else 'medium', 'center', maxw=tr.w - self.s(4))
            if self.clicked(tr): out = i
        return out

    # ------------------------------------------------------------ scrolling
    def scroll_begin(self, sid, r):
        r = pygame.Rect(r); st = self.scrolls.setdefault(sid, dict(y=0.0, v=0.0, h=0))
        self.region(r)
        inside_press = self.press_pos and r.collidepoint(self.press_pos) and self.owner == self.layer
        if self.down and inside_press and self.dragged and self.sliding is None:
            st['y'] -= self.drag_delta[1]; st['v'] = -self.drag_delta[1] * 0.6
        elif not self.down:
            st['y'] += st['v']; st['v'] *= 0.9
            if abs(st['v']) < 0.3: st['v'] = 0
        if self.wheel and r.collidepoint(self.mouse) and self.hover_owner <= self.layer:
            st['y'] -= self.wheel * self.s(60); st['v'] = 0
        maxy = max(0, st['h'] - r.h)
        st['y'] = max(0.0, min(st['y'], maxy))
        self.clips.append(r)
        self.screen.set_clip(r)
        return r.y - int(st['y'])

    def scroll_end(self, sid, content_h):
        st = self.scrolls[sid]; r = self.clips.pop(); st['h'] = content_h
        self.screen.set_clip(self.clips[-1] if self.clips else None)
        if content_h > r.h:
            frac = r.h / content_h; bh = max(self.s(30), int(r.h * frac))
            by = r.y + int((r.h - bh) * (st['y'] / max(1, content_h - r.h)))
            self.rect((r.right - self.s(5), by, self.s(4), bh), C['pink2'], 2)

    def scroll_to_top(self, sid):
        if sid in self.scrolls: self.scrolls[sid]['y'] = 0

    # ------------------------------------------------------------ charts
    def line_chart(self, r, series, colors, labels=None, money_axis=True):
        r = pygame.Rect(r)
        self.rect(r, C['panel2'], 12)
        vals = [v for s in series for v in s] or [0]
        lo, hi = min(0, min(vals)), max(1, max(vals))
        pad = self.s(10); inner = pygame.Rect(r.x + self.s(44), r.y + pad, r.w - self.s(54), r.h - pad * 2 - self.s(14))
        for k in range(3):
            v = lo + (hi - lo) * k / 2; y = inner.bottom - inner.h * k / 2
            pygame.draw.line(self.screen, C['line'], (inner.x, y), (inner.right, y), 1)
            self.text(money(v) if money_axis else f"{v:.0f}", inner.x - self.s(5), y, 9, C['muted'], 'medium', 'midright')
        if lo < 0 < hi:
            y0 = inner.bottom - inner.h * (0 - lo) / (hi - lo)
            pygame.draw.line(self.screen, C['muted'], (inner.x, y0), (inner.right, y0), 1)
        for s, col in zip(series, colors):
            if len(s) < 2:
                continue
            pts = [(inner.x + inner.w * i / (len(s) - 1), inner.bottom - inner.h * (v - lo) / (hi - lo)) for i, v in enumerate(s)]
            pygame.draw.lines(self.screen, col, False, pts, max(2, self.s(2.5)))
            pygame.draw.circle(self.screen, col, (int(pts[-1][0]), int(pts[-1][1])), self.s(4))
        if labels:
            self.text(labels[0], inner.x, inner.bottom + self.s(3), 9, C['muted'])
            self.text(labels[1], inner.right, inner.bottom + self.s(3), 9, C['muted'], anchor='topright')

    def bars(self, r, items, color=None):
        """items: list of (label, value). horizontal bars."""
        r = pygame.Rect(r); mx = max([abs(v) for _, v in items] + [1])
        rh = r.h / max(1, len(items))
        for i, (lab, v) in enumerate(items):
            y = int(r.y + i * rh)
            self.text(lab, r.x, y + rh / 2, 11, C['muted'], 'medium', 'midleft', maxw=self.s(90))
            br = pygame.Rect(r.x + self.s(96), y + int(rh * 0.25), int((r.w - self.s(170)) * abs(v) / mx), max(2, int(rh * 0.5)))
            self.rect(br, color or C['lav'], 6)
            self.text(money(v), r.right, y + rh / 2, 11, C['text'], 'bold', 'midright')
