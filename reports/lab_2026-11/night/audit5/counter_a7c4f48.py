"""Contre-relecture a7c4f48 : données filtrées et aucun rendement de stratégie réel."""
import importlib.util
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as ds
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).parent / "counter_a7c4f48"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT / "src"))
import night_data as nd
import night_study as ns
import universe_clean as uc

result = {}
rng = np.random.default_rng(1048)
shape = (2048, 7)
values = rng.choice([np.nan, -.95, -.9, -.5, -.49999, 0., .99999, 1., 2., 3., 3.01], size=shape)
present = rng.random(shape) > .25
values[~present] = np.nan
rows, cols = np.where(present)
source = pd.DataFrame({"security_id": cols, "ret_adj": values[rows, cols]})
expected = uc.flag_suspect_prints(source).to_numpy()
actual = nd._price_rule(values, present)[rows, cols]
assert np.array_equal(actual, expected)
result["price_rule_synthetique"] = {"lignes_presentes": len(source), "ecarts": int((actual != expected).sum()),
    "cas": "absences de lignes, lignes présentes avec NaN, seuils inclusifs et fins de série"}

def f(values):
    return pd.DataFrame(values, index=pd.bdate_range("2024-01-29", periods=len(values)), columns=["A"], dtype=float)

# I8 : opération sur un lot détenu, ou avant son achat, et lot bloqué.
op, cl = f([10, 10, 11, 11]), f([10, 10, 11, 11])
operation = f([0, 1, 0, 0]).astype(bool)
members = f([0, 1, 0, 0]).astype(bool)
plain = ns.night_account(op, cl, members)
after = ns.night_account(op, cl, members, operation=operation)
pd.testing.assert_series_equal(plain.returns, after.returns)
assert np.isclose(after.prudent.iloc[-1], 1.1)
through = ns.night_account(f([10, 12, 11, 11]), cl, f([1, 0, 0, 0]).astype(bool), operation=operation)
assert np.isclose(through.prudent.iloc[-1], 1)
blocked = ns.night_account(f([10, np.nan, np.nan, 12]), f([10, np.nan, np.nan, 12]),
                           f([1, 0, 0, 0]).astype(bool), operation=f([0, 0, 1, 0]).astype(bool))
assert np.isclose(blocked.prudent.iloc[-1], 1)
assert np.isclose((1 + blocked.returns).prod(), 1.2)
result["I8"] = {"achat_apres_operation_prudent": float(after.prudent.iloc[-1]),
                 "lot_traversant_operation_prudent": float(through.prudent.iloc[-1]),
                 "lot_bloque_prudent": float(blocked.prudent.iloc[-1]), "ordres_principaux": "identiques"}

# I9 : oracle simple, indépendant de la vectorisation. Le cash réel n'existe
# que lorsque le chargeur dispose d'une clôture valide le jour du détachement.
checks = 0
for trial in range(80):
    n, width = 18, 4
    opens = rng.uniform(5, 50, (n, width))
    closes = rng.uniform(5, 50, (n, width))
    opens[rng.random(opens.shape) < .5] = np.nan
    closes[rng.random(closes.shape) < .5] = np.nan
    # Une disparition finale dans un des titres.
    opens[12:, 0] = np.nan
    closes[12:, 0] = np.nan
    paid = np.where(np.isfinite(closes) & (rng.random(closes.shape) < .2), rng.uniform(0, 2, closes.shape), 0)
    dates = pd.bdate_range("2024-01-02", periods=n)
    columns = list("ABCD")
    exits = pd.Series([-.5, np.nan, -.9, .1], index=columns)
    frames = [pd.DataFrame(x, index=dates, columns=columns) for x in (opens, closes, paid)]
    got = ns.executed_night(frames[0], frames[1], exits, frames[2]).to_numpy()
    want = np.full(got.shape, np.nan)
    for buy in range(n - 1):
        for j in range(width):
            if not np.isfinite(closes[buy, j]):
                continue
            found = False
            for sell in range(buy + 1, n):
                price = opens[sell, j] if np.isfinite(opens[sell, j]) else closes[sell, j]
                if np.isfinite(price):
                    want[buy + 1, j] = (price + paid[buy + 1:sell + 1, j].sum()) / closes[buy, j] - 1
                    found = True
                    break
            if not found and np.isfinite(exits.iloc[j]):
                want[buy + 1, j] = exits.iloc[j] # aucun dividende possible après la dernière clôture valide
            checks += 1
    np.testing.assert_allclose(got, want, atol=1e-13, equal_nan=True)
result["I9_oracle_cash_chargeable"] = {"achats_synthetiques_verifies": checks, "ecarts": 0}

late_cash = f([0, 1, 0, 5])
late_op = f([10, np.nan, np.nan, np.nan])
late = ns.executed_night(late_op, late_op, pd.Series({"A": -.5}), late_cash).iloc[1, 0]
result["I9_limite_cash_apres_sortie"] = {"rendement_code": float(late), "attendu_si_reglement_premiere_seance": -.4,
    "atteignable_par_load_panel": False,
    "raison": "cash exige traded et facteur fini, donc une clôture valide ; une distribution après dernière cotation ne peut être résolue"}

# Vérification de la borne avec des données inventées, entièrement en 2024.
import tempfile
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "annex.parquet"
    pd.DataFrame({"symbol": ["A", "B", "C"], "ex_date": ["2024-01-29", "2024-01-30", None],
                  "kind": ["forward_splits"] * 3}).to_parquet(path)
    bounded = nd._read_until(path, "symbol", "ex_date", pd.Timestamp("2024-01-29"), kind="forward_splits")
    assert bounded.symbol.tolist() == ["A"]
    missing = nd._read_until(path, "absent", "ex_date", pd.Timestamp("2024-01-29"))
    assert missing.empty
result["M2_synthetique"] = "borne inclusive, date nulle et champ absent vérifiés"

# Lectures protégées du développement. La protection est aussi appliquée à
# pq.read_table, maintenant utilisé directement par _read_until.
spec = importlib.util.spec_from_file_location("counter_launcher", ROOT / "reports/run_night_study.py")
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)
news_dataset = ds.dataset(ROOT / "data/news/news_scored.parquet")
article_filter = (ds.field("available_at") >= pd.Timestamp("2016-01-01", tz="UTC")) & (ds.field("available_at") < pd.Timestamp("2025-01-01", tz="UTC"))
allowed_ids = news_dataset.to_table(columns=["id"], filter=article_filter).column("id")
price_source = None
def safe_arrow(path, columns=None, **kwargs):
    path = Path(path)
    if "holdout_" in str(path):
        raise RuntimeError("Chemin interdit")
    dataset = ds.dataset(path)
    name = path.name
    filt = None
    if name == "corporate_actions_dev.parquet":
        for field in dataset.schema.names:
            if field.endswith("_date"):
                x = ds.field(field)
                part = x.is_null() | ((x >= "2016-01-01") & (x < "2025-01-01"))
                filt = part if filt is None else filt & part
    elif name == "cash_dividends_dev.parquet":
        filt = (ds.field("ex_date") >= pd.Timestamp("2016-01-01")) & (ds.field("ex_date") < pd.Timestamp("2025-01-01"))
    elif name in ("calendar.parquet", "auction_prices.parquet"):
        filt = (ds.field("date") >= pd.Timestamp("2016-01-01")) & (ds.field("date") < pd.Timestamp("2025-01-01"))
    elif name == "prices_dev.parquet":
        filt = (ds.field("ts_utc") >= pd.Timestamp("2016-01-01", tz="UTC")) & (ds.field("ts_utc") < pd.Timestamp("2025-01-01", tz="UTC"))
    elif name == "news_scored.parquet":
        filt = article_filter
    elif name == "news_links.parquet":
        filt = ds.field("id").isin(allowed_ids)
    elif name != "securities_dev.parquet":
        raise RuntimeError(f"Fichier hors liste autorisée : {path}")
    return dataset.to_table(columns=columns, filter=filt)
def safe_pandas(path, columns=None, **kwargs):
    global price_source
    frame = safe_arrow(path, columns=columns, **kwargs).to_pandas()
    if Path(path).name == "prices_dev.parquet":
        price_source = frame
    return frame
pd.read_parquet = safe_pandas
pq.read_table = safe_arrow
launcher.OUT = OUT
original_prepare = launcher.prepare
prepared = None
def retain_prepare(*args):
    global prepared
    prepared = original_prepare(*args)
    return prepared
launcher.prepare = retain_prepare
original_rule = nd._price_rule
rule_output = None
def retain_rule(returns, present):
    global rule_output
    rule_output = original_rule(returns, present)
    return rule_output
nd._price_rule = retain_rule
with (OUT / "dry_run.log").open("w") as log, redirect_stdout(log):
    funnel = launcher.main(["--dry-run"])
panel = prepared["panel"]

selected = price_source.security_id.isin(panel.close.columns)
selected_source = price_source.loc[selected]
expected = uc.flag_suspect_prints(selected_source).to_numpy()
days = selected_source.ts_utc.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
rows = panel.close.index.get_indexer(days)
cols = panel.close.columns.get_indexer(selected_source.security_id)
actual = rule_output[rows, cols]
assert np.array_equal(actual, expected)
result["price_rule_developpement"] = {"lignes": len(expected), "ecarts": int((actual != expected).sum())}

resolved = panel.cash.notna()
assert not (resolved & panel.undetermined).any().any()
result["B6"] = {"dividendes_resolus": int(resolved.sum().sum()),
    "resolus_douteux": int((resolved & panel.undetermined).sum().sum()),
    "resolus_alertes": int((resolved & panel.alert).sum().sum()),
    "alertes_conservees": [{"date": str(day.date()), "security_id": name} for day, name in
                          (resolved & panel.alert).stack()[lambda x: x].index]}
day, symbol = pd.Timestamp("2018-07-10"), "KDP#0"
result["KDP"] = {"cash": float(panel.cash.at[day, symbol]), "alert": bool(panel.alert.at[day, symbol]),
    "undetermined": bool(panel.undetermined.at[day, symbol]), "factor_jump": bool(panel.factor_jump.at[day, symbol]),
    "night_test": float(prepared["night"].at[day, symbol]),
    "bas_H23": bool(prepared["groups"]["H23"]["bas"].shift(1, fill_value=False).at[day, symbol])}
assert not result["KDP"]["alert"] and not result["KDP"]["undetermined"]
assert np.isclose(result["KDP"]["night_test"], (20.5 + 103.75)/123.66-1)
old = pd.read_csv(Path(__file__).parent / "baskets_top10.csv").sort_values(["hypothese", "mois", "security_id"]).reset_index(drop=True)
new = pd.read_csv(OUT / "baskets_top10.csv").sort_values(["hypothese", "mois", "security_id"]).reset_index(drop=True)
pd.testing.assert_frame_equal(old, new)
result["paniers_identiques_audit5"] = True
result["effectifs"] = funnel
(OUT / "checks.json").write_text(json.dumps(result, indent=2, ensure_ascii=False, default=str) + "\n")
print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
