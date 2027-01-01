"""Compute chart and table data over the selected result population."""

from collections import Counter, defaultdict
from itertools import groupby
from math import ceil, sqrt
from statistics import correlation, fmean, quantiles, stdev

from .suppliers import is_supplier
from .view import MEASURES, dimension, totals

USAGE = ("steps", "tokens", "job_seconds")


def trials(rows):
    for row in rows:
        roll = row["rollout"] or {}
        yield from (trial for trial in roll.get("trials", ()) if not trial["error"])


def sample_rows(rows, measure, unit):
    for row in rows:
        roll = row["rollout"] or {}
        scored = [t for t in trials([row]) if t["reward"] is not None]
        if measure == "mean":
            if roll.get("mean") is not None:
                yield roll["mean"], sum(t["reward"] == 1 for t in scored), len(scored)
            continue
        observed = [t for t in trials([row]) if t[measure] is not None]
        if unit == "task":
            if observed:
                yield (fmean(t[measure] for t in observed), sum(t["reward"] == 1 for t in observed),
                       sum(t["reward"] is not None for t in observed))
        else:
            for t in observed:
                yield t[measure], int(t["reward"] == 1), int(t["reward"] is not None)


def describe(values):
    if not values:
        return {}
    values = sorted(values)
    q = quantiles(values, n=100, method="inclusive") if len(values) > 1 else values * 99
    return dict(n=len(values), mean=fmean(values), sd=stdev(values) if len(values) > 1 else None,
                min=values[0], p25=q[24], median=q[49], p75=q[74], p90=q[89], p95=q[94], max=values[-1])


def bucket(value, measure):
    breaks = MEASURES[measure][1]
    if value < breaks[0] or (measure == "mean" and value > breaks[-1]):
        return None
    return next((i - 1 for i in range(1, len(breaks)) if value < breaks[i]),
                len(breaks) - (2 if measure == "mean" else 1))


def buckets(rows, measure, unit):
    breaks = MEASURES[measure][1]
    out = [dict(low=v, high=breaks[i + 1] if i + 1 < len(breaks) else None,
                n=0, wins=0, graded=0) for i, v in enumerate(breaks) if measure != "mean" or v != 1]
    for value, wins, graded in sample_rows(rows, measure, unit):
        idx = bucket(value, measure)
        if idx is not None:
            out[idx]["n"] += 1
            out[idx]["wins"] += wins
            out[idx]["graded"] += graded
    return out


def matches_band(row, band, measure, unit, outcome=""):
    return any(bucket(value, measure) == band and (
        not outcome or outcome == "full" and wins or outcome == "other" and graded > wins
    ) for value, wins, graded in sample_rows([row], measure, unit))


def split(rows, group):
    groups = defaultdict(list)
    for row in rows:
        groups[dimension(row, group)].append(row)
    return sorted(groups.items(), key=lambda pair: (-len(pair[1]), pair[0]))


def account(name, rows):
    observed = list(trials(rows))
    graded = [t for t in observed if t["reward"] is not None]
    ladder = [(row["review"] or {}).get("failures") or {} for row in rows]
    return {"value": name, **totals(rows), "trials": len(graded),
            "full": sum(t["reward"] == 1 for t in graded),
            "usage": {k: fmean(v) if (v := [t[k] for t in observed if t[k] is not None]) else None for k in USAGE},
            "tiers": {k: [sum(x[k] == 0 for x in ladder if k in x), sum(k in x for x in ladder)]
                      for k in ("P0", "P1", "P2")}}


def ranks(values):
    result = [0.0] * len(values)
    order = sorted(range(len(values)), key=values.__getitem__)
    start = 0
    for _, group in groupby(order, key=values.__getitem__):
        tied = list(group)
        end = start + len(tied)
        for index in tied:
            result[index] = (start + end + 1) / 2
        start = end
    return result


def kendall(points):
    ordered = sorted(points)
    ranks_y = {v: i for i, v in enumerate(sorted({b for _, b in points}), 1)}
    tree = [0] * (len(ranks_y) + 1)

    def prefix(index):
        count = 0
        while index:
            count += tree[index]
            index -= index & -index
        return count

    sign = seen = x_ties = 0
    for _, group in groupby(ordered, key=lambda point: point[0]):
        block = [ranks_y[b] for _, b in group]
        x_ties += len(block) * (len(block) - 1) // 2
        for i in block:
            sign += prefix(i - 1) + prefix(i) - seen
        for i in block:
            while i < len(tree):
                tree[i] += 1
                i += i & -i
        seen += len(block)
    y_ties = sum(n * (n - 1) // 2 for n in Counter(b for _, b in points).values())
    total = seen * (seen - 1) // 2
    divisor = sqrt((total - x_ties) * (total - y_ties))
    return sign / divisor if divisor else None


def regression(points):
    x, y = zip(*points) if points else ([], [])
    if len(x) < 2:
        return {}
    mx, my = fmean(x), fmean(y)
    xx, yy = sum((v - mx)**2 for v in x), sum((v - my)**2 for v in y)
    if x.count(x[0]) == len(x) or y.count(y[0]) == len(y) or not xx or not yy:
        return {}
    xy = sum((a - mx) * (b - my) for a, b in points)
    slope = xy / xx
    intercept = my - slope * mx
    residuals = [b - slope * a - intercept for a, b in points]
    r = max(-1, min(1, xy / sqrt(xx * yy)))
    return dict(r=r, spearman=correlation(ranks(x), ranks(y)), kendall=kendall(points),
                r2=r*r, slope=slope, intercept=intercept,
                mae=fmean(map(abs, residuals)), rmse=sqrt(fmean(v*v for v in residuals)))


def relation(rows, x, y, unit):
    pairs = []
    for row in rows:
        observed = [(t[x], t[y]) for t in trials([row]) if t[x] is not None and t[y] is not None]
        if unit == "task" and observed:
            pairs.append(tuple(map(fmean, zip(*observed))))
        elif unit == "trial":
            pairs.extend(observed)
    trend = [[] for _ in MEASURES[x][1]]
    for a, b in pairs:
        trend[bucket(a, x)].append(b)
    sampled = pairs[::max(1, ceil(len(pairs) / 1400))]
    return {"points": sampled, "n": len(pairs), "fit": regression(pairs),
            "x": describe([a for a, _ in pairs]), "y": describe([b for _, b in pairs]),
            "trend": [{"low": edge, "n": len(v), "mean": fmean(v) if v else None}
                      for edge, v in zip(MEASURES[x][1], trend)]}


def analytics(scope, cohort, tab, measure, group, unit, x, y, mode, row_by):
    if tab == "traces":
        groups = [("", cohort), *split(cohort, group)[:30]]
        breakdown = []
        for name, rows in groups:
            samples = list(sample_rows(rows, measure, unit))
            breakdown.append({"name": name, **describe([v for v, _, _ in samples]),
                              "wins": sum(w for _, w, _ in samples), "graded": sum(n for _, _, n in samples)})
        return {"bins": buckets(cohort, measure, unit), "breakdown": breakdown}
    if tab == "relation":
        if mode != "cross":
            return relation(cohort, x, y, unit)
        columns = split(cohort, group)[:12]
        rows = split(cohort, row_by)[:20]
        output = []
        for name, task_rows in rows:
            counts = defaultdict(list)
            for row in task_rows:
                counts[dimension(row, group)].append(row)
            output.append({"name": name, "cells": [totals(counts[col]) for col, _ in columns]})
        return {"columns": [name for name, _ in columns], "rows": output}
    supplier = [row for row in scope if is_supplier(row)]
    direct = [row for row in scope if not is_supplier(row)]
    return {"domains": grouped_counts(cohort, "domain"), "fields": grouped_counts(cohort, "field"),
            "methods": grouped_counts(cohort, "method"),
            "overall": account("", scope),
            "accounts": [account(name, rows) for name, rows in split(direct, "owner")],
            "supplier_batches": [{**account(folder, rows), "owner": rows[0]["owner"]}
                                 for folder, rows in split(supplier, "folder")]}


def grouped_counts(rows, key):
    return [{"name": name, "n": count} for name, count in sorted(
        Counter(dimension(row, key) for row in rows).items(), key=lambda pair: (-pair[1], pair[0]))]
