"""H26. Lire le passage de chaque pièce avec le FinBERT figé, hors ligne et sans cible."""

import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from huggingface_hub import snapshot_download
from prepare_earnings_documents import CACHE, DATA, REVISION, WEIGHTS
from transformers import AutoModelForSequenceClassification, AutoTokenizer


def main():
    events = pd.read_parquet(
        CACHE / "events.parquet", columns=["id", "accession", "headline", "passage"]
    )
    folder = Path(
        snapshot_download("ProsusAI/finbert", revision=REVISION, local_files_only=True)
    )
    with (folder / "pytorch_model.bin").open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != WEIGHTS:
            raise ValueError("Poids FinBERT différents du protocole")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.set_num_threads(4)
    tokenizer = AutoTokenizer.from_pretrained(folder, local_files_only=True)
    model = (
        AutoModelForSequenceClassification.from_pretrained(
            folder, local_files_only=True
        )
        .eval()
        .to(device)
    )
    if device == "cuda":
        model.half()
    labels = [model.config.id2label[i] for i in range(3)]

    def score(texts):
        unique = sorted(set(texts), key=lambda x: (len(x), x))
        values = []
        start = time.monotonic()
        with torch.inference_mode():
            for i in range(0, len(unique), 64):
                batch = tokenizer(
                    unique[i : i + 64],
                    padding=True,
                    truncation=True,
                    max_length=64,
                    return_tensors="pt",
                )
                logits = model(**batch.to(device)).logits.float()
                values.extend(logits.softmax(dim=1).cpu().numpy())
                if (i // 64) % 80 == 0:
                    print(
                        f"{i}/{len(unique)} passages, {time.monotonic() - start:.0f} s",
                        flush=True,
                    )
        return pd.DataFrame(values, index=unique, columns=labels)[
            ["positive", "negative"]
        ]

    cache_manifest = json.loads((DATA / "news/finbert/manifest.json").read_text())
    if (
        cache_manifest["revision"],
        cache_manifest["weights_sha256"],
        cache_manifest["max_length"],
        cache_manifest["text"],
    ) != (REVISION, WEIGHTS, 64, "headline"):
        sys.exit("Provenance des scores du titre incompatible")
    prior = pd.read_parquet(
        DATA / "news/news_scored.parquet",
        columns=["id", "headline", "p_positive", "p_negative"],
    )
    result = events.merge(prior, on=["id", "headline"], how="left", validate="1:1")
    missing = result.p_positive.isna() | result.p_negative.isna()
    if missing.any():
        titles = score(result.loc[missing, "headline"])
        result.loc[missing, ["p_positive", "p_negative"]] = titles.loc[
            result.loc[missing, "headline"]
        ].to_numpy()
    scores = score(result.passage)
    result[["body_positive", "body_negative"]] = scores.loc[result.passage].to_numpy()
    columns = ["p_positive", "p_negative", "body_positive", "body_negative"]
    if not np.isfinite(result[columns]).all().all():
        raise ValueError("Scores de sentiment manquants")
    result[["id", "accession", *columns]].to_parquet(
        CACHE / "sentiment.parquet", index=False
    )
    metadata = {
        "revision": REVISION,
        "weights_sha256": WEIGHTS,
        "max_tokens": 64,
        "torch": str(torch.__version__),
        "device": torch.cuda.get_device_name() if device == "cuda" else "CPU",
        "precision": "float16" if device == "cuda" else "float32",
        "events": len(result),
        "cached_headlines": int((~missing).sum()),
    }
    (CACHE / "finbert.json").write_text(json.dumps(metadata, indent=2) + "\n")


if __name__ == "__main__":
    main()
