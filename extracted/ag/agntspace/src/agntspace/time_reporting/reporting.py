"""Time report engine: filter, group and chart time entries.

Pure functions over the entry dicts ``TimeReportingService._entry_out`` makes.
The HTTP route, the ``time_report`` tool and ``agntspace time report`` all go
through ``build_report`` so the hours the agent quotes and the hours the page
shows come from one place.

Every group and every series bucket is counted over the filtered entries, and
an empty bucket is still a point with zero minutes, so a chart never hides a
week with no time in it.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from agntspace.time_reporting.calc import format_hours, parse_date, sum_money, week_bounds
from agntspace.time_reporting.errors import TimeError

# Report dimensions. Technical identifiers the UI translates, not content rules.
GROUPS = (  # arch:deterministic — report dimension identifiers
    "client", "project", "subproject", "task", "code", "kind", "status", "billable",
    "source", "day", "week", "month",
)
TIME_GROUPS = ("day", "week", "month")
BUCKETS = ("day", "week", "month")
# The key an entry with no project / sub-project / task / kind groups under.
NONE_KEY = "_none"
TEXT_MAX = 200


@dataclass(frozen=True)
class ReportFilter:
    """Which entries a report covers, beyond its dates. Empty means all."""

    clients: tuple[str, ...] = ()
    projects: tuple[str, ...] = ()
    subprojects: tuple[str, ...] = ()
    tasks: tuple[str, ...] = ()
    codes: tuple[str, ...] = ()
    kinds: tuple[str, ...] = ()
    statuses: tuple[str, ...] = ()
    sources: tuple[str, ...] = ()
    billable: bool | None = None
    text: str = ""

    def active(self) -> bool:
        return bool(
            self.clients or self.projects or self.subprojects or self.tasks or self.codes or self.kinds
            or self.statuses or self.sources or self.billable is not None or self.text
        )

    def echo(self) -> dict:
        return {
            "client": list(self.clients),
            "project": list(self.projects),
            "subproject": list(self.subprojects),
            "task": list(self.tasks),
            "code": list(self.codes),
            "kind": list(self.kinds),
            "status": list(self.statuses),
            "source": list(self.sources),
            "billable": self.billable,
            "q": self.text,
        }


def _values(raw: object) -> tuple[str, ...]:
    if raw is None:
        return ()
    items = raw if isinstance(raw, (list, tuple)) else [raw]
    out: list[str] = []
    for item in items:
        for part in str(item).split(","):
            value = part.strip()
            if value and value not in out:
                out.append(value)
    return tuple(out)


def parse_filter(raw: dict | None) -> ReportFilter:
    """Build a filter from route, tool or CLI input. Lists or comma strings."""
    raw = raw or {}
    billable_raw = raw.get("billable")
    if billable_raw is None or billable_raw == "":
        billable = None
    elif isinstance(billable_raw, bool):
        billable = billable_raw
    else:
        text = str(billable_raw).strip().lower()
        if text in ("true", "yes", "1"):
            billable = True
        elif text in ("false", "no", "0"):
            billable = False
        else:
            raise TimeError("time_filter_invalid", "billable must be true or false.")
    text = str(raw.get("q") or raw.get("text") or "").strip()
    if len(text) > TEXT_MAX:
        raise TimeError("time_filter_invalid", f"The search text can be at most {TEXT_MAX} characters.")
    return ReportFilter(
        clients=_values(raw.get("client")),
        projects=_values(raw.get("project")),
        subprojects=_values(raw.get("subproject")),
        tasks=_values(raw.get("task")),
        codes=_values(raw.get("code")),
        kinds=_values(raw.get("kind")),
        statuses=_values(raw.get("status")),
        sources=_values(raw.get("source")),
        billable=billable,
        text=text,
    )


def _project_key(entry: dict) -> str:
    return entry["project_slug"] or NONE_KEY


def _subproject_key(entry: dict) -> str:
    return f"{entry['project_slug']}/{entry['subproject_slug']}" if entry["subproject_slug"] else NONE_KEY


def _task_key(entry: dict) -> str:
    if not entry["task_slug"]:
        return NONE_KEY
    return f"{entry['project_slug']}/{entry['subproject_slug']}/{entry['task_slug']}"


def matches(entry: dict, flt: ReportFilter, kind_of: dict[str, str]) -> bool:
    if flt.clients and (entry.get("client_slug") or NONE_KEY) not in flt.clients:
        return False
    if flt.projects and _project_key(entry) not in flt.projects:
        return False
    if flt.subprojects and _subproject_key(entry) not in flt.subprojects:
        return False
    if flt.tasks and _task_key(entry) not in flt.tasks:
        return False
    if flt.codes and entry["time_code"] not in flt.codes:
        return False
    if flt.kinds and (kind_of.get(entry["time_code"]) or NONE_KEY) not in flt.kinds:
        return False
    if flt.statuses and entry["status"] not in flt.statuses:
        return False
    if flt.sources and entry["source"] not in flt.sources:
        return False
    if flt.billable is not None and bool(entry["billable"]) != flt.billable:
        return False
    if flt.text:
        needle = flt.text.casefold()
        haystack = " ".join(
            str(entry.get(field) or "")
            for field in ("note", "project_title", "subproject_title", "task_title", "time_code_name")
        ).casefold()
        if needle not in haystack:
            return False
    return True


def apply_filter(entries: list[dict], flt: ReportFilter, kind_of: dict[str, str]) -> list[dict]:
    if not flt.active():
        return list(entries)
    return [entry for entry in entries if matches(entry, flt, kind_of)]


def _month_key(day: str) -> str:
    return day[:7]


def _week_key(day: str, week_starts_on: str) -> str:
    return week_bounds(date.fromisoformat(day), week_starts_on)[0].isoformat()


def dimension(entry: dict, group: str, kind_of: dict[str, str], week_starts_on: str) -> tuple[str, str, str]:
    """``(key, label, context)`` of one entry along one dimension.

    ``label`` is empty when the entry has no value there (no project, no task);
    the caller words that in the user's language. ``context`` names the parent
    so a sub-project or task row can be told apart from a namesake.
    """
    if group == "client":
        # Read from the entry's project when the report runs, so a project's
        # client can change and its past hours follow it.
        return entry.get("client_slug") or NONE_KEY, entry.get("client_title") or "", ""
    if group == "project":
        return _project_key(entry), entry["project_title"] or "", ""
    if group == "subproject":
        return _subproject_key(entry), entry["subproject_title"] or "", entry["project_title"] or ""
    if group == "task":
        parent = " › ".join(part for part in (entry["project_title"], entry["subproject_title"]) if part)
        return _task_key(entry), entry["task_title"] or "", parent
    if group == "code":
        return entry["time_code"], entry["time_code_name"] or entry["time_code"], ""
    if group == "kind":
        kind = kind_of.get(entry["time_code"]) or NONE_KEY
        return kind, kind if kind != NONE_KEY else "", ""
    if group == "status":
        return entry["status"] or NONE_KEY, entry["status"] or "", ""
    if group == "billable":
        return ("yes", "yes", "") if entry["billable"] else ("no", "no", "")
    if group == "source":
        return entry["source"] or NONE_KEY, entry["source"] or "", ""
    if group == "day":
        return entry["work_date"], entry["work_date"], ""
    if group == "week":
        key = _week_key(entry["work_date"], week_starts_on)
        return key, key, ""
    if group == "month":
        key = _month_key(entry["work_date"])
        return key, key, ""
    raise TimeError("time_group_invalid", f"Cannot group by {group!r}.")


def _check_group(name: str, *, allow_empty: bool) -> str:
    name = (name or "").strip()
    if not name and allow_empty:
        return ""
    if name not in GROUPS:
        raise TimeError("time_group_invalid", "Group by one of: " + ", ".join(GROUPS) + ".")
    return name


class _Acc:
    __slots__ = ("billable", "bill", "context", "cost", "count", "key", "label", "minutes", "sub")

    def __init__(self, key: str, label: str, context: str) -> None:
        self.key = key
        self.label = label
        self.context = context
        self.minutes = 0
        self.billable = 0
        self.count = 0
        self.bill: list[tuple[str, str]] = []
        self.cost: list[tuple[str, str]] = []
        self.sub: dict[str, _Acc] = {}

    def add(self, entry: dict) -> None:
        self.minutes += entry["minutes"]
        self.count += 1
        if entry["billable"]:
            self.billable += entry["minutes"]
        self.bill.append((entry["currency"], entry["bill_amount"]))
        self.cost.append((entry["currency"], entry["cost_amount"]))

    def out(self, policy: dict, total: int, chronological: bool, sub_chrono: bool) -> dict:
        row = {
            "key": self.key,
            "label": self.label,
            "context": self.context,
            "minutes": self.minutes,
            "hours": format_hours(self.minutes),
            "billable_minutes": self.billable,
            "entries": self.count,
            "share": round(self.minutes / total, 4) if total else 0.0,
            "bill_amount_by_currency": sum_money(self.bill, policy["amount_decimals"], policy["rounding"]),
            "cost_amount_by_currency": sum_money(self.cost, policy["amount_decimals"], policy["rounding"]),
        }
        if self.sub:
            row["children"] = _ordered(
                [child.out(policy, self.minutes, sub_chrono, sub_chrono) for child in self.sub.values()],
                sub_chrono,
            )
        return row


def _ordered(rows: list[dict], chronological: bool) -> list[dict]:
    if chronological:
        return sorted(rows, key=lambda row: row["key"])
    return sorted(rows, key=lambda row: (row["key"] == NONE_KEY, -row["minutes"], row["label"].casefold()))


def group_entries(
    entries: list[dict], group_by: str, then_by: str, *,
    policy: dict, kind_of: dict[str, str], week_starts_on: str,
) -> list[dict]:
    """Rows by ``group_by``, each with ``children`` by ``then_by`` when given."""
    accs: dict[str, _Acc] = {}
    for entry in entries:
        key, label, context = dimension(entry, group_by, kind_of, week_starts_on)
        acc = accs.get(key)
        if acc is None:
            acc = accs[key] = _Acc(key, label, context)
        acc.add(entry)
        if then_by:
            sub_key, sub_label, sub_context = dimension(entry, then_by, kind_of, week_starts_on)
            child = acc.sub.get(sub_key)
            if child is None:
                child = acc.sub[sub_key] = _Acc(sub_key, sub_label, sub_context)
            child.add(entry)
    total = sum(entry["minutes"] for entry in entries)
    chrono = group_by in TIME_GROUPS
    sub_chrono = then_by in TIME_GROUPS
    return _ordered([acc.out(policy, total, chrono, sub_chrono) for acc in accs.values()], chrono)


def choose_bucket(start: date, end: date, requested: str, auto: dict) -> str:
    requested = (requested or "").strip()
    if requested:
        if requested not in BUCKETS:
            raise TimeError("time_bucket_invalid", "bucket must be day, week, or month.")
        return requested
    span = (end - start).days + 1
    if span <= int(auto["day_max_days"]):
        return "day"
    if span <= int(auto["week_max_days"]):
        return "week"
    return "month"


def _bucket_starts(start: date, end: date, bucket: str, week_starts_on: str) -> list[tuple[date, date]]:
    out: list[tuple[date, date]] = []
    if bucket == "day":
        cursor = start
        while cursor <= end:
            out.append((cursor, cursor))
            cursor += timedelta(days=1)
        return out
    if bucket == "week":
        cursor = week_bounds(start, week_starts_on)[0]
        while cursor <= end:
            out.append((cursor, cursor + timedelta(days=6)))
            cursor += timedelta(days=7)
        return out
    cursor = start.replace(day=1)
    while cursor <= end:
        nxt = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1)
        out.append((cursor, nxt - timedelta(days=1)))
        cursor = nxt
    return out


def build_series(
    entries: list[dict], start: date, end: date, bucket: str, split_by: str, *,
    kind_of: dict[str, str], week_starts_on: str,
) -> dict:
    """Hours per bucket across the whole period, split by ``split_by``."""
    ranges = _bucket_starts(start, end, bucket, week_starts_on)
    points = [{
        "start": lo.isoformat(),
        "end": hi.isoformat(),
        "minutes": 0,
        "billable_minutes": 0,
        "parts": {},
    } for lo, hi in ranges]
    index = {point["start"]: point for point in points}
    keys: dict[str, dict] = {}
    split = split_by if split_by and split_by not in TIME_GROUPS else ""
    for entry in entries:
        day = entry["work_date"]
        if bucket == "day":
            bkey = day
        elif bucket == "week":
            bkey = _week_key(day, week_starts_on)
        else:
            bkey = _month_key(day) + "-01"
        point = index.get(bkey)
        if point is None:
            continue
        point["minutes"] += entry["minutes"]
        if entry["billable"]:
            point["billable_minutes"] += entry["minutes"]
        if split:
            key, label, context = dimension(entry, split, kind_of, week_starts_on)
            point["parts"][key] = point["parts"].get(key, 0) + entry["minutes"]
            meta = keys.setdefault(key, {"key": key, "label": label, "context": context, "minutes": 0})
            meta["minutes"] += entry["minutes"]
    return {
        "bucket": bucket,
        "split_by": split,
        "points": points,
        "keys": sorted(keys.values(), key=lambda item: (item["key"] == NONE_KEY, -item["minutes"])),
    }


def facets(entries: list[dict], *, kind_of: dict[str, str], week_starts_on: str) -> dict:
    """Every value present in the period, with its hours, for the filter controls."""
    out: dict[str, list[dict]] = {}
    for group in ("client", "project", "subproject", "task", "code", "kind", "status", "source"):
        accs: dict[str, dict] = {}
        for entry in entries:
            key, label, context = dimension(entry, group, kind_of, week_starts_on)
            if group in ("subproject", "task") and key == NONE_KEY:
                continue
            row = accs.setdefault(key, {"key": key, "label": label, "context": context, "minutes": 0})
            row["minutes"] += entry["minutes"]
        out[group] = sorted(accs.values(), key=lambda row: (row["key"] == NONE_KEY, -row["minutes"]))
    return out


def build_report(
    period_entries: list[dict], *, start: str, end: str, group_by: str, then_by: str,
    bucket: str, flt: ReportFilter, policy: dict, kind_of: dict[str, str], week_starts_on: str,
) -> dict:
    """The parts of a report computed from entries: groups, series, facets."""
    group_by = _check_group(group_by, allow_empty=False)
    then_by = _check_group(then_by, allow_empty=True)
    if then_by == group_by:
        then_by = ""
    start_day = parse_date(start)
    end_day = parse_date(end)
    entries = apply_filter(period_entries, flt, kind_of)
    chosen = choose_bucket(start_day, end_day, bucket, policy["report_bucket_auto"])
    return {
        "entries": entries,
        "then_by": then_by,
        "filters": flt.echo(),
        "entry_count": len(entries),
        "groups": group_entries(
            entries, group_by, then_by,
            policy=policy, kind_of=kind_of, week_starts_on=week_starts_on,
        ),
        "series": build_series(
            entries, start_day, end_day, chosen, group_by,
            kind_of=kind_of, week_starts_on=week_starts_on,
        ),
        "facets": facets(period_entries, kind_of=kind_of, week_starts_on=week_starts_on),
    }
