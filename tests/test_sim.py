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


# ---------------------------------------------------------------- regression tests (QA pass)
def test_unclaimed_goals_are_paid_out_not_lost_at_midnight():
    S, sim = fresh(); G.build_store(S, 'rosewood', 0, 'boba')
    S['goals'][0].update(kind='revenue', n=1, done=False, claimed=False)
    sim.advance(G.CLOSE_H * 60 - S['minute'] + 1)          # closing: goal checked
    assert S['goals'][0]['done'] and not S['goals'][0]['claimed']
    sp, rw = S['sparkles'], S['goals'][0]['reward']['sparkles']
    sim.advance(3 * 60)                                      # past midnight: new goals rolled
    assert S['sparkles'] >= sp + rw


def test_instant_borrow_and_repay_does_not_farm_credit():
    S, _ = fresh(); c0 = S['credit']
    for _ in range(10):
        G.take_loan(S, G.loan_offers(S)[0]); G.repay_loan(S, S['loans'][-1]['id'])
    assert S['credit'] == c0


def test_weekly_income_tax_is_in_the_profit_and_loss():
    S, sim = fresh(); G.build_store(S, 'rosewood', 0, 'boba'); G.build_store(S, 'rosewood', 1, 'nails')
    sim.advance(6 * 1440 + 23 * 60 - S['minute'])
    income_tax = max(0.0, S['week_profit']) * 0.10
    assert income_tax > 0
    sim.advance(120)                                         # day 7 starts: taxes paid
    assert abs(S['today']['other'] - income_tax) < 1e-6


def test_migrate_fills_nested_keys_of_old_saves():
    S, sim = fresh(); G.build_store(S, 'rosewood', 0, 'boba'); sim.advance(600)
    old = json.loads(json.dumps(S)); old['version'] = 1
    del old['settings']['quality']; del old['today']['sellouts']; del old['stats']['restocks']
    st = old['cities']['rosewood']['lots'][0]['store']; del st['discount_until']; del st['prods'][0]['auto']
    old['cities']['rosewood']['decor'] = old['cities']['rosewood']['decor'][:2]
    M = G.migrate(old); sim2 = G.Sim(M)
    assert M['settings']['quality'] == 'auto' and 'sellouts' in M['today'] and M['stats']['restocks'] == 0
    st = M['cities']['rosewood']['lots'][0]['store']
    assert st['discount_until'] == -1 and st['prods'][0]['auto'] is True
    assert len(M['cities']['rosewood']['decor']) == G.city_def('rosewood')['lots'] + 2
    sim2.advance(1440)                                       # runs a full day on the migrated save
    G.restock(M, 'rosewood', 0, 0)


def test_removed_or_replaced_decor_stops_counting_as_an_asset():
    S, _ = fresh(); inv0 = S['cities']['rosewood']['invest']
    assert G.place_decor(S, 'rosewood', 1, 'fountain')[0]
    assert G.place_decor(S, 'rosewood', 1, 'plant')[0]
    assert abs(S['cities']['rosewood']['invest'] - inv0 - D.DECOR['plant'][1] * 0.5) < 1e-6
    assert G.remove_decor(S, 'rosewood', 1)[0]
    assert abs(S['cities']['rosewood']['invest'] - inv0) < 1e-6 and S['cities']['rosewood']['decor'][1] is None


def test_loading_a_save_rebinds_audio_settings():
    from types import SimpleNamespace as NS
    from game import panels
    S, sim = fresh()
    app = NS(S=S, sim=sim, world=NS(bg=1, agents=[1]), audio=NS(settings=S['settings']), sel_lot=3, decor_slot=2, focus_floor=1, panel='store')
    new = G.new_game(seed=7); new['settings']['music'] = 0.0
    panels.swap_state(app, new)
    assert app.audio.settings is app.S['settings'] and app.audio.settings['music'] == 0.0
    assert app.S is S and app.panel is None and app.sel_lot is None and not app.world.agents


def test_spending_after_closing_shows_up_in_the_next_report():
    S, sim = fresh(); G.build_store(S, 'rosewood', 0, 'boba')
    sim.advance(G.CLOSE_H * 60 + 30 - S['minute'])          # 22:30, day already reported
    cash = S['cash']; ok, _ = G.build_store(S, 'rosewood', 1, 'bakery'); cost = cash - S['cash']
    assert ok
    sim.advance(1440)                                         # next day's close
    assert abs(S['history'][-1]['capex'] - cost) < 0.01
    assert abs(sum(h['capex'] for h in S['history']) - cost - G.build_cost(S, 'rosewood', 'boba')) < 0.02
