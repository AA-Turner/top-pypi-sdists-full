"""Repeat mistakes for the Agent runs page: CI failures that come back, and
whether the repository's own lessons recorded them.

Two read-only inputs:

1. **Failed jobs** of the finished runs ``ci_store`` keeps (30 days) plus
   today's. Each failed job carries the step that failed (from the jobs call
   ``ci_source`` already makes) and its first informative error annotation
   (one check-run annotations call per failed job, read once and kept on the
   stored run).
2. **Lessons** in the repository itself, in the two layouts in use: a lessons
   file with dated ``## YYYY-MM-DD`` sections (``tasks/lessons.md`` plus
   ``tasks/archive/lessons-YYYY-MM.md``) or one file per lesson
   (``docs/lessons/*.md``). ``ci_source`` reads them through GitHub's GraphQL
   API by blob id and keeps a file until its id changes.

A failure **signature** is workflow + job (matrix legs folded) + failed step +
the error line with numbers, hashes and temporary paths folded. A signature
seen in two or more runs inside the window is a **repeat**. A repeat is
**recorded** when some lesson's text contains a distinctive part of it (a test
id, or an error phrase of three or more words). That match is textual, and the
page says so.

Lessons that carry a ``**Class:** <slug>`` line are counted per class. A class
whose entries go on after its first ``**Guard:**`` is a guard that did not
hold; class names that share most of their words are listed as possible splits
of one class, because a split hides the count.

Pure functions only (unit-tested): no network, no LLM, no writes.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterable
from datetime import date, timedelta
from typing import Any

from .oak_lessons import sections as oak_sections

# arch:deterministic — days the page looks back for failures that came back (ci_store keeps 30)
WINDOW_DAYS = 14
# arch:deterministic — a signature seen in this many different runs is a repeat
MIN_RUNS = 2
# arch:deterministic — rows sent to the page; the totals still count every repeat
MAX_ITEMS = 12
ERROR_CHARS = 240  # arch:deterministic — an error line is cut here for the page
# arch:deterministic — two class names whose shared words cover this share of the shorter name may be one class
SPLIT_OVERLAP = 0.66
WEEKS = 8  # arch:deterministic — weeks in the lessons-per-week strip

# arch:deterministic — GitHub runner wrapper messages: they say a step failed, not why
_GENERIC_ERROR = re.compile(
    r"^(?:error:\s*)?(?:process completed with exit code \d+\.?"
    r"|the process '[^']*' failed with exit code \d+\.?"
    r"|the operation was canceled\.?"
    r"|the runner has received a shutdown signal.*)$",
    re.IGNORECASE,
)
# arch:deterministic — the lesson text match: phrase sizes, and when a phrase is too common to say which lesson applies
PHRASE_MIN_WORDS = 3
PHRASE_MAX_WORDS = 6
PHRASE_MIN_CHARS = 15
STRONG_WORDS = 4  # arch:deterministic — a phrase this long names a lesson on its own; a shorter one only when it is a whole clause
_CLAUSE_BREAK = re.compile(r"[:;,\[\](){}'\"`|>]+")
_PATH = re.compile(r"\S*/\S*")  # a path breaks a phrase like a number does
SLUG_MIN_CHARS = 10  # arch:deterministic — a hyphenated name this long (``work-records``) is distinctive on its own
GENERIC_SHARE = 0.02  # arch:deterministic — a needle in more than this share of the lessons is generic
GENERIC_MIN_LESSONS = 3  # arch:deterministic — and never generic while it is in this many or fewer
_WORD = re.compile(r"[a-z0-9_]+(?:-[a-z0-9_]+)*")
_DIGIT = re.compile(r"\d")
_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_MATRIX = re.compile(r"\s*\([^)]*\)$")
_TEST_ID = re.compile(r"\btest_[A-Za-z0-9_]{4,}\b|[\w./-]+\.(?:test|spec)\.[cm]?[jt]sx?\b")
# Lesson text comes from any repository the user follows, so anyone who can write there controls it.
# Every line-anchored pattern below stays inside one line: `[ \t]` instead of `\s` (which also
# matches newlines and made a long run of blank lines cost quadratic time), and bounded repeats.
LESSONS_LEARNED = "docs/LESSONS_LEARNED.md"
# arch:deterministic — stable numbered headings and date-prefixed session IDs.
_DOC_HEADING = re.compile(r"^##[ \t]{1,8}([^\r\n]*)", re.MULTILINE)
_DOC_ID = re.compile(r"L\d{2,6}[a-z]?[ \t]{1,8}[—–-][ \t]{1,8}\S")
_DOC_SESSION = re.compile(r"(\d{4}-\d\d-\d\d)-[a-z0-9-]+$")
_LESSON_SECTION = re.compile(r"^##[ \t]{1,8}(?:(?P<number>L\d{3,6})[ \t]{1,8}[—–-][ \t]{1,8})?(\d{4}-\d{2}-\d{2})\b[ \t]*(?:[—–-][ \t]*)?([^\r\n]*)", re.MULTILINE)
_FILE_DATE = re.compile(r"(\d{4}-\d{2}-\d{2})")
_DATE_FIELD = re.compile(r"^[ \t]{0,8}(?:[-*][ \t]{1,8})?\*\*Date:\*\*[ \t]*(\d{4}-\d{2}-\d{2})", re.MULTILINE | re.IGNORECASE)
_TITLE = re.compile(r"^#{1,3}[ \t]{1,8}([^\r\n]+)", re.MULTILINE)
_CLASS = re.compile(r"^[ \t]{0,8}(?:[-*][ \t]{1,8})?\*\*Class:\*\*[ \t]*`?([A-Za-z0-9][A-Za-z0-9_-]{1,80})`?", re.MULTILINE)
_GUARD = re.compile(r"^[ \t]{0,8}(?:[-*][ \t]{1,8})?\*\*Guard:\*\*[ \t]*([^\r\n]+)", re.MULTILINE)
_DEBT = re.compile(r"^[ \t]{0,8}(?:[-*][ \t]{1,8})?\*\*Debt:\*\*[ \t]*([^\r\n]+)", re.MULTILINE)
# arch:deterministic — the field names lessons use for their prevention rule (markup, like Class and Guard above)
_RULE = re.compile(
    r"^[ \t]{0,8}(?:[-*][ \t]{1,8})?\*\*(?:Prevention(?:[ \t]rules?)?|Rules?)[.:]?\*\*:?[ \t]*",
    re.MULTILINE | re.IGNORECASE,
)
_BLANK_LINE = re.compile(r"\r?\n[ \t]*\r?\n")
RULE_PARAGRAPH_CHARS = 2000  # arch:deterministic — bounds the text searched for a rule's first sentence
_SENTENCE_END = re.compile(r"[.!?](?=[ \t]|$)")
RULE_MIN_CHARS = 40  # arch:deterministic — a first "sentence" shorter than this is a fragment; read on to the next
RULE_CHARS = 320  # arch:deterministic — a rule is cut here: it is served into an agent's context
# arch:deterministic — a failed job's log is read from its end, where the failure is; this many characters
LOG_TAIL_CHARS = 200_000
# arch:deterministic — output formats of test runners, compilers and linters (tool output, not user text): the
# first line of a job log that names what broke. GitHub prefixes each log line with a timestamp.
_LOG_STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T[\d:.]+Z[ \t]?")
_LOG_FAILURE = re.compile(
    r"^(?:FAILED[ \t]+\S+::\S+.*"  # pytest
    r"|ERROR[ \t]+\S+::\S+.*"  # pytest collection or fixture error
    r"|[ \t]*(?:FAIL|×|✗)[ \t]+\S+\.(?:test|spec)\.[cm]?[jt]sx?\b.*"  # vitest / jest
    r"|.*\berror TS\d+:.*"  # tsc
    r"|\S+:\d+:\d+:[ \t][A-Z]{1,4}\d{2,4}[ \t].*"  # ruff, flake8
    r"|.*\blint/[a-zA-Z]+/[a-zA-Z]+\b.*)$"  # biome
)
_LOG_ERROR = re.compile(r"^##\[error\](.+)$")
# GitHub's own log markers: a step's header (the script it runs, echoed) sits between ``##[group]`` and
# ``##[endgroup]``; ``##[...]`` and ``::...::`` lines are workflow commands, never what the step printed.
_LOG_GROUP = re.compile(r"^##\[(?:end)?group\]")
_LOG_COMMAND = re.compile(r"^(?:##\[[a-z]+\]|::[a-z-]+[ :])")
# arch:deterministic — lines of a step's own output read back from GitHub's wrapper line for its reason
REASON_LOOKBACK_LINES = 40
# arch:deterministic — a stable error code a check prints in brackets (``[MIG-DEPLOY-001]``,
# ``[MGX-COMPAT-REPLAY-SECRET-001]``): upper-case parts joined by hyphens, ending in a number
_ERROR_CODE = re.compile(r"\[([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-\d{2,5})\]")
_CODE_SLOT = 0xE000  # arch:deterministic — first Unicode private-use code point: ``fold`` parks codes there while it folds numbers
# arch:deterministic — a lesson file larger than this is left out (and counted): it bounds parsing work per file
LESSON_TEXT_MAX = 2_000_000
# arch:deterministic — lesson text read per repository, newest files first; older files beyond it are left out
LESSON_TOTAL_MAX = 8_000_000
# arch:deterministic — lesson entries kept per repository: each costs a dict however short its section is
LESSON_ENTRIES_MAX = 10_000
# arch:deterministic — characters of each entry kept for the text match (test ids and error phrases)
ENTRY_TEXT_MAX = 20_000
# arch:deterministic — class names compared for possible splits (the most frequent); the comparison is pairwise
SPLIT_NAMES_MAX = 400
_NAME_STOPWORDS = frozenset({"a", "an", "the", "is", "not", "no", "of", "to", "in", "on", "for", "and", "or", "as", "it", "its", "be"})  # arch:deterministic — English function words, ignored when comparing class names


# ── failed jobs ─────────────────────────────────────────────────────────


def failed_step_of(job: dict) -> str | None:
    """Name of the first step that failed, from a GitHub jobs-API job."""
    for step in job.get("steps") or []:
        if step.get("conclusion") == "failure":
            name = str(step.get("name") or "").strip()
            return name[:200] or None
    return None


def error_of(annotations: list[dict]) -> str:
    """The first failure annotation that says why, or "".

    GitHub adds a wrapper line ("Process completed with exit code 1") to every
    failed step; it is skipped. A test runner's annotation names the test in
    its title, which is kept in front of the message.
    """
    for a in annotations or []:
        if str(a.get("annotation_level") or "") != "failure":
            continue
        message = _ANSI.sub("", str(a.get("message") or ""))
        line = next((x.strip() for x in message.splitlines() if x.strip()), "")
        if not line or _GENERIC_ERROR.match(line):
            continue
        title = _ANSI.sub("", str(a.get("title") or "")).strip()
        text = f"{title}: {line}" if title and title not in line else line
        return text[:ERROR_CHARS]
    return ""


def error_from_log(log_text: str) -> str:
    """The first line of a failed job's log that names what broke, or "".

    GitHub attaches no useful annotation to many failed steps (a test run that exits 1 says only
    "Process completed with exit code 1"), and such failures then group by job and step alone:
    every different failing test in "Run tests" reads as one repeat. The log names the test. A
    test runner's, compiler's or linter's own failure line comes first; failing that, the first
    ``##[error]`` line that is not GitHub's wrapper; failing that, what the step printed just before
    the wrapper (``reason_before_wrapper``).
    """
    fallback = before_wrapper = ""
    output: list[str] = []  # the current step's own output lines, since its header ended
    for raw in (log_text or "")[-LOG_TAIL_CHARS:].splitlines():
        line = _ANSI.sub("", _LOG_STAMP.sub("", raw)).rstrip()
        if not line.strip():
            continue
        if _LOG_FAILURE.match(line):
            return re.sub(r"^[ \t]*(?:FAILED|ERROR|FAIL|×|✗)[ \t]+", "", line).strip()[:ERROR_CHARS]
        if _LOG_GROUP.match(line):
            output = []  # a header starts or ends: what came before belongs to another step
            continue
        marked = _LOG_ERROR.match(line)
        if marked and _GENERIC_ERROR.match(marked.group(1).strip()):
            if not before_wrapper:
                before_wrapper = reason_before_wrapper(output)
            output = []
            continue
        if marked and not fallback:
            fallback = marked.group(1).strip()[:ERROR_CHARS]
        if not _LOG_COMMAND.match(line.lstrip()):
            output.append(line.strip())
            del output[:-REASON_LOOKBACK_LINES]
    return fallback or before_wrapper


def reason_before_wrapper(output: list[str]) -> str:
    """Why a script step failed, from the lines it printed before GitHub's "exit code 1" wrapper.

    A check that prints its reason and exits 1 gets no annotation and matches no tool's format, so
    without this every such failure in one step reads as one repeat (2026-12-13: ModelGraphX
    ``migration-parity``, where unapplied migrations, a missing token and a network error were one
    card). Only a line that carries a stable error code counts, the nearest one: a check prints its
    code with its reason, while any other last line ("tests/test_a.py::test_ok PASSED", "Try again
    with --debug") would pass for a cause it is not.
    """
    for line in reversed(output):
        if _ERROR_CODE.search(line):
            return line[:ERROR_CHARS]
    return ""


def error_codes(text: str) -> list[str]:
    """The stable error codes in an error line (``MIG-DEPLOY-001``), in order."""
    return _ERROR_CODE.findall(text or "")


def fold(text: str) -> str:
    """The error line with what changes between runs folded away.

    A stable error code (``[MIG-DEPLOY-001]``) is kept whole: its number names the cause, and
    ``MIG-DEPLOY-001`` and ``MIG-DEPLOY-002`` are different failures of one check.
    """
    codes: list[str] = []

    def keep(match: re.Match[str]) -> str:
        codes.append(match.group(0))
        return chr(_CODE_SLOT + len(codes) - 1)  # one private-use character, no digit for the folds to touch

    t = _ERROR_CODE.sub(keep, text or "")
    t = re.sub(r"/tmp/[^\s'\"]+", "/tmp/…", t)
    t = re.sub(r"\b[0-9a-f]{7,40}\b", "#", t)
    t = re.sub(r"\d+(?:\.\d+)?", "#", t)
    for i, code in enumerate(codes):
        t = t.replace(chr(_CODE_SLOT + i), code)
    return re.sub(r"\s+", " ", t).strip()


def job_base(name: Any) -> str:
    """``unit-tests (4)`` is one matrix leg of ``unit-tests``."""
    return _MATRIX.sub("", str(name or ""))


def signature(workflow: str, job: dict) -> str:
    """With an error line, one cause in several jobs is one signature (a full disk fails every job's
    setup step alike); without one, a step name such as "Run tests" says too little, so the job stays in it."""
    error = fold(job.get("error") or "")
    name = "" if error else job_base(job.get("name"))
    return "\x1f".join((workflow, name, job.get("failed_step") or "", error))


AFTER_CANCEL = "cancelled"  # failed only because the jobs before it were cancelled (a newer push superseded the run)
ROLLUP = "rollup"  # failed only to report that other jobs of the run failed (a required "all jobs passed" job)


# Status functions in a job's `if:` that let it run when the jobs it needs failed or were cancelled.
_RUNS_DESPITE_NEEDS = re.compile(r"\b(?:always|cancelled|failure)\s*\(\s*\)")  # arch:deterministic — GitHub Actions expression syntax


def summary_jobs_of(workflow: Any) -> list[str]:
    """The jobs of a parsed workflow file that only report other jobs: they declare ``needs:`` and an ``if:``
    that runs them whatever those jobs did (``always()``, ``!cancelled()``, ``failure()``). Named as GitHub
    shows them: the job's ``name`` when it is plain text, else its id."""
    jobs = workflow.get("jobs") if isinstance(workflow, dict) else None
    out: list[str] = []
    for job_id, spec in (jobs.items() if isinstance(jobs, dict) else []):
        if not isinstance(spec, dict) or not spec.get("needs"):
            continue
        if not _RUNS_DESPITE_NEEDS.search(str(spec.get("if") or "")):
            continue
        shown = str(spec.get("name") or "")
        out.append(shown if shown and "${{" not in shown else str(job_id))
    return sorted(set(out))


def consequence(job: dict, jobs: list[dict], names: Iterable[str] | None = None) -> str | None:
    """Did this job fail on its own, or only because of the other jobs of its run?

    A job with no error line of its own that started after every other unfinished-or-failed job of the run had
    ended is a summary of them (``needs:`` with ``if: always()``): ``AFTER_CANCEL`` when they were all
    cancelled, ``ROLLUP`` when one of them failed. ``None`` for a failure of its own. Missing times answer None.

    ``names``: the summary jobs its workflow file declares (``summary_jobs_of``). When given, only those can
    be summaries: a test job that merely got a runner after another job failed is its own failure (2026-11-29,
    ModelGraphX ``browser-acceptance``). Without it, the timing alone decides.
    """
    if job.get("conclusion") != "failure" or job.get("error"):
        return None
    if names is not None and job_base(job.get("name")) not in set(names) and str(job.get("name") or "") not in set(names):
        return None
    started = str(job.get("started") or "")
    others = [o for o in jobs if o is not job and o.get("conclusion") in ("failure", "timed_out", "cancelled")]
    if not started or not others or any(not o.get("completed") or str(o["completed"]) > started for o in others):
        return None
    return ROLLUP if any(o.get("conclusion") != "cancelled" for o in others) else AFTER_CANCEL


def summary_names(summary: dict[str, list[str]] | None, workflow: Any) -> list[str] | None:
    """The summary jobs of one workflow, from ``summary`` (workflow name to its summary jobs, or None when the
    workflow files were not read). A workflow missing from a read ``summary`` has none."""
    if summary is None:
        return None
    return summary.get(str(workflow or ""), [])


def repeat_failures(runs: list[dict], since: str, summary: dict[str, list[str]] | None = None) -> dict:
    """Failed jobs since ``since`` grouped by signature; signatures in two or more runs are repeats.

    ``runs`` are slim runs with ``jobs`` (``ci_source.slim_run`` / ``slim_job``).
    A job kept before the step was has no ``failed_step`` key and groups by
    workflow and job alone until ``ci_source`` reads it again (``unread``).
    """
    groups: dict[str, dict] = {}
    failed = explained = local_failed = 0
    # Failures that only report other jobs: counted and named, never grouped as mistakes of their own.
    left_out: dict[str, Counter] = {AFTER_CANCEL: Counter(), ROLLUP: Counter()}
    covered_from = ""
    for run in runs:
        if run.get("status") != "completed" or (run.get("updated") or "") < since:
            continue
        local = bool(run.get("local"))
        if not local:  # how far back the kept CI runs reach; a local check says nothing about that
            covered_from = min(covered_from or run["updated"], run["updated"])
        workflow = str(run.get("name") or "")
        run_jobs = run.get("jobs") or []
        for job in run_jobs:
            if job.get("conclusion") != "failure":
                continue
            why = None if local else consequence(job, run_jobs, summary_names(summary, workflow))
            if why:
                left_out[why][job_base(job.get("name"))] += 1
                continue
            failed += 1
            local_failed += local
            if job.get("failed_step") or job.get("error"):
                explained += 1
            key = signature(workflow, job)
            when = str(job.get("completed") or run.get("updated") or "")
            g = groups.setdefault(key, {
                "key": key, "workflow": workflow, "names": Counter(),
                "step": job.get("failed_step") or None, "error": job.get("error") or None,
                "runs": set(), "jobs": 0, "days": set(), "branches": Counter(),
                "first": when, "last": "", "url": None, "unread": False, "local": local,
            })
            g["names"][job_base(job.get("name"))] += 1
            g["unread"] = g["unread"] or (not local and "failed_step" not in job)
            g["jobs"] += 1
            g["runs"].add(run.get("id"))
            g["days"].add(when[:10])
            g["branches"][str(run.get("branch") or "")] += 1
            g["first"] = min(g["first"], when) if when else g["first"]
            if when >= g["last"]:
                g["last"], g["url"] = when, job.get("url") or run.get("url")
                if job.get("error"):
                    g["error"] = job["error"]
    repeats = [g for g in groups.values() if len(g["runs"]) >= MIN_RUNS]
    # Known causes first (a group still waiting for its failed step says little yet), then most runs, then most recent.
    repeats.sort(key=lambda g: (not g["unread"], len(g["runs"]), g["last"]), reverse=True)
    # Failures seen in one run only, newest first: a bug caught once is a mistake too, and worth a lesson
    # before it comes back.
    once = sorted((g for g in groups.values() if len(g["runs"]) < MIN_RUNS), key=lambda g: g["last"], reverse=True)

    def item(g: dict) -> dict:
        return {
            "key": g["key"], "workflow": g["workflow"], "job": g["names"].most_common(1)[0][0],
            # Every job this failure hit, most often first (one cause can fail several jobs).
            "job_names": [name for name, _n in g["names"].most_common()],
            "step": g["step"], "error": g["error"],
            "runs": len(g["runs"]), "jobs": g["jobs"], "days": len(g["days"]), "first": g["first"], "last": g["last"],
            "branches": [[name, n] for name, n in g["branches"].most_common(3)], "url": g["url"],
            # A check that failed on a developer's machine before it reached GitHub (``agntspace runs check``).
            "unread": g["unread"], "local": g["local"], "recorded": None,
        }

    return {
        # The oldest finished run read: before ci_store has kept runs for the whole window, it starts later than ``since``.
        "since": since, "covered_from": covered_from or None, "window_days": WINDOW_DAYS,
        "failed_jobs": failed, "explained_jobs": explained, "local_failed_jobs": local_failed,
        "signatures": len(groups), "repeats": len(repeats), "once": len(once),
        # Failed jobs left out because they only report other jobs, with the job names most often first.
        # Where the summary jobs came from: the workflow files, or the timing alone when they were not read.
        "summary_source": "timing" if summary is None else "workflow files",
        "after_cancel_jobs": sum(left_out[AFTER_CANCEL].values()),
        "rollup_jobs": sum(left_out[ROLLUP].values()),
        "left_out_names": [n for n, _c in (left_out[AFTER_CANCEL] + left_out[ROLLUP]).most_common(5)],
        # Every repeat and every single failure; ``for_page`` matches them all against the lessons, then cuts.
        "items": [item(g) for g in repeats], "once_items": [item(g) for g in once],
    }


def for_page(full: dict, entries: list[dict]) -> dict:
    """``repeat_failures`` matched against the lessons and cut for the page.

    The match runs over EVERY failure before the lists are cut to ``MAX_ITEMS`` rows, so
    ``without_lesson`` and ``once_without_lesson`` count all of them and not the rows shown.
    """
    for it in (*full["items"], *full["once_items"]):
        it["recorded"] = None
    match_recorded(full["items"], entries)
    match_recorded(full["once_items"], entries)
    return {
        **full,
        "without_lesson": sum(1 for it in full["items"] if not it["recorded"]),
        "once_without_lesson": sum(1 for it in full["once_items"] if not it["recorded"]),
        "items": full["items"][:MAX_ITEMS], "once_items": full["once_items"][:MAX_ITEMS],
    }


# ── lessons ─────────────────────────────────────────────────────────────


def rule_of(body: str) -> str | None:
    """The lesson's prevention rule as one sentence, or None when the lesson names none.

    A lesson is a story plus a rule. An agent about to repeat the mistake needs the rule, not the
    story: the first sentence after the lesson's ``**Prevention.**`` (or ``**Rule:**``) marker.
    """
    found = _RULE.search(body)
    if not found:
        return None
    # The rule's paragraph: lessons wrap their lines, so the sentence may continue on the next one.
    paragraph = _BLANK_LINE.split(body[found.end():found.end() + RULE_PARAGRAPH_CHARS], maxsplit=1)[0]
    text = " ".join(paragraph.split())
    if not text:
        return None
    # The first sentence, unless it is a fragment ("Two rules.") that says nothing on its own.
    end = _SENTENCE_END.search(text, RULE_MIN_CHARS)
    rule = (text[: end.start() + 1] if end else text).strip()
    if len(rule) > RULE_CHARS:
        # Cut at a word, and say it was cut: a rule that stops mid-word reads as a different rule.
        rule = rule[: RULE_CHARS - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return rule or None


def _entry(path: str, day: str, title: str, body: str) -> dict:
    cls = _CLASS.search(body)
    guard = _GUARD.search(body)
    return {
        "date": day, "title": title.strip()[:160], "path": path,
        "cls": cls.group(1).lower() if cls else None,
        "guard": guard.group(1).strip()[:200] if guard else None,
        "debt": bool(_DEBT.search(body)),
        "rule": rule_of(body),
        # Only the start is kept for the text match: lesson text comes from followed repositories.
        "text": body[:ENTRY_TEXT_MAX].lower(),
    }


def parse_lessons(files: list[tuple[str, str, bool]], limit: int = LESSON_ENTRIES_MAX) -> list[dict]:
    """Lesson entries from ``(path, text, many)`` files, at most ``limit`` of them.

    ``many``: a lessons file whose ``## YYYY-MM-DD`` sections are separate
    lessons. Otherwise the file is one lesson, dated by its heading, a
    ``**Date:**`` line or its file name. Sections are read lazily, so a file
    of a hundred thousand one-line sections stops at the limit.
    """
    entries: list[dict] = []
    for path, text, many in files:
        if len(entries) >= limit:
            break
        if len(text) > LESSON_TEXT_MAX:
            continue  # bounded work per file; the caller counts it as skipped
        if path == LESSONS_LEARNED:
            start = len(entries)
            heads = _DOC_HEADING.finditer(text)
            current = next(heads, None)
            if current and not (_DOC_ID.match(current[1]) or _DOC_SESSION.fullmatch(current[1].strip())):
                for day, title, instruction in oak_sections(text, limit - len(entries)):
                    entry = _entry(path, day, title, title + "\n" + instruction)
                    entry["rule"] = None  # Guidance has not been approved for execution.
                    entry["source_note"] = instruction
                    entries.append(entry)
                continue
            while current is not None and len(entries) < limit:
                following = next(heads, None)
                end = following.start() if following else len(text)
                heading = current.group(1).strip()
                session = _DOC_SESSION.fullmatch(heading)
                note = text[current.end():end].strip()
                if (
                    not note or len(note) > ENTRY_TEXT_MAX or len(heading) > 160
                    or "\ufffd" in heading or "\ufffd" in note
                    or not (session or _DOC_ID.match(heading))
                ):
                    del entries[start:]  # Never import only part of an unsupported format.
                    break
                # Do not infer incident dates from historical references in prose.
                day = session.group(1) if session else ""
                entry = _entry(path, day, heading, text[current.start():end])
                entry["source_note"] = note
                entries.append(entry)
                current = following
            continue
        if many:
            heads = _LESSON_SECTION.finditer(text)
            current = next(heads, None)
            while current is not None and len(entries) < limit:
                following = next(heads, None)
                end = following.start() if following is not None else len(text)
                entry = _entry(path, current.group(2), current.group(3), text[current.start():end])
                if current["number"]:
                    # Numbered prose has no labeled rule. Preserve case for review only.
                    entry["source_note"] = text[current.end():end].strip()[:ENTRY_TEXT_MAX]
                entries.append(entry)
                current = following
            continue
        name = path.rsplit("/", 1)[-1]
        title = _TITLE.search(text)
        heading = title.group(1).strip() if title else name
        found = _FILE_DATE.match(heading) or _DATE_FIELD.search(text) or _FILE_DATE.match(name)
        if not found:
            continue
        heading = re.sub(r"^\d{4}-\d{2}-\d{2}\s*(?:[—–-]\s*)?", "", heading)
        entries.append(_entry(path, found.group(1), heading, text))
    return entries


def _name_words(slug: str) -> set[str]:
    words = set()
    for w in re.split(r"[-_]+", slug.lower()):
        if len(w) < 3 or w in _NAME_STOPWORDS:
            continue
        words.add(w[:-1] if w.endswith("s") and len(w) > 3 else w)
    return words


def split_suspects(counts: dict[str, int]) -> list[dict]:
    """Groups of class names that may name one class: two or more shared words
    covering most of the shorter name. Joined transitively. Only the most frequent
    ``SPLIT_NAMES_MAX`` names are compared, since the comparison is pairwise."""
    names = sorted(sorted(counts, key=lambda n: (-counts[n], n))[:SPLIT_NAMES_MAX])
    parent = {n: n for n in names}

    def root(n: str) -> str:
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    words = {n: _name_words(n) for n in names}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            shared = words[a] & words[b]
            shortest = min(len(words[a]), len(words[b]))
            if len(shared) >= 2 and shortest and len(shared) / shortest >= SPLIT_OVERLAP:
                parent[root(b)] = root(a)
    clusters: dict[str, list[str]] = defaultdict(list)
    for n in names:
        clusters[root(n)].append(n)
    out = [
        {"names": [[n, counts[n]] for n in sorted(members, key=lambda n: -counts[n])], "entries": sum(counts[n] for n in members)}
        for members in clusters.values() if len(members) > 1
    ]
    return sorted(out, key=lambda c: (-c["entries"], c["names"][0][0]))


def lesson_stats(entries: list[dict], today: date) -> dict:
    """Per-class counts, guards that did not hold, possible splits, and lessons per week."""
    by_class: dict[str, list[dict]] = defaultdict(list)
    for e in entries:
        if e["cls"]:
            by_class[e["cls"]].append(e)
    classes = []
    for cls, es in by_class.items():
        es.sort(key=lambda e: e["date"])
        guarded = [e for e in es if e["guard"]]
        since = guarded[0]["date"] if guarded else None
        after = sum(1 for e in es if since and e["date"] > since)
        if guarded:
            status = "held" if after == 0 else "broken"
        else:
            status = "debt" if any(e["debt"] for e in es) else "open"
        last = es[-1]
        classes.append({
            "name": cls, "entries": len(es), "first": es[0]["date"], "last": last["date"],
            "guard": guarded[-1]["guard"] if guarded else None, "guard_since": since, "after_guard": after,
            "status": status, "last_title": last["title"], "last_path": last["path"],
        })
    order = {"broken": 0, "open": 1, "debt": 2, "held": 3}
    shown = [c for c in classes if c["entries"] >= 3 or c["after_guard"] > 0]
    shown.sort(key=lambda c: (order[c["status"]], -c["after_guard"], -c["entries"], c["name"]))

    monday = today - timedelta(days=today.weekday())
    weeks = [(monday - timedelta(weeks=i)).isoformat() for i in range(WEEKS - 1, -1, -1)]
    per_week = {w: {"week": w, "lessons": 0, "repeats": 0} for w in weeks}
    seen: set[str] = set()
    for e in sorted(entries, key=lambda e: e["date"]):
        try:
            d = date.fromisoformat(e["date"])
        except ValueError:
            continue
        key = (d - timedelta(days=d.weekday())).isoformat()
        repeat = bool(e["cls"]) and e["cls"] in seen
        if e["cls"]:
            seen.add(e["cls"])
        if key in per_week:
            per_week[key]["lessons"] += 1
            per_week[key]["repeats"] += int(repeat)
    return {
        "entries": len(entries),
        "tagged": sum(1 for e in entries if e["cls"]),
        "classes_total": len(by_class),
        "classes": shown,
        "broken": sum(1 for c in classes if c["status"] == "broken"),
        "splits": split_suspects({c["name"]: c["entries"] for c in classes}),
        "weekly": [per_week[w] for w in weeks],
    }


def words_of(text: str) -> list[str]:
    """Lower-case words with punctuation dropped, so ``Backlog index stale. Run docs:work-records:generate``
    and a lesson that writes ``backlog index stale (run docs:work-records:generate)`` read alike."""
    return _WORD.findall((text or "").lower())


def _needles(item: dict) -> dict[str, bool]:
    """Distinctive pieces of a failure to look for in lessons, each with whether it can name a lesson alone.

    Test ids; every run of PHRASE_MIN_WORDS to PHRASE_MAX_WORDS words without numbers (a lesson quotes part of
    an error line, rarely all of it); hyphenated names such as ``migration-parity``. They are read from the
    error line, the failed step and the job names: a job GitHub gave no error line still names what it checks.

    Strong (enough on its own): a test id, and a phrase of the error or step that has STRONG_WORDS or more
    words or is a whole clause (``match_recorded`` also wants one of its words to be rare in the lessons). Weak
    (only adds to a lesson a strong needle found): a shorter part of a clause, a hyphenated name (``dam-safety``
    names a module, not a cause), and anything read from a job name (``unit-tests`` names a job). File paths are
    left out of the words: a lesson that names a file in the same folder is not about the same failure.
    A stable error code of the error line (``MIG-DEPLOY-002``) is strong too: a check gives one cause one code,
    so a lesson that quotes the code is about that cause, however it words the rest.
    """
    error = item.get("error") or ""
    out: dict[str, bool] = {m.lower(): True for m in _TEST_ID.findall(error)}
    out.update({code.lower(): True for code in error_codes(error)})

    def add(needle: str, strong: bool) -> None:
        out[needle] = out.get(needle, False) or strong

    names = [str(n) for n in (item.get("job_names") or [item.get("job")]) if n]
    for source, from_text in ((error, True), (item.get("step") or "", True), *((n, False) for n in names)):
        for clause in _CLAUSE_BREAK.split(_PATH.sub(" 0 ", source)):
            words = words_of(clause)
            for w in words:
                if "-" in w and len(w) >= SLUG_MIN_CHARS and not _DIGIT.search(w):
                    add(w, False)
            run: list[str] = []
            for word in [*words, "0"]:
                if not _DIGIT.search(word):
                    run.append(word)
                    continue
                for size in range(PHRASE_MIN_WORDS, min(PHRASE_MAX_WORDS, len(run)) + 1):
                    for start in range(len(run) - size + 1):
                        phrase = " ".join(run[start:start + size])
                        if len(phrase) >= PHRASE_MIN_CHARS:
                            add(phrase, from_text and (size >= STRONG_WORDS or size == len(run)))
                run = []
    return out


class _LessonIndex:
    """The lessons as word sets and punctuation-free text, built once per match over many failures."""

    def __init__(self, entries: list[dict]) -> None:
        self.entries = entries
        self.flat = [f" {' '.join(words_of(e['text']))} " for e in entries]
        self.by_word: dict[str, set[int]] = defaultdict(set)
        for i, flat in enumerate(self.flat):
            for w in set(flat.split()):
                self.by_word[w].add(i)
        # A phrase found in more lessons than this says nothing about which one applies ("is not a function").
        self.generic = max(GENERIC_MIN_LESSONS, int(len(entries) * GENERIC_SHARE))
        self._found: dict[str, list[int]] = {}

    def rare(self, word: str) -> bool:
        """Is this word in few enough lessons to say which one applies?"""
        return len(self.by_word.get(word, ())) <= self.generic

    def found(self, needle: str) -> list[int]:
        """The lessons whose text holds ``needle``: test ids as written, phrases word for word."""
        if needle not in self._found:
            if _TEST_ID.fullmatch(needle):
                hits = [i for i, e in enumerate(self.entries) if needle in e["text"]]
            else:
                words = needle.split()
                pool = set.intersection(*(self.by_word.get(w, set()) for w in words)) if words else set()
                hits = sorted(i for i in pool if f" {needle} " in self.flat[i])
            self._found[needle] = hits
        return self._found[needle]


def match_recorded(items: list[dict], entries: list[dict]) -> None:
    """Fill each failure's ``recorded`` with the lesson that names it best.

    A needle found in many lessons counts for little (weight one over the lessons it is in) and one found in
    more than ``generic`` lessons not at all; the lesson with the highest sum wins, the newest on a tie.
    ``match`` is the longest needle that lesson holds, so the page can show why it matched.
    """
    if not entries:
        return
    index = _LessonIndex(entries)
    for item in items:
        score: dict[int, float] = defaultdict(float)
        best: dict[int, str] = {}
        named: set[int] = set()  # lessons a strong needle found
        for needle, strong in _needles(item).items():
            hits = index.found(needle)
            if not hits or len(hits) > index.generic:
                continue
            # "is not a function", "expected true to be false": common words, few of them, so it names no lesson
            # alone. "backlog index stale run docs" is common words too, but enough of them to be one sentence.
            words = needle.split()
            content = [w for w in words if w not in _NAME_STOPWORDS]
            strong = strong and (bool(_TEST_ID.fullmatch(needle)) or len(content) >= STRONG_WORDS
                                 or any(index.rare(w) for w in words))
            for i in hits:
                score[i] += 1 / len(hits)
                if strong:
                    named.add(i)
                    if len(needle) > len(best.get(i, "")):
                        best[i] = needle
        score = {i: s for i, s in score.items() if i in named}
        if not score:
            continue
        top = max(score, key=lambda i: (round(score[i], 9), entries[i]["date"]))
        e = entries[top]
        item["recorded"] = {
            "date": e["date"], "title": e["title"], "path": e["path"], "match": best[top],
            "before_first": bool(e["date"]) and e["date"] < (item.get("first") or "")[:10],
            "rule": e.get("rule"), "cls": e.get("cls"),
        }


def lesson_for_failure(error: str, entries: list[dict]) -> dict | None:
    """The newest lesson that names this failure (the page's own text match), with its rule.

    Asked at the moment a check fails, so the agent or person looking at the failure gets the one
    lesson that applies, and nothing when none does.
    """
    item: dict = {"error": error, "recorded": None}
    match_recorded([item], entries)
    return item["recorded"]


SERVE_MATCH = "match"  # asked with a failure's error text
SERVE_LIVE = "live"  # shown in the live list


def served_summary(rows: list[dict], entries: list[dict], *, limit: int = MAX_ITEMS) -> dict:
    """What serving lessons did: how often a failure was asked about, how often a lesson answered,
    and for each served lesson whether its class was recorded again afterwards.

    ``rows`` are the kept serving rows (``CiStore.load_lesson_serves``). "Recorded again" counts
    lessons of the same class dated after the day the lesson was first served: the mistake was
    made again although its rule had been shown. A lesson with no class cannot be followed.
    """
    asked = sum(r["served"] for r in rows if r["source"] == SERVE_MATCH)
    matched = sum(r["served"] for r in rows if r["source"] == SERVE_MATCH and r["title"])
    live = sum(r["served"] for r in rows if r["source"] == SERVE_LIVE)
    by_class: dict[str, list[str]] = defaultdict(list)
    for e in entries:
        if e["cls"]:
            by_class[e["cls"]].append(e["date"])
    groups: dict[tuple[str, str, str], dict] = {}
    for r in rows:
        if not r["title"]:
            continue
        g = groups.setdefault((r["path"], r["date"], r["title"]), {
            "path": r["path"], "date": r["date"], "title": r["title"], "class": r["cls"] or None,
            "served": 0, "at_failure": 0, "in_live_list": 0, "first_served": r["day"], "last_served": r["day"],
        })
        g["served"] += r["served"]
        g["at_failure" if r["source"] == SERVE_MATCH else "in_live_list"] += r["served"]
        g["first_served"], g["last_served"] = min(g["first_served"], r["day"]), max(g["last_served"], r["day"])
        g["class"] = g["class"] or (r["cls"] or None)
    items = []
    for g in groups.values():
        cls = g["class"]
        g["recorded_again"] = sum(1 for d in by_class.get(cls, []) if d > g["first_served"]) if cls else None
        items.append(g)
    items.sort(key=lambda g: (g["served"], g["last_served"]), reverse=True)
    followed = {g["class"]: g["recorded_again"] for g in items if g["class"]}
    return {
        "asked": asked, "matched": matched, "unmatched": asked - matched, "live_shown": live,
        "classes_followed": len(followed), "classes_recorded_again": sum(1 for n in followed.values() if n),
        "items": items[:limit], "total": len(items), "has_more": len(items) > limit,
    }


# arch:deterministic — lessons served into an agent's context: how many at most, and within how many characters
LIVE_LESSONS_MAX = 8
LIVE_CHARS_MAX = 1200


def live_lessons(entries: list[dict], today: date, *, days: int = WINDOW_DAYS, limit: int = LIVE_LESSONS_MAX,
                 max_chars: int = LIVE_CHARS_MAX) -> dict:
    """The few lesson classes that are live now, each as one rule: a small block for an agent's context.

    Live: the class was recorded again inside the window and either its guard did not hold or it has
    come back (two or more lessons). Guards that failed come first, then the most repeated, then the
    newest. A class whose newest lesson states no rule is counted and left out, and so is whatever
    does not fit in ``max_chars``: the block has a budget, and it says what it left out.
    """
    cutoff = (today - timedelta(days=days)).isoformat()
    by_class: dict[str, list[dict]] = defaultdict(list)
    for e in entries:
        if e["cls"]:
            by_class[e["cls"]].append(e)
    live = []
    for cls, es in by_class.items():
        es = sorted(es, key=lambda e: e["date"])
        last = es[-1]
        if last["date"] < cutoff:
            continue
        guarded = [e for e in es if e["guard"]]
        after = sum(1 for e in es if guarded and e["date"] > guarded[0]["date"])
        if after == 0 and len(es) < 2:
            continue
        live.append({
            "class": cls, "lessons": len(es), "guard_failed": after > 0, "date": last["date"],
            "rule": last.get("rule"), "title": last["title"], "path": last["path"],
        })
    live.sort(key=lambda c: (c["guard_failed"], c["lessons"], c["date"]), reverse=True)
    items, used, no_rule = [], 0, 0
    for c in live:
        if not c["rule"]:
            no_rule += 1
            continue
        cost = len(c["rule"]) + len(c["class"]) + 8
        if len(items) >= limit or used + cost > max_chars:
            continue
        items.append(c)
        used += cost
    return {
        "items": items, "live_classes": len(live), "without_rule": no_rule,
        "left_out": len(live) - no_rule - len(items), "window_days": days, "chars": used,
    }
