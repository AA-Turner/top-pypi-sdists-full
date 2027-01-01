# @scry.entry
# id: code.model-trial-limits~d2aed168
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:openrouter", "openrouter", "topic:model-agnostic",
#        "model-agnostic", "topic:spend", "spend", "scope:runtime", "runtime"]
# summary: >
#   Ends a time-boxed trial of another model on a track. A track's
#   config.yaml names the trial model with the per-track provider keys
#   and adds a model_trial block (question, started_at, ends_at,
#   cap_usd, previous_model, fallback). At wake start the config is
#   returned without the provider keys, on previous_model, once the
#   period is over, the wakes of all trial tracks on that model have cost
#   cap_usd, or this track's last three wakes on it did not finish. The
#   originator gets one message per track when that happens. With
#   `fallback: none` the track never moves to another model: three
#   unfinished wakes file one action item and the trial goes on, a wake's
#   USD cap is cut to what is left of cap_usd, and at the end date or the
#   cap the track is turned off (manual.flag) before the wake starts.
#   Also: model trial, open-weight model, DeepSeek, Qwen, OpenRouter,
#   trial cap, switch back, fallback model, no Sonnet fallback,
#   halt_if_over, model_trial config key, question 1118, question 1135.
# rationale: >
#   The wake budget and the spend guard hold a single wake; nothing held
#   a cap or an end date across a week of wakes on two tracks.
# applies: >
#   starting or ending a model trial on a track, reading why a trial
#   track went back to its previous model or was turned off, changing a
#   trial's cap
# seeded_questions:
#   - "Why did my track stop using the trial model?"
#   - "How is the cap of a model trial enforced?"
#   - "model_trial config.yaml cap_usd ends_at previous_model"
#   - "How do I run a model trial with no fallback to Claude?"
# @scry.entry.end
"""Limits of a model trial, applied to a track's config at wake start."""
from __future__ import annotations

import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# The keys that point a track at another provider. They are dropped
# together when a trial ends.
PROVIDER_KEYS = (
    "model", "base_url", "api_key_env", "api_key_file", "max_output_tokens",
)
MAX_FAILED_IN_A_ROW = 3
# The wake budget's own default, for a config that names no max_usd.
DEFAULT_WAKE_USD = 10.0


def never_falls_back(block: dict) -> bool:
    """True when the block forbids moving the track to another model.

    Any ``fallback`` value but ``previous_model`` counts, so a typo keeps
    the track on the trial model.
    """
    return "fallback" in block and block["fallback"] != "previous_model"


def _epoch(value) -> "float | None":
    """Seconds since 1970 for a YAML timestamp or an ISO 8601 string."""
    if isinstance(value, datetime):
        stamp = value
    else:
        try:
            stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.timestamp()


def trial_wakes(root: Path, model: str, since: float) -> "list[dict]":
    """The wakes.tsv rows of wakes on *model* that started since *since*."""
    rows: list[dict] = []
    try:
        with (root / "agent" / "runtime" / "wakes.tsv").open() as fh:
            header = fh.readline().rstrip("\n").split("\t")
            for line in fh:
                if model not in line:
                    continue
                row = dict(zip(header, line.rstrip("\n").split("\t")))
                try:
                    started = float(row.get("started_at") or 0)
                except ValueError:
                    continue
                if row.get("model") == model and started >= since:
                    rows.append(row)
    except OSError:
        return []
    return rows


def _cost(row: dict) -> float:
    try:
        return float(row.get("cost_usd") or 0)
    except ValueError:
        return 0.0


def stop_reason(
    config: dict, root: Path, track: str, now: "float | None" = None,
) -> "str | None":
    """Why the trial in *config* is over for *track*, or None while it runs.

    Unfinished wakes end only a trial that may fall back. A block with a missing or unreadable field counts as over, so a typo
    cannot leave a trial without its limits.
    """
    block = config.get("model_trial")
    model = str(config.get("model") or "").strip()
    started = _epoch(block.get("started_at"))
    ends = _epoch(block.get("ends_at"))
    try:
        cap = float(block.get("cap_usd"))
    except (TypeError, ValueError):
        cap = None
    if not model or started is None or ends is None or cap is None:
        return ("its model_trial block is incomplete (model, started_at, "
                "ends_at and cap_usd are needed)")
    if (time.time() if now is None else now) >= ends:
        return f"the trial period ended at {block.get('ends_at')}"
    rows = trial_wakes(root, model, started)
    spent = sum(_cost(r) for r in rows)
    if spent >= cap:
        return f"the trial reached its cap: ${spent:.2f} of ${cap:.2f}"
    if never_falls_back(block):
        return None
    return unfinished_reason(rows, track, model)


def unfinished_reason(rows: "list[dict]", track: str,
                      model: str) -> "str | None":
    """Set when *track*'s last three wakes in *rows* did not finish."""
    mine = [r for r in rows if r.get("track") == track]
    last = mine[-MAX_FAILED_IN_A_ROW:]
    if len(last) == MAX_FAILED_IN_A_ROW and all(
            r.get("slept_clean") != "1" for r in last):
        return (f"its last {MAX_FAILED_IN_A_ROW} wakes on {model} did not "
                f"finish")
    return None


def _send_originator(root: Path, subject: str, body: str) -> bool:
    cmd = [
        "reflect", "track", "send", "originator", body,
        "--kind", "report", "--subject", subject, "--summary", body[:480],
    ]
    try:
        return subprocess.run(
            cmd, cwd=root, capture_output=True, timeout=30,
        ).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _run_reflect(root: Path, args: "list[str]") -> bool:
    try:
        return subprocess.run(
            ["reflect", *args], cwd=root, capture_output=True, timeout=30,
        ).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _file_action_item(root: Path, track: str, need: str) -> bool:
    return _run_reflect(root, [
        "question", "mint", need, "--kind", "do", "--need-type", "reminder",
        "--no-context-needed", "the reminder is the whole text",
    ])


def _marker(root: Path, track: str, block: dict, kind: str) -> Path:
    return (root / "agent" / "runtime" / "state"
            / f"model-trial-q{block.get('question', '0')}-{track}.{kind}")


def _write_marker(marker: Path, reason: str) -> None:
    try:
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(reason + "\n")
    except OSError as exc:
        print(f"⚠️  model trial marker not written: {exc}", file=sys.stderr)


def notify_once(root: Path, track: str, block: dict, reason: str,
                send=_send_originator) -> bool:
    """Tell the originator, once per track and question, that a trial ended."""
    question = block.get("question", "0")
    marker = _marker(root, track, block, "stopped")
    if marker.exists():
        return False
    if never_falls_back(block):
        after = ("The track is turned off (manual) and was not moved to "
                 "another model. Mail sent to it now waits.")
    else:
        after = (f"Its wakes now run on "
                 f"{block.get('previous_model') or 'the default model'} again.")
    body = (
        f"The model trial of question {question} is over on {track}: "
        f"{reason}. {after} "
        f"The model_trial block is still in the track's config.yaml."
    )
    if not send(root, f"Model trial ended on {track}", body):
        return False
    _write_marker(marker, reason)
    return True


def halt_if_over(
    track_dir: Path, root: Path, now: "float | None" = None,
    send=_send_originator,
) -> "str | None":
    """Turn off a no-fallback trial's track once the trial is over.

    Called before a wake starts. Returns the reason when the wake must not
    run; None for every other track.
    """
    try:
        import yaml
        config = yaml.safe_load((track_dir / "config.yaml").read_text()) or {}
        block = config.get("model_trial")
    except FileNotFoundError:
        return None
    except Exception as exc:  # noqa: BLE001
        print(f"⚠️  track config not read for the model trial: {exc}",
              file=sys.stderr)
        return None
    if not isinstance(block, dict) or not never_falls_back(block):
        return None
    reason = stop_reason(config, root, track_dir.name, now)
    if reason is None:
        return None
    from agent.runtime.track_flags import set_manual
    set_manual(track_dir)
    print(f"model trial over on {track_dir.name}: {reason}; track turned off",
          file=sys.stderr)
    notify_once(root, track_dir.name, block, reason, send=send)
    return reason


def _keep_on_trial(config: dict, root: Path, track: str, block: dict,
                   file_item) -> dict:
    """*config* for a wake of a no-fallback trial: same model, always."""
    model = str(config.get("model") or "").strip()
    started = _epoch(block.get("started_at"))
    try:
        cap = float(block.get("cap_usd"))
    except (TypeError, ValueError):
        return config
    if not model or started is None:
        return config
    rows = trial_wakes(root, model, started)
    failed = unfinished_reason(rows, track, model)
    marker = _marker(root, track, block, "unfinished")
    if failed and not marker.exists():
        need = (f"Model trial (question {block.get('question', '0')}): "
                f"{track}: {failed}. It stays on {model}; no fallback. "
                f"Read its wakes and say if it should stop.")
        if file_item(root, track, need):
            _write_marker(marker, failed)
    budget = dict(config.get("wake_budget") or {})
    try:
        per_wake = float(budget.get("max_usd", DEFAULT_WAKE_USD))
    except (TypeError, ValueError):
        per_wake = DEFAULT_WAKE_USD
    left = cap - sum(_cost(r) for r in rows)
    if 0 < left < per_wake:
        budget["max_usd"] = round(left, 4)
        return {**config, "wake_budget": budget}
    return config


def apply_trial(
    config: dict, root: Path, track: str, now: "float | None" = None,
    send=_send_originator, file_item=_file_action_item,
) -> dict:
    """*config* as this wake should read it.

    A ``fallback: none`` trial keeps its model and provider whatever
    happens; :func:`halt_if_over` is what ends it.

    Unchanged while the track has no model_trial block or its trial runs.
    Once the trial is over: without the provider keys and the block, on
    ``previous_model`` when the block names one.
    """
    block = config.get("model_trial")
    if not isinstance(block, dict):
        return config
    if never_falls_back(block):
        return _keep_on_trial(config, root, track, block, file_item)
    reason = stop_reason(config, root, track, now)
    if reason is None:
        return config
    print(f"model trial over on {track}: {reason}", file=sys.stderr)
    notify_once(root, track, block, reason, send=send)
    out = {k: v for k, v in config.items()
           if k not in PROVIDER_KEYS and k != "model_trial"}
    if block.get("previous_model"):
        out["model"] = block["previous_model"]
    return out
