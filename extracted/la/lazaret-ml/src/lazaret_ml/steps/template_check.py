"""Step 4: the chat template check, tiered, and the tokenizer check.

Every chat template the model holds is found, linted and test-rendered in the sandbox
(see :mod:`lazaret_ml.worker.templates`). The host then judges each one:

1. The same text as a trusted base model's template (the model card's ``base_model`` or
   an adapter's base, at the commit pinned at resolve, trusted by policy): passes. An
   untrusted base is never compared with.
2. The same as a known family's template after whitespace normalising
   (``known_templates.json``): passes and is logged.
3. A hash on the approved allowlist (``templates.allowlist``): passes.
4. Anything else is new: a warning that needs sign-off, with what the test renders found.

Checks: ``tokenizer`` and ``gguf-tokenizer`` (see :mod:`lazaret_ml.steps.tokenizer_check`),
``sandbox``, ``templates`` (found and read), ``lint``, ``render``, ``match``, ``activity``. A lint rule for file access, process starts, sandbox escapes or hidden
directives fails the run whatever tier the template is in; so does a render the Jinja
sandbox blocked or that ran too long. The template texts are saved next to the run for
the approver.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import cache
from importlib.resources import files as package_files
from pathlib import Path, PurePosixPath
from typing import Any

from lazaret_ml.config import Config
from lazaret_ml.hub.client import HubClient, HubError
from lazaret_ml.runs import Reason, RunState, Status, TemplateRecord
from lazaret_ml.sandbox.docker import Sandbox, SandboxSetupError
from lazaret_ml.steps.download import _Outcome
from lazaret_ml.steps.scan import _Activity, prove_read_only_sandbox
from lazaret_ml.steps.tokenizer_check import check_gguf_vocabulary, check_tokenizer
from lazaret_ml.worker.templates import (
    EXTRA_DIR,
    TemplateFileError,
    is_template_file,
    sha256_text,
    templates_from_file,
)

CHECKS = (
    "tokenizer",
    "gguf-tokenizer",
    "sandbox",
    "templates",
    "lint",
    "render",
    "match",
    "activity",
)
MAX_BASE_FILE = 10 * 1024 * 1024
SHOWN = 5
SHA256 = re.compile(r"[0-9a-f]{64}")
# Render problems that fail whatever the tier: the template tried something.
HARD_RENDER = ("blocked by the Jinja sandbox", "took longer than", "output is longer than")


# Under the run's templates folder: the base models' templates, by sha256.
BASE_DIR = "base"


@dataclass
class _Template:
    name: str
    sources: list[str]
    sha256: str
    normalized: str
    lint: list[dict[str, str]]
    render: dict[str, Any]
    verdict: str = "new"
    detail: str = ""
    hard: list[str] = field(default_factory=list)

    @property
    def label(self) -> str:
        return f"{self.name} ({self.sha256[:12]})"


@cache
def known_templates() -> list[dict[str, str]]:
    """Known family templates: exact hash, whitespace-normalised hash, and (when the data
    has it) the hash of what the template renders for the test conversations."""
    text = (package_files("lazaret_ml") / "data" / "known_templates.json").read_text(
        encoding="utf-8"
    )
    entries: list[dict[str, str]] = json.loads(text)
    return entries


def family_match(template: _Template) -> tuple[dict[str, str] | None, str]:
    """The known template this one is, and a note when it only looks like one.

    The same bytes as a known template, or the same once whitespace is dropped and the
    same rendered output for every test conversation. A template that matches only
    without whitespace is not a family template: whitespace in a string literal changes
    what it outputs, and dropping it can join two names into one."""
    known = known_templates()
    for entry in known:
        if entry["sha256"] == template.sha256:
            return entry, ""
    rendered = str(template.render.get("outputs_sha256") or "")
    near = [e for e in known if e["normalized_sha256"] == template.normalized]
    for entry in near:
        if rendered and entry.get("render_sha256") == rendered:
            return entry, ""
    if near:
        entry = near[0]
        return None, (
            f"differs from the known {entry['family']} template ({entry['repo']}) in "
            "whitespace, and is not shown to render the same: review it"
        )
    return None, ""


def read_allowlist(path: Path | None) -> set[str]:
    if path is None:
        return set()
    hashes: set[str] = set()
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        value = line.split("#", 1)[0].strip().lower()
        if not value:
            continue
        if not SHA256.fullmatch(value):
            raise ValueError(f"line {number} is not a sha256 hash")
        hashes.add(value)
    return hashes


def base_templates(
    run: RunState, hub: HubClient, texts: dict[str, str] | None = None
) -> tuple[dict[str, str], list[str]]:
    """sha256 -> 'repo@commit' for the base models' templates, and any problems.

    ``texts``, if given, gets each base template's text by sha256 (shown in the UI)."""
    found: dict[str, str] = {}
    problems: list[str] = []
    for repo, commit in run.source.trusted_bases():
        try:
            info = hub.model_info(repo, commit)
            for file in info.files:
                depth = file.path.count("/") - file.path.startswith(EXTRA_DIR + "/")
                if depth or not is_template_file(file.path):
                    continue
                data = hub.fetch_small(repo, info.commit, file.path, MAX_BASE_FILE)
                for text in templates_from_file(file.path, data).values():
                    found[sha256_text(text)] = f"{repo}@{info.commit[:12]}"
                    if texts is not None:
                        texts[sha256_text(text)] = text
        except (HubError, TemplateFileError) as exc:
            problems.append(f"{repo}: {exc}")
    return found, problems


def run_template(
    run: RunState,
    config: Config,
    hub: HubClient,
    sandbox: Sandbox,
    quarantine: Path,
    out_dir: Path,
) -> None:
    step = run.step("template")
    if step.status is Status.SKIPPED or run.stopped is not None:
        return
    step.status = Status.RUNNING
    step.checks = []
    run.templates = []
    results: dict[str, _Outcome] = {}

    def record(name: str, outcome: _Outcome) -> None:
        results[name] = outcome
        step.checks.append(outcome.check(name))

    def finish_all(status: Status, detail: str) -> None:
        for name in CHECKS:
            if name not in results:
                record(name, _Outcome(status, detail))
        step.finish()

    download = run.step("download").status
    if download not in {Status.PASSED, Status.WARNING}:
        finish_all(Status.FAILED, f"not run: download step is {download.value}")
        return
    record("tokenizer", check_tokenizer(run, hub, quarantine))
    if not any(f.kind == "gguf" and f.downloaded and not f.left_out for f in run.files):
        record("gguf-tokenizer", _Outcome(Status.PASSED, "no GGUF files"))
    paths = [
        f.path
        for f in run.files
        if f.downloaded
        and not f.left_out
        and (
            is_template_file(f.path)
            or PurePosixPath(f.path).name == "tokenizer.json"
            or f.kind == "gguf"
        )
    ]
    if not paths:
        finish_all(Status.PASSED, "no chat template files")
        return

    try:
        outcome = prove_read_only_sandbox(sandbox, quarantine)
    except SandboxSetupError as exc:
        record("sandbox", _Outcome(Status.FAILED, f"setup: {exc}", reason=Reason.SETUP))
        finish_all(Status.FAILED, "not run: no sandbox")
        return
    record("sandbox", outcome)
    if outcome.status is Status.FAILED:
        finish_all(Status.FAILED, "not run: sandbox self-test failed")
        return
    try:
        output = sandbox.run_task(
            {"task": "templates", "files": paths}, quarantine, egress=False, read_only=True
        )
    except SandboxSetupError as exc:
        finish_all(Status.FAILED, f"not run: setup: {exc}")
        return
    activity = _Activity()
    activity.add("templates", output.monitor, output.container_id)

    templates, problem = _parse(output.result, output.error)
    if problem is not None:
        record("templates", _Outcome(Status.FAILED, problem, reason=Reason.ERROR))
        record("activity", activity.outcome())
        finish_all(Status.FAILED, "not run: templates could not be read")
        return
    if "gguf-tokenizer" not in results:
        vocabularies = _vocabularies(output.result)
        if vocabularies is None:
            record(
                "gguf-tokenizer",
                _Outcome(Status.FAILED, "GGUF vocabularies are unreadable", reason=Reason.ERROR),
            )
        else:
            record("gguf-tokenizer", check_gguf_vocabulary(run, hub, quarantine, vocabularies))
    if not templates:
        record("templates", _Outcome(Status.PASSED, "no chat template"))
        record("activity", activity.outcome())
        finish_all(Status.PASSED, "no chat template")
        return
    names = ", ".join(f"{t.label} from {', '.join(t.sources[:3])}" for t in templates[:SHOWN])
    record("templates", _Outcome(Status.PASSED, f"{len(templates)} template(s): {names}"))

    base_texts: dict[str, str] = {}
    match_problems = _judge(templates, run, config, hub, base_texts)
    record("lint", _lint_outcome(templates))
    record("render", _render_outcome(templates))
    record("match", _match_outcome(templates, match_problems))
    record("activity", activity.outcome())

    out_dir.mkdir(parents=True, exist_ok=True)
    for template in templates:
        failed = template.hard or any(f["level"] == "fail" for f in template.lint)
        run.templates.append(
            TemplateRecord(
                name=template.name,
                sources=template.sources,
                sha256=template.sha256,
                verdict="failed" if failed else template.verdict,
                detail=template.detail,
            )
        )
    for entry in (output.result or {}).get("templates", []):
        digest = str(entry.get("sha256", ""))
        if SHA256.fullmatch(digest) and isinstance(entry.get("text"), str):
            (out_dir / f"{digest}.jinja").write_text(entry["text"], encoding="utf-8")
    # The base model's templates, for a side-by-side diff in the UI. Display only.
    if base_texts:
        (out_dir / BASE_DIR).mkdir(exist_ok=True)
        for digest, text in base_texts.items():
            (out_dir / BASE_DIR / f"{digest}.jinja").write_text(text, encoding="utf-8")
    step.finish()


def _vocabularies(result: dict[str, Any] | None) -> list[dict[str, Any]] | None:
    """The worker's GGUF vocabularies, or None if they are not in the expected shape."""
    found = (result or {}).get("gguf_vocabularies", [])
    if not isinstance(found, list):
        return None
    for entry in found:
        if not (
            isinstance(entry, dict)
            and isinstance(entry.get("files"), list)
            and entry["files"]
            and all(isinstance(f, str) for f in entry["files"])
            and isinstance(entry.get("tokens"), list)
            and all(isinstance(t, str) for t in entry["tokens"])
        ):
            return None
    return found


def _parse(result: dict[str, Any] | None, error: str | None) -> tuple[list[_Template], str | None]:
    if error or not isinstance(result, dict):
        return [], f"did not finish: {error or 'no result'}"
    if result.get("errors"):
        return [], "; ".join(str(e) for e in result["errors"][:SHOWN])
    items = result.get("templates")
    if not isinstance(items, list):
        return [], "result is malformed"
    templates: list[_Template] = []
    for item in items:
        try:
            template = _Template(
                name=str(item["name"]),
                sources=[str(s) for s in item["sources"]],
                sha256=str(item["sha256"]),
                normalized=str(item["normalized_sha256"]),
                lint=[{k: str(v) for k, v in f.items()} for f in item["lint"]],
                render=dict(item["render"]),
            )
        except (KeyError, TypeError, AttributeError, ValueError):
            return [], "result is malformed"
        if not (SHA256.fullmatch(template.sha256) and SHA256.fullmatch(template.normalized)):
            return [], "result is malformed"
        templates.append(template)
    return templates, None


def _judge(
    templates: list[_Template],
    run: RunState,
    config: Config,
    hub: HubClient,
    base_texts: dict[str, str] | None = None,
) -> list[str]:
    """Set each template's tier. Returns problems worth showing (base model unreadable)."""
    problems: list[str] = []
    base, base_problems = (
        base_templates(run, hub, base_texts) if run.source.trusted_bases() else ({}, [])
    )
    if base_problems:
        problems.append("could not read the base model's templates: " + "; ".join(base_problems))
    try:
        allowed = read_allowlist(config.templates.allowlist)
    except (OSError, ValueError) as exc:
        problems.append(f"setup: cannot read templates.allowlist: {exc}")
        allowed = set()
    for template in templates:
        family, near = family_match(template)
        if template.sha256 in base:
            template.verdict, template.detail = (
                "base",
                f"same as base model {base[template.sha256]}",
            )
        elif family is not None:
            template.verdict = "family"
            template.detail = f"known {family['family']} template ({family['repo']})"
        elif template.sha256 in allowed:
            template.verdict, template.detail = "allowlist", "approved before"
        else:
            template.verdict, template.detail = "new", near or "new template"
        template.hard = [
            str(e) for e in template.render.get("errors", []) if str(e).startswith(HARD_RENDER)
        ]
    return problems


def _lint_outcome(templates: list[_Template]) -> _Outcome:
    fails, warns = [], []
    notes = []
    for template in templates:
        for finding in template.lint:
            line = f"{template.name}: {finding.get('message', '')}"
            if finding.get("level") == "fail":
                fails.append(line)
            elif finding.get("level") == "warn" and template.verdict == "new":
                warns.append(line)
            elif finding.get("level") == "warn":
                notes.append(f"{line} (review waived, {template.detail})")
    if fails:
        return _Outcome(Status.FAILED, _listed(fails), reason=Reason.FINDING)
    if warns:
        return _Outcome(Status.WARNING, _listed(warns + notes), items=warns, reason=Reason.FINDING)
    return _Outcome(
        Status.PASSED, _listed(notes) if notes else f"{len(templates)} template(s), nothing found"
    )


def _render_outcome(templates: list[_Template]) -> _Outcome:
    fails, warns, notes = [], [], []
    for template in templates:
        render = template.render
        fails += [f"{template.name}: {e}" for e in template.hard]
        warns += [f"{template.name}: {call}" for call in render.get("tool_calls", [])]
        if template.verdict != "new":
            notes.append(f"{template.name}: not needed, {template.detail}")
            continue
        if not render.get("rendered"):
            reasons = list(render.get("errors", [])) + list(render.get("refused", []))
            fails.append(
                f"{template.name}: no test conversation rendered ({'; '.join(map(str, reasons[:2]))})"
            )
            continue
        warns += [f"{template.name}: {m}" for m in render.get("missing", [])]
        warns += [f"{template.name}: adds text {e!r}" for e in render.get("extra", [])]
    if fails:
        return _Outcome(Status.FAILED, _listed(fails), reason=Reason.FINDING)
    if warns:
        return _Outcome(Status.WARNING, _listed(warns + notes), items=warns, reason=Reason.FINDING)
    if notes and len(notes) == len(templates):
        return _Outcome(Status.PASSED, _listed(notes))
    return _Outcome(
        Status.PASSED,
        _listed(["test conversations render with only the messages and special tokens", *notes]),
    )


def _match_outcome(templates: list[_Template], problems: list[str]) -> _Outcome:
    if any(p.startswith("setup:") for p in problems):
        return _Outcome(Status.FAILED, _listed(problems), reason=Reason.SETUP)
    new = [t for t in templates if t.verdict == "new"]
    known = [f"{t.name}: {t.detail}" for t in templates if t.verdict != "new"]
    if new:
        detail = "new template(s), need approval: " + ", ".join(t.label for t in new)
        lines = [detail, *known, *problems]
        return _Outcome(Status.WARNING, _listed(lines), items=lines, reason=Reason.FINDING)
    return _Outcome(Status.PASSED, _listed([*known, *problems]))


def _listed(lines: list[str]) -> str:
    more = f" (+{len(lines) - SHOWN} more)" if len(lines) > SHOWN else ""
    return "; ".join(lines[:SHOWN]) + more
