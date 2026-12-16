"""Build and check source bundles for ``cmpnd deploy <file>``, ``cmpnd optimize`` and deploys from Python.

The CLI copies authored files into a deterministic ZIP. It never imports the file in
the CLI process. A short-lived child imports the exact staged ZIP, resolves the
entrypoints the manifest declares, and returns the facts the platform needs.

One file can declare more than one entrypoint. ``cmpnd optimize gepa <file>`` reads
``metric`` always, ``program`` unless ``--deployment-id`` names one, and ``proposer``
when the file binds it — so the same bundle is the program's deployed source and the
run's metric, and the datasets the file builds ride along as data.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import stat
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path, PurePosixPath
from typing import Any

from cmpnd_ingest.endpoints import Endpoints

from . import _account, labels

_MAX_BUNDLE_BYTES = 50 * 1024 * 1024
_CHECK_TIMEOUT_SECONDS = 60.0
_CHECK_TIMEOUT_ENV = "CMPND_AUTHORED_IMPORT_TIMEOUT_SECONDS"


class SourceCheckError(ValueError):
    """The isolated authored-source import check refused a bundle."""


@dataclass(frozen=True)
class ProgramFacts:
    """Facts derived by importing the staged program without calling forward."""

    entrypoint_kind: str = "instance"
    module_class: str | None = None
    signature_name: str | None = None
    input_fields: list[str] = field(default_factory=list)
    output_fields: list[str] = field(default_factory=list)
    input_field_types: list[str] = field(default_factory=list)
    output_field_types: list[str] = field(default_factory=list)
    # The program's own LM as a hosted call spends it: ``{model, protocol, sampling}``, from
    # ``lm_configuration.lm_binding``. None when the program names no LM.
    lm: dict[str, Any] | None = None
    max_input_size: int | None = None
    max_output_size: int | None = None
    tool_references: list[dict[str, Any]] = field(default_factory=list)
    tool_declarations: list[dict[str, Any]] = field(default_factory=list)
    routes: list[dict[str, Any]] = field(default_factory=list)
    lm_capabilities: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def minimal(cls) -> ProgramFacts:
        """Return a small fixture-friendly value."""
        return cls()

    @classmethod
    def from_json(cls, value: dict[str, Any]) -> ProgramFacts:
        return cls(**{name: value[name] for name in cls.__dataclass_fields__ if name in value})

    @property
    def model(self) -> str | None:
        """The model the program's LM names, as written, or None when it names none."""
        return self.lm["model"] if self.lm else None

    def deploy_body(self) -> dict[str, Any]:
        """Return fields the deployment create route accepts."""
        body: dict[str, Any] = {}
        for name in (
            "module_class",
            "signature_name",
            "max_input_size",
            "max_output_size",
        ):
            value = getattr(self, name)
            if value is not None and value != "":
                body[name] = value
        if self.lm:
            body["lm"] = dict(self.lm)
        if self.signature_name is not None:
            for name in ("input_fields", "output_fields", "input_field_types", "output_field_types"):
                body[name] = getattr(self, name)
        if self.tool_references:
            body["tool_references"] = self.tool_references
        return body


@dataclass(frozen=True)
class PreparedSource:
    bundle: bytes
    facts: ProgramFacts
    dependency_versions: dict[str, str]


def prepare_file(
    source: str | Path,
    *,
    source_root: str | Path | None = None,
    includes: list[str | Path] | None = None,
    entrypoint: str = "program",
    api_key: str | None = None,
    endpoint: str | Endpoints | None = None,
) -> PreparedSource:
    """Stage one authored Python file and its explicit includes."""
    members, program = _stage(source, source_root, includes, "program")
    return _prepare(members, program, entrypoint, api_key=api_key, endpoint=endpoint)


def _stage(
    source: str | Path,
    source_root: str | Path | None,
    includes: list[str | Path] | None,
    label: str,
) -> tuple[dict[str, bytes], str]:
    """Copy one entry file and its explicit includes into archive-path order.

    Shared by the program bundle and the optimize bundle because the member rules are
    one set of rules: the root defines every archive path, nothing escapes it, and only
    what was asked for is carried. ``label`` is what a refusal calls the entry file.
    """
    source_path = Path(source).expanduser()
    root = Path(source_root).expanduser() if source_root is not None else source_path.parent
    root = _plain_directory(root, "source root")
    source_path = _plain_file(source_path, label)
    members: dict[str, bytes] = {}
    _add_file(members, root, source_path)
    for included in includes or []:
        _add_path(members, root, Path(included).expanduser())
    return members, _relative_name(root, source_path)


def prepare_stdin(
    source: bytes | str,
    *,
    entrypoint: str = "program",
    api_key: str | None = None,
    endpoint: str | Endpoints | None = None,
) -> PreparedSource:
    """Stage stdin as the single authored ``program.py`` member."""
    raw = source.encode() if isinstance(source, str) else source
    return _prepare({"program.py": raw}, "program.py", entrypoint, api_key=api_key, endpoint=endpoint)


def _prepare(
    members: dict[str, bytes],
    program: str,
    entrypoint: str,
    *,
    api_key: str | None,
    endpoint: str | Endpoints | None,
    manifest_extra: dict[str, Any] | None = None,
    lm_capabilities: dict[str, Any] | None = None,
) -> PreparedSource:
    """Write the manifest for ``members``, check the bundle in a fresh child, and answer both.

    ``cmpnd deploy <file>`` and a deploy from Python (``packaging.prepare_module``) both
    build their bundle here, so both run the same import check and send the facts it
    reads. ``manifest_extra`` adds manifest keys, such as the metric a deploy from Python
    carries. ``lm_capabilities`` adds declarations made on an LM object the bundle does
    not build itself.
    """
    if not members.get(program, b"").strip():
        raise ValueError("the authored program is empty")
    if not entrypoint or not entrypoint.isidentifier():
        raise ValueError("entrypoint must be a Python identifier")
    versions = _dependency_versions()
    bundle_members = ["manifest.json", *sorted(members)]
    manifest: dict[str, Any] = {
        **(manifest_extra or {}),
        "program": program,
        "source_format": "authored",
        "entrypoint": entrypoint,
        "members": bundle_members,
        "authored": True,
        "dependency_versions": versions,
        "imports_cmpnd": imports_cmpnd(members),
    }
    bundle = _zip(manifest, members)
    facts = _check_bundle(bundle, api_key=api_key, endpoint=endpoint, memo=not manifest["imports_cmpnd"])
    if facts.routes:
        manifest["routes"] = facts.routes
    for route in manifest.get("routes", []):
        if "asset" in route:
            name = route["asset"]
            if name == program or name not in members:
                raise ValueError(f"Route {route['path']} needs an explicit file. Deploy with --include {name}")
            members[name].decode("utf-8")
    capabilities = {**facts.lm_capabilities, **(lm_capabilities or {})}
    if capabilities:
        manifest["lm_capabilities"] = capabilities
    if facts.tool_declarations:
        # The child pinned these declarations while importing this exact source.
        # Serve checks each schema hash against the registry again on create, so
        # adding the declarations to the manifest does not need a second import.
        manifest["tools"] = facts.tool_declarations
    if facts.routes or capabilities or facts.tool_declarations:
        bundle = _zip(manifest, members)
    return PreparedSource(bundle=bundle, facts=facts, dependency_versions=versions)


#: The names an optimize file binds, which are the names ``cmpnd optimize`` has always
#: read off it. They stay fixed rather than becoming flags: the file is the contract, and
#: a run whose metric is selected on the command line is a run nobody can reproduce from
#: the file alone.
OPTIMIZE_PROGRAM = "program"
OPTIMIZE_METRIC = "metric"
OPTIMIZE_PROPOSER = "proposer"

#: Where the datasets the file builds land in the run's bundle. Data, not code — so they
#: are NOT listed in the manifest's ``members``, and the bundle the optimizer forwards as
#: the metric is the member list without them.
TRAINSET_MEMBER = "trainset.ndjson"
VALSET_MEMBER = "valset.ndjson"
#: Where a DSPy ``InstructionProposer`` the file binds as ``proposer`` lands: its settings,
#: data rather than code, so no manifest lists it either.
INSTRUCTION_PROPOSER_MEMBER = "instruction_proposer.json"


@dataclass(frozen=True)
class OptimizeFacts:
    """What one import of the authored optimize file found in it."""

    metric_entrypoint: str = OPTIMIZE_METRIC
    program_entrypoint: str | None = None
    proposer_entrypoint: str | None = None
    lms: dict[str, Any] | None = None
    trainset_rows: int = 0
    valset_rows: int = 0
    program: ProgramFacts | None = None

    @classmethod
    def minimal(cls) -> OptimizeFacts:
        """Return a small fixture-friendly value."""
        return cls()


@dataclass(frozen=True)
class PreparedOptimize:
    """One authored file, staged as the two artifacts a run needs.

    ``program_bundle`` is the deployment's own source and is absent when the file binds
    no program, which is what ``--deployment-id`` means. ``optimization_bundle`` is that
    same manifest and the same members plus the two datasets, so every path the manifest
    names is byte-identical in both — which is what lets an executor union the metric's
    bundle with the program's into one mount instead of refusing a conflict.
    """

    optimization_bundle: bytes
    program_bundle: bytes | None
    members: dict[str, bytes]
    facts: OptimizeFacts
    dependency_versions: dict[str, str]


def prepare_optimize_file(
    source: str | Path,
    *,
    optimizer: str,
    source_root: str | Path | None = None,
    includes: list[str | Path] | None = None,
    program_allowed: bool = True,
    api_key: str | None = None,
    endpoint: str | Endpoints | None = None,
) -> PreparedOptimize:
    """Stage one authored optimize file and its explicit includes."""
    members, entry = _stage(source, source_root, includes, "optimize file")
    return _prepare_optimize(
        members,
        entry,
        optimizer=optimizer,
        program_allowed=program_allowed,
        api_key=api_key,
        endpoint=endpoint,
    )


def prepare_optimize_stdin(
    source: bytes | str,
    *,
    optimizer: str,
    program_allowed: bool = True,
    api_key: str | None = None,
    endpoint: str | Endpoints | None = None,
) -> PreparedOptimize:
    """Stage stdin as the single authored ``program.py`` member."""
    raw = source.encode() if isinstance(source, str) else source
    return _prepare_optimize(
        {"program.py": raw},
        "program.py",
        optimizer=optimizer,
        program_allowed=program_allowed,
        api_key=api_key,
        endpoint=endpoint,
    )


def _prepare_optimize(
    members: dict[str, bytes],
    entry: str,
    *,
    optimizer: str,
    program_allowed: bool,
    api_key: str | None,
    endpoint: str | Endpoints | None,
) -> PreparedOptimize:
    """Build both bundles from one import of the staged bytes.

    The manifest the child imports under names only the metric, because which of
    ``program`` and ``proposer`` the file binds is what the import is for. The final
    manifest names what the child actually found, so it never declares an entrypoint the
    file does not honour.
    """
    if not members.get(entry, b"").strip():
        raise ValueError("the authored optimize file is empty")
    reserved = sorted({TRAINSET_MEMBER, VALSET_MEMBER, INSTRUCTION_PROPOSER_MEMBER}.intersection(members))
    if reserved:
        names = " and ".join(reserved)
        verb = "is" if len(reserved) == 1 else "are"
        raise ValueError(
            f"{names} {verb} reserved for the files cmpnd optimize writes; "
            "rename the included file or place it below a directory"
        )
    versions = _dependency_versions()
    manifest: dict[str, Any] = {
        "metric": entry,
        "metric_entrypoint": OPTIMIZE_METRIC,
        "members": ["manifest.json", *sorted(members)],
        "authored": True,
        "dependency_versions": versions,
    }
    answer, produced = _run_check(
        _zip(manifest, members),
        api_key=api_key,
        endpoint=endpoint,
        ask={
            "entry": entry,
            "optimizer": optimizer,
            "program_allowed": program_allowed,
            "metric_entrypoint": OPTIMIZE_METRIC,
            "program_entrypoint": OPTIMIZE_PROGRAM,
            "proposer_entrypoint": OPTIMIZE_PROPOSER,
        },
        collect=(TRAINSET_MEMBER, VALSET_MEMBER, INSTRUCTION_PROPOSER_MEMBER),
    )
    found = answer["optimize"]
    program_facts = ProgramFacts.from_json(answer["facts"]) if answer.get("facts") else None
    facts = OptimizeFacts(
        metric_entrypoint=found["metric_entrypoint"],
        program_entrypoint=found.get("program_entrypoint"),
        proposer_entrypoint=found.get("proposer_entrypoint"),
        lms=found.get("lms"),
        trainset_rows=found["trainset_rows"],
        valset_rows=found["valset_rows"],
        program=program_facts,
    )
    missing = [name for name in (TRAINSET_MEMBER, VALSET_MEMBER) if name not in produced]
    if missing:
        raise SourceCheckError(f"the import check reported no {' and no '.join(missing)}")
    if facts.program_entrypoint:
        manifest["program"] = entry
        manifest["entrypoint"] = facts.program_entrypoint
    if facts.proposer_entrypoint:
        manifest["proposer"] = entry
        manifest["proposer_entrypoint"] = facts.proposer_entrypoint
    if program_facts is not None and program_facts.tool_declarations:
        manifest["tools"] = program_facts.tool_declarations
    if found.get("lm_capabilities"):
        manifest["lm_capabilities"] = found["lm_capabilities"]
    program_bundle = _zip(manifest, members) if facts.program_entrypoint else None
    optimization_bundle = _zip(manifest, {**members, **produced})
    return PreparedOptimize(
        optimization_bundle=optimization_bundle,
        program_bundle=program_bundle,
        members=dict(members),
        facts=facts,
        dependency_versions=versions,
    )


@dataclass(frozen=True)
class EvalFacts:
    """What one import of the authored eval file found in it."""

    input_fields: list[str] = field(default_factory=list)
    label_fields: list[str] = field(default_factory=list)
    example_count: int = 0
    judges: dict[str, dict[str, Any]] = field(default_factory=dict)
    failure_score: float = 0.0
    metric_entrypoint: str = "metric"


@dataclass(frozen=True)
class PreparedEval:
    """One authored eval file, staged as the bundle a platform eval stores."""

    eval_bundle: bytes
    facts: EvalFacts


DEVSET_MEMBER = "devset.ndjson"


def prepare_eval_file(
    source: str | Path,
    *,
    source_root: str | Path | None = None,
    includes: list[str | Path] | None = None,
    api_key: str | None = None,
    endpoint: str | Endpoints | None = None,
) -> PreparedEval:
    """Stage one authored eval file and its explicit includes."""
    members, entry = _stage(source, source_root, includes, "eval file")
    return _prepare_eval(members, entry, api_key=api_key, endpoint=endpoint)


def prepare_eval_stdin(
    source: bytes | str,
    *,
    api_key: str | None = None,
    endpoint: str | Endpoints | None = None,
) -> PreparedEval:
    """Stage stdin as the single authored ``eval.py`` member.

    The name differs from a stdin program's ``program.py``, because a run merges the eval
    bundle into the deployed program's mount.
    """
    raw = source.encode() if isinstance(source, str) else source
    return _prepare_eval({"eval.py": raw}, "eval.py", api_key=api_key, endpoint=endpoint)


def _prepare_eval(
    members: dict[str, bytes], entry: str, *, api_key: str | None, endpoint: str | Endpoints | None
) -> PreparedEval:
    """Build the eval bundle from one import of the staged bytes.

    The manifest the child imports under names the file only, because the metric's name
    is what the import finds. The final manifest names it.
    """
    if not members.get(entry, b"").strip():
        raise ValueError("the authored eval file is empty")
    if DEVSET_MEMBER in members:
        raise ValueError(f"{DEVSET_MEMBER} is reserved for the file cmpnd evals push writes; rename the included file")
    versions = _dependency_versions()
    manifest: dict[str, Any] = {
        "metric": entry,
        "members": ["manifest.json", *sorted(members)],
        "authored": True,
        "dependency_versions": versions,
    }
    answer, produced = _run_check(
        _zip(manifest, members),
        api_key=api_key,
        endpoint=endpoint,
        ask={"entry": entry},
        collect=(DEVSET_MEMBER,),
        ask_key="eval",
    )
    found = answer["eval"]
    if DEVSET_MEMBER not in produced:
        raise SourceCheckError(f"the import check reported no {DEVSET_MEMBER}")
    facts = EvalFacts(
        input_fields=found["input_fields"],
        label_fields=found["label_fields"],
        example_count=found["example_count"],
        judges=found["judges"],
        failure_score=found["failure_score"],
        metric_entrypoint=found["metric_entrypoint"],
    )
    manifest["metric_entrypoint"] = facts.metric_entrypoint
    return PreparedEval(eval_bundle=_zip(manifest, {**members, **produced}), facts=facts)


def imports_cmpnd(members: dict[str, bytes]) -> bool:
    """Whether a Python member of the bundle imports cmpnd, read from its source.

    An `import cmpnd…` or `from cmpnd… import` anywhere in a `.py` member counts, at
    module scope or inside a function. A member that does not parse counts too, because
    it may hold an import nobody can read. A name built at run time, such as
    `importlib.import_module("cmpnd")`, is not seen. The manifest records the answer as
    `imports_cmpnd`, and a download requires the SDK exactly when it is true.
    """
    for name, contents in members.items():
        if not name.endswith(".py"):
            continue
        try:
            tree = ast.parse(contents, filename=name)
        except (SyntaxError, ValueError):
            return True
        for node in ast.walk(tree):
            if isinstance(node, ast.Import) and any(_is_cmpnd(alias.name) for alias in node.names):
                return True
            if isinstance(node, ast.ImportFrom) and node.level == 0 and _is_cmpnd(node.module or ""):
                return True
    return False


def _is_cmpnd(module: str) -> bool:
    return module == "cmpnd" or module.startswith("cmpnd.")


def _dependency_versions() -> dict[str, str]:
    def version(name: str) -> str:
        try:
            return importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            return "unknown"

    versions = {"python": platform.python_version(), "cmpnd": version("cmpnd")}
    # A bundle that names no DSPy leaves serve to choose the platform's default line.
    dspy_version = labels.installed_dspy_version()
    if dspy_version:
        versions["dspy"] = dspy_version
    return versions


def _zip(manifest: dict[str, Any], members: dict[str, bytes]) -> bytes:
    manifest_bytes = json.dumps(manifest, indent=2, sort_keys=True).encode() + b"\n"
    uncompressed_size = len(manifest_bytes) + sum(len(contents) for contents in members.values())
    if uncompressed_size > _MAX_BUNDLE_BYTES:
        raise ValueError(
            f"source bundle is {uncompressed_size} bytes uncompressed; the limit is {_MAX_BUNDLE_BYTES} bytes"
        )
    output = BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        _write_member(archive, "manifest.json", manifest_bytes)
        for name in sorted(members):
            _write_member(archive, name, members[name])
    bundle = output.getvalue()
    if len(bundle) > _MAX_BUNDLE_BYTES:
        raise ValueError(f"source bundle is {len(bundle)} bytes; the limit is {_MAX_BUNDLE_BYTES} bytes")
    return bundle


def _write_member(archive: zipfile.ZipFile, name: str, contents: bytes) -> None:
    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (stat.S_IFREG | 0o644) << 16
    archive.writestr(info, contents)


def _plain_directory(path: Path, label: str) -> Path:
    if path.is_symlink():
        raise ValueError(f"{label} may not be a symbolic link: {path}")
    resolved = path.resolve()
    if not resolved.is_dir():
        raise ValueError(f"{label} is not a directory: {path}")
    return resolved


def _plain_file(path: Path, label: str) -> Path:
    if path.is_symlink():
        raise ValueError(f"{label} may not be a symbolic link: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise ValueError(f"{label} is not a regular file: {path}")
    return resolved


def _relative_name(root: Path, path: Path) -> str:
    try:
        relative = path.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"{path} is outside source root {root}") from exc
    name = PurePosixPath(*relative.parts).as_posix()
    if name in ("", ".") or name == "manifest.json":
        raise ValueError(f"{path} cannot become a source-bundle member")
    return name


def _add_file(members: dict[str, bytes], root: Path, path: Path) -> None:
    path = _plain_file(path, "included path")
    name = _relative_name(root, path)
    if name in members:
        raise ValueError(f"source bundle member is included more than once: {name}")
    members[name] = path.read_bytes()
    source_size = sum(len(value) for value in members.values())
    if source_size > _MAX_BUNDLE_BYTES:
        raise ValueError(f"source members are {source_size} bytes; the limit is {_MAX_BUNDLE_BYTES} bytes")


def _add_path(members: dict[str, bytes], root: Path, path: Path) -> None:
    if path.is_symlink():
        raise ValueError(f"included path may not be a symbolic link: {path}")
    resolved = path.resolve()
    _relative_name(root, resolved)
    if resolved.is_file():
        _add_file(members, root, resolved)
        return
    if not resolved.is_dir():
        raise ValueError(f"included path is not a regular file or directory: {path}")
    for directory, directory_names, file_names in os.walk(resolved, followlinks=False):
        base = Path(directory)
        for name in directory_names:
            child = base / name
            if child.is_symlink():
                raise ValueError(f"included path may not contain a symbolic link: {child}")
        for name in file_names:
            _add_file(members, root, base / name)


#: The import check's answers for bundles this process already checked, by
#: :func:`_memo_key`, oldest first. A notebook that deploys one program twice checks it once.
_CHECKED: dict[tuple[str, str | Endpoints | None, bool, str], dict[str, Any]] = {}
_CHECKED_LIMIT = 64


def _memo_key(
    bundle: bytes, *, api_key: str | None, endpoint: str | Endpoints | None
) -> tuple[str, str | Endpoints | None, bool, str]:
    """What the child's answer depends on, for a bundle that does not import cmpnd.

    The child reads the bundle, the endpoint and the key, and imports it with this
    interpreter and its installed packages. The bundle's digest covers its bytes and the
    manifest's ``dependency_versions``, which name this Python, cmpnd and DSPy, so an
    upgrade of either within the process changes the key. The key's value never shapes
    the answer, only whether one is present.
    """
    return (hashlib.sha256(bundle).hexdigest(), endpoint, bool(api_key), sys.executable)


def _check_bundle(
    bundle: bytes, *, api_key: str | None, endpoint: str | Endpoints | None, memo: bool = False
) -> ProgramFacts:
    """Import the exact ZIP in a fresh child with no user environment.

    With ``memo``, a bundle this process already checked with the same inputs is
    answered from :data:`_CHECKED`. Only a bundle that does not import cmpnd may ask for
    that, because cmpnd is how a program reads the platform, such as the tool registry,
    and the platform can answer differently a minute later. An answer that names tools
    is never kept either, and a refusal is never kept, so a fix is checked at once.
    """
    key = _memo_key(bundle, api_key=api_key, endpoint=endpoint) if memo else None
    if key is not None and key in _CHECKED:
        answer = _CHECKED.pop(key)
        _CHECKED[key] = answer
        return ProgramFacts.from_json(copy.deepcopy(answer))
    answer, _ = _run_check(bundle, api_key=api_key, endpoint=endpoint)
    facts = answer["facts"]
    if key is not None and not facts.get("tool_references") and not facts.get("tool_declarations"):
        _CHECKED[key] = copy.deepcopy(facts)
        while len(_CHECKED) > _CHECKED_LIMIT:
            del _CHECKED[next(iter(_CHECKED))]
    return ProgramFacts.from_json(facts)


def _run_check(
    bundle: bytes,
    *,
    api_key: str | None,
    endpoint: str | Endpoints | None,
    ask: dict[str, Any] | None = None,
    collect: tuple[str, ...] = (),
    ask_key: str = "optimize",
) -> tuple[dict[str, Any], dict[str, bytes]]:
    """Import the exact ZIP in a fresh child with no user environment.

    ``ask`` is the extra work the child is asked for beyond the program facts — today
    the optimize file's metric, proposer and datasets. ``collect`` names files the child
    writes into its own working directory and this side reads back before the directory
    is removed: that is how a ``trainset`` leaves the child as data rather than as
    Python, which is the only shape the optimizer reads it in anyway.
    """
    timeout = _check_timeout()
    produced: dict[str, bytes] = {}
    with tempfile.TemporaryDirectory(prefix="cmpnd-source-check-") as directory:
        work = Path(directory)
        bundle_path = work / "source.zip"
        bundle_path.write_bytes(bundle)
        request: dict[str, Any] = {
            "bundle": str(bundle_path),
            "api_key": api_key,
            "endpoint": _account.endpoints(endpoint).app if endpoint is not None else None,
            "work_dir": str(work),
        }
        if ask is not None:
            request[ask_key] = ask
        environment = {
            key: value
            for key, value in os.environ.items()
            if key in {"PATH", "SYSTEMROOT", "TMPDIR", "TEMP", "TMP", "LANG", "LC_ALL"}
        }
        environment.update({"PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"})
        try:
            checked = subprocess.run(
                [sys.executable, "-m", "cmpnd._authored_import"],
                input=json.dumps(request),
                text=True,
                capture_output=True,
                env=environment,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise SourceCheckError(
                f"the authored program did not finish importing within {timeout:g}s. "
                f"Raise {_CHECK_TIMEOUT_ENV} if module-scope setup needs longer."
            ) from exc
        for name in collect:
            produced_path = work / name
            if produced_path.is_file():
                produced[name] = produced_path.read_bytes()
    try:
        answer = json.loads(checked.stdout)
    except json.JSONDecodeError as exc:
        detail = checked.stderr.strip() or "the import checker returned no readable answer"
        raise SourceCheckError(detail) from exc
    if checked.returncode != 0 or answer.get("error"):
        raise SourceCheckError(str(answer.get("error") or checked.stderr.strip()))
    return answer, produced


def _check_timeout() -> float:
    raw = os.environ.get(_CHECK_TIMEOUT_ENV)
    if raw is None:
        return _CHECK_TIMEOUT_SECONDS
    try:
        timeout = float(raw)
    except ValueError as exc:
        raise ValueError(f"{_CHECK_TIMEOUT_ENV} must be a positive number of seconds") from exc
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError(f"{_CHECK_TIMEOUT_ENV} must be a positive number of seconds")
    return timeout
