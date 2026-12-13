"""Asset loading: atlases, fonts, text cache, dress-up character compositor."""
import json, os, random
from collections import OrderedDict
import pygame

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
def _unit_px():
    try: return int(json.load(open(os.path.join(BASE, 'art', 'atlas.json'))).get('unit_px', 3))
    except Exception: return 3
UNIT_PX = _unit_px()  # art is authored at this many px per world unit (atlas.json)


def path(*p): return os.path.join(BASE, *p)


def hexrgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Text:
    def __init__(self):
        self.files = {'regular': path('fonts', 'Poppins-Regular.ttf'), 'medium': path('fonts', 'Poppins-Medium.ttf'),
                      'bold': path('fonts', 'Poppins-Bold.ttf')}
        self.fonts = {}
        self.cache = OrderedDict()

    def font(self, size, weight='regular'):
        k = (int(size), weight)
        f = self.fonts.get(k)
        if f is None:
            f = pygame.font.Font(self.files[weight], max(6, int(size)))
            self.fonts[k] = f
        return f

    def render(self, text, size, color, weight='regular'):
        k = (text, int(size), color, weight)
        s = self.cache.get(k)
        if s is None:
            s = self.font(size, weight).render(text, True, color)
            self.cache[k] = s
            if len(self.cache) > 900:
                for _ in range(200): self.cache.popitem(last=False)
        else:
            self.cache.move_to_end(k)
        return s

    def width(self, text, size, weight='regular'):
        return self.font(size, weight).size(text)[0]


class Assets:
    def __init__(self):
        self.manifest = json.load(open(path('art', 'atlas.json')))
        self.sheets = {}
        for name in ('stores', 'misc', 'chars'):
            self.sheets[name] = pygame.image.load(path('art', name + '.png')).convert_alpha()
        self.text = Text()
        self._scaled = {}
        self.meta = self.manifest['char_meta']
        self.themes = self.manifest['themes']
        self._tint = {}
        self._comp = OrderedDict()
        self._spr = OrderedDict(); self._crop = OrderedDict(); self._fade = OrderedDict()

    # -------- raw sprites
    def store(self, key):
        x, y, w, h = self.manifest['stores'][key]
        return self.sheets['stores'].subsurface((x, y, w, h))

    def misc(self, key):
        r = self.manifest['misc'].get(key)
        if not r: return None
        return self.sheets['misc'].subsurface(tuple(r))

    def icon(self, name, size):
        k = ('icon', name, int(size))
        s = self._scaled.get(k)
        if s is None:
            raw = self.misc('icon/' + name)
            if raw is None: raw = self.misc('icon/sparkle')
            s = pygame.transform.smoothscale(raw, (int(size), int(size)))
            self._scaled[k] = s
        return s

    def scaled(self, kind, key, scale):
        """kind: 'store' | 'misc'; scale relative to authored 3px/unit."""
        k = (kind, key, round(scale, 3))
        s = self._scaled.get(k)
        if s is None:
            raw = self.store(key) if kind == 'store' else self.misc(key)
            w, h = raw.get_size()
            s = pygame.transform.smoothscale(raw, (max(1, round(w * scale)), max(1, round(h * scale))))
            self._scaled[k] = s
        return s

    # -------- characters
    def _part(self, key):
        r = self.manifest['chars'].get(key)
        if not r: return None
        x, y, w, h, ox, oy = r
        return self.sheets['chars'].subsurface((x, y, w, h)), ox, oy

    def _tinted(self, key, color):
        k = (key, color)
        s = self._tint.get(k)
        if s is None:
            p = self._part(key)
            if not p: return None
            s = p[0].copy(); s.fill(hexrgb(color) + (255,), special_flags=pygame.BLEND_RGBA_MULT)
            self._tint[k] = s
            if len(self._tint) > 4000: self._tint.clear()
        return s

    def compose(self, O, frame):
        """O: outfit dict. Returns 96x144 surface at authored scale."""
        meta = self.meta
        view = meta['frames'][frame]
        order = meta['front_order'] if view == 'front' else meta['side_order']
        fw, fh = meta['frame_size']
        out = pygame.Surface((fw, fh), pygame.SRCALPHA)
        for part in order:
            cat = meta['part_cat'][part]
            if cat is None: var = 'x'
            elif cat == 'skin': var = str(O['skin'])
            elif cat == 'acc':
                if O['acc'] == 'none': continue
                var = O['acc']
            else:
                if cat == 'bottom' and O['top'] == 'dress': continue
                var = O[cat]
            key = f'{frame}/{part}/{var}'
            p = self._part(key)
            if not p: continue
            img, ox, oy = p
            if cat in ('hair', 'top', 'bottom', 'shoes'):
                img = self._tinted(key, O[cat + '_c'])
            out.blit(img, (ox, oy))
        return out

    def char_frame(self, O, frame, scale, flip=False, okey=None, tint=None):
        okey = okey or outfit_key(O)
        if tint == (255, 255, 255): tint = None
        k = (okey, frame, round(scale, 3), flip, tint)
        s = self._comp.get(k)
        if s is None:
            if tint:
                s = self.char_frame(O, frame, scale, flip, okey).copy()
                s.fill(tint, special_flags=pygame.BLEND_RGB_MULT)
            else:
                base = self.compose(O, frame)
                w, h = base.get_size()
                s = pygame.transform.smoothscale(base, (max(1, round(w * scale)), max(1, round(h * scale))))
                if flip: s = pygame.transform.flip(s, True, False)
            self._comp[k] = s
            if len(self._comp) > 1400:
                for _ in range(300): self._comp.popitem(last=False)
        else:
            self._comp.move_to_end(k)
        return s

    def char_base(self, O, frame, scale, flip=False, okey=None):
        """Untinted world frame cropped to its visible pixels: (plain_surface, ox, oy, frame_w, frame_h). Plain (not RLE)
        so it can be copied for tinting and alpha-faded."""
        okey = okey or outfit_key(O)
        k = (okey, frame, round(scale, 3), flip)
        e = self._crop.get(k)
        if e is None:
            base = self.compose(O, frame)
            w, h = base.get_size()
            full = pygame.transform.smoothscale(base, (max(1, round(w * scale)), max(1, round(h * scale))))
            if flip: full = pygame.transform.flip(full, True, False)
            r = full.get_bounding_rect()
            e = (full.subsurface(r).copy(), r.x, r.y, full.get_width(), full.get_height())
            self._crop[k] = e
            if len(self._crop) > 700:
                for _ in range(150): self._crop.popitem(last=False)
        else:
            self._crop.move_to_end(k)
        return e

    def char_sprite(self, O, frame, scale, flip=False, okey=None, tint=None):
        """World-drawing variant of char_frame: (sprite, ox, oy, frame_w, frame_h). The sprite is cropped to its visible
        pixels and RLE-encoded (fully transparent pixels skipped, opaque runs copied), which makes the ~40 shopper blits per
        frame several times cheaper in WebAssembly. Same pixels as blitting char_frame() at (x, y) when drawn at
        (x + ox, y + oy)."""
        okey = okey or outfit_key(O)
        if tint == (255, 255, 255): tint = None
        k = (okey, frame, round(scale, 3), flip, tint)
        e = self._spr.get(k)
        if e is None:
            plain, ox, oy, fw, fh = self.char_base(O, frame, scale, flip, okey)
            spr = plain.copy()
            if tint: spr.fill(tint, special_flags=pygame.BLEND_RGB_MULT)
            e = (fast_sprite(spr), ox, oy, fw, fh)
            self._spr[k] = e
            if len(self._spr) > 1400:
                for _ in range(300): self._spr.popitem(last=False)
        else:
            self._spr.move_to_end(k)
        return e

    def char_fade(self, O, frame, scale, flip=False, okey=None, tint=None):
        """Plain (alpha-moddable) cropped frame for shoppers fading in/out; the caller sets and resets its alpha."""
        okey = okey or outfit_key(O)
        if tint == (255, 255, 255): tint = None
        e = self.char_base(O, frame, scale, flip, okey)
        if not tint: return e
        k = (okey, frame, round(scale, 3), flip, tint)
        s = self._fade.get(k)
        if s is None:
            s = e[0].copy(); s.fill(tint, special_flags=pygame.BLEND_RGB_MULT)
            self._fade[k] = s
            if len(self._fade) > 96: self._fade.popitem(last=False)
        return (s,) + e[1:]

    def has_char_sprite(self, okey, frame, scale, flip, tint):
        if tint == (255, 255, 255): tint = None
        return (okey, frame, round(scale, 3), flip, tint) in self._spr

    def pet_frame(self, pet, frame, scale, flip=False):
        k = ('pet', pet, frame, round(scale, 3), flip)
        s = self._scaled.get(k)
        if s is None:
            s = self.scaled('misc', f'pet/{pet}/{frame}', scale)
            if flip: s = pygame.transform.flip(s, True, False)
            self._scaled[k] = s
        return s

    def clear_scaled(self):
        self._scaled = {k: v for k, v in self._scaled.items() if k[0] == 'icon'}
        self._comp.clear(); self._spr.clear(); self._crop.clear(); self._fade.clear()


RLE = True


def fast_sprite(surf):
    """Per-pixel-alpha surface prepared for repeated blitting: RLE-accelerated by SDL. Never lock/copy/read the result
    (that would decode it again); keep the original if pixels are needed."""
    if RLE: surf.set_alpha(255, pygame.RLEACCEL)
    return surf


def outfit_key(O):
    return (O['skin'], O['hair'], O['hair_c'], O['top'], O['top_c'], O['bottom'], O['bottom_c'], O['shoes'], O['shoes_c'], O['acc'])


HAIR_W = [('long', 5), ('bun', 3), ('ponytail', 4), ('pigtails', 2), ('bob', 3), ('afro', 2), ('short', 2)]
TOP_W = [('puff', 4), ('crop', 3), ('dress', 4), ('cardigan', 3), ('tee', 3), ('hoodie', 3)]
BOT_W = [('skirt', 4), ('jeans', 4), ('flare', 3), ('shorts', 2)]
ACC_W = [('none', 5), ('bow', 3), ('headband', 2), ('glasses', 2), ('beret', 1), ('tote', 2)]


def wpick(rnd, items):
    tot = sum(w for _, w in items); r = rnd.random() * tot
    for k, w in items:
        r -= w
        if r <= 0: return k
    return items[-1][0]


def random_outfit(rnd, palette):
    return dict(skin=rnd.randint(0, 4), hair=wpick(rnd, HAIR_W), hair_c=rnd.choice(palette['hair'][:6] + palette['hair'][:3]),
                top=wpick(rnd, TOP_W), top_c=rnd.choice(palette['cloth']), bottom=wpick(rnd, BOT_W), bottom_c=rnd.choice(palette['cloth']),
                shoes=rnd.choice(['sneakers', 'sneakers', 'boots']), shoes_c=rnd.choice(['#ffffff', '#f9a8d4', '#1f2937', '#fde68a', '#c4b5fd']),
                acc=wpick(rnd, ACC_W))
