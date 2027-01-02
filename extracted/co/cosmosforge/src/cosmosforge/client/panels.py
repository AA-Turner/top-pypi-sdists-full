"""Compact, text-safe presentation of evaluation reports."""

import json
from itertools import chain
from time import time

from rich.console import Console
from rich.table import Table
from rich.text import Text

from cosmosforge.client.formatting.live_progress import describe, log_excerpt
from cosmosforge.client.ladder import add_ladder_checks
from cosmosforge.core.images.policy.dependencies import reported_dependency_error
from cosmosforge.core.internal_analysis import EVIDENCE_CHECKS, MODEL_CHECKS


def _error_summary(message: str, details: bool) -> str:
    if details or reported_dependency_error(message):
        return message
    first_line, separator, _ = message.strip().partition("\n")
    if separator or len(first_line) > 160:
        return first_line[:157].rstrip() + "..."
    return first_line


def _progress_text(task: dict, details: bool) -> str:
    progress = task.get("progress") or {}
    if not progress:
        return ""
    stage = " ".join(filter(None, (progress.get("role"), progress.get("stage"))))
    parts = [stage]
    rate = progress.get("bytes_per_second")
    if rate:
        parts.append(f"{rate / 1_000_000:.1f} MB/s" if rate >= 100_000 else f"{rate / 1000:.0f} kB/s")
    step = progress.get("step")
    is_log_path = step and (progress.get("log_source") or "").endswith(step)
    if details or not is_log_path:
        parts.append(step)
    if not details:
        parts.append(log_excerpt(progress))
    age = max(0, int(time() - progress["updated_at"]))
    parts.append(f"{age}s ago" if age < 60 else f"{age // 60}m ago")
    text = " · ".join(filter(None, parts))
    if details and (lines := progress.get("log_lines")):
        text += "\n" + "\n".join("  " + line for line in lines)
    return text


def print_run_results(run_id: str, data: dict, *, details: bool = False) -> None:
    console = Console()
    meta = data.get("meta") or {}
    submitted = meta.get("task_ids") or []
    if meta.get("source_path"):
        import copy
        from pathlib import Path
        data = copy.deepcopy(data)
        source_tasks = meta.get("source_tasks", {})
        def source(ident):
            relative = source_tasks.get(ident)
            return str(Path(meta["source_path"]) / relative) if relative and relative != "." else meta["source_path"] if relative == "." else ident
        submitted = [source(ident) for ident in submitted]
        for task in data.get("tasks", []):
            task["task_id"] = source(task["task_id"])
        report = data.get("report")
        if isinstance(report, dict):
            for task in report.get("tasks", [report]):
                if "task_id" in task:
                    task["task_id"] = source(task["task_id"])
            for error in report.get("errors", []):
                error["task_id"] = source(error["task_id"])
        console.print(f"Path: {meta['source_path']}", markup=False)
    summary = f"{run_id}: {data.get('state', 'unknown')}"
    if data.get("total") is not None:
        downloading = min(data.get("downloading", 0), data.get("running", 0))
        summary += (f" | {data.get('completed', 0)}/{data['total']} done, "
                    f"{data.get('error', 0)} errors, "
                    f"{data.get('running', 0) - downloading} running, "
                    f"{downloading} downloading, {data.get('queued', 0)} queued, "
                    f"{data.get('cancelled', 0)} cancelled")
    console.print(summary, markup=False)
    live_progress = {entry.get("task_id"): entry for entry in data.get("live_progress") or []}
    if details:
        for entry in live_progress.values():
            console.print(f"Latest: {describe(entry)}", markup=False)

    report = data.get("report")
    reports = report.get("tasks", [report]) if isinstance(report, dict) else report or []
    report_errors = report.get("errors", []) if isinstance(report, dict) else []
    task_numbers = {}
    visible = (task.get("task_id") for task in chain(data.get("tasks", []), reports, report_errors))
    for ident in chain(submitted, visible):
        if ident and ident not in task_numbers:
            task_numbers[ident] = f"#{len(task_numbers) + 1}"
    add_ladder_checks(report)
    analyses = [c["harbor_report"]["tbs"] for t in reports for c in t.get("checks", [])
                if (c.get("harbor_report") or {}).get("tbs")]
    if analyses:
        from collections import Counter
        counts = Counter(a["verdict"] for a in analyses)
        console.print("TBS · " + " | ".join(f"{v} {k}" for k, v in counts.items()), markup=False)
    if any(task.get("kind") != "rollout" and
           any(c.get("name") not in EVIDENCE_CHECKS for c in task.get("checks", [])) for task in reports):
        ladders = [next((check["ladder_check"].get("passed")
                        for check in task.get("checks", []) if check.get("ladder_check")), None)
                   for task in reports]
        passed = sum(value is True for value in ladders)
        failed = sum(value is False for value in ladders)
        total = max(data.get("total") or 0, len(reports), len(data.get("tasks", [])))
        console.print(f"Ladder: {passed} PASS | {failed} FAIL | "
                      f"{total - passed - failed} unavailable / pending | {total} tasks")
    if meta.get("trace_audit_run_id"):
        console.print(f"Trace audit · {meta.get('trace_audit_error') or meta['trace_audit_run_id']}", markup=False)
    if isinstance(report, dict) and (stats := report.get("trace_audit_summary")):
        console.print(f"Trace audit · {stats['audited']} audited · {stats['verdicts']} · "
                      f"primary causes {stats['primary']} · effective {stats['effective']['successes']}/"
                      f"{stats['effective']['n']}", markup=False)
    if isinstance(report, dict) and (stats := report.get("tbs_summary")):
        console.print(f"Trace coverage {stats['traces'].get('complete', 0)}/{stats['analyzed']} · "
                      f"{stats['trials']} trajectories · {stats['events']} events")
        for label in ("abilities", "risks"):
            grid = Table(title=label.title() + " · task counts")
            grid.add_column("Axis")
            keys = (["0", "1", "2", "3", "4", "5", "unknown"] if label == "abilities"
                    else ["confirmed", "suspected", "cleared", "unknown"])
            for key in keys:
                grid.add_column(key, justify="right")
            for axis, values in sorted(stats[label].items()):
                grid.add_row(axis, *(str(values.get(key, 0)) for key in keys))
            console.print(grid)
    reported = {task.get("task_id") for task in reports}
    errors = {item["task_id"] for item in report_errors}
    outstanding = [task for task in data.get("tasks", [])
                   if task["task_id"] not in reported or task.get("state") == "running"]
    if outstanding:
        folders = {task["task_id"].rpartition("/")[0] for task in outstanding}
        folder = next(iter(folders)) if len(folders) == 1 and not meta.get("source_path") else ""
        if folder:
            console.print(f"Folder: {folder}", markup=False)
        has_trials = any(task.get("trial_index") for task in outstanding)
        show_activity = details or any(task.get("progress") or task.get("error")
                                       or task.get("job_key", task["task_id"]) in live_progress
                                       for task in outstanding)
        table = Table(box=None, expand=show_activity)
        table.add_column("Task ID", justify="right", no_wrap=True)
        table.add_column("Task", no_wrap=True, overflow="ellipsis", ratio=1, max_width=56)
        if has_trials:
            table.add_column("Trial", justify="right", no_wrap=True)
        table.add_column("Status", no_wrap=True)
        table.add_column("Backend", no_wrap=True, style="dim")
        if show_activity:
            table.add_column("Activity", no_wrap=not details,
                             overflow="fold" if details else "ellipsis", ratio=3)
        for task in outstanding:
            status = task.get("phase") or task["state"]
            backend = {"docker": "Docker", "k8s": "ACK"}.get(task.get("backend"), "-")
            ident = task["task_id"]
            cells = [Text(task_numbers[ident]), Text(ident[len(folder) + 1:] if folder else ident)]
            if has_trials:
                cells.append(Text(str(task.get("trial_index") or "-")))
            cells.extend((Text(status), Text(backend)))
            if show_activity:
                error = task.get("error") if task["task_id"] not in errors else None
                entry = live_progress.get(task.get("job_key", task["task_id"]))
                activity = _progress_text(task, details)
                if not activity and entry and not details:
                    activity = describe(entry, include_path=False)
                cells.append(Text(_error_summary(error, details) if error else activity or "-"))
            table.add_row(*cells)
        console.print(table)
    if report is not None:
        print_report(report, console, details=details, task_numbers=task_numbers)
    else:
        console.print("No completed task reports.")


def _usage(trial: dict) -> str:
    usage = trial.get("agent_usage") or {}
    fields = []
    for label, key in (("in", "input_tokens"), ("out", "output_tokens"),
                       ("cached", "cached_input_tokens"), ("cost", "cost_usd"),
                       ("steps", "steps")):
        value = usage.get(key)
        if value is None:
            shown = "-"
        elif key == "cost_usd":
            shown = "$" + (f"{value:.3g}" if 0 < value < 0.000001 else
                           f"{value:.6f}".rstrip("0").rstrip("."))
        else:
            shown = f"{value:,}"
        fields.append(f"{label}={shown}")
    return " ".join(fields) + (" (partial usage)" if usage.get("partial") else "")


def print_report(report: str | dict | list, console: Console | None = None,
                 details: bool = False, *, task_numbers: dict[str, str] | None = None) -> None:
    console = console or Console()
    data = json.loads(report) if isinstance(report, str) else report
    if isinstance(data, dict) and set(data) == {"content"}:
        console.print(str(data["content"]), markup=False)
        return
    if isinstance(data, list):
        data = {"tasks": data}
    add_ladder_checks(data)
    if data.get("tasks") == []:
        console.print("No completed task reports.")

    def numbered(ident, fallback="Task"):
        number = (task_numbers or {}).get(ident)
        return f"{number} {ident}" if number else ident or fallback

    tasks = data.get("tasks", [data])
    for index, task in enumerate(tasks):
        if index:
            console.print("---", markup=False)
        if task.get("backend"):
            console.print(f"Backend: {task['backend']}" +
                          (f" (requested {task['requested_backend']}; {task['fallback_reason']})"
                           if task.get("fallback_reason") else ""), markup=False)
        if task.get("kind") == "rollout":
            console.print(f"{numbered(task.get('task_id'))}  {task.get('harness')} / "
                          f"{task.get('model')}  N={task.get('n')}", markup=False)
            metrics = Table("best@N", "mean@N", "pass@N", "Trials", box=None)
            def value(number):
                return "-" if number is None else f"{number:.3f}"
            trials = task.get("trials", [])
            metrics.add_row(value(task.get("best_at_n")), value(task.get("mean_at_n")),
                            value(task.get("pass_at_n")),
                            f"{len(trials)}/{task.get('n')}")
            console.print(metrics)
            if task.get("retries_used"):
                console.print(f"Retries: {task['retries_used']}/{task['retry_limit']}"
                              + (f"; retrying trial #{task['retrying_trial']}"
                                 if task.get("retrying_trial") else ""), markup=False)
            for trial in trials:
                console.print(f"  #{trial['index']} reward={value(trial.get('reward'))} "
                              f"trace={'yes' if trial.get('trace') else 'no'}  {_usage(trial)}"
                              + (f"  {trial['error']}" if trial.get("error") else ""), markup=False)
                if len(trial.get("attempts", [])) > 1:
                    console.print(f"    {len(trial['attempts'])} attempts; previous errors retained in JSON/artifacts")
            if task.get("error"):
                console.print(task["error"], markup=False)
            continue
        console.print(f"{numbered(task.get('task_id'))}  "
                      f"{'PASS' if task.get('passed') else 'FAIL'}", markup=False)
        table = Table("Check", "Result", "Summary", box=None)
        for check in task.get("checks", []):
            criteria = check.get("criteria", [])
            if criteria:
                counts = {outcome: sum(c['outcome'] == outcome for c in criteria)
                          for outcome in ('pass', 'fail', 'not_applicable')}
                summary = (f"{counts['fail']} fail / {len(criteria)} criteria; "
                           f"{counts['pass']} pass, {counts['not_applicable']} N/A")
            else:
                summary = "; ".join(check.get("details", [])) or "-"
                if check["status"] == "error":
                    summary = _error_summary(summary, details)
            if len(check.get("attempts", [])) > 1:
                summary = f"{len(check['attempts'])} attempts; {summary}"
            compact_error = (not details and check["status"] == "error" and not criteria
                             and not reported_dependency_error(summary))
            table.add_row(check['name'], check['status'].upper(),
                          Text(summary, no_wrap=compact_error, overflow="ellipsis" if compact_error else None))
            if ladder := check.get("ladder_check"):
                if ladder["passed"] is None:
                    table.add_row("ladder_check", "N/A", Text(ladder["reason"]))
                else:
                    counts = ladder["failures"]
                    table.add_row("ladder_check", "PASS" if ladder["passed"] else "FAIL",
                                  f"P0: {counts['P0']}/0, P1: {counts['P1']}/2, P2: {counts['P2']} (no limit)")
        console.print(table)
        for check in task.get("checks", []):
            if audit := (check.get("harbor_report") or {}).get("trace_audit"):
                console.print(f"Trace audit · {audit['rollout_run_id']} · {audit['verdict']} · "
                              f"{audit['summary']}", markup=False)
                if audit.get("defect"):
                    console.print(audit["defect"], markup=False)
                for row in audit["findings"]:
                    if row["primary"] or details:
                        console.print(f"Trial {row['trial']} · {row['label']} · "
                                      f"{'primary' if row['primary'] else 'secondary'} · "
                                      f"step {row.get('step') or '-'} · {row.get('gate', '')} "
                                      f"{row['evidence']}", markup=False)
            if analysis := (check.get("harbor_report") or {}).get("tbs"):
                source = analysis["source"]
                console.print(f"TBS · {analysis['category']} · {analysis['verdict']} · "
                              f"traces {source['trace_status']} ({len(source['trials'])}) · "
                              f"{source.get('rollout_run_id', '-')}", markup=False)
                console.print("  ".join(f"{k} {v['value'] if v['value'] is not None else '?'}"
                                        for k, v in analysis["abilities"].items()), markup=False)
                console.print(analysis["recommendation"], markup=False)
                if details:
                    console.print(analysis["judgments"], markup=False)
                    for group in ("prompt", "grader", "abilities", "risks"):
                        for key, field in analysis[group].items():
                            console.print(f"{key} · {field.get('value', field.get('priority'))} · "
                                          f"{field['evidence']}", markup=False)
                    for event in analysis["events"]:
                        console.print(f"Trial {event['trial']} step {event['step']} · {event['kind']} · "
                                      f"{event['evidence']}", markup=False)
            if check.get("name") in MODEL_CHECKS:
                for attempt in check.get("attempts") or [check]:
                    for trial in attempt.get("trials", []):
                        console.print(f"  {check['name']} attempt #{attempt.get('attempt', 1)} "
                                      f"trial #{trial['index']}  {_usage(trial)}", markup=False)
        for check in task.get("checks", []):
            criteria = [criterion for criterion in check.get("criteria", [])
                        if details or criterion["outcome"] not in {"pass", "not_applicable"}]
            if criteria:
                critics = Table(box=None)
                critics.add_column("Criterion")
                critics.add_column("Result", no_wrap=True)
                critics.add_column("Reason", no_wrap=not details,
                                   overflow="ellipsis" if not details else "fold",
                                   max_width=None if details else 72)
                ordered = sorted(criteria, key=lambda item:
                                 {"fail": 0, "not_applicable": 1, "pass": 2}
                                 .get(item['outcome'], 3))
                for criterion in ordered:
                    reason = criterion['explanation'] if details or criterion['outcome'] == 'fail' else ''
                    if not details and len(reason) > 100:
                        reason = reason[:97].rstrip() + "..."
                    critics.add_row(criterion['name'], criterion['outcome'].upper(),
                                    Text(reason))
                console.print(critics)
        for run in task.get("runs", []) if details else []:
            console.print(f"{run['agent']}: reward={run.get('reward')}  "
                          f"{'PASS' if run.get('passed') else 'FAIL'}", markup=False)
        for error in task.get("structure_errors", []):
            console.print(error, markup=False)
        if task.get("job_error"):
            console.print(_error_summary(task["job_error"], details), markup=False)
    for error in data.get("errors", []):
        console.print(f"{numbered(error['task_id'])}: {_error_summary(error['error'], details)}",
                      markup=False)
