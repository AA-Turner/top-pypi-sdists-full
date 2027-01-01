"""Scanner adapters: run each scanner in the sandbox and read its report.

Each adapter builds the command that runs its scanner as a container's own process
(quarantine read-only, no network), parses the scanner's JSON into common findings, and
says exactly which files it scanned. Anything unexpected (an unknown exit code, output
that is not the expected JSON, a scanner-reported error) is an error, and an error is a
fail, never a pass.

Finding levels:

- ``fail``: a threat (ModelScan CRITICAL/HIGH, ModelAudit critical, gguf-radar MALICIOUS).
- ``warn``: suspicious but not necessarily wrong (ModelScan MEDIUM, ModelAudit warning,
  gguf-radar SUSPICIOUS or INCOMPLETE). Needs sign-off.
- ``info``: noted only.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import cache
from importlib.resources import files as package_files
from typing import Any, ClassVar, Literal, Protocol

from lazaret_ml.sandbox.docker import ProgramOutput
from lazaret_ml.sandbox.monitor import Program, Programs

FILES = "/quarantine/files"
Level = Literal["fail", "warn", "info"]
# Findings kept with a check, per scanner. Only what is stored and shown is capped: the
# check's status is decided over every finding the scanner reported.
MAX_FINDINGS = 200

# File kinds each scanner must cover when they are present.
PICKLE = "pytorch-pickle"
# The Trainer's pickled arguments, left out but scanned like any pickle.
TRAINING_ARGS = "training-args"
# Python's platform module runs `uname -p` the first time it is asked for the CPU type.
# Both ModelScan and ModelAudit do this. Only the image's own uname may run, with exactly
# that command line.
PLATFORM_UNAME: Programs = frozenset(
    {
        Program(
            "/usr/bin/uname",
            # From the pinned base image (BASE_IMAGE), linux/amd64 and linux/arm64.
            frozenset(
                {
                    "458ea035850a5802a46ceb931e2864f9649a9030f43342156c54768f7ffddb3e",
                    "d2be7afa7502647bb7efdd9ac226adb25844aa6a439e2dbacd34ec998aac4a14",
                }
            ),
            ("uname", "-p"),
        )
    }
)


@dataclass(frozen=True)
class Finding:
    scanner: str
    level: Level
    path: str
    message: str


@dataclass
class ScanReport:
    scanner: str
    version: str
    findings: list[Finding] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    scanned: set[str] = field(default_factory=set)
    # Files the scanner says it could not read fully, with its reasons. They do not count
    # as scanned; the scan step decides what that means for each file.
    partial: dict[str, str] = field(default_factory=dict)
    # Of those, files whose only gaps are ones Lazaret knows: ONNX models' ``size`` and/or
    # ``schema`` (see :func:`_onnx_gaps`), and ``text`` (see TEXT_ROUTING_REASON).
    gaps: dict[str, set[str]] = field(default_factory=dict)
    # .msgpack files whose only failing findings come from reading them as a pickle (see
    # :func:`_misread_pickle`): why their scan did not finish, and those findings.
    misread: dict[str, tuple[str, set[Finding]]] = field(default_factory=dict)
    # Findings inside a PyTorch archive that may only come from reading a weight as a pickle
    # (see :func:`_unreadable_pickle`), and the positions the pickles would start at.
    misread_weights: dict[Finding, set[int]] = field(default_factory=dict)


class Scanner(Protocol):
    name: str
    allowed_programs: Programs
    may_fork: bool
    env: ClassVar[dict[str, str]]

    def wanted(self, path: str, kind: str) -> bool:
        """Whether this scanner should look at the file."""
        ...

    def command(self, paths: list[str], timeout_seconds: int) -> list[str]: ...

    def parse(self, output: ProgramOutput, paths: list[str]) -> ScanReport: ...


@cache
def pinned_versions() -> dict[str, str]:
    """Package versions installed in the worker image, from its hash lock."""
    text = (package_files("lazaret_ml") / "data" / "worker-requirements.txt").read_text(
        encoding="utf-8"
    )
    return dict(re.findall(r"^([a-z0-9-]+)==(\S+)", text, re.MULTILINE))


def _relative(location: object) -> str:
    """'/quarantine/files/a/b.pkl (pos 45)' -> 'a/b.pkl'."""
    text = str(location or "")
    text = re.sub(r" \(.*\)$", "", text)
    return text.removeprefix(FILES + "/").removeprefix(FILES)


def _archive_limits(checks: object) -> dict[str, set[str]]:
    """Keep bounded diagnostics for incomplete ZIP scans without copying member names."""
    limits: dict[str, set[str]] = {}
    messages = {
        "trusted PyTorch storage literal inspection work allowance exhausted": "work limit",
        "trusted PyTorch storage prefix exceeds pickle discovery probe": "prefix limit",
    }
    if not isinstance(checks, list):
        return limits
    for check in checks:
        if not isinstance(check, dict) or check.get("name") != "Pickle Discovery":
            continue
        details = check.get("details")
        if check.get("status") != "failed" or not isinstance(details, dict):
            continue
        entries = details.get("entries")
        if not isinstance(entries, list):
            continue
        path = _relative(check.get("location"))
        for entry in entries:
            if isinstance(entry, dict) and isinstance(entry.get("exception"), str):
                label = messages.get(entry["exception"])
                if label:
                    limits.setdefault(path, set()).add(label)
    return limits


def _partial_scans(metadata: object, checks: object = None) -> dict[str, str]:
    """Files ModelAudit says it could not scan fully, with its reasons."""
    if not isinstance(metadata, dict):
        return {}
    limits = _archive_limits(checks)
    partial = {}
    for location, entry in metadata.items():
        if not isinstance(entry, dict):
            continue
        if entry.get("analysis_incomplete") or entry.get("scan_outcome") == "inconclusive":
            reasons = entry.get("scan_outcome_reasons") or ["no reason given"]
            path = _relative(location)
            detail = ", ".join(map(str, reasons))
            if path in limits and "pytorch_zip_pickle_discovery_incomplete" in detail:
                detail += ", archive inspection reached " + " and ".join(sorted(limits[path]))
            partial[path] = _text(detail)
    return partial


# ModelAudit's ONNX coverage gaps Lazaret knows, by the reason it gives in file metadata.
RAW_REASON = "onnx_raw_detection_analysis_incomplete"
SCHEMA_REASON = "onnx_schema_validation_failed"
# Above its whole-file read limit (512 MiB) ModelAudit reads ONNX structure from the file
# in bounded pieces: no raw byte detectors, no network string scan, no schema check.
SIZE_GAPS = frozenset({"raw_detector_budget_exceeded", "structured_text_unavailable"})
SIZE_SCHEMA_REASON = "file_backed_structure_not_full_model_proto"
# ModelAudit sends a file with no extension (LICENSE, NOTICE) to its Flax msgpack check,
# which cannot finish on plain text. Lazaret accepts it only for a documentation file it
# has read itself as plain text (see the scan step).
TEXT_ROUTING_REASON = "flax_msgpack_routing_incomplete"


def _onnx_gaps(path: str, reasons: str, checks: object) -> set[str] | None:
    """What kept ModelAudit from finishing an ONNX model, if every reason is a known gap:
    ``size`` (over its read limit), ``schema`` (the onnx checker refused an op) and
    ``external`` (it never runs the onnx checker on a model with external data).
    None when any reason or check detail is something else."""
    if not path.endswith(".onnx") or not isinstance(checks, list):
        return None
    wanted = {r.strip() for r in reasons.split(",")}
    if not wanted or not wanted <= {RAW_REASON, SCHEMA_REASON}:
        return None
    gaps: set[str] = set()
    explained: set[str] = set()
    for check in checks:
        if not isinstance(check, dict) or _relative(check.get("location")) != path:
            continue
        details = check.get("details")
        details = details if isinstance(details, dict) else {}
        name = check.get("name")
        if name == "Raw Detector Analysis Coverage" and check.get("status") != "passed":
            found = details.get("findings")
            if not isinstance(found, list) or not found:
                return None
            for item in found:
                if not isinstance(item, dict) or item.get("coverage_gap") not in SIZE_GAPS:
                    return None
            gaps.add("size")
            explained.add(RAW_REASON)
        elif name == "ONNX Schema Validation" and check.get("status") != "passed":
            if details.get("reason") == SIZE_SCHEMA_REASON:
                gaps.add("size")
            elif details.get("exception_type") == "ValidationError":
                gaps.add("schema")
            elif details.get("external_data_present") is True and not (
                details.keys() & {"exception", "exception_type", "reason"}
            ):
                gaps.add("external")
            else:
                return None
            explained.add(SCHEMA_REASON)
    return gaps if explained == wanted else None


def _text(value: object) -> str:
    return " ".join(str(value).split())[:300]


def _json_object(stdout: str) -> dict[str, Any]:
    """The JSON object a scanner printed, skipping any text before or after it.

    Strict: a control character inside a string (a console wrapping a long line) is an
    error, never a silently changed path.
    """
    start = stdout.find("{")
    if start < 0:
        raise ValueError("no JSON in the output")
    data, _ = json.JSONDecoder().raw_decode(stdout, start)
    if not isinstance(data, dict):
        raise ValueError("output is not a JSON object")
    return data


def _broken(report: ScanReport, output: ProgramOutput, codes: set[int]) -> bool:
    """Record an error if the program did not finish normally."""
    if output.error:
        report.errors.append(output.error)
        return True
    if output.exit_code not in codes:
        tail = output.stderr.strip().splitlines()[-1:] or [""]
        report.errors.append(f"exit code {output.exit_code}: {tail[0][:200]}")
        return True
    return False


def _keras_reader_missing(error: object) -> bool:
    """ModelScan saying its Lambda layer check for ``.keras`` files needs TensorFlow, which
    the worker does not have. ModelAudit reads those layers, and coverage lists a left-out
    file it did not finish, so only this one gap is a note. Kept files are never Keras."""
    return (
        isinstance(error, dict)
        and error.get("category") == "DEPENDENCY"
        and "modelscan.scanners.KerasLambdaDetectScan" in str(error.get("description"))
        and str(error.get("source")).endswith(".keras")
    )


class ModelScan:
    """protectai/modelscan: pickle, PyTorch, Keras .h5/.keras, TensorFlow SavedModel."""

    name = "modelscan"
    allowed_programs: Programs = PLATFORM_UNAME
    may_fork = False
    suffixes = (".bin", ".pt", ".pth", ".pkl", ".pickle", ".ckpt", ".h5", ".keras", ".pb")
    # 0 clean, 1 issues found, 3 no supported files. 2 (errors) and 4 (usage) are errors.
    exit_codes = frozenset({0, 1, 3})
    levels: ClassVar[dict[str, Level]] = {
        "CRITICAL": "fail",
        "HIGH": "fail",
        "MEDIUM": "warn",
        "LOW": "info",
    }

    def wanted(self, path: str, kind: str) -> bool:
        return kind in (PICKLE, TRAINING_ARGS) or path.endswith(self.suffixes)

    # Its console wraps output at the terminal width; this keeps the JSON on one line.
    env: ClassVar[dict[str, str]] = {"COLUMNS": "1000000"}

    def command(self, paths: list[str], timeout_seconds: int) -> list[str]:
        return ["modelscan", "scan", "-p", FILES, "-r", "json", "-l", "ERROR"]

    def parse(self, output: ProgramOutput, paths: list[str]) -> ScanReport:
        report = ScanReport(self.name, pinned_versions().get("modelscan", "?"))
        if _broken(report, output, set(self.exit_codes)):
            return report
        try:
            data = _json_object(output.stdout)
            summary = data["summary"]
            report.version = str(summary.get("modelscan_version", report.version))
            scanned = summary.get("scanned", {}).get("scanned_files", [])
            # Archive members show as "model.bin:archive/data.pkl".
            report.scanned = {_relative(p).split(":", 1)[0] for p in scanned if isinstance(p, str)}
            for error in data.get("errors", []):
                if _keras_reader_missing(error):
                    report.findings.append(
                        Finding(
                            self.name,
                            "info",
                            _relative(error["source"]),
                            "Lambda layers not read by ModelScan; ModelAudit reads them",
                        )
                    )
                    continue
                report.errors.append(str(error)[:300])
            for issue in data.get("issues", []):
                level = self.levels.get(str(issue.get("severity")).upper(), "fail")
                report.findings.append(
                    Finding(
                        self.name,
                        level,
                        _relative(issue.get("source")),
                        _text(issue.get("description")),
                    )
                )
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            report.errors.append(f"cannot read the report: {exc}")
        return report


# PyTorch's own tensor rebuild function, which every PyTorch checkpoint calls. ModelAudit
# 0.3 warns that it cannot prove importing it is inert: that is about torch, not the file,
# and ModelScan and fickling still read the pickle. Only this warning becomes a note.
TORCH_REBUILD = frozenset({"torch._utils._rebuild_tensor_v2"})


def _torch_rebuild_only(issue: dict[str, Any]) -> bool:
    details = issue.get("details")
    return (
        isinstance(details, dict)
        and details.get("import_reference") in TORCH_REBUILD
        and details.get("source_backed_import_initialization_untrusted") is True
    )


def _keras_code(issue: dict[str, Any]) -> bool:
    """Python code stored in a Keras Lambda layer, which runs when the model is loaded or
    used. ModelAudit only warns when it cannot tell what the code does. Lambda layers that
    name a function instead of holding its code keep ModelAudit's own level."""
    details = issue.get("details")
    return (
        str(issue.get("type")).startswith("keras")
        and isinstance(details, dict)
        and str(details.get("function_format")).split("_")[0] in {"dict", "list"}
    )


_IMPORTABLE = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*", re.ASCII)


def _misread_pickle(issue: dict[str, Any], level: Level) -> bool:
    """A finding that only comes from reading a msgpack map as a pickle: its first byte as
    an extension number (see :mod:`lazaret_ml.formats.msgpack_file`) and a later byte as the
    call that uses it, or a warning that names nothing Python could import."""
    details = issue.get("details")
    if issue.get("type") != "pickle_check" or not isinstance(details, dict):
        return False
    if level == "fail":
        return details.get("opaque_extension") is True and details.get("global_position") == 0
    name = str(details.get("import_reference") or "")
    return name.startswith("copyreg.extension.") or not _IMPORTABLE.fullmatch(name)


_AT = re.compile(r" \((?:nested raw pickle|follow-on pickle stream) at pos (\d+)\)")


def _unreadable_pickle(issue: dict[str, Any]) -> int | None:
    """Where the pickle would start, for a finding that says only that the bytes could not
    be read as one or that they name an extension number. None for any other finding."""
    details = issue.get("details")
    if issue.get("type") != "pickle_check" or not isinstance(details, dict):
        return None
    location = str(issue.get("location") or "")
    at = _AT.search(location)
    if details.get("nested_encoding") == "raw" and details.get("nested_status") == "inconclusive":
        known = at is not None
    elif str(details.get("opcode")) in {"EXT1", "EXT2", "EXT4"}:
        known = str(details.get("symbol")).startswith("copyreg.extension.") and at is not None
    else:
        known = details.get("category") == "parse_error" and details.get("parsing_failed") is True
    if not known:
        return None
    return int(at.group(1)) if at else 0


class ModelAudit:
    """promptfoo/modelaudit: most formats, including ONNX, TF Lite, Flax, GGUF, safetensors."""

    name = "modelaudit"
    allowed_programs: Programs = PLATFORM_UNAME
    # It forks worker processes for larger models. They are still watched like the rest.
    may_fork = True
    env: ClassVar[dict[str, str]] = {}
    # 0 clean, 1 issues found. 2 means errors during the scan.
    exit_codes = frozenset({0, 1})
    levels: ClassVar[dict[str, Level]] = {
        "critical": "fail",
        "warning": "warn",
        "info": "info",
        "debug": "info",
    }

    def wanted(self, path: str, kind: str) -> bool:
        return True

    def command(self, paths: list[str], timeout_seconds: int) -> list[str]:
        return [
            "modelaudit",
            "scan",
            FILES,
            "--format",
            "json",
            "--no-cache",
            "--no-whitelist",
            "--max-size",
            "0",
            "--timeout",
            str(timeout_seconds),
        ]

    def parse(self, output: ProgramOutput, paths: list[str]) -> ScanReport:
        report = ScanReport(self.name, pinned_versions().get("modelaudit", "?"))
        if output.error:
            report.errors.append(output.error)
            return report
        try:
            data = _json_object(output.stdout)
            for asset in data.get("assets", []):
                if isinstance(asset, dict) and asset.get("type") not in {None, "unknown"}:
                    report.scanned.add(_relative(asset.get("path")))
            misread: dict[str, set[Finding]] = {}
            real: set[Finding] = set()  # the same words at another position may be real
            named: set[Finding] = set()  # the same, for weights in a PyTorch archive
            for issue in data.get("issues", []):
                level = self.levels.get(str(issue.get("severity")).lower(), "fail")
                if level == "warn" and _torch_rebuild_only(issue):
                    level = "info"
                if level == "warn" and _keras_code(issue):
                    level = "fail"
                finding = Finding(
                    self.name,
                    level,
                    _relative(issue.get("location")),
                    _text(issue.get("message")),
                )
                report.findings.append(finding)
                start = _unreadable_pickle(issue)
                if start is not None:
                    report.misread_weights.setdefault(finding, set()).add(start)
                elif level != "info":
                    named.add(finding)
                if finding.path.endswith(".msgpack") and _misread_pickle(issue, level):
                    misread.setdefault(finding.path, set()).add(finding)
                else:
                    real.add(finding)
            for finding in named:
                report.misread_weights.pop(finding, None)
            # A partial scan is not a scan: the file does not count as scanned. A file that
            # already has a failing finding fails anyway; its finding says more.
            partial = _partial_scans(data.get("file_metadata"), data.get("checks"))
            failing = {f.path for f in report.findings if f.level == "fail"}
            for path, reasons in partial.items():
                if path in failing:
                    threats = {f for f in report.findings if f.path == path and f.level == "fail"}
                    excused = misread.get(path, set()) - real
                    if threats <= excused:
                        report.misread[path] = (reasons, excused)
                    continue
                report.scanned.discard(path)
                report.partial[path] = reasons
                gaps = _onnx_gaps(path, reasons, data.get("checks"))
                if gaps:
                    report.gaps[path] = gaps
                elif reasons == TEXT_ROUTING_REASON:
                    report.gaps[path] = {"text"}
            if data.get("incomplete_coverage") and not partial:
                report.errors.append("the scan reported incomplete coverage")
            # ModelAudit exits 2 when coverage is incomplete. With no error reported and
            # every incomplete file listed, the partial files say it all: the scan step
            # fails each one unless it is a gap Lazaret knows and has checked itself.
            incomplete_only = (
                output.exit_code == 2
                and not data.get("has_errors")
                and bool(data.get("incomplete_coverage"))
                and bool(report.partial)
            )
            if data.get("has_errors") or (
                output.exit_code not in self.exit_codes and not incomplete_only
            ):
                report.errors.append(f"scan reported errors (exit code {output.exit_code})")
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            report.errors.append(f"cannot read the report: {exc}")
        return report


class GgufRadar:
    """Root0ne/gguf-radar: GGUF overlays, padding, dead blocks and poisoned chat templates."""

    name = "gguf-radar"
    allowed_programs: Programs = frozenset()
    may_fork = False
    env: ClassVar[dict[str, str]] = {}
    # 0 clean, 2 suspicious or malicious, 3 incomplete. 1 means an error.
    exit_codes = frozenset({0, 2, 3})
    levels: ClassVar[dict[str, Level]] = {
        "MALICIOUS": "fail",
        "SUSPICIOUS": "warn",
        "INCOMPLETE": "warn",
    }

    def wanted(self, path: str, kind: str) -> bool:
        return kind == "gguf" or path.endswith(".gguf")

    def command(self, paths: list[str], timeout_seconds: int) -> list[str]:
        return [
            "gguf-radar",
            "scan",
            *[f"{FILES}/{p}" for p in paths],
            "--no-token",
            "--json",
            "-",
            "--no-color",
        ]

    def parse(self, output: ProgramOutput, paths: list[str]) -> ScanReport:
        report = ScanReport(self.name, pinned_versions().get("gguf-radar", "?"))
        if _broken(report, output, set(self.exit_codes)):
            return report
        try:
            data = _json_object(output.stdout)
            report.version = str(data.get("version", report.version))
            for result in data["results"]:
                for item in result.get("files", []):
                    path = _relative(item.get("target"))
                    verdict = str(item.get("verdict"))
                    if verdict == "ERROR" or item.get("error"):
                        report.errors.append(f"{path}: {str(item.get('error'))[:200]}")
                        continue
                    report.scanned.add(path)
                    if verdict == "CLEAN":
                        continue
                    level = self.levels.get(verdict, "fail")
                    reasons = [str(a) for a in item.get("anomalies", [])]
                    reasons += [str(f) for f in item.get("template_findings", [])]
                    reasons += [
                        str(n.get("reason"))
                        for n in item.get("not_checked", [])
                        if isinstance(n, dict)
                    ]
                    message = f"{verdict}: " + ("; ".join(reasons)[:300] or "no details")
                    report.findings.append(Finding(self.name, level, path, message))
                if result.get("error"):
                    report.errors.append(str(result["error"])[:200])
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            report.errors.append(f"cannot read the report: {exc}")
        missing = sorted(set(paths) - report.scanned)
        if missing and not report.errors:
            report.errors.append(f"no verdict for {', '.join(missing[:3])}")
        return report


# Top-level packages whose classes ordinary training files pickle. fickling flags an
# import as unsafe when any part of its path is on its list, so
# ``accelerate.utils.dataclasses`` matches ``dataclasses``: for these it is a warning.
ML_PACKAGES = frozenset(
    {
        "accelerate",
        "deepspeed",
        "diffusers",
        "numpy",
        "peft",
        "safetensors",
        "scipy",
        "sentence_transformers",
        "sklearn",
        "tokenizers",
        "torch",
        "transformers",
        "trl",
    }
)
# Functions in those packages that run code, start programs or load more files: known
# pickle gadgets. Importing one fails the scan even though its package is listed above.
# A module ending in "." covers everything under it.
GADGETS = frozenset(
    {
        "numpy.f2py.crackfortran.myeval",
        "numpy.testing._private.utils.runstring",
        "numpy.load",
        "numpy.lib.npyio.load",
        "torch.jit.unsupported_tensor_ops.execWrapper",
        "torch.jit.load",
        "torch._inductor.codecache.compile_file",
        "torch.utils.collect_env.run",
        "torch.utils.bottleneck.__main__.",
        "torch.serialization.load",
        "torch.load",
        "torch.hub.",
    }
)
# fickling calls every call in a pickle unsafe, so these are notes at its lower levels.
_NOISY = frozenset({"OvertlyBadEval", "UnusedVariables"})
_FROM_IMPORT = re.compile(r"from ([A-Za-z_][\w.]*) import ([A-Za-z_][\w.]*)")
_PLAIN_IMPORT = re.compile(r"import ([A-Za-z_][\w.]*)")
_ML_LOADER_NAMES = frozenset(
    {"from_pretrained", "load", "load_checkpoint", "load_file", "load_model", "load_state_dict"}
)


def is_gadget(trigger: str) -> bool:
    found = _FROM_IMPORT.match(trigger)
    if found:
        name = f"{found.group(1)}.{found.group(2)}"
    else:
        found = _PLAIN_IMPORT.match(trigger)
        if not found:
            return False
        name = found.group(1)
    package = name.partition(".")[0]
    if package in ML_PACKAGES and name.rpartition(".")[2] in _ML_LOADER_NAMES:
        return True
    return name in GADGETS or any(
        g.endswith(".") and (name == g[:-1] or name.startswith(g)) for g in GADGETS
    )


class Fickling:
    """trailofbits/fickling: static analysis of decompiled pickles. Nothing is unpickled.

    Runs :mod:`lazaret_ml.worker.ficklingscan` in the worker image, which reports
    fickling's findings as they are; :meth:`level` decides what each one means.
    """

    name = "fickling"
    allowed_programs: Programs = frozenset()
    may_fork = False
    env: ClassVar[dict[str, str]] = {}
    suffixes = (".pkl", ".pickle", ".pt", ".pth", ".ckpt")

    def wanted(self, path: str, kind: str) -> bool:
        return kind in (PICKLE, TRAINING_ARGS) or path.endswith(self.suffixes)

    def command(self, paths: list[str], timeout_seconds: int) -> list[str]:
        return ["python", "-I", "-m", "lazaret_ml.worker.ficklingscan", FILES, *paths]

    @staticmethod
    def level(severity: str, analysis: str, trigger: str) -> Level:
        if severity == "OVERTLY_MALICIOUS" or analysis == "ZipChecksum" or is_gadget(trigger):
            return "fail"
        if severity == "LIKELY_OVERTLY_MALICIOUS":
            found = _FROM_IMPORT.match(trigger)
            top = found.group(1).split(".")[0] if found else ""
            if analysis == "UnsafeImports" and top in ML_PACKAGES:
                return "warn"
            return "fail"
        if severity in {"LIKELY_UNSAFE", "SUSPICIOUS"} and analysis not in _NOISY:
            return "warn"
        return "info"

    def parse(self, output: ProgramOutput, paths: list[str]) -> ScanReport:
        report = ScanReport(self.name, pinned_versions().get("fickling", "?"))
        if _broken(report, output, {0}):
            return report
        try:
            data = _json_object(output.stdout)
            report.version = str(data.get("fickling", report.version))
            seen: set[tuple[str, str]] = set()
            for item in data["files"]:
                path = str(item["path"])
                if item.get("error"):
                    report.errors.append(f"{path}: {_text(item['error'])[:200]}")
                    continue
                if item.get("truncated"):
                    report.errors.append(f"{path}: too many findings to report them all")
                    continue
                report.scanned.add(path)
                for found in item.get("findings", []):
                    message = _text(found.get("message"))
                    if (path, message) in seen:
                        continue
                    seen.add((path, message))
                    level = self.level(
                        str(found.get("severity")),
                        str(found.get("analysis")),
                        str(found.get("trigger") or ""),
                    )
                    report.findings.append(Finding(self.name, level, path, message))
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            report.errors.append(f"cannot read the report: {exc}")
        missing = sorted(set(paths) - report.scanned)
        if missing and not report.errors:
            report.errors.append(f"no verdict for {', '.join(missing[:3])}")
        return report


SCANNERS: tuple[Scanner, ...] = (ModelScan(), ModelAudit(), GgufRadar(), Fickling())
