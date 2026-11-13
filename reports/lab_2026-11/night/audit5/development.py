"""Essai à blanc protégé : lecture filtrée 2016-2024, aucune stratégie réelle.

Les empreintes sont contrôlées sur les octets opaques des fichiers d'origine.
Les fichiers mixtes ne sont décodés que par des lectures Arrow filtrées avant
conversion pandas. Les sorties vont dans audit5, jamais sur les paniers existants.
"""
import importlib.util
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as ds

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))
spec = importlib.util.spec_from_file_location("launcher_audit5", ROOT / "reports/run_night_study.py")
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)

original_read = pd.read_parquet
audit = {"lectures_filtrees": []}
article_dataset = ds.dataset(ROOT / "data/news/news_scored.parquet")
article_filter = (ds.field("available_at") >= pd.Timestamp("2016-01-01", tz="UTC")) & (ds.field("available_at") < pd.Timestamp("2025-01-01", tz="UTC"))
allowed_ids = article_dataset.to_table(columns=["id"], filter=article_filter).column("id")

def safe_read(path, columns=None, **kwargs):
    path = Path(path)
    if "holdout_" in str(path):
        raise RuntimeError("Chemin interdit")
    name = path.name
    dataset = ds.dataset(path)
    filt = None
    if name == "corporate_actions_dev.parquet":
        # Toutes les dates renseignées doivent appartenir au développement.
        for field in dataset.schema.names:
            if field.endswith("_date"):
                x = ds.field(field)
                part = x.is_null() | ((x >= "2016-01-01") & (x < "2025-01-01"))
                filt = part if filt is None else filt & part
    elif name in ("calendar.parquet", "auction_prices.parquet"):
        filt = (ds.field("date") >= pd.Timestamp("2016-01-01")) & (ds.field("date") < pd.Timestamp("2025-01-01"))
    elif name == "cash_dividends_dev.parquet":
        filt = (ds.field("ex_date") >= pd.Timestamp("2016-01-01")) & (ds.field("ex_date") < pd.Timestamp("2025-01-01"))
        if columns is None:
            columns = ["symbol", "ex_date", "rate"]
    elif name == "news_scored.parquet":
        filt = article_filter
    elif name == "news_links.parquet":
        filt = ds.field("id").isin(allowed_ids)
    elif name == "prices_dev.parquet":
        filt = (ds.field("ts_utc") >= pd.Timestamp("2016-01-01", tz="UTC")) & (ds.field("ts_utc") < pd.Timestamp("2025-01-01", tz="UTC"))
    elif name != "securities_dev.parquet":
        raise RuntimeError(f"Fichier hors liste autorisée : {path}")
    table = dataset.to_table(columns=columns, filter=filt)
    audit["lectures_filtrees"].append({"fichier": name, "lignes": table.num_rows, "filtre": str(filt)[:300]})
    return table.to_pandas()

pd.read_parquet = safe_read
launcher.OUT = OUT
original_prepare = launcher.prepare
prepared = None
def retain_prepare(*args):
    global prepared
    prepared = original_prepare(*args)
    return prepared
launcher.prepare = retain_prepare
with (OUT / "dry_run.log").open("w") as log, redirect_stdout(log):
    funnel = launcher.main(["--dry-run"])
panel = prepared["panel"]
audit["effectifs"] = funnel

# Comptages de lots seulement : aucune allocation ni aucun rendement de stratégie.
def lot_counts(members):
    cols = members.columns[members.any()]
    op, cl = panel.open[cols].to_numpy(), panel.close[cols].to_numpy()
    wanted = members[cols].to_numpy()
    jumps = panel.factor_jump[cols].to_numpy()
    dividend = panel.cash[cols].notna().to_numpy()
    exits = panel.exits["base"].reindex(cols).notna().to_numpy()
    last = launcher.ns._last_valid_step(op, cl)
    held = np.zeros(len(cols), dtype=bool)
    bought = np.full(len(cols), -1)
    rows = []
    extra_alerts = deferred_dividends = purchases = 0
    for t in range(len(op)):
        deferred = held & dividend[t] & (bought < t - 1)
        deferred_dividends += int(deferred.sum())
        held &= ~np.isfinite(op[t])
        held &= ~((last < 2*t) & exits)
        ordered = wanted[t] & ~held & (t < len(op)-1)
        executed = ordered & np.isfinite(cl[t])
        extra = executed & jumps[t]
        extra_alerts += int(extra.sum())
        rows += [{"date": str(panel.close.index[t].date()), "security_id": str(cols[i])} for i in np.flatnonzero(extra)]
        held &= ~np.isfinite(cl[t])
        held |= executed
        bought[executed] = t
        purchases += int(executed.sum())
    return {"achats_comptes_sans_montants": purchases, "achats_apres_operation_penalises": extra_alerts,
            "dividendes_apres_premiere_nuit_du_lot": deferred_dividends, "details_alertes": rows}

audit["lots_sans_rendements"] = {key: lot_counts(parts["top10"]) for key, parts in prepared["groups"].items()}
resolved_mask = panel.cash.notna()
resolved_alert = resolved_mask & panel.alert
resolved_doubtful = resolved_mask & panel.undetermined
audit["dividendes_resolus_mais_diagnostics_conserves"] = {
    "alertes": int(resolved_alert.sum().sum()),
    "ajustements_douteux": int(resolved_doubtful.sum().sum()),
    "details_douteux": [{"date": str(day.date()), "security_id": name} for day, name in resolved_doubtful.stack()[lambda x: x].index],
    "expositions_paniers": {
        key: {side: {"alertes": int((resolved_alert & members.shift(1, fill_value=False)).sum().sum()),
                     "douteux": int((resolved_doubtful & members.shift(1, fill_value=False)).sum().sum()),
                     "details": [{"date": str(day.date()), "security_id": name} for day, name in
                                 (resolved_doubtful & members.shift(1, fill_value=False)).stack()[lambda x: x].index]}
              for side, members in parts.items()} for key, parts in prepared["groups"].items()
    },
}

# Recalcul indépendant du rattachement et du rapport de facteurs sur les données brutes.
securities = safe_read(launcher.SECURITIES)
names = []
for row in securities.itertuples():
    names.append((row.security_id, row.symbol))
    names.extend((row.security_id, alias) for alias in row.alias_symbols)
names = pd.DataFrame(names, columns=["security_id", "symbol"]).drop_duplicates()
names = names[~names.symbol.duplicated(keep=False)]
divs = safe_read(launcher.DIVIDENDS, columns=["symbol", "ex_date", "rate"])
amounts = divs.merge(names, on="symbol").groupby(["security_id", "ex_date"]).agg(amount=("rate", "sum"), symbols=("symbol", "nunique"))
amounts = amounts[amounts.symbols == 1]
prices = safe_read(launcher.PRICES, columns=["security_id", "ts_utc", "close", "adj_close", "traded"])
prices = prices[prices.traded & prices.security_id.isin(panel.close.columns)].copy()
prices["date"] = prices.ts_utc.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
prices = prices.sort_values(["security_id", "date"])
prices["factor"] = prices.adj_close / prices.close
prices["previous"] = prices.groupby("security_id").close.shift()
prices["step"] = prices.factor / prices.groupby("security_id").factor.shift()
prices = prices.merge(amounts.amount.rename("amount"), left_on=["security_id", "date"], right_index=True, how="left")
actions = safe_read(launcher.ACTIONS)
events = []
for kind, symbol, date in launcher.nd.QUANTITY_ACTIONS:
    if symbol in actions and date in actions:
        part = actions.loc[actions.kind == kind, [symbol, date]].copy()
        part.columns = ["symbol", "date"]
        events.append(part)
events = pd.concat(events).dropna().merge(names, on="symbol")
events["date"] = pd.to_datetime(events.date)
events = events[["security_id", "date"]].drop_duplicates().assign(quantity=True)
prices = prices.merge(events, on=["security_id", "date"], how="left")
documented = prices.amount.notna() & ~prices.quantity.fillna(False).astype(bool)
error = abs(prices.step * (1 - prices.amount / prices.previous) - 1)
resolved = documented & np.isfinite(prices.step) & (error <= .005)
expected_pairs = set(zip(prices.loc[resolved, "date"], prices.loc[resolved, "security_id"]))
actual_pairs = set(panel.cash.stack().dropna().index)
audit["ecarts_rattachement"] = {
    "matrice_seule": [str(x) for x in sorted(actual_pairs - expected_pairs)[:20]],
    "recalcul_seul": [str(x) for x in sorted(expected_pairs - actual_pairs)[:20]],
}
if actual_pairs != expected_pairs:
    mismatch = pd.MultiIndex.from_frame(prices[["date", "security_id"]]).isin(list(actual_pairs ^ expected_pairs))
    prices.loc[mismatch].to_csv(OUT / "mismatch.csv", index=False)
jump = abs(prices.step - 1) > .02
audit["recalcul_independant"] = {
    "dividendes_telecharges_dev": len(divs), "operations_dev_toutes_dates_filtrees": len(actions),
    "nuits_documentees_sans_quantite": int(documented.sum()), "nuits_resolues": int(resolved.sum()),
    "nuits_resolues_differentes_de_la_matrice": len(actual_pairs ^ expected_pairs),
    "sauts_plus_2pct_avant": int(jump.sum()),
    "sauts_plus_2pct_resolus": int((jump & resolved).sum()),
    "sauts_plus_2pct_apres": int(panel.factor_jump.sum().sum()),
    "nuits_documentees_sans_quantite_erreur_moins_01pct": int((documented & (error <= .001)).sum()),
}
# Vérification économique ligne par ligne, rapport brut d'enchère et D brut.
auctions = safe_read(launcher.AUCTIONS)
matched = auctions[auctions.matched].set_index(["date", "security_id"])
prices["prev_date"] = prices.groupby("security_id").date.shift()
checks = prices.loc[resolved, ["security_id", "date", "prev_date", "amount"]].copy()
checks = checks.join(matched.open_price, on=["date", "security_id"])
checks = checks.join(matched.close_price.rename("prev_close"), on=["prev_date", "security_id"])
checks = checks[checks.open_price.notna() & checks.prev_close.notna()]
actual_night = launcher.ns.night_day(panel.open, panel.close, cash=panel.cash)[0].stack().dropna().rename("actual")
checks = checks.join(actual_night, on=["date", "security_id"])
checks["error"] = abs(checks.actual - ((checks.open_price + checks.amount) / checks.prev_close - 1))
audit["recalcul_independant"]["nuits_avec_deux_encheres_verifiees"] = len(checks)
audit["recalcul_independant"]["erreur_max_rendement_actionnaire"] = float(checks.error.max())
assert not (actual_pairs ^ expected_pairs)
assert checks.error.max() < 1e-12
audit["recalcul_independant"]["cas_KDP"] = checks[checks.security_id.str.startswith("KDP")][["date", "amount", "open_price", "prev_close", "actual", "error"]].to_dict("records")
(OUT / "development.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False, default=str) + "\n")
print(json.dumps({"lots": audit["lots_sans_rendements"], "recalcul": audit["recalcul_independant"]}, indent=2, ensure_ascii=False, default=str))
