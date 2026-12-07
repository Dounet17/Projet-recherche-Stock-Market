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

    def test_the_night_into_a_doubtful_adjustment_is_unknown(self):
        open_, close = frame([[10.0], [11.0], [12.0]], columns=("A",)), frame([[10.5], [12.1], [11.4]], columns=("A",))
        doubtful = pd.DataFrame([[False], [True], [False]], index=open_.index, columns=["A"])
        night, day = ns.night_day(open_, close, doubtful)
        self.assertTrue(np.isnan(night.iloc[1, 0]))                    # nuit inconnue
        self.assertAlmostEqual(day.iloc[1, 0], 0.10)                   # jour connu : deux prix de la même séance
        self.assertAlmostEqual(night.iloc[2, 0], 12.0 / 12.1 - 1)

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
            account = ns.night_account(open_, close, members, slots=slots, buy_cost=0.0002, sell_cost=0.0001).returns
            np.testing.assert_allclose(account.to_numpy()[:-1], simple.to_numpy()[:-1], atol=1e-12)

    def test_a_blocked_position_keeps_its_money_until_it_is_sold(self):
        # A achetée à 10, deux séances sans aucun prix, reprise à 20 ; le panier passe à B dès la deuxième séance.
        open_ = frame([[10.0, 10.0], [NAN, 10.0], [NAN, 10.0], [20.0, 12.0], [20.0, 12.0]])
        close = frame([[10.0, 10.0], [NAN, 10.0], [NAN, 12.0], [20.0, 12.0], [20.0, 12.0]])
        members = pd.DataFrame([[True, False], [False, True], [False, True], [False, True], [False, False]],
                               index=open_.index, columns=["A", "B"])
        account = ns.night_account(open_, close, members, slots=1).returns
        # Séances 1 et 2 : rien n'est vendu, donc aucun gain et aucun achat de B ; A se vend à 20 à la séance 3.
        np.testing.assert_allclose(account.to_numpy(), [0.0, 0.0, 0.0, 1.0, 0.0])
        down = ns.night_account(open_.replace(20.0, 5.0), close.replace(20.0, 5.0), members, slots=1).returns
        np.testing.assert_allclose(down.to_numpy(), [0.0, 0.0, 0.0, -0.5, 0.0])
        self.assertAlmostEqual(ns.executed_night(open_, close).iloc[1, 0], 1.0)   # l'ancienne formule datait le gain trop tôt

    def test_night_account_buys_only_with_available_cash(self):
        open_ = frame([[10.0, 10.0], [NAN, 11.0], [10.0, 11.0]])
        close = frame([[10.0, 10.0], [NAN, 10.0], [10.0, 10.0]])
        members = pd.DataFrame(True, index=open_.index, columns=["A", "B"])
        account = ns.night_account(open_, close, members, slots=2).returns
        # Séance 1 : A bloquée (moitié du capital), B gagne 10 % sur l'autre moitié. Le soir, B reçoit la moitié du
        # capital (1,05 / 2), que les liquidités couvrent ; séance 2 : B gagne 10 % sur 0,525, A se vend à son prix.
        np.testing.assert_allclose(account.to_numpy(), [0.0, 0.05, 0.525 * 0.10 / 1.05])

    def test_the_prudent_measure_cancels_a_gain_that_touches_an_alert(self):
        # Achat à 10. A rouvre à 15, B à 5 ; l'alerte tombe le jour d'achat, le jour de vente, ou entre les deux.
        members = pd.DataFrame([[True, True], [False, False], [False, False]], index=pd.bdate_range("2024-01-29", periods=3),
                               columns=["A", "B"])
        cases = {"vente": ([[10.0, 10.0], [15.0, 5.0], [15.0, 5.0]], [[10.0, 10.0], [20.0, 5.0], [20.0, 5.0]], 1, 1),
                 "achat": ([[10.0, 10.0], [15.0, 5.0], [15.0, 5.0]], [[10.0, 10.0], [20.0, 5.0], [20.0, 5.0]], 0, 1),
                 "entre": ([[10.0, 10.0], [NAN, NAN], [15.0, 5.0]], [[10.0, 10.0], [NAN, NAN], [20.0, 5.0]], 1, 2)}
        for name, (opens, closes, flagged_row, sale_row) in cases.items():
            open_, close = frame(opens), frame(closes)
            alert = pd.DataFrame(False, index=open_.index, columns=["A", "B"])
            alert.iloc[flagged_row] = True
            book = ns.night_account(open_, close, members, alert=alert, slots=2)
            self.assertAlmostEqual(book.returns.iloc[sale_row], 0.5 * 0.5 + 0.5 * -0.5, msg=name)    # prix tels quels
            self.assertAlmostEqual(book.prudent.iloc[sale_row], 1 + 0.5 * 0.0 + 0.5 * -0.5, msg=name)    # niveau : gain retiré, perte gardée
        # Une alerte après la vente ne change rien : elle ne remonte pas le temps.
        late = pd.DataFrame([[False, False], [False, False], [True, True]], index=open_.index, columns=["A", "B"])
        open_, close = frame(cases["vente"][0]), frame(cases["vente"][1])
        self.assertAlmostEqual(ns.night_account(open_, close, members, alert=late, slots=2).prudent.iloc[1], 1.0)

    def test_a_late_alert_never_changes_the_amount_of_an_order(self):
        # Sonde de la troisième relecture : A achetée puis vendue à 20 ; B achetée le soir même. Une alerte sur A ne
        # doit changer ni le montant de B ni le compte qui décide.
        dates = pd.bdate_range("2024-01-29", periods=3)
        open_, close = frame([[10.0, 10.0], [20.0, 10.0], [20.0, 20.0]]), frame([[10.0, 10.0], [20.0, 10.0], [20.0, 20.0]])
        members = pd.DataFrame([[True, False], [False, True], [False, False]], index=dates, columns=["A", "B"])
        alert = pd.DataFrame([[False, False], [True, False], [False, False]], index=dates, columns=["A", "B"])
        plain = ns.night_account(open_, close, members, slots=1)
        flagged = ns.night_account(open_, close, members, alert=alert, slots=1)
        pd.testing.assert_series_equal(plain.returns, flagged.returns)
        self.assertAlmostEqual((1 + flagged.returns).prod(), 4.0)
        self.assertAlmostEqual(flagged.prudent.iloc[-1], 3.0)            # le seul gain de A est retiré, B garde 2 unités

    def test_an_order_without_a_price_does_not_enlarge_another_order(self):
        # Sonde B4 : A immobilisée pour moitié ; le panier demande B et C. Que C ait un prix ou non, B reçoit 0,25.
        dates = pd.bdate_range("2024-01-29", periods=3)
        members = pd.DataFrame([[True, False, False], [False, True, True], [False, False, False]], index=dates, columns=["A", "B", "C"])
        sizes = []
        for c_close in (10.0, NAN):
            open_ = pd.DataFrame([[10.0, 10.0, 10.0], [NAN, 10.0, 10.0], [10.0, 20.0, 10.0]], index=dates, columns=["A", "B", "C"])
            close = pd.DataFrame([[10.0, 10.0, 10.0], [NAN, 10.0, c_close], [10.0, 20.0, 10.0]], index=dates, columns=["A", "B", "C"])
            book = ns.night_account(open_, close, members, slots=2)
            sizes.append((1 + book.returns).prod())
        self.assertAlmostEqual(sizes[0], sizes[1])                             # B gagne +100 % sur 0,25 dans les deux cas
        self.assertAlmostEqual(sizes[0], 1.25)

    def test_a_measure_that_reaches_zero_stays_finite(self):
        # Sonde B5 : A 10 → 20, nuit douteuse ; B 10 → 20 ensuite. Niveaux de la mesure : 1, 0, 2, 2.
        dates = pd.bdate_range("2024-01-29", periods=4)
        open_ = pd.DataFrame([[10.0, 10.0], [20.0, 10.0], [20.0, 20.0], [20.0, 20.0]], index=dates, columns=["A", "B"])
        members = pd.DataFrame([[True, False], [False, True], [False, False], [False, False]], index=dates, columns=["A", "B"])
        doubtful = pd.DataFrame([[False, False], [True, False], [False, False], [False, False]], index=dates, columns=["A", "B"])
        book = ns.night_account(open_, open_, members, doubtful=doubtful, slots=1)
        np.testing.assert_allclose(book.doubtful_lost.to_numpy(), [1.0, 0.0, 2.0, 2.0])
        self.assertAlmostEqual(ns.window_capital(book.doubtful_lost, dates[1], dates[3]), 20_000.0)
        self.assertAlmostEqual(ns.window_capital(book.doubtful_lost, dates[0], dates[3]), 20_000.0)
        self.assertTrue(np.isnan(ns.window_capital(book.doubtful_lost, dates[2], dates[3])))     # base nulle : non fini

    def test_a_sale_at_the_close_does_not_fund_that_evening(self):
        # Sonde de la troisième relecture : A, sans ouverture, se vend à la clôture ; le budget de B est fixé avant.
        dates = pd.bdate_range("2024-01-29", periods=3)
        members = pd.DataFrame([[True, False], [False, True], [False, False]], index=dates, columns=["A", "B"])
        results = []
        for price in (20.0, 30.0):
            open_ = frame([[10.0, 10.0], [NAN, 10.0], [price, 20.0]])
            close = frame([[10.0, 10.0], [price, 10.0], [price, 20.0]])
            results.append(ns.night_account(open_, close, members, slots=1).returns)
        self.assertAlmostEqual(results[0].iloc[1], 1.0)                      # A vendue à 20 ce soir-là
        self.assertAlmostEqual(results[0].iloc[2], 0.0)                      # B non financée : liquidités nulles avant la clôture
        self.assertAlmostEqual(results[1].iloc[2], 0.0)

    def test_an_exit_gain_is_capped_and_doubtful_nights_are_counted_on_real_lots(self):
        dates = pd.bdate_range("2024-01-29", periods=4)
        open_ = frame([[10.0, 10.0], [NAN, 10.0], [NAN, 10.0], [20.0, 10.0]])
        close = frame([[10.0, 10.0], [NAN, 10.0], [NAN, 10.0], [20.0, 10.0]])
        alert = pd.DataFrame([[True, False]] + [[False, False]] * 3, index=dates, columns=["A", "B"])
        members = pd.DataFrame([[True, False], [False, True], [False, False], [False, False]], index=dates, columns=["A", "B"])
        exits = pd.Series({"A": 0.5, "B": NAN})
        after = pd.DataFrame(np.array(dates < dates[1])[:, None].repeat(2, axis=1), index=dates, columns=["A", "B"])
        gone = ns.night_account(open_.where(after), close.where(after), members, exits, alert, slots=1)
        self.assertAlmostEqual((1 + gone.returns).prod(), 1.5)                # sortie de cote à +50 %
        self.assertAlmostEqual(gone.prudent.iloc[-1], 1.0)                # gain de sortie retiré aussi
        # A détenue (sans prix) quand le panier passe à B, puis rouvre après un ajustement douteux.
        doubtful = pd.DataFrame([[False, False]] * 3 + [[True, False]], index=dates, columns=["A", "B"])
        book = ns.night_account(open_, close, members, doubtful=doubtful, slots=1)
        self.assertEqual(book.doubtful_lots, 1)
        self.assertAlmostEqual((1 + book.returns).prod(), 2.0)
        self.assertAlmostEqual(book.doubtful_lost.iloc[-1], 0.0)

    def test_night_account_settles_a_delisted_security_at_its_exit_return(self):
        open_ = frame([[10.0, 10.0], [NAN, 10.0], [NAN, 10.0]])
        close = frame([[10.0, 10.0], [NAN, 10.0], [NAN, 10.0]])
        members = pd.DataFrame(True, index=open_.index, columns=["A", "B"])
        account = ns.night_account(open_, close, members, exit_return=pd.Series({"A": -1.0, "B": NAN}), slots=2,
                                   buy_cost=0.001, sell_cost=0.001).returns
        self.assertAlmostEqual(account.iloc[1], 0.5 * -1.0 + 0.5 * (0.999 / 1.001 - 1))      # A perdue, sans frais de vente
        unknown = ns.night_account(open_, close, members, slots=2).returns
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


def write_market(folder, close, open_=None, alert=None, exits=None, adr=(), factor=None, drop_auctions=0.0, seed=0):
    """Écrit un petit marché inventé dans trois fichiers au format du projet ; rend leurs chemins."""
    rng = np.random.default_rng(seed)
    open_ = close.shift(1).fillna(close) if open_ is None else open_
    factor = pd.DataFrame(1.0, index=close.index, columns=close.columns) if factor is None else factor
    alert = pd.DataFrame(False, index=close.index, columns=close.columns) if alert is None else alert
    rows = []
    for name in close.columns:
        traded = close[name].notna()
        adjusted = close[name] * factor[name]
        table = pd.DataFrame({"security_id": name, "ts_utc": close.index.tz_localize("America/New_York").tz_convert("UTC"),
                              "open": open_[name].to_numpy(), "close": close[name].ffill().to_numpy(),
                              "volume": np.where(traded, 10_000_000, 0), "adj_close": adjusted.ffill().to_numpy(),
                              "traded": traded.to_numpy(), "suspect_print": alert[name].to_numpy()})
        table["ret_adj"] = adjusted[traded].pct_change().reindex(close.index).to_numpy()
        last = traded[::-1].idxmax()
        rows.append(table[table.ts_utc <= last.tz_localize("America/New_York").tz_convert("UTC")])
    prices = pd.concat(rows, ignore_index=True)
    exits = exits or {}
    securities = pd.DataFrame({"security_id": close.columns, "symbol": [name.split("#")[0] for name in close.columns],
                               "security_type": ["adr" if name in adr else "common" for name in close.columns],
                               "too_short": False, "alive_at_end": [name not in exits for name in close.columns],
                               "exit_return_base": [exits.get(name, (NAN,) * 3)[0] for name in close.columns],
                               "exit_return_optimistic": [exits.get(name, (NAN,) * 3)[1] for name in close.columns],
                               "exit_return_pessimistic": [exits.get(name, (NAN,) * 3)[2] for name in close.columns]})
    auctions = pd.DataFrame({"open_price": open_.stack(), "close_price": close.stack()}).reset_index()
    auctions.columns = ["date", "security_id", "open_price", "close_price"]
    auctions["open_size"], auctions["matched"] = 1000, True
    auctions = auctions[rng.random(len(auctions)) >= drop_auctions]
    paths = [Path(folder) / f"{name}.parquet" for name in ("prices", "securities", "auctions")]
    for table, path in zip((prices, securities, auctions), paths):
        table.to_parquet(path, index=False)
    return paths


class Data(unittest.TestCase):
    """`night_data.load_panel` : prix d'exécution non neutralisés, alertes gardées, ajustement douteux repéré."""

    def setUp(self):
        import tempfile
        import night_data
        self.nd = night_data
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.dates = pd.bdate_range("2024-01-02", periods=30)

    def test_prices_survive_an_alert_and_a_split_is_not_a_return(self):
        close = pd.DataFrame({"A#0": 100.0, "B#0": 50.0}, index=self.dates)
        close.iloc[20:, 0] = 50.0                                    # A : division par deux, vraie, à la séance 20
        factor = pd.DataFrame(1.0, index=self.dates, columns=close.columns)
        factor.iloc[:20, 0] = 0.5                                    # le fournisseur ajuste le passé
        close.iloc[25, 1] = 250.0                                    # B : +400 % un jour, puis retour
        alert = pd.DataFrame(False, index=self.dates, columns=close.columns)
        alert.iloc[25, 1] = True
        open_ = close.copy()                                         # chaque séance ouvre à son cours de clôture...
        open_.iloc[25, 1] = 50.0                                     # ... sauf B, qui ouvre à 50 avant de s'envoler
        panel = self.nd.load_panel(*write_market(self.folder.name, close, open_, alert=alert, factor=factor),
                                   min_price=5.0, min_dollar_volume=1e6)
        night, day = ns.night_day(panel.open, panel.close, panel.undetermined)
        self.assertAlmostEqual(night.iloc[20, 0], 0.0)               # la division n'est pas une perte de 50 %
        self.assertFalse(panel.undetermined.any().any())             # brut et ajusté s'accordent partout
        self.assertAlmostEqual(panel.close.iloc[25, 1], 250.0)       # le prix du jour d'alerte reste lisible
        self.assertAlmostEqual(day.iloc[25, 1], 4.0)                 # et le rendement réel n'est pas effacé
        self.assertTrue(panel.alert.iloc[25, 1])
        self.assertTrue(panel.eligible.iloc[15:].all().all())
        self.assertFalse(panel.eligible.iloc[:9].any().any())        # dix séances de liquidité au moins

    def test_a_special_dividend_is_flagged_and_left_out_of_the_score(self):
        # Cas KDP : clôture 123,66, dividende de 103,75, ouverture suivante 20,50. Le facteur saute de ×6,21.
        close = pd.DataFrame({"A#0": 123.66}, index=self.dates)
        close.iloc[20:, 0] = 20.50
        factor = pd.DataFrame(1.0, index=self.dates, columns=close.columns)
        factor.iloc[:20, 0] = (123.66 - 103.75) / 123.66
        panel = self.nd.load_panel(*write_market(self.folder.name, close, close.copy(), factor=factor),
                                   min_price=5.0, min_dollar_volume=1e6)
        self.assertEqual(int(panel.factor_jump.sum().sum()), 1)
        self.assertTrue(panel.factor_jump.iloc[20, 0])
        plain, _ = ns.night_day(panel.open, panel.close)
        self.assertAlmostEqual(plain.iloc[20, 0], 20.50 / (123.66 - 103.75) - 1, places=6)     # convention du fournisseur
        score_night, _ = ns.night_day(panel.open, panel.close, panel.factor_jump)
        self.assertTrue(np.isnan(score_night.iloc[20, 0]))                                     # hors du score
        long = pd.DataFrame({"A": [100.0] * 30 + [10.0] * 40}, index=pd.bdate_range("2024-01-02", periods=70))
        jump = pd.DataFrame(False, index=long.index, columns=["A"])
        jump.iloc[30] = True
        self.assertGreater(ns.volatility_score(long).iloc[-1, 0], 0.1)                          # la chute compte
        self.assertEqual(ns.volatility_score(long, jump).iloc[-1, 0], 0.0)                      # écartée du score

    def kdp(self, rate, quantity=False, symbol="A", alias=(), alert=False, after=20.50):
        """Cas KDP avec un dividende documenté de `rate` sous `symbol` ; rend le panneau chargé."""
        close = pd.DataFrame({"A#0": 123.66}, index=self.dates)
        close.iloc[20:, 0] = after
        factor = pd.DataFrame(1.0, index=self.dates, columns=close.columns)
        factor.iloc[:20, 0] = (123.66 - 103.75) / 123.66
        flags = pd.DataFrame(False, index=self.dates, columns=close.columns)
        flags.iloc[20, 0] = alert                                          # le nettoyage l'a marqué (écart brut / ajusté)
        prices, securities, auctions = write_market(self.folder.name, close, close.copy(), alert=flags, factor=factor)
        table = pd.read_parquet(securities)
        table["alias_symbols"] = [np.array(alias, dtype=object)]
        table.to_parquet(securities, index=False)
        folder = Path(self.folder.name)
        future = self.dates[-1] + pd.Timedelta(days=30)                    # ligne postérieure : jamais lue
        pd.DataFrame({"symbol": [symbol, "A"], "ex_date": [self.dates[20], future], "rate": [rate, 1.0]}).to_parquet(folder / "div.parquet")
        actions = pd.DataFrame({"kind": ["forward_splits" if quantity else "name_changes"], "symbol": ["A"],
                                "ex_date": [self.dates[20].date().isoformat()]})
        actions.to_parquet(folder / "actions.parquet")
        return self.nd.load_panel(prices, securities, auctions, min_price=5.0, min_dollar_volume=1e6,
                                  dividends_path=folder / "div.parquet", actions_path=folder / "actions.parquet")

    def test_a_documented_dividend_gives_the_shareholder_return(self):
        for symbol, alias in (("A", ()), ("OLD", ("OLD",))):              # aussi sous un ancien symbole (DPS)
            panel = self.kdp(103.75, symbol=symbol, alias=alias)
            self.assertFalse(panel.factor_jump.any().any())                # résolu : plus une opération inconnue
            self.assertAlmostEqual(panel.cash.iloc[20, 0], 103.75)
            self.assertEqual(int(panel.cash.notna().sum().sum()), 1)
            night, _ = ns.night_day(panel.open, panel.close, cash=panel.cash)
            self.assertAlmostEqual(night.iloc[20, 0], (20.50 + 103.75) / 123.66 - 1, places=9)
            self.assertAlmostEqual(night.iloc[21, 0], 0.0)
            held = ns.close_to_close(panel.close, cash=panel.cash)
            self.assertAlmostEqual(held.iloc[20, 0], (20.50 + 103.75) / 123.66 - 1, places=9)

    def test_an_unconfirmed_dividend_stays_an_unresolved_operation(self):
        for panel in (self.kdp(50.0), self.kdp(103.75, quantity=True), self.kdp(103.75, symbol="ZZZ")):
            self.assertTrue(panel.factor_jump.iloc[20, 0])
            self.assertTrue(panel.cash.isna().all().all())

    def test_a_confirmed_dividend_is_no_longer_doubtful(self):
        panel = self.kdp(103.75, alert=True)                              # cas KDP réel : alerte et écart de -82 %
        self.assertFalse(panel.undetermined.any().any())
        self.assertFalse(panel.alert.any().any())
        night, _ = ns.night_day(panel.open, panel.close, panel.undetermined, panel.cash)
        self.assertAlmostEqual(night.iloc[20, 0], (20.50 + 103.75) / 123.66 - 1, places=9)
        # Une anomalie de prix indépendante reste : ajusté × 5 dans la nuit du dividende.
        spike = self.kdp(103.75, alert=True, after=102.50)
        self.assertTrue(spike.alert.iloc[20, 0])
        unresolved = self.kdp(50.0, alert=True)                           # montant non confirmé : rien n'est levé
        self.assertTrue(unresolved.alert.iloc[20, 0] and unresolved.undetermined.iloc[20, 0])

    def test_the_accounts_collect_the_dividend(self):
        panel = self.kdp(103.75)
        members = pd.DataFrame(False, index=self.dates, columns=panel.close.columns)
        members.iloc[19] = True                                            # achat la veille du détachement
        book = ns.night_account(panel.open, panel.close, members, slots=1, cash=panel.cash)
        self.assertAlmostEqual((1 + book.returns).prod(), (20.50 + 103.75) / 123.66, places=9)
        self.assertAlmostEqual(book.prudent.iloc[-1], (20.50 + 103.75) / 123.66, places=9)
        alert = pd.DataFrame(True, index=self.dates, columns=panel.close.columns)
        flagged = ns.night_account(panel.open, panel.close, members, alert=alert, slots=1, cash=panel.cash)
        self.assertAlmostEqual(flagged.prudent.iloc[-1], 1.0, places=9)    # gain retiré, dividende compris
        hold = pd.DataFrame(True, index=self.dates, columns=panel.close.columns)
        basket = ns.basket_account(panel.close, hold, slots=1, cash=panel.cash)
        self.assertAlmostEqual((1 + basket).prod(), (20.50 + 103.75) / 123.66, places=9)

    def test_a_doubtful_adjustment_is_flagged_on_its_own_session(self):
        close = pd.DataFrame({"A#0": 100.0}, index=self.dates)
        factor = pd.DataFrame(1.0, index=self.dates, columns=close.columns)
        factor.iloc[:20, 0] = 0.1                                    # ajusté ×10 sans que le cours brut bouge
        alert = pd.DataFrame(False, index=self.dates, columns=close.columns)
        alert.iloc[20, 0] = True                                     # le nettoyage l'a marqué
        panel = self.nd.load_panel(*write_market(self.folder.name, close, alert=alert, factor=factor),
                                   min_price=5.0, min_dollar_volume=1e6)
        self.assertEqual(panel.undetermined.sum().sum(), 1)
        self.assertTrue(panel.undetermined.iloc[20, 0])
        night, _ = ns.night_day(panel.open, panel.close, panel.undetermined)
        self.assertTrue(np.isnan(night.iloc[20, 0]))
        self.assertAlmostEqual(night.iloc[21, 0], 0.0)

    def test_auction_prices_replace_the_bar_unless_absurd_or_unmatched(self):
        close = pd.DataFrame({"A#0": 100.0, "B#0": 50.0}, index=self.dates)
        prices, securities, auctions = write_market(self.folder.name, close)
        table = pd.read_parquet(auctions)
        day = self.dates[12]
        pick = lambda name, date: (table.security_id == name) & (table.date == date)
        table.loc[pick("A#0", day), ["open_price", "close_price"]] = [101.0, 99.0]
        table.loc[pick("B#0", day), "open_price"] = NAN                       # pas d'enchère d'ouverture : barre
        table.loc[pick("B#0", self.dates[13]), ["open_price", "matched"]] = [60.0, False]
        table.to_parquet(auctions, index=False)
        panel = self.nd.load_panel(prices, securities, auctions, min_price=5.0, min_dollar_volume=1e6)
        self.assertEqual((panel.open.loc[day, "A#0"], panel.close.loc[day, "A#0"]), (101.0, 99.0))
        self.assertEqual(panel.bar_open.loc[day, "A#0"], 100.0)
        self.assertEqual(panel.open.loc[day, "B#0"], 50.0)
        self.assertFalse(panel.auction_open.loc[day, "B#0"])
        self.assertEqual(panel.open.loc[self.dates[13], "B#0"], 50.0)         # symbole non rattaché : barre
        self.assertEqual(panel.auction_usd.loc[day, "A#0"], 101.0 * 1000)

    def test_data_after_a_session_do_not_change_what_was_known(self):
        rng = np.random.default_rng(5)
        close = pd.DataFrame(50 * np.exp(rng.normal(0, 0.03, (30, 4)).cumsum(axis=0)), index=self.dates, columns=[f"S{i}#0" for i in range(4)])
        full = self.nd.load_panel(*write_market(self.folder.name, close), min_price=5.0, min_dollar_volume=1e6)
        cut = self.dates[19]
        short = self.nd.load_panel(*write_market(self.folder.name, close.loc[:cut]), min_price=5.0, min_dollar_volume=1e6)
        for name in ("open", "close", "eligible", "undetermined", "alert"):
            pd.testing.assert_frame_equal(getattr(full, name).loc[:cut], getattr(short, name), check_freq=False)


class AuditFive(unittest.TestCase):
    """Régressions de la cinquième relecture : opération nocturne, ventes différées, lectures bornées."""

    def test_an_operation_only_marks_lots_held_through_its_night(self):
        open_, close = frame([[10.0], [10.0], [11.0], [11.0]]), frame([[10.0], [10.0], [11.0], [11.0]])
        operation = frame([[0.0], [1.0], [0.0], [0.0]]).astype(bool)          # nuit menant à la séance 1
        after = pd.DataFrame(False, index=close.index, columns=close.columns)
        after.iloc[1] = True                                                  # achat à la clôture de la séance 1
        book = ns.night_account(open_, close, after, slots=1, operation=operation)
        self.assertAlmostEqual((1 + book.returns).prod(), 1.10)
        self.assertAlmostEqual(book.prudent.iloc[-1], 1.10)                   # pas détenu pendant l'opération
        through = pd.DataFrame(False, index=close.index, columns=close.columns)
        through.iloc[0] = True                                                # détenu pendant la nuit d'opération
        moved = ns.night_account(frame([[10.0], [12.0], [11.0], [11.0]]), close, through, slots=1, operation=operation)
        self.assertAlmostEqual((1 + moved.returns).prod(), 1.20)
        self.assertAlmostEqual(moved.prudent.iloc[-1], 1.0)                   # gain retiré

    def test_a_deferred_sale_keeps_every_dividend(self):
        open_ = frame([[10.0], [NAN], [9.0], [9.0]])
        close = frame([[10.0], [NAN], [9.0], [9.0]])
        cash = frame([[NAN], [NAN], [1.0], [NAN]])                            # détachement à la réouverture
        executed = ns.executed_night(open_, close, cash=cash)
        self.assertAlmostEqual(executed.iloc[1, 0], 0.0)                      # (9 + 1) / 10 - 1
        members = pd.DataFrame(False, index=close.index, columns=close.columns)
        members.iloc[0] = True
        book = ns.night_account(open_, close, members, slots=1, cash=cash)
        self.assertAlmostEqual((1 + book.returns).prod(), 1.0)
        later = frame([[NAN], [1.0], [NAN], [NAN]])                           # dividende pendant l'attente
        gone = ns.executed_night(frame([[10.0], [NAN], [NAN], [NAN]]), frame([[10.0], [NAN], [NAN], [NAN]]),
                                 pd.Series({"A": -0.5}), later)
        self.assertAlmostEqual(gone.iloc[1, 0], -0.5 + 0.1)                   # sortie de cote plus droit acquis

    def test_annex_files_are_read_only_up_to_the_last_session(self):
        import tempfile
        import night_data
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "actions.parquet"
            pd.DataFrame({"kind": ["forward_splits"] * 3, "symbol": ["A", "B", "C"],
                          "ex_date": ["2024-12-30", "2024-12-31", "2025-01-02"]}).to_parquet(path)
            read = night_data._read_until(path, "symbol", "ex_date", pd.Timestamp("2024-12-31"), kind="forward_splits")
            self.assertEqual(read.symbol.tolist(), ["A", "B"])

class Chain(unittest.TestCase):
    """Toutes les étapes du lanceur sur un marché inventé : rien ne doit s'arrêter en route."""

    @classmethod
    def setUpClass(cls):
        import tempfile
        sys.path.insert(0, str(ROOT / "reports"))
        import night_data
        import run_night_study
        cls.nd, cls.launcher = night_data, run_night_study
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        cls.dates = pd.bdate_range("2017-06-01", "2020-06-30")

    def test_a_steady_market_gives_the_expected_capitals(self):
        steps = np.arange(len(self.dates))
        close = pd.DataFrame({"A#0": 100 * 1.001 ** steps, "B#0": 50 * 1.001 ** steps}, index=self.dates)
        open_ = (close.shift(1) * 1.002).fillna(close)               # la nuit gagne 0,2 %, le jour perd 0,1 %
        panel = self.nd.load_panel(*write_market(self.folder.name, close, open_), min_price=5.0, min_dollar_volume=1e6)
        _, day = ns.night_day(panel.open, panel.close, panel.undetermined)
        members = pd.DataFrame(True, index=self.dates, columns=close.columns)
        book = self.launcher.portfolios(members, 2, panel, day, None, pd.Series(0.0, index=self.dates))
        sessions = book["panier_conserve"]["seances"]
        self.assertAlmostEqual(book["panier_conserve"]["capital_final"], 10_000 * 1.001 ** sessions, places=4)
        night = 10_000 * (1.002 * (1 - 1e-4) / (1 + 1e-4)) ** sessions
        self.assertAlmostEqual(book["nuit_seule"]["central"]["capital_final"], night, places=4)
        self.assertAlmostEqual(book["nuit_seule_prudente"]["capital_final"], night, places=4)       # aucune alerte
        self.assertEqual(book["nuits_a_ajustement_douteux"], 0)
        self.assertAlmostEqual(book["nuit_seule_si_ces_nuits_perdent_tout"], night, places=4)
        self.assertGreater(book["nuit_seule"]["plancher"]["capital_final"], night)
        self.assertLess(book["jour_seul_placebo"]["capital_final"], 10_000)
        self.assertAlmostEqual(book["cout_d_equilibre_pb"]["contre_zero"], 1e4 * 0.002 / 2.002, places=4)
        self.assertAlmostEqual(book["cout_d_equilibre_pb"]["contre_panier_conserve"], 1e4 * (1.002 - 1.001) / (1.002 + 1.001), places=4)

    def test_the_verdict_needs_both_measures(self):
        good = {"tout": {"t": 3.0}, "jusqu_a_2019": {"moyenne_pb": 30.0}, "2020_2024": {"moyenne_pb": 30.0}}
        weak = {"tout": {"t": 1.0}, "jusqu_a_2019": {"moyenne_pb": 30.0}, "2020_2024": {"moyenne_pb": 30.0}}
        flipped = {"tout": {"t": 3.0}, "jusqu_a_2019": {"moyenne_pb": -1.0}, "2020_2024": {"moyenne_pb": 30.0}}
        book = {"panier_conserve": {"capital_final": 100.0}, "nuit_seule": {"central": {"capital_final": 120.0}},
                "nuit_seule_prudente": {"capital_final": 110.0}, "nuit_seule_si_ces_nuits_perdent_tout": 105.0,
                "nuits_a_ajustement_douteux": 0}
        verdict = self.launcher.verdict
        self.assertTrue(verdict(good, good, 30.0, 30.0, book)["passe_en_validation"])
        self.assertFalse(verdict(good, weak, 30.0, 30.0, book)["existence"])                    # la mesure prudente doit suivre
        self.assertFalse(verdict(flipped, good, 30.0, 30.0, book)["existence"])
        self.assertFalse(verdict(good, good, 3.9, 30.0, book)["seuil_de_4_pb"])
        self.assertFalse(verdict(good, good, 30.0, 3.9, book)["seuil_de_4_pb"])                 # seuil sous la mesure prudente aussi
        self.assertFalse(verdict(good, good, 30.0, 30.0, {**book, "nuit_seule_prudente": {"capital_final": 99.0}})["bat_le_panier_conserve"])
        self.assertFalse(verdict(good, good, 30.0, 30.0, {**book, "nuit_seule_si_ces_nuits_perdent_tout": 99.0})["passe_en_validation"])
        self.assertFalse(verdict(good, good, 30.0, 30.0, {**book, "nuits_a_ajustement_douteux": 6})["passe_en_validation"])
        self.assertFalse(verdict(good, good, 30.0, 30.0, {**book, "nuit_seule_si_ces_nuits_perdent_tout": NAN})["passe_en_validation"])
        self.assertFalse(verdict(good, good, 30.0, NAN, book)["passe_en_validation"])

    def test_the_whole_chain_runs_and_stays_consistent(self):
        import json
        rng = np.random.default_rng(1)
        names = [f"S{i:02d}#0" for i in range(40)] + ["TSLA#0", "SPY#0"]
        scale = rng.uniform(0.005, 0.04, len(names))
        close = pd.DataFrame(50 * np.exp((rng.normal(0, 1, (len(self.dates), len(names))) * scale).cumsum(axis=0)),
                             index=self.dates, columns=names)
        open_ = (close.shift(1) * np.exp(rng.normal(0.0005, 0.01, close.shape))).fillna(close)
        close.iloc[400:, 0] = NAN                                    # un titre disparaît
        open_.iloc[400:, 0] = NAN
        open_.iloc[100, 1] = NAN                                     # une ouverture manquante
        alert = pd.DataFrame(False, index=self.dates, columns=names)
        alert.iloc[300, 2:6] = True                                  # quelques alertes
        paths = write_market(self.folder.name, close, open_, alert=alert, exits={"S00#0": (-1.0, -0.5, -1.0)},
                             adr=names[30:40], drop_auctions=0.02, seed=2)
        panel = self.nd.load_panel(*paths, min_price=5.0, min_dollar_volume=1e6)
        close_utc = pd.DatetimeIndex(self.dates[self.dates >= "2018-01-02"]).tz_localize("America/New_York").tz_convert("UTC") + pd.Timedelta(hours=16)
        stamps = pd.to_datetime(rng.choice(close_utc[:-1].asi8, 6000), utc=True) - pd.Timedelta(hours=3)
        articles = pd.DataFrame({"id": np.arange(6000), "available_at": stamps})
        links = pd.DataFrame({"id": np.arange(6000), "security_id": rng.choice(names, 6000), "conflict": False})

        prep = self.launcher.prepare(panel, articles, links, close_utc)
        funnel, listing = self.launcher.describe(prep)
        hypotheses, universe = self.launcher.analyze(prep, pd.Series(0.0001, index=self.dates))
        refs = self.nd.load_panel(*paths, symbols=["TSLA", "SPY"], min_price=0.0, min_dollar_volume=0.0)
        singles = self.launcher.single_names(refs, pd.Series(0.0, index=self.dates))
        json.dumps({"a": funnel, "b": hypotheses, "c": universe, "d": singles}, default=float)

        self.assertEqual(set(hypotheses), {"H22a", "H22b", "H23"})
        self.assertEqual(funnel["paniers"]["H22a"]["premier_achat"], "2018-02-01")       # vingt séances de news d'abord
        self.assertEqual(funnel["seances_d_alerte_admissibles"], 4)
        self.assertLessEqual(listing.groupby(["hypothese", "mois"]).size().max(), 10)
        for key, result in hypotheses.items():
            book = result["portefeuille_top10"]
            capitals = [book["nuit_seule"][name]["capital_final"] for name in ("plancher", "central", "2pb", "5pb")]
            self.assertEqual(capitals, sorted(capitals, reverse=True))
            self.assertLessEqual(book["nuit_seule_prudente"]["capital_final"], book["nuit_seule"]["central"]["capital_final"] + 1e-6)
            self.assertGreaterEqual(result["ecart_haut_moins_bas"]["p_holm"], result["ecart_haut_moins_bas"]["tout"]["p"] - 1e-12)
            self.assertLessEqual(result["ecart_mesure_prudente"]["tout"]["n"], result["ecart_haut_moins_bas"]["tout"]["n"])
            self.assertIn("passe_en_validation", result["verdict"])
        self.assertIn("verdict", singles["TSLA"])
        self.assertNotIn("verdict", singles["SPY"])
        # Titre conservé seul : son capital est le rapport de ses clôtures d'exécution.
        column = refs.close["TSLA#0"]
        expected = 10_000 * column.loc[:self.launcher.END].iloc[-1] / column.loc[:self.launcher.START].iloc[-2]
        self.assertAlmostEqual(singles["TSLA"]["portefeuille"]["panier_conserve"]["capital_final"] / expected, 1.0, places=9)

    def test_a_real_run_needs_a_frozen_protocol(self):
        import registry
        statuses = registry.load().set_index("id").statut
        if not (statuses[list(self.launcher.HYPOTHESES)] == "protocole_fige").all():
            with self.assertRaises(RuntimeError):
                self.launcher.main([])


if __name__ == "__main__":
    unittest.main()
