"""Task delegation service: lifecycle, modes, feedback.

Tasks are always scoped to a project. Files live at
    agntspace-projects/{project_slug}/tasks/{task_slug}.md

When a task is created without a project slug, it lands in the default
"personal" project, which is auto-created on first use.
"""

from __future__ import annotations

import logging
import re
from datetime import UTC, date, datetime
from uuid import uuid4

from agntspace.infra.timezone import local_today, now_local
from agntspace.integrations.calendar_recurrence import RecurrenceError
from agntspace.tasks.ordering import between, board_ranks, identity
from agntspace.tasks.recurrence import consume_count, next_due, resolve_recurrence
from agntspace.text.sections import append_to_section, replace_section
from agntspace.vault.reader import (
    VaultDocument,
    VaultReader,
    render_frontmatter_template,
    set_frontmatter_field,
    set_frontmatter_fields,
)
from agntspace.vault.writer import VaultWriter

log = logging.getLogger(__name__)

STATUSES = ("delegated", "in_progress", "blocked", "review", "done", "cancelled")
MODES = ("jdi", "review", "recommend", "watch")
PRIORITIES = ("low", "normal", "high", "urgent")
DEFAULT_PRIORITY = "normal"

DEFAULT_PROJECT_SLUG = "personal"

_TASK_TEMPLATE = """---
title: "{title}"
entity_type: task
status: delegated
mode: {mode}
domain: {domain}
priority: {priority}
project: {project}
assigned_agent: {assigned_agent}
delegated: "{delegated}"
due: "{due}"
recurrence: "{recurrence}"
completed: ""
last_completed: ""
---

## Brief
{brief}

## Steps

## Progress Log
- {timestamp} — Task delegated.

## Escalation

## Result

## Feedback
"""

_PERSONAL_PROJECT_TEMPLATE = """---
title: "Personal"
entity_type: project
status: active
created: "{created}"
target_date: ""
related_goals: []
assigned_agents: []
linked_kbs: []
---

## Description

Default container for standalone tasks that aren't tied to a specific project.

## Milestones


## Log
- {timestamp} — Personal project created.
"""


class TaskService:
    """Manages project-scoped task files under agntspace-projects/{slug}/tasks/."""

    def __init__(self, vault_reader: VaultReader, vault_writer: VaultWriter) -> None:
        self._reader = vault_reader
        self._writer = vault_writer
        # Post-wired in main.py — lets task creation reflect in the graph
        # immediately via a structural triple refresh.
        self._graph = None  # type: ignore[assignment]

    def _refresh_graph(self) -> None:
        if self._graph is not None:
            try:
                self._graph.refresh_structural_triples()
            except Exception as exc:  # pragma: no cover
                log.debug("Graph structural refresh failed: %s", exc)

    # --- public API ---

    def create_task(
        self,
        title: str,
        brief: str,
        mode: str = "review",
        domain: str = "general",
        project: str | None = None,
        assigned_agent: str | None = None,
        due: str = "",
        priority: str = DEFAULT_PRIORITY,
        recurrence: str = "",
    ) -> str:
        """Create a new task file inside a project. Returns the relative vault path.

        If ``project`` is not given, the default ``personal`` project is used
        and created on-demand. ``assigned_agent`` is the key of the specialist
        that owns execution — surfaces in the graph as (task, assigned_to, agent).
        ``due`` is an optional YYYY-MM-DD date; ``priority`` one of PRIORITIES.
        ``recurrence`` is empty, a preset (daily, weekdays, weekly, monthly,
        yearly), or an RFC-5545 rule. A repeat with no due date is anchored
        to today.
        """
        due = self._validate_due(due)
        recurrence = resolve_recurrence(recurrence)
        if recurrence and not due:
            due = local_today()
        if priority not in PRIORITIES:
            raise ValueError(f"Invalid priority: {priority}")
        project_slug = self._slugify(project) if project else DEFAULT_PROJECT_SLUG
        self._ensure_project(project_slug)

        base_slug = self._slugify(title)
        if not base_slug:
            raise ValueError("Title produces an empty slug")
        # Duplicate TITLES are legitimate (see _unique_task_slug) — only the
        # slug, which is a file identity, has to be unique.
        task_slug = self._unique_task_slug(project_slug, base_slug)
        path = f"projects/{project_slug}/tasks/{task_slug}.md"
        # Two clocks on purpose: `delegated` is an INSTANT (aware UTC, read
        # back by the API/UI), the Progress Log line is DISPLAY. _append_progress
        # stamps later lines with now_local(), so a UTC first line read backwards.
        now_utc = datetime.now(UTC)
        # Rendered through the emitter, never .format()'d: the title is user
        # text, and a `"` in it (`Pay "rent"`) used to close the template's own
        # quote and make the whole file unparseable — the task existed on disk
        # and was invisible to every reader. Duplicate titles make punctuation
        # MORE likely, since disambiguating by hand is the natural next move.
        content = render_frontmatter_template(
            _TASK_TEMPLATE,
            {
                "title": title,
                "mode": mode,
                "domain": domain,
                "priority": priority,
                "project": project_slug,
                "assigned_agent": assigned_agent or "",
                "delegated": now_utc.isoformat(),
                "due": due,
                "recurrence": recurrence,
                "brief": brief,
                "timestamp": now_local().strftime("%Y-%m-%d %H:%M"),
            },
        )
        self._writer.write(path, content, contract_action="create_task")
        self._refresh_graph()
        return path

    def get_task(self, slug: str, project: str | None = None) -> VaultDocument | None:
        """Get a task by slug. Searches all projects unless ``project`` is given."""
        path = self._find_task_path(slug, project)
        if path is None:
            return None
        return self._reader.read(path)

    @staticmethod
    def _split_sections(raw: str) -> dict[str, str]:
        """``{heading: body}`` for a task markdown file.

        Frontmatter is left to the caller — this only splits the `## ` blocks.
        """
        out: dict[str, str] = {}
        current: str | None = None
        buf: list[str] = []
        for line in (raw or "").split("\n"):
            if line.startswith("## "):
                if current is not None:
                    out[current] = "\n".join(buf).strip()
                current = line[3:].strip()
                buf = []
            elif current is not None:
                buf.append(line)
        if current is not None:
            out[current] = "\n".join(buf).strip()
        return out

    # Progress lines this service writes ITSELF. The Progress Log mixes
    # bookkeeping with the user's own notes, and every task has at least the
    # delegated line — so a count of ALL entries is never zero and is useless
    # as "does this task carry information the list doesn't show".
    #
    # Derived from the write sites rather than a regex invented here: the
    # template's "Task delegated.", `update_status`'s "Status changed to X.",
    # a repeating completion's "Completed this occurrence.", and `_reassign`'s
    # "Reassigned from 'a' to 'b'." are the shapes, and each is generated a
    # few lines away. Reading our own writes, not guessing at someone else's
    # (CLAUDE.md: recorded or recovered, never re-derived).
    _SYSTEM_NOTE_PREFIXES = (  # arch:deterministic — mirrors this file's own _append_progress callers
        "Task delegated.",
        "Status changed to ",
        "Completed this occurrence.",
        "Reassigned from ",
    )

    @staticmethod
    def _note_text(entry: str) -> str:
        """The note WITHOUT its ``YYYY-MM-DD HH:MM — `` stamp.

        Entries are kept stamped for the reader (when a note was added is
        part of the note), so the system-note comparison has to look past the
        timestamp — matching the raw entry silently never fires, and every
        task then reports notes it does not have.
        """
        head, sep, tail = entry.partition("—")
        return (tail if sep else head).strip()

    @classmethod
    def _is_system_note(cls, entry: str) -> bool:
        return cls._note_text(entry).startswith(cls._SYSTEM_NOTE_PREFIXES)

    @staticmethod
    def _progress_notes(raw: str) -> list[str]:
        """Every Progress Log entry, oldest first, WITHOUT its bullet.

        The user's own notes live here — `add_progress` appends them and
        nothing has ever read them back. Live 2026-08-10: the owner put a
        trailer URL on a task, asked the agent about it, and was told "I
        found no task notes, specifications, links, or supporting vault
        material attached to it yet" while the line sat in the file. A
        confident false statement about their own data.
        """
        body = TaskService._split_sections(raw).get("Progress Log", "")
        return [
            ln.lstrip("- ").strip()
            for ln in body.split("\n")
            if ln.strip().startswith("-")
        ]

    def get_task_detail(self, slug: str, project: str | None = None) -> dict | None:
        """Full task content INCLUDING its progress notes.

        ``list_tasks`` deliberately stays cheap (frontmatter only, called on
        every dashboard render); this is the read for "tell me about THIS
        task". Returns ``None`` when the slug matches nothing.
        """
        doc = self.get_task(slug, project)
        if doc is None:
            return None
        meta = doc.metadata if isinstance(doc.metadata, dict) else {}
        sections = self._split_sections(doc.raw)
        notes = self._progress_notes(doc.raw)
        return {
            "slug": slug,
            "title": meta.get("title", slug),
            "status": meta.get("status", "unknown"),
            "project": meta.get("project", ""),
            "priority": str(meta.get("priority") or DEFAULT_PRIORITY),
            "due": str(meta.get("due") or ""),
            "recurrence": str(meta.get("recurrence") or ""),
            "last_completed": str(meta.get("last_completed") or ""),
            "completed": str(meta.get("completed") or ""),
            "brief": sections.get("Brief", ""),
            "steps": sections.get("Steps", ""),
            # The whole point of this method: every entry, in order,
            # including the status bookkeeping — a reader asking about ONE
            # task wants the full history.
            "progress_notes": notes,
            # …but the COUNT matches list_tasks' meaning (substantive only),
            # or the same field would mean two different things on two
            # surfaces — the drift Rule 20 is about.
            "note_count": sum(1 for n in notes if not self._is_system_note(n)),
            "escalation": sections.get("Escalation", ""),
            "result": sections.get("Result", ""),
            "feedback": sections.get("Feedback", ""),
        }

    def list_tasks(
        self,
        status_filter: str | None = None,
        project: str | None = None,
    ) -> list[dict]:
        """List tasks across all projects (or one specific project)."""
        files = self._list_task_files(project)
        tasks = []
        for path in files:
            try:
                doc = self._reader.read(path)
            except (FileNotFoundError, OSError):
                continue
            meta = doc.metadata
            task_status = meta.get("status", "unknown")
            if status_filter and task_status != status_filter:
                continue
            # project slug is the parent-of-parent of the task file
            # projects/{project_slug}/tasks/{task_slug}.md
            parts = path.split("/")
            project_slug = parts[1] if len(parts) >= 4 else meta.get("project", "")
            updated_at = ""
            try:
                paths = getattr(self._reader, "paths", None)
                if paths is not None:
                    physical = paths.resolve(path)
                    updated_at = datetime.fromtimestamp(
                        physical.stat().st_mtime, UTC
                    ).isoformat()
            except OSError:
                updated_at = ""
            completed = str(meta.get("completed") or "")
            if task_status == "done" and not completed:
                # Legacy done tasks predate the ``completed`` field — recover
                # the timestamp from the Progress Log status line (local time,
                # same clock the field itself uses). Last match wins: a task
                # can be reopened and re-done.
                hits = re.findall(
                    r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) — Status changed to done\.",
                    doc.raw,
                    flags=re.MULTILINE,
                )
                if hits:
                    completed = hits[-1].replace(" ", "T", 1)
            tasks.append({
                "slug": parts[-1].removesuffix(".md"),
                "title": meta.get("title", parts[-1].removesuffix(".md")),
                "status": task_status,
                "mode": meta.get("mode", "review"),
                "domain": meta.get("domain", ""),
                "priority": str(meta.get("priority") or DEFAULT_PRIORITY),
                "project": project_slug,
                "delegated": meta.get("delegated", ""),
                "assigned_agent": meta.get("assigned_agent", "") or "",
                "due": str(meta.get("due") or ""),
                "recurrence": str(meta.get("recurrence") or ""),
                "last_completed": str(meta.get("last_completed") or ""),
                "completed": completed,
                "updated_at": updated_at,
                "kanban_rank": str(meta.get("kanban_rank", "")),
                # The SIGNAL that a task carries information this list does
                # NOT contain. Without it the agent has no reason to call
                # get_task and answers "no notes" from a list that never
                # held any — exactly what happened.
                #
                # Counts SUBSTANTIVE notes only. Every task has at least the
                # "Task delegated." line, so counting all entries is never
                # zero and the agent would either fetch every task or learn
                # to ignore the field.
                "note_count": sum(
                    1 for n in self._progress_notes(doc.raw)
                    if not self._is_system_note(n)
                ),
            })
        ranks = board_ranks(tasks)
        for position, task in enumerate(sorted(tasks, key=lambda task: ranks[identity(task)])):
            task["kanban_position"] = position
        return tasks

    def move_on_board(
        self, slug: str, new_status: str, project: str,
        before: dict | None = None,
    ) -> dict:
        """Place a project-scoped task before an anchor, or at column end.

        Anchors are resolved against the full board, so filtered-out tasks
        retain their relative order. Status and rank share one vault write.
        A repeating task dropped on Done is ranked into Delegated instead:
        the Done-column anchor is not a place in that column.
        """
        if not project:
            raise ValueError("Project is required when ordering a task")
        if new_status not in STATUSES:
            raise ValueError(f"Invalid status: {new_status}")
        tasks = self.list_tasks()
        key = (project, slug)
        task = next((task for task in tasks if identity(task) == key), None)
        if task is None:
            raise FileNotFoundError(f"Task not found in project: {project}/{slug}")
        path = self._find_task_path(slug, project)
        if path is None:
            raise FileNotFoundError(f"Task not found: {slug}")
        doc = self._reader.read(path)
        current = str(doc.metadata.get("status") or task["status"])
        outcome = self._recurrence_outcome(doc.metadata, new_status) if current != new_status else None
        target_status = outcome["status"] if outcome else new_status
        if outcome and outcome["recurred"]:
            before = None
        ranks = board_ranks(tasks)
        column = sorted(
            (item for item in tasks if item["status"] == target_status and identity(item) != key),
            key=lambda item: ranks[identity(item)],
        )
        index = len(column)
        if before is not None:
            if not isinstance(before, dict) or not before.get("slug") or not before.get("project"):
                raise ValueError("Target task requires a slug and project")
            anchor = identity(before)
            if anchor == key and current == new_status:
                return self._status_view(doc.metadata, current)
            index = next((i for i, item in enumerate(column) if identity(item) == anchor), -1)
            if index < 0:
                raise ValueError("Target task moved or disappeared; refresh the board and try again")
        left = ranks[identity(column[index - 1])] if index else None
        right = ranks[identity(column[index])] if index < len(column) else None
        rank = between(left, right)
        # Keep ranks unique across statuses too: a later legacy status-only
        # update retains its rank and must not disturb another card's order.
        occupied = set(ranks.values())
        while rank in occupied:
            rank = between(left, rank)
        updates: dict[str, str] = {"kanban_rank": str(rank)}
        content = doc.raw
        if outcome:
            updates.update(outcome["updates"])
            content = self._with_progress(content, outcome["note"])
        content = self._set_frontmatter_values(content, updates)
        self._writer.write(path, content, contract_action="create_task")
        if outcome:
            return self._public_status(outcome)
        return self._status_view(doc.metadata, current)

    def update_status(self, slug: str, new_status: str, project: str | None = None) -> dict:
        """Update a task's status.

        A transition to ``done`` stamps a ``completed`` timestamp (local
        time — the day-bucketing consumers compare local dates); any other
        transition clears it. Downstream context builders (daily memory,
        EOD report) date-filter on this field so a task finished weeks ago
        can never re-enter "today's" narrative as a fresh completion.

        A repeating task is the exception: finishing the current occurrence
        writes the next due date and returns the task to ``delegated`` in
        the same write. The result's ``status`` is the status on disk.
        """
        if new_status not in STATUSES:
            raise ValueError(f"Invalid status: {new_status}")
        path = self._find_task_path(slug, project)
        if path is None:
            raise FileNotFoundError(f"Task not found: {slug}")
        doc = self._reader.read(path)
        outcome = self._recurrence_outcome(doc.metadata, new_status)
        content = self._with_progress(doc.raw, outcome["note"])
        content = self._set_frontmatter_values(content, outcome["updates"])
        self._writer.write(path, content, contract_action="create_task")
        return self._public_status(outcome)

    def _recurrence_outcome(self, meta: dict, requested: str) -> dict:
        """What one status write should persist, including a repeat bounce.

        ``requested == done`` on a rule that still has a future date does not
        persist ``done``. The progress note is one of this file's system-note
        prefixes so it does not inflate ``note_count``.
        """
        rule = str(meta.get("recurrence") or "").strip()
        due = str(meta.get("due") or "")
        title = str(meta.get("title") or "")
        now = now_local().isoformat()
        outcome = {
            "status": requested,
            "due": due,
            "recurrence": rule,
            "recurred": False,
            "last_completed": str(meta.get("last_completed") or ""),
            "title": title,
            "note": f"Status changed to {requested}.",
            "updates": {
                "status": requested,
                "completed": now if requested == "done" else "",
            },
        }
        if requested != "done" or not rule:
            return outcome
        try:
            nxt = next_due(rule, due=due, today=local_today())
        except RecurrenceError:
            outcome["note"] = "Status changed to done. The repeat rule could not be read."
            return outcome
        if not nxt:
            outcome["note"] = "Status changed to done. The repeat has no further date."
            return outcome
        # COUNT is relative to the due date we store. Spending one occurrence
        # keeps a "twice" rule from restarting forever on the next due date.
        remaining = consume_count(resolve_recurrence(rule))
        outcome.update(
            status="delegated",
            due=nxt,
            recurrence=remaining,
            recurred=True,
            last_completed=now,
            note=f"Completed this occurrence. Next due {nxt}.",
            updates={
                "status": "delegated",
                "due": nxt,
                "recurrence": remaining,
                "completed": "",
                "last_completed": now,
            },
        )
        return outcome

    @staticmethod
    def _public_status(outcome: dict) -> dict:
        return {
            key: outcome[key]
            for key in ("status", "due", "recurrence", "recurred", "last_completed", "title")
        }

    @staticmethod
    def _status_view(meta: dict, status: str) -> dict:
        """The task as it already is. A reorder is not a completion."""
        return {
            "status": status,
            "due": str(meta.get("due") or ""),
            "recurrence": str(meta.get("recurrence") or ""),
            "recurred": False,
            "last_completed": str(meta.get("last_completed") or ""),
            "title": str(meta.get("title") or ""),
        }

    def update_brief(
        self, slug: str, brief: str, project: str | None = None
    ) -> None:
        """Replace the task's ## Brief body. Mirrors CoachService.update_goal()."""
        path = self._find_task_path(slug, project)
        if path is None:
            raise FileNotFoundError(f"Task not found: {slug}")
        doc = self._reader.read(path)
        # Through the shared section helper, like the goal and project writers
        # (text/sections.py). The regex it replaced wanted the heading spelled
        # exactly `## Brief\n`: on `## Brief ` (a trailing space) or a
        # `## Briefing` heading beside a missing Brief, it wrote the file back
        # unchanged while the route answered "updated" (measured 2026-09-25).
        # A missing section is created at the end of the body.
        new_content = replace_section(doc.raw, "Brief", brief)
        self._writer.write(path, new_content, contract_action="create_task")

    def add_progress(
        self,
        slug: str,
        note: str,
        project: str | None = None,
        *,
        trust_reason: str | None = None,
    ) -> None:
        """Add a progress log entry.

        ``trust_reason`` marks a bookkeeping append whose decision site
        already belongs to the user (e.g. a finished focus session logging
        its minutes) — same pattern as graph_persist. Callers inside a
        contract-checked scope leave it None.
        """
        self._append_progress(slug, note, project, trust_reason=trust_reason)

    def update_fields(
        self,
        slug: str,
        *,
        due: str | None = None,
        priority: str | None = None,
        mode: str | None = None,
        domain: str | None = None,
        recurrence: str | None = None,
        last_completed: str | None = None,
        project: str | None = None,
    ) -> None:
        """Update editable frontmatter fields. Only provided fields change.

        ``due`` accepts a YYYY-MM-DD date or "" to clear. ``priority`` must be
        one of PRIORITIES, ``mode`` one of MODES. ``domain`` is a free-form
        trust-domain label (any non-empty string — user text, not an enum).
        ``recurrence`` is a preset, an RFC-5545 rule, or "" to stop repeating.
        A new rule with no due date is anchored to today. ``last_completed``
        is the undo restore for a repeated completion ("" clears it); it is
        not a way to mark a task finished.
        Raises ValueError on invalid values, FileNotFoundError on unknown slug.
        """
        updates: dict[str, str] = {}
        if due is not None:
            updates["due"] = self._validate_due(due)  # emitter quotes
        if recurrence is not None:
            rule = resolve_recurrence(recurrence)
            updates["recurrence"] = rule
            if rule and not updates.get("due"):
                current_due = updates.get("due")
                if current_due is None:
                    path = self._find_task_path(slug, project)
                    if path is None:
                        raise FileNotFoundError(f"Task not found: {slug}")
                    current_due = str(self._reader.read(path).metadata.get("due") or "").strip()
                if not current_due:
                    updates["due"] = local_today()
        if last_completed is not None:
            text = last_completed.strip()
            if text:
                try:
                    datetime.fromisoformat(text)
                except ValueError as exc:
                    raise ValueError(
                        f"Invalid last_completed timestamp: {last_completed}"
                    ) from exc
            updates["last_completed"] = text
        if priority is not None:
            if priority not in PRIORITIES:
                raise ValueError(f"Invalid priority: {priority}")
            updates["priority"] = priority
        if mode is not None:
            if mode not in MODES:
                raise ValueError(f"Invalid mode: {mode}")
            updates["mode"] = mode
        if domain is not None:
            domain = domain.strip()
            if not domain:
                raise ValueError("Domain cannot be empty")
            updates["domain"] = domain
        if not updates:
            return
        self._update_metadata_many(slug, updates, project)

    def rename_task(
        self, slug: str, new_title: str, project: str | None = None
    ) -> dict:
        """Rename a task: rewrite title and move file if slug changes."""
        old_path = self._find_task_path(slug, project)
        if old_path is None:
            raise FileNotFoundError(f"Task not found: {slug}")

        new_slug = self._slugify(new_title)
        if not new_slug:
            raise ValueError("New title produces an empty slug")

        project_slug = old_path.split("/")[1]
        doc = self._reader.read(old_path)
        # Emitter, not a regex upsert — the replacement text is the user's new
        # title, so `Pay "rent"` would otherwise land unescaped inside the
        # template's own quotes and corrupt the file.
        content = set_frontmatter_field(doc.raw, "title", new_title)

        if new_slug == slug:
            self._writer.write(old_path, content, contract_action="create_task")
            self._refresh_graph()
            return {"slug": slug, "project": project_slug}

        # A rename onto a taken slug gets a suffix rather than a refusal —
        # renaming a task to a title another task already uses is the same
        # legitimate duplicate-name case create_task allows.
        new_slug = self._unique_task_slug(project_slug, new_slug)
        new_path = f"projects/{project_slug}/tasks/{new_slug}.md"

        self._writer.write(new_path, content, contract_action="create_task")

        try:
            old_physical = (
                self._reader.paths.resolve(old_path)
                if self._reader.paths
                else self._reader._vault_dir / old_path  # noqa: SLF001
            )
            if old_physical.is_file():
                old_physical.unlink()
        except Exception:
            pass

        self._refresh_graph()
        return {"slug": new_slug, "project": project_slug}

    def reassign_agent(
        self,
        slug: str,
        new_agent: str,
        *,
        by: str = "",
        reason: str = "",
        current_project: str | None = None,
    ) -> tuple[str, str]:
        """Hand a task to another agent (bots B5, 2026-09-06).

        Returns ``(previous_agent, path)``. Ownership is ``assigned_agent`` —
        the field the graph already reads as (task, assigned_to, agent); no
        second owner field. The frontmatter is EMITTED through
        ``set_frontmatter_field`` (never interpolated), and the progress log
        records who handed it over and why. A no-op when the agent is
        unchanged."""
        from agntspace.vault.reader import set_frontmatter_field

        path = self._find_task_path(slug, current_project)
        if path is None:
            raise FileNotFoundError(f"Task not found: {slug}")
        new_agent = (new_agent or "").strip()
        if not new_agent:
            raise ValueError("new_agent is required")
        doc = self._reader.read(path)
        previous = str((doc.metadata or {}).get("assigned_agent") or "").strip()
        if previous == new_agent:
            return previous, path
        content = set_frontmatter_field(doc.raw, "assigned_agent", new_agent)
        self._writer.write(path, content, contract_action="create_task")
        project_slug = path.split("/")[1]
        who = f" by {by}" if by else ""
        why = f": {reason}" if reason else ""
        self._append_progress(
            slug, f"Handed over from '{previous or 'nobody'}' to '{new_agent}'{who}{why}.", project_slug,
        )
        return previous, path

    def reassign_project(
        self, slug: str, new_project: str, current_project: str | None = None
    ) -> tuple[str, str]:
        """Move a task from one project to another.

        Returns (old_project_slug, new_path).
        """
        old_path = self._find_task_path(slug, current_project)
        if old_path is None:
            raise FileNotFoundError(f"Task not found: {slug}")

        old_project_slug = old_path.split("/")[1]
        new_project_slug = self._slugify(new_project)
        if new_project_slug == old_project_slug:
            return old_project_slug, old_path

        # New project must already exist (except the default personal fallback).
        self._ensure_project(new_project_slug)

        doc = self._reader.read(old_path)
        # SET the field. The `re.sub(r"^project:...")` it replaced was a no-op
        # on a task without the key — the file moved and its frontmatter still
        # named no project, so the graph's (task, part_of, project) triple
        # never formed — and, unscoped, it rewrote a BODY line starting with
        # `project:` (measured 2026-09-25).
        content = set_frontmatter_field(doc.raw, "project", new_project_slug)
        # The destination project may already hold a task with this slug —
        # two projects legitimately carry same-named tasks. Suffix rather
        # than clobber the task that was already there.
        moved_slug = self._unique_task_slug(new_project_slug, slug)
        new_path = f"projects/{new_project_slug}/tasks/{moved_slug}.md"
        self._writer.write(new_path, content, contract_action="create_task")
        self._append_progress(
            moved_slug,
            f"Reassigned from '{old_project_slug}' to '{new_project_slug}'.",
            new_project_slug,
        )

        # Delete the old file from disk
        try:
            old_physical = (
                self._reader.paths.resolve(old_path)
                if self._reader.paths
                else self._reader._vault_dir / old_path  # noqa: SLF001
            )
            if old_physical.is_file():
                old_physical.unlink()
        except Exception:
            pass

        self._refresh_graph()
        return old_project_slug, new_path

    def set_feedback(
        self,
        slug: str,
        rating: str,
        note: str = "",
        project: str | None = None,
    ) -> dict:
        """Set feedback on a completed task. Returns feedback data for trust updates."""
        if rating not in ("good", "needs_improvement", "redo"):
            raise ValueError(f"Invalid rating: {rating}")

        path = self._find_task_path(slug, project)
        if path is None:
            raise FileNotFoundError(f"Task not found: {slug}")

        doc = self._reader.read(path)
        domain = doc.metadata.get("domain", "general")

        feedback_text = f"Rating: {rating}"
        if note:
            feedback_text += f'\nNote: "{note}"'

        # Into the section through the shared helper. The
        # `content.replace("## Feedback\n", ...)` it replaced needed a newline
        # after the heading, but Feedback is the template's LAST section and
        # the YAML emitter writes no final newline: every task created since
        # create_task renders through the emitter (2026-07-28) ends in a bare
        # `## Feedback`, so the rating was dropped from the file while the
        # route answered success (measured 2026-09-25 — 4 of the owner's 15
        # tasks end that way). Ratings now read oldest first, like the log.
        content = append_to_section(doc.raw, "Feedback", feedback_text)

        # Also finish the task if it is still open — the SAME transition
        # update_status makes. A repeating task is rescheduled instead of
        # left done. The unscoped `re.sub(r"^status:...")` this replaced was
        # a no-op on a task without the key and rewrote a BODY line starting
        # with `status:` ("status: done on the vendor").
        outcome = None
        if str(doc.metadata.get("status") or "") != "done":
            outcome = self._recurrence_outcome(doc.metadata, "done")
            content = set_frontmatter_fields(content, outcome["updates"])
            content = self._with_progress(content, outcome["note"])

        self._writer.write(path, content, contract_action="create_task")

        public = self._public_status(outcome) if outcome else {
            "status": str(doc.metadata.get("status") or ""),
            "due": str(doc.metadata.get("due") or ""),
            "recurrence": str(doc.metadata.get("recurrence") or ""),
            "recurred": False,
            "last_completed": str(doc.metadata.get("last_completed") or ""),
            "title": str(doc.metadata.get("title") or ""),
        }
        return {"slug": slug, "domain": domain, "rating": rating, "note": note, **public}

    def delete_task(self, slug: str, project: str | None = None) -> str:
        """Delete a task file. Returns the project slug it belonged to."""
        path = self._find_task_path(slug, project)
        if path is None:
            raise FileNotFoundError(f"Task not found: {slug}")
        project_slug = path.split("/")[1]
        physical = (
            self._reader.paths.resolve(path)
            if self._reader.paths
            else self._reader._vault_dir / path  # noqa: SLF001
        )
        if physical.is_file():
            physical.unlink()
        self._refresh_graph()
        return project_slug

    def infer_mode(self, text: str) -> str:
        """Infer delegation mode from natural language phrasing."""
        lower = text.lower()
        if any(p in lower for p in ["let me review", "show me first", "check with me"]):
            return "review"
        if any(p in lower for p in ["what are my options", "recommend", "research"]):
            return "recommend"
        if any(p in lower for p in ["let me know when", "watch", "alert me", "notify me"]):
            return "watch"
        return "jdi"

    # --- internals ---

    def _ensure_project(self, project_slug: str) -> None:
        """Create a project shell if it does not exist. Only auto-creates the default."""
        project_file = f"projects/{project_slug}/PROJECT.md"
        if self._reader.exists(project_file):
            return
        if project_slug != DEFAULT_PROJECT_SLUG:
            # Non-default projects must be created explicitly via ProjectService.
            raise FileNotFoundError(
                f"Project '{project_slug}' does not exist. Create it first."
            )
        # LOCAL — same contract as ProjectService.create_project(), which
        # writes the identical PROJECT.md shape. Both uses are display.
        now = now_local()
        content = _PERSONAL_PROJECT_TEMPLATE.format(
            created=now.strftime("%Y-%m-%d"),
            timestamp=now.strftime("%Y-%m-%d %H:%M"),
        )
        self._writer.write(project_file, content, contract_action="create_task")
        # Seed the standard subdirs so the project looks like any other.
        for sub in ("tasks", "notes", "output"):
            self._writer.write(
                f"projects/{project_slug}/{sub}/.gitkeep", "",
                contract_action="create_task",
            )

    def _list_task_files(self, project: str | None) -> list[str]:
        """Return logical paths of task files, optionally scoped to one project."""
        if project:
            project_slug = self._slugify(project)
            files = self._reader.list_files(
                f"projects/{project_slug}/tasks", "*.md"
            )
            return [f"projects/{project_slug}/tasks/{f.name}" for f in files]

        # Scan all projects: projects/*/tasks/*.md
        files = self._reader.list_files("projects", "*/tasks/*.md")
        out: list[str] = []
        for f in files:
            # Reconstruct the logical path from the physical path.
            # f will look like .../agntspace-projects/{slug}/tasks/{task}.md
            parts = f.parts
            try:
                # Find the "tasks" segment and take slug + filename around it.
                idx = len(parts) - 2  # tasks
                if parts[idx] == "tasks":
                    project_slug = parts[idx - 1]
                    out.append(f"projects/{project_slug}/tasks/{f.name}")
            except (IndexError, ValueError):
                continue
        return out

    def _find_task_path(self, slug: str, project: str | None) -> str | None:
        """Locate the logical path for a task slug."""
        if project:
            project_slug = self._slugify(project)
            path = f"projects/{project_slug}/tasks/{slug}.md"
            return path if self._reader.exists(path) else None

        # Scan all projects for the first match.
        for path in self._list_task_files(None):
            if path.endswith(f"/tasks/{slug}.md"):
                return path
        return None

    def _update_metadata(
        self, slug: str, key: str, value: str, project: str | None
    ) -> None:
        self._update_metadata_many(slug, {key: value}, project)

    def _update_metadata_many(
        self, slug: str, updates: dict[str, str], project: str | None
    ) -> None:
        """Update several frontmatter keys in a single vault write."""
        path = self._find_task_path(slug, project)
        if path is None:
            raise FileNotFoundError(f"Task not found: {slug}")
        content = self._reader.read(path).raw
        content = self._set_frontmatter_values(content, updates)
        self._writer.write(path, content, contract_action="create_task")

    @staticmethod
    def _set_frontmatter_values(content: str, updates: dict) -> str:
        """Update — or insert, for keys legacy files don't carry yet —
        frontmatter keys, escaped by the YAML emitter.

        Was a regex upsert that wrote values **bare**: ``f"{key}: {value}"``.
        The key set is caller-supplied (``update_fields`` passes whatever the
        API/agent sends), so a title or brief containing ``: ``, a leading
        ``- ``, a ``#`` or a newline silently produced an unreadable task.
        """
        return set_frontmatter_fields(content, updates)

    def _append_progress(
        self,
        slug: str,
        note: str,
        project: str | None,
        *,
        trust_reason: str | None = None,
    ) -> None:
        path = self._find_task_path(slug, project)
        if path is None:
            raise FileNotFoundError(f"Task not found: {slug}")
        doc = self._reader.read(path)
        content = self._with_progress(doc.raw, note)
        if trust_reason:
            self._writer.write(path, content, trust_reason=trust_reason)
        else:
            self._writer.write(path, content, contract_action="create_task")

    @staticmethod
    def _with_progress(content: str, note: str) -> str:
        """``content`` with a stamped ``note`` appended to its Progress Log.

        Through the shared section helper. The regex it replaced needed a
        newline after the section's last line, so on a file whose Progress
        Log is its LAST section, after an emitter write, it appended a SECOND
        ``## Progress Log`` (measured 2026-09-25; the project log did the
        same). A missing section is created at the end.
        """
        timestamp = now_local().strftime("%Y-%m-%d %H:%M")
        return append_to_section(content, "Progress Log", f"- {timestamp} — {note}")

    @staticmethod
    def _validate_due(due: str) -> str:
        """Normalize a due date: "" clears it, otherwise strict YYYY-MM-DD."""
        due = (due or "").strip()
        if not due:
            return ""
        try:
            date.fromisoformat(due)
        except ValueError as exc:
            raise ValueError(f"Invalid due date (expected YYYY-MM-DD): {due}") from exc
        return due

    @staticmethod
    def _slugify(text: str) -> str:
        slug = text.lower().strip()
        slug = re.sub(r"[^\w\s-]", "", slug)
        slug = re.sub(r"[\s_]+", "-", slug)
        slug = re.sub(r"-+", "-", slug)
        return slug[:60].strip("-")

    def _unique_task_slug(self, project_slug: str, base: str) -> str:
        """Return a free task slug in ``project_slug``, suffixing on collision.

        Duplicate task TITLES are legitimate and must stay possible: the same
        chore recurs ("Pay rent"), and two unrelated pieces of work can
        honestly share a name. The slug is a FILE identity, not a uniqueness
        constraint on the title — so a taken slug yields ``base-2``,
        ``base-3``, … and both tasks survive with their own status, brief and
        progress log.

        Before this existed, a second task with an existing title resolved to
        the SAME path and the write silently replaced the first one (or, when
        the two rendered byte-identically, was skipped by the writer's
        anti-churn guard and appeared to do nothing at all). Either way the
        user's second task did not exist afterwards, with no error raised.

        The suffix is trimmed into the 60-char slug budget ``_slugify``
        enforces, so long titles don't grow paths without bound. The scan is
        bounded; past the bound a random suffix guarantees termination rather
        than looping forever on a pathological directory.
        """
        def taken(candidate: str) -> bool:
            return self._reader.exists(f"projects/{project_slug}/tasks/{candidate}.md")

        if not taken(base):
            return base

        for n in range(2, 1000):
            suffix = f"-{n}"
            stem = base[: 60 - len(suffix)].rstrip("-") or "task"
            candidate = f"{stem}{suffix}"
            if not taken(candidate):
                return candidate

        # Pathological fallback — 998 same-titled tasks in one project. A
        # random suffix always terminates; it is never reached in practice.
        suffix = f"-{uuid4().hex[:8]}"
        stem = base[: 60 - len(suffix)].rstrip("-") or "task"
        return f"{stem}{suffix}"
