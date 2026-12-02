"""SQLite timesheet. The server owns the rows; rates are snapshotted onto each entry.

No LLM call exists in this module. Strategy (codes, cascade, caps, week start)
comes from the time-reporting skill. Project and task identity comes from the
existing project and task services — a sub-project is a project with ``parent``.
"""

from __future__ import annotations

import asyncio
import csv
import io
import json
import logging
import sqlite3
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import aiosqlite

from agntspace.infra.timezone import get_tz, to_local
from agntspace.time_reporting.calc import (
    WEEKDAYS,
    elapsed_minutes,
    expand_calendar,
    fill_day_targets,
    format_hours,
    formula_safe,
    normalize_weekdays,
    parse_date,
    parse_duration,
    parse_rate,
    period_bounds,
    price_entry,
    resolve_planned_end,
    resolve_rates,
    resolve_started_at,
    slugify_code,
    sum_money,
    valid_color,
    valid_currency,
    valid_slug,
    week_bounds,
    week_days,
    year_schedule,
)
from agntspace.time_reporting.errors import TimeError
from agntspace.time_reporting.policy import load_time_config

log = logging.getLogger(__name__)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS time_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    work_date TEXT NOT NULL,
    project_slug TEXT NOT NULL DEFAULT '',
    project_title TEXT NOT NULL DEFAULT '',
    subproject_slug TEXT NOT NULL DEFAULT '',
    subproject_title TEXT NOT NULL DEFAULT '',
    task_slug TEXT NOT NULL DEFAULT '',
    task_title TEXT NOT NULL DEFAULT '',
    time_code TEXT NOT NULL,
    time_code_name TEXT NOT NULL DEFAULT '',
    minutes INTEGER NOT NULL,
    multiplier TEXT NOT NULL,
    billable INTEGER NOT NULL,
    bill_rate TEXT NOT NULL,
    cost_rate TEXT NOT NULL,
    currency TEXT NOT NULL,
    bill_amount TEXT NOT NULL,
    cost_amount TEXT NOT NULL,
    bill_rate_override TEXT,
    cost_rate_override TEXT,
    note TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'draft',
    source TEXT NOT NULL DEFAULT 'manual',
    calendar_key TEXT NOT NULL DEFAULT '',
    started_at TEXT,
    ended_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_time_entries_date ON time_entries(work_date);
CREATE INDEX IF NOT EXISTS idx_time_entries_project ON time_entries(project_slug);
CREATE INDEX IF NOT EXISTS idx_time_entries_code ON time_entries(time_code);
CREATE TABLE IF NOT EXISTS time_codes (
    slug TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    names_json TEXT NOT NULL DEFAULT '{}',
    kind TEXT NOT NULL,
    multiplier TEXT NOT NULL,
    billable INTEGER NOT NULL,
    requires_project INTEGER NOT NULL,
    color TEXT NOT NULL DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1,
    sort_order INTEGER NOT NULL DEFAULT 0,
    seeded INTEGER NOT NULL DEFAULT 0,
    budget_minutes INTEGER,
    budget_period TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS time_rates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scope TEXT NOT NULL,
    project_slug TEXT NOT NULL DEFAULT '',
    task_slug TEXT NOT NULL DEFAULT '',
    bill_rate TEXT NOT NULL DEFAULT '',
    cost_rate TEXT NOT NULL DEFAULT '',
    currency TEXT NOT NULL DEFAULT '',
    UNIQUE(scope, project_slug, task_slug)
);
CREATE TABLE IF NOT EXISTS time_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS time_weeks (
    week_start TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    submitted_at TEXT
);
CREATE TABLE IF NOT EXISTS time_timer (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    started_at TEXT NOT NULL,
    project_slug TEXT NOT NULL DEFAULT '',
    subproject_slug TEXT NOT NULL DEFAULT '',
    task_slug TEXT NOT NULL DEFAULT '',
    time_code TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    planned_end_at TEXT
);
CREATE TABLE IF NOT EXISTS time_budgets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    period TEXT NOT NULL,
    period_start TEXT NOT NULL,
    period_end TEXT NOT NULL,
    project_slug TEXT NOT NULL DEFAULT '',
    project_title TEXT NOT NULL DEFAULT '',
    minutes INTEGER NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(period, period_start, period_end, project_slug)
);
CREATE INDEX IF NOT EXISTS idx_time_budgets_window ON time_budgets(period_start, period_end);
CREATE TABLE IF NOT EXISTS time_holidays (
    holiday_date TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    minutes INTEGER
);
CREATE TABLE IF NOT EXISTS time_schedule (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    project_slug TEXT NOT NULL DEFAULT '',
    subproject_slug TEXT NOT NULL DEFAULT '',
    task_slug TEXT NOT NULL DEFAULT '',
    time_code TEXT NOT NULL DEFAULT '',
    minutes INTEGER
);
CREATE TABLE IF NOT EXISTS time_holiday_skips (
    holiday_date TEXT PRIMARY KEY,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS time_schedule_days (
    weekday TEXT PRIMARY KEY,
    minutes INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS time_calendar_drops (
    draft_key TEXT PRIMARY KEY,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS time_calendar_memory (
    title_key TEXT PRIMARY KEY,
    project_slug TEXT NOT NULL DEFAULT '',
    subproject_slug TEXT NOT NULL DEFAULT '',
    task_slug TEXT NOT NULL DEFAULT '',
    time_code TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS time_week_reminders (
    week_start TEXT NOT NULL,
    ask_key TEXT NOT NULL,
    short_days INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (week_start, ask_key)
);
CREATE TABLE IF NOT EXISTS time_week_lines (
    week_start TEXT NOT NULL,
    project_slug TEXT NOT NULL DEFAULT '',
    subproject_slug TEXT NOT NULL DEFAULT '',
    task_slug TEXT NOT NULL DEFAULT '',
    time_code TEXT NOT NULL,
    PRIMARY KEY (week_start, project_slug, subproject_slug, task_slug, time_code)
);
"""


def _match_named(rows: list[dict], ref: str, *, unknown: str, ambiguous: str) -> dict:
    """Exact slug, then a unique slug/title fold. Several hits name every slug."""
    exact = [row for row in rows if row.get("slug") == ref]
    if len(exact) == 1:
        return exact[0]
    folded = [row for row in rows if str(row.get("slug") or "").casefold() == ref.casefold()]
    titled = [
        row for row in rows
        if str(row.get("title") or row.get("name") or "").casefold() == ref.casefold()
    ]
    chosen: dict[str, dict] = {}
    for row in folded + titled:
        chosen[str(row.get("slug"))] = row
    if len(chosen) == 1:
        return next(iter(chosen.values()))
    if not chosen:
        raise TimeError(unknown, f"Nothing matches {ref!r}.")
    slugs = ", ".join(sorted(chosen))
    raise TimeError(ambiguous, f"More than one match for {ref!r}: {slugs}. Pass the slug.")


class TimeReportingService:
    """Async timesheet store on the vault's ``agntspace.db``."""

    def __init__(
        self,
        db: aiosqlite.Connection,
        db_read: aiosqlite.Connection | None = None,
        activity_logger: object | None = None,
        skill_loader: object | None = None,
        project_service: object | None = None,
        task_service: object | None = None,
        now_fn: Callable[[], datetime] | None = None,
        config_dir=None,
    ) -> None:
        self._db = db
        # Reads and writes share one connection so a row is visible in the
        # same request that inserted it. A second connection is accepted for
        # call-site symmetry with FocusService and not used.
        self._db_read = db_read if db_read is not None else db
        self._activity = activity_logger
        self._skills = skill_loader
        self._projects = project_service
        self._tasks = task_service
        self._now = now_fn or (lambda: datetime.now(UTC))
        self._config_dir = config_dir
        self._calendar_store = None

    def attach_calendar(self, store: object | None) -> None:
        """The calendar is built later than this service. Drafts stay empty until it is set."""
        self._calendar_store = store

    async def init_schema(self) -> None:
        await self._db.executescript(_SCHEMA)
        await self._db.commit()
        await self._migrate_timer()
        await self._migrate_code_budgets()
        await self._migrate_holiday_minutes()
        await self._migrate_calendar_key()
        await self._seed()

    def _config(self) -> dict:
        return load_time_config(self._skills, self._config_dir)

    def _today(self) -> str:
        return to_local(self._now()).date().isoformat()

    def _stamp(self) -> str:
        return self._now().isoformat()

    async def _seed(self) -> None:
        """Insert factory codes and the default rate row. Existing slugs stay."""
        bundle = self._config()
        policy = bundle["policy"]
        for code in bundle["codes"]:
            await self._db.execute(
                """INSERT INTO time_codes (
                       slug, name, names_json, kind, multiplier, billable,
                       requires_project, color, active, sort_order, seeded
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?, 1)
                   ON CONFLICT(slug) DO NOTHING""",
                (
                    code["slug"], code["name"], json.dumps(code["names"], ensure_ascii=False),
                    code["kind"], code["multiplier"], int(code["billable"]),
                    int(code["requires_project"]), code["color"], code["sort_order"],
                ),
            )
        await self._db.execute(
            "INSERT INTO time_settings (key, value) VALUES ('currency', ?) "
            "ON CONFLICT(key) DO NOTHING",
            (policy["default_currency"],),
        )
        await self._db.execute(
            "INSERT INTO time_settings (key, value) VALUES ('week_starts_on', ?) "
            "ON CONFLICT(key) DO NOTHING",
            (policy["week_starts_on"],),
        )
        await self._db.execute(
            """INSERT INTO time_rates (scope, project_slug, task_slug, bill_rate, cost_rate, currency)
               VALUES ('default', '', '', '', '', ?)
               ON CONFLICT(scope, project_slug, task_slug) DO NOTHING""",
            (policy["default_currency"],),
        )
        await self._db.commit()

    async def _migrate_timer(self) -> None:
        """Add ``planned_end_at`` on vaults created before the timer carried a plan."""
        async with self._db.execute("PRAGMA table_info(time_timer)") as cur:
            columns = {row["name"] for row in await cur.fetchall()}
        if columns and "planned_end_at" not in columns:
            await self._db.execute("ALTER TABLE time_timer ADD COLUMN planned_end_at TEXT")
            await self._db.commit()

    async def _migrate_code_budgets(self) -> None:
        """Add the hour cap on vaults created before a time code could have one."""
        async with self._db.execute("PRAGMA table_info(time_codes)") as cur:
            columns = {row["name"] for row in await cur.fetchall()}
        if not columns or "budget_minutes" in columns:
            return
        await self._db.execute("ALTER TABLE time_codes ADD COLUMN budget_minutes INTEGER")
        await self._db.execute(
            "ALTER TABLE time_codes ADD COLUMN budget_period TEXT NOT NULL DEFAULT ''",
        )
        await self._db.commit()

    async def _migrate_holiday_minutes(self) -> None:
        """A holiday can name part of a day. Older tables stored the date and the name only."""
        async with self._db.execute("PRAGMA table_info(time_holidays)") as cur:
            columns = {row["name"] for row in await cur.fetchall()}
        if not columns or "minutes" in columns:
            return
        await self._db.execute("ALTER TABLE time_holidays ADD COLUMN minutes INTEGER")
        await self._db.commit()

    async def _migrate_calendar_key(self) -> None:
        """An accepted meeting remembers its occurrence so it is not offered again."""
        async with self._db.execute("PRAGMA table_info(time_entries)") as cur:
            columns = {row["name"] for row in await cur.fetchall()}
        if columns and "calendar_key" not in columns:
            await self._db.execute(
                "ALTER TABLE time_entries ADD COLUMN calendar_key TEXT NOT NULL DEFAULT ''",
            )
        await self._db.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_time_entries_calendar_key "
            "ON time_entries(calendar_key) WHERE calendar_key != ''",
        )
        await self._db.commit()

    def _resolve_plan(self, started: datetime, clock: str | None, duration: str | None) -> datetime | None:
        policy = self._config()["policy"]
        return resolve_planned_end(
            started,
            clock=clock,
            duration=duration,
            zone=get_tz(),
            increment=policy["minute_increment"],
            max_minutes=policy["max_minutes_per_entry"],
        )

    # ── reads ──

    async def _codes(self) -> list[dict]:
        async with self._db.execute(
            "SELECT * FROM time_codes ORDER BY sort_order, slug"
        ) as cur:
            rows = await cur.fetchall()
        return [self._code_out(row) for row in rows]

    async def _rates(self) -> list[dict]:
        async with self._db.execute(
            "SELECT * FROM time_rates ORDER BY scope, project_slug, task_slug"
        ) as cur:
            rows = await cur.fetchall()
        return [self._rate_out(row) for row in rows]

    async def _setting_map(self) -> dict[str, str]:
        async with self._db.execute("SELECT key, value FROM time_settings") as cur:
            rows = await cur.fetchall()
        return {row["key"]: row["value"] for row in rows}

    async def settings(self) -> dict:
        policy = self._config()["policy"]
        stored = await self._setting_map()
        rates = await self._rates()
        default = next((row for row in rates if row["scope"] == "default"), None)
        minutes_per_day, hours_per_day = _day_length(stored.get("hours_per_day"), policy)
        return {
            "currency": stored.get("currency") or policy["default_currency"],
            "week_starts_on": stored.get("week_starts_on") or policy["week_starts_on"],
            "default_bill_rate": (default or {}).get("bill_rate") or "",
            "default_cost_rate": (default or {}).get("cost_rate") or "",
            "hours_per_day": hours_per_day,
            "minutes_per_day": minutes_per_day,
            "working_weekdays": _stored_weekdays(stored.get("working_weekdays"), policy),
            "holiday_calendar": stored.get("holiday_calendar") or "",
        }

    async def catalog(self) -> dict:
        bundle = self._config()
        policy = bundle["policy"]
        return {
            "codes": await self._codes(),
            "settings": await self.settings(),
            "rates": await self._rates(),
            "timer": await self.get_timer(),
            "policy": {
                "minute_increment": policy["minute_increment"],
                "max_minutes_per_entry": policy["max_minutes_per_entry"],
                "warn_day_minutes": policy["warn_day_minutes"],
                "kinds": policy["kinds"],
                "amount_decimals": policy["amount_decimals"],
                "rate_cascade": policy["rate_cascade"],
                "closed_project_statuses": policy["closed_project_statuses"],
                "week_starts_on": policy["week_starts_on"],
                "default_currency": policy["default_currency"],
                "budget_periods": policy["budget_periods"],
                "budget_count_kinds": policy["budget_count_kinds"],
                "code_budget_periods": policy["code_budget_periods"],
                "hours_per_day": policy["hours_per_day"],
                "working_weekdays": policy["working_weekdays"],
                "year_cover_kinds": policy["year_cover_kinds"],
                "weekdays": list(WEEKDAYS),
                "calendars": [
                    {"id": calendar["id"], "name": calendar["name"], "names": calendar["names"]}
                    for calendar in bundle["calendars"]
                ],
            },
        }

    async def get_timer(self) -> dict | None:
        async with self._db.execute("SELECT * FROM time_timer WHERE id = 1") as cur:
            row = await cur.fetchone()
        if row is None:
            return None
        started = _parse_stamp(row["started_at"])
        elapsed = max(0, int((self._now() - started).total_seconds())) if started else 0
        labels = await self._timer_labels(
            row["project_slug"], row["subproject_slug"], row["task_slug"], row["time_code"],
        )
        return {
            "started_at": row["started_at"],
            "planned_end_at": row["planned_end_at"] or None,
            "project_slug": row["project_slug"],
            "subproject_slug": row["subproject_slug"],
            "task_slug": row["task_slug"],
            "time_code": row["time_code"],
            "note": row["note"],
            "elapsed_seconds": elapsed,
            **labels,
        }

    async def _timer_labels(
        self, project_slug: str, subproject_slug: str, task_slug: str, time_code: str,
    ) -> dict:
        """Names for the running timer. A missing project still leaves the slug."""
        project_title = project_slug
        subproject_title = subproject_slug
        task_title = task_slug
        time_code_name = time_code
        if self._projects is not None and (project_slug or subproject_slug):
            try:
                rows = await self._project_rows()
            except TimeError:
                rows = []
            by_slug = {str(row.get("slug") or ""): row for row in rows}
            if project_slug in by_slug:
                project_title = str(by_slug[project_slug].get("title") or project_slug)
            if subproject_slug in by_slug:
                subproject_title = str(by_slug[subproject_slug].get("title") or subproject_slug)
        if task_slug and self._tasks is not None:
            try:
                tasks = await asyncio.to_thread(self._tasks.list_tasks)
            except Exception:
                log.warning("timer task title lookup failed", exc_info=True)
                tasks = []
            for task in tasks or []:
                if str(task.get("slug") or "") == task_slug:
                    task_title = str(task.get("title") or task_slug)
                    break
        try:
            code = await self._require_code(time_code, active_only=False)
            time_code_name = code["name"]
        except TimeError:
            pass
        return {
            "project_title": project_title,
            "subproject_title": subproject_title,
            "task_title": task_title,
            "time_code_name": time_code_name,
        }

    async def week(self, anchor: str | None = None) -> dict:
        policy = self._config()["policy"]
        settings = await self.settings()
        day = parse_date(anchor) if anchor else parse_date(self._today())
        start, end = week_bounds(day, settings["week_starts_on"])
        entries = await self._entries_between(start.isoformat(), end.isoformat())
        days = week_days(start)
        locked_dates = [item for item in days if await self._date_locked(item)]
        holiday_names: dict[str, str] = {}
        for holiday_year in {start.year, end.year}:
            for item in (await self._merged_holidays(holiday_year))["items"]:
                holiday_names[item["date"]] = item["name"]
        kind_of = {code["slug"]: code["kind"] for code in await self._codes()}
        coverage = _week_coverage(
            days,
            entries,
            settings["working_weekdays"],
            int(settings["minutes_per_day"]),
            holiday_names,
            set(policy["year_cover_kinds"]),
            kind_of,
            day_targets=await self._day_targets(),
        )
        async with self._db.execute(
            "SELECT status FROM time_weeks WHERE week_start = ?", (start.isoformat(),)
        ) as cur:
            week_row = await cur.fetchone()
        submitted = week_row is not None and week_row["status"] == "submitted"
        return {
            "week_start": start.isoformat(),
            "week_end": end.isoformat(),
            "days": days,
            "week_starts_on": settings["week_starts_on"],
            "locked": submitted,
            "locked_dates": locked_dates,
            "entries": entries,
            "rows": await self._include_week_lines(start.isoformat(), _grid_rows(entries, policy)),
            "totals": _totals(entries, policy),
            "rollup": _rollup(entries, policy),
            "timer": await self.get_timer(),
            "coverage": coverage,
        }

    async def _include_week_lines(self, week_start: str, rows: list[dict]) -> list[dict]:
        """A project chosen for the week stays on it before any hours are logged."""
        async with self._db.execute(
            """SELECT project_slug, subproject_slug, task_slug, time_code
               FROM time_week_lines WHERE week_start = ?""",
            (week_start,),
        ) as cur:
            lines = await cur.fetchall()
        if not lines:
            return rows
        present = {
            (row["project_slug"], row["subproject_slug"], row["task_slug"], row["time_code"])
            for row in rows
        }
        projects = {row["slug"]: row for row in await self._project_rows()}
        for line in lines:
            key = (line["project_slug"], line["subproject_slug"], line["task_slug"], line["time_code"])
            if key in present:
                continue
            rows.append(await self._blank_row(line, projects))
            present.add(key)
        rows.sort(key=lambda row: (
            row["project_title"].casefold(), row["subproject_title"].casefold(),
            row["task_title"].casefold(), row["time_code"],
        ))
        return rows

    async def _blank_row(self, line, projects: dict) -> dict:
        try:
            code = await self._require_code(line["time_code"], active_only=False)
        except TimeError:
            code = {"name": line["time_code"], "billable": False}

        def title(slug: str) -> str:
            if not slug:
                return ""
            found = projects.get(slug)
            return str(found.get("title") or slug) if found else slug
        return {
            "project_slug": line["project_slug"],
            "project_title": title(line["project_slug"]),
            "subproject_slug": line["subproject_slug"],
            "subproject_title": title(line["subproject_slug"]),
            "task_slug": line["task_slug"],
            "task_title": "",
            "time_code": line["time_code"],
            "time_code_name": str(code.get("name") or line["time_code"]),
            "billable": bool(code.get("billable")),
            "cells": {},
            "minutes": 0,
        }

    async def _week_of(self, date: str) -> tuple[str, str]:
        settings = await self.settings()
        day = parse_date(date) if (date or "").strip() else parse_date(self._today())
        start, end = week_bounds(day, settings["week_starts_on"])
        return start.isoformat(), end.isoformat()

    async def pin_week_line(
        self, *, date: str = "", project_slug: str = "", subproject_slug: str = "",
        task_slug: str = "", time_code: str = "",
    ) -> dict:
        start, _end = await self._week_of(date)
        if await self._date_locked(start):
            raise TimeError(
                "time_week_locked",
                "This week is submitted. Reopen it to change its projects.",
            )
        code = await self._require_code(time_code, active_only=True)
        assignment = await self._assignment(project_slug, subproject_slug, task_slug, code)
        cursor = await self._db.execute(
            """INSERT INTO time_week_lines (
                   week_start, project_slug, subproject_slug, task_slug, time_code
               ) VALUES (?, ?, ?, ?, ?)
               ON CONFLICT DO NOTHING
               RETURNING week_start""",
            (
                start, assignment["project_slug"], assignment["subproject_slug"],
                assignment["task_slug"], code["slug"],
            ),
        )
        inserted = await cursor.fetchone()
        await self._db.commit()
        if inserted is not None:
            where = assignment["subproject_title"] or assignment["project_title"] or code["slug"]
            self._emit(
                "time_week_line_added",
                f"Added {where} to the week of {start}",
                {
                    "week_start": start,
                    "project": assignment["project_slug"],
                    "subproject": assignment["subproject_slug"],
                    "task": assignment["task_slug"],
                    "time_code": code["slug"],
                },
                importance="low",
            )
        return await self.week(start)

    async def unpin_week_line(
        self, *, date: str = "", project_slug: str = "", subproject_slug: str = "",
        task_slug: str = "", time_code: str = "",
    ) -> dict:
        start, end = await self._week_of(date)
        if await self._date_locked(start):
            raise TimeError(
                "time_week_locked",
                "This week is submitted. Reopen it to change its projects.",
            )
        code = await self._require_code(time_code, active_only=False)
        try:
            assignment = await self._assignment(
                project_slug, subproject_slug, task_slug, code, allow_closed=True,
            )
        except TimeError as exc:
            if exc.code not in {"time_project_unknown", "time_subproject_unknown"}:
                raise
            assignment = {
                "project_slug": (project_slug or "").strip(),
                "project_title": (project_slug or "").strip(),
                "subproject_slug": (subproject_slug or "").strip(),
                "subproject_title": (subproject_slug or "").strip(),
                "task_slug": (task_slug or "").strip(),
                "task_title": "",
            }
        async with self._db.execute(
            """SELECT 1 FROM time_entries
               WHERE work_date >= ? AND work_date <= ?
                 AND project_slug = ? AND subproject_slug = ? AND task_slug = ? AND time_code = ?
               LIMIT 1""",
            (
                start, end, assignment["project_slug"], assignment["subproject_slug"],
                assignment["task_slug"], code["slug"],
            ),
        ) as cur:
            has_hours = await cur.fetchone()
        if has_hours is not None:
            raise TimeError(
                "time_row_has_hours",
                "This row has hours. Delete those hours to take the project off the week.",
            )
        cursor = await self._db.execute(
            """DELETE FROM time_week_lines
               WHERE week_start = ? AND project_slug = ? AND subproject_slug = ?
                 AND task_slug = ? AND time_code = ?
               RETURNING week_start""",
            (
                start, assignment["project_slug"], assignment["subproject_slug"],
                assignment["task_slug"], code["slug"],
            ),
        )
        deleted = await cursor.fetchone()
        await self._db.commit()
        if deleted is not None:
            where = assignment["subproject_title"] or assignment["project_title"] or code["slug"]
            self._emit(
                "time_week_line_removed",
                f"Removed {where} from the week of {start}",
                {
                    "week_start": start,
                    "project": assignment["project_slug"],
                    "subproject": assignment["subproject_slug"],
                    "task": assignment["task_slug"],
                    "time_code": code["slug"],
                },
                importance="low",
            )
        return await self.week(start)

    async def report(self, start: str, end: str, group_by: str = "project") -> dict:
        policy = self._config()["policy"]
        if group_by not in ("project", "subproject", "task", "code", "day"):
            raise TimeError(
                "time_group_invalid",
                "group_by must be project, subproject, task, code, or day.",
            )
        start_day = parse_date(start)
        end_day = parse_date(end)
        if end_day < start_day:
            raise TimeError("time_date_invalid", "The end date is before the start date.")
        span = (end_day - start_day).days + 1
        if span > policy["max_report_days"]:
            raise TimeError(
                "time_range_too_long",
                f"A report can cover at most {policy['max_report_days']} days.",
            )
        entries = await self._entries_between(start, end)
        return {
            "start": start,
            "end": end,
            "group_by": group_by,
            "rows": _report_rows(entries, group_by, policy),
            "totals": _totals(entries, policy),
            "rollup": _rollup(entries, policy),
            "budgets": await self.list_budgets(start, end),
        }

    async def day_cards(
        self, *, date: str = "", period: str = "week", start: str = "", end: str = "",
    ) -> dict:
        """One card per day: each project's start, stop, and saved hours.

        A running timer is a span on today when today is in the window. Its
        minutes are a snapshot and are not added to the project, day, or
        period totals — stopping the timer is what files them.
        """
        policy = self._config()["policy"]
        start_day, end_day, name = await self._day_card_window(
            date=date, period=period, start=start, end=end,
            max_days=int(policy["max_report_days"]),
        )
        entries = await self._entries_between(start_day.isoformat(), end_day.isoformat())
        by_day: dict[str, list[dict]] = {}
        for entry in entries:
            by_day.setdefault(entry["work_date"], []).append(entry)
        timer = await self.get_timer()
        today = self._today()
        timer_in_window = (
            timer is not None and start_day.isoformat() <= today <= end_day.isoformat()
        )
        span_days = (end_day - start_day).days + 1
        include_empty = span_days <= 7
        days: list[dict] = []
        cursor = start_day
        while cursor <= end_day:
            iso = cursor.isoformat()
            day_entries = by_day.get(iso, [])
            open_here = timer if timer_in_window and iso == today else None
            if day_entries or open_here is not None or include_empty:
                days.append(self._one_day_card(iso, day_entries, open_here, policy))
            cursor += timedelta(days=1)
        return {
            "start": start_day.isoformat(),
            "end": end_day.isoformat(),
            "period": name,
            "span_days": span_days,
            "shown_days": len(days),
            "days": days,
            "totals": _totals(entries, policy),
        }

    async def _day_card_window(
        self, *, date: str, period: str, start: str, end: str, max_days: int,
    ) -> tuple[date, date, str]:
        name = (period or "week").strip().lower()
        if name not in {"day", "week", "month", "custom"}:
            raise TimeError(
                "time_period_invalid",
                "Period must be day, week, month, or custom.",
            )
        if name == "custom":
            start_day = parse_date(start)
            end_day = parse_date(end)
        else:
            anchor = parse_date(date) if str(date or "").strip() else parse_date(self._today())
            if name == "day":
                start_day = end_day = anchor
            elif name == "week":
                settings = await self.settings()
                start_day, end_day = week_bounds(anchor, settings["week_starts_on"])
            else:
                start_day = anchor.replace(day=1)
                if anchor.month == 12:
                    end_day = anchor.replace(day=31)
                else:
                    end_day = anchor.replace(month=anchor.month + 1, day=1) - timedelta(days=1)
        if end_day < start_day:
            raise TimeError("time_date_invalid", "The end date is before the start date.")
        span = (end_day - start_day).days + 1
        if span > max_days:
            raise TimeError(
                "time_range_too_long",
                f"A report can cover at most {max_days} days.",
            )
        return start_day, end_day, name

    def _one_day_card(
        self, iso: str, entries: list[dict], timer: dict | None, policy: dict,
    ) -> dict:
        grouped: dict[tuple[str, str, str], dict] = {}
        for entry in entries:
            key = (entry["project_slug"], entry["subproject_slug"], entry["task_slug"])
            bucket = grouped.get(key)
            if bucket is None:
                bucket = {
                    "project_slug": entry["project_slug"],
                    "project_title": entry["project_title"],
                    "subproject_slug": entry["subproject_slug"],
                    "subproject_title": entry["subproject_title"],
                    "task_slug": entry["task_slug"],
                    "task_title": entry["task_title"],
                    "spans": [],
                }
                grouped[key] = bucket
            bucket["spans"].append({
                "id": entry["id"],
                "time_code": entry["time_code"],
                "time_code_name": entry["time_code_name"],
                "minutes": entry["minutes"],
                "hours": entry["hours"],
                "started_at": entry["started_at"],
                "ended_at": entry["ended_at"],
                "open": False,
                "note": entry["note"],
                "bill_amount": entry["bill_amount"],
                "currency": entry["currency"],
                "billable": entry["billable"],
                "status": entry["status"],
                "entry": entry,
            })
        if timer is not None:
            key = (
                str(timer.get("project_slug") or ""),
                str(timer.get("subproject_slug") or ""),
                str(timer.get("task_slug") or ""),
            )
            bucket = grouped.get(key)
            if bucket is None:
                bucket = {
                    "project_slug": key[0],
                    "project_title": timer.get("project_title") or key[0],
                    "subproject_slug": key[1],
                    "subproject_title": timer.get("subproject_title") or key[1],
                    "task_slug": key[2],
                    "task_title": timer.get("task_title") or key[2],
                    "spans": [],
                }
                grouped[key] = bucket
            bucket["spans"].append(self._open_span(timer, policy))
        projects = []
        for bucket in grouped.values():
            saved = sum(span["minutes"] for span in bucket["spans"] if not span["open"])
            bucket["spans"].sort(key=lambda span: (
                1 if span["open"] else 0,
                span["started_at"] or "9999",
                span["id"] or 0,
            ))
            projects.append({**bucket, "minutes": saved, "hours": format_hours(saved)})
        projects.sort(key=lambda project: (
            str(project["project_title"]).casefold(),
            str(project["subproject_title"]).casefold(),
            str(project["task_title"]).casefold(),
            project["project_slug"],
        ))
        minutes = sum(project["minutes"] for project in projects)
        return {
            "date": iso,
            "minutes": minutes,
            "hours": format_hours(minutes),
            "projects": projects,
        }

    def _open_span(self, timer: dict, policy: dict) -> dict:
        started = _parse_stamp(timer.get("started_at"))
        minutes = 0
        if started is not None:
            try:
                minutes = elapsed_minutes(
                    started, self._now(),
                    increment=int(policy["minute_increment"]),
                    max_minutes=int(policy["max_minutes_per_entry"]),
                )
            except TimeError:
                minutes = 0
        return {
            "id": None,
            "time_code": timer.get("time_code") or "",
            "time_code_name": timer.get("time_code_name") or timer.get("time_code") or "",
            "minutes": minutes,
            "hours": format_hours(minutes),
            "started_at": timer.get("started_at"),
            "ended_at": None,
            "open": True,
            "note": timer.get("note") or "",
            "bill_amount": "",
            "currency": "",
            "billable": False,
            "status": "",
            "entry": None,
        }

    async def list_entries(
        self, start: str | None = None, end: str | None = None,
        limit: int = 50, offset: int = 0,
    ) -> dict:
        policy = self._config()["policy"]
        limit = max(1, min(int(limit), policy["page_max"]))
        offset = max(0, int(offset))
        where = []
        args: list[str] = []
        if start:
            where.append("work_date >= ?")
            args.append(parse_date(start).isoformat())
        if end:
            where.append("work_date <= ?")
            args.append(parse_date(end).isoformat())
        clause = (" WHERE " + " AND ".join(where)) if where else ""
        async with self._db.execute(
            f"SELECT COUNT(*) AS n FROM time_entries{clause}", args
        ) as cur:
            total = int((await cur.fetchone())["n"])
        async with self._db.execute(
            f"SELECT * FROM time_entries{clause} ORDER BY work_date DESC, id DESC "
            "LIMIT ? OFFSET ?",
            [*args, limit, offset],
        ) as cur:
            rows = await cur.fetchall()
        items = [self._entry_out(row) for row in rows]
        return {"items": items, "total": total, "has_more": offset + len(items) < total}

    async def export_csv(self, start: str, end: str) -> str:
        listed = await self.list_entries(start, end, limit=self._config()["policy"]["page_max"], offset=0)
        # A year of one person's time fits in one page; if it doesn't, walk it.
        items = list(listed["items"])
        offset = len(items)
        page_max = self._config()["policy"]["page_max"]
        while listed["has_more"]:
            listed = await self.list_entries(start, end, limit=page_max, offset=offset)
            items.extend(listed["items"])
            offset += len(listed["items"])
            if not listed["items"]:
                break
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow([
            "date", "project", "subproject", "task", "time_code", "hours", "minutes",
            "billable", "bill_rate", "multiplier", "bill_amount", "cost_rate",
            "cost_amount", "currency", "note", "status",
        ])
        for entry in items:
            writer.writerow([
                entry["work_date"],
                formula_safe(entry["project_title"] or entry["project_slug"]),
                formula_safe(entry["subproject_title"] or entry["subproject_slug"]),
                formula_safe(entry["task_title"] or entry["task_slug"]),
                entry["time_code"],
                entry["hours"],
                entry["minutes"],
                "yes" if entry["billable"] else "no",
                entry["bill_rate"],
                entry["multiplier"],
                entry["bill_amount"],
                entry["cost_rate"],
                entry["cost_amount"],
                entry["currency"],
                formula_safe(entry["note"]),
                entry["status"],
            ])
        return buffer.getvalue()

    async def preview(self, **kwargs) -> dict:
        composed = await self._compose(**kwargs)
        locked = await self._date_locked(composed["work_date"])
        return {"entry": _public_entry(composed), "warnings": composed["warnings"], "locked": locked}

    # ── writes ──

    async def log_entry(self, **kwargs) -> dict:
        source = kwargs.pop("source", "manual")
        started_at = kwargs.pop("started_at", None)
        ended_at = kwargs.pop("ended_at", None)
        calendar_key = str(kwargs.pop("calendar_key", "") or "").strip()
        if len(calendar_key) > 500:
            raise TimeError("time_draft_key", "That calendar item cannot be stored.")
        composed = await self._compose(**kwargs)
        if await self._date_locked(composed["work_date"]):
            raise TimeError(
                "time_week_locked",
                f"{composed['work_date']} is in a submitted week. Reopen that week to add time.",
            )
        now = self._stamp()
        try:
            cur = await self._db.execute(
                """INSERT INTO time_entries (
                       work_date, project_slug, project_title, subproject_slug, subproject_title,
                       task_slug, task_title, time_code, time_code_name, minutes, multiplier,
                       billable, bill_rate, cost_rate, currency, bill_amount, cost_amount,
                       bill_rate_override, cost_rate_override, note, status, source, calendar_key,
                       started_at, ended_at, created_at, updated_at
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'draft', ?, ?, ?, ?, ?, ?)""",
                (
                    composed["work_date"], composed["project_slug"], composed["project_title"],
                    composed["subproject_slug"], composed["subproject_title"],
                    composed["task_slug"], composed["task_title"],
                    composed["time_code"], composed["time_code_name"], composed["minutes"],
                    composed["multiplier"], int(composed["billable"]),
                    composed["bill_rate"], composed["cost_rate"], composed["currency"],
                    composed["bill_amount"], composed["cost_amount"],
                    composed["bill_rate_override"], composed["cost_rate_override"],
                    composed["note"], source, calendar_key, started_at, ended_at, now, now,
                ),
            )
            await self._db.commit()
        except sqlite3.IntegrityError as exc:
            await self._db.rollback()
            if calendar_key:
                raise TimeError(
                    "time_draft_accepted",
                    "That calendar item is already logged.",
                ) from exc
            raise
        entry = await self._entry_by_id(int(cur.lastrowid))
        self._emit(
            "time_logged",
            f"Logged {entry['hours']}h {entry['time_code']} on {entry['work_date']}",
            {"id": entry["id"], "work_date": entry["work_date"], "minutes": entry["minutes"],
             "project": entry["project_slug"], "time_code": entry["time_code"]},
        )
        return {"entry": entry, "warnings": composed["warnings"]}

    async def update_entry(self, entry_id: int, **kwargs) -> dict:
        current = await self._require_entry(entry_id)
        if current["status"] == "submitted" or await self._date_locked(current["work_date"]):
            raise TimeError(
                "time_week_locked",
                "That entry is in a submitted week. Reopen the week to edit it.",
            )
        composed = await self._compose(**kwargs, exclude_id=entry_id)
        if await self._date_locked(composed["work_date"]):
            raise TimeError(
                "time_week_locked",
                f"{composed['work_date']} is in a submitted week.",
            )
        await self._db.execute(
            """UPDATE time_entries SET
                   work_date=?, project_slug=?, project_title=?, subproject_slug=?,
                   subproject_title=?, task_slug=?, task_title=?, time_code=?,
                   time_code_name=?, minutes=?, multiplier=?, billable=?, bill_rate=?,
                   cost_rate=?, currency=?, bill_amount=?, cost_amount=?,
                   bill_rate_override=?, cost_rate_override=?, note=?, updated_at=?
               WHERE id=?""",
            (
                composed["work_date"], composed["project_slug"], composed["project_title"],
                composed["subproject_slug"], composed["subproject_title"],
                composed["task_slug"], composed["task_title"],
                composed["time_code"], composed["time_code_name"], composed["minutes"],
                composed["multiplier"], int(composed["billable"]),
                composed["bill_rate"], composed["cost_rate"], composed["currency"],
                composed["bill_amount"], composed["cost_amount"],
                composed["bill_rate_override"], composed["cost_rate_override"],
                composed["note"], self._stamp(), entry_id,
            ),
        )
        await self._db.commit()
        entry = await self._entry_by_id(entry_id)
        self._emit(
            "time_updated",
            f"Updated time entry {entry_id} ({entry['hours']}h on {entry['work_date']})",
            {"id": entry_id, "minutes": entry["minutes"]},
            importance="low",
        )
        return {"entry": entry, "warnings": composed["warnings"]}

    async def delete_entry(self, entry_id: int) -> dict:
        current = await self._require_entry(entry_id)
        if current["status"] == "submitted" or await self._date_locked(current["work_date"]):
            raise TimeError(
                "time_week_locked",
                "That entry is in a submitted week. Reopen the week to delete it.",
            )
        await self._db.execute("DELETE FROM time_entries WHERE id = ?", (entry_id,))
        await self._db.commit()
        self._emit(
            "time_deleted",
            f"Deleted time entry {entry_id} ({current['hours']}h on {current['work_date']})",
            {"id": entry_id, "work_date": current["work_date"], "minutes": current["minutes"]},
        )
        return {"ok": True, "id": entry_id}

    async def start_timer(
        self, *, time_code: str, project_slug: str = "", subproject_slug: str = "",
        task_slug: str = "", note: str = "", planned_clock: str = "",
        planned_duration: str = "", started_clock: str = "",
    ) -> dict:
        if await self.get_timer() is not None:
            raise TimeError(
                "time_timer_active",
                "A timer is already running. Stop it before starting another.",
            )
        # Resolve now so a bad project fails before the clock starts. The
        # duration is checked again at stop, against the week lock of that day.
        await self._compose(
            work_date=self._today(), minutes=1, project_slug=project_slug,
            subproject_slug=subproject_slug, task_slug=task_slug, time_code=time_code,
            note=note, billable=None, bill_rate=None, cost_rate=None,
        )
        code = await self._require_code(time_code, active_only=True)
        assignment = await self._assignment(project_slug, subproject_slug, task_slug, code)
        started = resolve_started_at(
            self._now(),
            clock=started_clock,
            zone=get_tz(),
            max_minutes=self._config()["policy"]["max_minutes_per_entry"],
        )
        planned = self._resolve_plan(started, planned_clock, planned_duration)
        await self._db.execute(
            """INSERT INTO time_timer (
                   id, started_at, project_slug, subproject_slug, task_slug,
                   time_code, note, planned_end_at
               ) VALUES (1, ?, ?, ?, ?, ?, ?, ?)""",
            (
                started.isoformat(), assignment["project_slug"], assignment["subproject_slug"],
                assignment["task_slug"], code["slug"], (note or "").strip(),
                planned.isoformat() if planned else None,
            ),
        )
        await self._db.commit()
        where = assignment["subproject_title"] or assignment["project_title"] or code["slug"]
        self._emit(
            "time_timer_started",
            f"Started a timer on {where}",
            {
                "time_code": code["slug"],
                "project": assignment["project_slug"],
                "subproject": assignment["subproject_slug"],
                "started_at": started.isoformat(),
                "planned_end_at": planned.isoformat() if planned else "",
            },
            importance="low",
        )
        timer = await self.get_timer()
        return {"timer": timer}

    async def set_timer_plan(
        self, *, planned_clock: str = "", planned_duration: str = "", clear: bool = False,
        started_clock: str = "",
    ) -> dict:
        timer = await self.get_timer()
        if timer is None:
            raise TimeError("time_timer_absent", "No timer is running.")
        start_text = (started_clock or "").strip()
        clock_text = (planned_clock or "").strip()
        duration_text = (planned_duration or "").strip()
        if not start_text and not clock_text and not duration_text and not clear:
            raise TimeError("time_plan_empty", "Enter a clock time or a length.")
        started = _parse_stamp(timer["started_at"])
        if started is None:
            raise TimeError("time_timer_clock", "The running timer has no start time.")
        new_started = started
        if start_text:
            new_started = resolve_started_at(
                self._now(),
                clock=start_text,
                zone=get_tz(),
                max_minutes=self._config()["policy"]["max_minutes_per_entry"],
            )
        if clear:
            planned_iso = None
        elif clock_text or duration_text:
            planned = self._resolve_plan(new_started, planned_clock, planned_duration)
            if planned is None:
                raise TimeError("time_plan_empty", "Enter a clock time or a length.")
            planned_iso = planned.isoformat()
        else:
            planned_iso = timer["planned_end_at"] or None
            planned_at = _parse_stamp(planned_iso) if planned_iso else None
            if planned_at is not None and new_started >= planned_at:
                raise TimeError(
                    "time_start_after_plan",
                    "The start time is not before the planned end.",
                )
        await self._db.execute(
            "UPDATE time_timer SET started_at = ?, planned_end_at = ? WHERE id = 1",
            (new_started.isoformat(), planned_iso),
        )
        await self._db.commit()
        bits: list[str] = []
        if start_text:
            bits.append(f"Start {new_started.isoformat()}")
        if clear:
            bits.append("Cleared the planned end.")
        elif clock_text or duration_text:
            bits.append(f"Planned end {planned_iso}")
        self._emit(
            "time_timer_planned",
            " ".join(bits),
            {
                "project": timer["project_slug"],
                "subproject": timer["subproject_slug"],
                "started_at": new_started.isoformat(),
                "planned_end_at": planned_iso or "",
            },
            importance="low",
        )
        return {"timer": await self.get_timer()}

    async def stop_timer(self) -> dict:
        timer = await self.get_timer()
        if timer is None:
            raise TimeError("time_timer_absent", "No timer is running.")
        started = _parse_stamp(timer["started_at"])
        if started is None:
            raise TimeError("time_timer_clock", "The running timer has no start time.")
        stopped = self._now()
        policy = self._config()["policy"]
        minutes = elapsed_minutes(
            started, stopped,
            increment=policy["minute_increment"],
            max_minutes=policy["max_minutes_per_entry"],
        )
        result = await self.log_entry(
            work_date=self._today(),
            minutes=minutes,
            project_slug=timer["project_slug"],
            subproject_slug=timer["subproject_slug"],
            task_slug=timer["task_slug"],
            time_code=timer["time_code"],
            note=timer["note"],
            source="timer",
            started_at=timer["started_at"],
            ended_at=stopped.isoformat(),
        )
        await self._db.execute("DELETE FROM time_timer WHERE id = 1")
        await self._db.commit()
        result["timer"] = None
        return result

    async def save_settings(
        self, *, currency: str | None = None, week_starts_on: str | None = None,
        default_bill_rate: str | None = None, default_cost_rate: str | None = None,
        hours_per_day: str | None = None, working_weekdays: list[str] | None = None,
        holiday_calendar: str | None = None,
    ) -> dict:
        policy = self._config()["policy"]
        current = await self.settings()
        if hours_per_day is not None:
            minutes = _day_minutes(hours_per_day, policy)
            await self._put_setting("hours_per_day", format_hours(minutes))
        if working_weekdays is not None:
            days = normalize_weekdays(working_weekdays)
            await self._put_setting("working_weekdays", ",".join(days))
        if holiday_calendar is not None:
            chosen = holiday_calendar.strip()
            if chosen and self._calendar_by_id(chosen) is None:
                raise TimeError("time_calendar_invalid", f"No holiday calendar {chosen!r}.")
            await self._put_setting("holiday_calendar", chosen)
        if currency is not None:
            code = currency.strip().upper()
            if not valid_currency(code):
                raise TimeError("time_currency_invalid", "Currency must be a 3-letter code such as SEK or USD.")
            await self._db.execute(
                "INSERT INTO time_settings (key, value) VALUES ('currency', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (code,),
            )
            current["currency"] = code
        if week_starts_on is not None:
            if week_starts_on not in ("monday", "sunday"):
                raise TimeError("time_week_start_invalid", "Week start must be monday or sunday.")
            await self._db.execute(
                "INSERT INTO time_settings (key, value) VALUES ('week_starts_on', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (week_starts_on,),
            )
        bill = current["default_bill_rate"] if default_bill_rate is None else default_bill_rate
        cost = current["default_cost_rate"] if default_cost_rate is None else default_cost_rate
        if default_bill_rate is not None or default_cost_rate is not None or currency is not None:
            await self._upsert_rate(
                scope="default", project_slug="", task_slug="",
                bill_rate=bill, cost_rate=cost, currency=current["currency"], policy=policy,
            )
        await self._db.commit()
        saved = await self.settings()
        self._emit(
            "time_settings_saved",
            f"Time setup saved ({saved['currency']}, week starts {saved['week_starts_on']})",
            saved,
            importance="low",
        )
        return saved

    async def create_code(self, **kwargs) -> dict:
        slug = (kwargs.pop("slug", None) or "").strip() or slugify_code(kwargs.get("name") or "")
        if not valid_slug(slug):
            raise TimeError("time_code_slug_invalid", "A time code needs a name that can become a slug.")
        existing = await self._code_row(slug)
        if existing is not None:
            raise TimeError("time_code_exists", f"Time code {slug} already exists.")
        return await self._write_code(slug, seeded=False, clear_names=True, **kwargs)

    async def update_code(self, slug: str, **kwargs) -> dict:
        if await self._code_row(slug) is None:
            raise TimeError("time_code_not_found", f"No time code {slug!r}.")
        clear_names = bool(kwargs.pop("name_is_custom", False))
        return await self._write_code(slug, seeded=None, clear_names=clear_names, **kwargs)

    async def delete_code(self, slug: str) -> dict:
        if await self._code_row(slug) is None:
            raise TimeError("time_code_not_found", f"No time code {slug!r}.")
        async with self._db.execute(
            "SELECT COUNT(*) AS n FROM time_entries WHERE time_code = ?", (slug,)
        ) as cur:
            used = int((await cur.fetchone())["n"])
        if used:
            raise TimeError(
                "time_code_in_use",
                f"{slug} is on {used} entr{'y' if used == 1 else 'ies'}. Deactivate it instead of deleting it.",
            )
        await self._db.execute("DELETE FROM time_codes WHERE slug = ?", (slug,))
        await self._db.commit()
        self._emit("time_code_deleted", f"Deleted time code {slug}", {"slug": slug})
        return {"ok": True, "slug": slug}

    async def save_rate(
        self, *, scope: str, project_slug: str = "", task_slug: str = "",
        bill_rate: str = "", cost_rate: str = "", currency: str = "",
    ) -> dict:
        policy = self._config()["policy"]
        project_slug, task_slug = await self._rate_target(scope, project_slug, task_slug)
        if currency.strip():
            currency = currency.strip().upper()
            if not valid_currency(currency):
                raise TimeError("time_currency_invalid", "Currency must be a 3-letter code.")
        else:
            currency = ""
        await self._upsert_rate(
            scope=scope, project_slug=project_slug, task_slug=task_slug,
            bill_rate=bill_rate, cost_rate=cost_rate, currency=currency, policy=policy,
        )
        await self._db.commit()
        self._emit(
            "time_rate_saved",
            f"Saved a {scope} hourly rate",
            {"scope": scope, "project": project_slug, "task": task_slug},
            importance="low",
        )
        rates = await self._rates()
        row = next(
            item for item in rates
            if item["scope"] == scope and item["project_slug"] == project_slug
            and item["task_slug"] == task_slug
        )
        return row

    async def delete_rate(self, rate_id: int) -> dict:
        async with self._db.execute("SELECT * FROM time_rates WHERE id = ?", (rate_id,)) as cur:
            row = await cur.fetchone()
        if row is None:
            raise TimeError("time_rate_not_found", f"No rate {rate_id}.")
        if row["scope"] == "default":
            raise TimeError(
                "time_rate_default",
                "The default rate stays. Clear the numbers in setup to unset it.",
            )
        await self._db.execute("DELETE FROM time_rates WHERE id = ?", (rate_id,))
        await self._db.commit()
        self._emit(
            "time_rate_deleted", f"Removed hourly rate {rate_id}", {"id": rate_id}, importance="low",
        )
        return {"ok": True, "id": rate_id}

    async def submit_week(self, anchor: str | None = None) -> dict:
        settings = await self.settings()
        day = parse_date(anchor) if anchor else parse_date(self._today())
        start, end = week_bounds(day, settings["week_starts_on"])
        now = self._stamp()
        await self._db.execute(
            """INSERT INTO time_weeks (week_start, status, submitted_at) VALUES (?, 'submitted', ?)
               ON CONFLICT(week_start) DO UPDATE SET status = 'submitted', submitted_at = excluded.submitted_at""",
            (start.isoformat(), now),
        )
        await self._db.execute(
            """UPDATE time_entries SET status = 'submitted', updated_at = ?
               WHERE work_date >= ? AND work_date <= ?""",
            (now, start.isoformat(), end.isoformat()),
        )
        await self._db.commit()
        self._emit(
            "time_week_submitted",
            f"Submitted the week of {start.isoformat()}",
            {"week_start": start.isoformat(), "week_end": end.isoformat()},
            importance="high",
        )
        return await self.week(start.isoformat())

    async def reopen_week(self, anchor: str | None = None) -> dict:
        settings = await self.settings()
        day = parse_date(anchor) if anchor else parse_date(self._today())
        start, _end = week_bounds(day, settings["week_starts_on"])
        async with self._db.execute(
            "SELECT week_start FROM time_weeks WHERE status = 'submitted'"
        ) as cur:
            rows = await cur.fetchall()
        # Reopen every submitted window that covers this day, so a week-start
        # change cannot leave the day locked under an older alignment.
        windows = []
        for row in rows:
            window_start = parse_date(row["week_start"])
            if window_start <= day <= window_start + timedelta(days=6):
                windows.append(window_start)
        if not windows:
            windows.append(start)
        now = self._stamp()
        for window_start in windows:
            window_end = window_start + timedelta(days=6)
            await self._db.execute(
                """INSERT INTO time_weeks (week_start, status, submitted_at) VALUES (?, 'open', NULL)
                   ON CONFLICT(week_start) DO UPDATE SET status = 'open', submitted_at = NULL""",
                (window_start.isoformat(),),
            )
            await self._db.execute(
                """UPDATE time_entries SET status = 'draft', updated_at = ?
                   WHERE work_date >= ? AND work_date <= ?""",
                (now, window_start.isoformat(), window_end.isoformat()),
            )
        await self._db.commit()
        self._emit(
            "time_week_reopened",
            f"Reopened the week covering {day.isoformat()}",
            {"date": day.isoformat()},
            importance="high",
        )
        return await self.week(day.isoformat())

    async def recalculate_drafts(self, start: str | None = None, end: str | None = None) -> dict:
        policy = self._config()["policy"]
        where = ["status = 'draft'"]
        args: list[str] = []
        if start:
            where.append("work_date >= ?")
            args.append(parse_date(start).isoformat())
        if end:
            where.append("work_date <= ?")
            args.append(parse_date(end).isoformat())
        async with self._db.execute(
            "SELECT * FROM time_entries WHERE " + " AND ".join(where), args
        ) as cur:
            rows = await cur.fetchall()
        updated = 0
        skipped = 0
        for row in rows:
            if await self._date_locked(row["work_date"]):
                skipped += 1
                continue
            code = await self._code_row(row["time_code"])
            if code is None:
                skipped += 1
                continue
            rates = await self._rates()
            settings = await self.settings()
            resolved = resolve_rates(
                rates=rates, project_slug=row["project_slug"], task_slug=row["task_slug"],
                subproject_slug=row["subproject_slug"],
                cascade=policy["rate_cascade"], settings_currency=settings["currency"],
                rate_decimals=policy["rate_decimals"], rounding=policy["rounding"],
            )
            bill = row["bill_rate_override"] or resolved["bill_rate"]
            cost = row["cost_rate_override"] or resolved["cost_rate"]
            amounts = price_entry(
                minutes=int(row["minutes"]), bill_rate=bill, cost_rate=cost,
                multiplier=code["multiplier"], billable=bool(row["billable"]),
                amount_decimals=policy["amount_decimals"], rounding=policy["rounding"],
            )
            await self._db.execute(
                """UPDATE time_entries SET multiplier=?, bill_rate=?, cost_rate=?,
                       currency=?, bill_amount=?, cost_amount=?, updated_at=? WHERE id=?""",
                (
                    code["multiplier"], bill, cost,
                    resolved["currency"], amounts["bill_amount"], amounts["cost_amount"],
                    self._stamp(), row["id"],
                ),
            )
            updated += 1
        await self._db.commit()
        self._emit(
            "time_recalculated",
            f"Recalculated {updated} draft time entr{'y' if updated == 1 else 'ies'}",
            {"updated": updated, "skipped": skipped},
            importance="low",
        )
        return {"updated": updated, "skipped": skipped}

    # ── composition ──

    async def _compose(
        self, *, work_date: str | None = None, minutes: int | None = None,
        hours: str | None = None, project_slug: str = "", subproject_slug: str = "",
        task_slug: str = "", time_code: str, note: str = "",
        billable: bool | None = None, bill_rate: str | None = None,
        cost_rate: str | None = None, exclude_id: int | None = None,
    ) -> dict:
        policy = self._config()["policy"]
        day = parse_date(work_date) if work_date else parse_date(self._today())
        if minutes is None:
            if hours is None:
                raise TimeError("time_hours_empty", "Enter a duration.")
            counted = parse_duration(
                str(hours), increment=policy["minute_increment"],
                max_minutes=policy["max_minutes_per_entry"],
            )
        else:
            try:
                counted = int(minutes)
            except (TypeError, ValueError) as exc:
                raise TimeError("time_hours_invalid", "Minutes must be a whole number.") from exc
            if counted <= 0:
                raise TimeError("time_hours_empty", "Enter a duration.")
            if counted > policy["max_minutes_per_entry"]:
                raise TimeError(
                    "time_hours_too_long",
                    f"One entry can be at most {format_hours(policy['max_minutes_per_entry'])} hours.",
                )
        text = (note or "").strip()
        if len(text) > policy["note_max"]:
            raise TimeError(
                "time_note_too_long",
                f"A note can be at most {policy['note_max']} characters.",
            )
        code = await self._require_code(time_code, active_only=True)
        assignment = await self._assignment(project_slug, subproject_slug, task_slug, code)
        settings = await self.settings()
        resolved = resolve_rates(
            rates=await self._rates(),
            project_slug=assignment["project_slug"],
            task_slug=assignment["task_slug"],
            subproject_slug=assignment["subproject_slug"],
            cascade=policy["rate_cascade"],
            settings_currency=settings["currency"],
            rate_decimals=policy["rate_decimals"],
            rounding=policy["rounding"],
        )
        bill_override = _optional_rate(bill_rate, policy, "bill")
        cost_override = _optional_rate(cost_rate, policy, "cost")
        bill = bill_override if bill_override is not None else resolved["bill_rate"]
        cost = cost_override if cost_override is not None else resolved["cost_rate"]
        is_billable = code["billable"] if billable is None else bool(billable)
        amounts = price_entry(
            minutes=counted, bill_rate=bill, cost_rate=cost, multiplier=code["multiplier"],
            billable=is_billable, amount_decimals=policy["amount_decimals"],
            rounding=policy["rounding"],
        )
        warnings = []
        if is_billable and bill_override is None and resolved["bill_unset"]:
            warnings.append({
                "code": "time_rate_unset",
                "message": "No hourly bill rate is set, so the bill amount is zero. Add one in Time setup.",
            })
        already = await self._day_minutes(day.isoformat(), exclude_id)
        total_day = already + counted
        if total_day > policy["warn_day_minutes"]:
            warnings.append({
                "code": "time_day_over_cap",
                "message": (
                    f"This day totals {format_hours(total_day)} hours, "
                    f"over {format_hours(policy['warn_day_minutes'])}."
                ),
            })
        if code["kind"] in policy["budget_count_kinds"]:
            warnings.extend(await self._budget_warnings(
                day.isoformat(),
                assignment["project_slug"],
                assignment["subproject_slug"],
                counted,
                exclude_id,
            ))
        await self._enforce_code_budget(code, day, counted, exclude_id)
        return {
            "work_date": day.isoformat(),
            "project_slug": assignment["project_slug"],
            "project_title": assignment["project_title"],
            "subproject_slug": assignment["subproject_slug"],
            "subproject_title": assignment["subproject_title"],
            "task_slug": assignment["task_slug"],
            "task_title": assignment["task_title"],
            "time_code": code["slug"],
            "time_code_name": code["name"],
            "minutes": counted,
            "hours": format_hours(counted),
            "multiplier": code["multiplier"],
            "billable": is_billable,
            "bill_rate": bill,
            "cost_rate": cost,
            "currency": resolved["currency"],
            "bill_amount": amounts["bill_amount"],
            "cost_amount": amounts["cost_amount"],
            "bill_rate_override": bill_override,
            "cost_rate_override": cost_override,
            "note": text,
            "warnings": warnings,
        }

    async def _assignment(
        self, project_slug: str, subproject_slug: str, task_slug: str, code: dict,
        *, allow_closed: bool = False,
    ) -> dict:
        project_slug = (project_slug or "").strip()
        subproject_slug = (subproject_slug or "").strip()
        task_slug = (task_slug or "").strip()
        if not project_slug and not subproject_slug and not task_slug:
            if code["requires_project"]:
                raise TimeError(
                    "time_project_required",
                    f"Time code {code['slug']} needs a project. Vacation and sick leave do not.",
                )
            return {
                "project_slug": "", "project_title": "",
                "subproject_slug": "", "subproject_title": "",
                "task_slug": "", "task_title": "",
            }
        rows = await self._project_rows()
        by_slug = {row["slug"]: row for row in rows}
        closed = set(self._config()["policy"]["closed_project_statuses"])
        if project_slug:
            project_slug = _match_named(
                rows, project_slug, unknown="time_project_unknown", ambiguous="time_project_ambiguous",
            )["slug"]
        if subproject_slug:
            subproject_slug = _match_named(
                rows, subproject_slug,
                unknown="time_subproject_unknown", ambiguous="time_subproject_ambiguous",
            )["slug"]
        if project_slug and not subproject_slug:
            parent = str(by_slug[project_slug].get("parent") or "")
            if parent:
                if parent not in by_slug:
                    raise TimeError(
                        "time_project_unknown",
                        f"Parent project {parent!r} of {project_slug} does not exist.",
                    )
                subproject_slug = project_slug
                project_slug = parent
        if subproject_slug and not project_slug:
            parent = str(by_slug[subproject_slug].get("parent") or "")
            if not parent:
                raise TimeError(
                    "time_subproject_not_child",
                    f"{subproject_slug} is not a sub-project. Set its parent in Time setup.",
                )
            project_slug = parent
        if subproject_slug and str(by_slug[subproject_slug].get("parent") or "") != project_slug:
            raise TimeError(
                "time_subproject_mismatch",
                f"{subproject_slug} is not a sub-project of {project_slug}.",
            )
        task_title = ""
        if task_slug:
            project_slug, subproject_slug, task_slug, task_title = await self._apply_task(
                project_slug, subproject_slug, task_slug, by_slug,
            )
        if not allow_closed:
            for slug in (project_slug, subproject_slug):
                if slug and str(by_slug[slug].get("status") or "") in closed:
                    raise TimeError(
                        "time_project_closed",
                        f"Project {slug} is {by_slug[slug].get('status')} and cannot take new time.",
                    )
        if code["requires_project"] and not project_slug:
            raise TimeError("time_project_required", f"Time code {code['slug']} needs a project.")
        return {
            "project_slug": project_slug,
            "project_title": str(by_slug[project_slug].get("title") or project_slug) if project_slug else "",
            "subproject_slug": subproject_slug,
            "subproject_title": (
                str(by_slug[subproject_slug].get("title") or subproject_slug) if subproject_slug else ""
            ),
            "task_slug": task_slug,
            "task_title": task_title,
        }

    async def _apply_task(
        self, project_slug: str, subproject_slug: str, task_ref: str, by_slug: dict,
    ) -> tuple[str, str, str, str]:
        if self._tasks is None:
            raise TimeError("time_tasks_unavailable", "Task lookup is not available.")
        tasks = await asyncio.to_thread(self._tasks.list_tasks)
        if not isinstance(tasks, list):
            tasks = []
        leaf = subproject_slug or project_slug

        def matches(task: dict) -> bool:
            if task.get("slug") == task_ref:
                return True
            return str(task.get("title") or "").casefold() == task_ref.casefold()

        if leaf:
            pool = [task for task in tasks if task.get("project") == leaf and matches(task)]
            exact = [task for task in pool if task.get("slug") == task_ref]
            pool = exact or pool
            if len(pool) != 1:
                if not pool:
                    raise TimeError("time_task_unknown", f"No task {task_ref!r} in {leaf}.")
                slugs = ", ".join(sorted({str(task.get("slug")) for task in pool}))
                raise TimeError("time_task_ambiguous", f"More than one task matches {task_ref!r}: {slugs}.")
            task = pool[0]
        else:
            exact = [task for task in tasks if task.get("slug") == task_ref]
            titled = [
                task for task in tasks
                if str(task.get("title") or "").casefold() == task_ref.casefold()
            ]
            pool = exact or titled
            if len(pool) != 1:
                if not pool:
                    raise TimeError("time_task_unknown", f"No task matches {task_ref!r}.")
                detail = ", ".join(
                    sorted(f"{task.get('slug')} ({task.get('project')})" for task in pool)
                )
                raise TimeError("time_task_ambiguous", f"More than one task matches {task_ref!r}: {detail}.")
            task = pool[0]
            leaf = str(task.get("project") or "")
            if leaf not in by_slug:
                raise TimeError(
                    "time_project_unknown",
                    f"Task {task.get('slug')} is filed under unknown project {leaf}.",
                )
            parent = str(by_slug[leaf].get("parent") or "")
            if parent:
                subproject_slug = leaf
                project_slug = parent
            else:
                project_slug = leaf
                subproject_slug = ""
        return project_slug, subproject_slug, str(task.get("slug")), str(task.get("title") or task.get("slug"))

    async def _project_rows(self) -> list[dict]:
        if self._projects is None:
            raise TimeError("time_projects_unavailable", "Project lookup is not available.")
        rows = await asyncio.to_thread(self._projects.list_projects)
        return list(rows or [])

    async def _require_code(self, ref: str, *, active_only: bool) -> dict:
        ref = (ref or "").strip()
        if not ref:
            raise TimeError("time_code_unknown", "Choose a time code.")
        codes = await self._codes()
        exact = [code for code in codes if code["slug"] == ref]
        if not exact:
            folded = [code for code in codes if code["slug"].casefold() == ref.casefold()]
            named = []
            for code in codes:
                labels = [code["name"], *code["names"].values()]
                if any(str(label).casefold() == ref.casefold() for label in labels):
                    named.append(code)
            chosen = {code["slug"]: code for code in folded + named}
            if len(chosen) != 1:
                if not chosen:
                    raise TimeError("time_code_unknown", f"No time code matches {ref!r}.")
                slugs = ", ".join(sorted(chosen))
                raise TimeError("time_code_ambiguous", f"More than one time code matches {ref!r}: {slugs}.")
            code = next(iter(chosen.values()))
        else:
            code = exact[0]
        if active_only and not code["active"]:
            raise TimeError("time_code_inactive", f"Time code {code['slug']} is inactive.")
        return code

    async def _code_row(self, slug: str) -> dict | None:
        async with self._db.execute("SELECT * FROM time_codes WHERE slug = ?", (slug,)) as cur:
            row = await cur.fetchone()
        return dict(row) if row is not None else None

    async def _write_code(
        self, slug: str, *, seeded: bool | None, clear_names: bool, name: str,
        kind: str, multiplier: str, billable: bool, requires_project: bool,
        color: str = "", active: bool = True, sort_order: int | None = None,
        budget_hours: str | None = None, budget_period: str | None = None,
    ) -> dict:
        policy = self._config()["policy"]
        label = (name or "").strip()
        if not label:
            raise TimeError("time_code_name_invalid", "A time code needs a name.")
        if kind not in policy["kinds"]:
            raise TimeError("time_code_kind_invalid", f"Kind must be one of: {', '.join(policy['kinds'])}.")
        if not valid_color(color or ""):
            raise TimeError("time_code_color_invalid", "Color must be #RRGGBB or empty.")
        mult = parse_rate(
            str(multiplier), decimals=4, rounding=policy["rounding"],
            max_multiplier=Decimal(policy["max_multiplier"]),
        )
        if not mult:
            raise TimeError("time_rate_invalid", "A time code needs a multiplier.")
        existing = await self._code_row(slug)
        names_json = "{}" if clear_names or existing is None else existing["names_json"]
        if not clear_names and existing is not None and label != existing["name"]:
            names_json = "{}"
        order = int(sort_order if sort_order is not None else (existing or {}).get("sort_order") or 100)
        seeded_flag = int(existing["seeded"]) if seeded is None and existing else int(bool(seeded))
        budget_minutes, budget_period_name = self._resolve_code_budget(
            existing, budget_hours, budget_period,
        )
        await self._db.execute(
            """INSERT INTO time_codes (
                   slug, name, names_json, kind, multiplier, billable, requires_project,
                   color, active, sort_order, seeded, budget_minutes, budget_period
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(slug) DO UPDATE SET
                   name=excluded.name, names_json=excluded.names_json, kind=excluded.kind,
                   multiplier=excluded.multiplier, billable=excluded.billable,
                   requires_project=excluded.requires_project, color=excluded.color,
                   active=excluded.active, sort_order=excluded.sort_order,
                   budget_minutes=excluded.budget_minutes, budget_period=excluded.budget_period""",
            (
                slug, label, names_json, kind, mult, int(billable), int(requires_project),
                color or "", int(active), order, seeded_flag, budget_minutes, budget_period_name,
            ),
        )
        await self._db.commit()
        self._emit(
            "time_code_saved", f"Saved time code {slug}", {"slug": slug, "kind": kind}, importance="low",
        )
        return await self._require_code(slug, active_only=False)

    async def _rate_target(self, scope: str, project_slug: str, task_slug: str) -> tuple[str, str]:
        if scope not in ("default", "project", "task"):
            raise TimeError("time_rate_scope_invalid", "Rate scope must be default, project, or task.")
        if scope == "default":
            return "", ""
        rows = await self._project_rows()
        project = _match_named(
            rows, (project_slug or "").strip(),
            unknown="time_project_unknown", ambiguous="time_project_ambiguous",
        )
        if scope == "project":
            return project["slug"], ""
        if self._tasks is None:
            raise TimeError("time_tasks_unavailable", "Task lookup is not available.")
        task_ref = (task_slug or "").strip()
        tasks = await asyncio.to_thread(self._tasks.list_tasks, None, project["slug"])
        pool = [
            task for task in (tasks or [])
            if task.get("slug") == task_ref
            or str(task.get("title") or "").casefold() == task_ref.casefold()
        ]
        exact = [task for task in pool if task.get("slug") == task_ref]
        pool = exact or pool
        if len(pool) != 1:
            if not pool:
                raise TimeError("time_task_unknown", f"No task {task_ref!r} in {project['slug']}.")
            raise TimeError("time_task_ambiguous", f"More than one task matches {task_ref!r}.")
        return project["slug"], str(pool[0]["slug"])

    async def _upsert_rate(
        self, *, scope: str, project_slug: str, task_slug: str,
        bill_rate: str, cost_rate: str, currency: str, policy: dict,
    ) -> None:
        bill = parse_rate(bill_rate or "", decimals=policy["rate_decimals"], rounding=policy["rounding"])
        cost = parse_rate(cost_rate or "", decimals=policy["rate_decimals"], rounding=policy["rounding"])
        await self._db.execute(
            """INSERT INTO time_rates (scope, project_slug, task_slug, bill_rate, cost_rate, currency)
               VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT(scope, project_slug, task_slug) DO UPDATE SET
                   bill_rate=excluded.bill_rate, cost_rate=excluded.cost_rate,
                   currency=excluded.currency""",
            (scope, project_slug, task_slug, bill, cost, currency),
        )

    async def _date_locked(self, work_date: str) -> bool:
        day = parse_date(work_date)
        async with self._db.execute(
            "SELECT week_start FROM time_weeks WHERE status = 'submitted'"
        ) as cur:
            rows = await cur.fetchall()
        for row in rows:
            start = parse_date(row["week_start"])
            if start <= day <= start + timedelta(days=6):
                return True
        return False

    async def _day_minutes(self, work_date: str, exclude_id: int | None) -> int:
        if exclude_id is None:
            sql = "SELECT COALESCE(SUM(minutes), 0) AS n FROM time_entries WHERE work_date = ?"
            args: tuple = (work_date,)
        else:
            sql = "SELECT COALESCE(SUM(minutes), 0) AS n FROM time_entries WHERE work_date = ? AND id != ?"
            args = (work_date, exclude_id)
        async with self._db.execute(sql, args) as cur:
            return int((await cur.fetchone())["n"])

    async def _entries_between(self, start: str, end: str) -> list[dict]:
        async with self._db.execute(
            """SELECT * FROM time_entries WHERE work_date >= ? AND work_date <= ?
               ORDER BY work_date, id""",
            (start, end),
        ) as cur:
            rows = await cur.fetchall()
        return [self._entry_out(row) for row in rows]

    async def _require_entry(self, entry_id: int) -> dict:
        entry = await self._entry_by_id(entry_id)
        if entry is None:
            raise TimeError("time_entry_not_found", f"No time entry {entry_id}.")
        return entry

    async def _entry_by_id(self, entry_id: int) -> dict | None:
        async with self._db.execute("SELECT * FROM time_entries WHERE id = ?", (entry_id,)) as cur:
            row = await cur.fetchone()
        return self._entry_out(row) if row is not None else None

    def _entry_out(self, row) -> dict:
        return {
            "id": row["id"],
            "work_date": row["work_date"],
            "project_slug": row["project_slug"],
            "project_title": row["project_title"],
            "subproject_slug": row["subproject_slug"],
            "subproject_title": row["subproject_title"],
            "task_slug": row["task_slug"],
            "task_title": row["task_title"],
            "time_code": row["time_code"],
            "time_code_name": row["time_code_name"],
            "minutes": row["minutes"],
            "hours": format_hours(int(row["minutes"])),
            "multiplier": row["multiplier"],
            "billable": bool(row["billable"]),
            "bill_rate": row["bill_rate"],
            "cost_rate": row["cost_rate"],
            "currency": row["currency"],
            "bill_amount": row["bill_amount"],
            "cost_amount": row["cost_amount"],
            "bill_rate_override": row["bill_rate_override"],
            "cost_rate_override": row["cost_rate_override"],
            "note": row["note"],
            "status": row["status"],
            "source": row["source"],
            # sqlite3.Row `in` checks values, not column names.
            "calendar_key": row["calendar_key"] if "calendar_key" in row.keys() else "",  # noqa: SIM118
            "started_at": row["started_at"],
            "ended_at": row["ended_at"],
        }

    def _code_out(self, row) -> dict:
        try:
            names = json.loads(row["names_json"] or "{}")
        except json.JSONDecodeError:
            names = {}
        if not isinstance(names, dict):
            names = {}
        return {
            "slug": row["slug"],
            "name": row["name"],
            "names": {str(key): str(value) for key, value in names.items()},
            "kind": row["kind"],
            "multiplier": row["multiplier"],
            "billable": bool(row["billable"]),
            "requires_project": bool(row["requires_project"]),
            "color": row["color"],
            "active": bool(row["active"]),
            "sort_order": row["sort_order"],
            "seeded": bool(row["seeded"]),
            **_code_budget_fields(row["budget_minutes"], row["budget_period"]),
        }

    def _rate_out(self, row) -> dict:
        return {
            "id": row["id"],
            "scope": row["scope"],
            "project_slug": row["project_slug"],
            "task_slug": row["task_slug"],
            "bill_rate": row["bill_rate"],
            "cost_rate": row["cost_rate"],
            "currency": row["currency"],
        }

    def _resolve_code_budget(
        self, existing: dict | None, hours: str | None, period: str | None,
    ) -> tuple[int | None, str]:
        """Keep a stored cap when the caller omits it. A blank hour field clears it."""
        if hours is None and period is None:
            if existing is None:
                return None, ""
            return _stored_code_budget(existing.get("budget_minutes"), existing.get("budget_period"))
        text = "" if hours is None else str(hours).strip()
        if text == "":
            return None, ""
        policy = self._config()["policy"]
        minutes = _budget_minutes(text, None, policy)
        chosen = (period or "year").strip() or "year"
        if chosen not in policy["code_budget_periods"]:
            names = ", ".join(policy["code_budget_periods"])
            raise TimeError("time_budget_period_invalid", f"Period must be one of: {names}.")
        return minutes, chosen

    async def _enforce_code_budget(
        self, code: dict, day, counted: int, exclude_id: int | None,
    ) -> None:
        minutes = code.get("budget_minutes")
        period = code.get("budget_period") or ""
        if minutes is None or not period:
            return
        policy = self._config()["policy"]
        settings = await self.settings()
        start, end = period_bounds(
            period,
            anchor=day,
            start=None,
            end=None,
            week_starts_on=settings["week_starts_on"],
            allowed=policy["code_budget_periods"],
            max_days=policy["max_budget_days"],
        )
        spent = await self._code_spent(code["slug"], start.isoformat(), end.isoformat(), exclude_id)
        total = spent + counted
        if total <= int(minutes):
            return
        remaining = max(0, int(minutes) - spent)
        raise TimeError(
            "time_code_budget_exceeded",
            (
                f"{code['name']} is limited to {_hour_words(int(minutes))} "
                f"per {period} ({start.isoformat()} to {end.isoformat()}). "
                f"{_hour_words(spent)} are already logged, "
                f"so {_hour_words(remaining)} remain. "
                f"This entry of {_hour_words(counted)} would reach {_hour_words(total)}."
            ),
        )

    async def _code_spent(
        self, slug: str, start: str, end: str, exclude_id: int | None,
    ) -> int:
        sql = (
            "SELECT COALESCE(SUM(minutes), 0) AS n FROM time_entries "
            "WHERE time_code = ? AND work_date >= ? AND work_date <= ?"
        )
        args: list = [slug, start, end]
        if exclude_id is not None:
            sql += " AND id != ?"
            args.append(exclude_id)
        async with self._db.execute(sql, args) as cur:
            row = await cur.fetchone()
        return int(row["n"])

    async def list_code_budgets(self, work_date: str | None = None) -> dict:
        """Hour caps whose period contains ``work_date``. ``total`` is that count."""
        day = parse_date(work_date) if work_date else parse_date(self._today())
        policy = self._config()["policy"]
        settings = await self.settings()
        items = []
        for code in await self._codes():
            if code["budget_minutes"] is None or not code["budget_period"]:
                continue
            start, end = period_bounds(
                code["budget_period"],
                anchor=day,
                start=None,
                end=None,
                week_starts_on=settings["week_starts_on"],
                allowed=policy["code_budget_periods"],
                max_days=policy["max_budget_days"],
            )
            spent = await self._code_spent(code["slug"], start.isoformat(), end.isoformat(), None)
            minutes = int(code["budget_minutes"])
            remaining = minutes - spent
            over = max(0, spent - minutes)
            items.append({
                "slug": code["slug"],
                "name": code["name"],
                "period": code["budget_period"],
                "period_start": start.isoformat(),
                "period_end": end.isoformat(),
                "minutes": minutes,
                "hours": format_hours(minutes),
                "spent_minutes": spent,
                "spent_hours": format_hours(spent),
                "remaining_minutes": remaining,
                "remaining_hours": format_hours(remaining),
                "over_minutes": over,
                "over_hours": format_hours(over),
            })
        return {"items": items, "total": len(items), "has_more": False}

    # ── year balance ──

    async def list_holidays(self, year: int | None = None) -> dict:
        """Holidays in one calendar year. ``total`` is that count.

        A selected calendar supplies the dates. A date the user saved
        replaces the calendar's name. A date the user removed stays removed.
        """
        return await self._merged_holidays(self._calendar_year(year))

    async def save_holiday(self, *, date: str, name: str, hours: str | None = None, minutes: int | None = None) -> dict:
        policy = self._config()["policy"]
        day = parse_date(date).isoformat()
        label = (name or "").strip()
        if not label:
            raise TimeError("time_holiday_name", "A holiday needs a name.")
        limit = int(policy["holiday_name_max"])
        if len(label) > limit:
            raise TimeError(
                "time_holiday_name",
                f"A holiday name can be at most {limit} characters.",
            )
        stored_minutes = self._optional_minutes(hours=hours, minutes=minutes, blank_means_whole_day=True)
        await self._db.execute(
            "INSERT INTO time_holidays (holiday_date, name, minutes) VALUES (?, ?, ?) "
            "ON CONFLICT(holiday_date) DO UPDATE SET name = excluded.name, minutes = excluded.minutes",
            (day, label, stored_minutes),
        )
        await self._db.execute("DELETE FROM time_holiday_skips WHERE holiday_date = ?", (day,))
        await self._db.commit()
        self._emit(
            "time_holiday_saved",
            f"Holiday {day} saved ({label})",
            {"date": day, "name": label, "minutes": stored_minutes},
            importance="low",
        )
        listed = await self._merged_holidays(parse_date(day).year)
        for item in listed["items"]:
            if item["date"] == day:
                return item
        raise TimeError("time_holiday_not_found", f"No holiday on {day}.")

    async def delete_holiday(self, date: str) -> dict:
        day = parse_date(date).isoformat()
        year = parse_date(day).year
        async with self._db.execute(
            "SELECT name FROM time_holidays WHERE holiday_date = ?", (day,),
        ) as cur:
            custom = await cur.fetchone()
        generated = await self._generated_holiday_dates(year)
        async with self._db.execute(
            "SELECT holiday_date FROM time_holiday_skips WHERE holiday_date = ?", (day,),
        ) as cur:
            skipped = await cur.fetchone()
        if custom is None and day not in generated:
            raise TimeError("time_holiday_not_found", f"No holiday on {day}.")
        if custom is None and skipped is not None:
            raise TimeError("time_holiday_not_found", f"No holiday on {day}.")
        label = custom["name"] if custom is not None else generated[day]
        if custom is not None:
            await self._db.execute("DELETE FROM time_holidays WHERE holiday_date = ?", (day,))
        if day in generated:
            await self._db.execute(
                "INSERT INTO time_holiday_skips (holiday_date, created_at) VALUES (?, ?) "
                "ON CONFLICT(holiday_date) DO NOTHING",
                (day, self._stamp()),
            )
        await self._db.commit()
        self._emit(
            "time_holiday_deleted",
            f"Holiday {day} removed",
            {"date": day, "name": label},
            importance="low",
        )
        return {"ok": True, "date": day}

    async def year_balance(self, year: int | None = None) -> dict:
        """Whether the year's hour limits and logged days cover the schedule.

        Scheduled days are the working weekdays only. A holiday on a working
        day labels that day. A holiday on a day off does not add a day or
        hours. Flex is logged covering time, on the schedule and off it,
        minus the scheduled hours. Overtime is neither. Logging and week
        submit are not refused here.
        """
        policy = self._config()["policy"]
        settings = await self.settings()
        chosen = self._calendar_year(year)
        holiday_items = (await self._merged_holidays(chosen))["items"]
        holidays = {item["date"]: item["name"] for item in holiday_items}
        holiday_names = {item["date"]: item["names"] for item in holiday_items}
        days = year_schedule(chosen, settings["working_weekdays"], holidays)
        minutes_per_day = int(settings["minutes_per_day"])
        cover = set(policy["year_cover_kinds"])
        codes = await self._codes()
        kind_of = {code["slug"]: code["kind"] for code in codes}
        planned = 0
        code_rows = []
        for code in codes:
            if code["budget_period"] != "year" or code["budget_minutes"] is None:
                continue
            minutes = int(code["budget_minutes"])
            counts = code["kind"] in cover
            if counts:
                planned += minutes
            code_rows.append({
                "slug": code["slug"],
                "name": code["name"],
                "kind": code["kind"],
                "minutes": minutes,
                "hours": format_hours(minutes),
                "counts_toward_year": counts,
            })
        start, end = f"{chosen:04d}-01-01", f"{chosen:04d}-12-31"
        scheduled = {day["date"]: day for day in days}
        by_day: dict[str, int] = {}
        off_schedule = 0
        for entry in await self._entries_between(start, end):
            if kind_of.get(entry["time_code"]) not in cover:
                continue
            minutes = int(entry["minutes"])
            work_date = entry["work_date"]
            if work_date in scheduled:
                by_day[work_date] = by_day.get(work_date, 0) + minutes
            else:
                off_schedule += minutes
        uncovered = []
        covered = 0
        reported = 0
        scheduled_minutes = 0
        used_targets: set[int] = set()
        day_targets = await self._day_targets()
        for day in days:
            target = _target_minutes(day["weekday"], minutes_per_day, day_targets)
            used_targets.add(target)
            scheduled_minutes += target
            got = by_day.get(day["date"], 0)
            reported += got
            if got >= target:
                covered += 1
                continue
            row = {
                "date": day["date"],
                "weekday": day["weekday"],
                "holiday": day["holiday"],
                "minutes": got,
                "hours": format_hours(got),
                "short_minutes": target - got,
                "short_hours": format_hours(target - got),
            }
            if day["date"] in holiday_names:
                row["holiday_names"] = holiday_names[day["date"]]
            uncovered.append(row)
        gap = scheduled_minutes - planned
        holiday_days = sum(1 for day in days if day["holiday"])
        days_off = sum(1 for item in holiday_items if not item["on_working_day"])
        flex = (reported + off_schedule) - scheduled_minutes
        plan_balanced = gap == 0
        days_covered = len(uncovered) == 0
        return {
            "year": chosen,
            "hours_per_day": settings["hours_per_day"],
            "minutes_per_day": minutes_per_day,
            "uniform_day": len(used_targets) <= 1,
            "working_weekdays": settings["working_weekdays"],
            "holiday_calendar": settings["holiday_calendar"],
            "scheduled_days": len(days),
            "holiday_days": holiday_days,
            "days_off_holidays": days_off,
            "scheduled_minutes": scheduled_minutes,
            "scheduled_hours": format_hours(scheduled_minutes),
            "planned_minutes": planned,
            "planned_hours": format_hours(planned),
            "plan_gap_minutes": gap,
            "plan_gap_hours": format_hours(gap),
            "plan_balanced": plan_balanced,
            "reported_minutes": reported,
            "reported_hours": format_hours(reported),
            "off_schedule_minutes": off_schedule,
            "off_schedule_hours": format_hours(off_schedule),
            "flex_minutes": flex,
            "flex_hours": format_hours(flex),
            "covered_days": covered,
            "uncovered_days": len(uncovered),
            "days_covered": days_covered,
            "balanced": plan_balanced and days_covered,
            "codes": code_rows,
            "uncovered": {"items": uncovered, "total": len(uncovered), "has_more": False},
        }

    async def get_schedule(self) -> dict:
        async with self._db.execute("SELECT * FROM time_schedule WHERE id = 1") as cur:
            row = await cur.fetchone()
        return await self._schedule_payload(row)

    async def _day_targets(self) -> dict[str, int]:
        async with self._db.execute("SELECT weekday, minutes FROM time_schedule_days") as cur:
            rows = await cur.fetchall()
        return {row["weekday"]: int(row["minutes"]) for row in rows}

    async def _schedule_days_out(self) -> list[dict]:
        order = {name: index for index, name in enumerate(WEEKDAYS)}
        targets = await self._day_targets()
        rows = [
            {"weekday": weekday, "minutes": minutes, "hours": format_hours(minutes)}
            for weekday, minutes in targets.items()
        ]
        rows.sort(key=lambda item: order.get(item["weekday"], len(order)))
        return rows

    async def _schedule_payload(self, row) -> dict:
        if row is None or not (row["time_code"] or "").strip():
            payload = _empty_schedule()
        else:
            payload = await self._schedule_out(row)
        payload["days"] = await self._schedule_days_out()
        return payload

    def _parse_day_lengths(self, days: list[dict]) -> list[tuple[str, int]]:
        """Blank hours drop that weekday. The list replaces the whole set."""
        seen: set[str] = set()
        cleaned: list[tuple[str, int]] = []
        for item in days:
            if not isinstance(item, dict):
                raise TimeError("time_schedule_day", "Each weekday length must be a weekday and hours.")
            weekday = str(item.get("weekday") or "").strip().lower()
            if weekday not in WEEKDAYS:
                raise TimeError("time_schedule_day", f"{weekday or 'A day'} is not a weekday.")
            if weekday in seen:
                raise TimeError("time_schedule_day", f"{weekday} is listed twice.")
            seen.add(weekday)
            hours = item.get("hours")
            if hours is None or str(hours).strip() == "":
                continue
            minutes = self._optional_minutes(hours=str(hours), minutes=None, blank_means_whole_day=False)
            if minutes is None:
                continue
            cleaned.append((weekday, minutes))
        return cleaned

    async def _replace_day_lengths(self, parsed: list[tuple[str, int]]) -> None:
        await self._db.execute("DELETE FROM time_schedule_days")
        for weekday, minutes in parsed:
            await self._db.execute(
                "INSERT INTO time_schedule_days (weekday, minutes) VALUES (?, ?)",
                (weekday, minutes),
            )
        await self._db.commit()

    async def save_schedule(
        self, *, project_slug: str = "", subproject_slug: str = "", task_slug: str = "",
        time_code: str = "", hours: str | None = None, minutes: int | None = None,
        days: list[dict] | None = None,
    ) -> dict:
        """Store the normal day. An empty time code clears it.

        The code and the project are checked here. The code's hour cap is
        not: a full cap must not stop the schedule from being saved. Each
        filled day still goes through ``log_entry``, which enforces the cap.

        ``days`` replaces the weekday lengths. Omit it to keep them. A blank
        hours value removes that weekday, which then uses hours per day.
        """
        parsed_days = None if days is None else self._parse_day_lengths(days)
        code_slug = (time_code or "").strip()
        if not code_slug:
            await self._db.execute("DELETE FROM time_schedule WHERE id = 1")
            await self._db.commit()
            if parsed_days is not None:
                await self._replace_day_lengths(parsed_days)
            self._emit("time_schedule_saved", "Work schedule cleared", {"time_code": ""}, importance="low")
            return await self.get_schedule()
        code = await self._require_code(code_slug, active_only=True)
        assignment = await self._assignment(project_slug, subproject_slug, task_slug, code)
        stored_minutes = self._optional_minutes(hours=hours, minutes=minutes, blank_means_whole_day=True)
        await self._db.execute(
            "INSERT INTO time_schedule (id, project_slug, subproject_slug, task_slug, time_code, minutes) "
            "VALUES (1, ?, ?, ?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET project_slug = excluded.project_slug, "
            "subproject_slug = excluded.subproject_slug, task_slug = excluded.task_slug, "
            "time_code = excluded.time_code, minutes = excluded.minutes",
            (
                assignment["project_slug"], assignment["subproject_slug"], assignment["task_slug"],
                code["slug"], stored_minutes,
            ),
        )
        await self._db.commit()
        if parsed_days is not None:
            await self._replace_day_lengths(parsed_days)
        self._emit(
            "time_schedule_saved",
            f"Work schedule saved ({code['slug']})",
            {"time_code": code["slug"], "project": assignment["project_slug"], "minutes": stored_minutes},
            importance="low",
        )
        async with self._db.execute("SELECT * FROM time_schedule WHERE id = 1") as cur:
            row = await cur.fetchone()
        return await self._schedule_payload(row)

    async def remind_open_week(self) -> dict:
        """Ask once about an open week. Friday is this week. Monday is last week.

        A short day still in the future is not short yet. Today counts after
        the hour in the skill file. Nothing is logged and the week is not locked.
        """
        rules = self._config()["week"]["reminder"]
        if not rules["enabled"]:
            return {"reminded": False, "reason": "disabled", "asks": []}
        local = to_local(self._now())
        weekday = WEEKDAYS[local.weekday()]
        matched = [ask for ask in rules["asks"] if ask["weekday"] == weekday]
        if not matched:
            return {"reminded": False, "reason": "quiet_day", "asks": []}
        asks = [await self._remind_one(local, ask) for ask in matched]
        return {"reminded": any(item["reminded"] for item in asks), "asks": asks}

    async def _remind_one(self, local: datetime, ask: dict) -> dict:
        anchor = local.date()
        if ask["week"] == "previous":
            anchor = anchor - timedelta(days=7)
        opened = await self.week(anchor.isoformat())
        week_start = opened["week_start"]
        ask_key = f"{ask['weekday']}:{ask['week']}"
        async with self._db.execute(
            "SELECT short_days FROM time_week_reminders WHERE week_start = ? AND ask_key = ?",
            (week_start, ask_key),
        ) as cur:
            existing = await cur.fetchone()
        if existing is not None:
            return {
                "reminded": False, "reason": "already", "week_start": week_start,
                "short_days": int(existing["short_days"]),
            }
        today = local.date().isoformat()
        hour = ask["include_today_after_hour"]
        short_items = []
        pending_today = False
        for item in opened["coverage"]["short"]["items"]:
            if item["date"] < today:
                short_items.append(item)
            elif item["date"] == today:
                if hour is None or local.hour >= hour:
                    short_items.append(item)
                else:
                    pending_today = True
        if not short_items and pending_today:
            return {"reminded": False, "reason": "before_hour", "week_start": week_start, "short_days": 0}
        try:
            await self._db.execute(
                "INSERT INTO time_week_reminders (week_start, ask_key, short_days, created_at) "
                "VALUES (?, ?, ?, ?)",
                (week_start, ask_key, len(short_items), self._stamp()),
            )
            await self._db.commit()
        except sqlite3.IntegrityError:
            await self._db.rollback()
            return {"reminded": False, "reason": "already", "week_start": week_start, "short_days": len(short_items)}
        if not short_items:
            return {"reminded": False, "reason": "complete", "week_start": week_start, "short_days": 0}
        summary = _reminder_summary(ask["week"], len(short_items))
        self._emit(
            "time_week_reminded",
            summary,
            {"week_start": week_start, "short_days": len(short_items), "week": ask["week"]},
            importance="high",
            category="system",
        )
        return {
            "reminded": True, "reason": "reminded", "week_start": week_start,
            "short_days": len(short_items), "summary": summary,
        }

    async def calendar_drafts(self, start: str = "", end: str = "") -> dict:
        """Meetings in the window that are not logged and not skipped.

        Nothing is written. An empty calendar store is an empty list with
        ``calendar: false``, not an error and not a guess.
        """
        start_day, end_day = await self._draft_window(start, end)
        store = self._calendar_store
        if store is None:
            return {"items": [], "total": 0, "has_more": False, "calendar": False}
        try:
            window = await store.list_occurrences(
                start=start_day.isoformat(),
                end=(end_day + timedelta(days=1)).isoformat(),
                include_cancelled=False,
                limit=500,
            )
        except ValueError as exc:
            raise TimeError("time_draft_range", "The calendar window is not a pair of dates.") from exc
        rules = self._config()["week"]["calendar_drafts"]
        policy = self._config()["policy"]
        taken = await self._taken_draft_keys(start_day.isoformat(), end_day.isoformat())
        items = []
        for event in window.get("events") or []:
            if not isinstance(event, dict) or _draft_skipped(event, rules):
                continue
            draft_key = _draft_key(event)
            if not draft_key or draft_key in taken:
                continue
            local_date = _event_local_date(str(event.get("start") or ""))
            if local_date is None or local_date < start_day.isoformat() or local_date > end_day.isoformat():
                continue
            minutes = _event_minutes(str(event.get("start") or ""), str(event.get("end") or ""))
            if minutes is None or minutes < rules["min_minutes"]:
                continue
            capped = minutes > policy["max_minutes_per_entry"]
            if capped:
                minutes = policy["max_minutes_per_entry"]
            title = str(event.get("summary") or event.get("title") or "").strip()
            suggestion = await self._suggest_draft(title)
            items.append({
                "key": draft_key,
                "date": local_date,
                "title": title,
                "start": str(event.get("start") or ""),
                "end": str(event.get("end") or ""),
                "minutes": minutes,
                "hours": format_hours(minutes),
                "capped": capped,
                **suggestion,
            })
        items.sort(key=lambda item: (item["date"], item["start"], item["key"]))
        truncated = bool(window.get("has_more") or window.get("truncated_events"))
        return {"items": items, "total": len(items), "has_more": truncated, "calendar": True}

    async def accept_calendar_draft(
        self, *, key: str, date: str, project_slug: str | None = None,
        subproject_slug: str | None = None, task_slug: str | None = None,
        time_code: str | None = None, hours: str | None = None, note: str | None = None,
    ) -> dict:
        """Log one occurrence. The same occurrence is not offered again."""
        draft = await self._require_draft(key, date)
        chosen_project = draft["project_slug"] if project_slug is None else project_slug
        chosen_sub = draft["subproject_slug"] if subproject_slug is None else subproject_slug
        chosen_task = draft["task_slug"] if task_slug is None else task_slug
        chosen_code = draft["time_code"] if time_code is None else time_code
        if hours is None or str(hours).strip() == "":
            minutes = int(draft["minutes"])
            saved = await self.log_entry(
                work_date=draft["date"], minutes=minutes, time_code=chosen_code,
                project_slug=chosen_project, subproject_slug=chosen_sub, task_slug=chosen_task,
                note=draft["title"] if note is None else note,
                source="calendar", calendar_key=draft["key"],
            )
        else:
            saved = await self.log_entry(
                work_date=draft["date"], hours=str(hours), time_code=chosen_code,
                project_slug=chosen_project, subproject_slug=chosen_sub, task_slug=chosen_task,
                note=draft["title"] if note is None else note,
                source="calendar", calendar_key=draft["key"],
            )
        await self._remember_title(
            draft["title"],
            project_slug=saved["entry"]["project_slug"],
            subproject_slug=saved["entry"]["subproject_slug"],
            task_slug=saved["entry"]["task_slug"],
            time_code=saved["entry"]["time_code"],
        )
        self._emit(
            "time_calendar_accepted",
            f"Logged {saved['entry']['hours']}h from the calendar on {saved['entry']['work_date']}",
            {"key": draft["key"], "work_date": saved["entry"]["work_date"], "id": saved["entry"]["id"]},
            importance="medium",
        )
        return {"ok": True, "entry": saved["entry"], "warnings": saved["warnings"]}

    async def drop_calendar_draft(self, *, key: str, date: str) -> dict:
        """Hide one occurrence. Later occurrences of the same event stay offered."""
        draft = await self._require_draft(key, date)
        await self._db.execute(
            "INSERT INTO time_calendar_drops (draft_key, created_at) VALUES (?, ?) "
            "ON CONFLICT(draft_key) DO NOTHING",
            (draft["key"], self._stamp()),
        )
        await self._db.commit()
        self._emit(
            "time_calendar_dropped",
            f"Skipped a calendar item on {draft['date']}",
            {"key": draft["key"], "date": draft["date"]},
            importance="low",
        )
        return {"ok": True, "key": draft["key"], "date": draft["date"]}

    async def _draft_window(self, start: str, end: str) -> tuple[date, date]:
        rules = self._config()["week"]["calendar_drafts"]
        if not str(start or "").strip() and not str(end or "").strip():
            settings = await self.settings()
            return week_bounds(parse_date(self._today()), settings["week_starts_on"])
        if not str(start or "").strip() or not str(end or "").strip():
            raise TimeError("time_draft_range", "Name both the first and the last day.")
        start_day = parse_date(str(start).strip())
        end_day = parse_date(str(end).strip())
        if end_day < start_day:
            raise TimeError("time_draft_range", "The last day is before the first day.")
        if (end_day - start_day).days + 1 > rules["max_days"]:
            raise TimeError(
                "time_draft_range",
                f"A draft list can cover at most {rules['max_days']} days.",
            )
        return start_day, end_day

    async def _require_draft(self, key: str, day: str) -> dict:
        draft_key = str(key or "").strip()
        if not draft_key:
            raise TimeError("time_draft_key", "Name the calendar item.")
        listed = await self.calendar_drafts(start=day, end=day)
        if not listed["calendar"]:
            raise TimeError("time_calendar_unavailable", "No calendar is connected.")
        found = next((item for item in listed["items"] if item["key"] == draft_key), None)
        if found is None:
            raise TimeError("time_draft_not_found", "That calendar item is not available to log.")
        return found

    async def _taken_draft_keys(self, start: str, end: str) -> set[str]:
        async with self._db.execute(
            "SELECT calendar_key FROM time_entries WHERE calendar_key != '' AND work_date >= ? AND work_date <= ?",
            (start, end),
        ) as cur:
            logged = {row["calendar_key"] for row in await cur.fetchall()}
        async with self._db.execute("SELECT draft_key FROM time_calendar_drops") as cur:
            dropped = {row["draft_key"] for row in await cur.fetchall()}
        return logged | dropped

    async def _suggest_draft(self, title: str) -> dict:
        """One accepted title teaches the next meeting with the same name."""
        empty = {
            "project_slug": "", "subproject_slug": "", "task_slug": "",
            "time_code": "", "time_code_name": "", "picked": "",
        }
        codes = {code["slug"]: code for code in await self._codes()}
        known: set[str] | None = None
        if self._projects is not None:
            known = {row["slug"] for row in await self._project_rows()}
        title_key = _title_key(title)
        remembered = None
        if title_key:
            async with self._db.execute(
                "SELECT project_slug, subproject_slug, task_slug, time_code "
                "FROM time_calendar_memory WHERE title_key = ?",
                (title_key,),
            ) as cur:
                remembered = await cur.fetchone()
        if remembered is not None:
            code = codes.get(remembered["time_code"])
            slugs = [
                remembered["project_slug"], remembered["subproject_slug"], remembered["task_slug"],
            ]
            missing = known is not None and any(slug and slug not in known for slug in slugs)
            if code is not None and code["active"] and not missing:
                return {
                    "project_slug": remembered["project_slug"],
                    "subproject_slug": remembered["subproject_slug"],
                    "task_slug": remembered["task_slug"],
                    "time_code": code["slug"],
                    "time_code_name": code["name"],
                    "picked": "title",
                }
        schedule = await self.get_schedule()
        if schedule["time_code"] and schedule["time_code"] in codes:
            return {
                "project_slug": schedule["project_slug"],
                "subproject_slug": schedule["subproject_slug"],
                "task_slug": schedule["task_slug"],
                "time_code": schedule["time_code"],
                "time_code_name": schedule.get("time_code_name") or codes[schedule["time_code"]]["name"],
                "picked": "schedule",
            }
        return empty

    async def _remember_title(
        self, title: str, *, project_slug: str, subproject_slug: str, task_slug: str, time_code: str,
    ) -> None:
        title_key = _title_key(title)
        if not title_key:
            return
        await self._db.execute(
            "INSERT INTO time_calendar_memory ("
            "title_key, project_slug, subproject_slug, task_slug, time_code, updated_at"
            ") VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(title_key) DO UPDATE SET project_slug = excluded.project_slug, "
            "subproject_slug = excluded.subproject_slug, task_slug = excluded.task_slug, "
            "time_code = excluded.time_code, updated_at = excluded.updated_at",
            (title_key, project_slug, subproject_slug, task_slug, time_code, self._stamp()),
        )
        await self._db.commit()

    async def fill(self, *, start: str | None = None, end: str | None = None, year: int | None = None) -> dict:
        """Log the normal day, and holiday time, on each open working day in the range.

        A locked day is counted and left locked. A day that already has the
        covering time is skipped. A failure on one day is recorded and the
        next day still runs. Nothing is written for a day that failed.
        """
        start_day, end_day = self._fill_bounds(start, end, year)
        settings = await self.settings()
        schedule = await self.get_schedule()
        calendar = self._calendar_by_id(settings["holiday_calendar"]) if settings["holiday_calendar"] else None
        has_schedule = bool(schedule["time_code"])
        if has_schedule:
            code = await self._require_code(schedule["time_code"], active_only=True)
            await self._assignment(
                schedule["project_slug"], schedule["subproject_slug"], schedule["task_slug"], code,
            )
        holiday_code = None
        if calendar is not None:
            holiday_code = await self._require_code(calendar["holiday_code"], active_only=True)
            if holiday_code["requires_project"]:
                raise TimeError(
                    "time_holiday_code",
                    f"Time code {holiday_code['slug']} needs a project, so it cannot fill a holiday.",
                )
        working = set(settings["working_weekdays"])
        default_minutes = int(settings["minutes_per_day"])
        day_targets = await self._day_targets()
        cover = set(self._config()["policy"]["year_cover_kinds"])
        kind_of = {item["slug"]: item["kind"] for item in await self._codes()}
        locked_dates = await self._locked_dates(start_day.isoformat(), end_day.isoformat())
        existing = await self._cover_by_day(start_day.isoformat(), end_day.isoformat(), cover, kind_of)
        holidays = await self._holidays_between(start_day, end_day)
        if holiday_code is None and holidays:
            holiday_code = await self._require_code("holiday", active_only=True)
            if holiday_code["requires_project"]:
                raise TimeError(
                    "time_holiday_code",
                    f"Time code {holiday_code['slug']} needs a project, so it cannot fill a holiday.",
                )
        counts = _fill_counts()
        cursor = start_day
        saw_open_workday = False
        while cursor <= end_day:
            iso = cursor.isoformat()
            cursor += timedelta(days=1)
            weekday = WEEKDAYS[date.fromisoformat(iso).weekday()]
            if weekday not in working:
                continue
            day_minutes = _target_minutes(weekday, default_minutes, day_targets)
            if iso in locked_dates:
                counts["locked"] += 1
                continue
            saw_open_workday = True
            holiday = holidays.get(iso)
            holiday_minutes = None if holiday is None else (
                day_minutes if holiday["minutes"] is None else int(holiday["minutes"])
            )
            schedule_minutes = None
            if has_schedule:
                if weekday in day_targets:
                    schedule_minutes = day_minutes
                else:
                    schedule_minutes = (
                        default_minutes if schedule["minutes"] is None else int(schedule["minutes"])
                    )
            holiday_need, work_need = fill_day_targets(
                day_minutes, existing.get(iso, 0), holiday_minutes, schedule_minutes,
            )
            if holiday_need == 0 and work_need == 0:
                if holiday is None and not has_schedule:
                    counts["unscheduled"] += 1
                else:
                    counts["skipped"] += 1
                continue
            if not has_schedule and (
                holiday is None or (holiday_minutes is not None and holiday_minutes < day_minutes)
            ):
                counts["unscheduled"] += 1
            if holiday_need > 0 and holiday_code is not None:
                try:
                    await self.log_entry(
                        work_date=iso, minutes=holiday_need, time_code=holiday_code["slug"],
                        project_slug="", source="schedule",
                    )
                except TimeError as exc:
                    counts["failed_items"].append({"date": iso, "error": exc.code, "message": str(exc)})
                else:
                    counts["created"] += 1
                    counts["holiday_entries"] += 1
                    counts["minutes"] += holiday_need
            if work_need > 0 and has_schedule:
                try:
                    await self.log_entry(
                        work_date=iso, minutes=work_need, time_code=schedule["time_code"],
                        project_slug=schedule["project_slug"],
                        subproject_slug=schedule["subproject_slug"],
                        task_slug=schedule["task_slug"],
                        source="schedule",
                    )
                except TimeError as exc:
                    counts["failed_items"].append({"date": iso, "error": exc.code, "message": str(exc)})
                else:
                    counts["created"] += 1
                    counts["work_entries"] += 1
                    counts["minutes"] += work_need
        if (
            not has_schedule and calendar is None and saw_open_workday
            and counts["created"] == 0 and not counts["failed_items"]
        ):
            raise TimeError(
                "time_schedule_empty",
                "Set a normal day, or a holiday calendar, before filling time.",
            )
        result = _fill_result(counts)
        self._emit(
            "time_filled",
            f"Filled {result['created']} time entries ({result['minutes']} minutes)",
            {"start": start_day.isoformat(), "end": end_day.isoformat(), **{k: result[k] for k in (
                "created", "skipped", "locked", "unscheduled", "minutes",
            )}, "failed": result["failed"]["total"]},
        )
        return result

    async def copy_previous_week(self, anchor: str) -> dict:
        """Copy the previous week's entries seven days forward.

        A locked day, a day that already has entries, and a working day that
        is a holiday are left as they are. Each copied row goes through
        ``log_entry``.
        """
        settings = await self.settings()
        day = parse_date(anchor)
        start, end = week_bounds(day, settings["week_starts_on"])
        previous_start = start - timedelta(days=7)
        previous_end = end - timedelta(days=7)
        source_entries = await self._entries_between(previous_start.isoformat(), previous_end.isoformat())
        by_source: dict[str, list[dict]] = {}
        for entry in source_entries:
            by_source.setdefault(entry["work_date"], []).append(entry)
        locked_dates = await self._locked_dates(start.isoformat(), end.isoformat())
        occupied = await self._dates_with_entries(start.isoformat(), end.isoformat())
        holidays = await self._holidays_between(start, end)
        working = set(settings["working_weekdays"])
        counts = _fill_counts()
        for offset in range(7):
            source_day = (previous_start + timedelta(days=offset)).isoformat()
            dest = (start + timedelta(days=offset)).isoformat()
            rows = by_source.get(source_day) or []
            if not rows:
                continue
            weekday = WEEKDAYS[date.fromisoformat(dest).weekday()]
            if dest in locked_dates:
                counts["locked"] += 1
                continue
            if dest in occupied or (weekday in working and dest in holidays):
                counts["skipped"] += 1
                continue
            for entry in rows:
                try:
                    await self.log_entry(
                        work_date=dest,
                        minutes=int(entry["minutes"]),
                        time_code=entry["time_code"],
                        project_slug=entry["project_slug"],
                        subproject_slug=entry["subproject_slug"],
                        task_slug=entry["task_slug"],
                        note=entry["note"],
                        billable=bool(entry["billable"]),
                        bill_rate=entry["bill_rate_override"] or None,
                        cost_rate=entry["cost_rate_override"] or None,
                        source="copy",
                    )
                    counts["created"] += 1
                    counts["work_entries"] += 1
                    counts["minutes"] += int(entry["minutes"])
                except TimeError as exc:
                    counts["failed_items"].append({"date": dest, "error": exc.code, "message": str(exc)})
        result = _fill_result(counts)
        self._emit(
            "time_week_copied",
            f"Copied {result['created']} entries into the week of {start.isoformat()}",
            {"week_start": start.isoformat(), "created": result["created"],
             "skipped": result["skipped"], "locked": result["locked"],
             "failed": result["failed"]["total"]},
        )
        return result

    def _calendar_by_id(self, calendar_id: str) -> dict | None:
        for calendar in self._config()["calendars"]:
            if calendar["id"] == calendar_id:
                return calendar
        return None

    def _fill_bounds(self, start: str | None, end: str | None, year: int | None) -> tuple[date, date]:
        if year is not None and (start or end):
            raise TimeError("time_fill_range", "Give a year, or a start and an end, not both.")
        if year is not None:
            chosen = self._calendar_year(int(year))
            start_day = date(chosen, 1, 1)
            end_day = date(chosen, 12, 31)
        else:
            if not start or not end:
                raise TimeError("time_fill_range", "Give a start and an end, or a year.")
            start_day = parse_date(start)
            end_day = parse_date(end)
        if end_day < start_day:
            raise TimeError("time_date_invalid", "The end date is before the start date.")
        span = (end_day - start_day).days + 1
        cap = int(self._config()["policy"]["max_report_days"])
        if span > cap:
            raise TimeError("time_fill_range", f"A fill covers at most {cap} days.")
        return start_day, end_day

    def _optional_minutes(
        self, *, hours: str | None, minutes: int | None, blank_means_whole_day: bool,
    ) -> int | None:
        """Blank means the whole scheduled day when ``blank_means_whole_day`` is set."""
        policy = self._config()["policy"]
        if minutes is not None and not (isinstance(hours, str) and hours.strip()):
            try:
                counted = int(minutes)
            except (TypeError, ValueError) as exc:
                raise TimeError("time_hours_invalid", "Minutes must be a whole number.") from exc
            if counted <= 0:
                raise TimeError("time_hours_empty", "Enter a duration.")
            if counted > policy["max_minutes_per_entry"]:
                raise TimeError(
                    "time_hours_too_long",
                    f"One entry can be at most {format_hours(policy['max_minutes_per_entry'])} hours.",
                )
            return counted
        text = "" if hours is None else str(hours).strip()
        if text == "":
            if blank_means_whole_day:
                return None
            raise TimeError("time_hours_empty", "Enter a duration.")
        return parse_duration(
            text, increment=policy["minute_increment"], max_minutes=policy["max_minutes_per_entry"],
        )

    async def _merged_holidays(self, year: int) -> dict:
        settings = await self.settings()
        working = set(settings["working_weekdays"])
        generated: dict[str, dict] = {}
        calendar = self._calendar_by_id(settings["holiday_calendar"]) if settings["holiday_calendar"] else None
        if calendar is not None:
            for item in expand_calendar(calendar, year):
                generated[item["date"]] = item
        start, end = f"{year:04d}-01-01", f"{year:04d}-12-31"
        async with self._db.execute(
            "SELECT holiday_date, name, minutes FROM time_holidays "
            "WHERE holiday_date >= ? AND holiday_date <= ?",
            (start, end),
        ) as cur:
            custom_rows = await cur.fetchall()
        async with self._db.execute(
            "SELECT holiday_date FROM time_holiday_skips WHERE holiday_date >= ? AND holiday_date <= ?",
            (start, end),
        ) as cur:
            skipped = {row["holiday_date"] for row in await cur.fetchall()}
        custom = {row["holiday_date"]: row for row in custom_rows}
        items = []
        for iso in sorted(set(generated) | set(custom)):
            if iso in skipped and iso not in custom:
                continue
            weekday = WEEKDAYS[date.fromisoformat(iso).weekday()]
            if iso in custom:
                row = custom[iso]
                minutes = row["minutes"]
                items.append({
                    "date": iso,
                    "name": row["name"],
                    "names": {},
                    "source": "custom",
                    "minutes": minutes,
                    "hours": format_hours(int(minutes)) if minutes is not None else "",
                    "on_working_day": weekday in working,
                })
                continue
            gen = generated[iso]
            minutes = gen.get("minutes")
            items.append({
                "date": iso,
                "name": gen["name"],
                "names": dict(gen["names"]),
                "source": "calendar",
                "minutes": minutes,
                "hours": format_hours(int(minutes)) if minutes is not None else "",
                "on_working_day": weekday in working,
            })
        return {"items": items, "total": len(items), "has_more": False, "year": year}

    async def _generated_holiday_dates(self, year: int) -> dict[str, str]:
        settings = await self.settings()
        calendar = self._calendar_by_id(settings["holiday_calendar"]) if settings["holiday_calendar"] else None
        if calendar is None:
            return {}
        return {item["date"]: item["name"] for item in expand_calendar(calendar, year)}

    async def _holidays_between(self, start: date, end: date) -> dict[str, dict]:
        found: dict[str, dict] = {}
        for year in range(start.year, end.year + 1):
            for item in (await self._merged_holidays(year))["items"]:
                if start.isoformat() <= item["date"] <= end.isoformat():
                    found[item["date"]] = item
        return found

    async def _schedule_out(self, row) -> dict:
        code = None
        try:
            code = await self._require_code(row["time_code"], active_only=False)
        except TimeError:
            code = None
        project_title = ""
        subproject_title = ""
        task_title = ""
        if code is not None:
            try:
                assignment = await self._assignment(
                    row["project_slug"], row["subproject_slug"], row["task_slug"], code,
                )
            except TimeError:
                assignment = None
            if assignment is not None:
                project_title = assignment["project_title"]
                subproject_title = assignment["subproject_title"]
                task_title = assignment["task_title"]
        minutes = row["minutes"]
        return {
            "project_slug": row["project_slug"] or "",
            "project_title": project_title,
            "subproject_slug": row["subproject_slug"] or "",
            "subproject_title": subproject_title,
            "task_slug": row["task_slug"] or "",
            "task_title": task_title,
            "time_code": row["time_code"] or "",
            "time_code_name": code["name"] if code is not None else "",
            "minutes": minutes,
            "hours": format_hours(int(minutes)) if minutes is not None else "",
        }

    async def _locked_dates(self, start: str, end: str) -> set[str]:
        async with self._db.execute(
            "SELECT week_start FROM time_weeks WHERE status = 'submitted'"
        ) as cur:
            weeks = [parse_date(row["week_start"]) for row in await cur.fetchall()]
        locked: set[str] = set()
        cursor = parse_date(start)
        last = parse_date(end)
        while cursor <= last:
            for week_start in weeks:
                if week_start <= cursor <= week_start + timedelta(days=6):
                    locked.add(cursor.isoformat())
                    break
            cursor += timedelta(days=1)
        return locked

    async def _cover_by_day(
        self, start: str, end: str, cover: set[str], kind_of: dict[str, str],
    ) -> dict[str, int]:
        totals: dict[str, int] = {}
        for entry in await self._entries_between(start, end):
            if kind_of.get(entry["time_code"]) not in cover:
                continue
            totals[entry["work_date"]] = totals.get(entry["work_date"], 0) + int(entry["minutes"])
        return totals

    async def _dates_with_entries(self, start: str, end: str) -> set[str]:
        return {entry["work_date"] for entry in await self._entries_between(start, end)}

    def _calendar_year(self, year: int | None) -> int:
        chosen = parse_date(self._today()).year if year is None else int(year)
        if chosen < 1 or chosen > 9999:
            raise TimeError("time_date_invalid", "Year must be a real calendar year.")
        return chosen

    async def _holiday_map(self, year: int) -> dict[str, str]:
        listed = await self.list_holidays(year)
        return {item["date"]: item["name"] for item in listed["items"]}

    async def _put_setting(self, key: str, value: str) -> None:
        await self._db.execute(
            "INSERT INTO time_settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )

    # ── budgets ──

    async def list_budgets(self, start: str | None = None, end: str | None = None) -> dict:
        """Budgets whose window overlaps ``[start, end]``.

        Every match is returned. ``spent_minutes`` is the whole budget
        period, not only the overlap. ``total`` is that match count.
        """
        if start or end:
            start_day = parse_date(start or end or "")
            end_day = parse_date(end or start or "")
        else:
            start_day = end_day = parse_date(self._today())
        if end_day < start_day:
            raise TimeError("time_date_invalid", "The end date is before the start date.")
        policy = self._config()["policy"]
        async with self._db.execute(
            """SELECT * FROM time_budgets
               WHERE period_end >= ? AND period_start <= ?
               ORDER BY period_start, project_slug, id""",
            (start_day.isoformat(), end_day.isoformat()),
        ) as cur:
            rows = await cur.fetchall()
        items = [await self._budget_public(row) for row in rows]
        return {
            "items": items,
            "total": len(items),
            "has_more": False,
            "counts_kinds": list(policy["budget_count_kinds"]),
        }

    async def save_budget(
        self, *, period: str, date: str | None = None, start: str | None = None,
        end: str | None = None, project_slug: str = "", hours: str | None = None,
        minutes: int | None = None, note: str = "",
    ) -> dict:
        """Create or replace the budget for this period and project."""
        policy = self._config()["policy"]
        window = await self._budget_window(
            period=period, date=date, start=start, end=end, project_slug=project_slug,
        )
        counted = _budget_minutes(hours, minutes, policy)
        text = (note or "").strip()
        if len(text) > policy["note_max"]:
            raise TimeError(
                "time_note_too_long",
                f"A note can be at most {policy['note_max']} characters.",
            )
        now = self._stamp()
        await self._db.execute(
            """INSERT INTO time_budgets (
                   period, period_start, period_end, project_slug, project_title,
                   minutes, note, created_at, updated_at
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(period, period_start, period_end, project_slug) DO UPDATE SET
                   project_title = excluded.project_title,
                   minutes = excluded.minutes,
                   note = excluded.note,
                   updated_at = excluded.updated_at""",
            (
                window["period"], window["period_start"], window["period_end"],
                window["project_slug"], window["project_title"],
                counted, text, now, now,
            ),
        )
        await self._db.commit()
        row = await self._budget_by_key(
            window["period"], window["period_start"], window["period_end"], window["project_slug"],
        )
        public = await self._budget_public(row)
        self._emit(
            "time_budget_saved",
            f"Set a {public['period']} time budget of {public['hours']}h"
            + (f" on {public['project_slug']}" if public["project_slug"] else ""),
            {
                "id": public["id"], "period": public["period"],
                "period_start": public["period_start"], "period_end": public["period_end"],
                "project": public["project_slug"], "minutes": public["minutes"],
            },
        )
        warnings = []
        if public["spent_minutes"] > public["minutes"]:
            warnings.append(_budget_over_warning(
                public["project_title"], public["period_start"], public["period_end"],
                public["minutes"], public["spent_minutes"],
            ))
        return {"budget": public, "warnings": warnings}

    async def delete_budget(self, budget_id: int) -> dict:
        row = await self._budget_by_id(budget_id)
        if row is None:
            raise TimeError("time_budget_not_found", f"No time budget has id {budget_id}.")
        await self._db.execute("DELETE FROM time_budgets WHERE id = ?", (int(row["id"]),))
        await self._db.commit()
        self._emit(
            "time_budget_deleted",
            f"Removed time budget {row['id']}",
            {"id": int(row["id"]), "period": row["period"], "project": row["project_slug"]},
            importance="low",
        )
        return {"ok": True, "id": int(row["id"])}

    async def remove_budget(
        self, *, period: str, date: str | None = None, start: str | None = None,
        end: str | None = None, project_slug: str = "",
    ) -> dict:
        """Delete the one budget for this period and project."""
        window = await self._budget_window(
            period=period, date=date, start=start, end=end, project_slug=project_slug,
        )
        row = await self._budget_by_key(
            window["period"], window["period_start"], window["period_end"], window["project_slug"],
        )
        if row is None:
            who = window["project_slug"] or "all work"
            raise TimeError(
                "time_budget_not_found",
                f"No {window['period']} budget for {who} covering "
                f"{window['period_start']} to {window['period_end']}.",
            )
        return await self.delete_budget(int(row["id"]))

    async def _budget_window(
        self, *, period: str, date: str | None, start: str | None, end: str | None,
        project_slug: str,
    ) -> dict:
        policy = self._config()["policy"]
        settings = await self.settings()
        anchor = parse_date(date) if date else None
        if anchor is None and period != "custom":
            anchor = parse_date(self._today())
        bounds = period_bounds(
            period,
            anchor=anchor,
            start=parse_date(start) if start else None,
            end=parse_date(end) if end else None,
            week_starts_on=settings["week_starts_on"],
            allowed=policy["budget_periods"],
            max_days=policy["max_budget_days"],
        )
        slug, title = await self._budget_project(project_slug)
        return {
            "period": period,
            "period_start": bounds[0].isoformat(),
            "period_end": bounds[1].isoformat(),
            "project_slug": slug,
            "project_title": title,
        }

    async def _budget_project(self, ref: str) -> tuple[str, str]:
        """The project the user named. A sub-project stays a sub-project."""
        ref = (ref or "").strip()
        if not ref:
            return "", ""
        rows = await self._project_rows()
        match = _match_named(
            rows, ref, unknown="time_project_unknown", ambiguous="time_project_ambiguous",
        )
        slug = str(match.get("slug") or "")
        return slug, str(match.get("title") or slug)

    async def _budget_by_id(self, budget_id: int):
        try:
            wanted = int(budget_id)
        except (TypeError, ValueError) as exc:
            raise TimeError("time_budget_not_found", "Budget id must be a whole number.") from exc
        async with self._db.execute("SELECT * FROM time_budgets WHERE id = ?", (wanted,)) as cur:
            return await cur.fetchone()

    async def _budget_by_key(self, period: str, start: str, end: str, project_slug: str):
        async with self._db.execute(
            """SELECT * FROM time_budgets
               WHERE period = ? AND period_start = ? AND period_end = ? AND project_slug = ?""",
            (period, start, end, project_slug),
        ) as cur:
            return await cur.fetchone()

    async def _budget_public(self, row) -> dict:
        policy = self._config()["policy"]
        project_slug = row["project_slug"] or ""
        title = await self._budget_title(project_slug, row["project_title"] or "")
        spent = await self._spent_minutes(
            row["period_start"], row["period_end"], project_slug,
            policy["budget_count_kinds"], None,
        )
        minutes = int(row["minutes"])
        remaining = minutes - spent
        over = max(0, spent - minutes)
        return {
            "id": int(row["id"]),
            "period": row["period"],
            "period_start": row["period_start"],
            "period_end": row["period_end"],
            "project_slug": project_slug,
            "project_title": title,
            "minutes": minutes,
            "hours": format_hours(minutes),
            "spent_minutes": spent,
            "spent_hours": format_hours(spent),
            "remaining_minutes": remaining,
            "remaining_hours": format_hours(remaining),
            "over_minutes": over,
            "over_hours": format_hours(over),
            "note": row["note"] or "",
        }

    async def _budget_title(self, slug: str, stored: str) -> str:
        if not slug:
            return ""
        try:
            rows = await self._project_rows()
        except TimeError:
            return stored or slug
        for row in rows:
            if row.get("slug") == slug:
                return str(row.get("title") or stored or slug)
        return stored or slug

    async def _spent_minutes(
        self, start: str, end: str, project_slug: str, kinds: list[str],
        exclude_id: int | None,
    ) -> int:
        if not kinds:
            return 0
        marks = ", ".join("?" for _ in kinds)
        sql = (
            "SELECT COALESCE(SUM(e.minutes), 0) AS n FROM time_entries e "
            "JOIN time_codes c ON c.slug = e.time_code "
            f"WHERE e.work_date >= ? AND e.work_date <= ? AND c.kind IN ({marks})"
        )
        args: list = [start, end, *kinds]
        if project_slug:
            sql += " AND (e.project_slug = ? OR e.subproject_slug = ?)"
            args.extend([project_slug, project_slug])
        if exclude_id is not None:
            sql += " AND e.id != ?"
            args.append(exclude_id)
        async with self._db.execute(sql, args) as cur:
            row = await cur.fetchone()
        return int(row["n"])

    async def _budget_warnings(
        self, work_date: str, project_slug: str, subproject_slug: str,
        minutes: int, exclude_id: int | None,
    ) -> list[dict]:
        policy = self._config()["policy"]
        async with self._db.execute(
            """SELECT * FROM time_budgets
               WHERE period_end >= ? AND period_start <= ?""",
            (work_date, work_date),
        ) as cur:
            rows = await cur.fetchall()
        warnings = []
        targets = {project_slug, subproject_slug} - {""}
        for row in rows:
            budget_project = row["project_slug"] or ""
            if budget_project and budget_project not in targets:
                continue
            spent = await self._spent_minutes(
                row["period_start"], row["period_end"], budget_project,
                policy["budget_count_kinds"], exclude_id,
            )
            total = spent + minutes
            if total > int(row["minutes"]):
                title = await self._budget_title(budget_project, row["project_title"] or "")
                warnings.append(_budget_over_warning(
                    title, row["period_start"], row["period_end"], int(row["minutes"]), total,
                ))
        return warnings

    def _emit(
        self, action: str, summary: str, details: dict,
        importance: str = "medium", category: str = "user",
    ) -> None:
        logger = self._activity
        if logger is None:
            return
        try:
            logger.log(
                category=category, action=action, summary=summary,
                details=details, importance=importance,
            )
            record = getattr(logger, "record_user_activity", None)
            if record is not None:
                record("api")
        except Exception:
            log.warning("time activity %s failed", action, exc_info=True)


def _stored_code_budget(minutes, period) -> tuple[int | None, str]:
    name = str(period or "")
    if minutes is None or not name:
        return None, ""
    return int(minutes), name


def _day_minutes(text: str, policy: dict) -> int:
    """A working-day length. ``7.5`` is allowed. Zero and more than 24 hours are not."""
    try:
        minutes = parse_duration(
            text, increment=int(policy["minute_increment"]), max_minutes=24 * 60,
        )
    except TimeError as exc:
        if exc.code == "time_hours_too_long":
            raise TimeError("time_hours_invalid", "A working day is at most 24 hours.") from exc
        raise
    return minutes


def _day_length(stored: str | None, policy: dict) -> tuple[int, str]:
    if not stored:
        minutes = int(policy["hours_per_day"]) * 60
        return minutes, format_hours(minutes)
    minutes = _day_minutes(stored, policy)
    return minutes, format_hours(minutes)


def _empty_schedule() -> dict:
    return {
        "project_slug": "",
        "project_title": "",
        "subproject_slug": "",
        "subproject_title": "",
        "task_slug": "",
        "task_title": "",
        "time_code": "",
        "time_code_name": "",
        "minutes": None,
        "hours": "",
    }


def _fill_counts() -> dict:
    return {
        "created": 0,
        "skipped": 0,
        "locked": 0,
        "unscheduled": 0,
        "empty": 0,
        "holiday_entries": 0,
        "work_entries": 0,
        "minutes": 0,
        "failed_items": [],
    }


def _fill_result(counts: dict) -> dict:
    failed = counts["failed_items"]
    return {
        "created": counts["created"],
        "skipped": counts["skipped"],
        "locked": counts["locked"],
        "unscheduled": counts["unscheduled"],
        "empty": counts["empty"],
        "holiday_entries": counts["holiday_entries"],
        "work_entries": counts["work_entries"],
        "minutes": counts["minutes"],
        "failed": {"items": failed, "total": len(failed), "has_more": False},
    }


def _target_minutes(weekday: str, default_minutes: int, overrides: dict[str, int]) -> int:
    """A saved weekday length replaces hours per day. A missing weekday does not."""
    if weekday in overrides:
        return int(overrides[weekday])
    return int(default_minutes)


def _title_key(title: str) -> str:
    return " ".join(title.casefold().split())[:200]


def _draft_key(event: dict) -> str:
    event_id = str(event.get("event_id") or "").strip()
    if not event_id:
        return ""
    occurrence = str(event.get("occurrence_key") or event.get("start") or "").strip()
    return f"{event_id}|{occurrence}"


def _draft_skipped(event: dict, rules: dict) -> bool:
    if str(event.get("status") or "") == "cancelled":
        return True
    if event.get("all_day") and not rules["include_all_day"]:
        return True
    category = str(event.get("category") or "").strip().casefold()
    return category in set(rules["skip_categories"])


def _event_local_date(start: str) -> str | None:
    try:
        parsed = datetime.fromisoformat(start)
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        return None
    return to_local(parsed).date().isoformat()


def _event_minutes(start: str, end: str) -> int | None:
    try:
        began = datetime.fromisoformat(start)
        ended = datetime.fromisoformat(end)
    except (TypeError, ValueError):
        return None
    if began.tzinfo is None or ended.tzinfo is None:
        return None
    counted = int((ended - began).total_seconds() // 60)
    if counted <= 0:
        return None
    return counted


def _reminder_summary(week: str, count: int) -> str:
    noun = "day" if count == 1 else "days"
    if week == "previous":
        return f"Last week still has {count} short working {noun}."
    return f"This week still has {count} short working {noun}."


def _week_coverage(
    days: list[str],
    entries: list[dict],
    working_weekdays: list[str],
    minutes_per_day: int,
    holiday_names: dict[str, str],
    cover_kinds: set[str],
    kind_of: dict[str, str],
    day_targets: dict[str, int] | None = None,
) -> dict:
    """How many working days in this week still need covering time."""
    working = set(working_weekdays)
    overrides = day_targets or {}
    by_day: dict[str, int] = {}
    for entry in entries:
        if kind_of.get(entry["time_code"]) not in cover_kinds:
            continue
        by_day[entry["work_date"]] = by_day.get(entry["work_date"], 0) + int(entry["minutes"])
    scheduled = 0
    covered = 0
    short = []
    for iso in days:
        weekday = WEEKDAYS[date.fromisoformat(iso).weekday()]
        if weekday not in working:
            continue
        target = _target_minutes(weekday, minutes_per_day, overrides)
        scheduled += 1
        got = by_day.get(iso, 0)
        if got >= target:
            covered += 1
            continue
        short.append({
            "date": iso,
            "weekday": weekday,
            "holiday": holiday_names.get(iso, ""),
            "minutes": got,
            "hours": format_hours(got),
            "short_minutes": target - got,
            "short_hours": format_hours(target - got),
        })
    return {
        "scheduled_days": scheduled,
        "covered_days": covered,
        "short_days": len(short),
        "short": {"items": short, "total": len(short), "has_more": False},
    }


def _stored_weekdays(stored: str | None, policy: dict) -> list[str]:
    if not stored:
        return list(policy["working_weekdays"])
    return normalize_weekdays([part.strip() for part in stored.split(",") if part.strip()])


def _hour_words(minutes: int) -> str:
    """``1 hour`` or ``80 hours``. ``format_hours`` supplies the number."""
    text = format_hours(int(minutes))
    unit = "hour" if text == "1" else "hours"
    return f"{text} {unit}"


def _code_budget_fields(minutes, period) -> dict:
    stored, name = _stored_code_budget(minutes, period)
    if stored is None:
        return {"budget_minutes": None, "budget_hours": "", "budget_period": ""}
    return {
        "budget_minutes": stored,
        "budget_hours": format_hours(stored),
        "budget_period": name,
    }


def _budget_minutes(hours: str | None, minutes: int | None, policy: dict) -> int:
    """Hours the user plans to spend. Zero is a budget of nothing."""
    has_hours = hours is not None and str(hours).strip() != ""
    has_minutes = minutes is not None
    if has_hours and has_minutes:
        raise TimeError("time_budget_both", "Pass hours or minutes, not both.")
    cap = int(policy["max_budget_minutes"])
    if minutes is not None:
        try:
            counted = int(minutes)
        except (TypeError, ValueError) as exc:
            raise TimeError("time_hours_invalid", "Minutes must be a whole number.") from exc
        if counted < 0:
            raise TimeError("time_hours_invalid", "A budget cannot be negative.")
        if counted > cap:
            raise TimeError(
                "time_hours_too_long",
                f"A budget can be at most {format_hours(cap)} hours ({cap} minutes).",
            )
        return counted
    if not has_hours:
        raise TimeError("time_hours_empty", "Enter the budget in hours.")
    text = str(hours).strip().casefold().replace(" ", "")
    if text in {"0", "0.0", "0,0", "0h", "0m", "0:00"}:
        return 0
    return parse_duration(text, increment=int(policy["minute_increment"]), max_minutes=cap)


def _budget_over_warning(title: str, start: str, end: str, budget: int, total: int) -> dict:
    who = title or "All counted work"
    return {
        "code": "time_budget_exceeded",
        "message": (
            f"{who} ({start} to {end}) is budgeted {format_hours(budget)} hours. "
            f"Counted time would reach {format_hours(total)}."
        ),
    }


def _optional_rate(value: str | None, policy: dict, _side: str) -> str | None:
    if value is None:
        return None
    if str(value).strip() == "":
        return None
    return parse_rate(str(value), decimals=policy["rate_decimals"], rounding=policy["rounding"])


def _parse_stamp(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed


def _public_entry(composed: dict) -> dict:
    return {key: value for key, value in composed.items() if key != "warnings"}


def _totals(entries: list[dict], policy: dict) -> dict:
    by_day: dict[str, dict] = {}
    billable = 0
    for entry in entries:
        bucket = by_day.setdefault(entry["work_date"], {"minutes": 0, "billable_minutes": 0})
        bucket["minutes"] += entry["minutes"]
        if entry["billable"]:
            bucket["billable_minutes"] += entry["minutes"]
            billable += entry["minutes"]
    return {
        "minutes": sum(entry["minutes"] for entry in entries),
        "billable_minutes": billable,
        "by_day": by_day,
        "bill_amount_by_currency": sum_money(
            [(entry["currency"], entry["bill_amount"]) for entry in entries],
            policy["amount_decimals"], policy["rounding"],
        ),
        "cost_amount_by_currency": sum_money(
            [(entry["currency"], entry["cost_amount"]) for entry in entries],
            policy["amount_decimals"], policy["rounding"],
        ),
    }


def _grid_rows(entries: list[dict], policy: dict) -> list[dict]:
    grouped: dict[tuple, dict] = {}
    for entry in entries:
        key = (
            entry["project_slug"], entry["subproject_slug"],
            entry["task_slug"], entry["time_code"],
        )
        row = grouped.get(key)
        if row is None:
            row = {
                "project_slug": entry["project_slug"],
                "project_title": entry["project_title"],
                "subproject_slug": entry["subproject_slug"],
                "subproject_title": entry["subproject_title"],
                "task_slug": entry["task_slug"],
                "task_title": entry["task_title"],
                "time_code": entry["time_code"],
                "time_code_name": entry["time_code_name"],
                "billable": entry["billable"],
                "cells": {},
                "minutes": 0,
            }
            grouped[key] = row
        cell = row["cells"].setdefault(entry["work_date"], {
            "minutes": 0, "entry_ids": [], "bill_amount_by_currency": {},
        })
        cell["minutes"] += entry["minutes"]
        cell["entry_ids"].append(entry["id"])
        cell["bill_amount_by_currency"] = sum_money(
            [*cell["bill_amount_by_currency"].items(), (entry["currency"], entry["bill_amount"])],
            policy["amount_decimals"], policy["rounding"],
        )
        row["minutes"] += entry["minutes"]
    return sorted(
        grouped.values(),
        key=lambda row: (
            row["project_title"].casefold(), row["subproject_title"].casefold(),
            row["task_title"].casefold(), row["time_code"],
        ),
    )


def _rollup(entries: list[dict], policy: dict) -> dict:
    projects: dict[str, dict] = {}
    for entry in entries:
        slug = entry["project_slug"]
        bucket = projects.setdefault(slug, {
            "slug": slug,
            "title": entry["project_title"] or (slug if slug else ""),
            "minutes": 0,
            "direct_minutes": 0,
            "billable_minutes": 0,
            "children": {},
            "_bill": [],
            "_cost": [],
        })
        bucket["minutes"] += entry["minutes"]
        if entry["billable"]:
            bucket["billable_minutes"] += entry["minutes"]
        bucket["_bill"].append((entry["currency"], entry["bill_amount"]))
        bucket["_cost"].append((entry["currency"], entry["cost_amount"]))
        child_slug = entry["subproject_slug"]
        if child_slug:
            child = bucket["children"].setdefault(child_slug, {
                "slug": child_slug,
                "title": entry["subproject_title"] or child_slug,
                "minutes": 0,
                "billable_minutes": 0,
                "_bill": [],
                "_cost": [],
            })
            child["minutes"] += entry["minutes"]
            if entry["billable"]:
                child["billable_minutes"] += entry["minutes"]
            child["_bill"].append((entry["currency"], entry["bill_amount"]))
            child["_cost"].append((entry["currency"], entry["cost_amount"]))
        else:
            bucket["direct_minutes"] += entry["minutes"]
    project_rows = []
    for bucket in projects.values():
        children = []
        for child in bucket["children"].values():
            children.append({
                "slug": child["slug"],
                "title": child["title"],
                "minutes": child["minutes"],
                "billable_minutes": child["billable_minutes"],
                "bill_amount_by_currency": sum_money(child["_bill"], policy["amount_decimals"], policy["rounding"]),
                "cost_amount_by_currency": sum_money(child["_cost"], policy["amount_decimals"], policy["rounding"]),
            })
        project_rows.append({
            "slug": bucket["slug"],
            "title": bucket["title"],
            "minutes": bucket["minutes"],
            "direct_minutes": bucket["direct_minutes"],
            "billable_minutes": bucket["billable_minutes"],
            "bill_amount_by_currency": sum_money(bucket["_bill"], policy["amount_decimals"], policy["rounding"]),
            "cost_amount_by_currency": sum_money(bucket["_cost"], policy["amount_decimals"], policy["rounding"]),
            "children": sorted(children, key=lambda item: item["title"].casefold()),
        })
    codes: dict[str, dict] = {}
    for entry in entries:
        bucket = codes.setdefault(entry["time_code"], {
            "slug": entry["time_code"],
            "name": entry["time_code_name"],
            "minutes": 0,
            "billable_minutes": 0,
            "_bill": [],
            "_cost": [],
        })
        bucket["minutes"] += entry["minutes"]
        if entry["billable"]:
            bucket["billable_minutes"] += entry["minutes"]
        bucket["_bill"].append((entry["currency"], entry["bill_amount"]))
        bucket["_cost"].append((entry["currency"], entry["cost_amount"]))
    code_rows = [{
        "slug": bucket["slug"],
        "name": bucket["name"],
        "minutes": bucket["minutes"],
        "billable_minutes": bucket["billable_minutes"],
        "bill_amount_by_currency": sum_money(bucket["_bill"], policy["amount_decimals"], policy["rounding"]),
        "cost_amount_by_currency": sum_money(bucket["_cost"], policy["amount_decimals"], policy["rounding"]),
    } for bucket in codes.values()]
    return {
        "projects": sorted(project_rows, key=lambda item: (item["slug"] == "", item["title"].casefold())),
        "codes": sorted(code_rows, key=lambda item: item["slug"]),
    }


def _report_rows(entries: list[dict], group_by: str, policy: dict) -> list[dict]:
    grouped: dict[str, dict] = {}
    for entry in entries:
        if group_by == "project":
            key = entry["project_slug"] or ""
            label = entry["project_title"] or (key if key else "")
        elif group_by == "subproject":
            key = entry["subproject_slug"] or entry["project_slug"] or ""
            label = entry["subproject_title"] or entry["project_title"] or (key if key else "")
        elif group_by == "task":
            key = f"{entry['project_slug']}/{entry['subproject_slug']}/{entry['task_slug']}"
            label = entry["task_title"] or entry["subproject_title"] or entry["project_title"] or ""
        elif group_by == "code":
            key = entry["time_code"]
            label = entry["time_code_name"] or key
        else:
            key = entry["work_date"]
            label = key
        bucket = grouped.setdefault(key, {
            "key": key, "label": label, "minutes": 0, "billable_minutes": 0, "_bill": [], "_cost": [],
        })
        bucket["minutes"] += entry["minutes"]
        if entry["billable"]:
            bucket["billable_minutes"] += entry["minutes"]
        bucket["_bill"].append((entry["currency"], entry["bill_amount"]))
        bucket["_cost"].append((entry["currency"], entry["cost_amount"]))
    rows = []
    for bucket in grouped.values():
        rows.append({
            "key": bucket["key"],
            "label": bucket["label"],
            "minutes": bucket["minutes"],
            "hours": format_hours(bucket["minutes"]),
            "billable_minutes": bucket["billable_minutes"],
            "bill_amount_by_currency": sum_money(bucket["_bill"], policy["amount_decimals"], policy["rounding"]),
            "cost_amount_by_currency": sum_money(bucket["_cost"], policy["amount_decimals"], policy["rounding"]),
        })
    return sorted(rows, key=lambda item: (-item["minutes"], item["label"].casefold()))
