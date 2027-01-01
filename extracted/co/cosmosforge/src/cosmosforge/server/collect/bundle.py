"""Convert retained Harbor trial data to the delivery layout."""

import json
import re
import shutil
from datetime import datetime
from itertools import chain
from pathlib import Path

import tomli_w

from cosmosforge.client.train.payload import inventory
from cosmosforge.server.storage import state

from .metadata import artifact_path


def write_json(path, value):
    with path.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def retained_file(root, path):
    if (not path.resolve().is_relative_to(root.resolve()) or path.is_symlink()
            or not path.is_file()):
        raise ValueError(f"Missing retained file {path.name}")
    return path


def tests_summary(root, trial):
    ctrf = trial / "verifier/ctrf.json"
    if ctrf.exists():
        return read_json(retained_file(root, ctrf))["results"]
    for name in ("test-stdout.txt", "pytest.txt"):
        log = trial / "verifier" / name
        if not log.exists():
            continue
        for line in reversed(retained_file(root, log).read_text(errors="replace").splitlines()):
            counts = re.findall(r"(\d+) (passed|failed|skipped|errors?|deselected|xfailed|xpassed)\b", line)
            if counts and re.search(r"\bin \d+(?:\.\d+)?s\b", line):
                return {"summary": {key: int(value) for value, key in counts}, "source": name}
    raise ValueError("Missing retained verifier test summary")


def artifact_sources(root, trial, declarations, missing):
    captured = trial / "artifacts"
    seen = {}
    for declaration in declarations:
        item = {"source": declaration} if isinstance(declaration, str) else declaration
        relative = artifact_path(item["source"])
        host_path = artifact_path(item.get("destination") or item["source"], absolute=False)
        previous = seen.get(relative)
        if previous is not None:
            if previous != host_path:
                raise ValueError(f"Multiple collected artifacts map to {item['source']}")
            continue
        seen[relative] = host_path
        source = captured / host_path
        if (not source.resolve().is_relative_to(captured.resolve())
                or not captured.resolve().is_relative_to(root.resolve())
                or source.is_symlink()):
            raise ValueError(f"Invalid retained artifact {item['source']}")
        if source.is_dir():
            inventory(source)
        elif not source.exists():
            missing.append({"source": item["source"], "status": "missing"})
            continue
        elif not source.is_file():
            raise ValueError(f"Unsupported artifact type: {item['source']}")
        yield source, relative


def trial_data(root, report, entry):
    trace = entry.get("trace")
    if not trace:
        raise ValueError("Missing retained ATIF trajectory")
    trace_path = retained_file(root, root / Path(trace))
    trial = trace_path.parent.parent
    trajectory = read_json(trace_path)
    steps = trajectory["steps"]
    if not isinstance(steps, list) or not steps or not all(isinstance(step, dict) and "step_id" in step for step in steps):
        raise ValueError("Invalid ATIF steps")
    result = read_json(retained_file(root, trial / "result.json"))
    started, finished = (datetime.fromisoformat(result[key].replace("Z", "+00:00"))
                         for key in ("started_at", "finished_at"))
    reward = entry["reward"]
    stored_reward = float(retained_file(root, trial / "verifier/reward.txt").read_text().strip())
    if reward != stored_reward:
        raise ValueError("Verifier reward does not match the final rollout report")
    score = {
        "reward": int(reward), "raw_reward": reward,
        "tests": tests_summary(root, trial), "agent": report["harness"], "model": report["model"],
        "agent_version": (result.get("agent_info") or {}).get("version"),
        "duration_sec": (finished - started).total_seconds(),
        "token_usage": entry.get("agent_usage") or result.get("agent_result"),
        "error": entry.get("error"), "hinted": False, "is_oracle": False, "agent_steps": len(steps),
    }
    return trial, steps, score


def trial_evidence(root, report, entry, declarations):
    try:
        trial, steps, score = trial_data(root, report, entry)
        missing = []
        sources = list(artifact_sources(root, trial, declarations, missing))
        score["missing_artifacts"] = missing
        # Check that the retained evidence can be represented in the delivery JSON.
        encoder = json.JSONEncoder(allow_nan=False)
        for value in chain(steps, (score,)):
            for _ in encoder.iterencode(value):
                pass
        return steps, score, sources
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        state.fail("rollout_artifacts_unavailable",
                   f"Latest rollout {root.name} trial {entry['index']}: {exc}")


def convert_trial(package, root, report, entry, declarations):
    index = entry["index"]
    steps, score, sources = trial_evidence(root, report, entry, declarations)
    run = f"run{index}"
    directory = package / run
    output = directory / "artifact"
    output.mkdir(parents=True)
    with (directory / "trajectory.jsonl").open("w", encoding="utf-8") as stream:
        for step in steps:
            stream.write(json.dumps(step, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n")
    for source, relative in sources:
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, destination, dirs_exist_ok=True)
        else:
            shutil.copy2(source, destination)
    write_json(directory / "score.json", score)
    return {"run": index, "directory": run, **{key: score[key] for key in
                                            ("reward", "error", "agent", "model", "agent_steps")}}


def check_source(source):
    try:
        inventory(source)
    except (OSError, ValueError) as exc:
        state.fail("task_packaging_failed", f"Cannot assemble source task: {exc}", 422)


def build(package, source, task_config, review, rollout, trials, root, receipt):
    try:
        shutil.copytree(source, package, ignore=lambda directory, names:
                        {".git", "review", "rollouts", "collect-manifest.json"}.intersection(names)
                        if Path(directory) == source else ())
        (package / "task.toml").write_text(tomli_w.dumps(task_config), encoding="utf-8")
    except (OSError, ValueError, TypeError) as exc:
        state.fail("task_packaging_failed", f"Cannot assemble source task: {exc}", 422)
    (package / "review").mkdir()
    write_json(package / "review/review-poll.json", review)
    output = package / "rollouts"
    output.mkdir()
    rows = []
    for entry in trials:
        try:
            rows.append(convert_trial(output, root, rollout, entry, task_config["artifacts"]))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            state.fail("rollout_artifacts_unavailable",
                       f"Latest rollout {receipt['rollout_run_id']} trial {entry['index']}: {exc}")
    write_json(output / "runs.json", {
        "task": package.name, "n_runs": len(rows), "successes": sum(row["reward"] for row in rows),
        "pass_rate": receipt["mean_at_n"], "model": rollout["model"], "agent": rollout["harness"], "runs": rows,
    })
