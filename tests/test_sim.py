"""Economy + finance + save tests.  Run:  python -m pytest -q"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from game import sim as G, data as D
from game.platform_io import encode_save, decode_save


def fresh():
    S = G.new_game(seed=42); return S, G.Sim(S)


def test_new_game_is_json_serialisable():
    S, _ = fresh()
    assert json.loads(json.dumps(S))['cash'] == 25000


def test_build_store_costs_money_and_needs_cash():
    S, _ = fresh()
    cost = G.build_cost(S, 'rosewood', 'boba')
    ok, _ = G.build_store(S, 'rosewood', 0, 'boba')
    assert ok and abs(S['cash'] - (25000 - cost)) < 1e-6
    S['cash'] = 10
    ok, msg = G.build_store(S, 'rosewood', 1, 'perfume')
    assert not ok and 'cash' in msg.lower()


def test_upper_floor_locked_until_opened():
    S, _ = fresh(); n = G.city_def('rosewood')['lots']
    assert not G.build_store(S, 'rosewood', n, 'boba')[0]
    S['cash'] = 1e6; G.open_upper(S, 'rosewood')
    assert G.build_store(S, 'rosewood', n, 'boba')[0]


def test_store_earns_and_day_closes_with_report():
    S, sim = fresh()
    G.build_store(S, 'rosewood', 0, 'boba')
    sim.advance(16 * 60)
    ends = [e for e in sim.events if e[0] == 'dayend']
    assert ends and ends[0][1]['revenue'] > 0 and S['history'][-1]['customers'] > 0


def test_restock_respects_capacity_and_average_cost():
    S, _ = fresh(); G.build_store(S, 'rosewood', 0, 'boba')
    st = S['cities']['rosewood']['lots'][0]['store']; p = st['prods'][0]
    p['stock'] = 0; ok, _ = G.restock(S, 'rosewood', 0, 0)
    assert ok and p['stock'] == G.stock_cap(st)
    assert not G.restock(S, 'rosewood', 0, 0)[0]


def test_loan_lifecycle_and_credit():
    S, sim = fresh()
    offer = G.loan_offers(S)[0]
    cash0 = S['cash']; G.take_loan(S, offer)
    assert S['cash'] == cash0 + offer['amount'] and G.debt(S) == offer['amount']
    assert G.repay_loan(S, S['loans'][0]['id'])[0] and not S['loans']
    assert 'debt_free' in S['achievements']


def test_balance_sheet_matches_net_worth():
    S, sim = fresh(); G.build_store(S, 'rosewood', 0, 'boba'); sim.advance(2 * 1440)
    a, l, eq = G.balance_sheet(S)
    assert abs(eq - G.net_worth(S)) < 1e-6


def test_weekly_taxes_and_trends_rotate():
    S, sim = fresh(); G.build_store(S, 'rosewood', 0, 'boba')
    before = list(S['trends']['current'])
    sim.advance(7 * 1440)
    assert S['tax_payable'] < 1e-6 or G.day(S) % 7 != 0
    assert S['trends']['current'] != before


def test_save_code_roundtrip_and_migration():
    S, sim = fresh(); G.build_store(S, 'rosewood', 0, 'nails'); sim.advance(600)
    S2 = decode_save(encode_save(S))
    assert S2 == json.loads(json.dumps(S))
    del S2['budgets']; S2['version'] = 1
    S3 = G.migrate(S2)
    assert S3['version'] == G.SAVE_VERSION and 'budgets' in S3


def test_offline_progress_is_capped():
    S, sim = fresh(); G.build_store(S, 'rosewood', 0, 'boba'); sim.advance(1440 * 3)
    cash = S['cash']; g1 = G.offline_progress(S, 8 * 3600)
    S['cash'] = cash; g2 = G.offline_progress(S, 80 * 3600)
    assert g1 and abs(g1 - g2) < 1e-6


def test_wardrobe_and_pet():
    S, _ = fresh(); S['sparkles'] = 100; S['cash'] = 5000
    assert G.buy_wardrobe(S, 'top', 'dress')[0] and 'dress' in S['owned']['top']
    assert G.adopt_pet(S, 'bunny')[0] and S['pet'] == 'bunny'


def test_economy_grows_over_a_month():
    from tests.bot import play
    S, log = play(30, verbose=False)
    assert G.net_worth(S) > 60000 and len(log) >= 29
