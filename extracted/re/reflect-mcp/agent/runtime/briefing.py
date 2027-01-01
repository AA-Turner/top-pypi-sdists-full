"""Wake briefing builder.

Synthesizes inbox files, recent reports, recent commits, and heartbeat tail
into a deterministic content list for a synthetic user message, with
cache_control on the final body block for prompt cache stability.

Cache stability rules (FR16):
- No ISO timestamps in the cached body — only in the uncached footer block
- All lists sorted alphabetically or descending-by-name (never by mtime)
- Two calls with identical inputs → byte-for-byte identical cached body

Failure fallback (FR17):
- If build_briefing_content() raises, returns stub body + logs to health.log
"""

import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from agent.lib.root import resolve_project_root
from agent.runtime.briefing_notes import notes_section
from agent.runtime.open_work import open_digest

PROJECT_ROOT = resolve_project_root()
HEALTH_LOG = PROJECT_ROOT / "agent" / "runtime" / "health.log"
HEARTBEAT_LOG = (
    PROJECT_ROOT / "agent" / "drivers" / "@local" / "scry" / "runtime" / "heartbeat.log"
)
_2KB = 2048


# ---------------------------------------------------------------------------
# Inbox path resolution (mirrors prompt.py logic)
# ---------------------------------------------------------------------------

def _state_dir(track: str, instance: int) -> Path:
    """Instance-aware state directory.

    n=0 → tracks/{track}/
    n>=1 → tracks/{track}/.instances/{n}/
    """
    base = PROJECT_ROOT / "agent" / "runtime" / "tracks" / track
    if instance <= 0:
        return base
    return base / ".instances" / str(instance)


def _inbox_base(track: str, instance: int = 0) -> list[Path]:
    """All inbox source directories for the given track + instance.

    n=0 (main): legacy agent/inbox/from-originator + per-track from-originator
    n=0 (non-main): per-track inbox/from-originator subdir
    n>=1: instance inbox/ directly (dispatcher routes here; no from-originator subdir)
    """
    if instance > 0:
        return [_state_dir(track, instance) / "inbox"]
    per_track = PROJECT_ROOT / "agent" / "runtime" / "tracks" / track / "inbox" / "from-originator"
    if track == "main":
        legacy = PROJECT_ROOT / "agent" / "inbox" / "from-originator"
        return [legacy, per_track]
    return [per_track]


def _followup_dirs(track: str, instance: int = 0) -> list[Path]:
    """Active followup directories for the given track + instance.

    n>=1: instance-scoped followup/ only (no track-level reads; those are n0's).
    n=0: track-level followup/ + legacy inbox/followup/ for compat.
    """
    if instance > 0:
        return [_state_dir(track, instance) / "followup"]
    # n=0: P9 track-level + legacy path for backward compat during migration
    track_dir = PROJECT_ROOT / "agent" / "runtime" / "tracks" / track
    dirs = [track_dir / "followup"]
    legacy = track_dir / "inbox" / "followup"
    if legacy.is_dir():
        dirs.append(legacy)
    return dirs


def _from_agent_dirs(track: str) -> list[Path]:
    if track == "main":
        return [PROJECT_ROOT / "agent" / "inbox" / "from-agent"]
    return [PROJECT_ROOT / "agent" / "runtime" / "tracks" / track / "inbox" / "from-agent"]


# ---------------------------------------------------------------------------
# Helper: collect unread files from a directory
# ---------------------------------------------------------------------------

def _collect_files(directory: Path, exclude_subdir: str | None = None) -> list[Path]:
    """Return *.md files in `directory`, sorted alphabetically by basename.

    Excludes files inside `exclude_subdir` (e.g. `.consumed`, `.completed`).
    Returns empty list if directory does not exist.
    """
    if not directory.is_dir():
        return []
    excluded: set[str] = set()
    if exclude_subdir:
        excl_dir = directory / exclude_subdir
        if excl_dir.is_dir():
            excluded = {p.name for p in excl_dir.glob("*.md") if p.is_file()}
    return sorted(
        (p for p in directory.glob("*.md") if p.is_file() and p.name not in excluded),
        key=lambda p: p.name,
    )


def _first_nonempty_line(text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return ""


def _parse_frontmatter_subject(text: str) -> str | None:
    """Extract `subject:` from YAML frontmatter block (--- ... ---).

    Returns the subject string, or None if absent/unreadable.
    Uses regex to avoid a full YAML parse dependency; covers the
    standard single-line `subject: ...` form.
    """
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return None
    fm_block = m.group(1)
    for line in fm_block.splitlines():
        subj_m = re.match(r"^\s*subject\s*:\s*(.+)", line)
        if subj_m:
            return subj_m.group(1).strip()
    return None


def _extract_subjects(track: str, instance: int = 0) -> list[str]:
    """Return subject strings from active inbox and followup files.

    Sources (design.automatic-lesson-retrieval~1bc34dea D1):
    1. Active P9 inbox files in the instance's inbox/ (excluding .consumed/)
    2. Active followup files from _followup_dirs(track, instance) (excluding .completed/)

    Falls back to the filename stem for files without a `subject:` field.
    """
    subjects: list[str] = []
    inst_dir = _state_dir(track, instance)

    # 1. Instance inbox: direct *.md children (excluding .consumed/)
    # For n=0 on multi-instance tracks, messages routed to n=0 live in
    # inbox/.routing-n0/ (placed there by _route_inbox).  Check that folder
    # first; fall back to inbox/ for single-instance tracks.
    inbox_dir = inst_dir / "inbox"
    routing_n0_dir = inbox_dir / ".routing-n0"
    if instance == 0 and routing_n0_dir.is_dir():
        scan_dir = routing_n0_dir
    else:
        scan_dir = inbox_dir
    if scan_dir.is_dir():
        for f in _collect_files(scan_dir, exclude_subdir=".consumed"):
            try:
                text = f.read_text(errors="replace")
                subj = _parse_frontmatter_subject(text)
                subjects.append(subj if subj else f.stem)
            except Exception:
                subjects.append(f.stem)

    # 2. Active followup files
    for d in _followup_dirs(track, instance):
        for f in _collect_files(d, exclude_subdir=".completed"):
            try:
                text = f.read_text(errors="replace")
                subj = _parse_frontmatter_subject(text)
                subjects.append(subj if subj else f.stem)
            except Exception:
                subjects.append(f.stem)

    return subjects


def _frontmatter_field(text: str, key: str, max_lines: int = 120) -> str:
    """First top-level ``key:`` value in the first ``max_lines`` lines.

    A followup file has its own frontmatter and then the inbox message's
    frontmatter further down; the followup's has no subject or summary,
    so the first match is the message's.  Handles quoted values and the
    folded ``>`` / ``|`` forms.
    """
    lines = text.splitlines()[:max_lines]
    pat = re.compile(rf"^{re.escape(key)}\s*:\s*(.*)$")
    for i, line in enumerate(lines):
        m = pat.match(line)
        if not m:
            continue
        val = m.group(1).strip()
        if val in (">", "|", ">-", "|-", ">+", "|+"):
            parts: list[str] = []
            for cont in lines[i + 1:]:
                if cont.startswith((" ", "\t")):
                    parts.append(cont.strip())
                else:
                    break
            val = " ".join(parts)
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1]
        return val
    return ""


def _extract_lesson_messages(track: str, instance: int = 0) -> list:
    """Return a MessageContext per active inbox message and followup.

    The stem is the inbox message's stem: a followup's ``msg_id`` (its
    file name is the consume time joined to that stem), else the file
    stem.  Phrases come from the holder's state/lesson-phrases.json,
    written by the dispatcher's planning pass.
    (originator request 603d7fb9, 2026-12-18)
    """
    from agent.runtime.lesson_retrieval import MessageContext, load_phrases

    inst_dir = _state_dir(track, instance)
    phrases = load_phrases(inst_dir / "state")
    files: list[Path] = []
    inbox_dir = inst_dir / "inbox"
    routing_n0_dir = inbox_dir / ".routing-n0"
    scan_dir = (
        routing_n0_dir if instance == 0 and routing_n0_dir.is_dir() else inbox_dir
    )
    files += _collect_files(scan_dir, exclude_subdir=".consumed")
    for d in _followup_dirs(track, instance):
        files += _collect_files(d, exclude_subdir=".completed")

    out = []
    for f in files:
        try:
            text = f.read_text(errors="replace")
        except Exception:
            text = ""
        stem = _frontmatter_field(text, "msg_id") or f.stem
        subject = _frontmatter_field(text, "subject")
        summary = _frontmatter_field(text, "summary")
        if not subject and not summary:
            # No frontmatter: the first line of text, then the file stem.
            subject = _first_nonempty_line(text).lstrip("#> ").strip() or f.stem
        out.append(MessageContext(
            stem=stem, subject=subject, summary=summary,
            phrases=phrases.get(stem) or phrases.get(f.stem) or [],
        ))
    return out


# ---------------------------------------------------------------------------
# Section builders (all deterministic, no timestamps)
# ---------------------------------------------------------------------------

def _inbox_section(track: str, instance: int = 0) -> str:
    lines: list[str] = ["## Inbox"]

    def _section(label: str, files: list[Path], verbatim: bool) -> list[str]:
        if not files:
            return [f"\n### {label}\n(empty)"]
        out = [f"\n### {label}"]
        for f in files:
            try:
                size = f.stat().st_size
                hint = ""
                if size < _2KB:
                    text = f.read_text(errors="replace")
                    hint = f" — {_first_nonempty_line(text)!r}"
                out.append(f"- {f.name} ({size}B){hint}")
                if verbatim and size < _2KB:
                    content = f.read_text(errors="replace").strip()
                    out.append(f"\n  **Contents of {f.name}:**\n  ```\n{content}\n  ```")
            except Exception:
                out.append(f"- {f.name} (unreadable)")
        return out

    # from-originator (or instance inbox for n>=1)
    all_originator: list[Path] = []
    for d in _inbox_base(track, instance):
        all_originator.extend(_collect_files(d, exclude_subdir=".consumed"))
    # deduplicate by name (shouldn't overlap, but be safe)
    seen: set[str] = set()
    deduped: list[Path] = []
    for p in sorted(all_originator, key=lambda p: p.name):
        if p.name not in seen:
            seen.add(p.name)
            deduped.append(p)
    lines.extend(_section("from-originator", deduped, verbatim=True))

    # followup — instance-scoped
    followup_files: list[Path] = []
    for d in _followup_dirs(track, instance):
        followup_files.extend(_collect_files(d, exclude_subdir=".completed"))
    followup_files.sort(key=lambda p: p.name)
    lines.extend(_section("followup", followup_files, verbatim=True))

    # from-agent (listing only, no verbatim) — track-level only (not instance-scoped)
    from_agent_files: list[Path] = []
    for d in _from_agent_dirs(track):
        from_agent_files.extend(_collect_files(d))
    from_agent_files.sort(key=lambda p: p.name)
    lines.extend(_section("from-agent (listing only)", from_agent_files, verbatim=False))

    return "\n".join(lines)


def _reports_section(track: str = "main") -> str:
    per_track_dir = (
        PROJECT_ROOT / "agent" / "runtime" / "tracks" / track / "reports"
    )
    if not per_track_dir.is_dir():
        return "## Recent Reports\n(none)"
    reports = sorted(
        (p for p in per_track_dir.iterdir() if p.suffix == ".md" and p.is_file()),
        # A report named for its time sorts above one named for its topic.
        key=lambda p: (p.name[:1].isdigit(), p.name),
        reverse=True,
    )[:5]
    if not reports:
        return "## Recent Reports\n(none)"
    lines = ["## Recent Reports (what each left open)"]
    for r in reports:
        try:
            digest = open_digest(r.read_text(errors="replace"))
        except Exception:
            digest = "(unreadable)"
        lines.append(f"- {r.name}: {digest}")
    return "\n".join(lines)


def _commits_section() -> str:
    try:
        result = subprocess.run(
            ["git", "log", "--oneline", "-10"],
            capture_output=True,
            text=True,
            cwd=str(PROJECT_ROOT),
            timeout=10,
        )
        log = result.stdout.strip() or "(no commits)"
    except Exception as exc:
        log = f"(git log failed: {exc})"
    return f"## Recent Commits\n```\n{log}\n```"


def _heartbeat_section() -> str:
    if not HEARTBEAT_LOG.exists():
        return "## Heartbeat (last 10)\n(no log)"
    try:
        lines = HEARTBEAT_LOG.read_text(errors="replace").splitlines()
        tail = lines[-10:] if len(lines) > 10 else lines
        body = "\n".join(tail) if tail else "(empty)"
    except Exception as exc:
        body = f"(read failed: {exc})"
    return f"## Heartbeat (last 10)\n```\n{body}\n```"


# ---------------------------------------------------------------------------
# Planner-disabled check
# ---------------------------------------------------------------------------

_PLANNER_TRUTHY = frozenset(("1", "true", "yes", "on"))


def _is_planner_disabled_briefing() -> bool:
    """Return True when REFLECT_DISABLE_PLANNER is truthy.

    Checks the two-level reflect.env lookup:
      1. Per-project file at REFLECT_PROJECT_ROOT (env var set by dispatch).
      2. Global agent/runtime/reflect.env.

    Falls back to False on any error — a broken check must never hide
    legitimate briefing content.
    """
    try:
        from agent.lib.git_author import read_reflect_env_key
        project_root_str = os.environ.get("REFLECT_PROJECT_ROOT", "")
        repo_path = Path(project_root_str) if project_root_str else None
        global_env = PROJECT_ROOT / "agent" / "runtime" / "reflect.env"
        raw = read_reflect_env_key(
            "REFLECT_DISABLE_PLANNER",
            repo_path=repo_path,
            global_env_path=global_env,
        )
        if raw is None:
            return False
        return raw.strip().lower() in _PLANNER_TRUTHY
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def _consumed_stems_from_status(track: str, instance: int) -> list[str]:
    """Read ``initiating_messages`` (this BOOT's consumed stems) from status.yaml."""
    try:
        import yaml as _yaml
        path = _state_dir(track, instance) / "status.yaml"
        payload = _yaml.safe_load(path.read_text()) or {}
        msgs = payload.get("initiating_messages") or []
        return [str(m) for m in msgs]
    except Exception:
        return []


def _bmk9_planning_section(
    track: str,
    instance: int = 0,
    consumed: list[str] | None = None,
) -> str | None:
    """S-BMK9: the '## Planning pass' section for this wake, or None.

    The dispatcher appends plans to the holder's plan file
    (``state/bmk9-briefing.md`` for n=0, ``.instances/{n}/state/`` for
    n>=1), one block per planned message.  This takes the whole file
    (it is removed whether or not anything is shown) and returns only the
    blocks whose message stem is in ``consumed``, the stems this wake's
    BOOT swept (design.synthetic-track-instances~e05399ab P1-P4).  When
    ``consumed`` is None they are read from status.yaml
    ``initiating_messages``.
    """
    try:
        from agent.runtime.benchmark.bmk9_planning_pass import (
            planning_section_for_consumed,
        )
        if consumed is None:
            consumed = _consumed_stems_from_status(track, instance)
        return planning_section_for_consumed(
            _state_dir(track, instance) / "state", consumed
        )
    except Exception:
        return None


def _land_state_section(track: str, instance: int = 0) -> str | None:
    """Land state records this instance's earlier wakes left unfinished
    (bin/reflect-land; design.reflect-land-survives-wake-end~cc5497ef).
    None when there are none.  Never raises."""
    try:
        from agent.lib.land_state import briefing_section
        return briefing_section(PROJECT_ROOT, track, instance)
    except Exception:
        return None


def build_briefing_body(
    track: str,
    instance: int = 0,
    consumed: list[str] | None = None,
    plugin_problem_lines: list[str] | None = None,
) -> str:
    """Deterministic cached body — no timestamps anywhere inside.

    Every wake gets the same sections, whether or not it has mail or an
    active followup.

    ``instance`` scopes inbox and followup reads: n=0 uses track-level paths;
    n>=1 uses ``.instances/{n}/`` so each instance sees only its own state.

    ``consumed`` is the list of inbox stems this wake's BOOT swept; it
    gates the planning-pass section (see _bmk9_planning_section).

    ``plugin_problem_lines`` (agent plugins U4): one line per plugin the
    wake could not load. When not empty they go under a
    ``## Plugins not loaded`` heading before ``## Inbox``; when empty or
    None the body is unchanged.
    """
    sections = ["# Wake Briefing"]
    if plugin_problem_lines:
        sections.append(
            "## Plugins not loaded\n\n"
            + "\n".join(f"- {ln}" for ln in plugin_problem_lines)
        )
    sections.append(_inbox_section(track, instance))
    notes = notes_section(_state_dir(track, instance), PROJECT_ROOT, consumed)
    if notes is not None:
        sections.append(notes)
    land_state = _land_state_section(track, instance)
    if land_state is not None:
        sections.append(land_state)
    sections += [
        _reports_section(track),
        _commits_section(),
        _heartbeat_section(),
    ]
    # S-BMK9: inject planning pass briefing if present (or disabled notice)
    if _is_planner_disabled_briefing():
        sections.append(
            "**Planning pass: disabled** (`REFLECT_DISABLE_PLANNER` is set)."
            " Deliverables opened this wake will have no pre-committed estimate."
        )
        _bmk9_planning_section(track, instance, consumed)  # P4: drop leftovers
    else:
        pp = _bmk9_planning_section(track, instance, consumed)
        if pp is not None:
            sections.append(pp)
    return "\n\n".join(sections)


def build_briefing_footer() -> str:
    """Uncached footer — contains the current timestamp."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return f"_Briefing snapshot taken at {now} — re-read files if staleness matters._"


def _channel_catchup_section(
    track: str,
    instance: int = 0,
    channel_catchup: list | None = None,
    channel_start_marks: dict | None = None,
) -> str:
    """Return the '## Channel updates' section: the posts this instance
    has not been shown yet (above its shown mark on each channel).

    Writes nothing.  What was read is appended to ``channel_catchup``
    (one agent.lib.channels.Collected) when the caller passes a list;
    the wake confirms it after it handed the briefing to the session,
    and only that moves the marks.  ``channel_start_marks`` is passed on
    to collect_catchup (a second session of one wake).

    Returns empty string when nothing is owed or any error occurs (never
    raises).

    Channel updates are appended to the footer (uncached) so the body
    remains cache-stable per FR16.
    """
    try:
        from agent.lib.channels import collect_catchup

        collected = collect_catchup(
            track, instance, start_marks=channel_start_marks
        )
        if channel_catchup is not None:
            channel_catchup.append(collected)
        return collected.text
    except Exception:
        return ""


def _log_health_error(exc: Exception) -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        HEALTH_LOG.parent.mkdir(parents=True, exist_ok=True)
        with HEALTH_LOG.open("a") as fh:
            fh.write(f"{now} [briefing-builder] ERROR: {exc}\n")
    except Exception:
        pass


def build_briefing_content(
    track: str,
    instance: int = 0,
    consumed: list[str] | None = None,
    channel_catchup: list | None = None,
    channel_start_marks: dict | None = None,
    wake_context: str | None = None,
    plugin_problem_lines: list[str] | None = None,
) -> list[dict]:
    """Return content blocks for the briefing synthetic user message.

    ``wake_context`` is prompt.build_wake_context()'s text: the parts of
    the operating context that differ between wakes of one track (own
    inbox paths, INSTANCE CONTEXT, SIBLINGS, archetype includes). It
    opens the footer, so the system prompt stays the same bytes for
    every wake of a track. wake.py builds it with the system prompt,
    before the inbox sweep, and passes the same text to every session
    of the wake.

    No explicit cache_control on either block — the Claude Code CLI binary
    manages its own cache_control breakpoints on system prompt and
    conversation turns. Adding our own static breakpoint permanently
    consumes 1 of the 4 slots the Anthropic API allows, causing deterministic
    400 errors as the conversation deepens (the CLI tries to add a 5th
    breakpoint and the API rejects the call). The body is effectively cached
    via the CLI's sliding-window strategy after the first turn.

    ``instance`` scopes inbox and followup reads: n=0 uses track-level paths;
    n>=1 uses ``.instances/{n}/`` so each instance sees only its own state.
    ``consumed`` is the list of inbox stems this wake's BOOT swept (gates
    the planning-pass section).
    ``channel_catchup``, when a list, receives what the channel catch-up
    read (see _channel_catchup_section); building a briefing moves no
    shown mark.  ``channel_start_marks`` is for a wake's second session.
    ``plugin_problem_lines`` goes to build_briefing_body; wake.py passes
    the same lines to every session of the wake.

    FR17: any exception → stub briefing + health.log entry; never propagates.

    INV-LR-CACHED-BODY-UNCHANGED: Lessons appended to footer only; body
    block is not modified.
    INV-LR-NO-CACHE-SLOT: Two-block structure preserved; no third block added.
    """
    try:
        # Check scry watcher health and post to originator inbox if stale.
        # This is a fire-and-forget check: never raises, never delays the
        # briefing on error.  Rate-limited to once per hour.
        try:
            from agent.lib.scry_staleness_alert import check_and_alert
            check_and_alert(PROJECT_ROOT)
        except Exception:
            pass

        body = build_briefing_body(
            track, instance, consumed,
            plugin_problem_lines=plugin_problem_lines,
        )
        footer_text = build_briefing_footer()

        # Append channel catch-up before the timestamp line.
        # Channel updates contain post timestamps → appended to the footer
        # (uncached) so the body block remains cache-stable per FR16.
        channel_section = _channel_catchup_section(
            track, instance, channel_catchup, channel_start_marks
        )
        if channel_section:
            footer_text = f"{channel_section}\n\n{footer_text}"
        if wake_context:
            footer_text = f"{wake_context.strip()}\n\n{footer_text}"

        # Append relevant lessons to the footer.
        from agent.runtime import lesson_retrieval
        lessons_block = lesson_retrieval.retrieve_for_messages(
            _extract_lesson_messages(track, instance),
            PROJECT_ROOT,
            track,
            planning_on=not _is_planner_disabled_briefing(),
            wake_id=os.environ.get("REFLECT_WAKE_ID", ""),
            instance=instance,
        )
        if lessons_block:
            footer_text = f"{footer_text}\n\n{lessons_block}"

        return [
            {
                "type": "text",
                "text": body,
            },
            {
                "type": "text",
                "text": footer_text,
            },
        ]
    except Exception as exc:
        _log_health_error(exc)
        stub = "# Briefing unavailable — builder error"
        if wake_context:
            # The wake context used to sit in the system prompt, which
            # never failed with the briefing; keep it in the stub.
            stub = f"{stub}\n\n{wake_context.strip()}"
        return [
            {
                "type": "text",
                "text": stub,
            }
        ]
