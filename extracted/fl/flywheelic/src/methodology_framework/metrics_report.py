"""Per-cohort loop metrics: the reader half of the instrumentation (METH-105).

The report is a query over files the repo already keeps — no store, no service,
no schedule. It joins every completion sidecar under the stories root's ``done/``
tiers (:func:`methodology_framework.story_model.build_sidecar_payload`) with the
escaped-defect records in ``docs/defects/`` and prints one markdown table row per
**process-version cohort**: the ``templated_under`` /
``executed_under.story_format_spec`` / ``executed_under.playbook`` triple a story
was drafted and executed under. Cohorts sort oldest-first so a table pasted into
successive retros reads as a trend.

Every metric degrades: a sidecar predating a field renders ``n/a`` rather than a
zero, and the sidecars written before ``outcomes`` existed (the whole corpus, at
introduction) render every flow column ``n/a`` while their cost and escape
columns populate. The write half — where the outcome fields come from, and under
which definition — is
:mod:`methodology_framework.populate_acus`'s ``Outcome derivation`` section.

The size columns (median PR LOC, median churn ratio) are context, not scores:
they exist so a cohort's flow numbers can be read against the size of the work
they describe — 100 lines of review churn is polish on a 10,000-line PR and half
a rewrite on a 200-line one. Nothing here attaches a target or a verdict to them,
and the ratio is computed at render time from the sidecar's raw LOC fields rather
than stored anywhere.

Leading and lagging pairs
-------------------------

Each pair puts a metric that moves EARLY beside the outcome it is supposed to
predict, so a leading number that improves while its lagging partner does not is
a signal the leading number is being gamed rather than earned:

* **Lint violations per filing (leading) ↔ ``story_underspecified`` escapes
  (lagging).** Story-lint findings at filing time should be the cheap proxy for
  defects later blamed on an underspecified story.
* **Review-eval pass rate (leading) ↔ review-class ``live_incident`` escapes
  (lagging).** The eval suite passing should predict that the review skill
  catches what reaches production; live incidents caught by review are the
  lagging half.
* **Estimate variance (leading) ↔ overrun drift events (lagging).** Median
  estimate delta per cohort should predict the drift events stories record when
  they run long.

Published per repo
------------------

The report leads with two headline lines over the trailing 90 days of
``merged_at``: first-pass CI, and the share of stories within
:data:`TIME_TO_MAIN_SLO_HOURS` of ``ready_to_merge_hours`` (Jira's first
``Ready for AI agent`` transition to merge). ``--by`` selects the cohort table,
the calendar-month table (``merged_at`` month, with the share of default-branch
commits authored by an ``AGENT_COMMIT_IDENTITIES`` identity), or both.
:func:`write_metrics_pages` renders the same report into ``docs/metrics/`` on
every populate run.
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import re
import statistics
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

import yaml

from methodology_framework.check_defect_records import CAUSE_BUCKETS, DEFAULT_DEFECTS_DIR
from methodology_framework.story_model import (
    DEFAULT_STORIES_DIR,
    DONE_TIER,
    SIDECAR_SUFFIX,
    JsonValue,
    SidecarDoc,
    post_exec_yaml,
)
from methodology_framework.story_parser import parse_estimate_hours

logger = logging.getLogger(__name__)

# Rendered in place of any metric that has no data behind it.
NOT_AVAILABLE = "n/a"

# The ready→merge service level objective, and the window the headline covers.
TIME_TO_MAIN_SLO_HOURS = 72
HEADLINE_WINDOW = timedelta(days=90)
READY_COLUMN = "median ready→merge h"
SLO_COLUMN = f"% within {TIME_TO_MAIN_SLO_HOURS} h"
COMMIT_SHARE_COLUMN = "agent commit share"
AGENT_IDENTITIES_KEY = "AGENT_COMMIT_IDENTITIES"
REPORT_VIEWS = ("cohort", "month", "both")
DEFAULT_METRICS_DIR = "docs/metrics"
LATEST_PAGE = "latest.md"
GENERATED_PREFIX = "Generated "

# Column order is stable by construction: this tuple is the header and the row
# builder reads it, so a pasted table from an older retro lines up with a newer
# one column for column.
COLUMNS = (
    "cohort",
    "stories",
    "median estimate delta %",
    "first-pass CI",
    "mean review cycles",
    "median open→merge h",
    READY_COLUMN,
    SLO_COLUMN,
    "median PR LOC",
    "median churn ratio",
    *(f"escapes: {bucket}" for bucket in CAUSE_BUCKETS),
)

# Estimate buckets of the ACU distribution, in table order; any other estimate
# (or none) is bucketed as ``other``.
ESTIMATE_BUCKETS = ("1h", "2h", "3h", "4h", "6h", "8h", "12h", "16h", "24h")
OTHER_BUCKET = "other"
ACU_COLUMNS = (
    "estimate",
    "n",
    "median ACUs",
    "p90 ACUs",
    "max ACUs",
    "share over default budget",
)
BLENDED_COLUMN = "story cost $"
MONTH_COLUMNS = (
    "month",
    "n",
    "first-pass CI",
    "median review cycles",
    "median open→merge h",
    READY_COLUMN,
    SLO_COLUMN,
    "median ACUs",
    COMMIT_SHARE_COLUMN,
)

# The default ACU budget: p90 over the trailing window, rounded up to the next
# even integer, never below the floor, and unknown under the minimum cohort.
BUDGET_WINDOW = timedelta(days=90)
BUDGET_MIN_STORIES = 20
BUDGET_FLOOR = 10
SOFT_FLAG_PCT = 75
DEFAULT_BINDINGS_PATH = ".flywheel/playbook-bindings.yml"
RATE_UNSET_FOOTER = "set ACU_USD_RATE in .flywheel/playbook-bindings.yml for a blended cost"

# Row label for defect records whose story has no sidecar in the corpus (an
# escape from a story retired before sidecars, or filed in another repo). They
# are reported rather than dropped, and never folded into a version cohort they
# cannot be proven to belong to.
UNJOINED_LABEL = "unjoined escapes (no sidecar for the story)"


@dataclass(frozen=True, order=True)
class Cohort:
    """The process-version triple a story was drafted and executed under."""

    templated_under: str | None
    executed_story_format_spec: str | None
    playbook: str | None

    @property
    def label(self) -> str:
        def show(value: str | None) -> str:
            return value if value else NOT_AVAILABLE

        return (
            f"templated {show(self.templated_under)} / "
            f"executed {show(self.executed_story_format_spec)} / "
            f"playbook {show(self.playbook)}"
        )


@dataclass
class StoryRecord:
    """One retired story: its cohort, its cost delta and its flow outcomes."""

    slug: str
    cohort: Cohort
    estimate_delta_pct: float | None = None
    first_pass_ci: bool | None = None
    review_cycles: float | None = None
    open_to_merge_hours: float | None = None
    pr_loc: float | None = None
    review_churn_loc: float | None = None
    estimate: str | None = None
    agent_acus: float | None = None
    merged_at: datetime | None = None
    review_cost_usd: float | None = None
    ready_to_merge_hours: float | None = None
    refutation_cost_usd: float | None = None

    @property
    def estimate_bucket(self) -> str:
        """The distribution bucket of the story's frontmatter ``estimate``."""
        hours = parse_estimate_hours(self.estimate) if self.estimate else None
        if hours is None:
            return OTHER_BUCKET
        label = f"{hours:g}h"
        return label if label in ESTIMATE_BUCKETS else OTHER_BUCKET

    def story_cost(self, usd_rate: float) -> float | None:
        """``agent_acus x rate + review_cost_usd + refutation_cost_usd``.

        An unrecorded review or refutation cost counts as 0.
        """
        if self.agent_acus is None:
            return None
        return (
            self.agent_acus * usd_rate
            + (self.review_cost_usd or 0.0)
            + (self.refutation_cost_usd or 0.0)
        )

    @property
    def churn_ratio(self) -> float | None:
        """Review churn as a share of the PR's size, or None when unknowable.

        Derived here rather than stored in the sidecar: the sidecar keeps the raw
        LOC fields and every ratio over them is a reader's question. A PR of zero
        LOC has no ratio (the denominator, not a zero).
        """
        if self.pr_loc is None or self.review_churn_loc is None or self.pr_loc == 0:
            return None
        return self.review_churn_loc / self.pr_loc


@dataclass
class CohortRow:
    """The aggregate for one cohort — the unit the table renders."""

    label: str
    sort_key: tuple[tuple[int, ...], tuple[int, ...], str]
    stories: list[StoryRecord] = field(default_factory=list)
    escapes: dict[str, int] = field(default_factory=dict)


@dataclass
class MonthRow:
    """The aggregate for one ``merged_at`` calendar month (``YYYY-MM``)."""

    month: str
    stories: list[StoryRecord] = field(default_factory=list)
    agent_commit_share: float | None = None

    @property
    def n(self) -> int:
        return len(self.stories)

    @property
    def first_pass_ci_pct(self) -> float | None:
        return _first_pass_pct(self.stories)

    @property
    def median_review_cycles(self) -> float | None:
        return _median([s.review_cycles for s in self.stories if s.review_cycles is not None])

    @property
    def median_open_to_merge_hours(self) -> float | None:
        return _median(
            [s.open_to_merge_hours for s in self.stories if s.open_to_merge_hours is not None]
        )

    @property
    def median_ready_to_merge_hours(self) -> float | None:
        return _median(_ready_hours(self.stories))

    @property
    def within_slo_pct(self) -> float | None:
        return _within_slo_pct(self.stories)

    @property
    def median_agent_acus(self) -> float | None:
        return _median([s.agent_acus for s in self.stories if s.agent_acus is not None])


@dataclass
class AcuBucketRow:
    """The ACU distribution of one estimate bucket."""

    label: str
    stories: list[StoryRecord] = field(default_factory=list)

    @property
    def acus(self) -> list[float]:
        return [s.agent_acus for s in self.stories if s.agent_acus is not None]

    @property
    def n(self) -> int:
        return len(self.acus)

    @property
    def median(self) -> float | None:
        return _median(self.acus)

    @property
    def p90(self) -> float | None:
        return _p90(self.acus)

    @property
    def max(self) -> float | None:
        return max(self.acus) if self.acus else None

    def share_over(self, budget: int | None) -> float | None:
        """Percent of the bucket's stories whose ACUs exceed *budget*."""
        if budget is None or not self.acus:
            return None
        return 100.0 * sum(1 for value in self.acus if value > budget) / len(self.acus)


@dataclass(frozen=True)
class AcuBindings:
    """The cost keys of a playbook bindings file; each is optional operator data."""

    budget_default: int | None = None
    usd_rate: float | None = None


def _load_bindings(path: Path | None) -> dict[str, object]:
    """A bindings file's top-level mapping; empty when absent or unreadable."""
    if path is None or not path.is_file():
        return {}
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        logger.warning("metrics: unreadable bindings %s: %s", path, exc)
        return {}
    return loaded if isinstance(loaded, dict) else {}


def read_acu_bindings(path: Path | None) -> AcuBindings:
    """``ACU_BUDGET_DEFAULT`` and ``ACU_USD_RATE`` from a bindings file's top level."""
    loaded = _load_bindings(path)
    budget = loaded.get("ACU_BUDGET_DEFAULT")
    rate = _number_or_none(loaded.get("ACU_USD_RATE"))  # type: ignore[arg-type]
    return AcuBindings(
        budget_default=budget
        if isinstance(budget, int) and not isinstance(budget, bool)
        else None,
        usd_rate=rate if rate is not None and rate > 0 else None,
    )


def read_agent_identities(path: Path | None) -> list[str] | None:
    """The ``AGENT_COMMIT_IDENTITIES`` regexes, or None when the key is unset."""
    value = _load_bindings(path).get(AGENT_IDENTITIES_KEY)
    if not isinstance(value, list):
        return None
    return [item for item in value if isinstance(item, str) and item]


def _str_or_none(value: JsonValue | None) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def _number_or_none(value: JsonValue | None) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _mapping(value: JsonValue | None) -> dict[str, JsonValue]:
    return value if isinstance(value, dict) else {}


def _version_key(value: str | None) -> tuple[int, ...]:
    """Sortable key for a version string; an absent stamp is the oldest there is.

    ``(-1,)`` sorts before every real version: a story with no stamp predates
    stamping, so oldest-first puts it first rather than last.
    """
    if value is None:
        return (-1,)
    digits = [part for part in value.replace("@", ".").replace("-", ".").split(".")]
    key = [int(part) for part in digits if part.isdigit()]
    return tuple(key) if key else (0,)


def cohort_sort_key(cohort: Cohort) -> tuple[tuple[int, ...], tuple[int, ...], str]:
    """Oldest-first ordering: executed spec, then authoring stamp, then playbook."""
    return (
        _version_key(cohort.executed_story_format_spec),
        _version_key(cohort.templated_under),
        cohort.playbook or "",
    )


def cohort_of(sidecar: SidecarDoc) -> Cohort:
    """The cohort a sidecar belongs to."""
    return Cohort(
        templated_under=_str_or_none(
            _mapping(sidecar.get("templated_under")).get("story_format_spec")
        ),
        executed_story_format_spec=_str_or_none(
            _mapping(sidecar.get("executed_under")).get("story_format_spec")
        ),
        playbook=_str_or_none(_mapping(sidecar.get("executed_under")).get("playbook")),
    )


_FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---", re.DOTALL)


def read_estimate(story_path: Path) -> str | None:
    """The story's frontmatter ``estimate``, or None when absent or unreadable."""
    try:
        content = story_path.read_text(encoding="utf-8")
    except OSError:
        return None
    match = _FRONTMATTER_RE.match(content)
    if match is None:
        return None
    try:
        meta = yaml.safe_load(match.group(1))
    except yaml.YAMLError:
        return None
    estimate = meta.get("estimate") if isinstance(meta, dict) else None
    return str(estimate) if estimate is not None else None


def _parse_merged_at(value: JsonValue | None) -> datetime | None:
    text = _str_or_none(value)
    if text is None:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def read_estimate_delta(story_path: Path) -> float | None:
    """The story's ``estimate_delta_pct`` post-execution value, or None.

    Read from the story markdown beside the sidecar rather than from the sidecar:
    the delta is an agent-written note, not a populator stamp.
    """
    try:
        content = story_path.read_text(encoding="utf-8")
    except OSError:
        logger.info(
            "metrics: no story file beside %s — its estimate delta is unavailable",
            story_path,
        )
        return None
    return _number_or_none(post_exec_yaml(content).get("estimate_delta_pct"))


def load_story_records(stories_root: Path) -> list[StoryRecord]:
    """Every retired story's record, read from the sidecars under ``done/``."""
    records: list[StoryRecord] = []
    for sidecar_path in sorted((stories_root / DONE_TIER).rglob(f"*{SIDECAR_SUFFIX}")):
        try:
            parsed = json.loads(sidecar_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("metrics: skipping unreadable sidecar %s: %s", sidecar_path, exc)
            continue
        if not isinstance(parsed, dict):
            logger.warning("metrics: skipping sidecar %s — not a JSON object", sidecar_path)
            continue
        slug = _str_or_none(parsed.get("slug")) or sidecar_path.name.removesuffix(SIDECAR_SUFFIX)
        outcomes = _mapping(parsed.get("outcomes"))
        first_pass = outcomes.get("first_pass_ci")
        additions = _number_or_none(outcomes.get("additions"))
        deletions = _number_or_none(outcomes.get("deletions"))
        pr_loc = additions + deletions if additions is not None and deletions is not None else None
        records.append(
            StoryRecord(
                slug=slug,
                cohort=cohort_of(parsed),
                estimate_delta_pct=read_estimate_delta(
                    sidecar_path.with_name(slug + ".md"),
                ),
                first_pass_ci=first_pass if isinstance(first_pass, bool) else None,
                review_cycles=_number_or_none(outcomes.get("review_cycles")),
                open_to_merge_hours=_number_or_none(outcomes.get("open_to_merge_hours")),
                pr_loc=pr_loc,
                review_churn_loc=_number_or_none(outcomes.get("review_churn_loc")),
                estimate=read_estimate(sidecar_path.with_name(slug + ".md")),
                agent_acus=_number_or_none(parsed.get("agent_acus")),
                merged_at=_parse_merged_at(outcomes.get("merged_at")),
                review_cost_usd=_number_or_none(outcomes.get("review_cost_usd")),
                ready_to_merge_hours=_number_or_none(outcomes.get("ready_to_merge_hours")),
                refutation_cost_usd=_number_or_none(outcomes.get("refutation_cost_usd")),
            )
        )
    return records


def load_defect_records(defects_dir: Path) -> list[dict[str, JsonValue]]:
    """Every defect record in *defects_dir*, unreadable ones logged and skipped."""
    records: list[dict[str, JsonValue]] = []
    for path in sorted(defects_dir.glob("*.json")):
        try:
            parsed = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("metrics: skipping unreadable defect record %s: %s", path, exc)
            continue
        if isinstance(parsed, dict):
            records.append(parsed)
        else:
            logger.warning("metrics: skipping defect record %s — not a JSON object", path)
    return records


def build_rows(
    stories: list[StoryRecord],
    defects: list[dict[str, JsonValue]],
) -> list[CohortRow]:
    """Group stories into cohort rows and attach each cohort's escapes.

    A defect joins its story's cohort on ``escaped_from.story_slug`` — the join
    METH-101's records exist for. A record whose story has no sidecar lands in the
    trailing unjoined row instead of being attributed to a cohort by guesswork.
    """
    rows: dict[Cohort, CohortRow] = {}
    for story in stories:
        row = rows.setdefault(
            story.cohort,
            CohortRow(label=story.cohort.label, sort_key=cohort_sort_key(story.cohort)),
        )
        row.stories.append(story)

    cohort_by_slug = {story.slug: story.cohort for story in stories}
    unjoined = CohortRow(label=UNJOINED_LABEL, sort_key=((sys.maxsize,), (sys.maxsize,), ""))
    for defect in defects:
        bucket = _str_or_none(defect.get("cause_bucket")) or NOT_AVAILABLE
        slug = _str_or_none(_mapping(defect.get("escaped_from")).get("story_slug"))
        cohort = cohort_by_slug.get(slug) if slug is not None else None
        target = rows[cohort] if cohort is not None and cohort in rows else unjoined
        target.escapes[bucket] = target.escapes.get(bucket, 0) + 1

    ordered = sorted(rows.values(), key=lambda row: row.sort_key)
    if unjoined.escapes:
        ordered.append(unjoined)
    return ordered


def _median(values: list[float]) -> float | None:
    return statistics.median(values) if values else None


def _p90(values: list[float]) -> float | None:
    if not values:
        return None
    if len(values) == 1:
        return values[0]
    return statistics.quantiles(values, n=10, method="inclusive")[-1]


def _ready_hours(stories: list[StoryRecord]) -> list[float]:
    return [s.ready_to_merge_hours for s in stories if s.ready_to_merge_hours is not None]


def _within_slo_pct(stories: list[StoryRecord]) -> float | None:
    """Percent of stories with a known ready→merge inside the SLO; unknowns are excluded."""
    hours = _ready_hours(stories)
    if not hours:
        return None
    return 100.0 * sum(1 for h in hours if h <= TIME_TO_MAIN_SLO_HOURS) / len(hours)


def _first_pass_pct(stories: list[StoryRecord]) -> float | None:
    """Share of judged stories whose first pushed head passed CI, in percent.

    From the release of `populator-first-pass-ci-reads-required-checks-only` on, the
    field counts required status checks only, so pre-release sidecars (which read
    false for advisory reasons) are not comparable until the populator rewrites them.
    """
    judged = [s.first_pass_ci for s in stories if s.first_pass_ci is not None]
    if not judged:
        return None
    return 100.0 * sum(1 for value in judged if value) / len(judged)


def _month_of(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m")


def build_month_rows(
    stories: list[StoryRecord],
    *,
    commit_share: Callable[[str], float | None] | None = None,
) -> list[MonthRow]:
    """One row per ``merged_at`` calendar month, oldest first; unmerged stories are skipped."""
    rows: dict[str, MonthRow] = {}
    for story in stories:
        if story.merged_at is None:
            continue
        month = _month_of(story.merged_at)
        rows.setdefault(month, MonthRow(month)).stories.append(story)
    ordered = [rows[month] for month in sorted(rows)]
    if commit_share is not None:
        for row in ordered:
            row.agent_commit_share = commit_share(row.month)
    return ordered


def _default_branch(repo_root: Path) -> str:
    """``origin``'s default branch when the clone records it, else ``HEAD``."""
    try:
        result = subprocess.run(
            ["git", "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return "HEAD"
    ref = result.stdout.strip()
    return ref if result.returncode == 0 and ref else "HEAD"


def agent_commit_share(
    repo_root: Path,
    month: str,
    identities: list[str],
    *,
    ref: str | None = None,
) -> float | None:
    """Percent of *month*'s default-branch commits whose author matches an identity.

    An identity is a regex searched against the author name and the author
    email. None when the month has no commits or git cannot answer; a failure is
    logged, never raised.
    """
    try:
        start = datetime.strptime(month, "%Y-%m").replace(tzinfo=UTC)
    except ValueError:
        logger.warning("metrics: agent commit share: not a YYYY-MM month: %r", month)
        return None
    end = (start + timedelta(days=32)).replace(day=1) - timedelta(seconds=1)
    patterns: list[re.Pattern[str]] = []
    for identity in identities:
        try:
            patterns.append(re.compile(identity))
        except re.error as exc:
            logger.warning(
                "metrics: skipping invalid %s regex %r: %s", AGENT_IDENTITIES_KEY, identity, exc
            )
    try:
        branch = ref or _default_branch(repo_root)
        result = subprocess.run(
            [
                "git",
                "log",
                branch,
                f"--since={start.isoformat()}",
                f"--until={end.isoformat()}",
                "--format=%an%x09%ae",
            ],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        logger.info("metrics: agent commit share for %s unavailable: %s", month, exc)
        return None
    if result.returncode != 0:
        logger.info(
            "metrics: agent commit share for %s unavailable: git log exited %d: %s",
            month,
            result.returncode,
            result.stderr.strip(),
        )
        return None
    authors = [line.split("\t", 1) for line in result.stdout.splitlines() if line.strip()]
    if not authors:
        return None
    agent = sum(
        1
        for author in authors
        if any(pattern.search(part) for pattern in patterns for part in author)
    )
    return 100.0 * agent / len(authors)


def build_acu_distribution(stories: list[StoryRecord]) -> list[AcuBucketRow]:
    """One row per estimate bucket holding ACU data, in :data:`ESTIMATE_BUCKETS` order."""
    rows = {label: AcuBucketRow(label) for label in (*ESTIMATE_BUCKETS, OTHER_BUCKET)}
    for story in stories:
        if story.agent_acus is not None:
            rows[story.estimate_bucket].stories.append(story)
    return [row for row in rows.values() if row.stories]


def default_acu_budget(
    stories: list[StoryRecord],
    now: datetime,
    *,
    bindings_default: int | None = None,
) -> int | None:
    """The default story ACU budget, or None when too few stories qualify.

    p90 of ``agent_acus`` over the stories merged in the trailing
    :data:`BUDGET_WINDOW`, rounded up to the next even integer, floored at
    :data:`BUDGET_FLOOR`. A bindings ``ACU_BUDGET_DEFAULT`` wins outright.
    """
    if bindings_default is not None:
        return bindings_default
    since = now - BUDGET_WINDOW
    acus = [
        s.agent_acus
        for s in stories
        if s.agent_acus is not None and s.merged_at is not None and since <= s.merged_at <= now
    ]
    p90 = _p90(acus) if len(acus) >= BUDGET_MIN_STORIES else None
    if p90 is None:
        return None
    return max(BUDGET_FLOOR, math.ceil(p90 / 2) * 2)


def _format_money(value: float | None) -> str:
    return NOT_AVAILABLE if value is None else f"{value:.2f}"


def _median_story_cost(stories: list[StoryRecord], usd_rate: float) -> str:
    costs = [c for c in (s.story_cost(usd_rate) for s in stories) if c is not None]
    return _format_money(_median(costs))


def render_acu_row(row: AcuBucketRow, budget: int | None, usd_rate: float | None) -> list[str]:
    """One distribution row's cells, in :data:`ACU_COLUMNS` order."""
    share = row.share_over(budget)
    cells = [
        row.label,
        str(row.n),
        _format_number(row.median),
        _format_number(row.p90),
        _format_number(row.max),
        NOT_AVAILABLE if share is None else f"{share:.0f}%",
    ]
    if usd_rate is not None:
        cells.append(_median_story_cost(row.stories, usd_rate))
    return cells


def _budget_footer(budget: int | None, bindings: AcuBindings) -> str:
    if bindings.budget_default is not None:
        return (
            f"default budget {budget} ACUs = ACU_BUDGET_DEFAULT from the bindings; "
            f"soft flag at {SOFT_FLAG_PCT}%"
        )
    if budget is None:
        return (
            "default budget: insufficient data (fewer than "
            f"{BUDGET_MIN_STORIES} stories merged in the trailing 90 days)"
        )
    return (
        f"default budget {budget} ACUs = p90 of the trailing 90 days, rounded up to the next "
        f"even number; soft flag at {SOFT_FLAG_PCT}%"
    )


def _format_number(value: float | None, *, suffix: str = "") -> str:
    if value is None:
        return NOT_AVAILABLE
    return f"{value:.1f}{suffix}"


def _format_ratio(value: float | None) -> str:
    if value is None:
        return NOT_AVAILABLE
    return f"{value:.2f}"


def _format_pct(value: float | None) -> str:
    return NOT_AVAILABLE if value is None else f"{value:.0f}%"


def _format_first_pass(stories: list[StoryRecord]) -> str:
    rate = _first_pass_pct(stories)
    if rate is None:
        return NOT_AVAILABLE
    judged = sum(1 for story in stories if story.first_pass_ci is not None)
    return f"{rate:.0f}% ({judged})"


def render_headline(stories: list[StoryRecord], now: datetime) -> list[str]:
    """The two headline lines over the stories merged in :data:`HEADLINE_WINDOW`."""
    since = now - HEADLINE_WINDOW
    recent = [s for s in stories if s.merged_at is not None and since <= s.merged_at <= now]
    judged = sum(1 for s in recent if s.first_pass_ci is not None)
    timed = len(_ready_hours(recent))
    window = f"last {HEADLINE_WINDOW.days} days"
    return [
        f"First-pass CI: {_format_pct(_first_pass_pct(recent))} (n={judged}, {window})",
        (
            f"Within {TIME_TO_MAIN_SLO_HOURS} h ready→merge: "
            f"{_format_pct(_within_slo_pct(recent))} (n={timed}, {window})"
        ),
    ]


def render_month_row(row: MonthRow) -> list[str]:
    """One month row's cells, in :data:`MONTH_COLUMNS` order."""
    return [
        row.month,
        str(row.n),
        _format_first_pass(row.stories),
        _format_number(row.median_review_cycles),
        _format_number(row.median_open_to_merge_hours),
        _format_number(row.median_ready_to_merge_hours),
        _format_pct(row.within_slo_pct),
        _format_number(row.median_agent_acus),
        _format_pct(row.agent_commit_share),
    ]


def render_row(row: CohortRow, usd_rate: float | None = None) -> list[str]:
    """One table row's cells, in :data:`COLUMNS` order."""
    stories = row.stories
    deltas = [s.estimate_delta_pct for s in stories if s.estimate_delta_pct is not None]
    cycles = [s.review_cycles for s in stories if s.review_cycles is not None]
    hours = [s.open_to_merge_hours for s in stories if s.open_to_merge_hours is not None]
    loc = [s.pr_loc for s in stories if s.pr_loc is not None]
    ratios = [s.churn_ratio for s in stories if s.churn_ratio is not None]
    return [
        row.label,
        str(len(stories)) if stories else NOT_AVAILABLE,
        _format_number(_median(deltas), suffix="%"),
        _format_first_pass(stories),
        _format_number(statistics.mean(cycles) if cycles else None),
        _format_number(_median(hours)),
        _format_number(_median(_ready_hours(stories))),
        _format_pct(_within_slo_pct(stories)),
        _format_number(_median(loc)),
        _format_ratio(_median(ratios)),
        *(str(row.escapes.get(bucket, 0)) for bucket in CAUSE_BUCKETS),
        *([_median_story_cost(stories, usd_rate)] if usd_rate is not None else []),
    ]


def render_report(
    rows: list[CohortRow],
    *,
    distribution: list[AcuBucketRow] | None = None,
    budget: int | None = None,
    bindings: AcuBindings | None = None,
    headline: list[str] | None = None,
    months: list[MonthRow] | None = None,
    by: str = "cohort",
) -> str:
    """The markdown document: headline, header, pairs, then the tables *by* selects."""
    if by not in REPORT_VIEWS:
        raise ValueError(f"by must be one of {REPORT_VIEWS}, not {by!r}")
    bindings = bindings or AcuBindings()
    lines: list[str] = []
    for line in headline or []:
        lines += [line, ""]
    lines += [
        "# Loop metrics by calendar month"
        if by == "month"
        else "# Loop metrics by process-version cohort",
        "",
        (
            "Cost, flow and escape metrics per process-version cohort, oldest cohort first. "
            f"A metric with no data behind it reads `{NOT_AVAILABLE}` — sidecars written "
            "before the outcomes block existed have no flow data, and nothing backfills them."
        ),
        "",
        "## Leading ↔ lagging pairs",
        "",
        ("- Lint violations per filing (leading) ↔ `story_underspecified` escapes (lagging)."),
        ("- Review-eval pass rate (leading) ↔ review-class `live_incident` escapes (lagging)."),
        "- Estimate variance (leading) ↔ overrun drift events (lagging).",
    ]
    if by in ("cohort", "both"):
        lines += _render_cohort_section(rows, distribution, budget, bindings)
    if by in ("month", "both"):
        lines += _render_month_section(months or [])
    return "\n".join(lines) + "\n"


def _empty_row(width: int) -> str:
    return f"| {NOT_AVAILABLE} |" + f" {NOT_AVAILABLE} |" * (width - 1)


def _render_cohort_section(
    rows: list[CohortRow],
    distribution: list[AcuBucketRow] | None,
    budget: int | None,
    bindings: AcuBindings,
) -> list[str]:
    rate = bindings.usd_rate
    columns = (*COLUMNS, BLENDED_COLUMN) if rate is not None else COLUMNS
    lines = [
        "",
        "## Cohorts",
        "",
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
    ]
    if not rows:
        lines.append(_empty_row(len(columns)))
    for row in rows:
        lines.append("| " + " | ".join(render_row(row, rate)) + " |")
    acu_columns = (*ACU_COLUMNS, BLENDED_COLUMN) if rate is not None else ACU_COLUMNS
    lines += [
        "",
        "### ACU distribution by estimate",
        "",
        "| " + " | ".join(acu_columns) + " |",
        "| " + " | ".join("---" for _ in acu_columns) + " |",
    ]
    if not distribution:
        lines.append(_empty_row(len(acu_columns)))
    for bucket in distribution or []:
        lines.append("| " + " | ".join(render_acu_row(bucket, budget, rate)) + " |")
    lines += ["", _budget_footer(budget, bindings)]
    if rate is None:
        lines += ["", RATE_UNSET_FOOTER]
    return lines


def _render_month_section(months: list[MonthRow]) -> list[str]:
    lines = [
        "",
        "## By month",
        "",
        "| " + " | ".join(MONTH_COLUMNS) + " |",
        "| " + " | ".join("---" for _ in MONTH_COLUMNS) + " |",
    ]
    if not months:
        lines.append(_empty_row(len(MONTH_COLUMNS)))
    for row in months:
        lines.append("| " + " | ".join(render_month_row(row)) + " |")
    lines += [
        "",
        (
            f"SLO: {TIME_TO_MAIN_SLO_HOURS} h from the first `Ready for AI agent` transition "
            "to merge; stories without a recorded transition are excluded from the percentage."
        ),
    ]
    return lines


def _commit_share_reader(
    repo_root: Path | None, bindings_path: Path | None
) -> Callable[[str], float | None] | None:
    if repo_root is None:
        return None
    identities = read_agent_identities(bindings_path)
    if identities is None:
        logger.info(
            "metrics: %s is not set in the bindings; the agent commit share column reads %s",
            AGENT_IDENTITIES_KEY,
            NOT_AVAILABLE,
        )
        return None
    return lambda month: agent_commit_share(repo_root, month, identities)


def _render_corpus(
    stories: list[StoryRecord],
    defects_dir: Path,
    *,
    bindings_path: Path | None,
    now: datetime,
    by: str,
    repo_root: Path | None,
) -> str:
    if by not in REPORT_VIEWS:
        raise ValueError(f"by must be one of {REPORT_VIEWS}, not {by!r}")
    bindings = read_acu_bindings(bindings_path)
    budget = default_acu_budget(stories, now, bindings_default=bindings.budget_default)
    months = (
        build_month_rows(stories, commit_share=_commit_share_reader(repo_root, bindings_path))
        if by in ("month", "both")
        else []
    )
    return render_report(
        build_rows(stories, load_defect_records(defects_dir)),
        distribution=build_acu_distribution(stories),
        budget=budget,
        bindings=bindings,
        headline=render_headline(stories, now),
        months=months,
        by=by,
    )


def build_report(
    stories_root: Path,
    defects_dir: Path,
    *,
    bindings_path: Path | None = None,
    now: datetime | None = None,
    by: str = "both",
    repo_root: Path | None = None,
) -> str:
    """The rendered report for one corpus.

    *repo_root* is the clone whose default-branch history the agent commit share
    reads; without it that column reads ``n/a``.
    """
    return _render_corpus(
        load_story_records(stories_root),
        defects_dir,
        bindings_path=bindings_path,
        now=now or datetime.now(UTC),
        by=by,
        repo_root=repo_root,
    )


def _without_footer(text: str) -> str:
    lines = text.rstrip("\n").splitlines()
    while lines and (not lines[-1].strip() or lines[-1].startswith(GENERATED_PREFIX)):
        lines.pop()
    return "\n".join(lines)


def write_metrics_pages(
    repo_root: Path,
    out_dir: str = DEFAULT_METRICS_DIR,
    *,
    stories_dir: str = DEFAULT_STORIES_DIR,
    defects_dir: str = DEFAULT_DEFECTS_DIR,
    bindings_path: str = DEFAULT_BINDINGS_PATH,
    now: datetime | None = None,
) -> list[Path]:
    """Write ``latest.md`` and the newest ``merged_at`` month's ``YYYY-MM.md``.

    Earlier months' pages are never touched, so each freezes once a later month
    has a merge. A page whose only change would be its ``Generated`` footer is
    left as is, so a run that changed no sidecar leaves no diff. Returns the
    paths written.
    """
    root = Path(repo_root)
    moment = now or datetime.now(UTC)
    stories = load_story_records(root / stories_dir)
    body = _render_corpus(
        stories,
        root / defects_dir,
        bindings_path=root / bindings_path,
        now=moment,
        by="both",
        repo_root=root,
    )
    page = (
        f"{body}\n{GENERATED_PREFIX}{moment.isoformat(timespec='seconds')} "
        f"from {len(stories)} sidecars\n"
    )
    out = root / out_dir
    targets = [out / LATEST_PAGE]
    merged = [s.merged_at for s in stories if s.merged_at is not None]
    if merged:
        targets.append(out / f"{_month_of(max(merged))}.md")
    written: list[Path] = []
    for target in targets:
        if target.is_file() and _without_footer(
            target.read_text(encoding="utf-8")
        ) == _without_footer(page):
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page, encoding="utf-8", newline="\n")
        written.append(target)
    return written


def _bindings_in_repo(repo_root: Path, raw: str) -> Path | None:
    """The CLI's bindings path, or None (logged) when it resolves outside *repo_root*."""
    root = repo_root.resolve()
    candidate = (root / raw).resolve(strict=False)
    if not candidate.is_relative_to(root):
        logger.warning("metrics: ignoring bindings path outside the repository: %s", raw)
        return None
    return candidate


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for the cohort metrics report."""
    parser = argparse.ArgumentParser(
        description="Print per-cohort loop metrics (cost, flow, escapes) as a markdown table.",
    )
    parser.add_argument(
        "--stories-root",
        default=DEFAULT_STORIES_DIR,
        help=f"Stories root whose done tiers hold the sidecars (default: {DEFAULT_STORIES_DIR}).",
    )
    parser.add_argument(
        "--defects-dir",
        default=DEFAULT_DEFECTS_DIR,
        help=f"Directory of escaped-defect records (default: {DEFAULT_DEFECTS_DIR}).",
    )
    parser.add_argument(
        "--bindings",
        default=DEFAULT_BINDINGS_PATH,
        help=(
            "Playbook bindings file read for ACU_BUDGET_DEFAULT, ACU_USD_RATE and "
            f"{AGENT_IDENTITIES_KEY} (default: {DEFAULT_BINDINGS_PATH}; absent means none is set)."
        ),
    )
    parser.add_argument(
        "--by",
        choices=REPORT_VIEWS,
        default="both",
        help="Tables to print: per cohort, per merged_at month, or both (default: both).",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    print(
        build_report(
            Path(args.stories_root).resolve(),
            Path(args.defects_dir).resolve(),
            bindings_path=_bindings_in_repo(Path.cwd(), args.bindings),
            by=args.by,
            repo_root=Path.cwd(),
        ),
        end="",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
