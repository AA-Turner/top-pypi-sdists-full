"""Shared test doubles. No network."""

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from lazaret_ml.config import Config
from lazaret_ml.formats import msgpack_file, onnx_file, torch_storage
from lazaret_ml.hub.client import Account, HubError, ModelInfo, RepoFile
from lazaret_ml.review import ReviewFinding, ReviewVerdict
from lazaret_ml.sandbox.docker import ProgramOutput, SandboxSetupError, TaskOutput
from lazaret_ml.sandbox.monitor import Event, MonitorReport
from lazaret_ml.steps.scanners import ModelScan
from lazaret_ml.worker import anomalies, onnxload
from lazaret_ml.worker.rebuild import hash_one, rebuild_one, run_jobs, verify_one
from lazaret_ml.worker.templates import check_files
from lazaret_ml.worker.weightdiff import compare

NOW = datetime(2026, 12, 12, tzinfo=UTC)
COMMIT = "607a30d783dfa663caf39e06633721c8d4cfcd7e"


def git_blob(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data, usedforsecurity=False).hexdigest()


def content(path: str) -> bytes:
    """What the fake Hub serves for a file."""
    if path.endswith(".json"):
        return json.dumps({"lazaret_test_file": path}).encode()
    return f"content of {path}".encode()


def sha256_of(path: str) -> str:
    return hashlib.sha256(content(path)).hexdigest()


def file(path: str) -> RepoFile:
    """A Hub listing entry whose hashes match :func:`content`. Weights are LFS files."""
    data = content(path)
    lfs = path.endswith((".safetensors", ".gguf", ".bin", ".onnx", ".h5"))
    return RepoFile(
        path=path,
        size=len(data),
        blob_id=git_blob(b"lfs pointer") if lfs else git_blob(data),
        sha256=sha256_of(path) if lfs else None,
    )


INFO = ModelInfo(
    repo_id="org/model",
    commit=COMMIT,
    author="org",
    created_at=NOW - timedelta(days=400),
    last_modified=NOW - timedelta(days=100),
    gated=False,
    disabled=False,
    private=False,
    license="mit",
    license_name=None,
    files=(
        file(".gitattributes"),
        file("README.md"),
        file("config.json"),
        file("tokenizer.json"),
        file("model.safetensors"),
    ),
    config={"model_type": "llama"},
)
ACCOUNT = Account(name="org", kind="user", created_at=NOW - timedelta(days=1000), num_models=12)

CONFIG = Config.model_validate(
    {
        "storage": {
            "trusted_bucket": "s3://b/models/",
            "quarantine_bucket": "s3://b/quarantine/",
            "region": "us-west-2",
        },
        "policy": {
            "allowed_formats": ["safetensors", "gguf", "pytorch-pickle"],
            "allowed_licenses": ["mit", "apache-2.0", "llama3"],
        },
    }
)


@dataclass
class FakeHub:
    info: ModelInfo | HubError = INFO
    account_: Account | HubError | None = ACCOUNT
    oldest: datetime | HubError | None = NOW - timedelta(days=900)
    calls: list[Any] = field(default_factory=list)
    # For gated models: path -> signed link (None: no link), and host-fetched bytes.
    signed: dict[str, str | None] = field(default_factory=dict)
    small: dict[str, bytes] = field(default_factory=dict)
    link_error: HubError | None = None
    # Other repos, such as a base model, by repo id.
    others: dict[str, ModelInfo | HubError] = field(default_factory=dict)
    # Paths fetch_small cannot read. Any other path not in ``small`` serves content(path).
    missing: set[str] = field(default_factory=set)

    def model_info(self, repo_id: str, revision: str) -> ModelInfo:
        self.calls.append(("model_info", repo_id, revision))
        if repo_id in self.others:
            other = self.others[repo_id]
            if isinstance(other, HubError):
                raise other
            return other
        if isinstance(self.info, HubError):
            raise self.info
        return self.info

    def account(self, name: str) -> Account | None:
        self.calls.append(("account", name))
        if isinstance(self.account_, HubError):
            raise self.account_
        return self.account_

    def oldest_model_created(self, author: str) -> datetime | None:
        self.calls.append(("oldest", author))
        if isinstance(self.oldest, HubError):
            raise self.oldest
        return self.oldest

    def signed_url(self, repo_id: str, commit: str, path: str) -> str | None:
        self.calls.append(("signed_url", path))
        if self.link_error is not None:
            raise self.link_error
        return self.signed.get(path, f"https://us.aws.cdn.hf.co/x/{path}?sig=1")

    def fetch_small(
        self,
        repo_id: str,
        commit: str,
        path: str,
        max_bytes: int,
        lfs_sha256: str | None = None,
    ) -> bytes:
        self.calls.append(("fetch_small", path))
        if path in self.missing:
            raise HubError("not_found", f"{path} not found")
        return self.small.get(path, content(path))

    def fetch_head(
        self, repo_id: str, commit: str, path: str, size: int, lfs_sha256: str | None = None
    ) -> bytes:
        self.calls.append(("fetch_head", path))
        if path in self.missing:
            raise HubError("not_found", f"{path} not found")
        return self.small.get(path, content(path))[:size]


SELFTEST_OK = {
    "task": "selftest",
    "ok": True,
    "checks": [
        {"name": "gvisor", "ok": True, "detail": "kernel 4.19.0-gvisor"},
        {"name": "not-root", "ok": True, "detail": "uid 1000"},
    ],
}
HUB_LOG = [{"host": "huggingface.co", "port": 443, "allowed": True, "reason": "allowed"}]
SELFTEST_CID = "1" * 64
DOWNLOAD_CID = "2" * 64
PROXY = "172.18.0.2:3128"


def selftest_events() -> list[Event]:
    return [
        Event(
            "start", SELFTEST_CID, "python", {"args": ["python", "-I", "-m", "lazaret_ml.worker"]}
        ),
        Event("socket", SELFTEST_CID, "python", {"family": "inet"}),
        Event("connect", SELFTEST_CID, "python", {"address": "169.254.169.254:80"}),
        Event("open", SELFTEST_CID, "python", {"path": "/etc/lazaret-selftest", "flags": 0o101}),
    ]


def download_events() -> list[Event]:
    return [
        Event(
            "start", DOWNLOAD_CID, "python", {"args": ["python", "-I", "-m", "lazaret_ml.worker"]}
        ),
        Event("thread", DOWNLOAD_CID, "python", {"flags": 0x10000}),
        Event("socket", DOWNLOAD_CID, "python", {"family": "inet"}),
        Event("connect", DOWNLOAD_CID, "python", {"address": PROXY}),
        Event("open", DOWNLOAD_CID, "python", {"path": "/quarantine/files/x", "flags": 0o1101}),
        Event("open", DOWNLOAD_CID, "python", {"path": "/usr/lib/ssl/cert.pem", "flags": 0}),
    ]


FICKLING_COMMAND = ["python", "-I", "-m", "lazaret_ml.worker.ficklingscan"]


def program_name(command: list[str]) -> str:
    """The scanner a command runs: fickling runs as a worker module."""
    return "fickling" if command[:4] == FICKLING_COMMAND else command[0]


def clean_output(command: list[str], quarantine: Path) -> ProgramOutput:
    """What each scanner prints when it finds nothing, for the files in quarantine."""
    root = quarantine / "files"
    paths = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())
    if program_name(command) == "fickling":
        files = [{"path": p, "pickles": 1, "findings": []} for p in command[5:]]
        return ProgramOutput(0, json.dumps({"fickling": "0.1.13", "files": files}), "")
    if command[0] == "modelscan":
        scanned = [p for p in paths if p.endswith(ModelScan.suffixes)]
        summary = {"modelscan_version": "0.8.8", "scanned": {"scanned_files": scanned}}
        body = {"summary": summary, "issues": [], "errors": []}
        return ProgramOutput(0 if scanned else 3, "No settings file.\n" + json.dumps(body), "")
    if command[0] == "modelaudit":
        assets = [{"path": f"/quarantine/files/{p}", "type": "x"} for p in paths]
        return ProgramOutput(
            0, json.dumps({"assets": assets, "issues": [], "has_errors": False}), ""
        )
    if command[0] == "gguf-radar":
        targets = [a for a in command if a.startswith("/quarantine/")]
        results = [{"files": [{"target": a, "verdict": "CLEAN"}]} for a in targets]
        return ProgramOutput(0, json.dumps({"version": "0.2.0", "results": results}), "")
    return ProgramOutput(127, "", f"{command[0]}: not found")


@dataclass
class FakeSandbox:
    """Writes ``contents`` into quarantine as if the worker had downloaded them."""

    contents: dict[str, bytes] = field(default_factory=dict)
    # What a download into quarantine base/ (the weight diff's base model) fetches.
    base_contents: dict[str, bytes] = field(default_factory=dict)
    weight_diff_result: dict[str, Any] | None = None
    setup_error: str | None = None
    selftest: dict[str, Any] = field(default_factory=lambda: SELFTEST_OK)
    proxy_log: list[dict[str, Any]] = field(default_factory=lambda: list(HUB_LOG))
    extra_files: dict[str, bytes] = field(default_factory=dict)
    jobs: list[dict[str, Any]] = field(default_factory=list)
    selftest_report: MonitorReport = field(
        default_factory=lambda: MonitorReport(events=selftest_events(), connections=1)
    )
    download_report: MonitorReport = field(
        default_factory=lambda: MonitorReport(events=download_events(), connections=1)
    )

    def describe(self) -> str:
        if self.setup_error:
            raise SandboxSetupError(self.setup_error)
        return "fake sandbox"

    # Scanner runs: the command's first word -> what it "printed", and the commands seen.
    programs: dict[str, ProgramOutput] = field(default_factory=dict)
    commands: list[list[str]] = field(default_factory=list)
    envs: list[dict[str, str]] = field(default_factory=list)
    read_only_jobs: list[str] = field(default_factory=list)
    # task -> the one writable folder it was given
    writable_jobs: dict[str, str] = field(default_factory=dict)
    hash_result: dict[str, Any] | None = None
    headers_result: dict[str, Any] | None = None
    anomalies_result: dict[str, Any] | None = None
    architecture_result: dict[str, Any] | None = None
    onnx_result: dict[str, Any] | None = None
    data_files_result: dict[str, Any] | None = None
    onnx_load_result: dict[str, Any] | None = None
    templates_result: dict[str, Any] | None = None
    rebuild_result: dict[str, Any] | None = None
    verify_result: dict[str, Any] | None = None
    # Runs on the quarantine folder after the rebuild task, to simulate tampering.
    after_rebuild: Callable[[Path], None] | None = None

    def run_program(
        self,
        command: list[str],
        quarantine: Path,
        env: dict[str, str] | None = None,
        tmpfs_mb: int = 1024,
    ) -> ProgramOutput:
        if self.setup_error:
            raise SandboxSetupError(self.setup_error)
        self.commands.append(command)
        cid = f"{len(self.commands):064d}"
        self.envs.append(env or {})
        output = self.programs.get(program_name(command)) or clean_output(command, quarantine)
        events = [Event("start", cid, command[0], {"args": command})]
        if output.monitor is not None:
            events += [Event(e.kind, cid, e.process, e.detail) for e in output.monitor.events]
        dropped = output.monitor.dropped if output.monitor else 0
        return ProgramOutput(
            output.exit_code,
            output.stdout,
            output.stderr,
            output.error,
            MonitorReport(events=events, dropped=dropped, connections=1),
            cid,
        )

    def run_task(
        self,
        job: dict[str, Any],
        quarantine: Path,
        egress: bool,
        read_only: bool = False,
        writable: str | None = None,
    ) -> TaskOutput:
        self.jobs.append(job)
        if read_only:
            self.read_only_jobs.append(job["task"])
        if writable is not None:
            self.writable_jobs[job["task"]] = writable
        if job["task"] == "templates":
            result = self.templates_result or {
                "task": "templates",
                **check_files(quarantine / "files", job["files"]),
            }
            events = [Event("start", "t" * 64, "python")]
            return TaskOutput(result, monitor=MonitorReport(events=events), container_id="t" * 64)
        if job["task"] in {"hash-sources", "rebuild", "verify-rebuilt"}:
            files, out = quarantine / "files", quarantine / "rebuilt"
            if job["task"] == "hash-sources":
                result = self.hash_result or run_jobs(job["jobs"], lambda j: hash_one(files, j))
            elif job["task"] == "rebuild":
                result = self.rebuild_result or run_jobs(
                    job["jobs"], lambda j: rebuild_one(files, out, j)
                )
                if self.after_rebuild is not None:
                    self.after_rebuild(quarantine)
            else:
                result = self.verify_result or run_jobs(job["jobs"], lambda j: verify_one(out, j))
            cid = {"hash-sources": "s", "rebuild": "r"}.get(job["task"], "v") * 64
            events = [Event("start", cid, "python")]
            return TaskOutput(
                {"task": job["task"], **result},
                monitor=MonitorReport(events=events),
                container_id=cid,
            )
        if job["task"] == "gguf-headers":
            result = {
                "task": "gguf-headers",
                "ok": True,
                "coverage": {p: [1, 0] for p in job["files"]},
            }
            events = [Event("start", "g" * 64, "python")]
            return TaskOutput(result, monitor=MonitorReport(events=events), container_id="g" * 64)
        if job["task"] == "tensor-anomalies":
            result = (
                self.anomalies_result
                if self.anomalies_result is not None
                else {
                    "task": "tensor-anomalies",
                    "ok": True,
                    "coverage": {p: [1, 0] for p in job["files"]},
                    "problems": [],
                    "warnings": [],
                }
            )
            if self.anomalies_result is None and (
                job.get("modelopt") or any(p.endswith(".onnx") for p in job["files"])
            ):
                result = {
                    "task": "tensor-anomalies",
                    **anomalies.scan(
                        quarantine / "files", job["files"], job.get("external"), job.get("modelopt")
                    ),
                }
            events = [Event("start", "e" * 64, "python")]
            return TaskOutput(result, monitor=MonitorReport(events=events), container_id="e" * 64)
        if job["task"] == "msgpack":
            found = msgpack_file.validate(quarantine / "files", job["files"])
            events = [Event("start", "d" * 64, "python")]
            return TaskOutput(
                {"task": "msgpack", "files": found},
                monitor=MonitorReport(events=events),
                container_id="d" * 64,
            )
        if job["task"] == "torch-storages":
            explained = torch_storage.explain(quarantine / "files", job["files"])
            events = [Event("start", "9" * 64, "python")]
            return TaskOutput(
                {"task": "torch-storages", "files": explained},
                monitor=MonitorReport(events=events),
                container_id="9" * 64,
            )
        if job["task"] == "architecture":
            result = (
                self.architecture_result
                if self.architecture_result is not None
                else {
                    "task": "architecture",
                    "status": "unsupported",
                    "detail": "no supported model_type",
                }
            )
            events = [Event("start", "a" * 64, "python")]
            return TaskOutput(result, monitor=MonitorReport(events=events), container_id="a" * 64)
        if job["task"] == "headers":
            result = self.headers_result or {
                "task": "headers",
                "ok": True,
                "files": [
                    {
                        "path": p,
                        "ok": True,
                        "tensors": 1,
                        "nonempty_floats": 1,
                        "quantized_values": 0,
                        "block_scales": 0,
                        "errors": [],
                        "metadata": {"count": 0, "entries": []},
                    }
                    for p in job["files"]
                    if p.endswith(".safetensors")
                ],
                "index_errors": [],
            }
            events = [Event("start", "h" * 64, "python")]
            return TaskOutput(result, monitor=MonitorReport(events=events), container_id="h" * 64)
        if job["task"] == "data-files":
            result = self.data_files_result or {
                "task": "data-files",
                "ok": True,
                "files": [
                    {"path": p, "ok": True, "format": "", "errors": [], "warnings": []}
                    for p in job["files"]
                ],
            }
            events = [Event("start", "d" * 64, "python")]
            return TaskOutput(result, monitor=MonitorReport(events=events), container_id="d" * 64)
        if job["task"] == "onnx-load":
            result = self.onnx_load_result or {
                "task": "onnx-load",
                **onnxload.load(
                    quarantine / "rebuilt",
                    job["files"],
                    quarantine / "files",
                    job.get("sources") or {},
                ),
            }
            events = [Event("start", "l" * 64, "python")]
            return TaskOutput(result, monitor=MonitorReport(events=events), container_id="l" * 64)
        if job["task"] == "onnx":
            result = self.onnx_result or {
                "task": "onnx",
                **onnx_file.validate(quarantine / "files", job["files"]),
            }
            events = [Event("start", "o" * 64, "python")]
            return TaskOutput(result, monitor=MonitorReport(events=events), container_id="o" * 64)
        if job["task"] == "weight-diff":
            result = self.weight_diff_result or {
                "task": "weight-diff",
                **compare(
                    quarantine / "files",
                    job["candidate"],
                    quarantine / "base",
                    job["base"],
                    job.get("onnx"),
                    job.get("external"),
                    job.get("gguf"),
                    job.get("peaks"),
                ),
            }
            events = [Event("start", "w" * 64, "python")]
            return TaskOutput(result, monitor=MonitorReport(events=events), container_id="w" * 64)
        if job["task"] == "selftest":
            return TaskOutput(
                self.selftest, monitor=self.selftest_report, container_id=SELFTEST_CID
            )
        results = []
        dest = job.get("dest", "files")
        contents = self.base_contents if dest == "base" else self.contents
        for spec in job["files"]:
            path = quarantine / dest / spec["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            if spec["path"] in contents:
                path.write_bytes(contents[spec["path"]])
                results.append({"path": spec["path"], "ok": True})
            else:
                results.append({"path": spec["path"], "ok": False, "error": "HTTP 404"})
        for rel, data in self.extra_files.items():
            (quarantine / rel).parent.mkdir(parents=True, exist_ok=True)
            (quarantine / rel).write_bytes(data)
        ok = all(r["ok"] for r in results)
        return TaskOutput(
            {"task": "download", "ok": ok, "files": results},
            None,
            self.proxy_log,
            monitor=self.download_report,
            container_id=DOWNLOAD_CID,
            proxy_address=PROXY,
        )


class FakeReviewer:
    """A code reviewer that returns a fixed verdict and keeps what it was sent."""

    name = "fake/reviewer"

    def __init__(self, verdict: str = "benign", findings: list[ReviewFinding] | None = None):
        self.verdict = verdict
        self.findings = findings or []
        self.seen: list[tuple[str, str, dict[str, str]]] = []

    def review(self, repo_id: str, commit: str, files: dict[str, str]) -> ReviewVerdict:
        self.seen.append((repo_id, commit, dict(files)))
        return ReviewVerdict.model_validate(
            {"verdict": self.verdict, "summary": "looked at it.", "findings": self.findings}
        )


BASE_PIN = "b" * 40


def trust_bases(run: Any, commit: str = BASE_PIN, trusted: bool = True) -> None:
    """Pin every base the run's model card names, as resolve does, trusted by policy."""
    from lazaret_ml.runs import BaseRef

    run.source.bases = [
        BaseRef(
            named=name,
            repo_id=name,
            commit=commit,
            trusted=trusted,
            reason="trusted in the test" if trusted else "not trusted in the test",
        )
        for name in run.source.base_models
    ]
