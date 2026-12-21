"""Contrôles exclusivement synthétiques de H34 et H35.

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 venv/bin/python -I tests/test_global_factors.py
"""

import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports")]
import download_global_factors as download
import run_global_factors as runner

import global_factors as gf
import global_factors_inference as inference


def simulated(region="us", seed=5, end=gf.END):
    rng = np.random.default_rng(seed)
    months = pd.period_range(gf.STARTS[region], end, freq="M", name="month")
    names = gf.EM_FUNDAMENTALS if region == "em" else gf.FUNDAMENTALS
    cols = [*gf.FACTORS, *gf.MOMENTUM, *names]
    panel = pd.DataFrame(rng.normal(0.005, 0.045, (len(months), len(cols))), index=months, columns=cols)
    panel["RF"] = 0.001
    panel["market"] = panel["Mkt-RF"] + panel.RF
    if region == "em":
        panel.loc[:"1992-06", "CMA"] = np.nan
    return panel


def mock_csv(folder, region):
    panel = simulated(region)
    manifest = {}
    groups = {
        "momentum": gf.MOMENTUM, "factors": gf.FACTORS,
        "fundamentals": gf.EM_FUNDAMENTALS if region == "em" else gf.FUNDAMENTALS,
    }
    for key, columns in groups.items():
        name = f"{region}_{key}.csv"
        frame = (panel[list(columns)] * 100).fillna(-99.99)
        frame.index = frame.index.strftime("%Y%m")
        frame = frame.rename(columns={
            "ME1 PRIOR1": "SMALL LoPRIOR", "ME2 PRIOR3": "BIG HiPRIOR",
            "ME2 BM4 OP4": "BIG HiBM HiOP", "ME1 BM2 OP1": "ME1 BM2 LoOP",
        })
        data = frame.to_csv().encode()
        (folder / name).write_bytes(data)
        manifest[name] = {"csv_sha256": hashlib.sha256(data).hexdigest(), "first": frame.index[0]}
    (folder / "manifest.json").write_text(json.dumps(manifest))
    return panel


class Loading(unittest.TestCase):
    def test_limit_with_spaces_and_stop_reading(self):
        def stream():
            yield b"   Average Value Weighted Returns -- Monthly  \n"
            yield b" ,test ,test2  \n"
            yield b"202411   , 1.0,2.0\n"
            yield b"202412, 3.0,4.0\n"
            raise AssertionError("lecture après fin 2024")

        payload, meta = download.monthly_csv(stream(), "momentum", 2)
        self.assertEqual(payload, b"month,test,test2\n202411,1.0,2.0\n202412,3.0,4.0\n")
        self.assertEqual(meta["months"], 2)

    def test_malformed_and_wrong_section(self):
        for data in (b",A\n202410,1\n202412,2\n", b",A\n202412,2,3\n", b",A\n202411,1\n"):
            with self.assertRaises(ValueError):
                download.monthly_csv(io.BytesIO(data), "factors", 1)
        with self.assertRaises(ValueError):
            download.monthly_csv(io.BytesIO(b"Average Equal Weighted Returns\n,A\n202412,3\n"),
                                 "momentum", 1)

    def test_three_schemas_scaling_dates_and_fingerprint(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for region in gf.STARTS:
                expected = mock_csv(folder, region)
                panel = gf.load_panel(region, folder, folder / "manifest.json")
                pd.testing.assert_frame_equal(panel, expected)
                with (folder / f"{region}_momentum.csv").open("ab") as stream:
                    stream.write(b"\n")
                with self.assertRaisesRegex(ValueError, "empreinte"):
                    gf.load_panel(region, folder, folder / "manifest.json")

    def test_hypotheses_locked_before_loading_data(self):
        with (
            patch.object(runner.registry, "require", side_effect=RuntimeError("bloqué")),
            patch.object(gf, "load_panel", side_effect=AssertionError("lecture")),
            self.assertRaisesRegex(RuntimeError, "bloqué"),
        ):
            runner.main()


class Selection(unittest.TestCase):
    def test_components_and_neutral(self):
        panel = simulated().iloc[:2]
        weights = pd.Series([0.25, 0.75], index=panel.index)
        plans = gf.allocations(panel, weights)
        for plan in plans.values():
            self.assertTrue((plan >= 0).all().all())
            np.testing.assert_allclose(plan.sum(axis=1), 1)
        fixed = plans["H34"].iloc[0]
        self.assertEqual(len(fixed[fixed > 0]), 10)
        self.assertAlmostEqual(fixed["ME1 PRIOR3"], 0.25)
        self.assertEqual(fixed["ME1 BM4 OP2"], 0)
        self.assertAlmostEqual(fixed["ME2 BM3 OP4"], 1 / 16)
        self.assertEqual(fixed["market"], 0)
        self.assertAlmostEqual(plans["passive"].iloc[0]["ME1 BM1 OP1"], 1 / 64)
        self.assertAlmostEqual(plans["passive"].iloc[0]["ME1 PRIOR1"], 1 / 12)
        np.testing.assert_allclose(plans["H35"][list(gf.WINNERS)].sum(axis=1), weights)
        self.assertEqual(plans["large_H34"].filter(regex="^ME1").values.sum(), 0)
        pd.testing.assert_frame_equal(plans["initial_H35"], plans["H35"].iloc[:1])

    def test_emerging_alternative_split(self):
        panel = simulated("em").iloc[:2]
        plans = gf.allocations(panel, pd.Series([0.25, 0.75], index=panel.index))
        self.assertNotIn("large_H34", plans)
        self.assertAlmostEqual(plans["H34"].iloc[0]["HiBM_HiOP"], 0.5)
        self.assertAlmostEqual(plans["H35"].iloc[1]["HiBM_HiOP"], 0.25)
        self.assertAlmostEqual(plans["passive"].iloc[0]["LoBM_HiOP"], 0.125)


class Causality(unittest.TestCase):
    def test_features_use_only_months_through_t_minus_three(self):
        panel = simulated()
        x, y = gf.model_inputs(panel)
        i = 130
        trend = np.log1p(panel.market.iloc[i - 26:i - 2])
        self.assertEqual(len(trend), 24)
        self.assertAlmostEqual(x.market_24.iat[i], trend.sum())
        self.assertAlmostEqual(x.risk_6.iat[i], trend.iloc[-6:].std())
        self.assertAlmostEqual(x.gap_12.iat[i], y.iloc[i - 14:i - 2].sum())
        modified = panel.copy()
        modified.iloc[i - 2:] = 0.10
        x2, y2 = gf.model_inputs(modified)
        self.assertNotEqual(y.iat[i], y2.iat[i])
        pd.testing.assert_frame_equal(x.iloc[:i + 1], x2.iloc[:i + 1])
        self.assertNotAlmostEqual(x.market_24.iat[i + 1], x2.market_24.iat[i + 1])

    def test_model_and_forecasts_invariant_to_future_data(self):
        panel = simulated()
        years = range(2003, 2006)
        fits = gf.train_models(panel, years)
        changed = panel.copy()
        changed.loc["2003-11":] = 0.02
        fits2 = gf.train_models(changed, years)
        self.assertEqual(fits[2004].end, pd.Period("2003-10"))
        for attr in ("mean", "scale", "beta"):
            pd.testing.assert_series_equal(getattr(fits[2004], attr), getattr(fits2[2004], attr))
        self.assertFalse(fits[2005].beta.equals(fits2[2005].beta))
        first = gf.forecast(panel.loc[:"2005-12"], fits, "2003-01")
        second = gf.forecast(changed.loc[:"2005-12"], fits2, "2003-01")
        pd.testing.assert_frame_equal(first.loc[:"2004-01"], second.loc[:"2004-01"])
        self.assertNotEqual(first.forecast.loc["2004-02"], second.forecast.loc["2004-02"])

    def test_mismatch_and_missing_month_rejected(self):
        panel = simulated(end="1993-12")
        fits = gf.train_models(panel, [1992, 1993])
        fits[1992] = fits[1993]
        with self.assertRaises(ValueError):
            gf.forecast(panel, fits, "1992-01")
        with self.assertRaises(ValueError):
            gf.model_inputs(panel.drop(panel.index[150]))

    def test_cold_start_and_weight_limits(self):
        models = gf.train_models(simulated(), range(1991, 2025))
        x = gf.forecast(simulated("ex_us"), models, "1991-01")
        self.assertEqual(x.index[~x.warmup][0], pd.Period("1993-02"))
        self.assertTrue((x.loc[x.warmup, "weight"] == 0.5).all())
        self.assertTrue(x.weight.between(0.25, 0.75).all())


class Accounting(unittest.TestCase):
    def test_entry_trade_and_exit_paid_exactly(self):
        months = pd.period_range("2000-01", periods=2, freq="M")
        returns = pd.DataFrame({"A": [0.1, -0.02], "B": [-0.9, 0.2]}, index=months)
        targets = pd.DataFrame({"A": [1, 0], "B": [0, 1]}, index=months)
        path = gf.account(returns, targets)
        c = gf.BASE_COST
        f = 0.995 ** (1 / 12)
        a = gf.CASH / (1 + c)
        b = a * 1.1 * f
        d = b * (1 - c) / (1 + c)
        e = d * 1.2 * f
        self.assertAlmostEqual(path.nav.iat[-1], e * (1 - c))
        self.assertAlmostEqual(path.order_cost.sum(), (a + b + d + e) * c)
        self.assertAlmostEqual(path.internal_cost.sum(), (1.1 * a + 1.2 * d) * (1 - f))
        self.assertAlmostEqual(path.rotation.iat[1], 2 / (1 + c))
        self.assertAlmostEqual((1 + path.net).prod(), path.nav.iat[-1] / gf.CASH)

    def test_passive_weights_drift_without_fee_or_implicit_rebalance(self):
        returns = pd.DataFrame({"A": [1.0, 1.0], "B": [0.0, 0.0]})
        targets = returns * 0 + 0.5
        static = gf.account(returns, targets.iloc[:1], 0)
        monthly = gf.account(returns, targets, 0)
        self.assertAlmostEqual(static.nav.iat[-1], 25_000)
        self.assertAlmostEqual(monthly.nav.iat[-1], 22_500)
        self.assertEqual(static.rotation.sum(), 0.0)

    def test_internal_cost_and_market(self):
        returns = pd.DataFrame(np.zeros((12, 3)), columns=["market", "ME2 PRIOR3", "ME1 BM1 OP1"])
        for j, annual in enumerate((0.0, 0.01, 0.005)):
            target = pd.DataFrame([np.eye(3)[j]], columns=returns.columns)
            for scale in (0, 1, 2):
                path = gf.account(returns, target, scale)
                fee = gf.BASE_COST * scale
                expected = gf.CASH * (1 - fee) / (1 + fee) * (1 - scale * annual)
                self.assertAlmostEqual(path.nav.iat[-1], expected)

    def test_entry_and_exit_for_every_rolling_window(self):
        panel = simulated().iloc[:24]
        returns = gf.assets(panel)
        weight = pd.Series(np.linspace(0.25, 0.75, len(panel)), index=panel.index)
        plans = gf.allocations(panel, weight)
        for key in ("market", "passive", "H34", "H35"):
            plan = plans[key]
            full = gf.account(returns, plan)
            for h in (1, 6, 24):
                rolling = gf.rolling_capital(returns, plan, full, h)
                for start in range(len(panel) - h + 1):
                    sample = returns.iloc[start:start + h]
                    if len(plan) == 1:
                        orders = plan.set_axis(sample.index[:1])
                    else:
                        orders = plan.iloc[start:start + h]
                    direct = gf.account(sample, orders)
                    self.assertAlmostEqual(direct.nav.iat[-1], rolling.iat[start], places=7)

    def test_reject_invalid_or_leveraged_accounts(self):
        returns = pd.DataFrame({"A": [0.2, 0.0], "B": [0.1, 0.0]})
        for row in ([1.2, -0.2], [1.2, 0], [np.nan, 0], [0.1, 0.1]):
            with self.assertRaises(ValueError):
                gf.account(returns, pd.DataFrame([row], columns=returns.columns))
        with self.assertRaises(ValueError):
            gf.account(returns, pd.DataFrame([[0, 1]], columns=["B", "A"]))


class Inference(unittest.TestCase):
    def test_drawdown_from_initial_cash(self):
        path = gf.account(pd.DataFrame({"market": [-0.1, -0.1]}), pd.DataFrame({"market": [1]}), 0)
        stats = inference.summarize(path, pd.Series([0, 0]))
        self.assertAlmostEqual(stats["max_drawdown"], -0.19)

    def test_bootstrap_exact_comparison_to_direct_resampling(self):
        draws = 117
        differences = pd.DataFrame({"x": [0.2, -0.3, 0.15, 0.05, 0.1, -0.02, 0.12]})
        test = inference.paired_blocks(differences, length=3, draws=draws, seed=2)
        starts = np.random.default_rng(2).integers(0, 7, (draws, 3))
        indices = ((starts[:, :, None] + np.arange(3)) % 7).reshape(draws, 9)[:, :7]
        draws_x = differences.x.to_numpy()[indices].mean(axis=1) * 12
        obs = differences.x.mean() * 12
        self.assertAlmostEqual(test.log_gap_annual.iat[0], obs)
        self.assertAlmostEqual(test.p.iat[0], (1 + (draws_x - obs >= obs).sum()) / (draws + 1))
        self.assertAlmostEqual(test.low_95.iat[0], np.quantile(draws_x, 0.025))
        self.assertAlmostEqual(test.high_95.iat[0], np.quantile(draws_x, 0.975))

    def test_identical_series_no_edge_and_holm_monotonicity(self):
        test = inference.paired_blocks(pd.DataFrame({"x": np.zeros(48)}), draws=31)
        self.assertEqual(test.p.iat[0], 1)
        adjusted = inference.holm(pd.Series([0.02, 0.03, 0.02, 0.8]))
        np.testing.assert_allclose(adjusted, [0.08, 0.08, 0.08, 0.8])

    def test_recovery_of_factor_exposure(self):
        panel = simulated()
        y = panel.RF + 0.003 + 0.9 * panel["Mkt-RF"] - 0.2 * panel["HML"]
        risk = inference.attribution(y, panel, True)
        self.assertAlmostEqual(risk["alpha_monthly"], 0.003)
        self.assertAlmostEqual(risk["Mkt-RF"], 0.9)
        self.assertAlmostEqual(risk["HML"], -0.2)
        self.assertAlmostEqual(risk["se_hac"], 0.0)

    def test_entire_pipeline_on_only_synthetic_data(self):
        panels = {key: simulated(key, i) for i, key in enumerate(gf.STARTS)}
        tables = runner.study(panels, draws=99)
        primary = tables["tests"].query("block == 12")
        self.assertEqual(set(primary.region), {"us", "ex_us"})
        self.assertEqual(len(primary), 10)
        self.assertEqual(len(tables["monthly"]), 408 + 408 + 396)
        gaps = tables["comparisons"].query("window == 'full' and scenario == 'central'")
        check = primary.merge(gaps, on=["region", "candidate", "benchmark"], validate="1:1")
        np.testing.assert_allclose(check.log_gap_annual_x, check.log_gap_annual_y, atol=1e-12)
        for row in tables["results"].itertuples():
            self.assertAlmostEqual(row.p_joint, primary.loc[primary.candidate == row.candidate, "p"].max())
        with self.assertRaises(ValueError):
            inference.aggregate(primary.iloc[:-1])


if __name__ == "__main__":
    unittest.main()
