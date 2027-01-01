"""What a run tested, derived from its checks and execution records only.

The UI and the run report both read these views, so neither can say more than the run
recorded. Every entry is computed from the checks that implement it. A phase with no such
check is ``not-exercised``, with the reason, never a pass.

Statuses: ``passed``, ``warning``, ``failed``, ``not-applicable`` (a routine reason the
check could not apply), ``not-exercised`` (nothing ran), and for a step that has not
reached its checks, the step's own status (``pending``, ``running``, ``skipped``).
"""

from __future__ import annotations

import re
from typing import Any

from lazaret_ml.formats.architecture import FAMILIES, REVIEW_FAMILIES, SPECIALIZED_FAMILIES
from lazaret_ml.runs import Check, Reason, RunState, Status, StepId

GGUF_ENGINE = "llama.cpp"
_MODEL_TYPE = re.compile(r"^([a-z0-9_]+): ")
TIERS = {
    "checked": "fully checked: dense tensor shapes verified against config.json",
    "review": "review tier: something in the layout needs sign-off",
    "uncovered": "layout not checked: a known family this check cannot express",
    "unsupported": "unsupported: no registered model family",
}


def check_status(check: Check) -> str:
    if check.reason is Reason.INAPPLICABLE and check.status in (Status.WARNING, Status.PASSED):
        return "not-applicable"
    if check.routine and check.detail.startswith("not applicable"):
        return "not-applicable"
    return check.status.value


def matrix(run: RunState) -> list[dict[str, Any]]:
    """Every check of every step, in step order. A step with no checks yet is one row
    with the step's status, so nothing is left out."""
    rows: list[dict[str, Any]] = []
    for step in run.steps:
        if not step.checks:
            rows.append(
                {
                    "step": step.id,
                    "check": None,
                    "status": step.status.value,
                    "routine": False,
                    "reason": None,
                    "detail": f"no checks recorded ({step.status.value})",
                    "items": [],
                }
            )
            continue
        for check in step.checks:
            rows.append(
                {
                    "step": step.id,
                    "check": check.name,
                    "status": check_status(check),
                    "routine": check.routine,
                    "reason": check.reason.value if check.reason else None,
                    "detail": check.detail,
                    "items": list(check.items),
                }
            )
    return rows


def _check(run: RunState, step_id: StepId, name: str) -> Check | None:
    return next((c for c in run.step(step_id).checks if c.name == name), None)


def family_tiers() -> list[dict[str, str]]:
    """Every registered model_type and its tier, from the architecture registry."""
    rows = [{"model_type": k, "name": v, "tier": "checked"} for k, v in FAMILIES.items()]
    rows += [{"model_type": k, "name": v, "tier": "uncovered"} for k, v in REVIEW_FAMILIES.items()]
    rows += [
        {"model_type": k, "name": v, "tier": "uncovered"} for k, v in SPECIALIZED_FAMILIES.items()
    ]
    return rows


def family(run: RunState) -> dict[str, Any]:
    """The model's family and tier, from the scan step's architecture check."""
    check = _check(run, "scan", "architecture")
    if check is None:
        return {
            "status": "not-exercised",
            "model_type": None,
            "name": None,
            "tier": None,
            "detail": "the scan recorded no architecture check",
        }
    found = _MODEL_TYPE.match(check.detail)
    registry = FAMILIES | REVIEW_FAMILIES | SPECIALIZED_FAMILIES
    model = found.group(1) if found and found.group(1) in registry else None
    if check.status is Status.PASSED and check.reason is Reason.INAPPLICABLE:
        tier: str | None = "uncovered" if model else "unsupported"
    elif check.status is Status.PASSED:
        tier = "checked"
    elif check.status is Status.WARNING:
        tier = "review"
    else:
        tier = None
    return {
        "status": check_status(check),
        "model_type": model,
        "name": registry.get(model) if model else None,
        "tier": tier,
        "detail": check.detail,
    }


def _gguf_files(run: RunState) -> list[str]:
    return sorted(f.path for f in run.files if f.kind == "gguf" and f.downloaded and not f.left_out)


def gguf(run: RunState) -> dict[str, Any] | None:
    """GGUF results grouped: the files, the scan and rebuild checks that name them, the
    weight diff against the base, and how the GPU test served them. None without GGUF."""
    files = _gguf_files(run)
    if not files:
        return None
    related = [
        {"step": step_id, "check": c.name, "status": check_status(c), "detail": c.detail}
        for step_id in ("scan", "rebuild", "template")
        for c in run.step(step_id).checks
        if "gguf" in c.name.lower() or any(f in c.detail for f in files)
    ]
    diff = _check(run, "weight-diff", "gguf")
    execution = run.executions.get("gpu-test")
    if execution is None:
        serving = {"status": "not-exercised", "detail": "the GPU test has not run"}
    elif execution.tools.get("engine") == GGUF_ENGINE:
        images = ", ".join(f"{i.role} {i.ref}" for i in execution.images)
        served = sorted(set(files) & set(execution.inputs))
        serving = {
            "status": run.step("gpu-test").status.value,
            "detail": f"served by {GGUF_ENGINE} ({images}): {', '.join(served)}",
        }
    else:
        skipped = {f: execution.not_covered[f] for f in files if f in execution.not_covered}
        if skipped:
            serving = {
                "status": "not-applicable",
                "detail": "; ".join(f"{f}: {why}" for f, why in skipped.items()),
            }
        else:
            gpu = _check(run, "gpu-test", "machine")
            serving = {
                "status": check_status(gpu) if gpu else "not-exercised",
                "detail": gpu.detail if gpu else f"the GPU test {execution.status}",
            }
    return {
        "files": files,
        "checks": related,
        "weight_diff": (
            {"status": check_status(diff), "detail": diff.detail}
            if diff
            else {"status": "not-exercised", "detail": "the weight diff recorded no GGUF check"}
        ),
        "serving": serving,
    }


def _phase(name: str, status: str, detail: str) -> dict[str, str]:
    return {"phase": name, "status": status, "detail": detail}


def phases(run: RunState) -> list[dict[str, str]]:
    """Phase-level results, each derived from the checks and records that implement it."""
    out = []
    fam = family(run)
    label = f"{fam['name']} ({fam['model_type']})" if fam["model_type"] else "model family"
    tier_text = TIERS.get(fam["tier"] or "", "")
    out.append(
        _phase(
            "model family",
            fam["status"],
            f"{label}: {tier_text}; {fam['detail']}" if tier_text else fam["detail"],
        )
    )

    files = _gguf_files(run)
    diff = _check(run, "weight-diff", "gguf")
    if diff is not None:
        out.append(_phase("dequantized weight diff", check_status(diff), diff.detail))
    elif not files:
        out.append(_phase("dequantized weight diff", "not-applicable", "no GGUF files"))
    else:
        out.append(
            _phase(
                "dequantized weight diff",
                "not-exercised",
                "the weight diff recorded no GGUF check",
            )
        )

    group = gguf(run)
    if group is None:
        out.append(_phase("GGUF serving", "not-applicable", "no GGUF files"))
    else:
        out.append(_phase("GGUF serving", group["serving"]["status"], group["serving"]["detail"]))

    execution = run.executions.get("gpu-test")
    gpu = run.step("gpu-test")
    if execution is None or execution.status != "executed":
        reason = (
            "the GPU test has not run"
            if execution is None
            else f"the GPU test {execution.status}: {execution.detail or 'nothing ran'}"
        )
        for name in ("chamber tier", "remote-code detonation", "agent probes", "containment"):
            out.append(_phase(name, "not-exercised", reason))
        return out

    tier = execution.tools.get("detonation_tier", "")
    tier_check = _check(run, "gpu-test", "tier")
    out.append(
        _phase(
            "chamber tier",
            check_status(tier_check) if tier_check else gpu.status.value,
            (tier_check.detail if tier_check else f"{tier} detonation")
            + f"; {execution.tools.get('gpus', '?')} GPU(s), {execution.machine} machine",
        )
    )
    remote = execution.tools.get("trust_remote_code")
    out.append(
        _phase(
            "remote-code detonation",
            "passed" if remote == "enabled" else "not-exercised",
            "model code ran in the chamber"
            if remote == "enabled"
            else "remote code was off for this run",
        )
    )
    probe = _check(run, "gpu-test", "agent-probe")
    out.append(
        _phase(
            "agent probes",
            check_status(probe) if probe else "not-exercised",
            probe.detail if probe else "gpu_test.agent_probes was off for this run",
        )
    )
    witnesses = [
        c
        for c in gpu.checks
        if c.name in ("activity", "canary", "gpu-state", "program-baseline", "teardown")
    ]
    worst = (
        "failed"
        if any(c.status is Status.FAILED for c in witnesses)
        else "warning"
        if any(c.status is Status.WARNING for c in witnesses)
        else "passed"
    )
    out.append(
        _phase(
            "containment",
            worst if witnesses else "not-exercised",
            "; ".join(f"{c.name} {check_status(c)}" for c in witnesses)
            or "no containment checks recorded",
        )
    )
    return out


def report(run: RunState) -> dict[str, Any]:
    """Everything above, for the UI and the run report."""
    return {
        "matrix": matrix(run),
        "family": family(run),
        "families": family_tiers(),
        "phases": phases(run),
        "gguf": gguf(run),
    }
