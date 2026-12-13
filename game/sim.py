"""Glow Mall economy simulation. Pure Python, no pygame. State is plain dicts so it saves as JSON."""
import copy, math, random
from . import data as D

SAVE_VERSION = 3
OPEN_H, CLOSE_H = 9, 22
BASE_VISITS = 7.5          # visits / store / game hour at multiplier 1
MIN_PER_DAY = 1440


def clamp(v, a, b): return a if v < a else b if v > b else v


def new_game(mall_name='Glow Mall', player_name='You', seed=None):
    rnd = random.Random(seed)
    S = dict(
        version=SAVE_VERSION, mall_name=mall_name, player_name=player_name,
        minute=8 * 60, cash=25000.0, savings=0.0, sparkles=20, credit=680, seed=rnd.randint(1, 10**9),
        energy=80.0, confidence=40.0, glow_until=0,
        outfit=dict(skin=1, hair='long', hair_c='#3b2417', top='puff', top_c='#fbcfe8', bottom='skirt', bottom_c='#ffffff',
                    shoes='sneakers', shoes_c='#ffffff', acc='bow'),
        owned=dict(hair=['long', 'bob', 'ponytail', 'afro', 'short'], top=['tee', 'hoodie', 'puff'], bottom=['jeans', 'shorts', 'skirt'],
                   shoes=['sneakers'], acc=['none', 'bow', 'glasses']),
        pet=None, pets_owned=[], pet_fed_day=-1,
        cities={}, active_city='rosewood', unlocked=['rosewood'],
        loans=[], loan_id=0, budgets=dict(marketing=0, restock=0), week_spend=dict(marketing=0.0, restock=0.0),
        tax_payable=0.0, week_profit=0.0, week_revenue=0.0,
        history=[], today=None, trends=dict(current=[], next=[], hype={}, report_until=-1),
        season_idx=0, weather='sunny', goals=[], achievements=[], news=[], stats=dict(total_customers=0, viral=0, workouts=0, restocks=0),
        candidates=[], settings=dict(music=0.6, sfx=0.8, ambience=True, quality='auto', autosave=True),
        tutorial=0, last_real=0, sale_events=0, influencer_today={}, uid=0, closed_today=None,
    )
    for c in D.CITIES:
        S['cities'][c['key']] = new_city(c)
    S['today'] = fresh_day(S)
    roll_trends(S, rnd, initial=True)
    roll_weather(S, rnd)
    new_goals(S, rnd)
    refresh_candidates(S, rnd)
    news(S, f"Welcome to {mall_name}! Tap a 'For Lease' lot to open your first store.", 'sparkle')
    return S


def new_city(c):
    lots = [dict(floor=f, idx=i, store=None) for f in (0, 1) for i in range(c['lots'])]
    return dict(key=c['key'], theme=c['theme'], upper=False, lots=lots, decor=[None] * (c['lots'] + 2), invest=0.0)


def fresh_day(S):
    return dict(revenue=0.0, cogs=0.0, customers=0, happy=0, lost=0, sat_sum=0.0, wages=0.0, rent=0.0, utilities=0.0, upkeep=0.0,
                marketing=0.0, interest=0.0, tax=0.0, other=0.0, capex=0.0, restocks=0, workouts=0, sale=0, sellouts=0)


# ---------------------------------------------------------------- time helpers
def day(S): return int(S['minute'] // MIN_PER_DAY)
def hour(S): return (S['minute'] % MIN_PER_DAY) / 60.0
def season(S): return D.SEASONS[(day(S) // D.SEASON_LEN) % 4]
def season_day(S): return day(S) % D.SEASON_LEN + 1
def is_open(S): return OPEN_H <= hour(S) < CLOSE_H
_CITY_BY_KEY = {c['key']: c for c in D.CITIES}
def city_def(key): return _CITY_BY_KEY[key]   # dict lookup: called for every store on every sim tick


def news(S, text, icon='notify'):
    S['news'].insert(0, dict(t=S['minute'], text=text, icon=icon))
    del S['news'][60:]


def uid(S):
    S['uid'] += 1; return S['uid']


# ---------------------------------------------------------------- stores
def all_stores(S, city=None):
    for ck, C in S['cities'].items():
        if city and ck != city: continue
        for lot in C['lots']:
            if lot['store']: yield ck, lot, lot['store']


def store_capacity(st):
    staff = st['staff']
    if not staff: return 0.0
    cap = 0.0
    for s in staff:
        sp = 1.25 if s['trait'] == 'Speedy' else 1.0
        cap += (5 + 2.2 * s['skill']) * sp * (0.6 + 0.4 * s['morale'] / 100)
    return cap * (1 + 0.15 * (st['level'] - 1))


def stock_cap(st): return 30 + 25 * (st['level'] - 1)


def lot_rent(S, ck, lot):
    c = city_def(ck)
    return D.LOT_RENT_BASE * c['rent'] * (1.15 if lot['floor'] == 0 else 0.9)


def build_cost(S, ck, stype):
    return D.STORE_TYPES[stype]['build'] * (0.85 + 0.15 * city_def(ck)['rent'])


def upgrade_cost(st): return D.STORE_TYPES[st['type']]['build'] * (0.6 if st['level'] == 1 else 1.1)


def make_store(S, stype, ck):
    T = D.STORE_TYPES[stype]
    prods = [dict(name=n, base=b, cost=c, price=float(b), stock=20, avg_cost=c, sold_today=0, auto=True) for n, b, c in T['products']]
    return dict(id=uid(S), type=stype, level=1, opened=S['minute'] + 60 * 3, prods=prods, staff=[], supplier=1,
                marketing=50, rating=3.8, reviews=[], hype=0.0, sale_until=-1, book=build_cost(S, ck, stype),
                hist=[], today=dict(rev=0.0, profit=0.0, cust=0, lost=0, sat=0.0, visits_h=0, served_h=0), discount_until=-1)


def can_afford(S, amt): return S['cash'] >= amt - 1e-6


def spend(S, amt, cat):
    S['cash'] -= amt
    S['today'][cat] = S['today'].get(cat, 0.0) + amt


def build_store(S, ck, lot_i, stype):
    C = S['cities'][ck]; lot = C['lots'][lot_i]
    if lot['store'] or (lot['floor'] == 1 and not C['upper']): return False, 'Lot not available'
    cost = build_cost(S, ck, stype)
    if not can_afford(S, cost): return False, 'Not enough cash'
    spend(S, cost, 'capex')
    st = make_store(S, stype, ck)
    # starter inventory at cost included
    lot['store'] = st
    hire_auto(S, st); hire_auto(S, st)
    news(S, f"Construction started: {D.STORE_TYPES[stype]['name']} in {city_def(ck)['name']}!", 'build')
    unlock_achievement(S, 'first_store')
    n = sum(1 for _ in all_stores(S))
    if n >= 5: unlock_achievement(S, 'five_stores')
    if n >= 10: unlock_achievement(S, 'ten_stores')
    return True, 'ok'


def hire_auto(S, st):
    rnd = random.Random(S['minute'] + st['id'] * 7 + len(st['staff']))
    st['staff'].append(make_staff(rnd, 2, city_def(S['active_city'])['wealth']))


def make_staff(rnd, skill=None, wealth=1.0):
    skill = skill or rnd.choice([1, 1, 2, 2, 2, 3, 3, 4])
    trait = rnd.choice(D.TRAITS)[0]
    wage = (55 + 22 * skill) * (0.85 if trait == 'Thrifty' else 1.0) * (0.9 + 0.2 * wealth)
    return dict(name=f"{rnd.choice(D.FIRST)} {rnd.choice(D.LAST)}", skill=skill, wage=round(wage), morale=80, trait=trait,
                look=rnd.randint(0, 10**6))


def refresh_candidates(S, rnd=None):
    rnd = rnd or random.Random(S['minute'])
    S['candidates'] = [make_staff(rnd) for _ in range(4)]


def hire(S, ck, lot_i, cand_i):
    st = S['cities'][ck]['lots'][lot_i]['store']
    if len(st['staff']) >= 1 + st['level']: return False, 'Staff room is full. Upgrade the store!'
    cand = S['candidates'].pop(cand_i)
    st['staff'].append(cand)
    S['candidates'].append(make_staff(random.Random(S['minute'] + cand_i)))
    return True, f"{cand['name']} joined the team!"


def fire(S, ck, lot_i, si):
    st = S['cities'][ck]['lots'][lot_i]['store']
    s = st['staff'].pop(si)
    spend(S, s['wage'] * 2, 'other')  # severance
    for o in st['staff']: o['morale'] = clamp(o['morale'] - 8, 0, 100)
    return True, f"{s['name']} left with 2 days severance."


def train(S, ck, lot_i, si):
    st = S['cities'][ck]['lots'][lot_i]['store']; s = st['staff'][si]
    if s['skill'] >= 5: return False, 'Already a superstar!'
    cost = 150 * s['skill']
    if not can_afford(S, cost): return False, 'Not enough cash'
    if S['energy'] < 5: return False, 'Too tired. Work out or rest!'
    spend(S, cost, 'other'); S['energy'] -= 5
    s['skill'] += 1; s['wage'] = round(s['wage'] * 1.12); s['morale'] = clamp(s['morale'] + 10, 0, 100)
    return True, f"{s['name']} is now skill {s['skill']}!"


def pep_talk(S, ck, lot_i):
    st = S['cities'][ck]['lots'][lot_i]['store']
    if S['energy'] < 10: return False, 'Too tired for a pep talk'
    S['energy'] -= 10
    for s in st['staff']: s['morale'] = clamp(s['morale'] + 12 + S['confidence'] * 0.1, 0, 100)
    return True, 'Team morale boosted!'


def restock(S, ck, lot_i, pi, qty=None, auto=False):
    st = S['cities'][ck]['lots'][lot_i]['store']; p = st['prods'][pi]
    cap = stock_cap(st); qty = cap - p['stock'] if qty is None else min(qty, cap - p['stock'])
    if qty <= 0: return False, 'Shelves are full'
    unit = unit_cost(S, st, p)
    cost = unit * qty
    if auto and S['budgets']['restock'] and S['week_spend']['restock'] + cost > S['budgets']['restock']: return False, 'Restock budget reached'
    if not can_afford(S, cost):
        qty = int(S['cash'] // unit)
        if qty <= 0: return False, 'Not enough cash'
        cost = unit * qty
    S['cash'] -= cost
    S['week_spend']['restock'] += cost
    p['avg_cost'] = (p['avg_cost'] * p['stock'] + unit * qty) / (p['stock'] + qty)
    p['stock'] += qty
    if not auto:
        S['today']['restocks'] += 1; S['stats']['restocks'] += 1
    return True, f"Restocked {qty} x {p['name']}"


def unit_cost(S, st, p):
    mult = D.SUPPLIERS[st['supplier']][1]
    if st['discount_until'] > S['minute']: mult *= 0.85
    return p['cost'] * mult


def negotiate(S, ck, lot_i, rnd=None):
    rnd = rnd or random.Random(S['minute'])
    st = S['cities'][ck]['lots'][lot_i]['store']
    if S['energy'] < 15: return False, 'Too tired to negotiate'
    S['energy'] -= 15
    chance = 0.35 + S['confidence'] / 160
    if rnd.random() < chance:
        st['discount_until'] = S['minute'] + 7 * MIN_PER_DAY
        S['confidence'] = clamp(S['confidence'] + 3, 0, 100)
        return True, 'Deal! 15% off stock for 7 days'
    return False, "Supplier said no. Build confidence and try again!"


def start_sale(S, ck, lot_i):
    st = S['cities'][ck]['lots'][lot_i]['store']
    if S['energy'] < 10: return False, 'Too tired to run a sale'
    S['energy'] -= 10
    st['sale_until'] = S['minute'] + MIN_PER_DAY
    S['today']['sale'] += 1; S['sale_events'] += 1
    return True, 'Sale is live for 24 hours: 20% off, +60% foot traffic!'


def upgrade(S, ck, lot_i):
    st = S['cities'][ck]['lots'][lot_i]['store']
    if st['level'] >= 3: return False, 'Max level'
    cost = upgrade_cost(st)
    if not can_afford(S, cost): return False, 'Not enough cash'
    spend(S, cost, 'capex'); st['book'] += cost; st['level'] += 1
    return True, f"Upgraded to level {st['level']}!"


def sell_store(S, ck, lot_i):
    lot = S['cities'][ck]['lots'][lot_i]; st = lot['store']
    refund = st['book'] * 0.45 + sum(p['stock'] * p['avg_cost'] * 0.6 for p in st['prods'])
    S['cash'] += refund; lot['store'] = None
    return True, f"Sold for ${refund:,.0f}"


def open_upper(S, ck):
    C = S['cities'][ck]
    cost = D.UPPER_FLOOR_COST * city_def(ck)['rent']
    if C['upper']: return False, 'Already open'
    if not can_afford(S, cost): return False, 'Not enough cash'
    spend(S, cost, 'capex'); C['upper'] = True; C['invest'] += cost
    return True, 'Second floor is open!'


def set_theme(S, ck, theme):
    C = S['cities'][ck]
    if C['theme'] == theme: return False, 'Already using this theme'
    cost = D.THEMES[theme]['cost'] * city_def(ck)['rent']
    if not can_afford(S, cost): return False, 'Not enough cash'
    spend(S, cost, 'capex'); C['theme'] = theme
    return True, f"Redecorated in {D.THEMES[theme]['name']}!"


def place_decor(S, ck, slot, key):
    C = S['cities'][ck]
    name, cost, attract, aff = D.DECOR[key]
    cost *= city_def(ck)['rent']
    if not can_afford(S, cost): return False, 'Not enough cash'
    _drop_decor_value(S, ck, slot)   # replacing: the old piece stops counting as an asset
    spend(S, cost, 'capex'); C['decor'][slot] = key; C['invest'] += cost * 0.5
    return True, f"Placed {name}!"


def _drop_decor_value(S, ck, slot):
    C = S['cities'][ck]; old = C['decor'][slot]
    if old in D.DECOR: C['invest'] = max(0.0, C['invest'] - D.DECOR[old][1] * city_def(ck)['rent'] * 0.5)


def remove_decor(S, ck, slot):
    C = S['cities'][ck]
    if not C['decor'][slot]: return False, 'Nothing here'
    _drop_decor_value(S, ck, slot); C['decor'][slot] = None
    return True, 'Decor removed'


def unlock_city(S, ck):
    c = city_def(ck)
    if ck in S['unlocked']: return False, 'Already unlocked'
    if net_worth(S) < c['unlock_nw']: return False, f"Need ${c['unlock_nw']:,} net worth"
    if not can_afford(S, c['unlock_cost']): return False, 'Not enough cash'
    spend(S, c['unlock_cost'], 'capex'); S['unlocked'].append(ck); S['cities'][ck]['invest'] += c['unlock_cost'] * 0.6
    news(S, f"New city unlocked: {c['name']}! {c['blurb']}", 'pin')
    unlock_achievement(S, 'second_city')
    if len(S['unlocked']) == len(D.CITIES): unlock_achievement(S, 'all_cities')
    return True, f"Welcome to {c['name']}!"


# ---------------------------------------------------------------- demand model
def hour_curve(h):
    if h < OPEN_H or h >= CLOSE_H: return 0.0
    return 0.45 + 0.55 * math.exp(-((h - 13.0) / 2.2) ** 2) + 0.65 * math.exp(-((h - 18.5) / 1.8) ** 2)


def mall_attract(S, ck):
    C = S['cities'][ck]; c = city_def(ck)
    a = 1.0
    for d in C['decor']:
        if d:
            name, cost, att, aff = D.DECOR[d]
            a += att * (1.4 if aff == C['theme'] else 1.0)
    if C['theme'] == c['theme']: a += 0.08
    if S['pet'] and S['pet_fed_day'] >= day(S) - 1: a += 0.03
    a += S['confidence'] / 1000
    n = sum(1 for _ in all_stores(S, ck))
    a *= 1 + min(0.3, 0.03 * n)  # variety
    return a


_EVENT_MEMO = [None, None]


def event_now(S):
    """Current seasonal event (depends only on the day; memoised because every store asks every sim tick). Read-only."""
    d = day(S)
    if _EVENT_MEMO[0] == d: return _EVENT_MEMO[1]
    sn = season(S); sd = season_day(S); res = None
    for (es, start, length, name, boosts, traffic) in D.EVENTS:
        if es == sn and start <= sd < start + length: res = dict(name=name, boosts=boosts, traffic=traffic); break
    _EVENT_MEMO[0] = d; _EVENT_MEMO[1] = res
    return res


def trend_mult(S, stype):
    return 1 + 0.9 * S['trends']['hype'].get(stype, 0.0)


def avg_price_ratio(st):
    return sum(p['price'] / p['base'] for p in st['prods']) / len(st['prods'])


def store_demand(S, ck, st):
    if S['minute'] < st['opened']: return 0.0
    T = D.STORE_TYPES[st['type']]; c = city_def(ck)
    m = T['appeal'] * (1 + 0.25 * (st['level'] - 1)) * c['tastes'].get(st['type'], 1.0)
    m *= D.SEASON_DEMAND[season(S)].get(st['type'], 1.0)
    ev = event_now(S)
    if ev: m *= ev['boosts'].get(st['type'], ev['boosts'].get('*', 1.0))
    m *= trend_mult(S, st['type']) * (1 + st['hype'])
    m *= 0.55 + 0.11 * st['rating']
    m *= 1 + 0.3 * math.log1p(st['marketing'] / 80)
    if st['sale_until'] > S['minute']: m *= 1.6
    pr = avg_price_ratio(st) * (0.8 if st['sale_until'] > S['minute'] else 1.0)
    m *= clamp(1.35 - 0.35 * pr, 0.35, 1.25)
    return m


def visit_rate(S, ck, st, attract=None):
    """expected visits per game hour"""
    c = city_def(ck)
    ev = event_now(S)
    w = D.WEATHER_TRAFFIC.get(S['weather'], 1.0) if ck == S['active_city'] else 1.05
    return BASE_VISITS * c['traffic'] * (attract or mall_attract(S, ck)) * hour_curve(hour(S)) * w * (ev['traffic'] if ev else 1.0) * store_demand(S, ck, st)


def resolve_visit(S, ck, lot_i, rnd, vip=False):
    """A shopper arrives at the store. Returns dict(outcome, spent, sat)."""
    C = S['cities'][ck]; lot = C['lots'][lot_i]; st = lot['store']
    if not st or S['minute'] < st['opened']: return dict(outcome='closed', spent=0, sat=0.5)
    c = city_def(ck); T = st['today']; td = S['today']
    T['visits_h'] += 1
    cap = store_capacity(st)
    if cap <= 0:
        T['lost'] += 1; td['lost'] += 1
        return dict(outcome='nostaff', spent=0, sat=0.1)
    wait = max(0.0, (T['visits_h'] - cap) / max(1.0, cap))
    if wait > 0.6 and rnd.random() < 0.6:
        T['lost'] += 1; td['lost'] += 1; add_rating(st, 0.25, rnd, 'wait')
        return dict(outcome='queue', spent=0, sat=0.2)
    quality = D.SUPPLIERS[st['supplier']][2]
    sale = 0.8 if st['sale_until'] > S['minute'] else 1.0
    budget = 40 * c['wealth'] * rnd.lognormvariate(0, 0.45) * (1.6 if vip else 1.0)
    spent = 0.0; bought = 0; wanted_missing = 0; fair = []
    order = list(range(len(st['prods']))); rnd.shuffle(order)
    for pi in order:
        p = st['prods'][pi]
        interest = 0.55 if pi == order[0] else 0.3
        if rnd.random() > interest + 0.1 * (trend_mult(S, st['type']) - 1): continue
        price = p['price'] * sale
        wtp = p['base'] * quality * rnd.uniform(0.75, 1.5) * (1.1 if st['hype'] > 0.2 else 1.0)
        if p['stock'] <= 0:
            wanted_missing += 1; continue
        if price > budget - spent: continue
        prob = 1 / (1 + math.exp(-(wtp - price) / (0.18 * p['base'])))
        fair.append(clamp(wtp / price, 0.4, 1.6))
        if rnd.random() < prob:
            qty = 2 if (p['base'] < 10 and rnd.random() < 0.35) else 1
            qty = min(qty, p['stock'])
            p['stock'] -= qty; p['sold_today'] += qty
            spent += price * qty; bought += qty
            cogs = p['avg_cost'] * qty
            td['cogs'] += cogs; T['profit'] += price * qty - cogs
            if p['stock'] == 0: td['sellouts'] += 1
    staff_bonus = sum(0.03 for s in st['staff'] if s['trait'] == 'Bubbly')
    morale = sum(s['morale'] for s in st['staff']) / max(1, len(st['staff']))
    sat = 0.55 + 0.25 * (quality - 1) * 2 + staff_bonus + (morale - 60) / 400 + 0.08 * (mall_attract(S, ck) - 1)
    if fair: sat += 0.25 * (sum(fair) / len(fair) - 1)
    if bought: sat += 0.12
    sat -= 0.18 * wanted_missing + 0.35 * wait
    sat = clamp(sat + rnd.uniform(-0.08, 0.08), 0, 1)
    S['cash'] += spent
    td['revenue'] += spent; T['rev'] += spent
    td['customers'] += 1; T['cust'] += 1; S['stats']['total_customers'] += 1
    td['sat_sum'] += sat; T['sat'] += sat
    if sat >= 0.7: td['happy'] += 1
    if bought == 0: T['lost'] += 0
    tax_rate = c['tax']; S['tax_payable'] += spent * tax_rate; td['tax'] += spent * tax_rate
    add_rating(st, sat, rnd, 'missing' if wanted_missing else ('price' if fair and sum(fair) / len(fair) < 0.85 else None))
    if vip:
        if sat >= 0.72:
            st['hype'] += 0.9; S['stats']['viral'] += 1
            news(S, f"An influencer LOVED {D.STORE_TYPES[st['type']]['name']}! The store is going viral.", 'trend')
            unlock_achievement(S, 'viral')
            S['sparkles'] += 5
        else:
            news(S, f"An influencer was not impressed by {D.STORE_TYPES[st['type']]['name']}...", 'emote_sad')
    if spent > 0: outcome = 'love' if sat > 0.78 else 'buy'
    else: outcome = 'missing' if wanted_missing else ('pricey' if fair else 'browse')
    return dict(outcome=outcome, spent=spent, sat=sat)


def add_rating(st, sat, rnd, reason=None):
    stars = 1 + 4 * sat
    st['rating'] = clamp(st['rating'] * 0.985 + stars * 0.015, 1, 5)
    if st['rating'] >= 4.8: pass
    if rnd.random() < 0.06:
        if sat > 0.75: txt = rnd.choice(D.REVIEWS['great'])
        elif sat > 0.45: txt = rnd.choice(D.REVIEWS['ok'])
        else:
            txt = {'missing': 'Sold out of everything', 'price': 'Way too expensive', 'wait': 'Waited forever'}.get(reason) or rnd.choice(D.REVIEWS['bad'])
        st['reviews'].insert(0, [round(stars, 1), txt]); del st['reviews'][8:]


# ---------------------------------------------------------------- simulation loop
class Sim:
    """Drives time. visit_hook(ck, lot_i, vip) may claim a visit for animation (returns True) for the viewed city."""
    def __init__(self, S):
        self.S = S
        self.rnd = random.Random(S['seed'] + S['minute'])
        self.acc = {}
        self.visit_hook = None
        self.events = []   # ui events: ('toast', text, icon) ('dayend', summary) ...

    def emit(self, *ev): self.events.append(ev)

    def advance(self, minutes):
        S = self.S
        while minutes > 0:
            step = min(1.0, minutes); minutes -= step
            self._tick(step)

    def _tick(self, step):
        S = self.S
        prev_h = int(hour(S)); prev_day = day(S)
        S['minute'] += step
        h = hour(S)
        if is_open(S):
            for ck in S['unlocked']:
                att = mall_attract(S, ck)
                for lot_i, lot in enumerate(S['cities'][ck]['lots']):
                    st = lot['store']
                    if not st: continue
                    k = (ck, st['id'])
                    self.acc[k] = self.acc.get(k, 0.0) + visit_rate(S, ck, st, att) * step / 60.0
                    while self.acc[k] >= 1.0:
                        self.acc[k] -= 1.0
                        vip = False
                        if not S['influencer_today'].get(ck) and self.rnd.random() < 0.004:
                            vip = True; S['influencer_today'][ck] = True
                        if not (self.visit_hook and ck == S['active_city'] and self.visit_hook(ck, lot_i, vip)):
                            resolve_visit(S, ck, lot_i, self.rnd, vip)
            S['energy'] = clamp(S['energy'] + step * (3.0 if S['glow_until'] > S['minute'] else 2.2) / 60, 0, 100)
        else:
            S['energy'] = clamp(S['energy'] + step * 6 / 60, 0, 100)
        if int(hour(S)) != prev_h: self._hourly()
        if prev_h < CLOSE_H <= hour(S) and day(S) == prev_day: self._close_day()
        if day(S) != prev_day: self._new_day()

    def _hourly(self):
        S = self.S
        for ck, lot, st in all_stores(S):
            st['today']['visits_h'] = 0
            if S['minute'] < st['opened']: continue
            for pi, p in enumerate(st['prods']):
                if p['auto'] and p['stock'] < stock_cap(st) * 0.3:
                    lot_i = S['cities'][ck]['lots'].index(lot)
                    restock(S, ck, lot_i, pi, auto=True)
            if st['opened'] <= S['minute'] < st['opened'] + 60:
                news(S, f"Grand opening! {D.STORE_TYPES[st['type']]['name']} is now open.", 'sparkle')
                self.emit('toast', f"{D.STORE_TYPES[st['type']]['name']} is open!", 'sparkle', 'levelup')

    def _close_day(self):
        S = self.S; td = S['today']; d = day(S)
        n_stores = 0
        for ck, lot, st in all_stores(S):
            n_stores += 1
            T = D.STORE_TYPES[st['type']]
            wages = sum(s['wage'] for s in st['staff'])
            rent = lot_rent(S, ck, lot)
            util = D.UTILITIES_PER_STORE * city_def(ck)['rent']
            mk = st['marketing'] if (not S['budgets']['marketing'] or S['week_spend']['marketing'] + st['marketing'] <= S['budgets']['marketing']) else 0
            S['week_spend']['marketing'] += mk
            for cat, amt in (('wages', wages), ('rent', rent), ('utilities', util), ('upkeep', T['upkeep']), ('marketing', mk)):
                spend(S, amt, cat)
            st['today']['profit'] -= wages + rent + util + T['upkeep'] + mk
            # staff morale
            load = st['today']['cust'] / max(1.0, store_capacity(st) * (CLOSE_H - OPEN_H))
            for s in st['staff']:
                dm = -10 * max(0, load - 0.75) + 3 - (0 if s['trait'] != 'Steady' else -2)
                s['morale'] = clamp(s['morale'] + dm, 5, 100)
            st['hist'].append([d, round(st['today']['rev']), round(st['today']['profit']), st['today']['cust']])
            del st['hist'][:-28]
            st['hype'] *= 0.6
            if st['rating'] >= 4.8: unlock_achievement(S, 'five_star')
            for p in st['prods']: p['sold_today'] = 0
            st['today'] = dict(rev=0.0, profit=0.0, cust=0, lost=0, sat=0.0, visits_h=0, served_h=0)
        # loans
        for L in list(S['loans']):
            pay = min(L['payment'], L['balance'] * (1 + L['apr'] / 365))
            interest = L['balance'] * L['apr'] / 365
            if S['cash'] >= pay:
                S['cash'] -= pay; td['interest'] += interest; L['balance'] = L['balance'] + interest - pay; L['paid'] += 1
                if L['paid'] % 7 == 0: S['credit'] = clamp(S['credit'] + 3, 300, 850)
            else:
                L['balance'] += interest + 25; L['missed'] += 1; S['credit'] = clamp(S['credit'] - 18, 300, 850)
                td['interest'] += interest + 25
                self.emit('toast', 'Missed a loan payment! Credit score dropped.', 'bank', 'error')
                news(S, 'Missed a loan payment. Late fee charged and credit score dropped.', 'bank')
            if L['balance'] <= 0.5:
                S['loans'].remove(L); unlock_achievement(S, 'debt_free')
                news(S, 'Loan paid off! Your credit score thanks you.', 'bank')
        # savings interest
        si = S['savings'] * 0.0004; S['savings'] += si; td['other'] -= si
        if S['pet']:
            pass
        profit = td['revenue'] - td['cogs'] - td['wages'] - td['rent'] - td['utilities'] - td['upkeep'] - td['marketing'] - td['interest'] - td['tax'] - td['other']
        S['week_profit'] += profit; S['week_revenue'] += td['revenue']
        S['cash'] -= 0  # sales tax is accrued in tax_payable, paid weekly
        summary = dict(td); summary['profit'] = profit; summary['day'] = d; summary['stores'] = n_stores
        summary['avg_sat'] = td['sat_sum'] / max(1, td['customers'])
        S['history'].append(dict(day=d, revenue=round(td['revenue'], 2), cogs=round(td['cogs'], 2), wages=round(td['wages'], 2), rent=round(td['rent'], 2),
                                 utilities=round(td['utilities'] + td['upkeep'], 2), marketing=round(td['marketing'], 2), interest=round(td['interest'], 2),
                                 tax=round(td['tax'], 2), other=round(td['other'], 2), capex=round(td['capex'], 2), profit=round(profit, 2),
                                 cash=round(S['cash'], 2), nw=round(net_worth(S), 2), customers=td['customers']))
        del S['history'][:-112]
        self._check_goals(summary)
        nw = net_worth(S)
        if nw >= 100000: unlock_achievement(S, 'nw_100k')
        if nw >= 1000000: unlock_achievement(S, 'nw_1m')
        if S['cash'] < 0:
            news(S, 'Cash is negative! Take a loan, cut costs or sell a store.', 'bank')
            self.emit('toast', 'Cash is below zero!', 'bank', 'error')
        S['closed_today'] = dict(td)   # what the report saw; anything booked after closing moves to tomorrow's report
        self.emit('dayend', summary)

    def _new_day(self):
        S = self.S; d = day(S)
        old, snap = S['today'], S.get('closed_today')
        S['today'] = fresh_day(S)
        if snap:   # spending/sales between closing and midnight (night builds, training, late shoppers...) were not reported
            for k, v in old.items():
                if isinstance(v, (int, float)) and k in S['today'] and abs(v - snap.get(k, 0)) > 1e-9:
                    S['today'][k] += v - snap.get(k, 0)
        S['closed_today'] = None
        S['influencer_today'] = {}
        S['confidence'] = clamp(S['confidence'] - 3, 0, 100)
        if d % 7 == 0:
            self._weekly()
        if d % D.SEASON_LEN == 0:
            news(S, f"{season(S)} has arrived!", 'flower')
            self.emit('toast', f"Welcome, {season(S)}!", 'flower', 'sparkle')
        roll_weather(S, self.rnd)
        # goals completed at closing but not claimed yet would be thrown away by new_goals: pay them out
        got_s = got_c = 0
        for i, g in enumerate(S['goals']):
            if g.get('done') and not g.get('claimed'):
                got_s += g['reward']['sparkles']; got_c += g['reward']['cash']; claim_goal(S, i)
        if got_s or got_c:
            news(S, f"Unclaimed goal rewards added: +{got_s} sparkles, +${got_c:,}.", 'goals')
            self.emit('toast', f"Goal rewards collected: +{got_s} sparkles, +${got_c:,}", 'goals', 'levelup')
        new_goals(S, self.rnd)
        refresh_candidates(S, self.rnd)
        ev = event_now(S)
        if ev and season_day(S) == next(e[1] for e in D.EVENTS if e[3] == ev['name']):
            news(S, f"{ev['name']} starts today! Big crowds expected.", 'sparkle')
            self.emit('toast', f"{ev['name']} has begun!", 'sparkle', 'levelup')
        # hype progression
        for k in S['trends']['current']:
            S['trends']['hype'][k] = clamp(S['trends']['hype'].get(k, 0) + 0.12, 0, 1)
        for k in list(S['trends']['hype']):
            if k not in S['trends']['current']:
                S['trends']['hype'][k] *= 0.55
                if S['trends']['hype'][k] < 0.03: del S['trends']['hype'][k]

    def _weekly(self):
        S = self.S
        tax = S['tax_payable']
        income_tax = max(0.0, S['week_profit']) * 0.10
        S['cash'] -= tax + income_tax
        # sales tax was already booked as a daily expense when it accrued; income tax is new, so book it now
        # (it shows in the P&L as 'Other' on the day it is paid)
        S['today']['other'] += income_tax
        news(S, f"Weekly taxes paid: ${tax:,.0f} sales tax + ${income_tax:,.0f} income tax.", 'bank')
        S['tax_payable'] = 0.0; S['week_profit'] = 0.0; S['week_revenue'] = 0.0
        S['week_spend'] = dict(marketing=0.0, restock=0.0)
        if not S['loans']: S['credit'] = clamp(S['credit'] + 2, 300, 850)
        roll_trends(S, self.rnd)
        names = ', '.join(D.TRENDS[k] for k in S['trends']['current'])
        news(S, f"New trends this week: {names}!", 'trend')
        self.emit('toast', f"Trending now: {names}", 'trend', 'notify')

    def _check_goals(self, summary):
        S = self.S
        for g in S['goals']:
            if g['done']: continue
            k, n = g['kind'], g['n']
            ok = False
            if k == 'revenue': ok = summary['revenue'] >= n
            elif k == 'customers': ok = summary['happy'] >= n
            elif k == 'workout': ok = summary['workouts'] >= n
            elif k == 'restock': ok = summary['restocks'] >= n
            elif k == 'rating': ok = all(st['rating'] >= n for _, _, st in all_stores(S)) and summary['stores'] > 0
            elif k == 'nosellout': ok = summary['sellouts'] == 0 and summary['stores'] > 0
            elif k == 'marketing': ok = summary['sale'] >= 1
            if ok: g['done'] = True

    # ---- player actions
    def workout(self, key):
        S = self.S
        name, frame, fee, gain = D.WORKOUTS[key]
        owns = any(st['type'] == 'studio' for _, _, st in all_stores(S))
        cost = 0 if owns else fee
        if not can_afford(S, cost): return False, 'Not enough cash'
        if not owns: spend(S, cost, 'other')
        S['energy'] = clamp(S['energy'] + gain['energy'], 0, 100)
        S['confidence'] = clamp(S['confidence'] + gain['confidence'], 0, 100)
        S['glow_until'] = S['minute'] + 6 * 60
        S['today']['workouts'] += 1; S['stats']['workouts'] += 1
        if S['confidence'] >= 100: unlock_achievement(S, 'glow_up')
        self.advance(60)
        return True, f"{name} done! +{gain['energy']} energy, +{gain['confidence']} confidence" + ('' if owns else f" (class fee ${fee})")


def offline_progress(S, real_seconds):
    """Earn a share of recent profits while away (cap 8 real hours)."""
    if real_seconds < 120 or not S['history']: return None
    hrs = min(real_seconds / 3600, 8)
    recent = S['history'][-3:]
    avg = sum(h['revenue'] - h['cogs'] for h in recent) / len(recent)
    gain = max(0.0, avg) * 0.08 * hrs
    if gain < 1: return None
    S['cash'] += gain
    news(S, f"While you were away your stores earned ${gain:,.0f}.", 'coin')
    return gain


# ---------------------------------------------------------------- finance
def inventory_value(S):
    return sum(p['stock'] * p['avg_cost'] for _, _, st in all_stores(S) for p in st['prods'])


def fixed_assets(S):
    return sum(st['book'] for _, _, st in all_stores(S)) + sum(C['invest'] for C in S['cities'].values())


def debt(S): return sum(L['balance'] for L in S['loans'])


def net_worth(S):
    return S['cash'] + S['savings'] + inventory_value(S) + fixed_assets(S) * 0.7 - debt(S) - S['tax_payable']


def balance_sheet(S):
    a = {'Cash': S['cash'], 'Savings': S['savings'], 'Inventory': inventory_value(S), 'Stores & malls': fixed_assets(S) * 0.7}
    l = {'Loans': debt(S), 'Taxes due': S['tax_payable']}
    return a, l, sum(a.values()) - sum(l.values())


def loan_offers(S):
    nw = max(0.0, net_worth(S)); cr = S['credit']
    limit = (15000 + 0.45 * nw) * (cr / 700) - debt(S)
    apr = clamp(0.06 + (760 - cr) / 2000 - S['confidence'] / 4000, 0.04, 0.35)
    out = []
    for frac, term in ((0.25, 28), (0.5, 56), (1.0, 112)):
        amt = round(max(0, limit * frac) / 500) * 500
        if amt >= 1000:
            r = apr / 365; pay = amt * r / (1 - (1 + r) ** -term)
            out.append(dict(amount=amt, apr=apr, term=term, payment=pay))
    return out


def take_loan(S, offer):
    S['loan_id'] += 1
    S['loans'].append(dict(id=S['loan_id'], balance=offer['amount'], apr=offer['apr'], payment=offer['payment'], term=offer['term'], paid=0, missed=0))
    S['cash'] += offer['amount']
    news(S, f"Loan approved: ${offer['amount']:,.0f} at {offer['apr'] * 100:.1f}% APR.", 'bank')
    return True, 'Loan approved!'


def repay_loan(S, loan_id):
    L = next((x for x in S['loans'] if x['id'] == loan_id), None)
    if not L: return False, 'No such loan'
    if not can_afford(S, L['balance']): return False, 'Not enough cash to pay it off'
    S['cash'] -= L['balance']; S['loans'].remove(L)
    # credit only rewards a real repayment history; borrow-and-repay-instantly used to farm +10 per click
    if L['paid'] >= 7: S['credit'] = clamp(S['credit'] + 10, 300, 850)
    unlock_achievement(S, 'debt_free')
    return True, 'Loan paid off early!'


def deposit(S, amt):
    amt = min(amt, S['cash'])
    if amt <= 0: return False, 'Nothing to deposit'
    S['cash'] -= amt; S['savings'] += amt; return True, f"Saved ${amt:,.0f}"


def withdraw(S, amt):
    amt = min(amt, S['savings'])
    if amt <= 0: return False, 'Savings are empty'
    S['savings'] -= amt; S['cash'] += amt; return True, f"Withdrew ${amt:,.0f}"


def buy_trend_report(S):
    cost = 300 + 0.002 * max(0, net_worth(S))
    if not can_afford(S, cost): return False, 'Not enough cash'
    spend(S, cost, 'other'); S['trends']['report_until'] = day(S) + 7
    return True, 'Trend report unlocked for this week'


def trend_report_cost(S): return 300 + 0.002 * max(0, net_worth(S))


# ---------------------------------------------------------------- trends, weather, goals, achievements
def roll_trends(S, rnd, initial=False):
    keys = list(D.TRENDS)
    if initial:
        S['trends']['current'] = rnd.sample(keys, 2)
        for k in S['trends']['current']: S['trends']['hype'][k] = 0.35
    else:
        S['trends']['current'] = S['trends']['next'] or rnd.sample(keys, 2)
    rest = [k for k in keys if k not in S['trends']['current']]
    S['trends']['next'] = rnd.sample(rest, 2)


def roll_weather(S, rnd):
    w = D.WEATHER[city_def(S['active_city'])['weather']].copy()
    if season(S) == 'Winter' and 'snow' not in w: w['snow'] = 0.25; w.pop('rain', None)
    if season(S) != 'Winter' and 'snow' in w and city_def(S['active_city'])['key'] != 'aurora': w['rain'] = w.pop('snow')
    r = rnd.random(); acc = 0
    for k, p in w.items():
        acc += p
        if r <= acc / sum(w.values()): S['weather'] = k; return
    S['weather'] = list(w)[0]


def new_goals(S, rnd):
    n_st = sum(1 for _ in all_stores(S))
    tier = min(4, n_st // 2)
    picks = rnd.sample(D.GOAL_TEMPLATES, 3)
    S['goals'] = []
    for kind, text, ns in picks:
        n = ns[min(tier, len(ns) - 1)]
        reward = dict(sparkles=5 + tier * 2, cash=round(150 * (1 + tier) * city_def(S['active_city'])['wealth']))
        S['goals'].append(dict(kind=kind, n=n, text=text.format(n=f"{n:,}"), done=False, claimed=False, reward=reward))


def claim_goal(S, i):
    g = S['goals'][i]
    if not g['done'] or g['claimed']: return False, 'Not ready'
    g['claimed'] = True; S['sparkles'] += g['reward']['sparkles']; S['cash'] += g['reward']['cash']
    return True, f"+{g['reward']['sparkles']} sparkles, +${g['reward']['cash']}"


def unlock_achievement(S, key):
    if key in S['achievements']: return
    S['achievements'].append(key); S['sparkles'] += 10
    news(S, f"Achievement unlocked: {D.ACHIEVEMENTS[key][0]}! (+10 sparkles)", 'star')


# ---------------------------------------------------------------- wardrobe & pets
def wardrobe_price(S, cat, opt):
    price, store = D.WARDROBE[cat][opt]
    if store and any(st['type'] == store for _, _, st in all_stores(S)): price //= 2
    return price


def buy_wardrobe(S, cat, opt):
    if opt in S['owned'][cat]: return True, 'Owned'
    price = wardrobe_price(S, cat, opt)
    if S['sparkles'] < price: return False, f'Need {price} sparkles'
    S['sparkles'] -= price; S['owned'][cat].append(opt); return True, 'Added to your wardrobe!'


def adopt_pet(S, key):
    name, cost = D.PETS[key]
    if key in S['pets_owned']: S['pet'] = key; return True, f'{name} is following you'
    if not any(st['type'] == 'catcafe' for _, _, st in all_stores(S)) and cost > 0:
        cost = int(cost * 1.5)
    if not can_afford(S, cost): return False, 'Not enough cash'
    spend(S, cost, 'other'); S['pets_owned'].append(key); S['pet'] = key; S['pet_fed_day'] = day(S)
    unlock_achievement(S, 'pet')
    return True, f'You adopted {name}!'


def feed_pet(S):
    if not S['pet']: return False, 'No pet yet'
    if S['pet_fed_day'] == day(S): return False, 'Already fed today'
    if not can_afford(S, 12): return False, 'Not enough cash'
    spend(S, 12, 'other'); S['pet_fed_day'] = day(S); S['confidence'] = clamp(S['confidence'] + 4, 0, 100)
    return True, 'Yum! Your pet is happy (+4 confidence)'


# ---------------------------------------------------------------- save migration
def migrate(S):
    v = S.get('version', 1)
    base = new_game(S.get('mall_name', 'Glow Mall'), seed=1)
    for k, val in base.items():
        if k not in S: S[k] = val
        elif isinstance(val, dict) and isinstance(S[k], dict) and k != 'cities':
            _fill(S[k], val)     # nested settings/stats/owned/budgets... added in later versions
    for ck, C in base['cities'].items():
        if ck not in S['cities']: S['cities'][ck] = C
        else:
            _fill(S['cities'][ck], C)
            dec = S['cities'][ck]['decor']; dec.extend([None] * (len(C['decor']) - len(dec)))
    tmpl = make_store(base, 'boba', 'rosewood'); ptmpl = tmpl['prods'][0]
    for _, _, st in all_stores(S):
        _fill(st, tmpl)
        for p in st['prods']: _fill(p, ptmpl)
    for i, g in enumerate(S['goals']): _fill(g, dict(done=False, claimed=False, reward=dict(sparkles=0, cash=0)))
    S['version'] = SAVE_VERSION
    return S


def _fill(dst, src):
    """add keys missing from dst (recursively for dicts) without touching existing values"""
    for k, v in src.items():
        if k not in dst: dst[k] = copy.deepcopy(v)
        elif isinstance(v, dict) and isinstance(dst[k], dict): _fill(dst[k], v)
