"""Read-only G11 reports derived from saved run evidence."""

from __future__ import annotations

import re
from html import escape
from typing import Any

from lazaret_ml import decisions
from lazaret_ml.config import Config
from lazaret_ml.findings import policy_digest
from lazaret_ml.runs import STEP_IDS, Reason, RunState, Status, decision_id


def evidence(run: RunState, config: Config) -> dict[str, Any]:
    report = decisions.run_report(run, config.approvals)
    report["report_version"] = 1
    report["current_policy_digest"] = policy_digest(config)
    report["warnings_digest"] = run.warnings_digest()
    by_step = {step.id: step for step in run.steps}
    steps = []
    for step_id in STEP_IDS:
        step = by_step.get(step_id)
        execution = run.executions.get(step_id)
        if step is None or step.status in (Status.PENDING, Status.SKIPPED):
            reason = (
                "explicitly skipped"
                if step_id in run.skipped
                else run.stopped or "no completed step recorded"
            )
        else:
            reason = None
        if step and step.checks and all(check.why() is Reason.NOT_RUN for check in step.checks):
            reason = step.checks[0].detail or "all checks were marked not run"
        if execution and execution.status in {"not-run", "inapplicable"}:
            reason = execution.detail or execution.status
        steps.append(
            {
                "id": step_id,
                "status": "not-run"
                if reason is not None
                else step.status.value
                if step
                else "not-run",
                "recorded_status": step.status.value if step else None,
                "not_run_reason": reason,
                "recorded_policy_digest": execution.policy if execution else "",
                "checks": [
                    {
                        **check.model_dump(mode="json"),
                        "effective_reason": check.why(),
                        "identities": check.identities() if check.status is Status.WARNING else [],
                        "approvers": run.approvers_of(
                            step_id, check, config.approvals.approvers, config.approvals.keys
                        )
                        if check.status is Status.WARNING
                        else [],
                    }
                    for check in (step.checks if step else [])
                ],
            }
        )
    report["steps"] = steps
    report["decision_digests"] = [
        decision_id("approval", approval.model_dump(mode="json")) for approval in run.approvals
    ]
    if run.rejected:
        report["decision_digests"].append(
            decision_id("rejection", run.rejected.model_dump(mode="json"))
        )
    execution = run.executions.get("gpu-test")
    report["chamber"] = {
        "status": "unavailable" if execution and execution.status == "executed" else "not-run",
        "reason": "no chamber sub-report recorded",
    }
    return report


def _text(value: object) -> str:
    """Keep recorded model text inert when the report is rendered as Markdown."""
    return re.sub(r"([\\`*_{}\[\]()#+.!|~=-])", r"\\\1", escape(" ".join(str(value).split())))


def _cell(value: object) -> str:
    """Text for one Markdown table cell: escaped, one line, bounded."""
    return _text(str(value)[:400])


def markdown(data: dict[str, Any]) -> str:
    source = data["source"]
    lines = [
        "# Run evidence report",
        "",
        f"**Decision** {_text(data['decision'])}",
        "",
        f"- Run {_text(data['run_id'])}",
        f"- Model {_text(source['repo_id'])} at {_text(source['commit'] or 'not pinned')}",
        f"- Mode {_text(data['mode'])}",
        f"- Current policy digest `{data['current_policy_digest']}`",
        "",
        "## Files",
        "",
    ]
    for item in data["files"]:
        digest = f"SHA-256 {item['sha256']}" if item["sha256"] else f"Git blob {item['blob_id']}"
        lines.append(f"- {_text(item['path'])} ({item['size']} bytes), {_text(digest)}")
    if not data["files"]:
        lines.append("No files recorded.")
    lines.extend(["", "## Scanner versions", ""])
    lines.extend(
        f"- {_text(name)} {_text(version)}" for name, version in sorted(data["scanners"].items())
    )
    if not data["scanners"]:
        lines.append("No scanner versions recorded.")
    for step in data["steps"]:
        lines.extend(["", f"## {_text(step['id'])}", "", f"Status: {_text(step['status'])}"])
        if step["not_run_reason"]:
            lines.append(f"Not run: {_text(step['not_run_reason'])}")
        if step["recorded_policy_digest"]:
            lines.append(f"Recorded policy digest: {_text(step['recorded_policy_digest'])}")
        for check in step["checks"]:
            lines.append(
                f"- **{_text(check['name'])}** ({_text(check['status'])}) {_text(check['detail'])}"
            )
            lines.extend(f"  - {_text(item)}" for item in check["items"])
            lines.extend(f"  - Finding identity {_text(item)}" for item in check["identities"])
            if check["approvers"]:
                lines.append(f"  - Signed off by {_text(', '.join(check['approvers']))}")
            for kind, counts in check["tensor_coverage"].items():
                summary = ", ".join(f"{key}={value}" for key, value in counts.items())
                lines.append(f"  - {_text(kind)} coverage: {_text(summary)}")
    lines.extend(
        ["", "## Reviews and decisions", "", f"Warnings digest `{data['warnings_digest']}`"]
    )
    for approval in data["approvals"]:
        lines.append(f"- Approval by {_text(approval['by'])}: {_text(approval['reason'])}")
        lines.extend(f"  - Covers {_text(item)}" for item in approval["checks"])
    if rejection := data["rejected"]:
        lines.append(f"- Rejection by {_text(rejection['by'])}: {_text(rejection['reason'])}")
    lines.extend(f"- Decision record digest `{digest}`" for digest in data["decision_digests"])
    lines.extend(f"- Promotion blocker: {_text(item)}" for item in data["blockers"])
    lines.extend(["", "## Templates and rebuild", ""])
    lines.extend(
        f"- Template {_text(item['name'])}: {_text(item['verdict'])}, {_text(item['sha256'])}"
        for item in data["templates"]
    )
    lines.extend(
        f"- Rebuilt {_text(item['path'])}: {_text(item['sha256'])}" for item in data["rebuilt"]
    )
    lines.extend(["", "## Signed artifacts", ""])
    if data["publication"]:
        for path, digest in sorted(data["publication"]["objects"].items()):
            lines.append(f"- {_text(path)}: {_text(digest)}")
    elif data["promoted"]:
        lines.extend(
            f"- {_text(field)}: {_text(data['promoted'][field])}"
            for field in ("manifest_sha256", "signature_sha256")
        )
    else:
        lines.append("No signed artifact digests recorded.")
    lines.extend(
        ["", "## GPU chamber", "", f"{data['chamber']['status']}: {data['chamber']['reason']}"]
    )
    covered = data["coverage"]
    lines.extend(["", "## Coverage", "", "| Phase | Status | Detail |", "| --- | --- | --- |"])
    lines.extend(
        f"| {_cell(p['phase'])} | {_cell(p['status'])} | {_cell(p['detail'])} |"
        for p in covered["phases"]
    )
    if covered["gguf"] is not None:
        group = covered["gguf"]
        lines.extend(["", "### GGUF", "", f"Files: {_text(', '.join(group['files']))}", ""])
        lines.append(
            f"- weight diff: {group['weight_diff']['status']}: {_text(group['weight_diff']['detail'])}"
        )
        lines.append(
            f"- serving: {group['serving']['status']}: {_text(group['serving']['detail'])}"
        )
        lines.extend(
            f"- {c['step']}/{c['check']}: {c['status']}: {_text(c['detail'])}"
            for c in group["checks"]
        )
    lines.extend(["", "### Every check", "", "| Check | Status | Detail |", "| --- | --- | --- |"])
    lines.extend(
        f"| {_cell(row['step'] + '/' + (row['check'] or '-'))} | {_cell(row['status'])} "
        f"| {_cell(row['detail'])} |"
        for row in covered["matrix"]
    )
    lines.extend(["", "## Reproduce or inspect", "", f"- Lazaret {_text(data['lazaret_version'])}"])
    lines.append(f"- Regenerate with `lazaret report {data['run_id']}`.")
    return "\n".join(lines) + "\n"
