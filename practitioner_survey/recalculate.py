"""Every figure of the practitioner survey (N = 12) from the single answers.

The answers are not part of this repository: the respondents were told that they are treated confidentially and reported
in aggregate. The results for every item and construct are in the CSV files next to this script.

Usage: python practitioner_survey/recalculate.py <file with the answers> [folder for the results]
The file holds one row per respondent: a number, a second column that is not used, and the 24 items PLI1 to PVI4.
Partial least squares: mode A, path weighting, standardized items, the convention of Hair et al. (2022)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE
BLOCKS = ["PLI", "PIT", "PCQ", "PSC", "PRU", "PVI"]


def pls(x, blocks, steps=5000):
    """Loadings, path coefficients onto the last block, R2 and outer weights; None if an item does not vary."""
    m, sd, n = x.mean(0), x.std(0, ddof=1), len(x)
    if (sd < 1e-12).any():
        return None
    z = (x - m) / sd
    unit = lambda w: [a / np.std(z[:, i] @ a, ddof=1) for a, i in zip(w, blocks)]
    w = unit([np.ones(len(i)) for i in blocks])
    last = len(blocks) - 1
    for _ in range(steps):
        y = np.column_stack([z[:, i] @ a for i, a in zip(blocks, w)])
        inner = np.zeros((last + 1, last + 1))
        inner[:last, last] = np.linalg.lstsq(y[:, :last], y[:, last], rcond=None)[0]
        inner[last, :last] = np.corrcoef(y.T)[last, :last]
        proxy = y @ inner
        new = unit([z[:, i].T @ proxy[:, k] / (n - 1) for k, i in enumerate(blocks)])
        done = max(np.abs(a - b).max() for a, b in zip(new, w)) < 1e-10
        w = new
        if done:
            break
    y = np.column_stack([z[:, i] @ a for i, a in zip(blocks, w)])
    for k, i in enumerate(blocks):
        if (z[:, i].T @ y[:, k]).sum() < 0:
            y[:, k], w[k] = -y[:, k], -w[k]
    load = [z[:, i].T @ y[:, k] / (n - 1) for k, i in enumerate(blocks)]
    b = np.linalg.lstsq(y[:, :last], y[:, last], rcond=None)[0]
    return {"loadings": load, "paths": b, "r2": 1 - ((y[:, last] - y[:, :last] @ b) ** 2).sum() / (y[:, last] ** 2).sum(), "weights": w, "mean": m, "sd": sd}


def alpha(x):
    k = x.shape[1]
    return k / (k - 1) * (1 - x.var(0, ddof=1).sum() / x.sum(1).var(ddof=1))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    d = pd.read_csv(sys.argv[1])
    items = list(d.columns[2:])
    x = d[items].to_numpy(float)
    blocks = [[k for k, n in enumerate(items) if n.startswith(b)] for b in BLOCKS]
    item = pd.DataFrame({"item": items, "mean": x.mean(0), "sd": x.std(0, ddof=1), "agree_5_to_7": (x >= 5).sum(0), "neutral_4": (x == 4).sum(0), "disagree_1_to_3": (x <= 3).sum(0), **{f"answer_{v}": (x == v).sum(0) for v in range(1, 8)}})
    fit = pls(x, blocks)
    person = np.column_stack([x[:, i].mean(1) for i in blocks])
    rows = []
    for b, i, l, k in zip(BLOCKS, blocks, fit["loadings"], range(6)):
        v = x[:, i]
        rest = [np.delete(v, r, 0).mean() - v.mean() for r in range(len(v))]
        rows.append({"construct": b, "items": len(i), "mean": v.mean(), "sd": v.std(ddof=1), "largest_change_without_one_respondent": np.abs(rest).max(), "ave": (l ** 2).mean(),
                     "composite_reliability": l.sum() ** 2 / (l.sum() ** 2 + (1 - l ** 2).sum()), "alpha": alpha(v), "correlation_with_PVI": np.corrcoef(person.T)[5, k]})
    construct = pd.DataFrame(rows)
    item["loading"] = np.concatenate(fit["loadings"])
    # heterotrait-monotrait ratios with absolute correlations
    r = np.abs(np.corrcoef(x.T))
    within = [r[np.ix_(i, i)][np.triu_indices(len(i), 1)].mean() for i in blocks]
    htmt = {f"{BLOCKS[a]}-{BLOCKS[b]}": r[np.ix_(blocks[a], blocks[b])].mean() / np.sqrt(within[a] * within[b]) for a in range(6) for b in range(a + 1, 6)}
    # bootstrap over respondents
    rng, draws = np.random.default_rng(20261228), []
    while len(draws) < 5000:
        f = pls(x[rng.integers(0, len(x), len(x))], blocks, steps=300)
        if f is not None and np.isfinite(f["paths"]).all():
            draws.append(f["paths"])
    lo, hi = np.quantile(np.array(draws), [0.025, 0.975], axis=0)
    path = pd.DataFrame({"path": [f"{b} to PVI" for b in BLOCKS[:5]], "expected_sign": ["+", "+", "+", "-", "-"], "estimate": fit["paths"], "low": lo, "high": hi})
    # prediction of every respondent from the other eleven
    miss, base = 0.0, 0.0
    for k in range(len(x)):
        f = pls(np.delete(x, k, 0), blocks)
        s = np.array([((x[k, i] - f["mean"][i]) / f["sd"][i]) @ w for i, w in zip(blocks, f["weights"])])
        miss, base = miss + (s[5] - s[:5] @ f["paths"]) ** 2, base + s[5] ** 2
    c = np.corrcoef(person.T)[np.triu_indices(6, 1)]
    facts = {"respondents": len(x), "r2": fit["r2"], "r2_leaving_one_out": 1 - miss / base, "htmt": htmt, "htmt_above_0.85": sum(v > 0.85 for v in htmt.values()), "pairs_of_constructs_with_positive_correlation": int((c > 0).sum()),
             "mean_correlation_between_constructs": c.mean(), "liquidity_mean_without_PLI3": x[:, [k for k in blocks[0] if items[k] != "PLI3"]].mean()}
    for name, t in (("items", item), ("constructs", construct), ("paths", path)):
        t.round(4).to_csv(OUT / f"{name}.csv", index=False)
    (OUT / "facts.json").write_text(json.dumps(facts, indent=1, default=float), encoding="utf-8")
    print(item.round(2).to_string(), construct.round(3).to_string(), path.round(3).to_string(), json.dumps(facts, indent=1, default=lambda v: round(float(v), 3)), sep="\n\n")


if __name__ == "__main__":
    main()
