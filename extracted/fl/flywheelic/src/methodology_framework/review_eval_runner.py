"""Runner and grader for the review-skill eval suite.

The suite runs the real (unmodified) ``flywheel-pr-review`` skill against the fixture cases
under ``tests/fixtures/review_evals/`` via ``claude plugin eval``, then grades the run's JSON
result document deterministically:

* a case passes when it ran without error and every one of its graders passed;
* the suite passes when the pass rate meets ``--threshold`` (default 5/6) — deliberately below
  1.0, so the lane reports a rate rather than being 100%-or-red;
* a run that never reached the model (auth failure, cost abort, unresolved plugin) is
  INCONCLUSIVE rather than a failure, because it says nothing about the skill's judgment.

The lane is advisory: ``grade``/``run`` exit non-zero only when the runner itself cannot do its
job (missing result document, unusable JSON), never because the suite scored below threshold.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

DEFAULT_EVAL_DIR = "tests/fixtures/review_evals"
DEFAULT_CASE_COUNT = 16
DEFAULT_THRESHOLD = 5 / 6
RESULT_FILENAME = "review-eval-result.json"
REPORT_FILENAME = "review-eval-report.html"
ALLOWED_RUNS = (1, 2, 3)
CLAUDE_EARLY_ACCESS_ENV = "CLAUDE_CODE_WALNUT_SPIRE"

PASS = "PASS"
FAIL = "FAIL"
INCONCLUSIVE = "INCONCLUSIVE"

_INCONCLUSIVE_PARTIAL_REASONS = frozenset({"auth_failed", "cost_limit", "plugin_unresolved"})


@dataclass(frozen=True)
class GraderResult:
    """One grader's verdict within a case."""

    name: str
    passed: bool | None
    detail: str = ""


@dataclass(frozen=True)
class CaseResult:
    """One eval case's outcome, after applying the suite's pass rule."""

    name: str
    score: float | None
    graders: tuple[GraderResult, ...] = ()
    error: str = ""
    failed_trace_paths: tuple[Path, ...] = ()

    @property
    def passed(self) -> bool:
        if self.error:
            return False
        if not self.graders:
            return self.score is not None and self.score >= 1.0
        return all(grader.passed for grader in self.graders)

    @property
    def failed_graders(self) -> tuple[str, ...]:
        return tuple(grader.name for grader in self.graders if not grader.passed)


@dataclass(frozen=True)
class RunReport:
    """The fields of a ``claude plugin eval`` result document this suite depends on.

    Unknown and newly added fields are ignored, and every optional field has a default, so an
    additive change to the upstream schema does not break grading.
    """

    schema_version: int | None = None
    claude_version: str = ""
    duration_seconds: float | None = None
    cost_usd: float | None = None
    partial: bool = False
    partial_reason: str = ""
    ablation: str = ""
    plugin_problems: tuple[str, ...] = ()
    plugins_resolved: int = 0
    cases: tuple[CaseResult, ...] = ()
    reported_pass_rate: float | None = None


@dataclass(frozen=True)
class SuiteVerdict:
    """The advisory verdict the CI job reports."""

    status: str
    threshold: float
    cases: tuple[CaseResult, ...]
    report: RunReport
    notes: tuple[str, ...] = field(default=())

    @property
    def cases_total(self) -> int:
        return len(self.cases)

    @property
    def cases_passed(self) -> int:
        return sum(1 for case in self.cases if case.passed)

    @property
    def pass_rate(self) -> float:
        if not self.cases:
            return 0.0
        return self.cases_passed / self.cases_total


def _as_float(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _as_str(value: object) -> str:
    return value if isinstance(value, str) else ""


def _parse_graders(raw: object) -> tuple[GraderResult, ...]:
    if not isinstance(raw, list):
        return ()
    graders: list[GraderResult] = []
    for entry in raw:
        if not isinstance(entry, Mapping):
            continue
        item = cast(Mapping[str, Any], entry)
        name = _as_str(item.get("name")) or _as_str(item.get("id")) or _as_str(item.get("type"))
        passed = item.get("passed")
        graders.append(
            GraderResult(
                name=name or "grader",
                passed=passed if isinstance(passed, bool) else None,
                detail=_as_str(item.get("explanation")) or _as_str(item.get("detail")),
            )
        )
    return tuple(graders)


def _graded_runs(case: Mapping[str, Any]) -> tuple[Mapping[str, Any], ...]:
    """The runs whose graders decide the case.

    A result document reports per-run outcomes under ``arms``, keyed by ablation arm; the
    case's own ``graders`` list holds the grader *definitions*, which carry no verdict. The
    suite runs ``--ablation none``, so the skill-present arm is the only one graded.
    """

    arms = case.get("arms")
    if not isinstance(arms, Mapping):
        return ()
    by_arm = cast(Mapping[str, Any], arms)
    for runs in (by_arm.get("with"), *by_arm.values()):
        if isinstance(runs, list) and runs:
            return tuple(run for run in runs if isinstance(run, Mapping))
    return ()


def _merge_graders(runs: tuple[Mapping[str, Any], ...]) -> tuple[GraderResult, ...]:
    """One verdict per grader across a case's runs: a grader passes only if every run did."""

    merged: dict[str, GraderResult] = {}
    for run in runs:
        for grader in _parse_graders(run.get("graders")):
            seen = merged.get(grader.name)
            if seen is None or (seen.passed and not grader.passed):
                merged[grader.name] = grader
    return tuple(merged.values())


def _failed_trace_paths(runs: tuple[Mapping[str, Any], ...]) -> tuple[Path, ...]:
    return tuple(
        Path(trace)
        for run in runs
        if (trace := _as_str(run.get("tracePath")))
        and any(not grader.passed for grader in _parse_graders(run.get("graders")))
    )


def _parse_case(item: Mapping[str, Any]) -> CaseResult:
    name = _as_str(item.get("name")) or "<unnamed>"
    runs = _graded_runs(item)
    if not runs:
        return CaseResult(
            name=name,
            score=_as_float(item.get("score")),
            graders=_parse_graders(item.get("graders")),
            error=_as_str(item.get("error")),
            failed_trace_paths=_failed_trace_paths((item,)),
        )

    aggregates_raw = item.get("aggregates")
    aggregates: Mapping[str, Any] = (
        aggregates_raw if isinstance(aggregates_raw, Mapping) else cast(Mapping[str, Any], {})
    )
    scores = [
        score for score in (_as_float(run.get("score")) for run in runs) if score is not None
    ]
    fallback = min(scores) if scores else None
    return CaseResult(
        name=name,
        score=_as_float(aggregates.get("score")) if aggregates else fallback,
        graders=_merge_graders(runs),
        error=next((_as_str(run.get("error")) for run in runs if _as_str(run.get("error"))), ""),
        failed_trace_paths=_failed_trace_paths(runs),
    )


def _parse_cases(raw: object) -> tuple[CaseResult, ...]:
    if not isinstance(raw, list):
        return ()
    return tuple(
        _parse_case(cast(Mapping[str, Any], entry)) for entry in raw if isinstance(entry, Mapping)
    )


def parse_result(document: Mapping[str, Any]) -> RunReport:
    """Read a ``claude plugin eval`` result document, tolerating optional/additive fields."""

    suite_raw = document.get("suite")
    suite: Mapping[str, Any] = suite_raw if isinstance(suite_raw, Mapping) else {}
    plugins_raw = suite.get("plugins")
    plugins: list[Any] = plugins_raw if isinstance(plugins_raw, list) else []
    problems: list[str] = []
    for plugin in plugins:
        if not isinstance(plugin, Mapping):
            continue
        entry = cast(Mapping[str, Any], plugin)
        problem = _as_str(entry.get("problem"))
        if problem:
            problems.append(f"{_as_str(entry.get('name')) or entry.get('path')}: {problem}")

    aggregates_raw = document.get("aggregates")
    aggregates: Mapping[str, Any] = aggregates_raw if isinstance(aggregates_raw, Mapping) else {}

    return RunReport(
        schema_version=int(document["schemaVersion"])
        if isinstance(document.get("schemaVersion"), int)
        else None,
        claude_version=_as_str(document.get("claudeVersion")),
        duration_seconds=_as_float(document.get("durationSeconds")),
        cost_usd=_as_float(document.get("costUsd")),
        partial=bool(document.get("partial")),
        partial_reason=_as_str(document.get("partialReason")),
        ablation=_as_str(suite.get("ablation")),
        plugin_problems=tuple(problems),
        plugins_resolved=len(plugins),
        cases=_parse_cases(document.get("cases")),
        reported_pass_rate=_as_float(aggregates.get("overallPassRate")),
    )


def grade(
    report: RunReport,
    *,
    threshold: float = DEFAULT_THRESHOLD,
    expected_cases: int = DEFAULT_CASE_COUNT,
) -> SuiteVerdict:
    """Apply the suite's pass rules to a parsed run report."""

    notes: list[str] = []
    inconclusive = False

    if report.plugins_resolved == 0:
        notes.append("No plugin resolved: the review skill was never loaded.")
        inconclusive = True
    for problem in report.plugin_problems:
        notes.append(f"Plugin problem — {problem}")
        inconclusive = True
    if report.partial:
        reason = report.partial_reason or "unknown"
        notes.append(f"Run was partial (reason: {reason}).")
        if reason in _INCONCLUSIVE_PARTIAL_REASONS:
            inconclusive = True
    if not report.cases:
        notes.append("No cases ran.")
        inconclusive = True
    elif len(report.cases) < expected_cases:
        notes.append(
            f"Only {len(report.cases)} of {expected_cases} cases ran; "
            "the pass rate covers the cases that ran."
        )

    status = INCONCLUSIVE if inconclusive else FAIL
    verdict = SuiteVerdict(
        status=status,
        threshold=threshold,
        cases=report.cases,
        report=report,
        notes=tuple(notes),
    )
    if inconclusive:
        return verdict
    status = PASS if verdict.pass_rate >= threshold else FAIL
    return SuiteVerdict(
        status=status,
        threshold=threshold,
        cases=report.cases,
        report=report,
        notes=tuple(notes),
    )


def _read_last_message(path: Path) -> str | None:
    """Match Claude's last_message grader: take the final assistant event with text."""
    last_message = None
    try:
        with path.open(encoding="utf-8") as trace:
            for line in trace:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(event, dict) or event.get("type") != "assistant":
                    continue
                message = event.get("message")
                content = message.get("content") if isinstance(message, dict) else None
                if not isinstance(content, list):
                    continue
                texts = [
                    _as_str(block.get("text"))
                    for block in content
                    if isinstance(block, dict) and block.get("type") == "text"
                ]
                if texts:
                    last_message = "\n".join(texts)
    except (OSError, UnicodeError):
        return None
    return last_message


def _render_failed_messages(verdict: SuiteVerdict) -> str:
    sections: list[str] = []
    for case in verdict.cases:
        if not case.failed_graders:
            continue
        messages = [
            message
            for path in case.failed_trace_paths
            if (message := _read_last_message(path)) is not None
        ]
        if messages:
            sections.append(f"### `{case.name}` — last_message\n\n")
        for message in messages:
            longest_run = max((len(run) for run in re.findall(r"`+", message)), default=0)
            fence = "`" * max(3, longest_run + 1)
            sections.append(f"{fence}text\n{message}\n{fence}\n\n")
    return "".join(sections)


def render_summary(verdict: SuiteVerdict) -> str:
    """Render the GitHub job summary: per-case results, pass rate, threshold verdict."""

    report = verdict.report
    lines: list[str] = ["## Review-skill eval suite (advisory)", ""]
    lines.append(
        f"**{verdict.status}** — {verdict.cases_passed}/{verdict.cases_total} cases passed "
        f"({verdict.pass_rate:.0%}), threshold {verdict.threshold:.0%}."
    )
    lines.append("")
    lines.append("| Case | Result | Failing graders |")
    lines.append("| --- | --- | --- |")
    for case in verdict.cases:
        detail = ", ".join(case.failed_graders) or (case.error or "—")
        lines.append(f"| `{case.name}` | {'pass' if case.passed else 'fail'} | {detail} |")
    lines.append("")

    meta: list[str] = []
    if report.claude_version:
        meta.append(f"claude {report.claude_version}")
    if report.ablation:
        meta.append(f"ablation {report.ablation}")
    if report.cost_usd is not None:
        meta.append(f"cost ${report.cost_usd:.2f}")
    if report.duration_seconds is not None:
        meta.append(f"{report.duration_seconds:.0f}s")
    if meta:
        lines.append(" · ".join(meta))
        lines.append("")

    for note in verdict.notes:
        lines.append(f"> {note}")
    if verdict.notes:
        lines.append("")
    lines.append(
        "This lane is advisory: it never blocks a merge. A failing case means the review skill "
        "missed a seeded defect or spoke up on a clean change — read the per-case graders above "
        "and the run's HTML report artifact."
    )
    return "\n".join(lines) + "\n"


# Every value that reaches the eval argv or a filesystem read is checked against this shape
# first: path-like tokens and glob metacharacters only. Shell metacharacters, whitespace and
# `..` are rejected, so an operator-supplied flag can neither smuggle a second command nor
# reach outside the working tree.
_SAFE_ARGUMENT = re.compile(r"/?[A-Za-z0-9][A-Za-z0-9._/*?\[\]=-]*")


def _checked(label: str, value: str) -> str:
    if not _SAFE_ARGUMENT.fullmatch(value) or ".." in value:
        raise ValueError(f"{label} is not a permitted value: {value!r}")
    return value


def build_command(
    *,
    eval_dir: str = DEFAULT_EVAL_DIR,
    result_path: Path,
    runs: int = 1,
    model: str = "",
    case_glob: str = "",
    max_cost_usd: float | None = None,
    output_dir: Path | None = None,
    report_path: Path | None = None,
    claude_bin: str = "claude",
) -> list[str]:
    """Build the ``claude plugin eval`` argv for the suite.

    ``--ablation none`` keeps the deterministic graders scored (and halves the model spend);
    ``--threshold 0`` hands the pass/fail decision to :func:`grade`, which reports a suite pass
    rate instead of the CLI's per-case 100%-or-red default; ``--keep-temp`` retains the traces
    long enough to report failing responses. The tool grants mirror the read-only set the
    consumer review workflow gives the skill.
    """

    argv = [
        _checked("claude_bin", claude_bin),
        "plugin",
        "eval",
        "--eval-dir",
        _checked("eval_dir", eval_dir),
        "--ablation",
        "none",
        "--scaffold",
        "--keep-temp",
        "--no-publish",
        "--threshold",
        "0",
        "--runs",
        str(int(runs)),
        "--allow-tools",
        "Bash(git diff:*)",
        "Bash(git log:*)",
        "Bash(git show:*)",
        "--json",
        _checked("result", str(result_path)),
    ]
    if model:
        argv += ["--model", _checked("model", model)]
    if case_glob:
        argv += ["--case", _checked("case", case_glob)]
    if max_cost_usd is not None:
        argv += ["--max-cost-usd", str(float(max_cost_usd))]
    if output_dir is not None:
        argv += ["--output-dir", _checked("output_dir", str(output_dir))]
    if report_path is not None:
        argv += ["--report", _checked("report", str(report_path))]
    return argv


def load_result(path: Path) -> RunReport:
    resolved = (Path.cwd() / _checked("result", str(path))).resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"{path} is not a readable result document.")
    document = json.loads(resolved.read_text(encoding="utf-8"))
    if not isinstance(document, Mapping):
        raise ValueError(f"{path} does not contain a JSON object.")
    return parse_result(cast(Mapping[str, Any], document))


def _emit(verdict: SuiteVerdict, summary_path: Path | None) -> None:
    summary = render_summary(verdict)
    messages = _render_failed_messages(verdict)
    sys.stdout.write(summary)
    if messages:
        if os.environ.get("GITHUB_ACTIONS") == "true":
            token = uuid.uuid4().hex
            sys.stdout.write(f"::stop-commands::{token}\n\n{messages}::{token}::\n")
        else:
            sys.stdout.write("\n" + messages)
    target = summary_path
    if target is None:
        env_summary = os.environ.get("GITHUB_STEP_SUMMARY", "")
        target = Path(env_summary) if env_summary else None
    if target is not None:
        with target.open("a", encoding="utf-8") as handle:
            handle.write(summary)
            if messages:
                handle.write("\n" + messages)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    for name in ("run", "grade"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
        cmd.add_argument("--expected-cases", type=int, default=DEFAULT_CASE_COUNT)
        cmd.add_argument("--summary-file", type=Path, default=None)
        if name == "run":
            # `run` takes no path or model knobs: the eval directory, the result document, the
            # report and the model are the module's own constants, so nothing an operator types
            # reaches the eval argv except the run count, which is one of a fixed set.
            cmd.add_argument("--runs", type=int, choices=ALLOWED_RUNS, default=1)
        else:
            cmd.add_argument("--result", type=Path, default=Path(RESULT_FILENAME))

    args = parser.parse_args(argv)
    result_path = Path(RESULT_FILENAME) if args.command == "run" else args.result

    if args.command == "run":
        command = build_command(
            result_path=Path(RESULT_FILENAME),
            # the value handed to the argv comes out of the allow-list, not out of argv
            runs=ALLOWED_RUNS[ALLOWED_RUNS.index(args.runs)],
            report_path=Path(REPORT_FILENAME),
        )
        env = dict(os.environ)
        env.setdefault(CLAUDE_EARLY_ACCESS_ENV, "1")
        print("+ " + " ".join(command), flush=True)
        # A fixed argv of module constants, run without a shell.
        completed = subprocess.run(command, env=env, check=False, shell=False)
        if not result_path.exists():
            print(
                f"::error::claude plugin eval exited {completed.returncode} without writing "
                f"{result_path}; nothing to grade.",
                file=sys.stderr,
            )
            return 1

    if not result_path.exists():
        print(f"::error::result document {result_path} not found.", file=sys.stderr)
        return 1

    verdict = grade(
        load_result(result_path),
        threshold=args.threshold,
        expected_cases=args.expected_cases,
    )
    _emit(verdict, args.summary_file)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
