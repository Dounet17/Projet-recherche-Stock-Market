"""Relecture H51 sur enchères, distributions et calendriers intégralement fictifs."""

import sys
import unittest
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import retail as rt
import retail_inputs as inputs


def tape(n=16):
    days = pd.bdate_range("2003-01-03", periods=n)
    names = ("TA", "TB", "TC", "TD", "TE", "TF", "TG", "cash")
    price = np.full((n, len(names)), 1_000_000, dtype=np.int64)
    price[:, -1] = 0
    return rt.Tape(
        days,
        names,
        price,
        price.copy(),
        np.full_like(price, 100000),
        np.ones_like(price),
        np.zeros_like(price),
        np.ones_like(price, bool),
    )


def detail(t, allocation, costs=rt.BASE):
    return rt.simulate(
        t,
        list(allocation),
        np.array([list(allocation.values())]),
        0,
        len(t.days) - 1,
        costs,
        detail=True,
    )


def cents(x):
    return int(x.to_integral_value(rounding=ROUND_HALF_UP))


def gross(size, price):
    return cents(Decimal(int(size)) * Decimal(int(price)) / 100)


def charge(amount, costs):
    exact = Decimal(int(amount)) * costs.bps / 10000
    return int(exact.to_integral_value(rounding=ROUND_CEILING)) + costs.fixed


class RetailExecution(unittest.TestCase):
    def test_limit_and_largest_feasible_quantity(self):
        rng = np.random.default_rng(5151)
        # Limites proches d'une fraction de centime et budgets très contraints.
        budgets = np.r_[
            0, 1, 500, 10505, 10506, 11011, rng.integers(10, 9_000_000, 512)
        ]
        prices = np.r_[
            1, 96, 95, 1_000_000, 1_000_000, 1_000_000, rng.integers(1, 30_000_000, 512)
        ]
        for costs in (rt.BASE, rt.Costs(bps=10, fixed=500)):
            limits, shares = costs.order(budgets, prices)
            for funds, price, limit, qty in zip(
                budgets, prices, limits, shares, strict=True
            ):
                cap = int(Decimal(int(price)) * Decimal("0.0105"))
                self.assertEqual(limit, cap)
                if cap == 0:
                    self.assertEqual(qty, 0)
                    continue
                if qty:
                    paid = int(qty) * cap
                    self.assertLessEqual(paid + charge(paid, costs), funds)
                excess = (int(qty) + 1) * cap
                self.assertGreater(excess + charge(excess, costs), funds)

    def test_order_does_not_depend_on_execution_price_or_next_month(self):
        for price, size, outcome in [
            (1_049_999, 95, "filled"),
            (1_050_000, 95, "limit"),
            (1_050_001, 999, "limit"),
            (999_950, 95, "filled"),
            (100000, 94, "size"),
            (0, 10000, "missing"),
        ]:
            t = tape()
            t.auction[2, 0] = price
            t.sizes[2, 0] = size
            t.marks[2:, 0] *= 3
            result = detail(t, {1: 0})
            event = result.events[0]
            self.assertEqual((event["limit"], event["quantity"]), (10500, 95))
            self.assertEqual(event["outcome"], outcome)
            if outcome == "filled":
                paid = gross(95, price)
                self.assertEqual(event["flow"], -paid - charge(paid, rt.BASE))
                self.assertEqual(result.orders[0], 2)
            else:
                self.assertEqual(
                    (result.net[0], result.orders[0], result.failures[0]),
                    (1_000_000, 0, 1),
                )

    def test_ex_date_split_sale_and_cash_wait(self):
        t = tape()
        t.dividends[[2, 3, 5], 0] = [3_000_000, 1_000, 9_000_000]
        t.splits[4, 0] = 2
        t.auction[4:, 0] = t.marks[4:, 0] = 600_000
        t.marks[6, 1] = 1_000_050
        t.auction[7, 1] = 900_050
        t.dividends[[7, 8, 15], 1] = [1_000_000, 2_500_000, 1_500_000]
        result = detail(t, {1: 0, 3: 1, 9: 1})
        self.assertEqual(
            [x["date"] for x in result.events], [t.date(i) for i in [2, 4, 7, 15]]
        )
        self.assertEqual(
            [x["side"] for x in result.events], ["buy", "sale", "buy", "sale"]
        )
        self.assertEqual(result.events[1]["quantity"], 190)
        self.assertEqual(result.daily[3]["income"], 10)
        balance = 1_000_000 - 950_000 - 475 + 1_140_000 - 570
        qty = max(
            k for k in range(200) if 10500 * k + charge(10500 * k, rt.BASE) <= balance
        )
        self.assertEqual(result.events[2]["budget"], balance)
        self.assertEqual(result.events[2]["quantity"], qty)
        self.assertEqual(result.daily[7]["income"], 10)
        self.assertEqual(result.income[0], 10 + qty * 400)
        paid = gross(qty, 900_050)
        sold = 10000 * qty
        expected = balance - paid - charge(paid, rt.BASE) + sold - charge(sold, rt.BASE)
        self.assertEqual(result.net[0], expected + 10 + qty * 400)

    def test_delay_and_replacement_during_settlement(self):
        t = tape()
        r = detail(t, {1: 0, 4: 1}, rt.Costs(delay=1))
        self.assertEqual(
            [x["date"] for x in r.events], [t.date(i) for i in (3, 6, 9, 15)]
        )
        r = detail(t, {1: 0, 4: 1, 6: 2})
        self.assertEqual(
            [x["date"] for x in r.events], [t.date(i) for i in (2, 5, 8, 15)]
        )
        self.assertEqual([x["symbol"] for x in r.events], ["TA", "TA", "TC", "TC"])
        r = detail(t, {1: 0, 4: t.flat, 6: 2})
        self.assertEqual(r.events[2]["date"], t.date(8))
        r = detail(t, {1: 0, 4: 1, 6: t.flat})
        self.assertEqual(len(r.events), 2)

    def test_split_cancels_buy_and_failed_sale_keeps_original_position(self):
        t = tape()
        t.splits[2, 0] = 3
        r = detail(t, {1: 0, 3: 0, 5: 1})
        self.assertEqual(r.events[0]["outcome"], "split")
        self.assertEqual(r.events[1]["quantity"], 95)
        t.sizes[6, 0] = 94
        t.auction[-1, 0] = 0
        t.marks[-1, 0] = 800_000
        r = detail(t, {1: 0, 3: 0, 5: 1})
        self.assertEqual(
            [x["outcome"] for x in r.events], ["split", "filled", "size", "missing"]
        )
        self.assertEqual(r.daily[-1]["symbol"], "TA")
        self.assertEqual(r.net[0], 1_000_000 - 950_000 - 475 + 95 * 8000)
        self.assertEqual((r.failures[0], r.fees[0]), (3, 475))

    def test_rejected_forced_sale_waits_for_new_signal(self):
        t = tape()
        t.members[4:, 0] = False
        t.auction[4, 0] = 0
        result = detail(t, {1: 0, 8: 1})
        self.assertEqual(
            [x["date"] for x in result.events], [t.date(i) for i in [2, 4, 9, 12, 15]]
        )
        self.assertEqual(result.events[1]["outcome"], "missing")
        self.assertEqual(result.daily[8]["shares"], 95)
        t.auction[4, 0] = 1_000_000
        result = detail(t, {1: 0, 3: 1})
        self.assertEqual([x["date"] for x in result.events], [t.date(2), t.date(4)])

    def test_missing_final_auction_and_bar_value_only_at_last_mark(self):
        t = tape()
        t.marks[-3, 0] = 1_080_000
        t.marks[-2:, 0] = t.auction[-2:, 0] = 0
        t.splits[-1, 0] = 3
        r = detail(t, {1: 0, 14: 1})
        self.assertEqual(r.events[-1]["outcome"], "missing")
        self.assertEqual(r.daily[-1]["mark"], 360000)
        self.assertEqual(r.daily[-1]["shares"], 285)
        self.assertEqual(r.net[0], 49525 + 95 * 10800)
        t.marks[13, 0] = 0
        t.auction[14, 0] = t.marks[14, 0] = 1_000_000
        r = detail(t, {13: 0})
        self.assertEqual(r.net[0], 1_000_000)
        self.assertEqual(r.orders[0], 0)
        self.assertEqual(r.events[0]["outcome"], "quantity")

    def test_batch_accounts_agree_with_their_individual_journals(self):
        t = tape(90)
        rng = np.random.default_rng(5150)
        valid = (len(t.days), t.flat)
        t.auction[:, :-1] = t.marks[:, :-1] = rng.integers(800_000, 1_150_000, valid)
        t.sizes[:, :-1] = rng.integers(65, 180, valid)
        t.dividends[::5, :-1] = rng.integers(1, 1_000_000, (18, t.flat))
        t.splits[37, 0] = 2
        t.auction[4::9, :-1] = 0
        decisions = list(range(1, 89, 6))
        targets = rng.integers(0, t.flat + 1, (18, len(decisions)))
        costs = rt.Costs(bps=10, fixed=500)
        grouped = rt.simulate(t, decisions, targets, 0, 89, costs)
        for i, row in enumerate(targets):
            alone = detail(t, dict(zip(decisions, row, strict=True)), costs)
            for name in ("net", "fees", "income", "orders", "failures"):
                self.assertEqual(getattr(grouped, name)[i], getattr(alone, name)[0])
            balance = 1_000_000
            for x in alone.events:
                self.assertEqual(x["budget"], balance)
                cash_flow = 0
                if x["outcome"] == "filled":
                    amount = gross(x["quantity"], x["price"])
                    signed = -amount if x["side"] == "buy" else amount
                    cash_flow = signed - charge(amount, costs)
                self.assertEqual(x["flow"], cash_flow)
                balance += cash_flow
                self.assertGreaterEqual(balance, 0)
            last = alone.daily[-1]
            payouts = sum(x["distribution"] for x in alone.daily)
            self.assertEqual(
                grouped.net[i], balance + payouts + gross(last["shares"], last["mark"])
            )


class RetailSignals(unittest.TestCase):
    def test_historical_units_rank_and_no_fallback(self):
        t = tape(240)
        d = 210
        t.marks[d - 126, :4] = [400000, 500000, 500000, 100000]
        t.marks[d - 199 : d - 126, 0] = 2_000_000
        t.marks[d - 75, 3] = 0
        t.members[d, 4] = False
        t.members[:d, 2] = False
        order = (2, 1, 0, 3, 4, 5, 6)
        original = rt.choose(t, d, order)
        self.assertEqual(original.eligible, (2, 1, 0, 5, 6))
        self.assertEqual(original.scores, (1, 1, 1.5, 0, 0))
        self.assertEqual(original.choice, t.flat)
        self.assertEqual(original.passes, (2, 1))
        # Convertir la série en prix bruts selon les unités historiques.
        for day, factor in ((d - 199, 2), (d - 126, 3), (d, 4)):
            t.splits[day, :4] = factor
            t.marks[:day, :4] *= factor
        t.splits[d + 1 :, 0] = 10
        t.marks[d + 1 :] *= 123
        t.members[d + 1 :] = False
        t.dividends[:, 2] = 4_000_000
        self.assertEqual(rt.choose(t, d, order), original)
        self.assertEqual(rt.choose(t, d, order, exclude=(0,)).choice, 2)
        self.assertEqual(rt.choose(t, d, order, exclude=(0, 2)).choice, 1)
        self.assertEqual(rt.choose(t, d, order, exclude=order).choice, t.flat)

    def test_random_draws_in_document_order_and_unconditional_consumption(self):
        scenarios = [
            ((4, 1, 3, 2), (4, 1, 2), 1),
            ((5, 2, 1), (2, 1), 7),
            ((), (), 7),
            ((3,), (3,), 3),
            ((2, 0), (), 7),
        ]
        picks = [
            rt.Pick(i, eligible, (), (), passes, active)
            for i in range(84)
            for eligible, passes, active in [scenarios[i % 5]]
        ]
        production = np.random.default_rng(5101)
        control = np.random.Generator(np.random.PCG64(5101))
        for common in (False, True):
            observed = rt.random_choices(picks, 7, production, 10000, common)
            uniforms = control.random(840000).reshape(10000, 84)
            for j, p in enumerate(picks):
                expected = np.full(10000, 7, dtype=int)
                pool = p.passes if common else p.eligible
                if not common or p.choice != 7:
                    for ix, key in enumerate(pool):
                        if key in p.passes:
                            u = uniforms[:, j]
                            expected[
                                (ix / len(pool) <= u) & (u < (ix + 1) / len(pool))
                            ] = key
                np.testing.assert_array_equal(observed[:, j], expected)


class RetailInputs(unittest.TestCase):
    def test_fixed_clock_alias_and_bar_cannot_supply_an_order(self):
        days = pd.DatetimeIndex(["2022-01-03", "2022-07-01"])
        names = ("META", "A", "B", "C", "D", "E", "")
        clock = names[:3]
        rows = []
        for day, times in zip(
            days,
            [
                ("21:00", "21:30", "21:31", "18:00", "18:00", "18:00"),
                ("17:00", "17:30", "17:31", "20:00", "20:00", "20:00"),
            ],
            strict=True,
        ):
            for ticker, time in zip(names[:-1], times, strict=True):
                symbol = "FB" if ticker == "META" and day == days[0] else ticker
                rows.append(
                    [
                        ticker + "#0",
                        symbol,
                        day,
                        f"{day.date()}T{time}:00Z",
                        31.005,
                        100,
                        30.50,
                        False,
                    ]
                )
        m = pd.DataFrame(
            rows,
            columns=[
                "security_id",
                "symbol",
                "date",
                "close_time",
                "close_price",
                "close_size",
                "bar_close",
                "matched",
            ],
        )
        marks, auction, sizes, quality = inputs.raw_auctions(m, days, names, clock)
        self.assertEqual(quality["early_closes"], 1)
        np.testing.assert_array_equal(auction[:, :2], 310050)
        np.testing.assert_array_equal(sizes[:, :2], 100)
        np.testing.assert_array_equal(marks[:, 2:-1], 305000)
        np.testing.assert_array_equal(auction[:, 2:-1], 0)
        smaller = inputs.raw_auctions(
            m[m.symbol.isin(["FB", "META", "A", "B"])], days, (*clock, ""), clock
        )
        for original, subset in zip((marks, auction, sizes), smaller[:3], strict=True):
            np.testing.assert_array_equal(original[:, :3], subset[:, :3])
        m.loc[0, "symbol"] = "META"
        with self.assertRaises(ValueError):
            inputs.raw_auctions(m, days, names, clock)

    def test_publication_age_and_accession(self):
        day = pd.DatetimeIndex(["2019-01-03"])

        def doc(date, as_of, tag):
            return pd.DataFrame(
                {
                    "accession": tag,
                    "as_of": pd.Timestamp(as_of),
                    "filed": pd.Timestamp(date),
                    "rank": range(1, 9),
                    "symbol": ["B", "A", "FB", "C", "D", "E", "F", "G"],
                }
            )

        old = doc("2017-07-01", "2017-03-31", "old")
        fresh = doc("2018-12-30", "2018-09-30", "fresh")
        amend = doc("2018-12-31", "2018-09-30", "amend")
        future = doc("2019-01-01", "2018-12-31", "future")
        self.assertEqual(inputs.publications(old, day, [0])[0][0].accession, "old")
        f, s = inputs.publications(pd.concat([amend, old, future, fresh]), day, [0])[0]
        self.assertEqual(f.accession, "fresh")
        self.assertEqual(s, ("B", "A", "META", "C", "D", "E", "F"))
        with self.assertRaises(ValueError):
            inputs.publications(old, pd.DatetimeIndex(["2019-02-01"]), [0])

    def test_corporate_actions_with_six_decimals_and_no_coincidence(self):
        t = tape()
        rates = pd.DataFrame(
            {"symbol": ["TA"], "ex_date": [t.days[1]], "rate": [1.234567]}
        )
        splits = pd.DataFrame(
            {"symbol": ["TA"], "ex_date": [t.days[2]], "new_rate": [4], "old_rate": [1]}
        )
        factors, div = inputs.distributions(t.days, t.names, rates, splits)
        self.assertEqual(factors[2, 0], 4)
        self.assertEqual(div[1, 0], 1234567)
        for bad in (
            rates.assign(rate=1.2345678),
            rates.assign(ex_date=t.days[2]),
            pd.concat([rates, rates]),
        ):
            with self.assertRaises(ValueError):
                inputs.distributions(t.days, t.names, bad, splits)


if __name__ == "__main__":
    unittest.main()
