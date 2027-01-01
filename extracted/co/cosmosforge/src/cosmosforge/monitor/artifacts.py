"""Read only known Harbor metadata paths and extract typed monitoring fields."""

import json
import re
from datetime import datetime
from functools import lru_cache
from itertools import islice
from pathlib import Path
from stat import S_ISREG

from .source import backend, epoch

def _http_status(codes):
    """Require HTTP/error context, rather than matching arbitrary log numbers."""
    return (rf"\b(?:http(?:/\d(?:\.\d)?)?|status(?:_code)?|error(?: code)?|"
            rf"response code)\s*[\"']?\s*[:=]?\s*(?:HTTP\s+)?(?:{codes})\b")


_CATEGORIES = (
    ("Capacity wait", r"admissionwait|capacity wait"),
    ("GPU unsupported", r"cuda dependency|require gpu|gpu support"),
    ("Build / dependency conflict", r"\bBuildDependencyConflict\b|\bResolutionImpossible\b|"
                                   r"incompatible package pins|conflicting dependency URLs"),
    ("Build / dependency error", r"\b(?:BuildDependencyError|DockerfileLimitError)\b"),
    ("Image overlay build timeout",
     r"environment preparation timed out[^\r\n]*[/\\]overlay\.log\b"),
    ("Image preparation timeout", r"\bBuildTimeout\b|environment preparation timed out"),
    ("Harbor network policy conflict", r"Static network policy inference cannot make a restricted phase"),
    ("API quota / billing", _http_status("402") + r"|insufficient balance|insufficient_quota"),
    ("API rate limit / overload", _http_status("429") + r"|rate.limit|high demand|overloaded"),
    ("API 5xx", _http_status("50[02349]") + r"|apiinternalservererror|internal server error"),
    ("Agent timeout", r"agenttimeouterror|agent execution timed out"),
    ("Verifier timeout", r"verifiertimeouterror|verifier execution timed out"),
    ("ACK verifier ephemeral storage", r"Pod ephemeral local storage usage exceeds"),
    ("ACK static image missing Compose", r"Compose checks require the Docker CLI and Compose plugin"),
    ("TBS invalid trace reference", r"Unknown trial or step"),
    ("Verifier artifact download", r"\bDownloadVerifierDirError\b"),
    ("Verifier sandbox unavailable", r"Required verifier sandbox unavailable:"),
    ("Pod / container", r"container not found|container not created|completed pod|"
                         r"unable to upgrade connection|pods? [\"']?[^ \n\"']+[\"']? not found"),
    ("Build / setup", r"environment preparation failed|build.{0,30}(failed|error)"),
    ("Oracle / missing Python dependency", r"Oracle missing Python dependency:"),
    ("Oracle execution", r"oracle solution exited"),
    ("Reward missing", r"reward.{0,25}(missing|not found|invalid)|rewardfilenotfound"),
    ("Network", r"connection (reset|refused)|name resolution|connecterror|enetunreach|"
                r"no internet route|network is unreachable|connection_failed"),
)
_PATTERNS = [(label, re.compile(pattern, re.IGNORECASE)) for label, pattern in _CATEGORIES]
_CHECKS = {"format", "rubrics", "tbs-analyze", "trace-audit", "ngrams", "oracle-nop", "oracle", "nop"}


def error_category(message):
    return next((label for label, pattern in _PATTERNS if pattern.search(message)),
                "Other execution error")


def read_json(path, root, max_bytes=512 * 1024):
    try:
        if not path.resolve().is_relative_to(root) or not S_ISREG(path.stat().st_mode):
            return {}
        with path.open("rb") as stream:
            content = stream.read(max_bytes + 1)
        value = json.loads(content) if len(content) <= max_bytes else {}
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError, RuntimeError):
        return {}


def task_root(root, row):
    return root / row["run_id"] / "harbor" / row["task_id"].replace("/", "__")


def dimensions(row):
    return {
        "run_id": row["run_id"], "task_id": row["rollout_task_id"] or row["task_id"],
        "owner": row["owner"], "workload": row.get("workload", "rollout" if row["kind"] == "rollout" else "review"),
        "backend": backend(row), "model": row["model"], "harness": row["harness"],
    }


def active_task(root, row):
    out = dimensions(row)
    out.update(
        job=row["task_id"],
        state="cancelling" if row["cancel_requested"] else row["state"],
        started_at=epoch(row["claimed_at"]),
        trial_index=row["trial_index"], trial_total=row["trial_total"],
    )
    if row["attempt_id"]:
        attempt = task_root(root, row) / str(row["attempt_id"])
        if out["workload"] in {"review", "trace-audit"}:
            review = read_json(attempt / "review-progress.json", root)
            stages = review.get("current")
            if isinstance(stages, list):
                out["stages"] = [stage for stage in stages if isinstance(stage, str) and stage in _CHECKS]
            number = review.get("attempt")
            if type(number) is int:
                out["attempt"] = number
        else:
            progress = read_json(attempt / "rollout-progress.json", root)
            number = progress.get("retrying_trial")
            if type(number) is int:
                out["retrying_trial"] = number
    return out


def directories(path, root, limit):
    try:
        if path.resolve().is_relative_to(root):
            return [p for p in islice(path.iterdir(), limit)
                    if not p.is_symlink() and p.is_dir()]
    except (OSError, RuntimeError):
        pass
    return []


def trial_paths(root, row):
    task = task_root(root, row)
    attempts = directories(task, root, 16)
    if row["attempt_id"]:
        attempts.append(task / str(row["attempt_id"]))
    for attempt in sorted(set(attempts)):
        if row["kind"] == "rollout":
            jobs = [p for p in directories(attempt, root, 64)
                    if p.name.startswith("cosmosforge-rollout")]
        else:
            jobs = [attempt / "oracle-nop" / "cosmosforge-eval",
                    attempt / "rubrics" / "cosmosforge-rubrics",
                    attempt / "tbs-analyze" / "cosmosforge-rubrics",
                    attempt / "trace-audit" / "cosmosforge-rubrics"]
            for stage, prefix in [("oracle-nop", "cosmosforge-eval"), ("rubrics", "cosmosforge-rubrics"),
                                  ("tbs-analyze", "cosmosforge-rubrics"), ("trace-audit", "cosmosforge-rubrics")]:
                jobs.extend(p / prefix for p in directories(attempt / "retries" / stage, root, 8))
                jobs.extend(p / stage / prefix
                            for p in directories(attempt / "retries" / stage, root, 8))
        for job in jobs:
            for trial in directories(job, root, 128):
                yield trial / "result.json"


def report_usage(root, row):
    if not row["report_path"]:
        return {}
    report = read_json(root / row["run_id"] / row["report_path"], root, 2 * 1024 * 1024)
    return attempt_usage(report)


def attempt_usage(report):
    """Use each attempt once, including checkpoints without a final trajectory."""
    out = {}
    for trial in report.get("trials", []):
        for attempt in trial.get("attempts") or [trial]:
            usage = attempt.get("agent_usage")
            if not isinstance(usage, dict):
                continue
            for field, name in (("trace", "trajectory.json"), ("partial_trace", "trajectory.json"),
                                ("partial_trace", "claude-code.partial.jsonl")):
                trace = attempt.get(field)
                if isinstance(trace, str) and Path(trace).name == name:
                    out[Path(trace).parent.parent] = usage
                    break
    return out


def token(value):
    return value if type(value) is int and value >= 0 else None


@lru_cache(maxsize=2)
def _archive_index(archive, mtime_ns):
    """Index retained Harbor results by the original queue job within a run."""
    with archive.open("rb") as stream:
        data = stream.read(16 * 1024 * 1024 + 1)
    if len(data) > 16 * 1024 * 1024:
        return {}
    records = json.loads(data)
    by_job = {}
    for record in records if isinstance(records, list) else ():
        if not isinstance(record, dict) or not isinstance(record.get("source_path"), str):
            continue
        path = Path(record["source_path"])
        value = record.get("result")
        if (len(path.parts) < 4 or path.parts[0] != "harbor" or ".." in path.parts
                or path.name != "result.json" or not isinstance(value, dict)):
            continue
        by_job.setdefault(path.parts[1], []).append((path, value))
    return by_job


def archived_results(root, row):
    run = root / row["run_id"]
    archive = run / "core" / "trial-records.json"
    try:
        stat = archive.stat()
        if not S_ISREG(stat.st_mode) or not archive.resolve().is_relative_to(root):
            return
        index = _archive_index(archive, stat.st_mtime_ns)
    except (OSError, ValueError, RuntimeError):
        return
    for path, value in index.get(task_root(root, row).name, ()):
        # The original path joins the report's usage even after trace expiry.
        yield run / path, value


def trial_results(root, row):
    for path in trial_paths(root, row):
        yield path, read_json(path, root)
    yield from archived_results(root, row)


def trials(root, row):
    saved = report_usage(root, row) if row["kind"] == "rollout" else {}
    seen = set()
    for path, value in islice(trial_results(root, row), 128):
        if not value.get("trial_name") or not isinstance(value.get("id"), str):
            continue
        if value["id"] in seen:
            continue
        try:
            stamp = datetime.fromisoformat(value["finished_at"].replace("Z", "+00:00"))
            if stamp.tzinfo is None:
                continue
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
        seen.add(value["id"])
        agent = (value.get("config") or {}).get("agent") or {}
        name = agent.get("name")
        out = dimensions(row)
        kind = ("rollout" if row["kind"] == "rollout" else
                name if name in ("oracle", "nop") else
                "trace-audit" if "trace-audit" in path.relative_to(root).parts else
                "tbs-analyze" if "tbs-analyze" in path.relative_to(root).parts else "rubrics")
        usage = saved.get(path.parent, {})
        stats = value.get("agent_result") or {}
        exc = value.get("exception_info") or {}
        out.update(
            id=value["id"], finished_at=stamp.timestamp(), kind=kind,
            workload=kind if kind in {"rollout", "tbs-analyze", "trace-audit"} else "review",
            model=agent.get("model_name") or out["model"], harness=name or out["harness"],
            error=error_category(f"{exc.get('exception_type', '')} {exc.get('exception_message', '')}")
            if exc else None,
        )
        for field, key in [("input_tokens", "n_input_tokens"),
                           ("cached_input_tokens", "n_cache_tokens"),
                           ("output_tokens", "n_output_tokens")]:
            out[field] = token(usage.get(field, stats.get(key)))
        yield out
