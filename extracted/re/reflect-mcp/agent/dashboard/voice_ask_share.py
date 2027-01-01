# <!-- @scry.entry
# id: code.voice-ask-share~f5e8eae0
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice", "voice", "topic:overseer", "overseer", "topic:ask",
#        "ask-share", "metrics", "send-guard", "scope:dashboard"]
# summary: >
#   Counts how many of the originator's spoken turns became asks, per call
#   and in all, so a change to how eagerly the Overseer sends can be
#   checked. Reads the voice turn log (user_transcript lines, and
#   ask_reflect / add_to_reflect_ask server_tool calls) and the send
#   guard's log (refused sends). Run
#   `python -m agent.dashboard.voice_ask_share [conv_id|--since ISO]`.
#   Also: ask share, share of turns that became asks, asks per turn,
#   trigger-happy Overseer, how many asks per call, send guard refusals,
#   voice-turns.jsonl, voice-send-guard-log.jsonl.
# rationale: >
#   The originator asked to see whether the Overseer hands less to reflect
#   after the 2026-12-23 fix; without a number the effect cannot be
#   checked.
# applies: >
#   checking whether the Overseer sends too many asks, comparing calls
#   before and after a send-guard change, reporting the ask share
# seeded_questions:
#   - "What share of the originator's turns became asks?"
#   - "ask share per call"
# @scry.entry.end -->
"""The share of the originator's spoken turns that became asks."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Iterable, Optional

ASK_TOOLS = {"ask_reflect", "add_to_reflect_ask"}


def _rows(path: Path) -> Iterable[dict]:
    try:
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if isinstance(d, dict):
                    yield d
    except OSError:
        return


def share(turn_logs: Iterable[Path], guard_log: Optional[Path] = None,
          since: str = "", conv: str = "") -> dict:
    """{"calls": {conv: {turns, ask_calls, refused, share}}, "turns",
    "ask_calls", "refused", "share"}. A turn is a user_transcript line the
    page did not inject; an ask call is a tool call that tried to send
    (sent or refused); share is ask calls that were not refused, over
    turns."""
    calls: dict[str, dict] = {}

    def slot(c: str) -> dict:
        return calls.setdefault(c, {"turns": 0, "ask_calls": 0,
                                    "refused": 0})
    for path in turn_logs:
        for d in _rows(Path(path)):
            c = str(d.get("conv") or "")
            if not c or (conv and c != conv):
                continue
            if since and str(d.get("srv") or "") < since:
                continue
            if d.get("kind") == "user_transcript" and not d.get("injected"):
                slot(c)["turns"] += 1
            elif d.get("kind") == "server_tool" and d.get("tool") in ASK_TOOLS:
                slot(c)["ask_calls"] += 1
    if guard_log is not None:
        for d in _rows(Path(guard_log)):
            c = str(d.get("conv") or "")
            if not c or (conv and c != conv) or d.get("outcome") == "sent":
                continue
            if since and str(d.get("at") or "") < since:
                continue
            slot(c)["refused"] += 1
    total = {"turns": 0, "ask_calls": 0, "refused": 0}
    for c, v in calls.items():
        v["share"] = _ratio(v["ask_calls"] - v["refused"], v["turns"])
        for k in total:
            total[k] += v[k]
    return {"calls": calls, **total,
            "share": _ratio(total["ask_calls"] - total["refused"],
                            total["turns"])}


def _ratio(n: int, d: int) -> float:
    return round(max(0, n) / d, 3) if d else 0.0


def default_paths() -> tuple[list[Path], Path]:
    from agent.lib.root import resolve_project_root  # noqa: PLC0415
    state = resolve_project_root() / "agent" / "runtime" / "state"
    logs = [state / "voice-turns.jsonl"] + sorted(
        state.glob("voice-turns-*.jsonl"))
    return logs, state / "voice-send-guard-log.jsonl"


def main(argv: list[str]) -> int:
    since = ""
    conv = ""
    args = list(argv)
    while args:
        a = args.pop(0)
        if a == "--since" and args:
            since = args.pop(0)
        else:
            conv = a
    logs, guard = default_paths()
    out = share(logs, guard, since=since, conv=conv)
    for c, v in out["calls"].items():
        print(f"{c}: {v['turns']} turns, {v['ask_calls']} ask calls, "
              f"{v['refused']} refused, share {v['share']:.1%}")
    print(f"all: {out['turns']} turns, {out['ask_calls']} ask calls, "
          f"{out['refused']} refused, share {out['share']:.1%}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
