"""H24 en observation. Écrit une sélection horodatée avant l'enchère, sans transmettre d'ordre."""

from concurrent.futures import ThreadPoolExecutor
import fcntl
import hashlib
import json
import subprocess
import sys

import joblib
import numpy as np
import pandas as pd

from prepare_remaining_data import CACHE, ROOT, collect

sys.path.insert(0, str(ROOT / "src"))
from auction import parse_auction_day
from universe_clean import classify_security
import night_data as nd
import night_study as ns
from run_remaining_night_models import BASE

DATA = ROOT / "reports/lab_2026-11/remaining/H24"
NY = "America/New_York"
LAST_MORNING = "2027-01-29"


def archive_choice(path, archive=None):
    """Horodate chaque sélection dans un dépôt local isolé du travail de l'équipe."""
    archive = archive or CACHE / "prospective_commits"
    archive.mkdir(exist_ok=True, parents=True)

    def git(*args, check=True):
        return subprocess.run(["git", "-C", str(archive), *args], check=check, capture_output=True)

    with (archive / ".archive.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not (archive / ".git").exists():
            git("init", "-q")
        dest = archive / path.name
        data = path.read_bytes()
        if dest.exists() and dest.read_bytes() != data:
            raise ValueError(f"Sélection déjà scellée avec un contenu différent pour {path.name}")
        if not dest.exists():
            tmp = dest.with_suffix(".tmp")
            tmp.write_bytes(data)
            tmp.replace(dest)
        git("add", "--", dest.name)
        change = git("diff", "--cached", "--quiet", "--", dest.name, check=False)
        if change.returncode == 1:
            git(
                "-c",
                "user.name=Observateur H24",
                "-c",
                "user.email=h24@localhost",
                "-c",
                "commit.gpgSign=false",
                "commit",
                "-q",
                "-m",
                "Sélection " + path.name,
                "--",
                dest.name,
            )
        elif change.returncode != 0:
            change.check_returncode()


def live_batch(job):
    kind, names, begin, end, folder = job
    tag = hashlib.sha256(",".join(names).encode()).hexdigest()[:14]
    file = folder / f"{begin}_{end}_{kind}_{tag}.parquet"
    if file.exists():
        return pd.read_parquet(file)
    endpoint = "auctions" if kind == "auctions" else "bars"
    params = dict(
        symbols=",".join(names), start=str(begin), end=str(end) + "T23:59:59Z", limit=10000, asof="-", feed="sip"
    )
    if kind != "auctions":
        params.update(timeframe="1Day", adjustment=kind)
    rows = []
    while True:
        reply = collect._alpaca_get(collect.ALPACA_DATA_URL + "/v2/stocks/" + endpoint, params)
        for symbol, values in (reply[endpoint] or {}).items():
            for record in values:
                rows.append(
                    parse_auction_day(symbol, record) if kind == "auctions" else {"symbol": symbol, **record}
                )
        token = reply.get("next_page_token")
        if not token:
            break
        params["page_token"] = token
    df = pd.DataFrame(rows)
    df.to_parquet(file, index=False)
    return df


def collect_set(kind, symbols, begin, end, folder):
    groups = [(kind, symbols[k : k + 100], begin, end, folder) for k in range(0, len(symbols), 100)]
    with ThreadPoolExecutor(5) as pool:
        return pd.concat(list(pool.map(live_batch, groups)), ignore_index=True)


def main(benchmark=False):
    now = pd.Timestamp.now(tz=NY)
    calendar = collect._alpaca_get(
        collect.ALPACA_TRADING_URL + "/v2/calendar",
        dict(start=str((now - pd.Timedelta(days=12)).date()), end=str((now + pd.Timedelta(days=9)).date())),
    )
    days = pd.DataFrame(calendar)
    closes = pd.to_datetime(days.date + " " + days.close).dt.tz_localize(NY)
    cuts = closes - pd.Timedelta(minutes=15)
    target = next(
        (
            k
            for k in range(1, len(days))
            if cuts.iloc[k] > now and closes.iloc[k - 1] + pd.Timedelta(minutes=17) < now
        ),
        None,
    )
    if target is None or target + 1 >= len(days) or days.date.iloc[target + 1] > LAST_MORNING:
        return
    decision = days.date.iloc[target]
    cutoff = cuts.iloc[target]
    until = days.date.iloc[target - 1]
    # La barre quotidienne complète inclut des publications tardives. Ne jamais figer
    # demain avec un volume encore provisoire quelques minutes après la cloche.
    if now < pd.Timestamp(until, tz=NY) + pd.Timedelta(days=1, minutes=16):
        return
    begin = (pd.Timestamp(until) - pd.Timedelta(days=54)).date()
    first = DATA / "prospective" / (("reference-" + decision[:7]) + ".json" if benchmark else decision + ".json")
    if first.exists():
        archive_choice(first)
        print("Décision déjà scellée", first)
        return
    folder = CACHE / "live" / decision
    folder.mkdir(exist_ok=True, parents=True)
    asset_cache = folder / "assets.parquet"
    if not asset_cache.exists():
        assets = pd.DataFrame(
            collect._alpaca_get(
                collect.ALPACA_TRADING_URL + "/v2/assets", {"asset_class": "us_equity", "status": "active"}
            )
        )
        assets[["symbol", "exchange", "name", "tradable"]].to_parquet(asset_cache, index=False)
    assets = pd.read_parquet(asset_cache)
    assets = assets[
        assets.tradable & assets.exchange.isin(["NYSE", "NASDAQ", "ARCA", "AMEX", "BATS", "NYSEARCA", "TXSE"])
    ]
    types = assets.apply(lambda a: classify_security(a.symbol, a["name"], True), axis=1)
    cand = sorted(assets.loc[types.isin(["common", "adr"]), "symbol"].unique())
    raw = collect_set("raw", cand, begin, until, folder)
    raw["date"] = pd.to_datetime(raw.t, utc=True).dt.tz_convert(NY).dt.tz_localize(None).dt.normalize()

    def pivot(frame, col):
        return frame.pivot(index="date", columns="symbol", values=col).sort_index()

    if benchmark:
        month = pd.Period(decision, freq="M")
        formation = raw.loc[raw.date.dt.to_period("M") < month, "date"].max()
        if pd.isna(formation):
            raise ValueError("Formation du panier indisponible")
        raw = raw[raw.date <= formation]
        until = str(formation.date())
    money = pivot(raw.assign(money=raw.c * raw.v), "money")
    liq = money.rolling(20, min_periods=10).median()
    selected = pivot(raw, "c").iloc[-1].ge(5) & liq.iloc[-1].ge(100e6) & money.iloc[-1].gt(0)
    names = selected.index[selected].tolist()
    a = collect_set("auctions", names, begin, until, folder)
    raw = raw[raw.symbol.isin(names)].copy()
    adj = collect_set("all", names, begin, until, folder)[["symbol", "t", "c"]].rename(columns={"c": "adj_close"})
    bars = raw.merge(adj, on=["symbol", "t"])
    folder = folder / ("H23" if benchmark else "H24")
    folder.mkdir(exist_ok=True)
    sec = pd.DataFrame(
        {
            "security_id": names,
            "symbol": names,
            "security_type": "common",
            "too_short": False,
            "alive_at_end": True,
            "alias_symbols": [[] for _ in names],
            "exit_return_base": np.nan,
            "exit_return_optimistic": np.nan,
            "exit_return_pessimistic": np.nan,
        }
    )
    sec.to_parquet(folder / "listed.parquet", index=False)
    bars = bars.sort_values(["symbol", "date"]).rename(columns={"o": "open", "c": "close", "v": "volume"})
    bars["ts_utc"] = pd.to_datetime(bars.t, utc=True)
    bars["security_id"] = bars.symbol
    bars["ret_adj"] = bars.groupby("symbol").adj_close.pct_change(fill_method=None)
    bars["suspect_print"] = False
    bars["traded"] = bars.volume.gt(0)
    bars.to_parquet(folder / "prices.parquet", index=False)
    a = a.merge(bars[["symbol", "date", "open", "close"]], on=["symbol", "date"])
    a["matched"] = ((a.close_price / a.close - 1).abs() <= 0.02) | (
        a.close_price.isna() & ((a.open_price / a.open - 1).abs() <= 0.02)
    )
    a["security_id"] = a.symbol
    a.to_parquet(folder / "auctions.parquet", index=False)
    params = {"start": str(begin), "end": until, "limit": 1000}
    actions = []
    while True:
        r = collect._alpaca_get(collect.ALPACA_DATA_URL + "/v1/corporate-actions", params)
        actions.extend(dict(kind=k, **v) for k, events in r["corporate_actions"].items() for v in events)
        if not r.get("next_page_token"):
            break
        params["page_token"] = r["next_page_token"]
    events = pd.DataFrame(actions).drop_duplicates("id")
    events.to_parquet(folder / "actions.parquet", index=False)
    events.loc[events.kind.eq("cash_dividends")].to_parquet(folder / "cash.parquet", index=False)
    panel = nd.load_panel(
        folder / "prices.parquet",
        folder / "listed.parquet",
        folder / "auctions.parquet",
        end=until,
        dividends_path=folder / "cash.parquet",
        actions_path=folder / "actions.parquet",
    )
    night, day = ns.night_day(panel.open, panel.close, panel.factor_jump, panel.cash)
    vectors = []
    for f in (night, day):
        lg = np.log1p(f)
        vectors.extend([lg.iloc[-1], lg.rolling(5).sum().iloc[-1], lg.rolling(20).sum().iloc[-1]])
    vectors.extend([np.log1p(night).rolling(20, min_periods=10).std().iloc[-1], np.log1p(liq.iloc[-1])])
    x = pd.concat(vectors, axis=1).reindex(names)
    model_path = CACHE / "night_models/H24.joblib"
    model_digest = hashlib.sha256(model_path.read_bytes()).hexdigest()
    if model_digest != json.loads((DATA / "training.json").read_text())["sha256"]:
        raise ValueError("Le modèle diffère de la version figée.")
    saved = joblib.load(model_path)
    assert saved["features"] == BASE
    scores = (
        ns.past_night_score(night).iloc[-1].reindex(names).dropna()
        if benchmark
        else pd.Series(saved["model"].predict(x.to_numpy(dtype="float32")), index=names)
    )
    top = scores.sort_values(ascending=False, kind="stable").head(10)
    sealed = pd.Timestamp.now(tz="UTC")
    if sealed >= cutoff:
        raise SystemExit("Échéance dépassée pendant la collecte. Sélection périmée écartée.")
    first.parent.mkdir(parents=True, exist_ok=True)
    result = {
        "decision_session": decision,
        "max_input_session": until,
        "created_utc": sealed.isoformat(),
        "deadline_utc": cutoff.tz_convert("UTC").isoformat(),
        "model_sha256": model_digest,
        "considered_listed": len(cand),
        "eligible": len(names),
        "ranked_symbols": top.index.tolist(),
        "scores": top.values.tolist(),
    }
    if benchmark:
        result.update(
            rule="H23, somme des rendements log des 20 dernières nuits",
            formation=until,
            first_compared_decision=decision,
        )
        result.pop("model_sha256")
    with first.open("x") as f:
        json.dump(result, f, indent=2)
    archive_choice(first)
    print(result, flush=True)


if __name__ == "__main__":
    if "--cycle" in sys.argv:
        from settle_remaining_night import update

        try:
            main(benchmark=True)
            main()
        finally:
            update()
    else:
        main("--benchmark" in sys.argv)
