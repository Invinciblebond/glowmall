"""Generates all Glow Mall art (stylized style) into ../assets as packed atlases + JSON."""
import json, os, sys
from multiprocessing import Pool
from PIL import Image
from engine import STYLES, Canvas, U
import layered as L
from stores_girl import STORES
from props_girl import PETS, DECOR, THEMES, floor_tile, wall_tile, rail_tile, ICONS

ST = STYLES[2]
OUT = os.path.join(os.path.dirname(__file__), '..', 'assets', 'art')
DEFAULT = dict(skin=L.SKINS[1], hair='long', top='tee', bottom='jeans', shoes='sneakers', acc='none')


def pack(items, maxw=2048, pad=2):
    """items: list of (key, PIL image). shelf packing sorted by height."""
    items = sorted(items, key=lambda kv: -kv[1].height)
    x = y = shelf = 0; rects = {}
    for k, im in items:
        if x + im.width + pad > maxw: x = 0; y += shelf + pad; shelf = 0
        rects[k] = (x, y, im.width, im.height); x += im.width + pad; shelf = max(shelf, im.height)
    H = y + shelf
    sheet = Image.new('RGBA', (maxw, H), (0, 0, 0, 0))
    for k, im in items:
        r = rects[k]; sheet.paste(im, (r[0], r[1]))
    return sheet, rects


def render_part(job):
    frame, part, variant = job
    view, pose, f, t, H = L.FRAMES[frame]
    cat = L.PART_CAT[part]
    O = dict(DEFAULT)
    if cat == 'skin': O['skin'] = L.SKINS[variant]
    elif cat: O[cat] = variant
    c = Canvas(ST, 32, 48, seed=3); c.only = {part}
    if view == 'front': L.draw_front(c, ST, O, pose, f, t, H)
    else: L.draw_side(c, ST, O, f, pose == 'run', H)
    im = c.image(); bb = im.getbbox()
    if not bb: return None
    return (f'{frame}/{part}/{variant}', im.crop(bb), bb[:2])


def char_jobs():
    jobs = []
    for frame, (view, *_r) in L.FRAMES.items():
        order = L.FRONT_ORDER if view == 'front' else L.SIDE_ORDER
        for part in order:
            cat = L.PART_CAT[part]
            if cat is None: vs = ['x']
            elif cat == 'skin': vs = list(range(len(L.SKINS)))
            else: vs = [v for v in L.CATS[cat] if v != 'none']
            jobs += [(frame, part, v) for v in vs]
    return jobs


def r_store(i):
    c = Canvas(ST, 96, 80, seed=i); STORES[i][1](c); return STORES[i][0], c.image()

def r_misc(job):
    kind, name = job
    if kind == 'pet':
        out = []
        for fr in ('walk0', 'walk1', 'sit'):
            c = Canvas(ST, 24, 20); PETS[name](c, fr); out.append((f'pet/{name}/{fr}', c.image()))
        return out
    if kind == 'decor':
        (w, h), fn = DECOR[name]; c = Canvas(ST, w, h); fn(c); return [(f'decor/{name}', c.image())]
    if kind == 'floor':
        c = Canvas(ST, 16, 16); floor_tile(name)(c); return [(f'floor/{name}', c.image())]
    if kind == 'wall':
        c = Canvas(ST, 32, 32); wall_tile(name)(c); return [(f'wall/{name}', c.image())]
    if kind == 'rail':
        c = Canvas(ST, 32, 12); rail_tile(name)(c); return [(f'rail/{name}', c.image())]
    if kind == 'icon':
        c = Canvas(ST, 16, 16); ICONS[name](c); return [(f'icon/{name}', c.image())]


def main():
    os.makedirs(OUT, exist_ok=True)
    manifest = {'unit_px': U}
    with Pool(8) as p:
        # stores
        stores = p.map(r_store, range(len(STORES)))
        sheet, rects = pack(stores, maxw=1460)
        sheet.save(os.path.join(OUT, 'stores.png'), optimize=True); manifest['stores'] = rects
        print('stores', sheet.size, flush=True)
        # misc
        jobs = [('pet', n) for n in PETS] + [('decor', n) for n in DECOR] + [(k, t) for t in THEMES for k in ('floor', 'wall', 'rail')] + [('icon', n) for n in ICONS]
        misc = [x for r in p.map(r_misc, jobs) for x in r]
        sheet, rects = pack(misc, maxw=1024)
        sheet.save(os.path.join(OUT, 'misc.png'), optimize=True); manifest['misc'] = rects
        print('misc', sheet.size, flush=True)
        # characters
        res = [r for r in p.map(render_part, char_jobs(), chunksize=8) if r]
        offsets = {k: off for k, im, off in res}
        sheet, rects = pack([(k, im) for k, im, off in res], maxw=2048)
        sheet.save(os.path.join(OUT, 'chars.png'), optimize=True)
        manifest['chars'] = {k: list(rects[k]) + list(offsets[k]) for k in rects}
        print('chars', sheet.size, len(res), flush=True)
    manifest['char_meta'] = dict(frames={k: v[0] for k, v in L.FRAMES.items()}, front_order=L.FRONT_ORDER, side_order=L.SIDE_ORDER,
                                 part_cat=L.PART_CAT, skins=L.SKINS, cats=L.CATS, tinted=sorted(L.TINTED), frame_size=[32 * U, 48 * U])
    manifest['themes'] = THEMES
    json.dump(manifest, open(os.path.join(OUT, 'atlas.json'), 'w'))

if __name__ == '__main__':
    main()
