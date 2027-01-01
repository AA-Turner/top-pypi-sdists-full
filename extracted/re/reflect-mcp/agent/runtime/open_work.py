# @scry.entry
# id: code.open-work-sleep-check~722f1710
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "scope:runtime"
#   - "runtime"
#   - "topic:sleep-tool"
#   - "sleep-tool"
#   - "topic:followup"
#   - "followup"
#   - "topic:wake-discipline"
#   - "wake-discipline"
# summary: >
#   The sleep tool refuses to end a wake while the wake's own report lists
#   work under "What's still open" and the track has no active or blocked
#   followup holding it. The check reads the newest report in the track's
#   reports/ that this wake wrote, read from its transcript (REFLECT_WAKE_DIR):
#   a Write, or else a shell redirect or tee. When the transcript shows none,
#   it takes the newest report written at or after the wake's start
#   (REFLECT_WAKE_ID) whose title "(instance N)" or marker summary
#   "<track> n<N>" does not name another instance. It skips placeholder lines
#   (none, nothing, N/A) and stops refusing after 3 refusals so a false
#   positive cannot trap a wake.
#   open_digest is the one-line form of the
#   section that a wake briefing shows for each recent report.
#   Also: briefing still-open line, open work check, sleep refused, what's still open, followup filing
#   enforced, blocked followup, waiting on originator, sift idle bug,
#   open_work.check, MAX_REFUSALS, sleep_tool, wake report parse, sibling
#   report, own report, REFLECT_WAKE_DIR, reports_written, false refusal
# rationale: >
#   A wake reported work still open and slept with no followup, so the work
#   was tracked nowhere (originator bug report 2026-12-22, sift track). The
#   check makes the code hold the wake to the rule the wake prompt only asks for.
# applies: modifying sleep_tool, changing how open work in a report is detected, debugging a refused sleep, changing followup filing rules
# seeded_questions:
#   - "Why was my sleep call refused?"
#   - "What does the sleep tool check before ending a wake?"
#   - "How does reflect enforce a followup for open work?"
#   - "sleep refused open work followup"
#   - "open_work.check report parse"
#   - "How does the sleep check know which report a wake wrote?"
#   - "sleep refused on a sibling instance's report"
# @scry.entry.end

"""Open-work check for the sleep tool.

A wake that reports work still open (a bullet under "What's still open" in
its own wake report) must hold that work in a followup before it sleeps.
The followup is active (``followup/``) or blocked (``followup/blocked-on-
trigger/``). The sleep tool calls :func:`check` and refuses while the report
lists open items and the instance has no followup of either kind.

The check reads this wake's report only. Every instance writes into the
track's one ``reports/`` folder, so the report is picked in this order:

1. the newest report the wake's own transcript shows it wrote;
2. when the transcript shows none (no transcript, or the report was written
   by a script), the newest report whose filename timestamp is at or after
   the timestamp in ``REFLECT_WAKE_ID``, leaving out one whose title or
   marker summary names another instance.

A wake that has written no report yet, or whose report lists nothing open,
passes unchanged.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

_HEADING_KEYWORDS = ("still open", "open items", "open threads", "what's open")
_TS_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z)")
# Bullets that say there is nothing open.
_NOTHING_RE = re.compile(
    r"^\(?\s*((none|nothing|n/?a|no|empty|all (done|shipped|closed))\b|[—–-]+\s*$)",
    re.IGNORECASE,
)
_DONE_RE = re.compile(r"^\[[xX]\]|^~~")

# Per-process count of refusals, so a false positive cannot hold a wake forever.
MAX_REFUSALS = 3
_refusals = {"n": 0}


@dataclass
class Result:
    ok: bool
    open_items: list[str] = field(default_factory=list)
    report: Path | None = None
    message: str = ""


def reset() -> None:
    _refusals["n"] = 0


def _wake_ts(wake_id: str) -> str | None:
    m = _TS_RE.match(wake_id or "")
    return m.group(1) if m else None


_INSTANCE_RE = re.compile(r"\(instance\s+(\d+)\)", re.IGNORECASE)
_TITLE_RE = re.compile(r"^# .*$", re.MULTILINE)
# A redirect or tee that creates a file in a reports/ folder. ">>" appends to
# a file that exists, so it does not count.
_SHELL_WRITE_RE = re.compile(
    r"""(?:(?<!>)>(?!>)|\btee(?![ \t]+-a\b))[ \t]*["']?"""
    r"""([^\s"'<>|;&()\[\]]*reports/[^\s"'<>|;&()\[\]/]+\.md)"""
)


def _tool_calls(transcript: Path):
    """(tool name, input) of each tool call in a transcript that names reports."""
    with transcript.open(errors="replace") as fh:
        for line in fh:
            if "reports/" not in line:
                continue
            try:
                msg = json.loads(line)
                if msg.get("type") != "AssistantMessage":
                    continue
                blocks = msg["data"]["content"]
            except (ValueError, AttributeError, KeyError, TypeError):
                continue
            for b in blocks if isinstance(blocks, list) else []:
                if isinstance(b, dict) and isinstance(b.get("input"), dict):
                    yield b.get("name"), b["input"]


def reports_written(wake_dir: Path, reports_dir: Path) -> tuple[set[str], set[str]]:
    """File names in *reports_dir* that the wake in *wake_dir* created.

    Returns (by the Write tool, by a shell redirect or tee), read from the
    transcript of every attempt of the wake. Reading or editing a report
    does not make it the wake's own.
    """
    by_write: set[str] = set()
    by_shell: set[str] = set()
    track = reports_dir.parent.name

    def add(names: set[str], path: str) -> None:
        parts = Path(path).parts
        if len(parts) < 2 or parts[-2] != reports_dir.name:
            return
        if len(parts) > 2 and parts[-3] not in (track, ".."):
            return
        names.add(parts[-1])

    for transcript in wake_dir.glob("transcript*.jsonl"):
        try:
            for name, args in _tool_calls(transcript):
                if name == "Write":
                    add(by_write, str(args.get("file_path") or ""))
                elif name == "Bash":
                    for path in _SHELL_WRITE_RE.findall(str(args.get("command") or "")):
                        add(by_shell, path)
        except OSError:
            continue
    return by_write, by_shell


def _names_other_instance(report: Path, track: str, instance: int) -> bool:
    """True when the report's title or marker summary names another instance."""
    try:
        with report.open(errors="replace") as fh:
            head = fh.read(6000)
    except OSError:
        return True
    title = _TITLE_RE.search(head)
    found = [_INSTANCE_RE.search(title.group(0)) if title else None]
    found.append(re.search(
        r"""^summary:[ \t]*(?:[>|][-+]?[ \t]*\n[ \t]+)?["']?"""
        + re.escape(track) + r"[ \t]+n(\d+)\b",
        head, re.MULTILINE,
    ))
    return any(m and int(m.group(1)) != instance for m in found)


def _this_wakes_report(
    reports_dir: Path, wake_ts: str, instance: int, wake_dir: Path | None = None
) -> Path | None:
    """The report this wake wrote, among those dated at or after its start.

    Reports of every instance share one folder and their names carry no
    instance, so the wake's transcript decides. Without that evidence the
    newest report that does not name another instance is taken.
    """
    if not reports_dir.is_dir():
        return None
    recent = []
    for p in reports_dir.iterdir():
        m = _TS_RE.match(p.name)
        if p.suffix == ".md" and m and m.group(1) >= wake_ts and p.is_file():
            recent.append(p)
    if wake_dir is not None and recent:
        for names in reports_written(wake_dir, reports_dir):
            own = [p for p in recent if p.name in names]
            if own:
                return max(own, key=lambda p: p.name)
    track = reports_dir.parent.name
    found = [p for p in recent if not _names_other_instance(p, track, instance)]
    return max(found, key=lambda p: p.name) if found else None


def open_items_in(text: str) -> list[str]:
    """Lines under the open-work heading, minus placeholders and done items.

    A bullet or a line of prose counts: a report may say "Waiting on the
    originator to choose" in a sentence. A line that starts "Nothing", "None",
    "No ..." or "N/A" says nothing is open and is skipped.
    """
    items: list[str] = []
    in_section = False
    for line in text.splitlines():
        if line.startswith("#"):
            low = line.lower()
            if any(k in low for k in _HEADING_KEYWORDS):
                in_section = True
                continue
            if in_section:
                break
            continue
        s = line.strip()
        if not in_section or not s or s.startswith(("```", "<!--")):
            continue
        body = s.lstrip("-*").strip() if s.startswith(("-", "*")) else s
        if not body or _NOTHING_RE.match(body) or _DONE_RE.match(body):
            continue
        items.append(body)
    return items


_BULLET_RE = re.compile(r"^([-*]|\d+\.)\s+")


def open_digest(text: str, limit: int = 200) -> str:
    """One line for a wake briefing: the first open item of a report, its
    wrapped lines joined, cut at *limit*, with a count of the others.
    "Nothing" when the report says nothing is open or has no such
    section. An item is a bullet or a paragraph, so the second line of a
    "Nothing of mine ..." bullet is not an item."""
    blocks: list[list[str]] = []
    in_section, new = False, True
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("#"):
            if any(k in s.lower() for k in _HEADING_KEYWORDS):
                in_section = True
                continue
            if in_section:
                break
            continue
        if not in_section:
            continue
        if not s or s.startswith(("```", "<!--")):
            new = True
            continue
        bullet = _BULLET_RE.match(s)
        if new or bullet:
            blocks.append([])
            new = False
        blocks[-1].append(s[bullet.end():] if bullet else s)
    items = [b for b in (" ".join(x).strip() for x in blocks)
             if b and not (_NOTHING_RE.match(b) or _DONE_RE.match(b))]
    if not items:
        return "Nothing"
    digest = items[0]
    if len(digest) > limit:
        digest = digest[:limit - 3].rstrip() + "..."
    more = len(items) - 1
    return f"{digest} (+{more} more)" if more else digest


def _held_followups(instance_dir: Path) -> int:
    fdir = instance_dir / "followup"
    n = 0
    for d in (fdir, fdir / "blocked-on-trigger"):
        if d.is_dir():
            n += sum(1 for p in d.iterdir() if p.suffix == ".md" and p.is_file())
    return n


def check(
    instance_dir: Path, track_dir: Path, wake_id: str, instance: int = 0,
    wake_dir: Path | None = None,
) -> Result:
    """Return ok=False when this wake's report lists open work and no followup holds it."""
    wake_ts = _wake_ts(wake_id)
    if wake_ts is None:
        return Result(ok=True)
    if wake_dir is not None and wake_dir.name != wake_id:
        wake_dir = None  # another wake's directory, inherited from the environment
    report = _this_wakes_report(track_dir / "reports", wake_ts, instance, wake_dir)
    if report is None:
        return Result(ok=True)
    try:
        items = open_items_in(report.read_text(errors="replace"))
    except OSError:
        return Result(ok=True)
    if not items or _held_followups(instance_dir) > 0:
        return Result(ok=True, open_items=items, report=report)
    if _refusals["n"] >= MAX_REFUSALS:
        return Result(ok=True, open_items=items, report=report)
    _refusals["n"] += 1
    shown = "\n".join(f"  - {i[:160]}" for i in items[:10])
    more = f"\n  ... and {len(items) - 10} more" if len(items) > 10 else ""
    msg = (
        "Sleep refused: your wake report lists work still open, and this "
        "track has no followup (active or blocked) holding it.\n"
        f"Report: {report.name}\nOpen items:\n{shown}{more}\n\n"
        "Fix: write a followup file `<ISO timestamp>-<slug>.md` into your "
        "own followup/ directory describing the open work. If it waits on a "
        "person, block it with `reflect followup block <name> --waiting-on "
        "originator --needs \"<the choice or action you need>\"`. If the "
        "items are not open work, remove them from the report's \"What's "
        "still open\" section. Then call sleep again."
        f"\n(Refusal {_refusals['n']} of {MAX_REFUSALS}; the check stops "
        "refusing after that.)"
    )
    return Result(ok=False, open_items=items, report=report, message=msg)
