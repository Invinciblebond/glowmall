"""Simple greedy bot to balance the economy."""
import sys, time, random
sys.path.insert(0, '.')
from game import sim as G, data as D

def play(days=60, verbose=True, seed=1, strategy='greedy'):
    S = G.new_game(seed=seed); sim = G.Sim(S); rnd = random.Random(seed)
    order = ['boba', 'bakery', 'stationery', 'florist', 'blindbox', 'nails', 'books', 'skincare']
    log = []
    while G.day(S) < days:
        sim.advance(60)
        if G.hour(S) == 10 or True:
            # build when cash allows
            for ck in S['unlocked']:
                C = S['cities'][ck]
                for li, lot in enumerate(C['lots']):
                    if lot['store'] is None and (lot['floor'] == 0 or C['upper']):
                        tp = order[len([1 for _ in G.all_stores(S)]) % len(order)]
                        if S['cash'] > G.build_cost(S, ck, tp) + 6000:
                            G.build_store(S, ck, li, tp)
                if not C['upper'] and all(l['store'] for l in C['lots'] if l['floor'] == 0) and S['cash'] > 30000:
                    G.open_upper(S, ck)
            for c in D.CITIES:
                if c['key'] not in S['unlocked'] and G.net_worth(S) >= c['unlock_nw'] and S['cash'] > c['unlock_cost'] + 20000:
                    G.unlock_city(S, c['key']); S['active_city'] = c['key']
            # hire to 2 staff
            for ck, lot, st in G.all_stores(S):
                if len(st['staff']) < 2 and S['candidates']:
                    li = S['cities'][ck]['lots'].index(lot); G.hire(S, ck, li, 0)
        for ev in sim.events:
            if ev[0] == 'dayend':
                s = ev[1]
                log.append(s)
                if verbose and s['day'] % 5 == 0:
                    print(f"day {s['day']:3d} stores {s['stores']:2d} rev {s['revenue']:8.0f} profit {s['profit']:8.0f} cust {s['customers']:4d} sat {s['avg_sat']:.2f} lost {s['lost']:3d} cash {S['cash']:9.0f} nw {G.net_worth(S):9.0f} cities {len(S['unlocked'])}")
        sim.events.clear()
    return S, log

if __name__ == '__main__':
    t = time.time(); S, log = play(int(sys.argv[1]) if len(sys.argv) > 1 else 60)
    print('time', round(time.time() - t, 1), 's')
    for ck, lot, st in G.all_stores(S):
        print(ck, st['type'], 'lvl', st['level'], 'rating', round(st['rating'], 2), 'staff', len(st['staff']), [p['stock'] for p in st['prods']], st['hist'][-1] if st['hist'] else None)
