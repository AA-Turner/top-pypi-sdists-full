"""Project version-scoped task rows, distributions, and account statistics."""

import csv
import io
import json
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from functools import lru_cache
from itertools import groupby
from statistics import median

from ..history import DAY
from .evidence import assemble_rollout
from .suppliers import is_supplier

PAGE_SIZE = 25
DIMENSIONS = ("owner", "folder", "domain", "field", "method", "model", "harness", "backend")
MEASURES = {
    "mean": ("Rollout mean@N", (0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1)),
    "steps": ("Agent steps per trial", (0, 10, 25, 50, 100, 200, 400)),
    "tokens": ("Total tokens per trial", (0, 100_000, 500_000, 1_000_000, 2_000_000, 5_000_000)),
    "job_seconds": ("Queue execution time per trial", (0, 300, 900, 1800, 3600, 7200)),
}


def tasks(db, since):
    # Keep all physical jobs from the latest retained run in each gate.
    query = """
    WITH scope AS MATERIALIZED (SELECT * FROM evidence WHERE finished>=?),
    candidates AS (
        SELECT owner,task,version,gate,run,started FROM scope
        GROUP BY owner,task,version,gate,run,started
    ), winners AS (
        SELECT *, row_number() OVER (
            PARTITION BY owner,task,version,gate ORDER BY started DESC,run DESC
        ) AS rank FROM candidates
    )
    SELECT s.* FROM scope s JOIN winners w USING(owner,task,version,gate,run)
    WHERE w.rank=1 ORDER BY owner,task,version,gate,finished,job
    """
    for (owner, task, version), group in groupby(db.execute(query, (since,)),
                                               key=lambda row: (row["owner"], row["task"], row["version"])):
        evidence = defaultdict(list)
        for row in group:
            evidence[row["gate"]].append({**row, "body": json.loads(row["body"])})
        props = {}
        for row in sorted(evidence["ladder"] + evidence["rollout"], key=lambda row: row["started"]):
            props.update(row["body"]["properties"])
        ladder = evidence["ladder"][-1] if evidence["ladder"] else None
        review = ({key: ladder["body"][key] for key in ("passed", "failures", "job")}
                  | {"run": ladder["run"]}) if ladder else None
        rollout = assemble_rollout(evidence["rollout"]) if evidence["rollout"] else None
        evaluated = bool(review and review["passed"] is not None and rollout and rollout["status"] != "incomplete")
        dual = bool(evaluated and review["passed"] and rollout["status"] == "mixed")
        yield {"owner": owner, "task": task, "version": version, "folder": task.partition("/")[0] if "/" in task else "",
               **props, "review": review, "rollout": rollout, "evaluated": evaluated, "dual": dual,
               "latest": max(row["finished"] for items in evidence.values() for row in items)}


@lru_cache(maxsize=2)
def catalog(path, epoch, days):
    with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=2)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        positions = {row["lane"]: row["stamp"] for row in db.execute("SELECT lane,stamp FROM cursors")}
        rows = list(tasks(db, epoch - days * DAY))
    return rows, positions


def dimension(row, key):
    if key in ("model", "harness", "backend"):
        return (row["rollout"] or {}).get(key) or ""
    return row.get(key) or ""


def totals(rows):
    population = Counter()
    for row in rows:
        review, roll = row["review"] or {}, row["rollout"] or {}
        population.update(["versions"])
        if review.get("passed") is not None:
            population.update(["ladder_assessed"])
        if review.get("passed") is True:
            population.update(["ladder_pass"])
        if roll.get("status") and roll["status"] != "incomplete":
            population.update(["rollout_assessed"])
        if roll.get("status") == "mixed":
            population.update(["rollout_pass"])
        if row["evaluated"]:
            population.update(["evaluated"])
        if row["dual"]:
            population.update(["dual"])
    return {key: population[key] for key in ("versions", "ladder_assessed", "ladder_pass",
                                              "rollout_assessed", "rollout_pass", "evaluated", "dual")}


def summary(rows, measure):
    _, breaks = MEASURES[measure]
    buckets = [0] * (len(breaks) - (measure == "mean"))
    eligible = samples = 0
    values = []
    for row in rows:
        roll = row["rollout"]
        if not roll:
            continue
        if measure == "mean":
            eligible += 1
            values.extend([roll["mean"]] if roll["mean"] is not None else [])
        else:
            eligible += len(roll["trials"])
            values.extend(trial[measure] for trial in roll["trials"] if trial[measure] is not None)
    for value in values:
        if value < breaks[0] or (measure == "mean" and value > breaks[-1]):
            continue
        index = next((i - 1 for i in range(1, len(breaks)) if value < breaks[i]), len(buckets) - 1)
        buckets[index] += 1
        samples += 1
    return {"measure": measure, "samples": samples, "eligible": eligible,
            "median": median(values) if values else None,
            "bins": [{"from": start, "to": breaks[i + 1] if i + 1 < len(breaks) else None, "count": count}
                     for i, (start, count) in enumerate(zip(breaks, buckets))]}


def grouped(rows, key, limit=None):
    groups = defaultdict(list)
    for row in rows:
        groups[dimension(row, key)].append(row)
    groups = sorted(groups.items(), key=lambda pair: (-len(pair[1]), pair[0]))
    return [{"value": name, **totals(items)} for name, items in groups[:limit]]


def select(rows, dimensions, cohort, search, band=None, measure="mean", unit="trial", outcome="", missing="", source=""):
    from .analysis import matches_band
    terms = (search or "").casefold().split()
    for row in rows:
        if cohort == "dual" and not row["dual"] or cohort == "evaluated" and not row["evaluated"]:
            continue
        if any(value and dimension(row, key) != value for key, value in dimensions.items()):
            continue
        if source and is_supplier(row) != (source == "supplier"):
            continue
        if missing and dimension(row, missing):
            continue
        if terms:
            haystack = " ".join(str(text) for text in [row["task"], *(dimension(row, key) for key in DIMENSIONS),
                                                        (row["review"] or {}).get("run", ""),
                                                        (row["rollout"] or {}).get("run", "")]).casefold()
            if not all(term in haystack for term in terms):
                continue
        if band is not None and not matches_band(row, band, measure, unit, outcome):
            continue
        yield row


def compact_row(row):
    if not row["rollout"]:
        return row
    roll = row["rollout"]
    return {**row, "rollout": {**roll, "trials": roll["trials"][:80], "trial_count": len(roll["trials"])}}


def sort_rows(rows, order):
    key = {
        "latest": lambda row: (-row["latest"], row["owner"], row["task"], -row["version"]),
        "task": lambda row: (row["task"], row["owner"], -row["version"]),
        "mean": lambda row: ((row["rollout"] or {}).get("mean") is None,
                             -(row["rollout"] or {}).get("mean", 0) if (row["rollout"] or {}).get("mean") is not None else 0,
                             row["task"], row["owner"], -row["version"]),
    }[order]
    return sorted(rows, key=key)


def report(rows, *, positions, days, cohort, search, dimensions, measure, group, order, offset, band,
           tab, unit, x, y, mode, row_by, outcome, missing, source, **_):
    from .analysis import analytics
    scope = list(select(rows, dimensions, "all", search, missing=missing, source=source))
    cohort_rows = list(select(scope, {}, cohort, None))
    matched = sort_rows(select(cohort_rows, {}, "all", None, band, measure, unit, outcome), order)
    return {"days": days, "positions": positions, "totals": totals(scope),
            "cohort_count": len(cohort_rows), "matching": len(matched),
            "accounts": grouped(scope, "owner"), "properties": grouped(cohort_rows, group, 30),
            "distribution": summary(cohort_rows, measure),
            "analysis": analytics(scope, cohort_rows, tab, measure, group, unit, x, y, mode, row_by),
            "options": {key: sorted({dimension(row, key) for row in rows} - {""})[:500] for key in DIMENSIONS},
            "rows": [compact_row(row) for row in matched[offset:offset + PAGE_SIZE]],
            "next": offset + PAGE_SIZE if offset + PAGE_SIZE < len(matched) else None}


def export(rows, *, cohort, search, dimensions, order, band, measure, unit, outcome, missing, source, **_):
    rows = sort_rows(select(rows, dimensions, cohort, search, band, measure, unit, outcome, missing, source), order)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Account", "Task", "Upload (Unix seconds)", "Domain", "Field", "Method",
                     "Review run", "Ladder PASS", "Rollout run", "Harness", "Model", "Backend",
                     "N", "Graded trials", "Full rewards", "Mean@N", "Best@N", "Pass@N",
                     "Rollout gate", "Dual pass"])

    def cell(value):
        # Avoid spreadsheet formulas in task names, metadata, and account labels.
        return "'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")) else value

    for row in rows:
        review, roll = row["review"] or {}, row["rollout"] or {}
        writer.writerow(map(cell, [row["owner"], row["task"], row["version"], row.get("domain"), row.get("field"),
                                  row.get("method"), review.get("run"), review.get("passed"), roll.get("run"),
                                  *(roll.get(key) for key in ("harness", "model", "backend", "n", "graded", "wins",
                                                             "mean", "best", "pass", "status")), row["dual"]]))
    return out.getvalue()
