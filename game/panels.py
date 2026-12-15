"""All panel screens, modals, photo mode and workout overlay."""
import math, time
import pygame
from . import sim as G, data as D
from . import platform_io as IO
from .ui import C, money, mixc, PANEL, MODAL
from .world import lot_x
from .target import TARGET
from .assets import UNIT_PX
AR = UNIT_PX / 3  # art detail vs the original 3 px-per-unit sizes used in this file


# ================================================================== frame
def draw_panel(app, rect):
    ui = app.ui; s = ui.s
    r = pygame.Rect(rect)
    rad = 26
    ui.shadow(r, rad, 16, 60, covered=s(rad))   # the panel layer (opaque but for its rounded corners) covers r
    period = {'style': 0.08, 'store': 0.6, 'studio': 1.0}.get(app.panel, 1.0)
    key = ('panel', app.panel, app.sel_lot, app.tabs.get('store'), app.tabs.get('fin'), app.style_cat, app.decor_slot, app.modal is None)
    corners = (1, 1, 0, 0) if app.sheet_mode else (1, 0, 1, 0)
    ui.cached(key, r, lambda: _panel_body(app, r, rad), period, ui.s(rad), corners)


def _panel_body(app, r, rad):
    ui = app.ui; s = ui.s
    ui.region(r)
    if app.sheet_mode:
        pygame.draw.rect(app.screen, C['white'], r, border_top_left_radius=s(rad), border_top_right_radius=s(rad))
        pygame.draw.rect(app.screen, C['line'], (r.centerx - s(22), r.y + s(8), s(44), s(5)), border_radius=s(3))
    else:
        pygame.draw.rect(app.screen, C['white'], r, border_top_left_radius=s(rad), border_bottom_left_radius=s(rad))
    fn = PANELS.get(app.panel)
    if not fn: return
    title, sub, icon = TITLES(app)
    hy = r.y + s(18 if app.sheet_mode else 14)
    band = pygame.Rect(r.x, r.y, r.w, hy - r.y + s(48))
    pygame.draw.line(app.screen, C['line'], (r.x + s(16), band.bottom), (r.right - s(16), band.bottom), max(1, s(1)))
    ui.icon(icon, r.x + s(34), hy + s(20), 34)
    ui.text(title, r.x + s(60), hy + s(12), 18, C['text'], 'bold', 'midleft', maxw=r.w - s(130))
    if sub: ui.text(sub, r.x + s(60), hy + s(34), 11, C['muted'], 'medium', 'midleft', maxw=r.w - s(130))
    if ui.icon_button((r.right - s(34), hy + s(20)), 'close', 40, 'secondary'):
        app.panel = None; app.decor_slot = None; app.update_view(); app.audio.sfx('click', 0.5)
        return
    body = pygame.Rect(r.x + s(16), hy + s(54), r.w - s(32), r.bottom - hy - s(58))
    sid = ('panel', app.panel)
    y0 = ui.scroll_begin(sid, body)
    h = fn(app, body.x, y0, body.w)
    ui.scroll_end(sid, h + s(24))


def TITLES(app):
    S = app.S; ck = S['active_city']; cd = G.city_def(ck)
    p = app.panel
    if p == 'store':
        lot = S['cities'][ck]['lots'][app.sel_lot]; st = lot['store']
        fl = '2nd floor' if lot['floor'] else 'Ground floor'
        if st: return D.STORE_TYPES[st['type']]['name'], f"{cd['name']} · {fl} · Level {st['level']}", 'bag'
        return 'Open a new store', f"{cd['name']} · {fl} · Rent {money(G.lot_rent(S, ck, lot), False)}/day", 'build'
    return {
        'build': (S['mall_name'], f"{cd['name']} mall overview", 'home'), 'finance': ('Money & Finance', 'Reports, loans, savings and budgets', 'chart'),
        'cities': ('Cities', 'Expand your empire', 'pin'), 'trends': ('Trends & Events', f"{G.season(S)}, day {G.season_day(S)} of 28", 'trend'),
        'studio': ('Glow Studio', 'Work out to boost energy and confidence', 'dumbbell'), 'style': ('Style Studio', 'Dress up, hair, pets', 'hanger'),
        'decor': ('Decor & Themes', f"{cd['name']} mall look", 'palette'), 'goals': ('Goals', 'Daily goals and achievements', 'goals'),
        'settings': ('Settings', 'Sound, saves and device', 'gear'),
    }.get(p, ('', '', 'sparkle'))


def section(ui, x, y, w, text):
    ui.text(text, x, y, 13, C['muted'], 'bold')
    return y + ui.s(26)


def stat_box(ui, r, label, value, color=None, icon=None):
    ui.rect(r, C['panel2'], 14)
    if icon: ui.icon(icon, r.x + ui.s(16), r.y + ui.s(18), 18)
    ui.text(label, r.x + ui.s(30 if icon else 10), r.y + ui.s(18), 10.5, C['muted'], 'medium', 'midleft', maxw=r.w - ui.s(34))
    ui.text(value, r.x + ui.s(10), r.bottom - ui.s(10), 16, color or C['text'], 'bold', 'bottomleft', maxw=r.w - ui.s(14))


def grid_boxes(ui, x, y, w, items, cols=2, h=62):
    s = ui.s; gap = s(8); cw = (w - gap * (cols - 1)) / cols
    for i, it in enumerate(items):
        r = pygame.Rect(int(x + (i % cols) * (cw + gap)), y + (i // cols) * (s(h) + gap), int(cw), s(h))
        stat_box(ui, r, *it)
    rows = (len(items) + cols - 1) // cols
    return y + rows * (s(h) + gap)


# ================================================================== mall overview
def p_build(app, x, y, w):
    ui = app.ui; s = ui.s; S = app.S; ck = S['active_city']; C_ = S['cities'][ck]; n = G.city_def(ck)['lots']
    td = S['today']
    stores = [st for _, _, st in G.all_stores(S, ck)]
    y = grid_boxes(ui, x, y, w, [('Stores here', f"{len(stores)} / {n * 2}", None, 'bag'), ('Sales today', money(td['revenue']), C['green'], 'coin'),
                                ('Shoppers today', f"{td['customers']:,}", None, 'staff'), ('Mall charm', f"{G.mall_attract(S, ck):.2f}x", C['pink_d'], 'sparkle')])
    y += s(6)
    if not C_['upper']:
        cost = D.UPPER_FLOOR_COST * G.city_def(ck)['rent']
        if ui.button((x, y, w, s(50)), f"Open 2nd floor  {money(cost, False)}", 'secondary', icon='upgrade', enabled=S['cash'] >= cost):
            app.confirm(f"Open the 2nd floor for {money(cost, False)}?", lambda: app.result(G.open_upper(S, ck), 'build', 'build'), 'Open it!')
        y += s(62)
    y = section(ui, x, y, w, 'YOUR LOTS')
    for i, lot in enumerate(C_['lots']):
        if lot['floor'] == 1 and not C_['upper']: continue
        st = lot['store']
        r = pygame.Rect(x, y, w, s(62)); ui.region(r)
        ui.rect(r, C['panel2'] if not ui.hovered(r) else C['pink2'], 16)
        lab = f"{'2F' if lot['floor'] else '1F'} · Lot {i % n + 1}"
        if st:
            T = D.STORE_TYPES[st['type']]
            pygame.draw.circle(app.screen, T['color'], (r.x + s(22), r.centery), s(10))
            ui.text(T['name'], r.x + s(42), r.y + s(10), 14, C['text'], 'bold', maxw=w - s(170))
            building = S['minute'] < st['opened']
            sub = 'Under construction' if building else f"{lab} · {st['today']['cust']} shoppers today"
            ui.text(sub, r.x + s(42), r.y + s(33), 11, C['muted'], 'medium', maxw=w - s(170))
            if not building:
                ui.stars(r.right - s(84), r.y + s(12), st['rating'], 14)
                ui.text(money(st['today']['rev']), r.right - s(12), r.y + s(44), 13, C['green'], 'bold', 'midright')
                warn = [] + (['No staff!'] if not st['staff'] else []) + (['Sold out'] if any(p['stock'] == 0 for p in st['prods']) else [])
                if warn: ui.chip(r.right - s(70), r.y + s(44), warn[0], C['red'], size=9.5, anchor='midright')
        else:
            ui.icon('plus', r.x + s(22), r.centery, 20)
            pygame.draw.circle(app.screen, C['pink'], (r.x + s(22), r.centery), s(12), max(2, s(2)))
            ui.text('Empty lot · Build a store', r.x + s(42), r.y + s(12), 14, C['pink_d'], 'bold')
            ui.text(f"{lab} · rent starts when you build", r.x + s(42), r.y + s(35), 11, C['muted'], 'medium')
        if ui.clicked(r): app.select_lot(i)
        y += s(70)
    return y


# simpler height handling: each panel returns absolute bottom; draw_panel converts
def _wrap(fn):
    def inner(app, x, y, w):
        app._scroll_origin = y
        bottom = fn(app, x, y, w)
        return bottom - y
    return inner


# ================================================================== store / build menu
def p_store(app, x, y, w):
    S = app.S; ck = S['active_city']; lot = S['cities'][ck]['lots'][app.sel_lot]
    if lot['store'] is None: return build_menu(app, x, y, w)
    return store_view(app, x, y, w, lot['store'])


def build_menu(app, x, y, w):
    ui = app.ui; s = ui.s; S = app.S; ck = S['active_city']; cd = G.city_def(ck)
    owned = {}
    for _, _, st in G.all_stores(S, ck): owned[st['type']] = owned.get(st['type'], 0) + 1
    def score(k):
        return (k in S['trends']['current']) * 2 + (cd['tastes'].get(k, 1) > 1.1) + (D.SEASON_DEMAND[G.season(S)].get(k, 1) > 1)
    keys = sorted(D.STORE_TYPES, key=lambda k: (-score(k), D.STORE_TYPES[k]['build']))
    ui.wrap('Pick a store for this lot. Badges show what shoppers here are craving right now.', x, y, w, 12, C['muted'])
    y += s(40)
    for k in keys:
        T = D.STORE_TYPES[k]; cost = G.build_cost(S, ck, k)
        r = pygame.Rect(x, y, w, s(122)); ui.region(r)
        ui.rect(r, C['panel2'], 18)
        thumb = app.assets.scaled('store', k, s(96) / 288 / AR)
        app.screen.blit(thumb, (r.x + s(8), r.y + s(10)))
        tx = r.x + s(112)
        ui.text(T['name'], tx, r.y + s(10), 14.5, C['text'], 'bold', maxw=r.right - tx - s(8))
        ui.text(D.CATEGORIES[T['cat']], tx, r.y + s(32), 10.5, C['muted'], 'medium')
        bx = tx
        badges = []
        if S.get('tutorial', 0) < 6 and k == 'boba': badges.append(('Start here', C['pink'], 'star'))
        if k in S['trends']['current']: badges.append(('Trending', C['red'], 'trend'))
        if cd['tastes'].get(k, 1) > 1.1: badges.append((f"Loved here", C['lav'], 'heart'))
        if D.SEASON_DEMAND[G.season(S)].get(k, 1) > 1: badges.append((G.season(S), C['mint'], 'flower'))
        if owned.get(k): badges.append((f"Own {owned[k]}", C['muted'], None))
        for lab, col, ic in badges[:3]:
            cr = ui.chip(bx, r.y + s(50), lab, col, size=9, icon=ic); bx = cr.right + s(4)
        ui.wrap(T['desc'], tx, r.y + s(74), r.right - tx - s(8), 10.5, C['muted'])
        br = pygame.Rect(r.x + s(8), r.bottom - s(36), s(96), s(30))
        if ui.button(br, money(cost), 'primary', enabled=S['cash'] >= cost, size=12, radius=12):
            if app.result(G.build_store(S, ck, app.sel_lot, k), 'build', 'build'):
                app.world.burst(lot_x(app.sel_lot, cd['lots']) + 48, 100 if app.sel_lot >= cd['lots'] else 216, (255, 150, 200), 30)
        y += s(130)
    return y


def store_view(app, x, y, w, st):
    ui = app.ui; s = ui.s; S = app.S; ck = S['active_city']; T = D.STORE_TYPES[st['type']]; li = app.sel_lot
    building = S['minute'] < st['opened']
    # summary
    r = pygame.Rect(x, y, w, s(80)); ui.rect(r, mixc(T['color'], (255, 255, 255), 0.85), 18)
    ui.stars(r.x + s(12), r.y + s(12), st['rating'], 18)
    ui.text(f"{st['rating']:.1f}", r.x + s(108), r.y + s(20), 15, C['text'], 'bold', 'midleft')
    chips = []
    if building: chips.append(('Opening soon', C['gold']))
    if st['type'] in S['trends']['current']: chips.append(('Trending', C['red']))
    if st['sale_until'] > S['minute']: chips.append(('Sale live', C['pink']))
    if st['hype'] > 0.25: chips.append(('Viral!', C['lav']))
    cx = r.right - s(10)
    for lab, col in chips[:2]:
        cr = ui.chip(cx, r.y + s(20), lab, col, size=9.5, anchor='midright'); cx = cr.left - s(4)
    t = st['today']
    ui.text(f"Today  {money(t['rev'])} sales · {t['cust']} shoppers · {t['lost']} walked out", r.x + s(12), r.y + s(48), 11.5, C['text'], 'medium', 'midleft', maxw=r.w - s(20))
    cap = G.store_capacity(st)
    ui.text(f"Team can serve about {cap:.0f} shoppers per hour", r.x + s(12), r.y + s(66), 10, C['muted'], 'medium', 'midleft')
    y += s(90)
    tab = app.tabs.get('store', 0)
    tab = ui.tabs((x, y, w, s(42)), ['Overview', 'Stock', 'Team', 'Grow'], tab, 12)
    if tab != app.tabs.get('store', 0): app.tabs['store'] = tab; app.audio.sfx('click', 0.4)
    y += s(52)
    if tab == 0:
        hist = st['hist'][-14:]
        if len(hist) >= 2:
            ui.line_chart((x, y, w, s(140)), [[h[1] for h in hist], [h[2] for h in hist]], [C['pink'], C['lav']], (f"Day {hist[0][0] + 1}", f"Day {hist[-1][0] + 1}"))
            ui.chip(x + s(50), y + s(6), 'Sales', C['pink'], size=9); ui.chip(x + s(104), y + s(6), 'Profit', C['lav'], size=9)
            y += s(150)
        else:
            ui.wrap('Charts appear after this store finishes a couple of days of business.', x, y, w, 12, C['muted']); y += s(40)
        sold = sum(p['sold_today'] for p in st['prods'])
        y = grid_boxes(ui, x, y, w, [('Items sold', str(sold), None, 'bag'), ('Daily costs', money(sum(s_['wage'] for s_ in st['staff']) + G.lot_rent(S, ck, S['cities'][ck]['lots'][li]) + T['upkeep'] + st['marketing']), C['red'], 'coin'),
                                     ('Demand', f"{G.store_demand(S, ck, st):.2f}x", C['pink_d'], 'trend'), ('Book value', money(st['book']), None, 'bank')])
        y = section(ui, x, y + s(6), w, 'LATEST REVIEWS')
        if not st['reviews']: ui.text('No reviews yet. Shoppers review after visiting.', x, y, 12, C['muted']); y += s(28)
        for stars, txt in st['reviews'][:6]:
            rr = pygame.Rect(x, y, w, s(48)); ui.rect(rr, C['panel2'], 14)
            ui.stars(rr.x + s(10), rr.y + s(8), stars, 12)
            ui.text(f'"{txt}"', rr.x + s(10), rr.y + s(26), 11.5, C['text'], 'medium', maxw=rr.w - s(20))
            y += s(54)
    elif tab == 1:
        ui.wrap('Set each price and keep shelves full. Auto-restock refills when stock runs low.', x, y, w - s(14), 11.5, C['muted'])
        y += s(44)
        for pi, p in enumerate(st['prods']):
            r = ui.tile((x, y, w, s(178)))
            pad = s(14); ix = r.x + pad; iw = r.w - pad * 2; cy = r.y + pad
            uc = G.unit_cost(S, st, p)
            rel = p['price'] / p['base']
            lab, col = ('Bargain', C['green']) if rel < 0.9 else (('Fair price', C['blue']) if rel <= 1.15 else (('Pricey', C['gold']) if rel <= 1.4 else ('Too pricey', C['red'])))
            chip = ui.chip(r.right - pad, cy + s(10), lab, col, size=9.5, anchor='midright')
            ui.text(p['name'], ix, cy + s(10), 14.5, C['text'], 'bold', 'midleft', maxw=chip.left - ix - s(8))
            margin = (p['price'] - uc) / max(0.01, p['price'])
            ui.text(f"Costs you {('$%.2f' % uc) if uc < 10 else money(uc, False)} · {margin * 100:.0f}% profit each", ix, cy + s(34), 11, C['muted'], 'medium', 'midleft', maxw=iw)
            cy += s(52)
            ui.text('Price', ix, cy + s(20), 12, C['text'], 'bold', 'midleft')
            sw_ = min(s(190), iw - s(70))
            d = ui.stepper((r.right - pad - sw_, cy, sw_, s(40)), f"${p['price']:.2f}" if p['price'] < 20 else f"${p['price']:.0f}",
                           p['price'] > p['base'] * 0.5, p['price'] < p['base'] * 2.0, 14)
            if d: p['price'] = round(max(p['base'] * 0.5, min(p['base'] * 2.0, p['price'] * (1 + 0.05 * d))), 2); app.audio.sfx('click', 0.4)
            cy += s(54)
            cap = G.stock_cap(st)
            ui.text(f"Stock {p['stock']} / {cap}", ix, cy, 11.5, C['text'], 'bold', 'midleft')
            ui.progress((ix + s(104), cy - s(5), iw - s(104), s(10)), p['stock'] / cap, C['mint'] if p['stock'] > cap * 0.3 else C['red'])
            cy += s(18)
            need = cap - p['stock']
            bw_ = iw - s(108)
            if ui.button((ix, cy, bw_, s(36)), f"Restock  {money(need * uc, False)}" if need else 'Shelves full', 'secondary', size=12, enabled=need > 0, radius=12, icon='box' if need else None):
                app.result(G.restock(S, ck, li, pi), 'box', 'register')
            ui.text('Auto', r.right - pad - s(62), cy + s(18), 11.5, C['muted'], 'medium', 'midright')
            p['auto'] = ui.toggle((r.right - pad - s(56), cy + s(4), s(56), s(28)), p['auto'])
            y += s(192)
        y = section(ui, x, y + s(4), w, 'SUPPLIER')
        for i, (name, mult, q) in enumerate(D.SUPPLIERS):
            r = pygame.Rect(x, y, w, s(60)); act = st['supplier'] == i; ui.region(r)
            ui.tile(r, C['pink2'] if act else None, 16)
            ui.text(name, r.x + s(14), r.y + s(18), 13, C['text'], 'bold', 'midleft')
            ui.text(f"Price x{mult:.2f} · Quality {['Basic', 'Good', 'Luxe'][i]}", r.x + s(14), r.y + s(41), 10.5, C['muted'], 'medium', 'midleft')
            if act: ui.chip(r.right - s(12), r.centery, 'Active', C['pink'], size=9.5, anchor='midright')
            if ui.clicked(r) and not act: st['supplier'] = i; app.toast(f"Switched to {name}", 'box', 'pop')
            y += s(68)
        disc = st['discount_until'] > S['minute']
        if ui.button((x, y, w, s(46)), 'Discount active!' if disc else 'Negotiate 15% off stock (15 energy)', 'gold', icon='confidence', enabled=not disc and S['energy'] >= 15, size=12.5):
            app.result(G.negotiate(S, ck, li), 'confidence', 'sparkle')
        y += s(56)
    elif tab == 2:
        slots = 1 + st['level']
        y = section(ui, x, y, w, f"TEAM  {len(st['staff'])}/{slots}")
        if not st['staff']:
            ui.wrap('Nobody is working here! Shoppers will walk out. Hire someone below.', x, y, w, 12, C['red']); y += s(40)
        for si, sf in enumerate(st['staff']):
            r = pygame.Rect(x, y, w, s(98)); ui.rect(r, C['panel2'], 18)
            draw_face(app, r.x + s(30), r.y + s(34), sf['look'])
            ui.text(sf['name'], r.x + s(60), r.y + s(10), 14, C['text'], 'bold', maxw=w - s(160))
            ui.text(f"Skill {sf['skill']}/5 · {money(sf['wage'], False)}/day", r.x + s(60), r.y + s(31), 11, C['muted'], 'medium')
            ui.chip(r.right - s(10), r.y + s(18), sf['trait'], C['lav'], size=9.5, anchor='midright')
            ui.text('Mood', r.x + s(60), r.y + s(54), 10.5, C['muted'], 'medium', 'midleft')
            ui.progress((r.x + s(98), r.y + s(49), w - s(214), s(10)), sf['morale'] / 100, C['mint'] if sf['morale'] > 50 else C['gold'])
            if ui.button((r.right - s(198), r.bottom - s(36), s(100), s(28)), f"Train {money(150 * sf['skill'], False)}" if sf['skill'] < 5 else 'Max', 'secondary', size=10.5, enabled=sf['skill'] < 5, radius=10):
                app.result(G.train(S, ck, li, si), 'upgrade', 'levelup')
            if ui.button((r.right - s(92), r.bottom - s(36), s(82), s(28)), 'Let go', 'ghost', size=10.5, radius=10):
                app.confirm(f"Let {sf['name']} go? You pay 2 days severance and the team gets a little sad.", lambda si=si: app.result(G.fire(S, ck, li, si), 'staff', 'pop'))
            y += s(106)
        if st['staff'] and ui.button((x, y, w, s(44)), 'Team pep talk (10 energy)', 'gold', icon='heart', size=12.5, enabled=S['energy'] >= 10):
            app.result(G.pep_talk(S, ck, li), 'heart', 'sparkle')
        y += s(56)
        y = section(ui, x, y, w, 'APPLICANTS TODAY')
        for ci, cd_ in enumerate(S['candidates']):
            r = pygame.Rect(x, y, w, s(70)); ui.rect(r, C['panel2'], 16)
            draw_face(app, r.x + s(28), r.y + s(30), cd_['look'], 0.85)
            ui.text(cd_['name'], r.x + s(56), r.y + s(10), 13.5, C['text'], 'bold', maxw=w - s(170))
            ui.text(f"Skill {cd_['skill']} · {cd_['trait']} · {money(cd_['wage'], False)}/day", r.x + s(56), r.y + s(33), 10.5, C['muted'], 'medium', maxw=w - s(170))
            if ui.button((r.right - s(92), r.centery - s(16), s(82), s(32)), 'Hire', 'primary', size=12, enabled=len(st['staff']) < slots, radius=12):
                app.result(G.hire(S, ck, li, ci), 'staff', 'door')
            y += s(78)
        ui.wrap('Upgrade the store for more staff room. Skill and mood decide how many shoppers they can serve.', x, y, w, 11, C['muted']); y += s(44)
    else:
        y = section(ui, x, y, w, 'MARKETING (PER DAY)')
        d = ui.stepper((x, y, w, s(44)), f"{money(st['marketing'], False)} / day", st['marketing'] > 0, st['marketing'] < 600)
        if d: st['marketing'] = max(0, min(600, st['marketing'] + 25 * d)); app.audio.sfx('click', 0.4)
        y += s(52)
        ui.wrap('Ads and social posts bring more shoppers. Returns get smaller as you spend more.', x, y, w, 11, C['muted']); y += s(40)
        sale = st['sale_until'] > S['minute']
        if ui.button((x, y, w, s(50)), 'Sale is live!' if sale else 'Run a 24h sale (10 energy)', 'primary', icon='megaphone', enabled=not sale and S['energy'] >= 10, sub='20% off prices, +60% foot traffic' if not sale else None, size=13):
            app.result(G.start_sale(S, ck, li), 'megaphone', 'sparkle')
        y += s(62)
        y = section(ui, x, y, w, 'UPGRADE')
        r = pygame.Rect(x, y, w, s(96)); ui.rect(r, C['panel2'], 18)
        if st['level'] < 3:
            cost = G.upgrade_cost(st)
            ui.text(f"Level {st['level']} -> {st['level'] + 1}", r.x + s(12), r.y + s(10), 15, C['text'], 'bold')
            ui.wrap('+25% appeal, +1 staff slot, +15% service, +25 stock per item', r.x + s(12), r.y + s(34), w - s(24), 11, C['muted'])
            if ui.button((r.x + s(12), r.bottom - s(38), w - s(24), s(30)), f"Upgrade {money(cost, False)}", 'success', size=12, enabled=S['cash'] >= cost, radius=12):
                app.result(G.upgrade(S, ck, li), 'upgrade', 'levelup')
        else:
            ui.text('Max level reached!', r.x + s(12), r.y + s(14), 15, C['text'], 'bold')
            ui.text('This store is a flagship.', r.x + s(12), r.y + s(40), 11.5, C['muted'], 'medium')
        y += s(108)
        refund = st['book'] * 0.45
        if ui.button((x, y, w, s(42)), f"Sell store (~{money(refund)})", 'ghost', size=12):
            app.confirm(f"Sell this {T['name']}? You get back about {money(refund, False)} plus some stock value.", lambda: app.result(G.sell_store(S, ck, li), 'coin', 'register'), 'Sell')
        y += s(52)
    return y


def draw_face(app, cx, cy, look, scale=1.0):
    from .assets import random_outfit
    import random
    O = random_outfit(random.Random(look), D.PALETTE)
    img = app.assets.char_frame(O, 'idle0', 0.62 * scale * app.ui.scale / AR)
    head = img.subsurface((0, 0, img.get_width(), int(img.get_height() * 0.42)))
    pygame.draw.circle(app.screen, (255, 255, 255), (int(cx), int(cy)), app.ui.s(24 * scale))
    app.screen.blit(head, head.get_rect(center=(int(cx), int(cy) + app.ui.s(3))))


# ================================================================== finance
def p_finance(app, x, y, w):
    ui = app.ui; s = ui.s; S = app.S
    tab = app.tabs.get('fin', 0)
    nt = ui.tabs((x, y, w, s(40)), ['Overview', 'Reports', 'Balance', 'Loans', 'Savings', 'Budget'], tab, 10.5)
    if nt != tab: app.tabs['fin'] = nt; app.audio.sfx('click', 0.4)
    tab = nt; y += s(52)
    td = S['today']
    if tab == 0:
        costs = td['cogs'] + td['wages'] + td['rent'] + td['utilities'] + td['upkeep'] + td['marketing'] + td['interest'] + td['tax'] + td['other']
        y = grid_boxes(ui, x, y, w, [('Cash', money(S['cash']), C['text'], 'coin'), ('Net worth', money(G.net_worth(S)), C['pink_d'], 'sparkle'),
                                    ('Savings', money(S['savings']), None, 'bank'), ('Debt', money(G.debt(S)), C['red'] if S['loans'] else None, 'lock'),
                                    ('Sales today', money(td['revenue']), C['green'], 'trend'), ('Costs today', money(costs), C['red'], 'box'),
                                    ('Taxes due (weekly)', money(S['tax_payable']), C['gold'], 'calendar'), ('Credit score', str(S['credit']), credit_col(S['credit']), 'star')])
        y = section(ui, x, y + s(8), w, 'CREDIT SCORE')
        ui.progress((x, y, w, s(14)), (S['credit'] - 300) / 550, credit_col(S['credit']))
        y += s(22)
        ui.wrap('Pay loans on time to raise your score. Better credit = bigger loans with lower interest. Taxes are paid every 7 days.', x, y, w, 11, C['muted'])
        y += s(48)
        hist = S['history'][-28:]
        if len(hist) >= 2:
            y = section(ui, x, y, w, 'NET WORTH (28 DAYS)')
            ui.line_chart((x, y, w, s(130)), [[h['nw'] for h in hist]], [C['pink']], (f"Day {hist[0]['day'] + 1}", f"Day {hist[-1]['day'] + 1}"))
            y += s(142)
    elif tab == 1:
        hist = S['history'][-28:]
        if not hist:
            ui.wrap('Your first daily report arrives when the mall closes at 10pm.', x, y, w, 12, C['muted']); return y + s(40)
        y = section(ui, x, y, w, 'SALES VS PROFIT')
        ui.line_chart((x, y, w, s(150)), [[h['revenue'] for h in hist], [h['profit'] for h in hist]], [C['pink'], C['lav']], (f"Day {hist[0]['day'] + 1}", f"Day {hist[-1]['day'] + 1}"))
        ui.chip(x + s(50), y + s(6), 'Sales', C['pink'], size=9); ui.chip(x + s(104), y + s(6), 'Profit', C['lav'], size=9)
        y += s(162)
        wk = hist[-7:]
        y = section(ui, x, y, w, f'LAST {len(wk)} DAYS: PROFIT & LOSS')
        tot = {k: sum(h[k] for h in wk) for k in ('revenue', 'cogs', 'wages', 'rent', 'utilities', 'marketing', 'interest', 'tax', 'other', 'profit')}
        rows = [('Sales', tot['revenue'], C['green']), ('Cost of goods', -tot['cogs'], C['red']), ('Wages', -tot['wages'], C['red']), ('Rent', -tot['rent'], C['red']),
                ('Utilities & upkeep', -tot['utilities'], C['red']), ('Marketing', -tot['marketing'], C['red']), ('Interest', -tot['interest'], C['red']),
                ('Sales tax', -tot['tax'], C['red']), ('Other', -tot['other'], C['red'])]
        for lab, v, col in rows:
            ui.text(lab, x + s(4), y, 12, C['text'], 'medium'); ui.text(money(v, False), x + w - s(4), y, 12, col if v else C['muted'], 'bold', 'topright')
            y += s(24)
        pygame.draw.line(app.screen, C['line'], (x, y), (x + w, y), 2); y += s(8)
        ui.text('Net profit', x + s(4), y, 14, C['text'], 'bold'); ui.text(money(tot['profit'], False), x + w - s(4), y, 14, C['green'] if tot['profit'] >= 0 else C['red'], 'bold', 'topright')
        y += s(34)
        margin = tot['profit'] / max(1, tot['revenue'])
        ui.wrap(f"Profit margin {margin * 100:.1f}%. Capital spent on building/upgrades this week: {money(sum(h['capex'] for h in wk), False)} (not counted as a cost, it becomes an asset).", x, y, w, 11, C['muted'])
        y += s(58)
        y = section(ui, x, y, w, 'BEST STORES (7 DAYS)')
        ranks = []
        for ck, lot, st in G.all_stores(S):
            ranks.append((sum(h[2] for h in st['hist'][-7:]), st, ck))
        ranks.sort(key=lambda t: -t[0])
        ui.bars((x, y, w, s(26) * min(6, len(ranks))), [(f"{D.STORE_TYPES[st['type']]['name']}", v) for v, st, ck in ranks[:6]], C['pink'])
        y += s(26) * min(6, len(ranks)) + s(10)
    elif tab == 2:
        assets, liab, equity = G.balance_sheet(S)
        y = section(ui, x, y, w, 'ASSETS')
        for k, v in assets.items():
            ui.text(k, x + s(4), y, 12.5, C['text'], 'medium'); ui.text(money(v, False), x + w - s(4), y, 12.5, C['text'], 'bold', 'topright'); y += s(26)
        ui.text('Total assets', x + s(4), y, 13, C['text'], 'bold'); ui.text(money(sum(assets.values()), False), x + w - s(4), y, 13, C['green'], 'bold', 'topright'); y += s(40)
        y = section(ui, x, y, w, 'LIABILITIES')
        for k, v in liab.items():
            ui.text(k, x + s(4), y, 12.5, C['text'], 'medium'); ui.text(money(v, False), x + w - s(4), y, 12.5, C['red'], 'bold', 'topright'); y += s(26)
        y += s(10); pygame.draw.line(app.screen, C['line'], (x, y), (x + w, y), 2); y += s(10)
        ui.text("Owner's equity (net worth)", x + s(4), y, 14, C['text'], 'bold'); ui.text(money(equity, False), x + w - s(4), y, 14, C['pink_d'], 'bold', 'topright'); y += s(40)
        ui.wrap('Stores and malls are valued at 70% of what you invested (they lose value as they age). Inventory is valued at what you paid.', x, y, w, 11, C['muted'])
        y += s(50)
    elif tab == 3:
        y = section(ui, x, y, w, 'ACTIVE LOANS')
        if not S['loans']: ui.text('No loans. Debt free!', x, y, 12.5, C['green'], 'bold'); y += s(30)
        for L in S['loans']:
            r = pygame.Rect(x, y, w, s(86)); ui.rect(r, C['panel2'], 16)
            ui.text(f"Balance {money(L['balance'], False)}", r.x + s(12), r.y + s(10), 14, C['text'], 'bold')
            ui.text(f"{L['apr'] * 100:.1f}% APR · {money(L['payment'], False)}/day · {L['paid']}/{L['term']} paid" + (f" · {L['missed']} missed" if L['missed'] else ''), r.x + s(12), r.y + s(32), 10.5, C['muted'], 'medium', maxw=w - s(24))
            ui.progress((r.x + s(12), r.y + s(54), w - s(150), s(10)), L['paid'] / L['term'], C['lav'])
            if ui.button((r.right - s(124), r.bottom - s(40), s(112), s(30)), 'Pay off', 'success', size=11, enabled=S['cash'] >= L['balance'], radius=12):
                app.result(G.repay_loan(S, L['id']), 'bank', 'register')
            y += s(94)
        y = section(ui, x, y + s(6), w, 'LOAN OFFERS')
        offers = G.loan_offers(S)
        if not offers: ui.wrap('No offers right now. Grow your net worth or credit score.', x, y, w, 12, C['muted']); y += s(30)
        for o in offers:
            r = pygame.Rect(x, y, w, s(78)); ui.rect(r, C['panel2'], 16)
            ui.text(money(o['amount'], False), r.x + s(12), r.y + s(10), 16, C['text'], 'bold')
            ui.text(f"{o['apr'] * 100:.1f}% APR · {o['term']} days · {money(o['payment'], False)}/day", r.x + s(12), r.y + s(36), 11, C['muted'], 'medium', maxw=w - s(140))
            total = o['payment'] * o['term']
            ui.text(f"Total repaid {money(total, False)}", r.x + s(12), r.y + s(54), 10.5, C['muted'], 'medium')
            if ui.button((r.right - s(110), r.centery - s(17), s(98), s(34)), 'Borrow', 'secondary', size=12, radius=12):
                app.confirm(f"Borrow {money(o['amount'], False)}? You'll pay {money(o['payment'], False)} every day for {o['term']} days (total {money(total, False)}).",
                            lambda o=o: app.result(G.take_loan(S, o), 'bank', 'register'), 'Borrow')
            y += s(86)
    elif tab == 4:
        y = grid_boxes(ui, x, y, w, [('Savings balance', money(S['savings'], False), C['pink_d'], 'bank'), ('Interest', '0.04% / day', C['green'], 'trend')])
        ui.wrap('Park spare cash to earn interest. Money in savings is safe from daily costs, but you cannot spend it until you withdraw.', x, y + s(4), w, 11, C['muted'])
        y += s(56)
        y = section(ui, x, y, w, 'DEPOSIT')
        bw = (w - s(16)) / 3
        for i, (lab, amt) in enumerate((('$1k', 1000), ('$10k', 10000), ('Half', S['cash'] / 2))):
            if ui.button((x + i * (bw + s(8)), y, bw, s(42)), lab, 'secondary', size=12.5, enabled=S['cash'] >= min(amt, 1)):
                app.result(G.deposit(S, amt), 'bank', 'coin')
        y += s(56)
        y = section(ui, x, y, w, 'WITHDRAW')
        for i, (lab, amt) in enumerate((('$1k', 1000), ('$10k', 10000), ('All', S['savings']))):
            if ui.button((x + i * (bw + s(8)), y, bw, s(42)), lab, 'ghost', size=12.5, enabled=S['savings'] > 0):
                app.result(G.withdraw(S, amt), 'bank', 'coin')
        y += s(56)
    else:
        ui.wrap('Weekly spending caps. Auto-restock and marketing pause when a cap is hit. 0 = no cap.', x, y, w, 11.5, C['muted']); y += s(44)
        for key, label, step in (('marketing', 'Marketing cap / week', 250), ('restock', 'Restock cap / week', 1000)):
            y = section(ui, x, y, w, label.upper())
            cap = S['budgets'][key]; spent = S['week_spend'][key]
            d = ui.stepper((x, y, w, s(44)), 'No cap' if not cap else money(cap, False), cap > 0, True)
            if d: S['budgets'][key] = max(0, cap + step * d); app.audio.sfx('click', 0.4)
            y += s(52)
            ui.progress((x, y, w, s(12)), spent / cap if cap else 0, C['red'] if cap and spent >= cap else C['mint'])
            ui.text(f"Spent this week: {money(spent, False)}", x, y + s(18), 11, C['muted'], 'medium'); y += s(48)
    return y


def credit_col(c): return C['green'] if c >= 720 else (C['gold'] if c >= 620 else C['red'])


# ================================================================== cities
def p_cities(app, x, y, w):
    ui = app.ui; s = ui.s; S = app.S; nw = G.net_worth(S)
    for c in D.CITIES:
        ck = c['key']; unlocked = ck in S['unlocked']; active = ck == S['active_city']
        r = pygame.Rect(x, y, w, s(150)); ui.region(r)
        ui.rect(r, C['pink2'] if active else C['panel2'], 20)
        ui.text(c['name'], r.x + s(14), r.y + s(12), 17, C['text'], 'bold')
        if active: ui.chip(r.right - s(12), r.y + s(22), 'You are here', C['pink'], size=9.5, anchor='midright')
        ui.wrap(c['blurb'], r.x + s(14), r.y + s(40), w - s(28), 11, C['muted'])
        favs = ', '.join(D.STORE_TYPES[k]['name'].split(' ')[0] for k in list(c['tastes'])[:3])
        ui.text(f"Rent x{c['rent']} · Tax {c['tax'] * 100:.1f}% · Crowds x{c['traffic']} · Loves {favs}", r.x + s(14), r.y + s(80), 10, C['text'], 'medium', maxw=w - s(28))
        if unlocked:
            n = sum(1 for _ in G.all_stores(S, ck))
            rev = sum(st['hist'][-1][1] for _, _, st in G.all_stores(S, ck) if st['hist'])
            ui.text(f"{n} stores · yesterday {money(rev)}", r.x + s(14), r.y + s(104), 11, C['green'], 'bold')
            if not active and ui.button((r.right - s(120), r.bottom - s(42), s(108), s(32)), 'Visit', 'primary', size=12, radius=12):
                S['active_city'] = ck; app.world.agents.clear(); app.world.bg = None; app.panel = 'build'; app.update_view()
                G.roll_weather(S, app.sim.rnd); app.world.center_on(148); app.toast(f"Welcome to {c['name']}!", 'pin', 'door')
        else:
            ok_nw = nw >= c['unlock_nw']
            ui.text(f"Needs {money(c['unlock_nw'])} net worth · costs {money(c['unlock_cost'])}", r.x + s(14), r.y + s(104), 11, C['red'] if not ok_nw else C['text'], 'bold', maxw=w - s(150))
            ui.progress((r.x + s(14), r.bottom - s(22), w - s(160), s(8)), nw / max(1, c['unlock_nw']), C['lav'])
            if ui.button((r.right - s(120), r.bottom - s(42), s(108), s(32)), 'Unlock', 'secondary', size=12, enabled=ok_nw and S['cash'] >= c['unlock_cost'], radius=12):
                app.confirm(f"Open a mall in {c['name']} for {money(c['unlock_cost'], False)}?", lambda ck=ck: app.result(G.unlock_city(S, ck), 'pin', 'levelup'), 'Unlock')
        y += s(160)
    return y


# ================================================================== trends
def p_trends(app, x, y, w):
    ui = app.ui; s = ui.s; S = app.S
    ev = G.event_now(S)
    if ev:
        r = pygame.Rect(x, y, w, s(64)); ui.rect(r, C['gold2'], 18)
        ui.icon('sparkle', r.x + s(26), r.centery, 28)
        ui.text(ev['name'], r.x + s(50), r.y + s(12), 15, C['text'], 'bold')
        ui.text('Event live now! Big crowds and boosted stores.', r.x + s(50), r.y + s(36), 11, C['muted'], 'medium', maxw=w - s(60))
        y += s(74)
    y = section(ui, x, y, w, 'TRENDING THIS WEEK')
    for k in S['trends']['current']:
        r = pygame.Rect(x, y, w, s(70)); ui.rect(r, C['red2'], 18)
        ui.icon('trend', r.x + s(24), r.y + s(24), 26)
        ui.text(D.TRENDS[k], r.x + s(48), r.y + s(10), 15, C['text'], 'bold')
        own = sum(1 for _, _, st in G.all_stores(S) if st['type'] == k)
        ui.text(f"Boosts {D.STORE_TYPES[k]['name']}" + (f" · you own {own}" if own else ' · you own none yet!'), r.x + s(48), r.y + s(32), 10.5, C['muted'], 'medium', maxw=w - s(60))
        ui.progress((r.x + s(48), r.y + s(52), w - s(64), s(8)), S['trends']['hype'].get(k, 0), C['red'])
        y += s(78)
    y = section(ui, x, y + s(4), w, 'NEXT WEEK')
    if S['trends']['report_until'] >= G.day(S):
        for k in S['trends']['next']:
            ui.chip(x, y, D.TRENDS[k], C['lav'], size=11, icon='trend'); y += s(30)
        ui.text('Build or stock up before the hype hits!', x, y, 11, C['muted'], 'medium'); y += s(30)
    else:
        cost = G.trend_report_cost(S)
        if ui.button((x, y, w, s(48)), f"Buy trend forecast {money(cost, False)}", 'secondary', icon='trend', enabled=S['cash'] >= cost, size=13):
            app.result(G.buy_trend_report(S), 'trend', 'sparkle')
        y += s(60)
    y = section(ui, x, y, w, f"{G.season(S).upper()} FAVORITES")
    bx = x
    for k, m in D.SEASON_DEMAND[G.season(S)].items():
        cr = ui.chip(bx, y, f"{D.STORE_TYPES[k]['name'].split(' ')[0]} +{(m - 1) * 100:.0f}%", C['mint'], size=10)
        bx = cr.right + s(6)
        if bx > x + w - s(100): bx = x; y += s(28)
    y += s(36)
    y = section(ui, x, y, w, 'EVENT CALENDAR')
    for (es, start, length, name, boosts, traffic) in D.EVENTS:
        here = es == G.season(S)
        ui.text(f"{es} {start}-{start + length - 1}", x, y, 11.5, C['pink_d'] if here else C['muted'], 'bold')
        ui.text(name, x + s(110), y, 11.5, C['text'], 'medium', maxw=w - s(110)); y += s(24)
    y = section(ui, x, y + s(10), w, 'MALL NEWS')
    for nitem in S['news'][:14]:
        ui.icon(nitem['icon'] if nitem['icon'] in app.assets.manifest['misc'] or ('icon/' + nitem['icon']) in app.assets.manifest['misc'] else 'sparkle', x + s(12), y + s(12), 18)
        hgt = ui.wrap(nitem['text'], x + s(30), y + s(2), w - s(30), 11.5, C['text'])
        y += max(s(28), hgt + s(10))
    return y


# ================================================================== studio
def p_studio(app, x, y, w):
    ui = app.ui; s = ui.s; S = app.S
    owns = any(st['type'] == 'studio' for _, _, st in G.all_stores(S))
    y = grid_boxes(ui, x, y, w, [('Energy', f"{S['energy']:.0f}/100", C['gold'], 'energy'), ('Confidence', f"{S['confidence']:.0f}/100", C['pink_d'], 'confidence')])
    glow = S['glow_until'] > S['minute']
    ui.wrap(('Glow buff active: faster energy recovery!' if glow else 'Workouts restore energy, build confidence and give a 6h glow buff.') +
            ('' if owns else ' Own a Glow Studio store for free classes.'), x, y + s(2), w, 11.5, C['green'] if glow else C['muted'])
    y += s(52)
    for key, (name, frame, fee, gain) in D.WORKOUTS.items():
        r = pygame.Rect(x, y, w, s(110)); ui.rect(r, C['lav2'], 20)
        img = app.assets.char_frame(S['outfit'], f'{frame}2', 0.62 * ui.scale / AR)
        app.screen.blit(img, img.get_rect(midbottom=(r.x + s(46), r.bottom - s(4))))
        ui.text(name, r.x + s(96), r.y + s(12), 15, C['text'], 'bold')
        ui.text(f"+{gain['energy']} energy · +{gain['confidence']} confidence · 1 hour", r.x + s(96), r.y + s(36), 11, C['muted'], 'medium', maxw=w - s(106))
        if ui.button((r.x + s(96), r.bottom - s(44), s(150), s(34)), 'Free class' if owns else f"Join {money(fee, False)}", 'secondary', size=12, enabled=owns or S['cash'] >= fee, radius=12):
            app.workout = dict(key=key, t=0.0, frame=frame); app.panel = None; app.update_view(); app.audio.sfx('sparkle', 0.6)
        y += s(118)
    return y


def workout_overlay(app):
    ui = app.ui; s = ui.s; scr = app.screen; W, H = scr.get_size(); wk = app.workout
    top, bot = (255, 214, 231), (214, 196, 255)
    bgs = getattr(app, '_workout_bg', None)
    if bgs is None or bgs.get_size() != (W, H):   # full-screen smoothscale once, not every frame of the workout
        grad = pygame.Surface((1, 2)); grad.set_at((0, 0), top); grad.set_at((0, 1), bot)
        bgs = app._workout_bg = pygame.transform.smoothscale(grad, (W, H))
    scr.blit(bgs, (0, 0))
    t = wk['t']; name, frame, fee, gain = D.WORKOUTS[wk['key']]
    for i in range(14):
        a = t * 0.6 + i * 0.9
        app.world.sparkle(scr, W * (0.1 + 0.8 * ((i * 0.37 + t * 0.05) % 1)), H * (0.15 + 0.6 * ((i * 0.61) % 1)) + math.sin(a) * s(10), s(6))
    seq = [0, 1, 2, 1] if frame != 'run' else [0, 1, 2]
    fr = f"{frame}{seq[int(t * (2.2 if frame != 'run' else 7)) % len(seq)]}"
    sc = min(W * 0.75 / 96, H * 0.55 / 144) / AR
    img = app.assets.char_frame(app.S['outfit'], fr, sc)
    scr.blit(img, img.get_rect(midbottom=(W // 2, int(H * 0.78))))
    ui.text(name, W // 2, int(H * 0.12), 28, C['pink_d'], 'bold', 'center')
    ui.text(['Breathe in...', 'Engage your core!', 'You got this!', 'Feel the glow!', 'Almost there!'][int(t) % 5], W // 2, int(H * 0.12) + s(38), 15, C['text'], 'medium', 'center')
    ui.progress((W // 2 - s(140), int(H * 0.86), s(280), s(14)), t / 4.2, C['pink'])


# ================================================================== style
STYLE_TABS = ['Hair', 'Top', 'Bottom', 'Shoes', 'Extras', 'Skin', 'Pets']
CAT_OF = {'Hair': 'hair', 'Top': 'top', 'Bottom': 'bottom', 'Shoes': 'shoes', 'Extras': 'acc'}
NAMES = {'long': 'Long waves', 'bun': 'Top bun', 'ponytail': 'Ponytail', 'afro': 'Curls', 'bob': 'Bob', 'pigtails': 'Space buns', 'short': 'Short',
         'tee': 'Baby tee', 'puff': 'Puff sleeve', 'hoodie': 'Hoodie', 'cardigan': 'Cardigan', 'crop': 'Crop top', 'dress': 'Sundress',
         'jeans': 'Jeans', 'skirt': 'Pleated mini', 'shorts': 'Shorts', 'flare': 'Flares', 'sneakers': 'Sneakers', 'boots': 'Boots',
         'none': 'None', 'bow': 'Hair bow', 'glasses': 'Glasses', 'headband': 'Headband', 'beret': 'Beret', 'tote': 'Tote bag'}


def p_style(app, x, y, w):
    ui = app.ui; s = ui.s; S = app.S; O = S['outfit']
    # phones: a shorter preview so the outfit options (shoes included) are visible without scrolling
    compact = app.sheet_mode
    ph = s(150) if compact else s(200)
    r = pygame.Rect(x, y, w, ph); ui.rect(r, C['pink2'], 22)
    fr = ['idle0', 'walk0', 'walk1', 'walk2', 'walk3', 'idle0', 'wave', 'wave'][int(ui.time * 2.5) % 8] if int(ui.time / 3) % 2 else 'idle0'
    img = app.assets.char_frame(O, fr, (ph - s(14)) * (176 / 200) / 144 / AR * (200 / 176) * 0.98)
    app.screen.blit(img, img.get_rect(midbottom=(r.centerx - (s(40) if S['pet'] else 0), r.bottom - s(6))))
    if S['pet']:
        pimg = app.assets.pet_frame(S['pet'], 'sit', s(60) / 60 / AR)
        app.screen.blit(pimg, pimg.get_rect(midbottom=(r.centerx + s(60), r.bottom - s(10))))
    ui.icon('sparkle', r.x + s(22), r.y + s(22), 20); ui.text(str(S['sparkles']), r.x + s(36), r.y + s(22), 14, C['pink_d'], 'bold', 'midleft')
    y += ph + s(12)
    tab = app.style_cat
    cols = 4 if w > s(330) else 3
    nt = ui.tabs((x, y, w, s(38)), STYLE_TABS, tab, 9.5 if w < s(470) else 10.5)
    if nt != tab: app.style_cat = nt; app.audio.sfx('click', 0.4)
    tab = nt; y += s(48)
    name = STYLE_TABS[tab]
    gap = s(8); cw = (w - gap * (cols - 1)) / cols
    if name in CAT_OF:
        cat = CAT_OF[name]
        opts = list(D.WARDROBE[cat])
        for i, opt in enumerate(opts):
            br = pygame.Rect(int(x + (i % cols) * (cw + gap)), y + (i // cols) * s(62), int(cw), s(54))
            owned = opt in S['owned'][cat]; sel = O[cat] == opt
            price = G.wardrobe_price(S, cat, opt)
            kind = 'primary' if sel else ('ghost' if owned else 'white')
            if ui.button(br, NAMES.get(opt, opt), kind, size=11, sub=None if owned else f"{price} sparkles", radius=14):
                if owned: O[cat] = opt; app.audio.sfx('pop', 0.6); app.save()
                else:
                    if app.result(G.buy_wardrobe(S, cat, opt), 'sparkle', 'sparkle'): O[cat] = opt
        y += ((len(opts) + cols - 1) // cols) * s(62) + s(6)
        if cat != 'acc':
            pal = D.PALETTE['hair'] if cat == 'hair' else D.PALETTE['cloth']
            y = section(ui, x, y, w, 'COLOR')
            sw = s(38); per = max(1, int((w + gap) // (sw + gap)))
            for i, col in enumerate(pal):
                cxy = (int(x + (i % per) * (sw + gap) + sw / 2), int(y + (i // per) * (sw + gap) + sw / 2))
                br = pygame.Rect(0, 0, sw, sw); br.center = cxy; ui.region(br)
                pygame.draw.circle(app.screen, tuple(int(col.lstrip('#')[k:k + 2], 16) for k in (0, 2, 4)), cxy, sw // 2)
                pygame.draw.circle(app.screen, C['pink'] if O[cat + '_c'] == col else C['line'], cxy, sw // 2, max(2, s(3)))
                if ui.clicked(br): O[cat + '_c'] = col; app.audio.sfx('pop', 0.5); app.save()
            y += ((len(pal) + per - 1) // per) * (sw + gap) + s(8)
        ui.wrap('Owning a Boutique, Hair Salon or Charms store makes their styles half price!', x, y, w, 11, C['muted']); y += s(40)
    elif name == 'Skin':
        from .assets import hexrgb
        for i, col in enumerate(app.assets.meta['skins']):
            cxy = (int(x + s(28) + i * s(60)), y + s(28))
            br = pygame.Rect(0, 0, s(50), s(50)); br.center = cxy; ui.region(br)
            pygame.draw.circle(app.screen, hexrgb(col), cxy, s(23))
            pygame.draw.circle(app.screen, C['pink'] if O['skin'] == i else C['line'], cxy, s(23), max(2, s(3)))
            if ui.clicked(br): O['skin'] = i; app.audio.sfx('pop', 0.5); app.save()
        y += s(70)
    else:
        for key, (pname, cost) in D.PETS.items():
            r = pygame.Rect(x, y, w, s(84)); ui.rect(r, C['panel2'], 18)
            pimg = app.assets.pet_frame(key, 'sit', s(56) / 60 / AR)
            app.screen.blit(pimg, pimg.get_rect(center=(r.x + s(44), r.centery)))
            ui.text(pname, r.x + s(86), r.y + s(14), 14, C['text'], 'bold')
            have = key in S['pets_owned']
            has_cafe = any(st['type'] == 'catcafe' for _, _, st in G.all_stores(S))
            price = cost if has_cafe else int(cost * 1.5)
            ui.text('Your buddy' if have else f"Adopt for {money(price, False)}" + ('' if has_cafe else ' (cheaper with a Cat Cafe)'), r.x + s(86), r.y + s(38), 10.5, C['muted'], 'medium', maxw=w - s(200))
            lab = 'With you' if S['pet'] == key else ('Choose' if have else 'Adopt')
            if ui.button((r.right - s(100), r.centery - s(17), s(90), s(34)), lab, 'primary' if S['pet'] != key else 'ghost', size=12, radius=12,
                         enabled=S['pet'] != key and (have or S['cash'] >= price)):
                app.result(G.adopt_pet(S, key), 'paw', 'meow')
            y += s(92)
        if S['pet']:
            fed = S['pet_fed_day'] == G.day(S)
            if ui.button((x, y, w, s(46)), 'Fed today!' if fed else 'Feed your pet ($12) +4 confidence', 'gold', icon='heart', enabled=not fed, size=12.5):
                app.result(G.feed_pet(S), 'paw', 'meow')
            y += s(56)
            ui.wrap('A happy, fed pet makes your mall a little more charming for shoppers.', x, y, w, 11, C['muted']); y += s(40)
    return y


# ================================================================== decor
def p_decor(app, x, y, w):
    ui = app.ui; s = ui.s; S = app.S; ck = S['active_city']; Cc = S['cities'][ck]; cd = G.city_def(ck)
    y = section(ui, x, y, w, 'MALL THEME')
    gap = s(8); cw = (w - gap) / 2
    for i, (key, T) in enumerate(D.THEMES.items()):
        r = pygame.Rect(int(x + (i % 2) * (cw + gap)), y + (i // 2) * s(132), int(cw), s(124)); ui.region(r)
        act = Cc['theme'] == key
        ui.rect(r, C['pink2'] if act else C['panel2'], 18)
        th = app.assets.themes[key]
        sw = app.assets.scaled('misc', 'wall/' + key, s(34) / 96 / AR); fl = app.assets.scaled('misc', 'floor/' + key, s(34) / 48 / AR)
        app.screen.blit(sw, (r.x + s(10), r.y + s(10))); app.screen.blit(fl, (r.x + s(46), r.y + s(10)))
        ui.text(T['name'], r.x + s(10), r.y + s(52), 12.5, C['text'], 'bold', maxw=r.w - s(16))
        if key == cd['theme']: ui.chip(r.right - s(8), r.y + s(26), 'City fave', C['lav'], size=8.5, anchor='midright')
        cost = T['cost'] * cd['rent']
        if ui.button((r.x + s(8), r.bottom - s(40), r.w - s(16), s(32)), 'Active' if act else money(cost, False), 'ghost' if act else 'secondary', size=11, enabled=not act and S['cash'] >= cost, radius=12):
            app.result(G.set_theme(S, ck, key), 'palette', 'sparkle')
    y += 2 * s(132) + s(6)
    ui.wrap('Using the city favorite theme gives a foot-traffic bonus. Decor that matches your theme counts extra.', x, y, w, 11, C['muted']); y += s(44)
    y = section(ui, x, y, w, 'DECOR SPOTS (TAP ONE)')
    n = cd['lots']
    for slot, cur in enumerate(Cc['decor']):
        r = pygame.Rect(x, y, w, s(48)); ui.region(r)
        sel = app.decor_slot == slot
        ui.rect(r, C['pink2'] if sel else C['panel2'], 14)
        lab = 'Entrance plaza' if slot == 0 else f"Spot {slot}"
        ui.text(lab, r.x + s(12), r.centery, 12.5, C['text'], 'bold', 'midleft')
        ui.text(D.DECOR[cur][0] if cur else 'Empty', r.right - s(12), r.centery, 12, C['muted'] if not cur else C['pink_d'], 'medium', 'midright')
        if ui.clicked(r):
            app.decor_slot = None if sel else slot
            app.world.center_on(app.world.decor_x(slot, n))
        y += s(54)
        if sel:
            cols = 3; cw2 = (w - gap * 2) / 3
            items = list(D.DECOR.items())
            for i, (k, (name, cost, att, aff)) in enumerate(items):
                br = pygame.Rect(int(x + (i % cols) * (cw2 + gap)), y + (i // cols) * s(118), int(cw2), s(110)); ui.region(br)
                ui.rect(br, C['white'], 14); ui.rect(br, C['line'], 14, 2)
                spr = app.assets.scaled('misc', 'decor/' + k, s(52) / 96 / AR)
                app.screen.blit(spr, spr.get_rect(midtop=(br.centerx, br.y + s(6))))
                ui.text(name, br.centerx, br.y + s(66), 10, C['text'], 'bold', 'center', maxw=br.w - s(6))
                c2 = cost * cd['rent']
                ui.text(f"{money(c2, False)} · +{att * 100:.0f}%", br.centerx, br.y + s(86), 9.5, C['muted'], 'medium', 'center')
                if ui.clicked(br):
                    if S['cash'] >= c2: app.result(G.place_decor(S, ck, slot, k), 'palette', 'build'); app.decor_slot = None
                    else: app.toast('Not enough cash', 'coin', 'error')
            y += ((len(items) + cols - 1) // cols) * s(118)
            if cur and ui.button((x, y, w, s(40)), 'Remove (free)', 'ghost', size=12):
                G.remove_decor(S, ck, slot); app.decor_slot = None; app.toast('Decor removed', 'palette', 'pop')
            y += s(50)
    return y


# ================================================================== goals
def p_goals(app, x, y, w):
    ui = app.ui; s = ui.s; S = app.S; td = S['today']
    y = section(ui, x, y, w, "TODAY'S GOALS (CHECKED AT CLOSING)")
    live = dict(revenue=td['revenue'], customers=td['happy'], workout=td['workouts'], restock=td['restocks'], marketing=td['sale'])
    for i, g in enumerate(S['goals']):
        r = pygame.Rect(x, y, w, s(84)); ui.rect(r, C['mint2'] if g['done'] else C['panel2'], 18)
        ui.icon('star' if g['done'] else 'goals', r.x + s(24), r.y + s(26), 24)
        ui.text(g['text'], r.x + s(46), r.y + s(12), 13, C['text'], 'bold', maxw=w - s(150))
        ui.text(f"Reward: {g['reward']['sparkles']} sparkles + {money(g['reward']['cash'], False)}", r.x + s(46), r.y + s(36), 10.5, C['muted'], 'medium')
        if g['kind'] in live and not g['done']:
            ui.progress((r.x + s(46), r.y + s(60), w - s(160), s(9)), live[g['kind']] / max(1, g['n']), C['pink'])
        if ui.button((r.right - s(100), r.centery - s(17), s(90), s(34)), 'Claimed' if g['claimed'] else ('Claim' if g['done'] else 'In progress'), 'gold' if g['done'] and not g['claimed'] else 'ghost',
                     size=11, enabled=g['done'] and not g['claimed'], radius=12):
            app.result(G.claim_goal(S, i), 'sparkle', 'levelup')
        y += s(92)
    y = section(ui, x, y + s(6), w, f"ACHIEVEMENTS  {len(S['achievements'])}/{len(D.ACHIEVEMENTS)}")
    cols = 2; gap = s(8); cw = (w - gap) / 2
    for i, (k, (name, desc)) in enumerate(D.ACHIEVEMENTS.items()):
        got = k in S['achievements']
        r = pygame.Rect(int(x + (i % cols) * (cw + gap)), y + (i // cols) * s(72), int(cw), s(64))
        ui.rect(r, C['gold2'] if got else C['panel2'], 16)
        ic = app.assets.icon('star' if got else 'lock', s(22)); app.screen.blit(ic, ic.get_rect(center=(r.x + s(20), r.centery)))
        ui.text(name, r.x + s(38), r.y + s(12), 11.5, C['text'] if got else C['muted'], 'bold', maxw=r.w - s(44))
        ui.text(desc, r.x + s(38), r.y + s(34), 9.5, C['muted'], 'medium', maxw=r.w - s(44))
    y += ((len(D.ACHIEVEMENTS) + 1) // 2) * s(72) + s(10)
    y = section(ui, x, y, w, 'LIFETIME')
    st = S['stats']
    y = grid_boxes(ui, x, y, w, [('Shoppers served', f"{st['total_customers']:,}", None, 'staff'), ('Workouts', str(st['workouts']), None, 'dumbbell'),
                                ('Viral moments', str(st['viral']), C['pink_d'], 'trend'), ('Days in business', str(G.day(S) + 1), None, 'calendar')])
    return y


# ================================================================== settings
def p_settings(app, x, y, w):
    ui = app.ui; s = ui.s; S = app.S; st = S['settings']
    y = section(ui, x, y, w, 'SOUND')
    for key, label in (('music', 'Music'), ('sfx', 'Effects')):
        ui.text(label, x, y + s(14), 12.5, C['text'], 'medium', 'midleft')
        st[key] = round(ui.slider((x + s(90), y, w - s(100), s(28)), st[key], 0, 1, sid=key), 2)
        y += s(40)
    ui.text('Mall ambience (crowd, rain)', x, y + s(14), 12.5, C['text'], 'medium', 'midleft')
    st['ambience'] = ui.toggle((x + w - s(60), y, s(56), s(28)), st.get('ambience', True)); y += s(46)
    y = section(ui, x, y, w, 'GRAPHICS')
    qs = ['auto', 'high', 'low']
    qi = ui.tabs((x, y, w, s(38)), ['Auto', 'High', 'Battery saver'], qs.index(st['quality']), 11)
    st['quality'] = qs[qi]; y += s(46)
    ui.text(f"Detected: {app.dev['kind']} · {app.dev['orient']} · {app.dev['css_w']}x{app.dev['css_h']} · {app.fps:.0f} fps" + (' · reduced effects' if app.low_q else ''), x, y, 10.5, C['muted'], 'medium', maxw=w)
    y += s(30)
    y = section(ui, x, y, w, 'YOUR SAVE')
    ui.wrap('Progress saves to this browser automatically every few seconds and whenever you leave the page.', x, y, w, 11, C['muted']); y += s(40)
    if ui.button((x, y, w, s(44)), 'Save now', 'primary', icon='cloud', size=12.5):
        ok = app.save(True)
        app.result((ok, 'Saved to this device!' if ok else 'Could not save! Browser storage is full or blocked.'), 'cloud', 'notify')
    y += s(52)
    half = (w - s(8)) / 2
    if ui.button((x, y, half, s(44)), 'Copy save code', 'secondary', size=11.5):
        code = IO.encode_save(S)
        def copy(v, code=code):
            ok = IO.copy_text(code)
            app.toast('Save code copied!' if ok else 'Select the code and copy it', 'cloud', 'notify')
        app.text_modal('Your save code', code, copy, multiline=True, readonly=True, ok='Copy',
                       note='Keep this code somewhere safe. Paste it with "Load save code" on any device to continue.')
        app.modal['field'].focus_select()
    if ui.button((x + half + s(8), y, half, s(44)), 'Load save code', 'ghost', size=11.5):
        def load(code):
            if not code or not code.strip(): return
            try:
                swap_state(app, G.migrate(IO.decode_save(code)))
                app.save(True); app.toast('Save loaded!', 'cloud', 'levelup')
            except Exception: app.toast('That code did not work', 'emote_angry', 'error')
        app.text_modal('Load a save code', '', load, multiline=True, placeholder='Paste your GLOW1: code here', ok='Load',
                       note='This replaces your current progress on this device.')
    y += s(52)
    if TARGET == 'web':
        if ui.button((x, y, half, s(44)), 'Cloud backup', 'secondary', size=11.5):
            status, data = IO.http_json('POST', '/api/backup', {'code': IO.encode_save(S)})
            if status == 200: app.toast(f"Backed up! Your restore ID: {data['id']}", 'cloud', 'levelup'); S['last_backup'] = data['id']
            else: app.toast('Cloud backup unavailable right now', 'cloud', 'error')
        if ui.button((x + half + s(8), y, half, s(44)), 'Restore from ID', 'ghost', size=11.5):
            def restore(bid):
                if not bid or not bid.strip(): return
                status, data = IO.http_json('GET', f'/api/backup/{bid.strip()}')
                if status == 200:
                    try:
                        swap_state(app, G.migrate(IO.decode_save(data['code'])))
                        app.save(True); app.toast('Backup restored!', 'cloud', 'levelup')
                    except Exception: app.toast('Backup was damaged', 'emote_angry', 'error')
                else: app.toast('Backup ID not found', 'emote_angry', 'error')
            app.text_modal('Restore a cloud backup', '', restore, placeholder='Backup ID', ok='Restore')
        y += s(52)
    if S.get('last_backup'): ui.text(f"Last cloud backup ID: {S['last_backup']}", x, y, 11, C['pink_d'], 'bold'); y += s(28)
    if app.dev.get('ios') and TARGET == 'web':
        ui.wrap('iPhone/iPad tip: tap Share, then "Add to Home Screen". Safari can clear website data after 7 days without a visit; the Home Screen app keeps it safer.', x, y, w, 11, C['text']); y += s(62)
    y = section(ui, x, y, w, 'MALL')
    if ui.button((x, y, w, s(44)), 'Rename mall', 'ghost', size=12): app.rename()
    y += s(52)
    if ui.button((x, y, w, s(44)), 'Start over', 'danger', size=12):
        app.confirm('Start a brand new game? This erases your progress on this device.', lambda: reset(app), 'Erase & restart')
    y += s(60)
    ui.wrap('Glow Mall · made 100% in Python with pygame-ce, running in your browser through WebAssembly. Music and art generated in Python. Font: Poppins (OFL).', x, y, w, 10, C['muted'])
    return y + s(50)


def swap_state(app, newS):
    """Replace the whole game state in place (load code, cloud restore, start over)."""
    if not isinstance(newS, dict) or not isinstance(newS.get('cities'), dict): raise ValueError('not a Glow Mall save')
    app.S.clear(); app.S.update(newS); app.sim.S = app.S; app.sim.acc.clear()
    app.world.bg = None; app.world.agents.clear()
    app.audio.settings = app.S['settings']   # Audio keeps a reference to the settings dict, which was just replaced
    app.sel_lot = None; app.decor_slot = None; app.focus_floor = 0
    if app.panel == 'store': app.panel = None


def reset(app):
    IO.storage_remove(IO.SAVE_KEY); IO.storage_remove(IO.BACKUP_KEY)
    swap_state(app, G.new_game())
    app.panel = None; app.modal = dict(kind='welcome'); app.update_view(); app.save(True)


PANELS = {'build': _wrap(p_build), 'store': _wrap(p_store), 'finance': _wrap(p_finance), 'cities': _wrap(p_cities), 'trends': _wrap(p_trends),
          'studio': _wrap(p_studio), 'style': _wrap(p_style), 'decor': _wrap(p_decor), 'goals': _wrap(p_goals), 'settings': _wrap(p_settings)}


# ================================================================== modals
DIM_BANDS = 4


def dim_backdrop(app, dim):
    """Dims everything under a modal. A full-screen alpha blend costs ~30 ms per frame in WebAssembly, so the dimmed
    picture is kept and only one horizontal band of it (1/DIM_BANDS of the rows) is re-dimmed from the fresh frame each
    frame: the background keeps animating (each band at 60/DIM_BANDS fps) and the screen gets one opaque copy."""
    scr = app.screen; W, H = scr.get_size(); c = getattr(app, '_dimc', None); f = app.ui.frame
    if c is None or c['surf'].get_size() != (W, H) or c['frame'] != f - 1:
        surf = scr.copy(); surf.blit(dim, (0, 0))   # modal just opened: dim the whole frame once
        c = app._dimc = dict(surf=surf, frame=f, band=0)
    else:
        bh = -(-H // DIM_BANDS); band = pygame.Rect(0, c['band'] * bh, W, bh).clip(scr.get_rect())
        c['surf'].blit(scr, band, band); c['surf'].blit(dim, band, band)
        c['band'] = (c['band'] + 1) % DIM_BANDS; c['frame'] = f
    scr.blit(c['surf'], (0, 0))


def draw_modal(app):
    ui = app.ui; s = ui.s; scr = app.screen; W, H = scr.get_size(); M = app.modal
    dim = getattr(app, '_dim', None)
    if dim is None or dim.get_size() != (W, H):
        dim = pygame.Surface((W, H), pygame.SRCALPHA); dim.fill((60, 20, 50, 110)); app._dim = dim
    dim_backdrop(app, dim)
    ui.region(pygame.Rect(0, 0, W, H))
    mw = min(W - s(32), s(440))
    k = M['kind']; S = app.S
    if k == 'text':
        multi = M['multiline']
        note_h = ui.wrap(M['note'], 0, 0, mw - s(48), 11.5, draw=False) if M['note'] else 0
        fh = s(52) if not multi else max(s(60), min(s(170), H - s(16) - (s(78) + note_h + s(96))))   # short landscape screens
        r = pygame.Rect(0, 0, mw, s(78) + fh + note_h + s(96)); r.center = (W // 2, H // 2 if not app.dev['touch'] else max(r.h // 2 + s(20), H // 3))
        r.bottom = min(r.bottom, H - s(8)); r.top = max(r.top, 0); ui.card(r, radius=26)
        ui.text(M['title'], r.x + s(24), r.y + s(26), 18, C['text'], 'bold', 'midleft')
        fr = pygame.Rect(r.x + s(24), r.y + s(52), r.w - s(48), fh)
        ui.rect(fr, C['panel2'], 12); ui.rect(fr, C['pink'], 12, max(2, s(2)))
        if M['field'].el is None:
            ui.text(M['field'].value()[:60], fr.x + s(12), fr.centery if not multi else fr.y + s(16), 13, C['text'], 'medium', 'midleft', maxw=fr.w - s(20))
        if M['placed'] != (tuple(fr), (W, H)):
            M['field'].place(tuple(fr), (W, H)); M['placed'] = (tuple(fr), (W, H))
        if M['note']: ui.wrap(M['note'], r.x + s(24), fr.bottom + s(12), r.w - s(48), 11.5, C['muted'])
        bw = (r.w - s(60)) / 2
        if ui.button((r.x + s(24), r.bottom - s(66), bw, s(46)), 'Close' if M['readonly'] else 'Cancel', 'ghost', size=13):
            cb = M.get('cancel'); app.close_modal()
            if cb: cb()
        if ui.button((r.right - s(24) - bw, r.bottom - s(66), bw, s(46)), M['ok'], 'primary', size=13):
            v = M['field'].value(); fn = M['fn']
            if not M['readonly']: app.close_modal()
            fn(v)
        return
    if k == 'confirm':
        r = pygame.Rect(0, 0, mw, s(210)); r.center = (W // 2, H // 2); ui.card(r, radius=26)
        h = ui.wrap(M['text'], r.x + s(24), r.y + s(30), r.w - s(48), 14, C['text'], 'medium')
        bw = (r.w - s(60)) / 2
        if ui.button((r.x + s(24), r.bottom - s(66), bw, s(46)), 'Cancel', 'ghost', size=13): app.modal = None
        if ui.button((r.right - s(24) - bw, r.bottom - s(66), bw, s(46)), M['yes'], 'primary', size=13):
            app.modal = None; M['fn']()
    elif k == 'welcome':
        intro = "Open cute shops, keep shoppers happy and grow your mall across 5 cities. A quick 4-step tour will show you how."
        th = ui.wrap(intro, 0, 0, mw - s(52), 12.5, draw=False)
        rest = s(32) + th + s(10) + s(22) + s(18) + s(126)
        art = max(s(30), min(s(176), H - s(30) - rest))   # the waving girl shrinks (or hides) on short landscape screens
        r = pygame.Rect(0, 0, mw, art + rest)   # fits its content
        r.center = (W // 2, H // 2); ui.card(r, radius=30)
        if art >= s(70):
            img = app.assets.char_frame(S['outfit'], 'wave', (art - s(26)) / 144 / AR)
            scr.blit(img, img.get_rect(midtop=(r.centerx, r.y + s(16))))
        y = r.y + art
        ui.text('Welcome to Glow Mall!', r.centerx, y, 22, C['pink_d'], 'bold', 'center'); y += s(32)
        y += ui.wrap(intro, r.x + s(26), y, r.w - s(52), 12.5, C['text'], 'regular')
        y += s(10)
        ui.text(f"Your mall: {S['mall_name']}", r.centerx, y, 13, C['muted'], 'bold', 'center')
        if ui.button((r.x + s(26), r.bottom - s(126), r.w - s(52), s(46)), 'Name my mall', 'secondary', size=13, icon='sparkle'): app.rename(back=M)
        if ui.button((r.x + s(26), r.bottom - s(70), r.w - s(52), s(50)), "Let's go shopping!", 'primary', size=15):
            app.modal = None; S['tutorial'] = 1; app.save(True); app.audio.sfx('levelup', 0.6)
    elif k == 'offline':
        r = pygame.Rect(0, 0, mw, s(250)); r.center = (W // 2, H // 2); ui.card(r, radius=26)
        ui.icon('coin', r.centerx, r.y + s(46), 52)
        ui.text('Welcome back!', r.centerx, r.y + s(86), 20, C['pink_d'], 'bold', 'center')
        ui.wrap(f"Your stores kept trading for {M['hours']:.1f} hours while you were away and earned {money(M['gain'], False)}.", r.x + s(24), r.y + s(116), r.w - s(48), 13, C['text'])
        if ui.button((r.x + s(24), r.bottom - s(66), r.w - s(48), s(46)), 'Yay!', 'primary', size=14): app.modal = None; app.audio.sfx('register')
    elif k == 'dayend':
        sm = M['s']
        r = pygame.Rect(0, 0, mw, min(H - s(30), s(440))); r.center = (W // 2, H // 2); ui.card(r, radius=28)
        short = r.h < s(440)   # phone in landscape: 3 columns, no subtitle, so the stats do not run under the button
        ui.text(f"Day {sm['day'] + 1} wrap-up", r.centerx, r.y + s(30), 21, C['pink_d'], 'bold', 'center')
        if not short: ui.text('The mall is closing. Here is how today went:', r.centerx, r.y + s(58), 11.5, C['muted'], 'medium', 'center')
        x = r.x + s(22); w = r.w - s(44); y = r.y + s(56 if short else 84)
        costs = sm['cogs'] + sm['wages'] + sm['rent'] + sm['utilities'] + sm['upkeep'] + sm['marketing'] + sm['interest'] + sm['tax'] + sm['other']
        y = grid_boxes(ui, x, y, w, [('Sales', money(sm['revenue']), C['green'], 'coin'), ('Costs', money(costs), C['red'], 'box'),
                                    ('Profit', money(sm['profit']), C['green'] if sm['profit'] >= 0 else C['red'], 'trend'), ('Shoppers', f"{sm['customers']:,}", None, 'staff'),
                                    ('Happy', f"{sm['avg_sat'] * 100:.0f}%", C['pink_d'], 'heart'), ('Walked out', str(sm['lost']), C['red'] if sm['lost'] else None, 'emote_angry')],
                       cols=3 if short else 2, h=58)
        done = sum(1 for g in S['goals'] if g['done'])
        ui.text(f"Goals completed: {done}/3" + ('  - claim them in Goals!' if done else ''), x, y + s(6), 12, C['text'], 'bold', maxw=w)
        y += s(34)
        best = max(G.all_stores(S), key=lambda t: t[2]['hist'][-1][1] if t[2]['hist'] else 0, default=None)
        if best and best[2]['hist'] and y + s(20) < r.bottom - s(72):
            ui.text(f"Star store: {D.STORE_TYPES[best[2]['type']]['name']} ({money(best[2]['hist'][-1][1])})", x, y, 12, C['muted'], 'medium', maxw=w)
        if ui.button((r.x + s(22), r.bottom - s(70), r.w - s(44), s(50)), 'Good night!', 'primary', icon='moon', size=14):
            app.modal = None; app.skip_night = True; app.speed_i = max(1, app.speed_i); app.audio.sfx('sparkle', 0.6)


# ================================================================== tutorial
TUT = {1: 'Tap a glowing + lot to open your first store.',
       2: 'Speed up time with the fast-forward buttons and watch shoppers arrive.',
       3: 'Tap your store, then open Stock to set prices and restock.',
       4: 'Track profits in Money. Grow, upgrade and unlock new cities!'}


def tut_target(app, t):
    S = app.S; w = app.world; n = w.n_lots(); lots = S['cities'][S['active_city']]['lots']
    if t == 1:
        i = next((i for i, l in enumerate(lots) if not l['store'] and l['floor'] == 0), None)
        return None if i is None or app.panel == 'store' else w.lot_screen_rect(i)
    if t == 2: return getattr(app, 'speed_rect', None)
    if t == 3:
        if app.panel == 'store': return None
        i = next((i for i, l in enumerate(lots) if l['store']), None)
        return None if i is None else w.lot_screen_rect(i)
    if t == 4: return getattr(app, 'nav_rects', {}).get('finance')


def tutorial_hint(app):
    S = app.S; t = S.get('tutorial', 0)
    if t in (5,): t = S['tutorial'] = 6
    if t not in TUT or app.modal: return
    # auto-advance on the real action
    if t == 1 and any(True for _ in G.all_stores(S)): S['tutorial'] = t = 2
    elif t == 2 and app.speed_i >= 2: S['tutorial'] = t = 3
    elif t == 3 and app.panel == 'store' and app.tabs.get('store') == 1: S['tutorial'] = t = 4
    elif t == 4 and app.panel == 'finance': S['tutorial'] = 6; app.toast("Tutorial done. You've got this!", 'star', 'levelup'); return
    if t not in TUT: return
    ui = app.ui; s = ui.s; v = app.world.view
    tg = tut_target(app, t)
    if tg:
        tg = pygame.Rect(tg).inflate(s(10), s(10)); pulse = 0.5 + 0.5 * math.sin(ui.time * 5)
        pygame.draw.rect(app.screen, (255, 255, 255), tg.inflate(s(6), s(6)), max(2, s(4)), border_radius=s(16))
        pygame.draw.rect(app.screen, C['pink'], tg.inflate(int(s(2) + pulse * s(8)), int(s(2) + pulse * s(8))), max(2, s(3)), border_radius=s(18))
    # card: sized to its text, placed where it never covers the highlighted target
    w = min(v.w - s(24), s(500))
    bw = s(92); pad = s(18)
    text_w = w - pad * 2 - bw - s(12)
    th = ui.wrap(TUT[t], 0, 0, text_w, 14, draw=False)
    h = max(s(40) + th + s(16), s(96) if t >= 2 else s(80))
    r = pygame.Rect(0, 0, w, h)
    top = v.top + (s(66) if not G.is_open(S) else s(20))   # below the 'Mall closed' pill when it shows
    spots = [(v.centerx, v.bottom - s(24) - h // 2), (v.centerx, top + h // 2)]
    if app.panel and app.sheet_mode:
        spots = [(v.centerx, app.panel_rect.top - s(14) - h // 2), (v.centerx, top + h // 2)]
    r.center = spots[0]
    if tg and r.inflate(s(16), s(16)).colliderect(tg):
        r.center = spots[1]
        if r.inflate(s(16), s(16)).colliderect(tg):   # target spans the view height: go beside it
            side = v.left + s(16) if tg.centerx > v.centerx else v.right - s(16) - w
            r.x = max(v.left + s(12), min(side, v.right - s(12) - w)); r.y = v.bottom - s(24) - h
    ui.region(r)
    ui.shadow(r, 22, 12, 60, covered=s(22))
    ui.rect(r, C['pink'], 22)
    ui.text(f"Tutorial {t}/4", r.x + pad, r.y + s(20), 11, (255, 228, 240), 'bold', 'midleft')
    for k in range(4):
        pygame.draw.circle(app.screen, C['white'] if k < t else (255, 180, 210), (r.x + pad + s(92) + k * s(15), r.y + s(20)), s(4))
    ui.wrap(TUT[t], r.x + pad, r.y + s(36), text_w, 14, C['white'], 'bold', 1.25)
    if ui.button((r.right - pad - bw, r.y + s(14), bw, s(32)), 'Next' if t >= 2 else 'Skip all', 'white', size=12, radius=12):
        S['tutorial'] = (t + 1) if t >= 2 else 6
        if S['tutorial'] > 4: S['tutorial'] = 6
    if t >= 2 and ui.button((r.right - pad - bw, r.y + s(52), bw, s(30)), 'Skip all', 'ghost', size=11, radius=12):
        S['tutorial'] = 6


# ================================================================== photo mode
FILTERS = [('Natural', None), ('Rose', ((255, 228, 236), (18, 0, 8))), ('Dreamy', ((236, 226, 255), (24, 14, 30))), ('Golden', ((255, 236, 208), (22, 12, 0)))]
FRAMES = ['None', 'Polaroid', 'Hearts', 'Sparkle']


def apply_photo(app, surf, rect):
    f = FILTERS[app.photo['filter']][1]
    if f:
        surf.fill(f[0], rect, special_flags=pygame.BLEND_RGB_MULT); surf.fill(f[1], rect, special_flags=pygame.BLEND_RGB_ADD)
    fr = FRAMES[app.photo['frame']]; s = app.ui.s; t = app.ui.time
    if fr == 'Polaroid':
        b = s(18)
        pygame.draw.rect(surf, (255, 255, 255), rect, b)
        pygame.draw.rect(surf, (255, 255, 255), (rect.x, rect.bottom - s(64), rect.w, s(64)))
        txt = app.assets.text.render(f"{app.S['mall_name']} · Day {G.day(app.S) + 1}", app.ui.fs(18), (120, 70, 110), 'bold')
        surf.blit(txt, txt.get_rect(center=(rect.centerx, rect.bottom - s(32))))
    elif fr == 'Hearts':
        for i in range(16):
            x = rect.x + (i * 97) % rect.w; y = rect.y + (s(20) if i % 2 else rect.h - s(40))
            ic = app.assets.icon('heart', s(26 + (i % 3) * 8)); surf.blit(ic, (x, y))
    elif fr == 'Sparkle':
        for i in range(24):
            x = rect.x + (i * 131 + int(t * 30)) % rect.w; y = rect.y + (i * 71) % rect.h
            app.world.sparkle(surf, x, y, s(5 + (i % 3) * 3))


def photo_mode(app):
    ui = app.ui; s = ui.s; scr = app.screen; W, H = scr.get_size(); P = app.photo
    v = app.world.view
    apply_photo(app, scr, v)
    if P.get('flash', 0) > 0:
        fl = pygame.Surface((W, H)); fl.fill((255, 255, 255)); fl.set_alpha(int(P['flash'] * 255)); scr.blit(fl, (0, 0)); P['flash'] -= 0.05
    if P['hide']:
        ui.layer = MODAL; r = pygame.Rect(0, 0, W, H); ui.region(r)
        if ui.clicked(r): P['hide'] = False
        return
    ui.layer = MODAL
    bar = pygame.Rect(0, H - s(96), W, s(96)); ui.region(bar)
    pygame.draw.rect(scr, (255, 255, 255), bar)
    items = [('Frame: ' + FRAMES[P['frame']], 'ghost'), ('Filter: ' + FILTERS[P['filter']][0], 'ghost'), ('Snap!', 'primary'), ('Save', 'secondary'), ('Done', 'ghost')]
    bw = min(s(150), (W - s(24)) / len(items) - s(8))
    x0 = W / 2 - (bw + s(8)) * len(items) / 2
    for i, (lab, kind) in enumerate(items):
        br = pygame.Rect(int(x0 + i * (bw + s(8))), bar.y + s(20), int(bw), s(54))
        en = not (lab == 'Save' and P['shot'] is None)
        if ui.button(br, lab, kind, size=11 if i < 2 else 13, enabled=en, radius=16):
            if i == 0: P['frame'] = (P['frame'] + 1) % len(FRAMES)
            elif i == 1: P['filter'] = (P['filter'] + 1) % len(FILTERS)
            elif i == 2:
                shot = pygame.Surface(v.size); shot.blit(scr, (0, 0), v)
                P['shot'] = shot; P['flash'] = 1.0; app.audio.sfx('camera')
            elif i == 3:
                if TARGET == 'artifact' or not IO.WEB:
                    if IO.WEB: P['img'] = IO.DomImage(P['shot']); P['placed'] = None
                    else: app.toast(f"Saved to {IO.download_png(P['shot'])}", 'camera', 'sparkle')
                else:
                    res = IO.download_png(P['shot'], f"glowmall-day{G.day(app.S) + 1}.png")
                    app.toast('Photo saved!' if res else 'Could not save photo', 'camera', 'sparkle')
            else:
                if P.get('img'): P['img'].close()
                app.photo = None; app.update_view(); return
    if P.get('img'):
        dim = pygame.Surface((W, bar.y), pygame.SRCALPHA); dim.fill((60, 20, 50, 170)); scr.blit(dim, (0, 0))
        ir = pygame.Rect(s(24), s(70), W - s(48), bar.y - s(130))
        if P.get('placed') != (tuple(ir), (W, H)): P['img'].place(tuple(ir), (W, H)); P['placed'] = (tuple(ir), (W, H))
        ui.text('Long-press (phone) or right-click (computer) the photo to save it', W // 2, bar.y - s(36), 13, C['white'], 'bold', 'center', maxw=W - s(140))
        if ui.button((W - s(120), bar.y - s(56), s(100), s(40)), 'Close', 'white', size=12): P['img'].close(); P['img'] = None
        app.draw_toasts(); return
    top = pygame.Rect(0, 0, W, s(54)); ui.region(top)
    pygame.draw.rect(scr, (255, 255, 255), top)
    ui.text('Photo mode · drag to frame your shot', s(16), top.centery, 14, C['text'], 'bold', 'midleft', maxw=W - s(160))
    if ui.button((W - s(130), top.y + s(8), s(118), s(38)), 'Hide UI', 'ghost', size=12): P['hide'] = True
    app.draw_toasts()
