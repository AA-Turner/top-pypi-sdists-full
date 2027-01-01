# @scry.entry
# id: code.wake-cost-backfill~d1927137
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:wake-cost", "wake-cost", "topic:model-pricing",
#        "model-pricing", "topic:benchmarks", "benchmarks", "backfill",
#        "scope:reflect-runtime", "reflect-runtime"]
# summary: >
#   Fills in the cost of wakes that ran on a model before it had a price:
#   empty cost cells of wakes.tsv from each wake's transcript, then
#   cost_usd and actual_cost_usd on the deliverables those wakes worked
#   on. Run by hand: python -m agent.runtime.benchmark.cost_backfill
#   --model ID [--apply]. Also: blank cost backfill, unpriced model,
#   actual_cost_usd null, cost-backfill ledger event, dry run.
# rationale: >
#   A wake on an unpriced model records no cost, so its deliverables have
#   no actual cost and cannot serve as estimate analogs. The transcript
#   still holds the usage, so the cost can be computed after the price is
#   added.
# applies: >
#   after adding a missing model price, repairing blank wake costs,
#   reading a cost-backfill ledger line
# seeded_questions:
#   - "How do I fill in wakes that recorded no cost?"
#   - "What does a cost-backfill ledger line mean?"
#   - "cost_backfill wakes.tsv deliverables"
# @scry.entry.end
"""Backfill of wake costs for a model that had no price when its wakes ran.

A wake's cost is the CLI's ``total_cost_usd`` when the transcript holds a
result message, else the sum of ``_cost_from_usage`` over its assistant
messages: the choice ``wake.py`` makes at wake end. Rows of
``wakes.tsv`` are filled in, never removed or reordered. A row whose
transcript is gone stays empty. A second run changes nothing.

No ``estimate_*`` field is touched.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import sys
import time
from contextlib import nullcontext
from pathlib import Path
from typing import Any

from agent.runtime.benchmark.records import Records
from agent.runtime.benchmark.bmk5_attribution import with_wakes
from agent.runtime.benchmark.record_ledger import now_iso

EVENT = "cost-backfill"
TSV_REL = Path("agent") / "runtime" / "wakes.tsv"
LOG_REL = Path("agent") / "runtime" / "state" / "cost-backfill.jsonl"
# Columns of wakes.tsv.
_WAKE_ID, _COST, _TRANSCRIPT, _MODEL = 0, 6, 8, 9


def transcript_cost(path: Path, model: str) -> float | None:
    """The cost a wake's end would record for this transcript, or None."""
    from agent.runtime.wake import _cost_from_usage, _get_model_pricing

    if _get_model_pricing(model) is None or not path.is_file():
        return None
    total, result_total, messages = 0.0, None, 0
    with path.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                rec = json.loads(line)
                kind, data = rec["type"], rec["data"]
            except (ValueError, KeyError, TypeError):
                continue
            if kind == "AssistantMessage":
                messages += 1
                total += _cost_from_usage(data.get("usage"), model) or 0.0
            elif kind == "ResultMessage":
                result_total = data.get("total_cost_usd")
    if result_total is not None:
        return float(result_total)
    return total if messages else None


def _rows(data: bytes) -> list[list[str]]:
    """Complete lines of the file, split on tabs."""
    text = data.decode("utf-8", errors="surrogateescape")
    return [line.split("\t") for line in text.split("\n")[:-1]]


def plan_rows(root: Path, data: bytes, model: str) -> dict[str, Any]:
    """Costs for the empty cells of *model*'s rows: ``fill`` and ``left``."""
    fill: dict[str, str] = {}
    left: list[str] = []
    for row in _rows(data):
        if len(row) <= _MODEL or row[_MODEL] != model or row[_COST] != "":
            continue
        path = Path(row[_TRANSCRIPT]).expanduser()
        cost = transcript_cost(path if path.is_absolute() else root / path, model)
        if cost is None:
            left.append(row[_WAKE_ID])
        else:
            fill[row[_WAKE_ID]] = f"{cost:.6f}"
    return {"fill": fill, "left": left}


def _filled(data: bytes, fill: dict[str, str]) -> bytes:
    """*data* with the empty cost cells of the named wakes written."""
    text = data.decode("utf-8", errors="surrogateescape")
    lines = text.split("\n")
    for i, line in enumerate(lines[:-1]):
        row = line.split("\t")
        if len(row) > _MODEL and row[_COST] == "" and row[_WAKE_ID] in fill:
            row[_COST] = fill[row[_WAKE_ID]]
            lines[i] = "\t".join(row)
    return "\n".join(lines).encode("utf-8", errors="surrogateescape")


def write_rows(tsv: Path, fill: dict[str, str], *, settle_s: float = 2.0) -> None:
    """Replace *tsv* with the filled file, losing no row a wake appends.

    Wakes append without a lock. The old file stays open, so what a wake
    writes to it, before or after the replace, is read and appended to
    the new one.
    """
    tmp = tsv.with_name(tsv.name + ".backfill.tmp")
    with tsv.open("rb") as old:
        data = old.read()
        tmp.write_bytes(_filled(data, fill))
        tmp.chmod(tsv.stat().st_mode & 0o777)
        with tmp.open("ab") as new:
            new.write(old.read())
        tmp.replace(tsv)
        time.sleep(settle_s)
        late = old.read()
        if late:
            with tsv.open("ab") as fh:
                fh.write(late)


def recorded_costs(data: bytes, model: str) -> dict[str, float]:
    """Wake id to cost for every *model* row that has one."""
    out: dict[str, float] = {}
    for row in _rows(data):
        if len(row) > _MODEL and row[_MODEL] == model and row[_COST]:
            try:
                out[row[_WAKE_ID]] = float(row[_COST])
            except ValueError:
                continue
    return out


def deliverable_changes(
    records: Records, model: str, costs: dict[str, float]
) -> list[tuple[str, dict[str, Any], dict[str, Any], list[str]]]:
    """(id, old extras, new extras, wake ids priced) for each row to change.

    An entry is priced when it ran on *model*, has a share and no cost,
    and its wake has a cost: the wake's cost times its share, as
    ``make_entry`` does. The sums come from ``with_wakes``.
    """
    out = []
    for record in sorted(
        records.deliverables(where=lambda ex: ex.get("wakes")), key=lambda r: r["id"]
    ):
        did, extras = record["id"], record["extras"]
        wakes, priced = [], []
        for w in extras["wakes"]:
            if not isinstance(w, dict):
                continue
            if (w.get("model") == model and w.get("cost_usd") is None
                    and w.get("share") is not None and w.get("wake_id") in costs):
                w = {**w, "cost_usd": round(costs[w["wake_id"]] * float(w["share"]), 6)}
                priced.append(w["wake_id"])
            wakes.append(w)
        if priced:
            out.append((did, extras, with_wakes(extras, wakes), priced))
    return out


def backfill(
    root: Path, db_path: Path, model: str, *, apply: bool = False,
    settle_s: float = 2.0,
) -> dict[str, Any]:
    """Fill wake rows, then deliverables. Without *apply*, only report."""
    if "claude" not in model.lower():
        raise ValueError("only Claude models: other wakes are priced differently")
    from agent.runtime.wake import _get_model_pricing

    if _get_model_pricing(model) is None:
        raise ValueError(f"no price for {model!r}; add it to ANTHROPIC_LIST_RATES in cost_aggregator/pricing.py first")
    tsv = Path(root) / TSV_REL
    log = Path(root) / LOG_REL
    log.parent.mkdir(parents=True, exist_ok=True)
    with (log.parent / "cost-backfill.lock").open("a") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        data = tsv.read_bytes()
        plan = plan_rows(Path(root), data, model)
        fill = plan["fill"]
        if apply and fill:
            write_rows(tsv, fill, settle_s=settle_s)
            with log.open("a", encoding="utf-8") as fh:
                for wake_id, cost in fill.items():
                    fh.write(json.dumps({
                        "at": now_iso(), "wake_id": wake_id, "model": model,
                        "cost_usd": float(cost),
                    }) + "\n")
        costs = recorded_costs(data, model)
        costs.update({k: float(v) for k, v in fill.items()})
        rows: list[dict[str, Any]] = []
        if Path(db_path).exists():
            records = Records.for_db(db_path)
            with records.write() if apply else nullcontext() as w:
                for did, old, new, priced in deliverable_changes(records, model, costs):
                    rows.append({
                        "id": did, "wakes": priced,
                        "actual_cost_usd": new.get("actual_cost_usd"),
                    })
                    if apply:
                        w.update(did, new, EVENT, "cost_backfill",
                                 note={"model": model, "priced_wake_ids": priced})
    return {
        "model": model, "applied": apply, "rows_filled": len(fill),
        "rows_left_empty": plan["left"],
        "cost_filled_usd": round(sum(float(v) for v in fill.values()), 6),
        "deliverables": rows,
    }


def main(argv: list[str] | None = None) -> int:
    from agent.lib.root import resolve_project_root
    from agent.lib.scry_path import resolve_project_db

    ap = argparse.ArgumentParser(prog="cost_backfill", description=__doc__.split("\n")[0])
    ap.add_argument("--model", required=True, help="the model id as in wakes.tsv")
    ap.add_argument("--apply", action="store_true", help="write (default: dry run)")
    args = ap.parse_args(argv)
    root = Path(resolve_project_root())
    try:
        res = backfill(root, resolve_project_db(root), args.model, apply=args.apply)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
