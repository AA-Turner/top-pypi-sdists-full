"""Build compact results from admitted task versions and final queue reports."""

import math
import tomllib
from datetime import datetime

from cosmosforge.client.ladder import add_ladder_checks

from .. import artifacts


def stamp(value):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.timestamp() if parsed.tzinfo else None
    except (ValueError, AttributeError, OverflowError):
        return None


def properties(record):
    try:
        task = tomllib.loads(record.get("task.toml") or "")
    except (ValueError, TypeError):
        return {}
    meta = task.get("metadata")
    meta = meta if isinstance(meta, dict) else {}
    resource = task.get("environment")
    resource = resource if isinstance(resource, dict) else {}
    fields = {key: value.strip()[:180] for key in ("domain", "field", "method")
              if isinstance(value := meta.get(key), str) and value.strip()}
    for key in ("cpus", "memory_mb"):
        if type(value := resource.get(key)) in (float, int) and 0 < value <= 10**8:
            fields[key] = value
    return fields


def run_provenance(root, run_id):
    meta = artifacts.read_json(root / run_id / "meta.json", root, 64 * 1024 * 1024)
    started = stamp(meta.get("started_at"))
    records = {}
    for record in meta.get("task_provenance") or ():
        if not isinstance(record, dict) or not isinstance(record.get("upload"), dict):
            continue
        version = stamp(record["upload"].get("uploaded_at"))
        if version is not None and isinstance(record.get("task_id"), str):
            records[record["task_id"]] = (version, properties(record))
    return meta.get("user"), started, records


def measure(value):
    return value if type(value) in (int, float) and 0 <= value <= 10**12 else None


def trial_summary(trial, job, index, duration):
    usage = trial.get("agent_usage")
    usage = usage if isinstance(usage, dict) else {}
    reward = trial.get("reward")
    reward = reward if type(reward) in (float, int) and -10**12 <= reward <= 10**12 else None
    inp, out = measure(usage.get("input_tokens")), measure(usage.get("output_tokens"))
    return {"job": job, "index": index,
            "reward": reward, "error": bool(trial.get("error")),
            "has_trace": bool(trial.get("trace")),
            "steps": measure(usage.get("steps")) if not usage.get("partial") else None,
            "tokens": inp + out if inp is not None and out is not None and not usage.get("partial") else None, "job_seconds": duration}


def fact(root, row, provenance):
    owner, started, tasks = provenance
    dim = artifacts.dimensions(row)
    task, run, job = dim["task_id"], row["run_id"], row["task_id"]
    if owner != row["owner"] or started is None or task not in tasks:
        return None
    version, props = tasks[task]
    rollout = row["kind"] == "rollout"
    if not rollout and row["has_rubrics"] is False:
        return None
    final = row["finished_at"].timestamp()
    claim = row["claimed_at"]
    duration = measure(final - claim.timestamp()) if claim else None
    scope = root / run
    path = row.get("report_path")
    report = artifacts.read_json(scope / path, scope, 8 * 1024 * 1024) if path else {}
    done = row["state"] == "done"
    if rollout:
        split = row["trial_index"] is not None
        n = row["trial_total"]
        n = int(n) if n and n.isascii() and n.isdigit() and len(n) < 8 else report.get("n")
        try:
            ordinal = int(row["trial_index"]) if split else None
        except (ValueError, TypeError):
            return None
        trials = []
        for trial in report.get("trials") or ():
            if isinstance(trial, dict) and type(trial.get("index")) is int:
                trials.append(trial_summary(trial, job, ordinal if split else trial["index"], duration if split or n == 1 else None))
        if split and not trials:
            trials.append(trial_summary({"error": not done}, job, ordinal, duration))
        value = {"model": dim["model"], "harness": dim["harness"], "backend": dim["backend"],
                 "n": n if type(n) is int and n > 0 else None, "trials": trials, "done": done}
    else:
        check = next((item for item in report.get("checks", []) if item.get("name") == "rubrics"), None)
        if row["has_rubrics"] is None and check is None:
            return None
        ladder = {}
        if done and check:
            try:
                add_ladder_checks({"checks": [check]})
                ladder = check.get("ladder_check") or {}
            except (KeyError, TypeError, ValueError, AttributeError):
                pass
        failures = ladder.get("failures") or {}
        value = {"passed": ladder.get("passed") if type(ladder.get("passed")) is bool else None,
                 "failures": {key: failures[key] for key in ("P0", "P1", "P2") if type(failures.get(key)) is int},
                 "job": job}
    return (run, job, owner, task, version, "rollout" if rollout else "ladder",
            started, final, {**value, "properties": props})


def assemble_rollout(rows):
    values = [row["body"] for row in rows]
    first = values[0]
    n = first["n"]
    trials = sorted((trial for row in values for trial in row["trials"]), key=lambda trial: trial["index"])
    valid = [trial for trial in trials if not trial["error"] and trial["reward"] is not None]
    complete = (n is not None and len(trials) == len(valid) == n
                and all(row["done"] and row["n"] == n for row in values)
                and all(trial["index"] == i for i, trial in enumerate(trials, 1)))
    binary = complete and all(trial["reward"] in (0, 1) for trial in valid)
    wins = sum(trial["reward"] == 1 for trial in valid)
    status = ("mixed" if 0 < wins < n else "all_pass" if wins else "all_fail") if binary else (
        "nonbinary" if complete else "incomplete")
    reward = [trial["reward"] for trial in valid]
    return {"run": rows[0]["run"], "model": first["model"], "harness": first["harness"],
            "backend": first["backend"] if all(row["backend"] == first["backend"] for row in values) else "mixed",
            "n": n, "trials": trials, "graded": len(valid), "wins": wins, "status": status,
            "mean": math.fsum(reward) / n if complete else None,
            "best": max(reward) if complete else None, "pass": bool(max(reward) >= 1) if complete else None}
