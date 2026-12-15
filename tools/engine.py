import numpy as np, colorsys, math, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import os
U = int(os.environ.get("GLOW_UNIT", "6"))  # output pixels per design unit; must divide the 12 px supersample (6 = crisp on high-DPI screens)
assert 12 % U == 0, "GLOW_UNIT must divide 12 (3, 4, 6 or 12)"

def hx(h):
    if isinstance(h, tuple): return h
    h = h.lstrip('#')
    if len(h) == 3: h = ''.join(ch * 2 for ch in h)
    return tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4))

def adj(c, l=1.0, s=1.0, dl=0.0, h=0.0):
    c = hx(c); H, L, S = colorsys.rgb_to_hls(*c)
    L = min(1, max(0, L * l + dl)); S = min(1, max(0, S * s)); H = (H + h) % 1
    return colorsys.hls_to_rgb(H, L, S)

def mix(a, b, t):
    a, b = hx(a), hx(b); return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))

def shift(m, dx, dy):
    out = np.zeros_like(m); h, w = m.shape[:2]
    dx, dy = int(round(dx)), int(round(dy))
    if abs(dx) >= w or abs(dy) >= h: return out
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = \
        m[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out

def blur(m, sig):
    if sig < 0.3: return m
    im = Image.fromarray(np.clip(m * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(sig)), np.float32) / 255

def dilate(m, r):
    if r < 0.5: return m
    b = blur(m, r / 1.645)
    return np.clip((b - 0.03) * 12 + 0.5, 0, 1) * (b > 0.005) if False else np.clip((b - 0.05) / 0.06 + 0.5, 0, 1)

def erode(m, r):
    return 1 - dilate(1 - m, r)

# ---------------- pixel font 3x5 ----------------
PF = {
 'A':"010101111101101",'B':"110101110101110",'C':"011100100100011",'D':"110101101101110",
 'E':"111100110100111",'F':"111100110100100",'G':"011100101101011",'H':"101101111101101",
 'I':"111010010010111",'J':"001001001101010",'K':"101101110101101",'L':"100100100100111",
 'M':"101111111101101",'N':"110101101101101",'O':"010101101101010",'P':"110101110100100",
 'Q':"010101101110011",'R':"110101110101101",'S':"011100010001110",'T':"111010010010010",
 'U':"101101101101111",'V':"101101101101010",'W':"101101111111101",'X':"101101010101101",
 'Y':"101101010010010",'Z':"111001010100111",'0':"111101101101111",'1':"010110010010111",
 '2':"110001010100111",'3':"110001010001110",'4':"101101111001001",'5':"111100110001110",
 '6':"011100111101111",'7':"111001010010010",'8':"111101111101111",'9':"111101111001110",
 '$':"011110010011110",'!':"010010010000010",' ':"000000000000000",'%':"101001010100101",
 '?':"110001010000010",'-':"000000111000000",'.':"000000000000010",'&':"010101010101011","'":"010010000000000",
}

FONTS = {}
def font(path, size):
    k = (path, size)
    if k not in FONTS: FONTS[k] = ImageFont.truetype(path, size)
    return FONTS[k]

OUTLINE_DARK = hx('#1c1628')

class Style:
    def __init__(self, key, name, **kw):
        self.key, self.name = key, name
        self.__dict__.update(kw)

STYLES = [
    Style('pixel', 'Pixel Art', s=1, hr=0.30, hwr=1.0, sw=12, nk=0, aw=3, lw=4, face='pixel',
          font=None, bg='#e8e4f0', title_font='/usr/share/fonts/truetype/google-fonts/ofl/archivoblack/ArchivoBlack-Regular.ttf'),
    Style('realistic', 'Realistic', s=12, hr=0.155, hwr=0.80, sw=10.5, nk=1.6, aw=2.4, lw=3.1, face='real',
          font='/usr/share/fonts/opentype/inter/Inter-Bold.otf', bg='#e9e7e3',
          title_font='/usr/share/fonts/opentype/inter/Inter-Bold.otf'),
    Style('stylized', 'Stylized (Less Realistic)', s=12, hr=0.21, hwr=0.88, sw=11, nk=1.0, aw=2.8, lw=3.5, face='semi',
          font='/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf', bg='#eef1f5',
          title_font='/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'),
    Style('cartoon', 'Cartoon', s=12, hr=0.40, hwr=1.08, Hc=41.0, sw=11.5, nk=0, aw=3.2, lw=4.0, face='toon',
          font='/usr/share/fonts/truetype/google-fonts/ofl/archivoblack/ArchivoBlack-Regular.ttf', bg='#fff5e6',
          title_font='/usr/share/fonts/truetype/google-fonts/ofl/archivoblack/ArchivoBlack-Regular.ttf'),
    Style('neon', 'Neon Retro Mall (Synthwave)', s=12, hr=0.22, hwr=0.86, sw=10.5, nk=1.0, aw=2.6, lw=3.3, face='neon',
          font='/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf', bg='#0c0618',
          title_font='/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf'),
]

NEON_BASE = hx('#140a24')

def neon_color(c):
    H, L, S = colorsys.rgb_to_hls(*hx(c))
    if S < 0.18: return hx('#c9d1ff') if L > 0.35 else hx('#8f7bff')
    return colorsys.hls_to_rgb(H, 0.62, 1.0)


class Canvas:
    def __init__(self, st, wu, hu, seed=1):
        self.st = st; self.s = st.s; self.wu, self.hu = wu, hu
        self.W = int(round(wu * self.s)); self.H = int(round(hu * self.s))
        self.buf = np.zeros((self.H, self.W, 4), np.float32)
        self.solid = np.zeros((self.H, self.W), np.float32)
        self.rng = np.random.default_rng(seed)
        self.only = None; self.cur = None

    # ---------- primitives (coords in units) ----------
    def _shape(self, fn, col, kind='body', a=1.0, **kw):
        if self.only is not None and self.cur not in self.only: return
        img = Image.new('L', (self.W, self.H), 0); d = ImageDraw.Draw(img)
        fn(d, self.s)
        bb = img.getbbox()
        if not bb: return
        pad = int(6 * self.s) + 2
        x0, y0 = max(0, bb[0] - pad), max(0, bb[1] - pad)
        x1, y1 = min(self.W, bb[2] + pad), min(self.H, bb[3] + pad)
        m = np.asarray(img.crop((x0, y0, x1, y1)), np.float32) / 255
        bw, bh = (bb[2] - bb[0]) / self.s, (bb[3] - bb[1]) / self.s
        if kind == 'glass':
            if self.st.key == 'neon':
                kind = 'detail'; col = mix(neon_color(col), NEON_BASE, 0.78)
                self._over((x0, y0, x1, y1), self._fill(m, col), m * a); return
            kind = 'detail'
        getattr(self, 'r_' + self.st.key)(m, (x0, y0, x1, y1), hx(col), kind, a, bw, bh,
                                           (bb[1] - y0, bb[3] - y0), kw)

    def rect(self, x0, y0, x1, y1, col, r=0, **kw):
        if x1 < x0: x0, x1 = x1, x0
        if y1 < y0: y0, y1 = y1, y0
        def f(d, s):
            box = [x0 * s, y0 * s, max(x0 * s, x1 * s - 1), max(y0 * s, y1 * s - 1)]
            rr = min(r * s, (box[2] - box[0]) / 2, (box[3] - box[1]) / 2)
            if rr >= 1: d.rounded_rectangle(box, radius=rr, fill=255)
            else: d.rectangle(box, fill=255)
        self._shape(f, col, **kw)

    def ell(self, x0, y0, x1, y1, col, **kw):
        def f(d, s): d.ellipse([x0 * s, y0 * s, max(x0 * s, x1 * s - 1), max(y0 * s, y1 * s - 1)], fill=255)
        self._shape(f, col, **kw)

    def circ(self, cx, cy, r, col, **kw):
        self.ell(cx - r, cy - r, cx + r, cy + r, col, **kw)

    def poly(self, pts, col, **kw):
        def f(d, s): d.polygon([(x * s, y * s) for x, y in pts], fill=255)
        self._shape(f, col, **kw)

    def line(self, pts, w, col, cap=True, **kw):
        def f(d, s):
            P = [(x * s, y * s) for x, y in pts]; ww = max(1, int(round(w * s)))
            d.line(P, fill=255, width=ww, joint='curve')
            if cap and ww > 2:
                r = ww / 2
                for x, y in (P[0], P[-1]): d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        self._shape(f, col, **kw)

    def limb(self, pts, w, col, **kw):
        def f(d, s):
            P = [(x * s, y * s) for x, y in pts]; ww = max(1, int(round(w * s))); r = ww / 2
            d.line(P, fill=255, width=ww, joint='curve')
            for x, y in P: d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        self._shape(f, col, **kw)

    def arc(self, x0, y0, x1, y1, a0, a1, w, col, **kw):
        def f(d, s): d.arc([x0 * s, y0 * s, x1 * s, y1 * s], a0, a1, fill=255, width=max(1, int(round(w * s))))
        self._shape(f, col, **kw)

    def chord(self, x0, y0, x1, y1, a0, a1, col, **kw):
        def f(d, s): d.chord([x0 * s, y0 * s, x1 * s - 1, y1 * s - 1], a0, a1, fill=255)
        self._shape(f, col, **kw)

    def multi(self, fns, col, **kw):
        """several sub-shapes merged into one mask: fns = list of ('rect'|'ell'|'poly'|'line', args)"""
        def f(d, s):
            for t, args in fns:
                if t == 'rect': x0, y0, x1, y1 = args; d.rectangle([x0*s, y0*s, x1*s-1, y1*s-1], fill=255)
                elif t == 'ell': x0, y0, x1, y1 = args; d.ellipse([x0*s, y0*s, x1*s-1, y1*s-1], fill=255)
                elif t == 'poly': d.polygon([(x*s, y*s) for x, y in args], fill=255)
                elif t == 'line':
                    pts, w = args; d.line([(x*s, y*s) for x, y in pts], fill=255, width=max(1, int(round(w*s))))
        self._shape(f, col, **kw)

    def text(self, cx, cy, txt, size, col, kind='text', **kw):
        txt = txt.upper() if self.st.key == 'pixel' else txt
        if self.st.key == 'pixel' and size < 3.4: return
        def f(d, s):
            if self.st.key == 'pixel':
                sc = max(1, int(round(size / 6)))
                gw = 4 * sc; tw = len(txt) * gw - sc; th = 5 * sc
                x0 = int(round(cx - tw / 2)); y0 = int(round(cy - th / 2))
                for i, ch in enumerate(txt):
                    g = PF.get(ch, PF[' '])
                    for k, bit in enumerate(g):
                        if bit == '1':
                            px = x0 + i * gw + (k % 3) * sc; py = y0 + (k // 3) * sc
                            d.rectangle([px, py, px + sc - 1, py + sc - 1], fill=255)
            else:
                fnt = font(self.st.font, max(6, int(size * s)))
                d.text((cx * s, cy * s), txt, font=fnt, fill=255, anchor='mm')
        self._shape(f, col, kind=kind, **kw)

    def shadow(self, cx, cy, rx, ry, a=0.28):
        if self.st.key == 'neon':
            self.ell(cx - rx, cy - ry, cx + rx, cy + ry, '#ff4fd8', kind='floorglow', a=0.35); return
        self.ell(cx - rx, cy - ry, cx + rx, cy + ry, '#000000', kind='shadow', a=a)

    # ---------- compositing ----------
    def _over(self, reg, rgb, al):
        x0, y0, x1, y1 = reg; B = self.buf[y0:y1, x0:x1]
        al = np.clip(al, 0, 1)[..., None]
        B[..., :3] = rgb * al + B[..., :3] * (1 - al)
        B[..., 3:] = al + B[..., 3:] * (1 - al)

    def _add(self, reg, rgb, al):
        x0, y0, x1, y1 = reg; B = self.buf[y0:y1, x0:x1]
        al = np.clip(al, 0, 1)[..., None]
        B[..., :3] = B[..., :3] + rgb * al
        B[..., 3:] = 1 - (1 - B[..., 3:]) * (1 - al)
        B[..., :3] = np.minimum(B[..., :3], B[..., 3:])

    def _darken(self, reg, amt):
        x0, y0, x1, y1 = reg; B = self.buf[y0:y1, x0:x1]
        B[..., :3] *= (1 - np.clip(amt, 0, 1))[..., None]

    def _solid(self, reg, m):
        x0, y0, x1, y1 = reg
        self.solid[y0:y1, x0:x1] = np.maximum(self.solid[y0:y1, x0:x1], m)

    def _fill(self, m, col):
        return np.broadcast_to(np.array(col, np.float32), m.shape + (3,)).copy()

    # ---------- style renderers ----------
    def r_pixel(self, m, reg, col, kind, a, bw, bh, yr, kw):
        m = (m > 0.5).astype(np.float32)
        rgb = self._fill(m, col)
        if kind == 'shadow':
            self._over(reg, rgb, m * a); return
        if kind == 'floorglow': return
        if kind == 'body' and not kw.get('flat'):
            edge = m * (1 - shift(m, -1, -1))
            dark = np.array(adj(col, l=0.74, s=1.05, h=0.012), np.float32)
            rgb = rgb * (1 - edge[..., None]) + dark * edge[..., None]
            if bw >= 4 and bh >= 4:
                hl = m * (1 - shift(m, 1, 1)) * (1 - edge)
                lite = np.array(adj(col, l=1.14, dl=0.03), np.float32)
                rgb = rgb * (1 - hl[..., None]) + lite * hl[..., None]
        self._over(reg, rgb, m * a)
        if a > 0.6 and kind != 'nooutline': self._solid(reg, m)

    def r_stylized(self, m, reg, col, kind, a, bw, bh, yr, kw):
        s = self.s
        if kind == 'shadow': self._over(reg, self._fill(m, col), blur(m, 0.3 * s) * a); return
        if kind == 'floorglow': return
        if kind in ('body', 'text') and not kw.get('flat'):
            ol = dilate(m, kw.get('ol', 0.32) * s)
            self._over(reg, self._fill(m, adj(col, l=0.52, s=0.9)), ol * a)
        rgb = self._fill(m, col)
        if kind == 'body' and not kw.get('flat'):
            k = min(1.3, 0.28 * min(bw, bh)) * s
            band = m * (1 - shift(m, -k, -k))
            sh = np.array(adj(col, l=0.8, s=1.05, h=0.015), np.float32)
            rgb = rgb * (1 - band[..., None]) + sh * band[..., None]
        if kind == 'glow':
            self._add(reg, self._fill(m, col), blur(m, 0.9 * s) * 0.35)
        self._over(reg, rgb, m * a)

    def r_cartoon(self, m, reg, col, kind, a, bw, bh, yr, kw):
        s = self.s
        if kind == 'shadow': self._over(reg, self._fill(m, col), m * a * 0.9); return
        if kind == 'floorglow': return
        col = adj(col, s=1.22, dl=0.015) if kind != 'shadow' else col
        olw = kw.get('ol', {'body': 0.75, 'text': 0.55, 'glow': 0.5}.get(kind, 0))
        if olw > 0 and not kw.get('flat'):
            ol = dilate(m, olw * s)
            self._over(reg, self._fill(m, OUTLINE_DARK), ol * a)
        rgb = self._fill(m, col)
        if kind == 'body' and not kw.get('flat'):
            k = min(1.6, 0.3 * min(bw, bh)) * s
            band = m * (1 - shift(m, -k, -k))
            sh = np.array(adj(col, l=0.74, s=1.1, h=0.02), np.float32)
            rgb = rgb * (1 - band[..., None]) + sh * band[..., None]
            if min(bw, bh) > 3.2:
                k2 = min(1.0, 0.18 * min(bw, bh)) * s
                hl = erode(m, 0.7 * s) * (1 - shift(m, k2, k2))
                rgb = rgb * (1 - 0.45 * hl[..., None]) + 0.45 * hl[..., None]
        self._over(reg, rgb, m * a)

    def r_realistic(self, m, reg, col, kind, a, bw, bh, yr, kw):
        s = self.s
        if kind == 'shadow': self._over(reg, self._fill(m, col), blur(m, 1.0 * s) * a); return
        if kind == 'floorglow': return
        col = adj(col, s=0.86)
        mm = min(bw, bh)
        if kind == 'body' and not kw.get('flat'):
            cs = blur(shift(m, 0.45 * s, 0.6 * s), 0.7 * s) * 0.32 * a
            self._darken(reg, cs * (1 - m))
            sig = max(0.5, min(3.0, 0.2 * mm)) * s
            b = blur(m, sig)
            e = np.clip((b - 0.5) * 2, 0, 1)
            shade = 0.70 + 0.30 * np.sqrt(e)
            d = max(1, 0.5 * sig)
            dirn = shift(b, d, d) - shift(b, -d, -d)
            shade = shade * (1 - 0.42 * np.clip(dirn * 1.6, -0.6, 1))
            h = m.shape[0]; yy = np.arange(h, dtype=np.float32)[:, None]
            t = np.clip((yy - yr[0]) / max(1, yr[1] - yr[0]), 0, 1)
            shade = shade * (1.07 - 0.16 * t)
            noise = 1 + 0.035 * (self.rng.random(m.shape, dtype=np.float32) - 0.5)
            shade = shade * noise
            rgb = np.clip(self._fill(m, col) * shade[..., None], 0, 1)
            if kw.get('spec'):
                sp = erode(m, 0.5 * s) * np.clip(-dirn * 3, 0, 1)
                rgb = rgb + (1 - rgb) * 0.6 * sp[..., None]
        else:
            h = m.shape[0]; yy = np.arange(h, dtype=np.float32)[:, None]
            t = np.clip((yy - yr[0]) / max(1, yr[1] - yr[0]), 0, 1)
            rgb = np.clip(self._fill(m, col) * (1.04 - 0.1 * t)[..., None], 0, 1)
        if kind == 'glow':
            self._add(reg, self._fill(m, col), blur(m, 1.4 * s) * 0.55 * a)
        self._over(reg, rgb, m * a)

    def r_neon(self, m, reg, col, kind, a, bw, bh, yr, kw):
        s = self.s
        nc = hx(kw['neon']) if 'neon' in kw else neon_color(col)
        if kind == 'shadow': return
        if kind == 'floorglow':
            self._add(reg, self._fill(m, col), blur(m, 1.2 * s) * a); return
        if kind == 'body' and kw.get('flat'):
            self._over(reg, self._fill(m, mix(col, NEON_BASE, 0.84)), m * a); return
        if kind == 'body' and not kw.get('flat'):
            fillc = mix(col, NEON_BASE, 0.8)
            h = m.shape[0]; yy = np.arange(h, dtype=np.float32)[:, None]
            t = np.clip((yy - yr[0]) / max(1, yr[1] - yr[0]), 0, 1)
            rgb = self._fill(m, fillc) * (1.25 - 0.45 * t)[..., None]
            self._over(reg, np.clip(rgb, 0, 1), m * a)
            ew = 0.42 if mm_ok(bw, bh) else 0.3
            edge = np.clip(m - erode(m, ew * s), 0, 1)
            self._over(reg, self._fill(m, nc), edge * a)
            self._add(reg, self._fill(m, nc), blur(edge, 1.1 * s) * 0.75 * a)
        else:
            c2 = nc if kind in ('glow', 'text') else mix(nc, col, 0.35)
            self._over(reg, self._fill(m, c2), m * a)
            g = {'glow': 0.9, 'text': 1.0}.get(kind, 0.35)
            self._add(reg, self._fill(m, c2), blur(m, (1.6 if kind != 'detail' else 0.7) * s) * g * a)

    # ---------- finalize ----------
    def image(self):
        if self.st.key == 'pixel':
            sol = (self.solid > 0.5)
            im = Image.fromarray((sol * 255).astype(np.uint8))
            dil = np.asarray(im.filter(ImageFilter.MaxFilter(3)), np.uint8) > 0
            # 4-neighbour outline
            n4 = sol.copy()
            n4[1:] |= sol[:-1]; n4[:-1] |= sol[1:]; n4[:, 1:] |= sol[:, :-1]; n4[:, :-1] |= sol[:, 1:]
            ol = n4 & ~sol
            B = self.buf
            B[ol, :3] = np.array(OUTLINE_DARK) ; B[ol, 3] = 1
            out = self._unpremul(B)
            return out.resize((self.W * U, self.H * U), Image.NEAREST)
        f = self.s // U
        B = self.buf.reshape(self.H // f, f, self.W // f, f, 4).mean(axis=(1, 3))
        return self._unpremul(B)

    def _unpremul(self, B):
        al = B[..., 3:]
        rgb = np.where(al > 1e-4, B[..., :3] / np.maximum(al, 1e-4), 0)
        arr = np.concatenate([np.clip(rgb, 0, 1), np.clip(al, 0, 1)], -1)
        return Image.fromarray((arr * 255 + 0.5).astype(np.uint8), 'RGBA')


def mm_ok(bw, bh): return min(bw, bh) > 2.5
