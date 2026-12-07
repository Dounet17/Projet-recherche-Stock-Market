"""H18. Transformer entraîné de zéro, uniquement sur les cibles entièrement antérieures à 2022."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/remaining/monthly"
SEED = 42


class PriceTransformer(nn.Module):
    def __init__(self):
        super().__init__()
        self.input = nn.Linear(6, 384)
        self.position = nn.Parameter(torch.zeros(1, 12, 384))
        nn.init.normal_(self.position, std=0.02)
        # Des couches indépendantes dès l'initialisation.
        self.blocks = nn.ModuleList(
            [nn.TransformerEncoderLayer(384, 6, 1536, batch_first=True, dropout=0.1) for _ in range(6)]
        )
        self.output = nn.Linear(384, 1)

    def forward(self, x):
        x = self.input(x) + self.position
        for layer in self.blocks:
            x = layer(x)
        return self.output(x.mean(1)).squeeze(-1)


def main():
    from remaining_protocol import check_registered

    check_registered("H18")
    torch.manual_seed(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.set_num_threads(4)
    samples = pd.read_parquet(CACHE / "samples.parquet")
    train = samples.split.eq("train").to_numpy()
    tokens = np.load(CACHE / "tokens.npy")
    target = np.load(CACHE / "target.npy")
    mean = tokens[train].mean(axis=(0, 1), dtype=np.float64).astype("float32")
    scale = tokens[train].std(axis=(0, 1), dtype=np.float64).astype("float32")
    x = torch.from_numpy((tokens - mean) / scale).to(device)
    y = torch.from_numpy(target).to(device)
    model = PriceTransformer().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.0001)
    loss_fn = nn.MSELoss()
    indices = np.flatnonzero(train)
    generator = np.random.default_rng(SEED)
    trace = []
    print(device, len(indices), sum(p.numel() for p in model.parameters()), flush=True)
    for epoch in range(2):
        ordered = generator.permutation(indices)
        loss_sum = torch.zeros((), device=device)
        model.train()
        for start in range(0, len(indices), 256):
            idx = ordered[start : start + 256]
            optimizer.zero_grad(set_to_none=True)
            estimate = model(x[idx])
            loss = loss_fn(estimate, y[idx])
            loss.backward()
            optimizer.step()
            loss_sum += loss.detach() * len(idx)
            if start % (256 * 200) == 0:
                print(epoch + 1, start, flush=True)
        trace.append(float(loss_sum.item() / len(indices)))
    model.eval()
    test = np.flatnonzero(~train)
    with torch.inference_mode():
        pred = np.concatenate([model(x[test[k : k + 256]]).cpu().numpy() for k in range(0, len(test), 256)])
    saved = CACHE / "H18.pt"
    torch.save({"state": model.state_dict(), "mean": mean.tolist(), "scale": scale.tolist(), "seed": SEED}, saved)
    result = samples.loc[~train, ["date", "security_id"]].copy()
    result["score"] = pred
    result.to_parquet(CACHE / "H18_scores.parquet", index=False)
    receipt = {
        "model_sha256": hashlib.sha256(saved.read_bytes()).hexdigest(),
        "train_samples": int(train.sum()),
        "test_predictions": len(pred),
        "parameters": sum(p.numel() for p in model.parameters()),
        "epochs": 2,
        "train_loss": trace,
        "device": str(device),
        "torch": str(torch.__version__),
    }
    out = ROOT / "reports/lab_2026-11/remaining/H18"
    out.mkdir(exist_ok=True, parents=True)
    (out / "training.json").write_text(json.dumps(receipt, indent=2))
    print(receipt, flush=True)


if __name__ == "__main__":
    main()
