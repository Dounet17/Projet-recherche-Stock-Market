"""Lecture unique de H26 ; --verify contrôle les scores des prévisions archivées."""

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from scipy import sparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from prepare_earnings_documents import CACHE, DATA, LAB, OUTPUT, ROOT

from earnings_document_models import (
    MODELS,
    fit_probabilities,
    metrics,
    paired_test,
    predict_fitted,
)
from earnings_document_prices import SCENARIOS, label_events
from registry import require


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def eligible(events):
    reason = np.select(
        [
            events.split.eq(""),
            ~events.liquid,
            ~events.observed_entry,
            events.ret_base.isna(),
            events.spy_return.isna(),
            events.prior_weak_spy.isna(),
        ],
        [
            "boundary",
            "prior_liquidity",
            "no_open",
            "unresolved_exit",
            "no_spy_open",
            "no_spy_history",
        ],
        default="scored",
    )
    return events.assign(status=reason)


def scope_metrics(table):
    scopes = {
        "all": np.ones(len(table), dtype=bool),
        "spy_below_prior_sma200": table.prior_weak_spy,
        "spy_at_or_above_prior_sma200": ~table.prior_weak_spy,
        "spy_falls_over_horizon": table.spy_return.lt(0),
        "spy_flat_or_rises_over_horizon": table.spy_return.ge(0),
        "TSLA": table.security_id.eq("TSLA#0"),
    }
    rows = []
    for scope, mask in scopes.items():
        subset = table.loc[mask]
        if subset.empty:
            continue
        for model in MODELS:
            result = metrics(subset.ret_base.lt(0), subset[model])
            rows.append(
                dict(
                    scope=scope,
                    model=model,
                    underperform_spy=subset.ret_base.lt(subset.spy_return).mean(),
                    mean_stock_return=subset.ret_base.mean(),
                    mean_spy_return=subset.spy_return.mean(),
                    **result,
                )
            )
    return pd.DataFrame(rows)


def calibration_bins(table):
    rows = []
    for model in MODELS:
        probability = table[model]
        bucket = np.minimum((probability * 10).astype(int), 9)
        for k in range(10):
            sub = table.loc[bucket.eq(k)]
            rows.append(
                {
                    "model": model,
                    "lower": k / 10,
                    "upper": (k + 1) / 10,
                    "n": len(sub),
                    "probability": sub[model].mean(),
                    "observed": sub.ret_base.lt(0).mean(),
                }
            )
    return pd.DataFrame(rows)


def evaluate(folder, table):
    by_scope = scope_metrics(table)
    by_scope.to_csv(folder / "metrics.csv", index=False)
    comparisons = paired_test(table)
    comparisons.to_csv(folder / "comparisons.csv", index=False)
    calibration_bins(table).to_csv(folder / "calibration.csv", index=False)
    sensitivity = []
    for scenario in SCENARIOS:
        response = table["ret_" + scenario]
        if response.isna().any():
            raise ValueError(f"Sortie de cote sans scénario {scenario}")
        for model in MODELS:
            sensitivity.append(
                dict(
                    scenario=scenario,
                    model=model,
                    changed=int((response.lt(0) != table.ret_base.lt(0)).sum()),
                    **metrics(response.lt(0), table[model]),
                )
            )
    pd.DataFrame(sensitivity).to_csv(folder / "exit_sensitivity.csv", index=False)
    vs_title = comparisons.loc[comparisons.control.eq("headline")].iloc[0]
    if (comparisons.delta_brier.lt(0) & comparisons.p_holm.lt(0.05)).all():
        return "lancee"
    return "echec" if vs_title.delta_brier >= 0 else "nulle"


def verify():
    manifest = json.loads((OUTPUT / "summary.json").read_text())
    for name, digest in manifest["outputs_sha256"].items():
        if file_hash(OUTPUT / name) != digest:
            raise ValueError(f"Résultats altérés dans {name}")
    table = pd.read_csv(OUTPUT / "predictions.csv.gz", float_precision="round_trip")
    if len(table) != manifest["samples"]["test"] or table[
        ["id", "accession", "doc_hash"]
    ].nunique().min() != len(table):
        raise ValueError("Nombre ou identité des annonces incohérents")
    comparisons = paired_test(table)
    saved = pd.read_csv(OUTPUT / "comparisons.csv")
    pd.testing.assert_frame_equal(
        comparisons, saved, check_exact=False, atol=1e-12, rtol=1e-12
    )
    pd.testing.assert_frame_equal(
        scope_metrics(table),
        pd.read_csv(OUTPUT / "metrics.csv"),
        check_exact=False,
        atol=1e-12,
        rtol=1e-12,
    )
    print(f"{len(table)} prévisions appariées, scores et empreintes vérifiés.")


def attach_forecasts(population, predictions):
    events = population.loc[population.split.eq("test")].rename(
        columns={"headline": "wire_headline"}
    )
    if not events.index.equals(predictions.index) or list(predictions.columns) != list(
        MODELS
    ):
        raise ValueError("Identités ou modèles désalignés")
    return events.join(predictions, validate="1:1")


def main(saved_digest=None):
    require("H26")
    if OUTPUT.exists():
        raise FileExistsError(f"Résultat déjà publié dans {OUTPUT}")
    events = pd.read_parquet(CACHE / "events.parquet")
    sentiment = pd.read_parquet(CACHE / "sentiment.parquet")
    events = events.merge(sentiment, how="left", on=["id", "accession"], validate="1:1")
    if (
        events[["p_positive", "p_negative", "body_positive", "body_negative"]]
        .isna()
        .any()
        .any()
    ):
        raise ValueError("Paire non disponible pour tous les modèles")
    if events[["id", "accession", "doc_hash"]].nunique().min() != len(events):
        raise ValueError("Source réutilisée")
    print("Alignement des ouvertures et de SPY.", flush=True)
    population = eligible(label_events(events, DATA))
    selected = population[population.status.eq("scored")].reset_index(drop=True)
    body = sparse.load_npz(CACHE / "body_counts.npz")
    if body.shape != (len(events), 2**17):
        raise ValueError("Matrice textuelle incompatible avec les événements")
    body = body[selected.matrix_row.to_numpy()]
    feature_cols = [
        "split",
        "headline",
        "eps",
        "eps_estimate",
        "sales",
        "sales_estimate",
        "sales_ok",
        "basis",
        "p_positive",
        "p_negative",
        "body_positive",
        "body_negative",
    ]
    checkpoint = CACHE / "predictors.joblib"
    if saved_digest is not None:
        if file_hash(checkpoint) != saved_digest:
            raise ValueError("Empreinte des modèles différente de celle annoncée")
        test_rows = selected.split.eq("test").to_numpy()
        predictions = predict_fitted(
            selected.loc[test_rows, feature_cols],
            body[test_rows],
            joblib.load(checkpoint),
        )
    else:
        if checkpoint.exists():
            raise FileExistsError(
                "Poids existants. Reprendre avec --resume-fitted et leur empreinte."
            )
        train = selected.loc[selected.split.eq("train"), "ret_base"].lt(0).to_numpy()
        cal = (
            selected.loc[selected.split.eq("calibration"), "ret_base"].lt(0).to_numpy()
        )
        print("Apprentissage et calibration des trois classifieurs.", flush=True)
        predictions, fitted = fit_probabilities(
            selected[feature_cols], body, train, cal
        )
        temp = checkpoint.with_suffix(".tmp")
        joblib.dump(fitted, temp, compress=3)
        temp.replace(checkpoint)
    test = attach_forecasts(selected, predictions)
    test["prior_weak_spy"] = test.prior_weak_spy.astype(bool)
    cols = [
        "id",
        "cik",
        "security_id",
        "accession",
        "doc_hash",
        "source_batch",
        "doc_length",
        "passage_kind",
        "passage_start",
        "passage_end",
        "created_at",
        "updated_at",
        "sec_at",
        "available",
        "entry_day",
        "end_day",
        "alive_at_end",
        "exit_imputed",
        "prior_weak_spy",
        "spy_return",
        *["ret_" + s for s in SCENARIOS],
        *MODELS,
    ]
    with tempfile.TemporaryDirectory(dir=LAB) as tmp:
        folder = Path(tmp) / "earnings_documents"
        folder.mkdir()
        test[cols].to_csv(
            folder / "predictions.csv.gz",
            index=False,
            compression={"method": "gzip", "mtime": 0},
        )
        status = evaluate(folder, test)
        flow = (
            population.assign(
                year=population.available.dt.tz_convert("America/New_York").dt.year,
                gone=~population.alive_at_end,
            )
            .groupby(["year", "status"], as_index=False)
            .agg(n=("id", "size"), issuers=("cik", "nunique"), gone=("gone", "sum"))
        )
        flow.to_csv(folder / "coverage.csv", index=False)
        scoped = selected.groupby("split").agg(
            n=("id", "size"),
            issuers=("cik", "nunique"),
            first_entry=("entry_day", "min"),
            last_outcome=("end_day", "max"),
        )
        files = [
            DATA / p
            for p in (
                "news/news_articles.parquet",
                "news/news_links.parquet",
                "sec/dev_filings.parquet",
                "universe_clean/prices_dev.parquet",
                "universe_clean/securities_dev.parquet",
                "calendar.parquet",
                "news/news_scored.parquet",
                "news/finbert/manifest.json",
            )
        ]
        files += sorted((DATA / "events/eight_k_times").glob("batch_*.parquet"))
        files += sorted((DATA / "events/exhibits").glob("batch_*.jsonl.gz"))
        inputs = {str(p.relative_to(DATA)): file_hash(p) for p in files}
        (folder / "inputs_sha256.json").write_text(json.dumps(inputs, indent=2) + "\n")
        meta = {
            "status": status,
            "code_commit": subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
            ).strip(),
            "protocol": "f8e1f92",
            "checkpoint_sha256": file_hash(checkpoint),
            "python": platform.python_version(),
            "sklearn": sklearn.__version__,
            "samples": {k: int(v) for k, v in scoped.n.items()},
            "issuers": int(test.cik.nunique()),
            "split_table": scoped.astype(str).to_dict("index"),
            "source_coverage": json.loads((CACHE / "coverage.json").read_text()),
            "finbert": json.loads((CACHE / "finbert.json").read_text()),
            "test_exit_imputed": int(test.exit_imputed.sum()),
            "test_delisted_by_dec2024": int((~test.alive_at_end).sum()),
            "outputs_sha256": {p.name: file_hash(p) for p in sorted(folder.iterdir())},
        }
        (folder / "summary.json").write_text(
            json.dumps(meta, indent=2, ensure_ascii=False) + "\n"
        )
        folder.rename(OUTPUT)
    verify()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument(
        "--resume-fitted",
        metavar="SHA256",
        help="Reprendre les poids déjà figés avant évaluation",
    )
    args = parser.parse_args()
    verify() if args.verify else main(args.resume_fitted)
