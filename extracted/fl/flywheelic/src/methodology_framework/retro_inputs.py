"""Aggregate every retro input since the last retrospective into a draft retro.

The retrospective's data sections are pure aggregation — post-execution fields,
completion-sidecar outcomes, defect records, the metrics report and the open
``lessons.md`` bullets — so this module renders them deterministically and the
approver edits the draft rather than assembling it by hand. Headings come from
``methodology/templates/retrospective.md`` itself, verbatim and in order.

Window: a done-tier story belongs to it when its date (sidecar ``outcomes.merged_at``,
or ``written_at`` for a sidecar without outcomes) falls after ``--since`` and before
the start of the run's UTC day, so a draft's ``window_end`` is always a complete day.
``--since auto`` reads the newest ``window_end`` among the retros under
``--retros-dir``; with none, the window is open-ended and also takes in the
undated stories that have no sidecar at all.

Usage::

    python -m methodology_framework.retro_inputs --stories-root docs/stories \\
        --defects-dir docs/defects --retros-dir docs/retrospectives \\
        --since auto --out /tmp/retro-draft.md [--only-if-due]
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import statistics
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Callable, Sequence

import frontmatter
import yaml

from methodology_framework.check_defect_records import defect_record_files
from methodology_framework.metrics_report import NOT_AVAILABLE, build_report
from methodology_framework.post_exec_gate import post_exec_block, post_exec_fields
from methodology_framework.story_model import (
    DONE_TIER,
    SIDECAR_SUFFIX,
    JsonValue,
    read_story_sidecar,
)

logger = logging.getLogger(__name__)

DUE_STORY_COUNT = 5
DUE_AGE_DAYS = 28
GENERATED_BY = "retro_inputs"

DEFAULT_TEMPLATE = Path("methodology/templates/retrospective.md")
DEFAULT_LESSONS = Path("methodology/lessons.md")

TEMPLATE_HEADINGS = (
    "## Inputs",
    "## Stories executed",
    "## Estimate accuracy",
    "## Drift event summary",
    "## AC clarification patterns",
    "## Re-scoping events",
    "## Surprises log (most important)",
    "## `lessons.md` drain",
    "## Recommended runbook / format-doc updates",
    "## Open questions for next batch / phase",
)
MISSING_OUTCOMES_HEADING = "## Stories without outcome data"
UNREADABLE_INPUTS_HEADING = "## Unreadable inputs"
OPEN_LESSONS_HEADING = "## Open lessons"

_DEFECT_DATE_RE = re.compile(r"^DFCT-(\d{8})")
_DRIFT_NAME_RE = re.compile(r"^([a-z][a-z0-9_]*)\s*(?::|\(|$|\s[—-]\s)")
_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)


@dataclass(frozen=True)
class Since:
    """A window's lower bound; ``inclusive`` for a date bound (its next midnight)."""

    at: datetime
    inclusive: bool


@dataclass
class RetroStory:
    """One done-tier story as the retro sees it."""

    slug: str
    jira_key: str | None
    estimate: str | None
    merged_at: datetime | None
    written_at: datetime | None
    has_sidecar: bool
    agent_acus: JsonValue
    outcomes: dict[str, JsonValue]
    fields: dict[str, object]
    parse_error: str | None

    @property
    def window_date(self) -> datetime | None:
        return self.merged_at or self.written_at


def confined_path(path: Path, base: Path) -> Path:
    """*path* resolved, refused when it resolves outside *base*."""
    root = base.resolve(strict=False)
    resolved = path.resolve(strict=False)
    if not resolved.is_relative_to(root):
        raise ValueError(f"{path} resolves outside {base}")
    return resolved


def read_text_within(path: Path, base: Path) -> str:
    """Read *path*, refusing any path that resolves outside *base*."""
    return confined_path(path, base).read_text(encoding="utf-8")


def _parse_instant(value: object) -> datetime | None:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, date):
        parsed = datetime.combine(value, time.min)
    elif isinstance(value, str) and value.strip():
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _parse_error(content: str) -> str | None:
    """Why the story's post-exec block is unreadable, or None when it reads."""
    if post_exec_fields(content) is not None:
        return None
    block = post_exec_block(content)
    if block is None:
        return "no post-execution YAML block"
    try:
        yaml.safe_load(block)
    except yaml.YAMLError as exc:
        return "unparseable post-execution YAML: " + " ".join(str(exc).split())
    return "post-execution YAML is not a mapping"


def _estimate(content: str) -> str | None:
    try:
        value = frontmatter.loads(content).metadata.get("estimate")
    except yaml.YAMLError:
        return None
    return None if value is None else str(value)


def _load_story(story_path: Path) -> RetroStory:
    content = story_path.read_text(encoding="utf-8")
    sidecar = read_story_sidecar(story_path)
    outcomes = sidecar.get("outcomes") if sidecar else None
    outcomes = outcomes if isinstance(outcomes, dict) else {}
    jira_key = sidecar.get("jira_key") if sidecar else None
    if not isinstance(jira_key, str):
        try:
            key = frontmatter.loads(content).metadata.get("jira_key")
        except yaml.YAMLError:
            key = None
        jira_key = key if isinstance(key, str) else None
    return RetroStory(
        slug=story_path.name.removesuffix(".md"),
        jira_key=jira_key,
        estimate=_estimate(content),
        merged_at=_parse_instant(outcomes.get("merged_at")),
        written_at=_parse_instant(sidecar.get("written_at")) if sidecar else None,
        has_sidecar=sidecar is not None,
        agent_acus=sidecar.get("agent_acus") if sidecar else None,
        outcomes=outcomes,
        fields=post_exec_fields(content) or {},
        parse_error=_parse_error(content),
    )


class LoadedStories(list[RetroStory]):
    """The done-tier stories that loaded, with the ``(path, error)`` of every one that did not."""

    def __init__(self) -> None:
        super().__init__()
        self.unreadable: list[tuple[Path, str]] = []


def load_done_stories(stories_root: Path) -> LoadedStories:
    """Every story markdown file under the done tier, sidecar or not.

    A file that cannot be read is recorded in ``unreadable``, never silently dropped —
    the draft could not tell what it held (METH-195).
    """
    paths = sorted(
        path
        for path in (stories_root / DONE_TIER).rglob("*.md")
        if not path.name.endswith(SIDECAR_SUFFIX)
    )
    stories = LoadedStories()
    for path in paths:
        try:
            stories.append(_load_story(path))
        except (OSError, UnicodeDecodeError) as exc:
            logger.warning("retro_inputs: unreadable story %s: %s", path, exc)
            stories.unreadable.append((path, str(exc)))
    return stories


def latest_window_end(retros_dir: Path) -> date | None:
    """The newest ``window_end`` among the retros under *retros_dir*."""
    ends: list[date] = []
    for path in sorted(retros_dir.glob("*.md")) if retros_dir.is_dir() else []:
        try:
            text = read_text_within(path, retros_dir)
            value = frontmatter.loads(text).metadata.get("window_end")
        except (OSError, ValueError, yaml.YAMLError) as exc:
            logger.warning("retro_inputs: skipping unreadable retro %s: %s", path, exc)
            continue
        instant = _parse_instant(value)
        if instant is not None:
            ends.append(instant.date())
    return max(ends, default=None)


def _since_from_date(day: date) -> Since:
    return Since(datetime.combine(day + timedelta(days=1), time.min, timezone.utc), inclusive=True)


def resolve_since(spec: str, retros_dir: Path) -> Since | None:
    """``auto`` or an ISO-8601 date/datetime as a lower bound; None = open-ended."""
    if spec == "auto":
        end = latest_window_end(retros_dir)
        return None if end is None else _since_from_date(end)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", spec):
        return _since_from_date(date.fromisoformat(spec))
    instant = _parse_instant(spec)
    if instant is None:
        raise ValueError(f"--since must be 'auto' or ISO-8601, got {spec!r}")
    return Since(instant, inclusive=False)


def _window_close(now: datetime) -> datetime:
    return datetime.combine(now.astimezone(timezone.utc).date(), time.min, timezone.utc)


def _in_window(instant: datetime, since: Since | None, now: datetime) -> bool:
    if instant >= _window_close(now):
        return False
    if since is None:
        return True
    return instant >= since.at if since.inclusive else instant > since.at


def select_window(
    stories: Sequence[RetroStory], since: Since | None, now: datetime
) -> list[RetroStory]:
    """The stories in the window, dated ones by date then slug, undated last."""
    selected = [
        story
        for story in stories
        if (story.window_date is None and since is None)
        or (story.window_date is not None and _in_window(story.window_date, since, now))
    ]
    far = datetime.max.replace(tzinfo=timezone.utc)
    return sorted(selected, key=lambda story: (story.window_date or far, story.slug))


def _oldest_age_days(stories: Sequence[RetroStory], now: datetime) -> float | None:
    dates = [story.window_date for story in stories if story.window_date is not None]
    return None if not dates else (now - min(dates)).total_seconds() / 86400


def window_is_due(stories: Sequence[RetroStory], now: datetime) -> bool:
    """True at DUE_STORY_COUNT stories or when the oldest is DUE_AGE_DAYS old."""
    if len(stories) >= DUE_STORY_COUNT:
        return True
    age = _oldest_age_days(stories, now)
    return age is not None and age >= DUE_AGE_DAYS


def not_due_message(stories: Sequence[RetroStory], now: datetime) -> str:
    age = _oldest_age_days(stories, now)
    oldest = NOT_AVAILABLE if age is None else str(int(age))
    return f"retro window not due: {len(stories)} stories, oldest {oldest} days"


# --- rendering -----------------------------------------------------------------


def _text(value: object) -> str:
    if isinstance(value, dict):
        return "; ".join(f"{key}: {_text(item)}" for key, item in value.items())
    if isinstance(value, list):
        return ", ".join(_text(item) for item in value)
    return " ".join(str(value).split())


def _items(story: RetroStory, key: str) -> list[object]:
    value = story.fields.get(key)
    if isinstance(value, list):
        return [item for item in value if item not in (None, "")]
    return [] if value in (None, "") else [value]


def _attributed(stories: Sequence[RetroStory], key: str) -> list[str]:
    return [f"- {_text(item)} ({story.slug})" for story in stories for item in _items(story, key)]


def _number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _cell(value: object) -> str:
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, int):
        return str(value)
    number = _number(value)
    if number is not None:
        return f"{number:.1f}"
    return NOT_AVAILABLE if value in (None, "") else _text(value)


def _drift_name(event: object) -> str:
    if isinstance(event, dict):
        for key in ("type", "trigger", "name", "kind"):
            if isinstance(event.get(key), str):
                return str(event[key])
        if len(event) == 1:
            return str(next(iter(event)))
        return "unnamed"
    match = _DRIFT_NAME_RE.match(_text(event))
    return match.group(1) if match else "unnamed"


def _bullets(lines: list[str], empty: str) -> list[str]:
    return lines or [f"- {empty}"]


def _render_unreadable(unreadable: Sequence[tuple[Path, str]]) -> list[str]:
    return _bullets([f"- `{path.as_posix()}` — {error}" for path, error in unreadable], "none")


def _render_inputs(
    stories_root: Path, defects_dir: Path, since: Since | None, now: datetime
) -> list[str]:
    report = [
        "##" + line if line.startswith("#") else line
        for line in build_report(stories_root, defects_dir).strip().splitlines()
    ]
    defects: list[str] = []
    for path in defect_record_files(defects_dir):
        match = _DEFECT_DATE_RE.match(path.name)
        if not match:
            continue
        day = datetime.strptime(match.group(1), "%Y%m%d").replace(tzinfo=timezone.utc)
        if not _in_window(day, since, now):
            continue
        defects.append(f"- `{path.stem}` — {_defect_summary(path)}")
    return [
        *report,
        "",
        "### Defect records in the window",
        "",
        *_bullets(defects, "none"),
    ]


def _defect_summary(path: Path) -> str:
    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return f"unreadable record ({exc})"
    summary = parsed.get("summary") if isinstance(parsed, dict) else None
    return _text(summary) if summary else NOT_AVAILABLE


def _render_stories_executed(stories: Sequence[RetroStory]) -> list[str]:
    lines = [
        "| Key | Story slug | Estimate | actual_hours | agent_acus | first_pass_ci "
        "| review_cycles | open_to_merge_hours |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for story in stories:
        acus = (
            story.agent_acus
            if _number(story.agent_acus) is not None
            else story.fields.get("agent_acus")
        )
        cells = [
            story.jira_key or NOT_AVAILABLE,
            f"`{story.slug}`",
            story.estimate or NOT_AVAILABLE,
            _cell(story.fields.get("actual_hours")),
            _cell(acus),
            *(
                _cell(story.outcomes.get(key))
                for key in ("first_pass_ci", "review_cycles", "open_to_merge_hours")
            ),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    broken = [f"- `{story.slug}` — {story.parse_error}" for story in stories if story.parse_error]
    if broken:
        lines += ["", "### Post-execution blocks that could not be read", "", *broken]
    return lines


def undated_outside(
    stories: Sequence[RetroStory], window: Sequence[RetroStory]
) -> list[RetroStory]:
    """Sidecar-less stories a dated window cannot place, so no retro drops them."""
    in_window = {story.slug for story in window}
    return [s for s in stories if s.window_date is None and s.slug not in in_window]


def _missing_line(story: RetroStory) -> str:
    reason = "sidecar has no outcomes" if story.has_sidecar else "no sidecar"
    return f"- `{story.slug}` ({story.jira_key or 'no key'}) — {reason}"


def _render_missing_outcomes(
    stories: Sequence[RetroStory], undated: Sequence[RetroStory]
) -> list[str]:
    lines = _bullets([_missing_line(s) for s in stories if s.merged_at is None], "none")
    if undated:
        lines += [
            "",
            "### Undated — no sidecar, so no window can place them",
            "",
            "Carried into every draft (not counted in `story_count`) until a sidecar lands.",
            "",
            *(_missing_line(story) for story in undated),
        ]
    return lines


def _render_estimate_accuracy(stories: Sequence[RetroStory]) -> list[str]:
    deltas = [
        (delta, story.slug)
        for story in stories
        if (delta := _number(story.fields.get("estimate_delta_pct"))) is not None
    ]
    if not deltas:
        return ["- No `estimate_delta_pct` values in the window."]
    values = sorted(delta for delta, _ in deltas)
    p90 = (
        values[0]
        if len(values) == 1
        else statistics.quantiles(values, n=10, method="inclusive")[-1]
    )
    overruns = sorted(
        (item for item in deltas if item[0] > 0), key=lambda item: (-item[0], item[1])
    )[:5]
    lines = [
        f"- Median: {statistics.median(values):.1f}%",
        f"- p90: {p90:.1f}%",
        f"- Stories with a delta: {len(values)} of {len(stories)}",
        "",
        "Largest overruns:",
        "",
    ]
    return lines + _bullets([f"- `{slug}` — {delta:+.1f}%" for delta, slug in overruns], "none")


def _render_drift(stories: Sequence[RetroStory]) -> list[str]:
    counts = Counter(
        _drift_name(event) for story in stories for event in _items(story, "drift_events")
    )
    if not counts:
        return ["- No drift events in the window."]
    rows = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [
        "| Drift trigger | Count |",
        "|---|---|",
        *(f"| {name} | {count} |" for name, count in rows),
    ]


def _render_rescoping(stories: Sequence[RetroStory]) -> list[str]:
    lines = [
        f"- `{story.slug}` — {_text(story.fields.get('rescoping_reason')) or 'no reason recorded'}"
        for story in stories
        if story.fields.get("rescoping_required") is True
    ]
    return _bullets(lines, "none")


def open_lessons(lessons_path: Path, repo_root: Path) -> list[str]:
    """The bullets under ``lessons.md``'s ``## Open lessons`` heading."""
    try:
        lines = read_text_within(lessons_path, repo_root).splitlines()
    except OSError:
        return []
    bullets: list[str] = []
    inside = False
    for line in lines:
        if line.startswith("## "):
            inside = line.strip() == OPEN_LESSONS_HEADING
            continue
        if not inside:
            continue
        if line.startswith("- "):
            bullets.append(line)
        elif bullets and line.startswith(" ") and line.strip():
            bullets[-1] += " " + line.strip()
    return bullets


def template_sections(template_path: Path, repo_root: Path) -> dict[str, str]:
    """Each template heading mapped to the instruction text beneath it."""
    body = frontmatter.loads(read_text_within(template_path, repo_root)).content
    sections: dict[str, str] = {}
    current: str | None = None
    for line in body.splitlines():
        if line.startswith("## "):
            current = line
            sections[current] = ""
        elif current is not None:
            sections[current] += line + "\n"
    missing = [heading for heading in TEMPLATE_HEADINGS if heading not in sections]
    if missing:
        raise ValueError(f"{template_path} lacks retro headings: {', '.join(missing)}")
    return sections


def _instructions(section: str, *, keep_tables: bool) -> list[str]:
    """The section's instruction text: prose and comments, minus fill-in placeholders.

    Table rows go (the generated data replaces them) unless *keep_tables*, which keeps
    a table's header for the approver to fill; ``- (none yet…`` bullets and the
    "paste the table here" comment go too, since the draft fills those in.
    """
    text = _COMMENT_RE.sub(lambda m: "" if "Paste" in m.group(0) else m.group(0), section)
    kept: list[str] = []
    for line in text.splitlines():
        if line.startswith("|") and (not keep_tables or line.startswith("| `<")):
            continue
        if line.startswith("- (none yet"):
            continue
        if not line.strip() and (not kept or not kept[-1].strip()):
            continue
        kept.append(line.rstrip())
    while kept and not kept[-1].strip():
        kept.pop()
    return kept


def render_draft(
    window: Sequence[RetroStory],
    *,
    stories_root: Path,
    defects_dir: Path,
    template_path: Path,
    lessons_path: Path,
    repo_root: Path,
    since: Since | None,
    now: datetime,
    undated: Sequence[RetroStory] = (),
    unreadable: Sequence[tuple[Path, str]] = (),
) -> str:
    """The draft retrospective for *window*, sections in template order.

    ``## Unreadable inputs`` follows ``## Inputs``: one bullet per input that could not be
    read, or ``none`` — the retro-draft workflow fails the run when it is not ``none``.

    *template_path* and *lessons_path* must resolve inside *repo_root*.
    """
    sections = template_sections(template_path, repo_root)
    dates = [story.window_date for story in window if story.window_date is not None]
    start = min(dates).date() if dates else None
    end = max(dates).date() if dates else None
    meta = {
        "window_start": start,
        "window_end": end,
        "story_count": len(window),
        "stories": [story.slug for story in window],
        "generated_by": GENERATED_BY,
        "status": "draft",
    }
    lessons = open_lessons(lessons_path, repo_root)
    generated: dict[str, Callable[[], list[str]]] = {
        "## Inputs": lambda: _render_inputs(stories_root, defects_dir, since, now),
        "## Stories executed": lambda: _render_stories_executed(window),
        "## Estimate accuracy": lambda: _render_estimate_accuracy(window),
        "## Drift event summary": lambda: _render_drift(window),
        "## AC clarification patterns": lambda: _bullets(
            _attributed(window, "ac_clarifications"), "none"
        ),
        "## Re-scoping events": lambda: _render_rescoping(window),
        "## Surprises log (most important)": lambda: _bullets(
            _attributed(window, "surprises"), "none"
        ),
        "## `lessons.md` drain": lambda: [
            f"### Open lessons ({len(lessons)}, from `{lessons_path.as_posix()}`)",
            "",
            *_bullets(lessons, "none — the inbox was empty at draft time"),
        ],
        "## Recommended runbook / format-doc updates": lambda: _bullets(
            _attributed(window, "recommended_runbook_updates"), "none"
        ),
        "## Open questions for next batch / phase": lambda: [],
    }
    out = [
        "---",
        yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, width=10_000).rstrip(),
        "---",
        "",
        f"# Retrospective draft — {start or NOT_AVAILABLE} → {end or NOT_AVAILABLE}",
        "",
        f"Generated by `{GENERATED_BY}`; the approver edits this draft before it merges.",
    ]
    for heading in TEMPLATE_HEADINGS:
        instructions = _instructions(
            sections[heading], keep_tables=heading == "## `lessons.md` drain"
        )
        out += ["", heading, ""]
        if instructions:
            out += [*instructions, ""]
        out += generated[heading]()
        if heading == "## Inputs":
            out += ["", UNREADABLE_INPUTS_HEADING, "", *_render_unreadable(unreadable)]
        if heading == "## Stories executed":
            out += ["", MISSING_OUTCOMES_HEADING, "", *_render_missing_outcomes(window, undated)]
    return "\n".join(line.rstrip() for line in out).rstrip() + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m methodology_framework.retro_inputs",
        description="Render every retro input since the last retrospective as a draft retro.",
    )
    parser.add_argument("--stories-root", type=Path, required=True)
    parser.add_argument("--defects-dir", type=Path, required=True)
    parser.add_argument("--retros-dir", type=Path, required=True)
    parser.add_argument("--since", required=True, help="ISO-8601 date/datetime, or 'auto'")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--only-if-due",
        action="store_true",
        help=(
            f"write nothing unless the window has {DUE_STORY_COUNT} stories "
            f"or is {DUE_AGE_DAYS} days old"
        ),
    )
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    parser.add_argument("--lessons", type=Path, default=DEFAULT_LESSONS)
    parser.add_argument("--now", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")

    now = _parse_instant(args.now) if args.now else datetime.now(timezone.utc)
    if now is None:
        parser.error(f"--now must be ISO-8601, got {args.now!r}")
    try:
        since = resolve_since(args.since, confined_path(args.retros_dir, Path.cwd()))
    except ValueError as exc:
        parser.error(str(exc))
    stories = load_done_stories(args.stories_root)
    for path, error in stories.unreadable:
        print(f"::warning::retro_inputs could not read {path.as_posix()}: {error}")
    window = select_window(stories, since, now)
    if args.only_if_due and not window_is_due(window, now):
        print(not_due_message(window, now))
        if stories.unreadable:
            print(
                f"::error::{len(stories.unreadable)} story file(s) unreadable — "
                "could not tell whether a retro is due"
            )
            return 1
        return 0
    try:
        draft = render_draft(
            window,
            stories_root=args.stories_root,
            defects_dir=args.defects_dir,
            template_path=args.template,
            lessons_path=args.lessons,
            repo_root=Path.cwd(),
            since=since,
            now=now,
            undated=undated_outside(stories, window),
            unreadable=stories.unreadable,
        )
    except ValueError as exc:
        parser.error(str(exc))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(draft, encoding="utf-8", newline="\n")
    print(f"retro draft written to {args.out}: {len(window)} stories")
    return 0


if __name__ == "__main__":
    sys.exit(main())
