# <!-- @scry.entry
# id: code.wake-model-pick~be615699
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:wake-model"
#   - "wake-model"
#   - "topic:planner"
#   - "planner"
#   - "topic:weblab"
#   - "weblab"
#   - "planner-wake-model"
#   - "scope:lib"
#   - "lib"
# summary: >
#   Picks the model a wake runs on from the track's model ladder, one rung
#   from the previous pick at most, inside the track's floor and ceiling.
#   It gathers signs of thrashing from the previous wake of the same
#   instance (a followup carried over again, an unclean exit, failed
#   lands, many turns and no commit, a Model fit line in the report),
#   asks the planner model (Haiku 4.5) to choose among the allowed
#   rungs, falls back to a fixed rule when that call fails, writes the
#   pick to the holder's wake-model-picks.jsonl and to the event log as
#   wake.model_pick, and returns the model the wake should run on. With
#   the weblab planner-wake-model off (the default, C) the pick is only
#   logged and the track's configured model is kept. Also: planner wake
#   model, model pick, step up, step down, thrash signals, shadow mode,
#   wake.model_pick event, wake-model-picks.jsonl, Model fit line,
#   pick_wake_model, summarize_picks.
# rationale: >
#   The planner knows what a wake is for, so it can send light work to a
#   light model and thrashing work up a rung. The pick is logged before
#   any wake depends on it, so the originator can read the record and
#   decide whether to turn the weblab on.
# applies: >
#   changing how a wake's model is chosen, reading the pick log,
#   turning on the planner-wake-model weblab, counting what the planner
#   would have picked
# seeded_questions:
#   - "How does the planner choose a wake's model?"
#   - "Where is the wake model pick logged?"
#   - "What makes the planner step a model up?"
#   - "What does the planner-wake-model weblab do?"
# depends_on:
#   - "code.model-ladder~d5688d5e"
# @scry.entry.end -->
"""Pick a wake's model from the track's ladder (weblab planner-wake-model).

Runs once at the start of a wake, before the model is resolved. Never
raises: any failure gives the track's configured model.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable

from agent.lib.model_ladder import Ladder, clamp, load_ladder

WEBLAB_KEY = "planner-wake-model"
PICKS_FILE = "wake-model-picks.jsonl"
EVENT_TYPE = "wake.model_pick"
HIGH_TURNS = 80          # turns that count as many
_FIT_RE = re.compile(
    r"Model fit\s*(?:\(([^)]+)\))?\s*:\s*(bigger|smaller|as planned)", re.I)


@dataclass
class Signals:
    prev_wake_id: str = ""
    prev_model: str = ""
    prev_turns: int | None = None
    prev_clean: bool | None = None
    prev_commits: int | None = None
    carried_over: list[str] = field(default_factory=list)
    failed_lands: int = 0
    model_fit: str = ""        # bigger | smaller | as planned | ""

    @property
    def thrashing(self) -> bool:
        many = (self.prev_turns or 0) >= HIGH_TURNS and not self.prev_commits
        return bool(self.carried_over or self.failed_lands or many
                    or self.prev_clean is False or self.model_fit == "bigger")

    @property
    def easy(self) -> bool:
        small_and_clean = (self.prev_clean is True and not self.prev_commits
                           and (self.prev_turns or 999) <= 10)
        return not self.thrashing and (
            small_and_clean or self.model_fit == "smaller")


@dataclass
class Pick:
    wake_id: str
    track: str
    instance: int
    weblab: str                # C = shadow, T1 = applied
    ladder_source: str
    chosen: str
    previous: str              # the previous pick, or the baseline
    configured: str
    ran_on: str                # the model the wake actually runs on
    direction: str             # up | down | same
    reason: str
    by: str                    # llm | rule
    signals: dict
    open_followups: list[str]
    applied: bool
    at: str = ""


def weblab_treatment(root: Path) -> str:
    try:
        from agent.dashboard import weblab
        return weblab.box_default(root, WEBLAB_KEY)
    except Exception:  # noqa: BLE001
        return "C"


def read_last_pick(state_dir: Path) -> dict | None:
    try:
        lines = (state_dir / PICKS_FILE).read_text().splitlines()
    except OSError:
        return None
    for line in reversed(lines):
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict):
            return rec
    return None


def _prev_wake_row(wakes_tsv: Path, track: str, n: int, current: str):
    suffix = f"_n{n:03d}"
    try:
        lines = wakes_tsv.read_text().splitlines()
    except OSError:
        return None
    for line in reversed(lines[-4000:]):
        c = line.split("\t")
        if (len(c) >= 8 and c[1] == track and c[0] != current
                and c[0].endswith(suffix)):
            return c
    return None


def _count_commits(root: Path, track: str, t0: str, t1: str) -> int | None:
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "log", "--oneline", "--since", t0,
             "--until", t1, f"--author={track}@reflecttech.ai"],
            capture_output=True, text=True, timeout=8)
        return len(out.stdout.splitlines()) if out.returncode == 0 else None
    except Exception:  # noqa: BLE001
        return None


def _failed_lands(land_log: Path | None, wake_id: str) -> int:
    if land_log is None:
        return 0
    try:
        text = land_log.read_text()
    except OSError:
        return 0
    return sum(1 for ln in text.splitlines()
               if f"\t{wake_id}\t" in ln and "\tsteps\t" in ln
               and "outcome=failed" in ln)


def _model_fit(reports_dir: Path, wake_id: str) -> str:
    try:
        files = sorted(reports_dir.glob("*.md"))[-60:]
    except OSError:
        return ""
    for f in reversed(files):
        try:
            for m in _FIT_RE.finditer(f.read_text()):
                if (m.group(1) or "").strip() == wake_id:
                    return m.group(2).lower()
        except OSError:
            continue
    return ""


def open_followup_names(instance_dir: Path) -> list[str]:
    d = instance_dir / "followup"
    try:
        return sorted(p.name for p in d.glob("*.md"))
    except OSError:
        return []


def gather_signals(
    *, root: Path, track: str, n: int, wake_id: str, instance_dir: Path,
    last_pick: dict | None, land_log: Path | None = None,
    wakes_tsv: Path | None = None, reports_dir: Path | None = None,
) -> Signals:
    sig = Signals()
    open_now = open_followup_names(instance_dir)
    prior = set((last_pick or {}).get("open_followups") or [])
    sig.carried_over = [f for f in open_now if f in prior]
    row = _prev_wake_row(wakes_tsv or root / "agent/runtime/wakes.tsv",
                         track, n, wake_id)
    if row:
        sig.prev_wake_id = row[0]
        sig.prev_clean = row[4] == "1"
        sig.prev_turns = int(row[5]) if row[5].isdigit() else None
        sig.prev_model = row[9] if len(row) > 9 else ""
        try:
            fmt = "%Y-%m-%dT%H:%M:%SZ"
            t0 = time.strftime(fmt, time.gmtime(int(row[2])))
            t1 = time.strftime(fmt, time.gmtime(int(row[3])))
            sig.prev_commits = _count_commits(root, track, t0, t1)
        except ValueError:
            pass
        sig.failed_lands = _failed_lands(
            land_log or root / ".git/reflect-land/land.log", row[0])
        sig.model_fit = _model_fit(reports_dir or instance_dir / "reports",
                                   row[0])
    return sig


def work_text(instance_dir: Path, limit: int = 3, each: int = 600) -> str:
    """The text of the work this wake starts with: open followups and
    unread mail, frontmatter and the boot banner stripped."""
    parts: list[str] = []
    for sub in ("followup", "inbox"):
        for p in sorted((instance_dir / sub).glob("*.md"))[:limit]:
            try:
                body = p.read_text()
            except OSError:
                continue
            subj = re.search(r"^subject:\s*(.+)$", body, re.M)
            body = re.sub(r"^---\n.*?\n---\n", "", body, flags=re.S | re.M)
            body = re.sub(r"^>.*$", "", body, flags=re.M)
            body = re.sub(r"\n\s*\n+", "\n", body).strip()
            head = subj.group(1).strip() if subj else p.name
            parts.append(f"[{sub}] {head}\n{body[:each]}")
    return "\n\n".join(parts[: limit * 2]) or "(no mail or followup yet)"


def rule_pick(prev: int, sig: Signals, ladder: Ladder) -> tuple[int, str]:
    """The fixed rule used when the planner call fails."""
    if sig.thrashing:
        return prev + 1, "rule: the previous wake thrashed, one rung up"
    if sig.easy:
        return prev - 1, "rule: the previous wake was easy, one rung down"
    return prev, "rule: no sign either way, stay"


def _prompt(ladder: Ladder, prev: int, sig: Signals, work: str) -> str:
    rungs = "\n".join(
        f"- {ladder.rungs[i].model}: {ladder.rungs[i].use_when}"
        for i in ladder.allowed(prev))
    facts = json.dumps({k: v for k, v in asdict(sig).items() if v not in
                        ("", None, [], 0)}, default=str)
    return (
        "You choose the model for the next wake of a coding agent. Pick "
        "the cheapest rung that will do the work cleanly.\n"
        f"Previous model: {ladder.rungs[prev].model}\n"
        f"Rungs you may pick (use_when notes):\n{rungs}\n"
        f"Facts about the previous wake: {facts or 'none'}\n"
        "A followup carried over, an unclean exit, failed lands or many "
        "turns with no commit mean the model is thrashing: do not go "
        "down. Step down only when the work is small and easy.\n"
        f"The work:\n{work}\n\n"
        'Reply with JSON only: {"model": "<one rung id>", "reason": '
        '"<one sentence>"}')


def ask_planner(prompt: str, timeout_s: float = 20.0) -> str:
    from agent.lib.llm import complete, spending_as
    from agent.lib import provider
    model = provider.role_model("planner", "claude-haiku-4-5")
    with spending_as("planner"):
        return complete(prompt, model=model, max_tokens=200,
                        timeout_s=timeout_s, max_retries=0)


def parse_reply(text: str, ladder: Ladder) -> tuple[int, str] | None:
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
    except ValueError:
        return None
    idx = ladder.index(str(obj.get("model", "")).strip())
    if idx is None:
        return None
    return idx, str(obj.get("reason") or "").strip()[:240]


def pick_wake_model(
    *, root: Path, track_dir: Path, track: str, n: int, wake_id: str,
    instance_dir: Path, configured: str,
    ask: Callable[[str], str] | None = None,
    land_log: Path | None = None, wakes_tsv: Path | None = None,
    reports_dir: Path | None = None, events_root: Path | None = None,
    treatment: str | None = None,
) -> Pick:
    """Pick, log and return. ``pick.ran_on`` is the model to run."""
    ladder = load_ladder(track_dir, root)
    state_dir = instance_dir / "state"
    last = read_last_pick(state_dir)
    base = ladder.index((last or {}).get("chosen")) if last else None
    if base is None:
        base = ladder.index(configured)
    if base is None:
        base = ladder.start
    base = max(ladder.floor, min(ladder.ceiling, base))
    sig = gather_signals(root=root, track=track, n=n, wake_id=wake_id,
                         instance_dir=instance_dir, last_pick=last,
                         land_log=land_log, wakes_tsv=wakes_tsv,
                         reports_dir=reports_dir or track_dir / "reports")
    want, reason, by = None, "", "rule"
    try:
        got = parse_reply((ask or ask_planner)(
            _prompt(ladder, base, sig, work_text(instance_dir))), ladder)
        if got:
            want, reason, by = got[0], got[1] or "planner gave no reason", "llm"
    except Exception as exc:  # noqa: BLE001 - the rule takes over
        reason = f"planner call failed ({type(exc).__name__})"
    if want is None:
        want, rr = rule_pick(base, sig, ladder)
        reason = f"{reason}; {rr}".strip("; ")
    if sig.thrashing and want < base:   # never step down while thrashing
        want, reason = base, f"{reason} (held: thrashing)"
    idx = clamp(want, base, ladder)
    treat = treatment or weblab_treatment(root)
    applied = treat == "T1"
    chosen = ladder.rungs[idx].model
    pick = Pick(
        wake_id=wake_id, track=track, instance=n, weblab=treat,
        ladder_source=ladder.source, chosen=chosen,
        previous=ladder.rungs[base].model, configured=configured,
        ran_on=chosen if applied else configured,
        direction="up" if idx > base else "down" if idx < base else "same",
        reason=reason or "no reason", by=by, signals=asdict(sig),
        open_followups=open_followup_names(instance_dir), applied=applied,
        at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    log_pick(pick, state_dir, events_root)
    return pick


def log_pick(pick: Pick, state_dir: Path, events_root: Path | None) -> None:
    """Append to the holder's pick file and the event log. Never raises."""
    try:
        state_dir.mkdir(parents=True, exist_ok=True)
        with (state_dir / PICKS_FILE).open("a") as fh:
            fh.write(json.dumps(asdict(pick)) + "\n")
    except OSError:
        pass
    try:
        from agent.runtime.events import emit_event
        emit_event(EVENT_TYPE, track=pick.track, wake_id=pick.wake_id,
                   payload=asdict(pick), runtime_root=events_root)
    except Exception:  # noqa: BLE001
        pass


def summarize_picks(events_dir: Path, since: str = "") -> Counter:
    """Count wake.model_pick events by chosen model (for the report)."""
    out: Counter = Counter()
    for f in sorted(events_dir.glob("*.jsonl")):
        try:
            for line in f.read_text().splitlines():
                if EVENT_TYPE not in line:
                    continue
                ev = json.loads(line)
                if ev.get("type") == EVENT_TYPE and ev.get("at", "") >= since:
                    out[ev["payload"].get("chosen", "?")] += 1
        except (OSError, ValueError):
            continue
    return out
