"""Modèles emboîtés, calibration chronologique et comparaisons appariées de H26."""

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.preprocessing import StandardScaler

from earnings_documents import numeric_features, word_counts
from events import holm

MODELS = ("prior", "numbers", "headline", "document")
SEED = 2603


def fit_on_train(estimator, inputs, train):
    estimator.fit(inputs[train])
    return estimator.transform(inputs)


def text_inputs(name, features, body_counts):
    if name == "headline":
        return word_counts(features.headline, headline=True), features[
            ["p_positive", "p_negative"]
        ].to_numpy()
    return body_counts, features[["body_positive", "body_negative"]].to_numpy()


def predict_fitted(features, body_counts, fitted):
    """Appliquer les coefficients sauvegardés à des annonces sans connaître leur réponse."""
    raw = numeric_features(features).to_numpy()
    numbers = np.column_stack([fitted["imputer"].transform(raw), np.isnan(raw)])
    predictors = sparse.csr_matrix(fitted["numeric_scale"].transform(numbers))
    forecasts = {"prior": np.full(len(features), fitted["prior"])}
    for name in MODELS[1:]:
        branch = fitted[name]
        if name != "numbers":
            counts, sentiment = text_inputs(name, features, body_counts)
            words = branch["tfidf"].transform(counts)
            tone = branch["tone_scale"].transform(sentiment)
            predictors = sparse.hstack([predictors, words, tone], format="csr")
        scores = branch["classifier"].decision_function(predictors).reshape(-1, 1)
        forecasts[name] = branch["calibrator"].predict_proba(scores)[:, 1]
    return pd.DataFrame(forecasts, index=features.index)


def fit_probabilities(features, body_counts, train_y, calibration_y):
    """Reçoit uniquement les étiquettes train/calibration, dans l'ordre des masques."""
    train = features.split.eq("train").to_numpy()
    cal = features.split.eq("calibration").to_numpy()
    test = features.split.eq("test").to_numpy()
    if (len(train_y), len(calibration_y)) != (int(train.sum()), int(cal.sum())):
        raise ValueError("Étiquettes mal alignées")
    raw = numeric_features(features).to_numpy()
    imputer = SimpleImputer(strategy="median", keep_empty_features=True)
    imputed = fit_on_train(imputer, raw, train)
    numeric_scale = StandardScaler()
    numbers = fit_on_train(
        numeric_scale, np.column_stack([imputed, np.isnan(raw)]), train
    )
    predictors = sparse.csr_matrix(numbers)
    prior = float(np.mean(train_y))
    fitted = {"prior": prior, "imputer": imputer, "numeric_scale": numeric_scale}
    forecasts = {"prior": np.full(test.sum(), prior)}
    for name in MODELS[1:]:
        branch = {}
        if name != "numbers":
            counts, sentiment = text_inputs(name, features, body_counts)
            branch["tfidf"] = TfidfTransformer(sublinear_tf=True)
            branch["tone_scale"] = StandardScaler()
            words = fit_on_train(branch["tfidf"], counts, train)
            tone = fit_on_train(branch["tone_scale"], sentiment, train)
            predictors = sparse.hstack([predictors, words, tone], format="csr")
        clf = LogisticRegression(
            solver="liblinear", C=1, max_iter=1000, random_state=SEED
        )
        clf.fit(predictors[train], train_y)
        scores = clf.decision_function(predictors).reshape(-1, 1)
        calibrator = LogisticRegression(C=1, max_iter=1000).fit(
            scores[cal], calibration_y
        )
        forecasts[name] = calibrator.predict_proba(scores[test])[:, 1]
        branch.update(classifier=clf, calibrator=calibrator)
        fitted[name] = branch
    return pd.DataFrame(forecasts, index=features.index[test]), fitted


def metrics(y, probability):
    if not len(y):
        return {}
    return {
        "n": len(y),
        "drop_rate": float(np.mean(y)),
        "mean_probability": float(np.mean(probability)),
        "brier": float(brier_score_loss(y, probability)),
        "log_loss": float(log_loss(y, probability, labels=[0, 1])),
        "auc": float(roc_auc_score(y, probability)) if len(np.unique(y)) == 2 else None,
        "accuracy": float(accuracy_score(y, probability >= 0.5)),
    }


def paired_test(table, draws=9999):
    months = pd.to_datetime(table.entry_day).dt.to_period("M")
    calendar = pd.period_range(months.min(), months.max(), freq="M")
    y = table.ret_base.lt(0).to_numpy(dtype=float)
    losses = table[list(MODELS)].sub(y, axis=0).pow(2)
    deltas = losses[list(MODELS[:-1])].rsub(losses.document, axis=0)
    sums = deltas.groupby(months).sum().reindex(calendar, fill_value=0).to_numpy()
    counts = months.value_counts().reindex(calendar, fill_value=0).to_numpy()
    n = len(calendar)
    rng = np.random.default_rng(SEED)
    starts = rng.integers(n, size=(draws, (n + 1) // 2))
    blocks = ((starts[:, :, None] + np.array([0, 1])) % n).reshape(draws, -1)[:, :n]
    weight = counts[blocks].sum(axis=1)
    if np.any(weight == 0):
        raise ValueError("Tirage de mois sans aucun événement")
    sampled = sums[blocks].sum(axis=1) / weight[:, None]
    observed = sums.sum(axis=0) / counts.sum()
    p = (1 + ((sampled - observed) <= observed).sum(axis=0)) / (draws + 1)
    low, high = np.quantile(sampled, [0.025, 0.975], axis=0)
    return pd.DataFrame(
        {
            "control": MODELS[:-1],
            "delta_brier": observed,
            "low95": low,
            "high95": high,
            "p_one_sided": p,
            "p_holm": holm(p).to_numpy(),
        }
    )
