"""Tests du portage de nuit sur données inventées. Depuis la racine : venv/bin/python tests/test_night_study.py"""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import night_study as ns

NAN = float("nan")


def frame(values, start="2024-01-29", columns=("A", "B")):
    index = pd.bdate_range(start, periods=len(values))
    return pd.DataFrame(values, index=index, columns=list(columns)[:len(values[0])], dtype=float)


class Returns(unittest.TestCase):
    def test_night_and_day_split_the_close_to_close_return(self):
        open_, close = frame([[10.0], [11.0], [12.0]]), frame([[10.5], [12.1], [11.4]])
        night, day = ns.night_day(open_, close)
        self.assertTrue(np.isnan(night.iloc[0, 0]))
        self.assertAlmostEqual(night.iloc[1, 0], 11.0 / 10.5 - 1)
        self.assertAlmostEqual(day.iloc[1, 0], 0.10)
        self.assertAlmostEqual((1 + night.iloc[2, 0]) * (1 + day.iloc[2, 0]), 11.4 / 12.1)

    def test_night_is_missing_after_a_session_without_close(self):
        night, _ = ns.night_day(frame([[10.0], [NAN], [12.0]]), frame([[10.0], [NAN], [12.0]]))
        self.assertTrue(np.isnan(night.iloc[2, 0]))

    def test_executed_night_sells_at_the_next_open(self):
        open_, close = frame([[10.0], [11.0], [12.0]]), frame([[10.5], [12.1], [11.4]])
        executed = ns.executed_night(open_, close)
        self.assertTrue(np.isnan(executed.iloc[0, 0]))
        self.assertAlmostEqual(executed.iloc[1, 0], 11.0 / 10.5 - 1)
        self.assertAlmostEqual(executed.iloc[2, 0], 12.0 / 12.1 - 1)

    def test_executed_night_without_open_sells_at_the_first_later_price(self):
        open_ = frame([[10.0, 10.0], [NAN, NAN], [12.0, 12.0]])
        close = frame([[10.0, 10.0], [11.0, NAN], [12.5, 12.5]])
        executed = ns.executed_night(open_, close)
        self.assertAlmostEqual(executed.iloc[1, 0], 0.10)           # A : vendu à la clôture du jour
        self.assertAlmostEqual(executed.iloc[1, 1], 0.20)           # B : vendu à l'ouverture d'après
        self.assertTrue(np.isnan(executed.iloc[2, 1]))              # B : pas d'achat sans clôture la veille

    def test_a_purchase_before_delisting_gets_the_exit_return(self):
        open_ = frame([[10.0, 10.0], [10.0, 10.0], [NAN, 10.0], [NAN, 10.0]])
        close = frame([[10.0, 10.0], [10.0, 10.0], [NAN, 10.0], [NAN, 10.0]])
        exits = pd.Series({"A": -1.0, "B": NAN})
        executed = ns.executed_night(open_, close, exits)
        self.assertEqual(executed.iloc[2, 0], -1.0)                  # dernier achat de A : tout est perdu
        self.assertTrue(np.isnan(executed.iloc[3, 0]))               # plus d'achat ensuite
        self.assertAlmostEqual(executed.iloc[3, 1], 0.0)
        self.assertTrue(np.isnan(ns.executed_night(open_, close).iloc[2, 0]))   # sans rendement de sortie : non compté

    def test_a_deferred_gain_across_a_suspect_session_is_cancelled(self):
        open_ = frame([[10.0, 10.0], [NAN, NAN], [20.0, 5.0]])
        close = frame([[10.0, 10.0], [NAN, NAN], [10.0, 5.0]])
        suspect = pd.DataFrame([[False, False], [True, True], [False, False]], index=open_.index, columns=["A", "B"])
        self.assertAlmostEqual(ns.executed_night(open_, close).iloc[1, 0], 1.0)             # sans le flag : +100 %
        capped = ns.executed_night(open_, close, suspect=suspect)
        self.assertEqual(capped.iloc[1, 0], 0.0)                                             # gain annulé
        self.assertAlmostEqual(capped.iloc[1, 1], -0.5)                                      # perte gardée
        quiet = ns.executed_night(open_, close, suspect=suspect & False)
        self.assertAlmostEqual(quiet.iloc[1, 0], 1.0)                                        # simple trou : gain gardé

    def test_close_to_close_handles_gaps_and_exits(self):
        close = frame([[10.0, 10.0], [11.0, NAN], [NAN, 12.0], [NAN, 12.0]])
        total = ns.close_to_close(close, pd.Series({"A": -0.5, "B": NAN}))
        np.testing.assert_allclose(total.A.to_numpy()[1:], [0.10, -0.5, 0.0])
        np.testing.assert_allclose(total.B.to_numpy()[1:], [0.0, 0.20, 0.0])


class Baskets(unittest.TestCase):
    def setUp(self):
        self.dates = pd.bdate_range("2024-01-29", "2024-03-05")
        self.score = pd.DataFrame({"A": 1.0, "B": 2.0, "C": 3.0}, index=self.dates)
        self.eligible = pd.DataFrame(True, index=self.dates, columns=list("ABC"))

    def test_basket_uses_the_last_session_of_the_previous_month(self):
        members = ns.monthly_members(self.score, self.eligible, ns.top_n(1))
        self.assertFalse(members.loc[:"2024-01-31"].any().any())     # aucun mois précédent
        self.assertTrue(members.loc["2024-02-01":"2024-02-29", "C"].all())
        self.assertEqual(int(members.loc["2024-02-01":"2024-02-29"].sum().sum()), 21)

    def test_data_after_the_formation_session_change_nothing(self):
        before = ns.monthly_members(self.score, self.eligible, ns.top_n(1))
        changed = self.score.copy()
        changed.loc["2024-02-01":, "A"] = 99.0                        # après la formation de février
        after = ns.monthly_members(changed, self.eligible, ns.top_n(1))
        pd.testing.assert_frame_equal(before.loc[:"2024-02-29"], after.loc[:"2024-02-29"])
        self.assertTrue(after.loc["2024-03-01":, "A"].all())          # visible seulement au panier de mars

    def test_eligibility_and_ties(self):
        eligible = self.eligible.copy()
        eligible.loc["2024-01-31", "C"] = False
        members = ns.monthly_members(self.score, eligible, ns.top_n(1))
        self.assertTrue(members.loc["2024-02-01", "B"])
        tied = pd.DataFrame(1.0, index=self.dates, columns=list("CAB"))
        members = ns.monthly_members(tied, self.eligible[list("CAB")], ns.top_n(2))
        self.assertEqual(sorted(members.columns[members.loc["2024-02-01"]]), ["A", "B"])

    def test_quantile_groups(self):
        values = pd.Series(range(10), index=list("abcdefghij"), dtype=float)
        self.assertEqual(ns.quantile(0.8, 1.0)(values), ["i", "j"])
        self.assertEqual(ns.quantile(0.0, 0.2)(values), ["a", "b"])

    def test_scores_and_baskets_do_not_read_the_future(self):
        rng = np.random.default_rng(0)
        dates = pd.bdate_range("2023-01-02", periods=260)
        close = pd.DataFrame(100 * np.exp(rng.normal(0, 0.02, (260, 6)).cumsum(axis=0)), index=dates, columns=list("ABCDEF"))
        open_ = close.shift(1) * np.exp(rng.normal(0, 0.01, (260, 6)))
        eligible = pd.DataFrame(True, index=dates, columns=close.columns)

        def baskets(o, c):
            night, _ = ns.night_day(o, c)
            return (ns.monthly_members(ns.volatility_score(c), eligible.loc[c.index], ns.top_n(2)),
                    ns.monthly_members(ns.past_night_score(night), eligible.loc[c.index], ns.top_n(2)))
        cut = dates[180]
        full, short = baskets(open_, close), baskets(open_.loc[:cut], close.loc[:cut])
        for whole, truncated in zip(full, short):
            pd.testing.assert_frame_equal(whole.loc[:cut], truncated)


class News(unittest.TestCase):
    def test_an_article_counts_for_the_first_session_closing_after_it(self):
        dates = pd.DatetimeIndex(["2018-01-02", "2018-01-03", "2018-01-04"])
        closes = pd.DatetimeIndex(["2018-01-03 21:00", "2018-01-04 21:00"], tz="UTC")     # le 2 n'est pas couvert
        articles = pd.DataFrame({"id": [1, 2, 3, 4], "available_at": pd.to_datetime(
            ["2018-01-03 20:59", "2018-01-03 21:01", "2018-01-04 22:00", "2018-01-03 15:00"], utc=True)})
        links = pd.DataFrame({"id": [1, 2, 3, 4, 4, 1], "security_id": ["A", "A", "A", "B", "B", "A"],
                              "conflict": [False, False, False, False, False, True]})
        counts = ns.news_counts(articles, links, closes, dates, pd.Index(["A", "B", "C"]))
        self.assertTrue(counts.loc["2018-01-02"].isna().all())
        self.assertEqual(counts.loc["2018-01-03"].tolist(), [1.0, 1.0, 0.0])      # doublon de B compté une fois
        self.assertEqual(counts.loc["2018-01-04"].tolist(), [1.0, 0.0, 0.0])      # l'article d'après clôture du 4 est hors champ

    def test_news_score_needs_twenty_covered_sessions(self):
        dates = pd.bdate_range("2018-01-02", periods=25)
        counts = pd.DataFrame({"A": 1.0}, index=dates)
        counts.iloc[0] = NAN
        score = ns.news_score(counts)
        self.assertTrue(score.iloc[:20].isna().all().all())
        self.assertEqual(score.iloc[20, 0], 20.0)


class Portfolios(unittest.TestCase):
    def test_leg_uses_the_basket_of_the_previous_session(self):
        leg = frame([[0.50, 0.50], [0.01, 0.03], [0.02, NAN]])
        members = pd.DataFrame([[True, True], [True, True], [False, False]], index=leg.index, columns=["A", "B"])
        returns = ns.leg_returns(leg, members)
        self.assertEqual(returns.iloc[0], 0.0)                         # pas de panier la veille
        self.assertAlmostEqual(returns.iloc[1], 0.02)
        self.assertAlmostEqual(returns.iloc[2], 0.02)                  # B sans prix : A seul
        self.assertAlmostEqual(ns.leg_returns(leg, members, slots=4).iloc[1], 0.01)       # deux places en liquidités
        self.assertAlmostEqual(ns.leg_returns(leg, members, slots=2).iloc[2], 0.01)

    def test_costs_are_paid_on_both_sides(self):
        leg = frame([[0.0], [0.01]], columns=("A",))
        members = pd.DataFrame(True, index=leg.index, columns=["A"])
        net = ns.leg_returns(leg, members, buy_cost=0.0002, sell_cost=0.0001).iloc[1]
        self.assertAlmostEqual(net, 1.01 * (1 - 0.0001) / (1 + 0.0002) - 1)

    def test_night_account_matches_the_simple_formula_when_every_sale_is_at_the_open(self):
        rng = np.random.default_rng(3)
        dates = pd.bdate_range("2023-01-02", periods=120)
        close = pd.DataFrame(50 * np.exp(rng.normal(0, 0.02, (120, 5)).cumsum(axis=0)), index=dates, columns=list("ABCDE"))
        open_ = close.shift(1) * np.exp(rng.normal(0, 0.01, (120, 5)))
        open_.iloc[40, 2] = NAN                                         # vente à la clôture du jour : même date
        close.iloc[59:61, 3] = NAN                                      # deux soirs sans achat possible
        open_.iloc[60, 3] = NAN
        members = ns.monthly_members(ns.volatility_score(close.ffill()), close.notna() | True, ns.top_n(3))
        members.iloc[:25, :3] = True
        for slots in (3, None):
            simple = ns.leg_returns(ns.executed_night(open_, close), members, slots, 0.0002, 0.0001)
            account = ns.night_account(open_, close, members, slots=slots, buy_cost=0.0002, sell_cost=0.0001)
            np.testing.assert_allclose(account.to_numpy()[:-1], simple.to_numpy()[:-1], atol=1e-12)

    def test_a_blocked_position_keeps_its_money_until_it_is_sold(self):
        # A achetée à 10, deux séances sans aucun prix, reprise à 20 ; le panier passe à B dès la deuxième séance.
        open_ = frame([[10.0, 10.0], [NAN, 10.0], [NAN, 10.0], [20.0, 12.0], [20.0, 12.0]])
        close = frame([[10.0, 10.0], [NAN, 10.0], [NAN, 12.0], [20.0, 12.0], [20.0, 12.0]])
        members = pd.DataFrame([[True, False], [False, True], [False, True], [False, True], [False, False]],
                               index=open_.index, columns=["A", "B"])
        account = ns.night_account(open_, close, members, slots=1)
        # Séances 1 et 2 : rien n'est vendu, donc aucun gain et aucun achat de B ; A se vend à 20 à la séance 3.
        np.testing.assert_allclose(account.to_numpy(), [0.0, 0.0, 0.0, 1.0, 0.0])
        down = ns.night_account(open_.replace(20.0, 5.0), close.replace(20.0, 5.0), members, slots=1)
        np.testing.assert_allclose(down.to_numpy(), [0.0, 0.0, 0.0, -0.5, 0.0])
        self.assertAlmostEqual(ns.executed_night(open_, close).iloc[1, 0], 1.0)   # l'ancienne formule datait le gain trop tôt

    def test_night_account_buys_only_with_available_cash(self):
        open_ = frame([[10.0, 10.0], [NAN, 11.0], [10.0, 11.0]])
        close = frame([[10.0, 10.0], [NAN, 10.0], [10.0, 10.0]])
        members = pd.DataFrame(True, index=open_.index, columns=["A", "B"])
        account = ns.night_account(open_, close, members, slots=2)
        # Séance 1 : A bloquée (moitié du capital), B gagne 10 % sur l'autre moitié. Le soir, B reçoit la moitié du
        # capital (1,05 / 2), que les liquidités couvrent ; séance 2 : B gagne 10 % sur 0,525, A se vend à son prix.
        np.testing.assert_allclose(account.to_numpy(), [0.0, 0.05, 0.525 * 0.10 / 1.05])

    def test_night_account_cancels_a_gain_across_a_suspect_session(self):
        open_ = frame([[10.0, 10.0], [NAN, NAN], [20.0, 5.0]])
        close = frame([[10.0, 10.0], [NAN, NAN], [10.0, 5.0]])
        suspect = pd.DataFrame([[False, False], [True, True], [False, False]], index=open_.index, columns=["A", "B"])
        members = pd.DataFrame([[True, True], [False, False], [False, False]], index=open_.index, columns=["A", "B"])
        account = ns.night_account(open_, close, members, suspect=suspect, slots=2)
        np.testing.assert_allclose(account.to_numpy(), [0.0, 0.0, 0.5 * 0.0 + 0.5 * -0.5])   # gain de A annulé, perte de B gardée
        free = ns.night_account(open_, close, members, slots=2)
        np.testing.assert_allclose(free.to_numpy(), [0.0, 0.0, 0.5 * 1.0 + 0.5 * -0.5])

    def test_night_account_settles_a_delisted_security_at_its_exit_return(self):
        open_ = frame([[10.0, 10.0], [NAN, 10.0], [NAN, 10.0]])
        close = frame([[10.0, 10.0], [NAN, 10.0], [NAN, 10.0]])
        members = pd.DataFrame(True, index=open_.index, columns=["A", "B"])
        account = ns.night_account(open_, close, members, exit_return=pd.Series({"A": -1.0, "B": NAN}), slots=2,
                                   buy_cost=0.001, sell_cost=0.001)
        self.assertAlmostEqual(account.iloc[1], 0.5 * -1.0 + 0.5 * (0.999 / 1.001 - 1))      # A perdue, sans frais de vente
        unknown = ns.night_account(open_, close, members, slots=2)
        self.assertAlmostEqual(unknown.iloc[1], 0.0)                                         # sortie inconnue : immobilisée

    def test_basket_account_drifts_then_rebalances_with_exact_fees(self):
        close = frame([[10.0, 10.0], [11.0, 10.0], [11.0, 10.0], [13.2, 10.0]])
        members = pd.DataFrame([[True, True], [True, True], [True, False], [True, False]], index=close.index, columns=["A", "B"])
        held = ns.basket_account(close, members, cost=0.001)
        first = 1 / 1.001                                               # tout est investi, frais payés sur les achats
        value = first * np.array([0.55, 0.50])                          # après +10 % sur A
        wealth = value.sum()
        target = (wealth + 0.001 * (value[0] - value[1])) / 1.001       # vendre B, racheter A, frais des deux côtés
        self.assertAlmostEqual(target + 0.001 * ((target - value[0]) + value[1]), wealth)
        np.testing.assert_allclose(held.to_numpy(), [first - 1, 0.05, target / wealth - 1, 0.20], atol=1e-12)

    def test_basket_account_cannot_sell_without_a_price(self):
        close = frame([[10.0, 10.0], [NAN, 10.0], [NAN, 12.0], [20.0, 12.0], [20.0, 12.0]])
        members = pd.DataFrame([[True, False], [False, True], [False, True], [False, True], [False, False]],
                               index=close.index, columns=["A", "B"])
        held = ns.basket_account(close, members, slots=1)
        # A ne peut pas être vendue à la séance 1 : elle est gardée, B n'est pas achetée, la reprise à 20 est encaissée.
        np.testing.assert_allclose(held.to_numpy(), [0.0, 0.0, 0.0, 1.0, 0.0])

    def test_basket_account_settles_a_delisted_security(self):
        close = frame([[10.0, 10.0], [NAN, 11.0], [NAN, 11.0]])
        members = pd.DataFrame(True, index=close.index, columns=["A", "B"])
        held = ns.basket_account(close, members, exit_return=pd.Series({"A": -0.4, "B": NAN}))
        np.testing.assert_allclose(held.to_numpy(), [0.0, 0.5 * -0.4 + 0.5 * 0.10, 0.0])

    def test_group_spread(self):
        night = frame([[0.0, 0.0], [0.02, 0.00], [0.01, NAN]])
        day = frame([[0.0, 0.0], [-0.01, 0.01], [0.00, 0.00]])
        top = pd.DataFrame([[True, False]] * 3, index=night.index, columns=["A", "B"])
        gap = ns.group_spread(night - day, top, ~top)
        self.assertTrue(np.isnan(gap.iloc[0]))                         # pas de panier la veille
        self.assertAlmostEqual(gap.iloc[1], 0.03 - (-0.01))
        self.assertTrue(np.isnan(gap.iloc[2]))                         # groupe du bas sans prix
        self.assertAlmostEqual(ns.group_mean(night, top).iloc[2], 0.01)


class Measures(unittest.TestCase):
    def test_performance_of_a_constant_return(self):
        dates = pd.bdate_range("2024-01-01", periods=11)
        result = ns.performance(pd.Series(0.01, index=dates), pd.Series(0.0, index=dates), dates[1], dates[-1])
        self.assertAlmostEqual(result["capital_final"], 10_000 * 1.01 ** 10)
        self.assertEqual(result["pire_chute"], 0.0)

    def test_the_worst_drawdown_counts_a_loss_on_the_first_session(self):
        dates = pd.bdate_range("2024-01-01", periods=3)
        result = ns.performance(pd.Series([-0.5, 0.0, 0.0], index=dates), pd.Series(0.0, index=dates), dates[0], dates[-1])
        self.assertAlmostEqual(result["pire_chute"], -0.5)

    def test_break_even_cost(self):
        def wealth_at(cost):
            return (1.002 * (1 - cost) / (1 + cost)) ** 20
        self.assertAlmostEqual(ns.break_even_cost(wealth_at, 1.0), 0.002 / 2.002, places=9)
        self.assertEqual(ns.break_even_cost(lambda cost: 0.9, 1.0), 0.0)
        self.assertEqual(ns.break_even_cost(lambda cost: 2.0, 1.0), 0.01)

    def test_mean_test(self):
        result = ns.mean_test(pd.Series([0.001, 0.003, NAN, 0.002, 0.002]))
        self.assertEqual(result["n"], 4)
        self.assertAlmostEqual(result["moyenne_pb"], 20.0)
        self.assertGreater(result["t"], 0)


class Auctions(unittest.TestCase):
    def test_the_largest_flagged_print_is_the_auction(self):
        import auction
        day = {"d": "2024-01-02", "c": None,
               "o": [{"c": "Q", "p": 9.0, "s": 999, "t": "a", "x": "P"}, {"c": "O", "p": 10.0, "s": 5, "t": "b", "x": "T"},
                     {"c": "O", "p": 11.0, "s": 500, "t": "c", "x": "Q"}]}
        row = auction.parse_auction_day("T", day)
        self.assertEqual((row["open_price"], row["open_size"], row["open_exchange"]), (11.0, 500, "Q"))
        self.assertIsNone(row["close_price"])

    def test_sessions_are_matched_to_the_symbol_with_the_same_prices(self):
        import auction
        day = pd.Timestamp("2024-01-02")
        auctions = pd.DataFrame({"symbol": ["NEW", "OLD", "ZZ", "BAD", "NOW", "WAS"], "date": [day] * 6,
                                 "open_price": [10.0, 50.0, 7.0, 3.0, 16.86, 16.80],
                                 "close_price": [10.1, 50.5, NAN, 3.0, 16.23, 16.28]})
        bars = pd.DataFrame({"security_id": ["X#0", "Y#0", "W#0", "V#0"], "date": [day] * 4,
                             "bar_open": [50.2, 7.05, 20.0, 16.80], "bar_close": [50.4, 7.3, 21.0, 16.28]})
        candidates = pd.DataFrame({"security_id": ["X#0", "X#0", "Y#0", "W#0", "V#0", "V#0"],
                                   "symbol": ["NEW", "OLD", "ZZ", "BAD", "NOW", "WAS"],
                                   "own_symbol": [True, False, True, True, True, False]})
        out = auction.match_to_bars(auctions, bars, candidates).set_index("security_id")
        # X : seul l'ancien symbole convient. V : les deux passent à 2 %, l'ancien reproduit la barre et l'emporte.
        self.assertEqual(out.symbol.to_dict(), {"X#0": "OLD", "Y#0": "ZZ", "W#0": "BAD", "V#0": "WAS"})
        self.assertEqual(out.matched.to_dict(), {"X#0": True, "Y#0": True, "W#0": False, "V#0": True})   # Y par l'ouverture
        self.assertEqual(out.n_matched.to_dict(), {"X#0": 1, "Y#0": 1, "W#0": 0, "V#0": 2})
        self.assertNotIn("distance", out.columns)


class Launcher(unittest.TestCase):
    """Chaîne du lanceur sur un marché inventé : la nuit gagne 0,2 %, le jour perd 0,1 %."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "reports"))
        import run_night_study
        cls.launcher = run_night_study
        cls.dates = pd.bdate_range("2017-12-01", "2020-06-30")
        steps = np.arange(len(cls.dates))
        close = pd.DataFrame({"A": 100 * 1.001 ** steps, "B": 50 * 1.001 ** steps}, index=cls.dates)
        cls.close, cls.open = close, close.shift(1) * 1.002
        cls.members = pd.DataFrame(True, index=cls.dates, columns=["A", "B"])
        cls.risk_free = pd.Series(0.0, index=cls.dates)

    def book(self):
        night, day = ns.night_day(self.open, self.close)
        suspect = self.close.isna()
        return night, day, self.launcher.portfolios(self.members, 2, self.open, self.close, day, None, suspect, self.risk_free)

    def test_portfolios_and_verdict(self):
        night, day, book = self.book()
        sessions = book["panier_conserve"]["seances"]
        self.assertAlmostEqual(book["panier_conserve"]["capital_final"], 10_000 * 1.001 ** sessions, places=4)
        self.assertAlmostEqual(book["nuit_seule"]["central"]["capital_final"],
                               10_000 * (1.002 * (1 - 1e-4) / (1 + 1e-4)) ** sessions, places=4)
        self.assertGreater(book["nuit_seule"]["plancher"]["capital_final"], book["nuit_seule"]["central"]["capital_final"])
        self.assertLess(book["jour_seul_placebo"]["capital_final"], 10_000)
        self.assertAlmostEqual(book["cout_d_equilibre_pb"]["contre_zero"], 1e4 * 0.002 / 2.002, places=4)
        self.assertAlmostEqual(book["cout_d_equilibre_pb"]["contre_panier_conserve"], 1e4 * (1.002 - 1.001) / (1.002 + 1.001), places=4)
        gap = (night - day).A
        tests = self.launcher.halves(gap)
        self.assertEqual(tests["tout"]["n"], tests["jusqu_a_2019"]["n"] + tests["2020_2024"]["n"])
        verdict = self.launcher.verdict({"tout": {"t": 3.0}, "jusqu_a_2019": {"moyenne_pb": 30.0}, "2020_2024": {"moyenne_pb": 30.0}},
                                   30.0, book)
        self.assertTrue(verdict["passe_en_validation"])
        refused = self.launcher.verdict({"tout": {"t": 3.0}, "jusqu_a_2019": {"moyenne_pb": -1.0}, "2020_2024": {"moyenne_pb": 30.0}},
                                   30.0, book)
        self.assertFalse(refused["existence"] or refused["passe_en_validation"])
        self.assertFalse(self.launcher.verdict(tests, 3.9, book)["seuil_de_4_pb"])

    def test_execution_prices_prefer_the_matched_auction(self):
        from types import SimpleNamespace
        data = SimpleNamespace(open=self.open * 2, close=self.close * 2, raw_close=self.close)   # facteur d'ajustement 2
        day, next_day = self.dates[5], self.dates[6]
        auctions = pd.DataFrame({"security_id": ["A", "B", "A"], "date": [day, day, next_day],
                                 "open_price": [101.0, 51.0, 1.0], "close_price": [99.0, 49.0, NAN],
                                 "matched": [True, False, True]})
        open_, close, auction_open, auction_close = self.launcher.execution_prices(data, auctions)
        from_auction = auction_open & auction_close
        self.assertAlmostEqual(open_.loc[day, "A"], 202.0)                       # enchère, remise à l'échelle ajustée
        self.assertAlmostEqual(close.loc[day, "A"], 198.0)
        self.assertEqual(open_.loc[day, "B"], data.open.loc[day, "B"])           # symbole non rattaché : barre
        self.assertEqual(close.loc[day, "B"], data.close.loc[day, "B"])
        self.assertEqual(open_.loc[next_day, "A"], data.open.loc[next_day, "A"])    # prix aberrant : barre
        self.assertEqual(close.loc[next_day, "A"], data.close.loc[next_day, "A"])   # pas d'enchère de clôture : barre
        self.assertEqual(int(from_auction.sum().sum()), 1)

    def test_a_real_run_needs_a_frozen_protocol(self):
        import registry
        statuses = registry.load().set_index("id").statut
        if not (statuses[list(self.launcher.HYPOTHESES)] == "protocole_fige").all():
            with self.assertRaises(RuntimeError):
                self.launcher.main([])


class EndToEnd(unittest.TestCase):
    """Toutes les étapes du lanceur sur un marché tiré au hasard : rien ne doit s'arrêter en route."""

    def test_the_whole_chain_runs_and_stays_consistent(self):
        import json
        from types import SimpleNamespace
        sys.path.insert(0, str(ROOT / "reports"))
        import run_night_study as launcher
        rng = np.random.default_rng(1)
        dates = pd.bdate_range("2017-06-01", "2020-06-30")
        names = pd.Index([f"S{i:02d}#0" for i in range(40)], name="security_id")
        scale = rng.uniform(0.005, 0.04, len(names))
        close = pd.DataFrame(50 * np.exp((rng.normal(0, 1, (len(dates), len(names))) * scale).cumsum(axis=0)), index=dates, columns=names)
        open_ = close.shift(1) * np.exp(rng.normal(0.0005, 0.01, close.shape))
        close.iloc[400:, 0] = NAN                                    # un titre disparaît
        open_.iloc[400:, 0] = NAN
        open_.iloc[100, 1] = NAN                                     # une ouverture manquante
        tradable = close.notna() & (np.arange(len(dates))[:, None] >= 30)
        data = SimpleNamespace(open=open_, close=close, raw_close=close.copy(), traded=close.notna(), tradable=tradable)
        exits = pd.DataFrame(NAN, index=names, columns=["base", "optimistic", "pessimistic"])
        exits.iloc[0] = [-1.0, -0.5, -1.0]
        securities = pd.DataFrame({"symbol": [n[:3] for n in names], "security_type": ["common"] * 30 + ["adr"] * 10}, index=names)
        market = SimpleNamespace(data=data, exits=exits, securities=securities)
        long = open_.stack().rename("open_price").reset_index().rename(columns={"level_0": "date"})
        long["close_price"] = close.stack().reindex(pd.MultiIndex.from_frame(long[["date", "security_id"]])).to_numpy()
        long["open_size"], long["matched"] = 1000, rng.random(len(long)) > 0.02
        close_utc = pd.DatetimeIndex(dates[dates >= "2018-01-02"]).tz_localize("America/New_York").tz_convert("UTC") + pd.Timedelta(hours=16)
        stamps = pd.to_datetime(rng.choice(close_utc[:-1].asi8, 6000), utc=True) - pd.Timedelta(hours=3)
        articles = pd.DataFrame({"id": np.arange(6000), "available_at": stamps})
        links = pd.DataFrame({"id": np.arange(6000), "security_id": rng.choice(names, 6000), "conflict": False})

        prep = launcher.prepare(market, long, articles, links, close_utc)
        funnel, listing = launcher.describe(prep, long, securities.symbol)
        hypotheses, universe = launcher.analyze(prep, exits, securities.security_type, pd.Series(0.0001, index=dates))
        singles = launcher.single_names(data, long, pd.Series({"S05#0": "TSLA", "S06#0": "SPY"}), pd.Series(0.0, index=dates))
        json.dumps({"a": funnel, "b": hypotheses, "c": universe, "d": singles}, default=float)

        self.assertEqual(set(hypotheses), {"H22a", "H22b", "H23"})
        self.assertEqual(funnel["paniers"]["H22a"]["premier_achat"], "2018-02-01")       # vingt séances de news d'abord
        self.assertEqual(set(listing.hypothese), {"H22a", "H22b", "H23"})
        self.assertLessEqual(listing.groupby(["hypothese", "mois"]).size().max(), 10)
        for key, result in hypotheses.items():
            costs = result["portefeuille_top10"]["nuit_seule"]
            capitals = [costs[name]["capital_final"] for name in ("plancher", "central", "2pb", "5pb")]
            self.assertEqual(capitals, sorted(capitals, reverse=True))
            self.assertGreaterEqual(result["ecart_haut_moins_bas"]["p_holm"], result["ecart_haut_moins_bas"]["tout"]["p"] - 1e-12)
            self.assertIn("passe_en_validation", result["verdict"])
        self.assertIn("verdict", singles["TSLA"])
        self.assertNotIn("verdict", singles["SPY"])
        # Titre conservé seul : son capital est le rapport des clôtures d'exécution, nuit × jour compris.
        column = prep["close"]["S05#0"].loc[launcher.START:]
        expected = 10_000 * column.iloc[-1] / prep["close"]["S05#0"].loc[:launcher.START].iloc[-2]
        self.assertAlmostEqual(singles["TSLA"]["portefeuille"]["panier_conserve"]["capital_final"] / expected, 1.0, places=3)


if __name__ == "__main__":
    unittest.main()
