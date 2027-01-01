"""Frozen f7452f6 addendum §2. Only the guarded family command supplies actual data."""
from __future__ import annotations

from collections import defaultdict
from math import ceil, fsum, sqrt

import numpy as np

A, POOL, IC = "H-EXP1-A", "H-EXP1-POOL", "H-EXP1-IC-EVAL"
SEEDS = {A: 20261116, POOL: 20261117, IC: 20261118}


def ranks(values):
    groups = defaultdict(list)
    for i, value in enumerate(values):
        groups[value].append(i)
    result = [0.] * len(values)
    ahead = 0
    for key in sorted(groups):
        tied = groups[key]
        for index in tied:
            result[index] = ahead + (len(tied) + 1) / 2
        ahead += len(tied)
    return result


def spearman(rows):
    scores = []
    for row in rows:
        confidence = row["confidence"]
        scores.append({"propose": (2, confidence), "watch": (1, 0.),
                       "reject": (0, -confidence)}[row["opinion"]])
    middle = (len(rows) + 1) / 2
    x = [v - middle for v in ranks(scores)]
    y = [v - middle for v in ranks([r["r"] for r in rows])]
    return fsum(a*b for a, b in zip(x, y)) / sqrt(fsum(a*a for a in x) * fsum(b*b for b in y))


def series(days, inputs):
    grouped = defaultdict(list)
    for row in inputs:
        grouped[row["D"], row["question"]].append(row)
    output: dict[str, list] = {q: [] for q in SEEDS}
    for day in days:
        pool = grouped[day, POOL]
        picks = grouped[day, A]
        roster = grouped[day, IC]
        p = fsum(x["r"] for x in pool) / len(pool) if pool else None
        if picks and p is None:
            raise ValueError("unmatched arm-A input")
        relative = [((1 if x["direction"] == "long" else -1) * (x["r"] - x["b"])
                     - (p - x["b"])) for x in picks] if p is not None else []
        output[A].append((fsum(relative), len(relative)))
        output[POOL].append((fsum(x["r"] - x["b"] for x in pool), len(pool)))
        output[IC].append((spearman(roster), 1) if roster else (0., 0))
    return output


def blocks(g, seed):
    starts = np.random.Generator(np.random.PCG64(seed)).integers(0, g, size=(10000, ceil(g/5)))
    return ((starts[:, :, None] + np.arange(5)) % g).reshape(10000, -1)[:, :g]


def bootstrap(pairs, question):
    indices = blocks(len(pairs), SEEDS[question])
    sums, counts = np.asarray(pairs, dtype=float).T
    theta = float(sums.sum() / counts.sum())
    n = counts[indices].sum(axis=1)
    valid = n > 0
    means = sums[indices].sum(axis=1)[valid] / n[valid]
    errors = means - theta
    hits = np.abs(errors) >= abs(theta) if question == POOL else errors >= theta
    return theta, (1 + int(hits.sum())) / (1 + len(means)), len(means)


def family(daily):
    results = {}
    for q, seed in SEEDS.items():
        pairs = daily[q]
        n = sum(count for _, count in pairs)
        sessions = sum(count > 0 for _, count in pairs)
        record = dict(seed=seed, G=len(pairs), n=n, sessions=sessions,
                      theta=None, p=None, valid=None, family_p=1., verdict="inconclusive",
                      reason="insufficient sample")
        if sessions >= 20 and n >= {A: 40, POOL: 300, IC: 20}[q]:
            theta, p, valid = bootstrap(pairs, q)
            record.update(theta=theta, valid=valid)
            if valid < 9500:
                record.update(reason="bootstrap failed")
            else:
                record.update(p=p, family_p=p, reason=None)
            if q == POOL:
                record["direction"] = "positive" if theta > 0 else "negative" if theta < 0 else "zero"
        results[q] = record
    bound = 1.
    for rank, q in reversed(list(enumerate(sorted(results, key=lambda k: results[k]["family_p"]), 1))):
        record = results[q]
        bound = min(bound, record["family_p"] * 3 / rank)
        record["adjusted_p"] = bound
        if record["p"] is not None:
            record["verdict"] = "supported" if record["p"] <= .05 and bound <= .10 else "not supported"
    return results
