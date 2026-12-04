"""Markdown rendering of a :class:`ComparisonReport`, with the words AI Studio shows."""

from __future__ import annotations

from mistralai.evaluations.comparison import (
    PASS_STATISTIC,
    ComparedCandidate,
    ComparedRun,
    ComparisonGoalSide,
    ComparisonMetric,
    ComparisonReport,
    decision_label,
    verdict_label,
)

_PROVEN_VERDICTS = {"better", "worse"}
# Statistics that are shares of records (0 to 1), shown as percentages.
_SHARE_STATISTIC_PREFIXES = ("pass_at_", "pass_k_")


def report_to_markdown(report: ComparisonReport) -> str:
    lines = [f"# Comparison against {_escape(report.baseline.name)}"]
    if report.url:
        lines += ["", f"[Open in AI Studio]({report.url})"]
    for candidate in report.candidates:
        lines += ["", *_candidate_section(report.baseline, candidate)]
    return "\n".join(lines) + "\n"


def _candidate_section(baseline: ComparedRun, candidate: ComparedCandidate) -> list[str]:
    run = candidate.run
    lines = [
        f"## {_escape(run.name)} vs {_escape(baseline.name)}",
        "",
        f"**Verdict: {decision_label(candidate.gate.decision)}.** {candidate.summary}",
    ]
    if candidate.gate.decision != "pass" and candidate.gate.reasons:
        lines.append("")
        lines += [f"- {reason.message}" for reason in candidate.gate.reasons]
    if candidate.comparability:
        lines.append("")
        lines += [f"> ⚠️ {check.message}" for check in candidate.comparability]

    in_gate = [metric for metric in candidate.metrics if metric.counts_in_gate]
    outside_gate = [metric for metric in candidate.metrics if not metric.counts_in_gate]
    if in_gate:
        lines += ["", *_metric_table(baseline, run, in_gate)]
    if outside_gate:
        lines += ["", "**Not counted in the verdict**", "", *_metric_table(baseline, run, outside_gate)]
    goals = _goal_lines(baseline, run, candidate.metrics)
    if goals:
        lines += ["", "**Goals** (whole run)", "", *goals]
    lines += ["", _records_line(baseline, candidate)]
    return lines


def _metric_table(baseline: ComparedRun, candidate: ComparedRun, metrics: list[ComparisonMetric]) -> list[str]:
    lines = [
        f"| Metric | {_escape(baseline.name)} | {_escape(candidate.name)} | Change | Verdict |",
        "|---|---:|---:|---:|---|",
    ]
    for metric in metrics:
        share = _is_share(metric.id.statistic)
        lines.append(
            "| "
            + " | ".join(
                [
                    _escape(str(metric.id)),
                    _value(metric.baseline, share=share),
                    _value(metric.candidate, share=share),
                    _delta(metric.delta, share=share),
                    _verdict_cell(metric),
                ]
            )
            + " |"
        )
    return lines


def _verdict_cell(metric: ComparisonMetric) -> str:
    label = verdict_label(metric.verdict)
    details = []
    # Only metrics that count in the gate get a Holm-adjusted p-value; the others are decided on the raw one.
    p_value = metric.evidence.adjusted_p_value
    if p_value is None:
        p_value = metric.evidence.p_value
    if metric.verdict in _PROVEN_VERDICTS and p_value is not None:
        details.append(f"p = {p_value:.2g}")
    if metric.flips and (metric.flips.pass_to_fail or metric.flips.fail_to_pass):
        details.append(f"{metric.flips.pass_to_fail} pass → fail, {metric.flips.fail_to_pass} fail → pass")
    if metric.verdict == "not_enough_data":
        pairs = metric.evidence.pairs
        details.append(f"{pairs} pair" if pairs == 1 else f"{pairs} pairs")
    if not details:
        return label
    return f"{label} ({', '.join(details)})"


def _goal_lines(baseline: ComparedRun, candidate: ComparedRun, metrics: list[ComparisonMetric]) -> list[str]:
    lines = []
    seen: set[str] = set()
    for metric in metrics:
        goal = metric.goal
        if goal is None or metric.id.evaluator in seen:
            continue
        seen.add(metric.id.evaluator)
        side = goal.candidate or goal.baseline
        rules = " and ".join(str(rule) for rule in side.rules) if side else ""
        lines.append(
            f"- {_escape(metric.id.evaluator)}: {rules or 'no rule'}. "
            f"{_escape(baseline.name)}: {_met(goal.baseline)}. {_escape(candidate.name)}: {_met(goal.candidate)}."
        )
    return lines


def _met(side: ComparisonGoalSide | None) -> str:
    if side is None or side.met is None:
        return "not evaluated"
    return "met" if side.met else "not met"


def _records_line(baseline: ComparedRun, candidate: ComparedCandidate) -> str:
    records = candidate.records
    parts = [f"{records.matched} records compared"]
    if records.set_aside:
        parts.append(f"{records.set_aside} set aside")
    if records.only_in_baseline:
        parts.append(f"{records.only_in_baseline} only in {_escape(baseline.name)}")
    if records.only_in_candidate:
        parts.append(f"{records.only_in_candidate} only in {_escape(candidate.run.name)}")
    line = "Records: " + ", ".join(parts) + "."
    failed = [
        f"{_escape(run.name)} {run.failed_record_count}"
        for run in (baseline, candidate.run)
        if run.failed_record_count is not None
    ]
    if failed:
        line += " Failed records: " + ", ".join(failed) + "."
    return line


def _is_share(statistic: str) -> bool:
    return statistic == PASS_STATISTIC or statistic.startswith(_SHARE_STATISTIC_PREFIXES)


def _value(value: float | None, *, share: bool) -> str:
    if value is None:
        return "–"
    if share:
        return f"{value * 100:.1f}%"
    return f"{value:.4g}"


def _delta(value: float | None, *, share: bool) -> str:
    if value is None:
        return "–"
    if value == 0:
        return "0"
    if share:
        return f"{value * 100:+.1f} pts"
    return f"{value:+.4g}"


def _escape(text: str) -> str:
    return text.replace("|", "\\|")
