"""Cluster the synthetic payers into cohorts by payment frequency, ticket size and merchant mix (KMeans).

A targeting hypothesis to test, not a claim about real super.money users. k is picked by silhouette score
(3 to 6; 2 cohorts are too coarse to target). Writes data/payer_cohorts.csv and model/metrics.json.
Run: .venv/bin/python model/cohorts.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent


WORDS = [("Occasional", "Frequent"), ("Small-ticket", "Large-ticket"), ("Transfer payers", "Shoppers")]


def name(z: np.ndarray) -> str:
    """Name a cohort by its most distinctive feature (centroid in standard units), plus the second for nouns."""
    top = np.argsort(-np.abs(z))
    word = lambda i: WORDS[i][int(z[i] > 0)]
    if top[0] == 2:
        return word(2)
    noun = word(2).lower() if top[1] == 2 else "payers"
    return f"{word(top[0])} {noun}"


def run() -> dict:
    p = pd.read_csv(ROOT / "data" / "payers.csv")
    X = StandardScaler().fit_transform(np.column_stack([np.log(p.txns_month), np.log(p.avg_ticket), p.merchant_share]))
    scores, fits = {}, {}
    for k in range(3, 7):
        fits[k] = KMeans(k, n_init=10, random_state=42).fit(X)
        scores[k] = round(float(silhouette_score(X, fits[k].labels_, sample_size=5000, random_state=42)), 3)
    k = max(scores, key=scores.get)
    p["cohort"] = fits[k].labels_
    # number cohorts by size, largest first, so the ids are stable and readable
    order = p.cohort.value_counts().index.tolist()
    p["cohort"] = p.cohort.map({c: i + 1 for i, c in enumerate(order)})
    names = {i + 1: name(fits[k].cluster_centers_[c]) for i, c in enumerate(order)}
    seen = {}
    for c in sorted(names):  # two cohorts can share a description: number the repeats
        seen[names[c]] = seen.get(names[c], 0) + 1
        if seen[names[c]] > 1:
            names[c] += f" {seen[names[c]]}"
    p["cohort_name"] = p.cohort.map(names)
    p[["payer_id", "cohort", "cohort_name"]].to_csv(ROOT / "data" / "payer_cohorts.csv", index=False)
    metrics = {"k": k, "silhouette_by_k": scores, "features": ["log txns_month", "log avg_ticket", "merchant_share"],
               "cohorts": {names[c]: int(n) for c, n in p.cohort.value_counts().sort_index().items()}}
    (ROOT / "model" / "metrics.json").write_text(json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    print(run())
