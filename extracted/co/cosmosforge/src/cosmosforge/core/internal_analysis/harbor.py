"""Stage internal analysis skills and collect verified Harbor reports."""

import json
import shutil
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

from cosmosforge.core.agent_usage import rubric_trials
from cosmosforge.core.report import CheckResult
from . import ANALYSES, audit

ROOT = Path(__file__).parent
SKILLS = ROOT.parents[1] / "data/internal-analysis"
if not SKILLS.is_dir():
    SKILLS = ROOT.parents[3] / "skills/internal-analysis"
ARTIFACT = "check-result.json"
_inputs = ContextVar("analysis_inputs", default=None)


@contextmanager
def inputs(directory):
    token = _inputs.set(directory)
    try:
        yield
    finally:
        _inputs.reset(token)


def skipped():
    directory = _inputs.get()
    if not directory:
        raise ValueError("Trace audit requires rollout evidence")
    manifest = json.loads((directory / "manifest.json").read_text())
    if not manifest.get("trials"):
        raise ValueError("No completed rollout trials")
    if all(t["reward"] == 1 for t in manifest["trials"]):
        data = audit.validate({"verdict": "skipped", "findings": []}, manifest)
        return CheckResult("trace-audit", "passed", ["All trials passed. Audit skipped."],
                           harbor_report={"trace_audit": data})


def stage(task, wrapper, name):
    """Build a Harbor task with separate agent and verifier copies of the contract."""
    from harbor.analyze.checker import CHECK_TASK_TEMPLATE_DIR as template

    spec = ANALYSES[name]
    env = wrapper / "environment"
    shutil.copytree(task, env / "task", ignore=shutil.ignore_patterns(".git"))
    shutil.copyfile(template / "task.toml", wrapper / "task.toml")
    shutil.copyfile(SKILLS / "instruction.md", wrapper / "instruction.md")
    skill = shutil.copytree(SKILLS / name, env / "skill")
    if spec.example:
        (skill / "references/example.json").write_text(json.dumps(spec.example(), indent=2))

    source = _inputs.get()
    dest = env / "evidence"
    evidence = (json.loads((source / "manifest.json").read_text()) if source else
                {"trace_status": "missing", "trials": []})
    if not spec.allow_partial and evidence.get("trace_status") == "partial":
        evidence.update(trace_status="unavailable", trials=[])
        source = None
    if source:
        shutil.copytree(source, dest)
    else:
        dest.mkdir()
        (dest / "manifest.json").write_text(json.dumps(evidence))

    tests = wrapper / "tests"
    for directory in (tests, skill / "scripts"):
        directory.mkdir()
        shutil.copyfile(spec.contract.__file__, directory / "contract.py")
        shutil.copyfile(ROOT / "validate.py", directory / "validate.py")
        shutil.copyfile(dest / "manifest.json", directory / "manifest.json")
    shutil.copy2(template / "tests/test.sh", tests / "test.sh")
    return evidence


def extract(result, job_dir, evidence, name):
    from harbor.models.trial.paths import TrialPaths

    spec = ANALYSES[name]
    info = {"artifacts": str(job_dir), "trials": rubric_trials(job_dir)}
    timeout = None
    try:
        trial, = result.trial_results
        if trial.exception_info:
            if not spec.accept_verified_timeout or trial.exception_info.exception_type != "AgentTimeoutError":
                raise ValueError(trial.exception_info.exception_message)
            timeout = trial.exception_info.exception_message
        paths = TrialPaths(job_dir / trial.trial_name)
        if not trial.verifier_result or (trial.verifier_result.rewards or {}).get("reward") != 1:
            reason = paths.test_stdout_path.read_text()[-1500:] if paths.test_stdout_path.exists() else ""
            raise ValueError(f"Harbor rejected {name} output. {reason}")
        data = spec.contract.validate(json.loads((paths.artifacts_dir / ARTIFACT).read_bytes()), evidence)
        (job_dir / "check_report.json").write_text(json.dumps(data, indent=2))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return CheckResult(name, "error", [message for message in (timeout, str(exc)) if message], **info)
    status = "passed" if data["verdict"] in {"pass", "pass_with_notes", "valid"} else "failed"
    report = {spec.report_key: data}
    details = [data["verdict"], data["summary"]]
    if timeout is not None:
        report["agent_timeout"] = timeout
        details.append("Accepted the verified audit report after the agent timed out.")
    return CheckResult(name, status, details, harbor_report=report, **info)
