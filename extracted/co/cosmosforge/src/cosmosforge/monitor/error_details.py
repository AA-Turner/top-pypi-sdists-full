"""Refine queue error categories using retained evidence from the same attempt."""

import os
import re
from datetime import datetime
from itertools import islice
from pathlib import Path
from stat import S_ISREG

import toml

from cosmosforge.core.k8s.isolation.compatibility import landlock_source_abi

from .artifacts import error_category, read_json, task_root, trial_paths

_LOG_LIMIT = 64 * 1024
_DEPENDENCY = re.compile(r"ModuleNotFoundError: No module named|ImportError: cannot import name")
_MISSING_FILE = re.compile(r"is not mounted|FileNotFoundError:|can't open file", re.I)
_BUILD_PATH = re.compile(r"; see (/[^\r\n]+\.log)(?:\r?\n|$)")
_REWARD_PATH = re.compile(r"No reward file found at (/[^\r\n]+?/verifier/reward\.txt)(?:\s|$)")
_UNQUOTED_PIP_VERSION = re.compile(r"""\bpip install\b[^\n]*[ \t]+[\w.-]+[<>]=?[^\s"']+""")
_STATIC_REVIEW_TRANSPORT = re.compile(
    r"ACK static review (pod startup|task upload|reference corpus upload|checker upload|checker execution):",
    re.I,
)
_KUBERNETES_TRANSFER_TIMEOUT = re.compile(r"Kubernetes exec transfer timed out", re.I)
_USER_ERROR_PREFIXES = (
    "Build /", "Oracle / missing ", "Oracle execution", "Verifier /", "GPU unsupported",
)
_UNRESOLVED = {"Build / setup", "Reward missing", "Verifier subprocess setup",
               "Image source unavailable", "Other execution error"}
_PLATFORM_BUILD_LOGS = {
    "push.log": "Registry publication",
    "load.log": "Docker image load",
    "save.log": "Docker image save",
    "tag.log": "Docker image tag",
    "overlay.log": "Image overlay",
}
_BUILD_INFRA = re.compile(
    r"no space left on device|cannot connect to the docker daemon|"
    r"error reading server preface|forwarding Ping: no such job|"
    r"failed to dial gRPC|docker\.sock: connect: permission denied", re.I,
)


def error_origin(category):
    if category is None:
        return None
    if category in _UNRESOLVED:
        return "unresolved"
    if category.startswith(_USER_ERROR_PREFIXES):
        return "user"
    return "cosmosforge"


def _log(path, scope):
    try:
        path = path.resolve()
        if not path.is_relative_to(scope) or not S_ISREG(path.stat().st_mode):
            return ""
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK), "rb") as stream:
            info = os.fstat(stream.fileno())
            if not S_ISREG(info.st_mode):
                return ""
            if info.st_size <= _LOG_LIMIT:
                return stream.read(_LOG_LIMIT).decode("utf-8", "replace")
            # Long pytest traces may repeat the test list for the entire tail.
            head = stream.read(_LOG_LIMIT // 2)
            stream.seek(info.st_size - _LOG_LIMIT // 2)
            return (head + b"\n" + stream.read(_LOG_LIMIT // 2)).decode("utf-8", "replace")
    except (OSError, ValueError, RuntimeError):
        return ""


def _latest_result(root, row, scope, *, oracle=False):
    latest = None
    for path in trial_paths(root, row):
        if not path.is_relative_to(scope):
            continue
        result = read_json(path, scope)
        if oracle and ((result.get("config") or {}).get("agent") or {}).get("name") != "oracle":
            continue
        try:
            stamp = datetime.fromisoformat(result.get("finished_at")).timestamp()
        except (TypeError, ValueError, OverflowError, OSError):
            continue
        if latest is None or stamp > latest[0]:
            latest = stamp, path, result
    return latest[1:] if latest else (None, {})


def _landlock_category(root, row, *, preexec=True):
    # Staging copies expire. Only consult the upload recorded at submission.
    owner = row.get("owner")
    task = row.get("rollout_task_id") or row["task_id"]
    folder, _, name = task.partition("/")
    if not all(part and part not in (".", "..") and "/" not in part for part in (owner, folder, name)):
        return None
    run = root / row["run_id"]
    meta = read_json(run / "meta.json", root, max_bytes=4 * 1024 * 1024)
    provenance = meta.get("task_provenance")
    if meta.get("user") != owner or not isinstance(provenance, list):
        return None
    upload = next((item.get("upload") for item in provenance
                   if isinstance(item, dict) and item.get("task_id") == task), None)
    if not isinstance(upload, dict) or not upload.get("uploaded_at"):
        return None
    base = root.parent / "users" / owner / "folders" / folder / "tasks" / name
    tests = base / "task/tests"
    try:
        if base.resolve() != base or tests.resolve() != tests:
            return None
        current = read_json(base / "upload.json", base)
        if current.get("uploaded_at") != upload["uploaded_at"]:
            return None
        sources = [_log(p, tests) for p in islice(tests.iterdir(), 64) if p.suffix == ".py"]
    except (OSError, RuntimeError):
        return None
    if preexec and not any(re.search(r"\bpreexec_fn\s*=", text) for text in sources):
        return None
    abi = max(map(landlock_source_abi, sources), default=0)
    if abi and row.get("backend") == "k8s":
        return "ACK verifier / Landlock unavailable"
    if abi >= 3 and row.get("backend") == "docker":
        return "Docker verifier / Landlock ABI mismatch"
    return None


def _reward_category(root, row, scope, directory):
    log = _log(directory / "test-stdout.txt", scope)
    if (row.get("backend") == "k8s" and "Cannot initialize solver isolation" in log
            and "[Errno 38]" in log and re.search(r"syscall\(\w+,\s*None,\s*0,\s*1\)", log)):
        return _landlock_category(root, row, preexec=False) or "Verifier subprocess setup"
    if "Exception occurred in preexec_fn." in log:
        return _landlock_category(root, row) or "Verifier subprocess setup"
    if "/tests/test.sh: cannot execute: required file not found" in log:
        return "Verifier / entrypoint unavailable"
    if "Failed to resolve" in log and _offline_verifier(scope):
        return "Verifier / offline network access"
    if _DEPENDENCY.search(log):
        return "Verifier / missing Python dependency"
    if re.search(r"(?m)^reward\s*=\s*[+-]?\d+(?:\.\d+)?\s*$", log):
        return "Verifier / reward printed but file missing"
    if "CanteraError thrown by CVodesIntegrator::integrate" in log and "CVodes error encountered" in log:
        return "Verifier / Cantera integration failure"
    status = read_json(directory / "status.json", scope)
    failure = status.get("failure")
    if (status.get("outcome") == "evaluation_infrastructure_failure"
            and isinstance(failure, dict) and failure.get("code") == "protocol_error"
            and str(failure.get("message")).startswith("RunnerError: ReferenceWorld ")):
        return "Verifier / ReferenceWorld protocol error"
    detail = read_json(directory / "rewards_detail.json", scope)
    if type(detail.get("reward")) in (int, float):
        return "Verifier / nonstandard reward file"
    return "Reward missing"


def _build_category(path, scope):
    if not path.is_relative_to(scope) or ".." in path.parts:
        return "Build / setup"
    log = _log(path, scope)
    if path.name == "push.log":
        current = re.split(r"Starting registry push via[^\n]*\n|"
                           r"Refreshing registry credentials[^\n]*\n", log)[-1]
        if re.search(r"docker login 失败|Registry login (?:failed|configuration error)|"
                     r"Registry login attempt \d+/\d+: \w+\s*$", current, re.I):
            return "Registry login"
    if path.name in _PLATFORM_BUILD_LOGS:
        return _PLATFORM_BUILD_LOGS[path.name]
    if re.search(r"ReadTimeoutError|Cannot connect to proxy", log, re.I):
        return "Image dependency transport"
    if re.search(r"Non-parseable POM.*unexpected markup <!d", log, re.I):
        return "Image dependency response is HTML"
    if _BUILD_INFRA.search(log):
        return "Image infrastructure"
    if path.name.startswith("pull-"):
        if "Invalid destination name docker-archive:" in log:
            return "Image archive conversion"
        first = _log(path.with_name("pull-mirrors.log"), scope) if path.name == "pull-overseas.log" else ""
        if re.search(r"manifest unknown|name unknown|repository does not exist", log, re.I):
            return "Build / image not found"
        # Only attribute certificate failures to a task-specified registry when
        # both attempts identify the same endpoint. A mirror can fail separately.
        source = re.search(r"initializing source docker://([^/\s]+)/", log)
        if (source and "x509: certificate signed by unknown authority" in first
                and f"initializing source docker://{source[1]}/" in first and "Forbidden" in log):
            return "Build / registry access"
        return "Image source unavailable"
    if _UNQUOTED_PIP_VERSION.search(log) and re.search(r"\bcannot open \S+: No such file", log):
        return "Build / unquoted dependency version"
    if "dockerfile line greater than max allowed" in log or "dockerfile parse error" in log.lower():
        return "Build / Dockerfile syntax"
    if "No matching distribution found for" in log and "from versions: none" not in log:
        return "Build / dependency error"
    if re.search(r'process "/bin/sh -c .+did not complete successfully: exit code: \d+', log):
        if re.search(r"connection (?:timed out|refused|reset)|temporary failure in name resolution|"
                     r"TLS handshake timeout|from versions: none|read timed out|retrying \(", log, re.I):
            return "Build / setup"
        return "Build / Dockerfile command"
    return "Build / setup"


def _offline_verifier(scope):
    for relative in ("task/task/task.toml", "build/mirror-task/task.toml"):
        try:
            task = toml.loads(_log(scope / relative, scope))
            if task.get("verifier", {}).get("environment", {}).get("network_mode") == "no-network":
                return True
        except (ValueError, AttributeError, TypeError):
            continue
    return False


def queue_error_category(root, row):
    message = row["error"] or ""
    fallback = error_category(message)
    if "Registry publication failed (exit " in message:
        fallback = "Registry publication"
    if re.search(r"Kubernetes container[^\n]+terminated:\s*OOMKilled\b", message, re.I):
        return "Kubernetes container out of memory"
    if "docker.sock" in message and "permission denied" in message.lower():
        return "Docker socket permission denied"
    if "offline model relay requires static Docker network isolation" in message:
        return "Docker offline relay configuration"
    if match := _STATIC_REVIEW_TRANSPORT.search(message):
        stage = match[1].lower()
        detail = message[match.end():].split("; ", 1)[0]
        reason = "timeout" if re.search(r"timed out|timeout|deadline exceeded", detail, re.I) else "transport error"
        return f"ACK static review / {stage} {reason}"
    if _KUBERNETES_TRANSFER_TIMEOUT.search(message):
        if re.search(r"(?:^|; )(?:format|ngrams):[^;]*Kubernetes exec transfer timed out", message, re.I):
            return "ACK static review / exec transfer timeout"
        return "Kubernetes exec transfer timeout"
    if fallback == "Other execution error" and "execution did not produce a valid result" in message:
        return "Check result missing"
    if fallback == "Other execution error" and "NetworkConnectionError:" in message:
        return "Network"
    if not row["attempt_id"]:
        return fallback
    scope = task_root(root, row) / str(row["attempt_id"])
    if not scope.resolve().is_relative_to(root.resolve()):
        return fallback
    if fallback == "Verifier artifact download" and row.get("kind") == "rollout":
        _, result = _latest_result(root, row, scope)
        exc = result.get("exception_info")
        if (isinstance(exc, dict) and exc.get("exception_type") == "DownloadVerifierDirError"
                and "tarfile.ReadError: unexpected end of data" in str(exc.get("exception_traceback"))):
            return "Verifier artifact download / truncated tar"
    if (fallback in ("Build / setup", "Registry publication")
        and (match := _BUILD_PATH.search(message)) and Path(match[1]).is_relative_to(scope)):
        return _build_category(Path(match[1]), scope)
    if fallback == "Oracle execution":
        path, _ = _latest_result(root, row, scope, oracle=True)
        log = _log(path.parent / "agent/oracle.txt", scope) if path else ""
        if _DEPENDENCY.search(log):
            return "Oracle / missing Python dependency"
        if _MISSING_FILE.search(log):
            return "Oracle / missing file"
        if error_category(log) == "Network":
            return "Oracle / network"
    if fallback == "Reward missing" and (match := _REWARD_PATH.search(message)):
        return _reward_category(root, row, scope, Path(match[1]).parent)
    return fallback
