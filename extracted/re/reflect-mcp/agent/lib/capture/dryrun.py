# @scry.entry
# id: code.capture-dryrun~59ace410
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:auto-capture", "auto-capture", "topic:loose-ends", "loose-ends",
#        "topic:voice", "voice", "topic:memory", "memory", "scope:lib", "lib",
#        "dry-run"]
# summary: >
#   `reflect capture dry-run`: reads a time range, asks the model window by
#   window and writes one Markdown list (loose ends L1.., facts F1..) and
#   the same items as JSON under agent/runtime/state/capture/dry-run/.
#   Writes nothing else: no notes, no mark, no cron line. With more than 30
#   loose ends a random 30 come first for the originator to score. A failed
#   window is tried once more, then named in the list and skipped. Also:
#   capture dry run, seven-day dry run, score 0.5, gate G1, worth seeing,
#   not worth it, wrong, list file, marking instruction.
# rationale: >
#   The originator scores this list before anything is built into reflect.
# applies: >
#   running or changing the capture dry run, finding its output, scoring
#   the originator's marks, importing dry-run items into the store (U2)
# seeded_questions:
#   - "How do I run the capture dry run?"
#   - "Where is the capture dry run list?"
#   - "How is the capture dry run scored?"
#   - "reflect capture dry-run since until"
# implements:
#   - "design.capture-pass-facts-loose-ends~2fb608d2"
# @scry.entry.end
"""The dry run and its list file (design section 10)."""
from __future__ import annotations

import json
import os
import random
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Callable, Optional

from agent.lib.capture import checks, model, reader

OUT_DIR = Path("agent/runtime/state/capture/dry-run")
SCORED = 30
QUOTE_SHOWN = 300           # characters of one quoted line in the list
LINES_SHOWN = 3             # quoted lines of one item in the list
TRIES = 2

HOW_TO_MARK = """\
**How to mark.** Reply with the loose end numbers, for example
`worth L1 L4 L7; wrong L2`.

- **worth**: worth seeing
- **wrong**: misheard, not yours, or already done
- A loose end you don't name counts as not worth it.
"""


def _emails() -> set[str]:
    from agent.lib import users  # noqa: PLC0415
    return users.inbox_emails()


def _action_items() -> list[str]:
    from agent.cli.ops import action_item  # noqa: PLC0415
    got = action_item.list_items()
    return [f"{x['id']}: {' '.join(str(x.get('need') or '').split())[:200]}"
            for x in got.get("items") or []]


def extract(root: Path, windows: list, action_items: list[str], stats: Counter,
            call: Callable, say: Callable[[str], None]) -> tuple[list, dict]:
    """Ask the model about every window. Returns the items and the run:
    cost, model, calls and the time ranges that were not read."""
    from agent.lib import spend_guard  # noqa: PLC0415
    found: list[dict] = []
    spent: list[float] = []
    run = {"model": "", "calls": 0, "skipped": [], "stopped": ""}
    for i, window in enumerate(windows, 1):
        span = f"{reader.iso(window[0].ms)} to {reader.iso(window[-1].ms)}"
        if run["stopped"]:
            run["skipped"].append(span)
            continue
        prompt = model.build_prompt("\n".join(e.render() for e in window),
                                    found, action_items)
        for attempt in range(1, TRIES + 1):
            run["calls"] += 1
            try:
                reply = call(root, prompt, spent)
            except spend_guard.SpendRefused as exc:
                run["stopped"] = str(exc)
                run["skipped"].append(span)
                say(f"window {i}/{len(windows)}: {exc}")
                break
            except Exception as exc:  # noqa: BLE001 - any failure of the call
                say(f"window {i}/{len(windows)} attempt {attempt} failed: "
                    f"{type(exc).__name__}: {str(exc)[:200]}")
                if attempt == TRIES:
                    run["skipped"].append(span)
                continue
            run["model"] = reply.model
            checks.merge(found, reply.data, window, stats)
            say(f"window {i}/{len(windows)}: {len(found)} items so far, "
                f"{sum(spent):.3f} usd")
            break
    run["cost_usd"] = round(sum(spent), 4)
    return found, run


def number(found: list[dict], seed: str) -> tuple[list[dict], list[dict]]:
    """``(listed, not listed)``. Open loose ends are L1.., the ones to be
    scored first; active facts are F1..."""
    ends = [x for x in found if x["kind"] == "loose_end" and x["state"] == "open"]
    facts = [x for x in found if x["kind"] == "fact" and x["state"] == "active"]
    listed_ids = {x["id"] for x in ends + facts}
    rest = [x for x in found if x["id"] not in listed_ids]
    if len(ends) > SCORED:
        chosen = {x["id"] for x in random.Random(seed).sample(ends, SCORED)}
    else:
        chosen = {x["id"] for x in ends}
    ends.sort(key=lambda x: (x["id"] not in chosen, x["at"]))
    facts.sort(key=lambda x: x["at"])
    out = [dict(x, id=f"L{n}", score=x["id"] in chosen) for n, x in enumerate(ends, 1)]
    out += [dict(x, id=f"F{n}", score=False) for n, x in enumerate(facts, 1)]
    return out, rest


def _entry(x: dict) -> list[str]:
    out = [f"**{x['id']}.** {x['gist']}", ""]
    for q in x["quotes"][:LINES_SHOWN]:
        text = q["text"]
        if len(text) > QUOTE_SHOWN:
            text = text[:QUOTE_SHOWN].rsplit(" ", 1)[0] + " [cut]"
        out += [f"> {text}", ">", f"> {q['at'][:16]}Z, {q['source']}", ""]
    more = len(x["quotes"]) - LINES_SHOWN
    if more > 0:
        out += [f"and {more} more of your lines.", ""]
    return out


def render(listed: list[dict], rest: list[dict], run: dict, stats: Counter,
           since: str, until: str) -> str:
    ends = [x for x in listed if x["kind"] == "loose_end"]
    facts = [x for x in listed if x["kind"] == "fact"]
    scored = [x for x in ends if x["score"]]
    more = [x for x in ends if not x["score"]]
    out = ["# Dry run: what reflect would have noted", "",
           f"Your calls and typed chat from {since[:16]}Z to {until[:16]}Z. "
           "Nothing was saved anywhere else and reflect behaves as before.", "",
           HOW_TO_MARK]
    if run["skipped"]:
        out += ["**Not read** (the model call failed or was refused): "
                + "; ".join(run["skipped"]) + ".", ""]
    title = "Loose ends to mark" if more else "Loose ends"
    out += [f"## {title} ({len(scored)})", ""]
    if not scored:
        out += ["None found.", ""]
    for x in scored:
        out += _entry(x)
    if more:
        out += [f"## More loose ends, no need to mark ({len(more)})", ""]
        for x in more:
            out += _entry(x)
    out += [f"## Facts ({len(facts)})", "",
            "Not part of the score. `wrong F2` leaves one out later.", ""]
    for x in facts:
        out += _entry(x)
    dropped = sum(v for k, v in stats.items() if k.startswith("dropped_"))
    states = Counter(x["state"] for x in rest)
    out += ["## What was left out", "",
            f"- Already held by a track, question or action item: {states['held']}",
            f"- Already done or replaced: {states['done'] + states['replaced']}",
            f"- Family, money and private items: {dropped}",
            f"- Spoken lines you said to someone else: {stats['skipped_lines']} "
            f"of {stats['spoken_lines']}",
            f"- Model: {run['model'] or 'none'}, {run['calls']} calls, "
            f"${run['cost_usd']:.2f}", ""]
    return "\n".join(out)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def run(root: Path, since_ms: int, until_ms: int, *,
        call: Optional[Callable] = None, emails: Optional[set[str]] = None,
        action_items: Optional[list[str]] = None,
        say: Callable[[str], None] = lambda s: print(s, file=sys.stderr, flush=True),
        ) -> dict:
    """One dry run. Writes the list and its JSON and nothing else."""
    root = Path(root)
    stats: Counter = Counter()
    entries = reader.read(root / "agent" / "runtime" / "state", since_ms, until_ms,
                          _emails() if emails is None else emails, stats)
    windows = reader.windows(entries)
    say(f"{stats['spoken_kept']} spoken and {stats['typed_kept']} typed lines, "
        f"{len(windows)} windows")
    if action_items is None:
        action_items = _action_items()
    found, info = extract(root, windows, action_items, stats,
                          call or model.call, say)
    listed, rest = number(found, f"{since_ms}:{until_ms}")
    since, until = reader.iso(since_ms), reader.iso(until_ms)
    stamp = time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime())
    name = f"{stamp}-{info['model'] or 'no-model'}".replace("/", "_")
    md = root / OUT_DIR / f"{name}.md"
    js = md.with_suffix(".json")
    _write(md, render(listed, rest, info, stats, since, until))
    head = dict(info, since=since, until=until, counts=dict(stats))
    _write(js, json.dumps({"run": head, "items": listed, "not_listed": rest},
                          indent=1, ensure_ascii=False) + "\n")
    return {"list": str(md), "json": str(js), "run": head,
            "loose_ends": sum(x["kind"] == "loose_end" for x in listed),
            "facts": sum(x["kind"] == "fact" for x in listed),
            "not_listed": len(rest)}
