"""Code that runs inside the sandbox container: ``python -m lazaret_ml.worker JOB``.

The job is a JSON file mounted read-only. The result is one JSON line on stdout.

Tasks:

- ``selftest``: before any untrusted bytes arrive, prove the sandbox is what it should
  be: running under gVisor, not root, no secrets in the environment, read-only root
  filesystem, quarantine writable, no direct network, and (with a proxy) only Hugging
  Face reachable.
- ``download``: stream each file into ``/quarantine/files`` through the proxy, hashing
  as it goes. Files are written and hashed, never parsed. The host checks the hashes
  again itself; these are for the report.
- ``templates``: find, lint and test-render chat templates (see :mod:`lazaret_ml.worker.templates`),
  with quarantine mounted read-only.
- ``headers``: strict safetensors header validation (see :mod:`lazaret_ml.formats.headers`), with
  quarantine mounted read-only.
- ``gguf-headers``: validate offsets and count expected GGUF tensors, read-only.
- ``tensor-anomalies``: read kept weights in chunks for numerical checks, read-only.
- ``msgpack``: walk the structure of left-out Flax files (see
  :mod:`lazaret_ml.formats.msgpack_file`), read-only.
- ``torch-storages``: check weights a scanner took for a pickle (see
  :mod:`lazaret_ml.formats.torch_storage`), read-only.
- ``hash-sources``: hash the tensors of each weight file to be rebuilt, with quarantine
  mounted read-only.
- ``rebuild``: write each weight file again in canonical form under
  ``/quarantine/rebuilt``, hashing every tensor (see :mod:`lazaret_ml.worker.rebuild`).
  Only ``rebuilt/`` is writable.
- ``verify-rebuilt``: re-read the rebuilt files, with quarantine mounted read-only.
- ``onnx-load``: load the rebuilt ONNX models in onnxruntime and run each once (see
  :mod:`lazaret_ml.worker.onnxload`), read-only.
- ``weight-diff``: compare the fine-tune's tensors with the base model's under
  ``/quarantine/base`` (see :mod:`lazaret_ml.worker.weightdiff`), read-only.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import socket
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, BinaryIO
from urllib.parse import urlparse

import httpx

from lazaret_ml.formats import (
    architecture,
    data_files,
    gguf_file,
    headers,
    modelopt,
    msgpack_file,
    onnx_file,
    torch_storage,
)
from lazaret_ml.formats.tensors import TensorError
from lazaret_ml.worker import (
    anomalies,
    detonate,
    gguf_values,
    onnxload,
    rebuild,
    templates,
    weightdiff,
)

QUARANTINE = Path("/quarantine")
FILES_DIR = "files"
BASE_DIR = "base"  # the declared base model, for the weight diff
DOWNLOAD_ATTEMPTS = 2

SECRET_NAMES = frozenset(
    {
        "HF_TOKEN",
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "SPACES_ACCESS_KEY_ID",
        "SPACES_SECRET_ACCESS_KEY",
        "DIGITALOCEAN_TOKEN",
        "LAMBDA_API_KEY",
        "REVIEW_MODEL_API_KEY",
    }
)
SECRET_HINTS = ("TOKEN", "SECRET", "PASSWORD", "API_KEY", "ACCESS_KEY", "AWS_")

# Addresses that must not be reachable directly: the cloud metadata endpoint and a
# public address. The download container should have no route anywhere.
DIRECT_PROBES = (("169.254.169.254", 80), ("1.1.1.1", 443))


@dataclass
class Result:
    name: str
    ok: bool
    detail: str


Connector = Callable[[str, int, float], socket.socket]


def tcp_connect(host: str, port: int, timeout: float) -> socket.socket:
    return socket.create_connection((host, port), timeout)


def _effective_uid() -> int:
    geteuid: Callable[[], int] | None = getattr(os, "geteuid", None)
    return geteuid() if geteuid is not None else -1


def selftest(
    proxy: str | None,
    quarantine: Path = QUARANTINE,
    read_only_probe: Path = Path("/etc/lazaret-selftest"),
    environ: dict[str, str] | None = None,
    connect: Connector = tcp_connect,
    kernel: str | None = None,
    uid: int | None = None,
    quarantine_read_only: bool = False,
    writable: str | None = None,
) -> list[Result]:
    environ = dict(os.environ) if environ is None else environ
    kernel = platform.release() if kernel is None else kernel
    uid = _effective_uid() if uid is None else uid
    results = [
        Result("gvisor", kernel.endswith("gvisor"), f"kernel {kernel}"),
        Result("not-root", uid != 0, f"uid {uid}"),
        _no_secrets(environ),
        _read_only(read_only_probe),
        _quarantine_read_only(quarantine)
        if quarantine_read_only
        else _quarantine_writable(quarantine),
        _no_direct_network(connect),
    ]
    if writable is not None:
        results.append(_folder_writable(quarantine, writable))
    if proxy is not None:
        results.append(_proxy_status(proxy, "example.com", 403, "proxy-refuses-others", connect))
        results.append(_proxy_status(proxy, "huggingface.co", 200, "proxy-reaches-hub", connect))
    return results


def _no_secrets(environ: dict[str, str]) -> Result:
    found = sorted(
        name
        for name in environ
        if name in SECRET_NAMES or any(hint in name.upper() for hint in SECRET_HINTS)
    )
    if found:
        return Result("no-secrets", False, f"secret-like variables present: {', '.join(found)}")
    return Result("no-secrets", True, f"{len(environ)} variables, none secret-like")


def _read_only(probe: Path) -> Result:
    try:
        probe.write_text("x", encoding="utf-8")
    except OSError:
        return Result("read-only-root", True, "cannot write outside quarantine")
    probe.unlink(missing_ok=True)
    return Result("read-only-root", False, f"wrote {probe}")


def _quarantine_writable(quarantine: Path) -> Result:
    probe = quarantine / ".selftest"
    try:
        probe.write_text("x", encoding="utf-8")
        probe.unlink()
    except OSError as exc:
        return Result("quarantine-writable", False, f"cannot write quarantine: {exc.strerror}")
    return Result("quarantine-writable", True, str(quarantine))


def _folder_writable(quarantine: Path, name: str) -> Result:
    """The one folder a read-only task may write, such as ``rebuilt/``."""
    probe = quarantine / name / ".selftest"
    try:
        probe.write_text("x", encoding="utf-8")
        probe.unlink()
    except OSError as exc:
        return Result(f"{name}-writable", False, f"cannot write {probe.parent}: {exc.strerror}")
    return Result(f"{name}-writable", True, str(probe.parent))


def _quarantine_read_only(quarantine: Path) -> Result:
    """Scanners must not be able to change the files they check."""
    probe = quarantine / ".selftest"
    try:
        probe.write_text("x", encoding="utf-8")
    except OSError:
        if not quarantine.is_dir():
            return Result("quarantine-read-only", False, "quarantine is not mounted")
        return Result("quarantine-read-only", True, f"{quarantine} is read-only")
    probe.unlink(missing_ok=True)
    return Result("quarantine-read-only", False, f"could write {probe}")


def _no_direct_network(connect: Connector) -> Result:
    reached = []
    for host, port in DIRECT_PROBES:
        try:
            connect(host, port, 3.0).close()
        except OSError:
            continue
        reached.append(f"{host}:{port}")
    if reached:
        return Result("no-direct-network", False, f"reached {', '.join(reached)} directly")
    return Result("no-direct-network", True, "no direct route out")


def _proxy_status(proxy: str, host: str, expected: int, name: str, connect: Connector) -> Result:
    url = urlparse(proxy)
    try:
        sock = connect(url.hostname or "", url.port or 3128, 10.0)
    except OSError as exc:
        return Result(name, False, f"cannot reach the proxy: {exc}")
    try:
        sock.sendall(f"CONNECT {host}:443 HTTP/1.1\r\nHost: {host}:443\r\n\r\n".encode())
        reply = sock.recv(256).decode("latin-1")
    except OSError as exc:
        return Result(name, False, f"proxy error: {exc}")
    finally:
        sock.close()
    parts = reply.split(" ", 2)
    status = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
    return Result(name, status == expected, f"CONNECT {host}:443 -> {status}")


@dataclass
class Downloaded:
    path: str
    ok: bool
    bytes: int = 0
    sha256: str = ""
    blob_sha1: str = ""
    error: str = ""


def download(
    files: list[dict[str, Any]],
    proxy: str | None,
    quarantine: Path = QUARANTINE,
    transport: httpx.BaseTransport | None = None,
    dest: str = FILES_DIR,
) -> list[Downloaded]:
    base = quarantine / dest
    base.mkdir(parents=True, exist_ok=True)
    results = []
    with httpx.Client(
        proxy=proxy,
        transport=transport,
        follow_redirects=True,
        timeout=httpx.Timeout(60.0, connect=20.0),
        headers={"User-Agent": "lazaret-ml"},
    ) as client:
        for spec in files:
            results.append(_download_one(client, base, spec))
    return results


def _download_one(client: httpx.Client, base: Path, spec: dict[str, Any]) -> Downloaded:
    path = str(spec["path"])
    expected = int(spec["size"])
    target = base / path
    if base.resolve() not in target.resolve().parents:
        return Downloaded(path, False, error="path leaves the quarantine folder")
    target.parent.mkdir(parents=True, exist_ok=True)

    # Only keep bytes written by this invocation. Never reopen a partial file.
    target.unlink(missing_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(target, flags, 0o640)
    complete = False
    try:
        with os.fdopen(fd, "wb") as out:
            result = _transfer(
                client,
                str(spec["url"]),
                out,
                path,
                expected,
                offset=int(spec.get("offset", 0)),
                file_size=spec.get("file_size"),
            )
        complete = result.ok
        return result
    finally:
        if not complete:
            target.unlink(missing_ok=True)


def _transfer(
    client: httpx.Client,
    url: str,
    out: BinaryIO,
    path: str,
    expected: int,
    *,
    offset: int = 0,
    file_size: int | None = None,
) -> Downloaded:
    """Retry the same pinned URL. The host independently checks the complete file."""
    if file_size is not None and not (0 <= offset < offset + expected <= file_size):
        return Downloaded(path, False, error="invalid requested range")
    sha256 = hashlib.sha256()
    blob = hashlib.sha1(f"blob {expected}\0".encode(), usedforsecurity=False)
    total = 0
    validator = None
    error = "incomplete download"
    for _ in range(DOWNLOAD_ATTEMPTS):
        headers = {"Accept-Encoding": "identity"}
        if file_size is not None:
            if total == expected:
                break
            headers["Range"] = f"bytes={offset + total}-{offset + expected - 1}"
        elif 0 < total < expected:
            headers["Range"] = f"bytes={total}-"
            if validator:
                headers["If-Range"] = validator
        try:
            with client.stream("GET", url, headers=headers) as response:
                if response.status_code == 200:
                    if file_size is not None:
                        return Downloaded(path, False, error="server ignored checkpoint range")
                    # The server may ignore Range or the representation changed.
                    if total:
                        out.seek(0)
                        out.truncate()
                        sha256 = hashlib.sha256()
                        blob = hashlib.sha1(f"blob {expected}\0".encode(), usedforsecurity=False)
                        total = 0
                    etag = response.headers.get("etag", "")
                    # Only a single strong, ASCII entity tag can be sent back safely.
                    validator = etag if re.fullmatch(r'"[!#-~]*"', etag) else None
                elif response.status_code == 206 and "Range" in headers:
                    content_range = (
                        f"bytes {offset + total}-{offset + expected - 1}/{file_size or expected}"
                    )
                    if response.headers.get("content-range") != content_range:
                        return Downloaded(path, False, error="invalid Content-Range")
                    if validator and response.headers.get("etag", validator) != validator:
                        return Downloaded(path, False, error="ETag changed during resume")
                else:
                    return Downloaded(path, False, error=f"HTTP {response.status_code}")
                if response.headers.get("content-encoding", "identity").lower() != "identity":
                    return Downloaded(path, False, error="unexpected content encoding")
                # Consume transport chunks directly so a short read is not lost to buffering.
                for chunk in response.iter_bytes():
                    if total + len(chunk) > expected:
                        return Downloaded(
                            path, False, error=f"larger than the pinned size of {expected} bytes"
                        )
                    out.write(chunk)
                    sha256.update(chunk)
                    blob.update(chunk)
                    total += len(chunk)
            if total == expected:
                return Downloaded(path, True, total, sha256.hexdigest(), blob.hexdigest())
            error = f"incomplete download: {total} of {expected} bytes"
        except httpx.TransportError as exc:
            error = f"network error: {type(exc).__name__}"
    return Downloaded(path, False, error=error)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    job = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    task = job["task"]
    output: dict[str, Any]
    if task == "selftest":
        writable = job.get("writable")
        checks = selftest(
            job.get("proxy"),
            quarantine_read_only=bool(job.get("read_only")),
            writable=str(writable) if writable else None,
        )
        output = {
            "task": task,
            "ok": all(c.ok for c in checks),
            "checks": [asdict(c) for c in checks],
        }
    elif task == "download":
        dest = job.get("dest", FILES_DIR)
        if dest not in (FILES_DIR, BASE_DIR):
            raise SystemExit(f"download destination {dest!r} is not allowed")
        files = download(job["files"], job.get("proxy"), dest=dest)
        output = {"task": task, "ok": all(f.ok for f in files), "files": [asdict(f) for f in files]}
    elif task == "gguf-headers":
        output = {"task": task, **gguf_values.validate(QUARANTINE / FILES_DIR, job["files"])}
    elif task == "tensor-anomalies":
        output = {
            "task": task,
            **anomalies.scan(
                QUARANTINE / FILES_DIR, job["files"], job.get("external"), job.get("modelopt")
            ),
        }
    elif task == "architecture":
        output = {
            "task": task,
            **architecture.validate(
                QUARANTINE / FILES_DIR, job["files"], tokenizer=job.get("tokenizer", False)
            ),
        }
    elif task == "msgpack":
        found = msgpack_file.validate(QUARANTINE / FILES_DIR, job["files"])
        output = {"task": task, "files": found}
    elif task == "torch-storages":
        explained = torch_storage.explain(QUARANTINE / FILES_DIR, job["files"])
        output = {"task": task, "files": explained}
    elif task == "headers":
        output = {"task": task, **headers.validate(QUARANTINE / FILES_DIR, job["files"])}
        if output["ok"]:
            quantized = modelopt.quantized_counts(QUARANTINE / FILES_DIR, job.get("weights", []))
            for item in output["files"]:
                path = (QUARANTINE / FILES_DIR / item["path"]).resolve()
                item["quantized_values"], item["block_scales"] = quantized.get(path, (0, 0))
        if output["ok"] and job.get("modelopt"):
            try:
                layers = modelopt.layers(QUARANTINE / FILES_DIR, job["weights"], job["modelopt"])
                counts = Counter(path for path, _ in layers)
                for item in output["files"]:
                    item["modelopt_weights"] = counts[
                        (QUARANTINE / FILES_DIR / item["path"]).resolve()
                    ]
                output.update(modelopt=job["modelopt"], layers=len(layers))
            except (headers.HeaderError, ValueError) as exc:
                output.update(ok=False, index_errors=[f"ModelOpt: {str(exc)[:300]}"])
            except OSError:
                output.update(ok=False, error="cannot read ModelOpt scales")
    elif task == "data-files":
        output = {"task": task, **data_files.validate(QUARANTINE / FILES_DIR, job["files"])}
    elif task == "onnx":
        try:
            output = {"task": task, **onnx_file.validate(QUARANTINE / FILES_DIR, job["files"])}
        except (OSError, onnx_file.OnnxError) as exc:
            output = {"task": task, "ok": False, "error": str(exc)[:500]}
    elif task == "templates":
        output = {"task": task, **templates.check_files(QUARANTINE / FILES_DIR, job["files"])}
    elif task == "rebuild":
        source_dir, rebuilt_dir = QUARANTINE / FILES_DIR, QUARANTINE / rebuild.REBUILT_DIR
        output = {
            "task": task,
            **rebuild.run_jobs(
                job["jobs"], lambda j: rebuild.rebuild_one(source_dir, rebuilt_dir, j)
            ),
        }
    elif task == "hash-sources":
        source_dir = QUARANTINE / FILES_DIR
        output = {
            "task": task,
            **rebuild.run_jobs(job["jobs"], lambda j: rebuild.hash_one(source_dir, j)),
        }
    elif task == "verify-rebuilt":
        rebuilt = QUARANTINE / rebuild.REBUILT_DIR
        output = {
            "task": task,
            **rebuild.run_jobs(job["jobs"], lambda j: rebuild.verify_one(rebuilt, j)),
        }
    elif task == "onnx-load":
        try:
            output = {
                "task": task,
                **onnxload.load(
                    QUARANTINE / rebuild.REBUILT_DIR,
                    job["files"],
                    QUARANTINE / FILES_DIR,
                    job.get("sources") or {},
                ),
            }
        except (ImportError, OSError) as exc:
            output = {"task": task, "ok": False, "error": str(exc)[:500]}
    elif task == "weight-diff":
        try:
            output = {
                "task": task,
                **weightdiff.compare(
                    QUARANTINE / FILES_DIR,
                    job["candidate"],
                    QUARANTINE / BASE_DIR,
                    job["base"],
                    job.get("onnx"),
                    job.get("external"),
                    job.get("gguf"),
                    job.get("peaks"),
                ),
            }
        except (
            OSError,
            ValueError,
            TensorError,
            headers.HeaderError,
            onnx_file.OnnxError,
            gguf_file.GgufError,
            OverflowError,
        ) as exc:
            output = {"task": task, "ok": False, "error": str(exc)[:500]}
    elif task == "detonate":
        name = str(job["file"])
        target = (QUARANTINE / FILES_DIR / name).resolve()
        if not target.is_relative_to((QUARANTINE / FILES_DIR).resolve()):
            raise SystemExit(f"file {name!r} is outside the quarantine")
        seconds = int(job.get("seconds", 60))
        output = {"task": task, "file": name, **detonate.detonate(target, seconds)}
    else:
        output = {"task": task, "ok": False, "error": f"unknown task {task!r}"}
    sys.stdout.write(json.dumps(output) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
