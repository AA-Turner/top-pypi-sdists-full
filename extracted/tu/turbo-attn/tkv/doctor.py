# SPDX-License-Identifier: Apache-2.0
"Diagnose whether this machine is ready to serve with tkv."

from __future__ import annotations

import dataclasses
import importlib.metadata
import importlib.util
import json
import os
import pathlib
import platform
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Iterable, Mapping, Sequence

import torch

from tkv import __commit_id__, __version__
from tkv.config import cache_dir, diagnose_unknown_tkv_envs, format_unknown_tkv_envs, tkv_flags
from tkv.errors import TkvConfigError
from tkv.kernels.cuda.prefill.arch_support import (
    SUPPORTED_PREFILL_MAJORS,
    prefill_arch_supported,
)

__all__ = ["Check", "Gpu", "diagnose", "exit_code", "render", "render_json"]

OK = "ok"
INFO = "info"
WARN = "warn"
FAIL = "fail"
STATUSES = (OK, INFO, WARN, FAIL)

#: The CuTeDSL kernel dependencies: (check name, import name, distribution names).
CUTE_PACKAGES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("cutlass-dsl", "cutlass", ("nvidia-cutlass-dsl",)),
    ("quack", "quack", ("quack-kernels",)),
    ("tvm-ffi", "tvm_ffi", ("apache-tvm-ffi",)),
)
CUTE_DISTRIBUTIONS = frozenset(dist for _, _, dists in CUTE_PACKAGES for dist in dists)
ENGINES: tuple[tuple[str, str], ...] = (("vllm", "vllm"), ("sglang", "sglang"))
DISTRIBUTION = "turbo-attn"
NVIDIA_DRIVER_FILE = pathlib.Path("/proc/driver/nvidia/version")
_CUTE_INSTALL = "pip install --upgrade turbo-attn"


@dataclasses.dataclass(frozen=True)
class Check:
    "A diagnosed fact with a status, detail, and optional fix."

    name: str
    status: str
    detail: str
    fix: str | None = None

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise ValueError(f"Check.status must be one of {STATUSES}, got {self.status!r}")


@dataclasses.dataclass(frozen=True)
class Gpu:
    """A CUDA device visible to this process."""

    index: int
    name: str
    capability: tuple[int, int]


# ── probes: each reads the machine and nothing else ─────────────────────────


def probe_gpus() -> list[Gpu]:
    """The CUDA devices torch can see (honours ``CUDA_VISIBLE_DEVICES``)."""
    if not torch.cuda.is_available():
        return []
    gpus = []
    for i in range(torch.cuda.device_count()):
        major, minor = torch.cuda.get_device_capability(i)
        gpus.append(Gpu(i, torch.cuda.get_device_name(i), (major, minor)))
    return gpus


def probe_driver_version(driver_file: pathlib.Path = NVIDIA_DRIVER_FILE) -> str | None:
    """The NVIDIA kernel-driver version, or None when no driver is loaded."""
    try:
        text = driver_file.read_text()
    except OSError:
        return None
    match = re.search(r"\b(\d{3,}\.\d+(?:\.\d+)?)\b", text)
    return match.group(1) if match else None


def probe_nvcc(environ: Mapping[str, str] | None = None) -> tuple[str | None, str | None]:
    """``(path, release)`` of the CUDA compiler; ``(None, None)`` when absent."""
    env = os.environ if environ is None else environ
    path = shutil.which("nvcc")
    if path is None:
        home = env.get("CUDA_HOME") or env.get("CUDA_PATH")
        candidate = pathlib.Path(home) / "bin" / "nvcc" if home else None
        if candidate is not None and candidate.is_file():
            path = str(candidate)
    if path is None:
        return None, None
    try:
        out = subprocess.run(
            [path, "--version"], capture_output=True, text=True, timeout=15, check=False
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return path, None
    match = re.search(r"release (\d+\.\d+)", out)
    return path, match.group(1) if match else None


def probe_module(module: str, distributions: Iterable[str] = ()) -> tuple[bool, str | None]:
    """``(importable, version)`` without importing the module."""
    try:
        found = importlib.util.find_spec(module) is not None
    except (ImportError, ValueError):
        found = False
    version = None
    for dist in distributions or (module,):
        try:
            version = importlib.metadata.version(dist)
            break
        except importlib.metadata.PackageNotFoundError:
            continue
    return found, version


def cute_floors() -> dict[str, str]:
    "Return required minimum versions for the CuTeDSL dependencies."
    try:
        requires = importlib.metadata.requires(DISTRIBUTION) or []
    except importlib.metadata.PackageNotFoundError:
        return {}
    floors = {}
    for line in requires:
        if "extra" in line:
            continue
        match = re.match(r"\s*([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?\s*\(?>=\s*([0-9][^,;) ]*)", line)
        if match:
            name = match.group(1).lower().replace("_", "-")
            if name in CUTE_DISTRIBUTIONS:
                floors[name] = match.group(2)
    return floors


def version_key(version: str) -> tuple[int, ...]:
    "Return the numeric release components of a version string."
    parts = []
    for piece in version.split("."):
        digits = re.match(r"\d+", piece)
        if digits is None:
            break
        parts.append(int(digits.group()))
    return tuple(parts)


# ── checks: pure functions of what the probes found ─────────────────────────


def check_tkv() -> Check:
    suffix = f" (commit {__commit_id__})" if __commit_id__ else ""
    return Check("tkv", OK, f"{DISTRIBUTION} {__version__}{suffix}")


def check_python() -> Check:
    return Check("python", OK, f"{platform.python_version()} at {sys.executable}")


def check_torch(gpus: Sequence[Gpu]) -> Check:
    cuda_build = torch.version.cuda
    if gpus:
        return Check(
            "torch", OK, f"{torch.__version__}, built for CUDA {cuda_build}, CUDA available"
        )
    if cuda_build is None:
        return Check(
            "torch",
            INFO,
            f"{torch.__version__}, CPU-only build (no CUDA); TkvCodec runs on CPU, serving needs a GPU",
        )
    return Check(
        "torch",
        INFO,
        f"{torch.__version__}, built for CUDA {cuda_build}, but no CUDA device is visible "
        "(no GPU, no driver, or CUDA_VISIBLE_DEVICES is empty)",
    )


def check_driver(driver: str | None, gpus: Sequence[Gpu]) -> Check:
    if driver:
        return Check("nvidia driver", OK, driver)
    if gpus:
        return Check("nvidia driver", INFO, "version not readable here (containerised host?)")
    return Check("nvidia driver", INFO, "no NVIDIA kernel driver found")


def check_gpus(gpus: Sequence[Gpu]) -> list[Check]:
    served = " and ".join(f"sm_{m}x" for m in SUPPORTED_PREFILL_MAJORS)
    if not gpus:
        return [Check("gpu", INFO, "none visible: tkv serving needs a GPU of " + served)]
    checks = []
    for gpu in gpus:
        sm = f"sm_{gpu.capability[0]}{gpu.capability[1]}"
        if prefill_arch_supported(gpu.capability[0]):
            checks.append(Check(f"gpu {gpu.index}", OK, f"{gpu.name}, {sm}, supported"))
        else:
            checks.append(
                Check(
                    f"gpu {gpu.index}",
                    WARN,
                    f"{gpu.name}, {sm}, NOT supported: tkv serves {served}",
                )
            )
    if not any(prefill_arch_supported(g.capability[0]) for g in gpus):
        checks.append(
            Check(
                "gpu support",
                FAIL,
                f"no visible GPU is of a supported architecture ({served})",
                "run on an Ampere, Ada, Hopper or Blackwell GPU, or set CUDA_VISIBLE_DEVICES",
            )
        )
    return checks


def check_cute(
    probes: Mapping[str, tuple[bool, str | None]],
    floors: Mapping[str, str],
    *,
    serving_gpu: bool,
) -> list[Check]:
    """The CuTeDSL dependencies; a failure only where a supported GPU needs them."""
    missing_status = FAIL if serving_gpu else INFO
    checks = []
    for name, _, dists in CUTE_PACKAGES:
        found, version = probes[name]
        if not found:
            checks.append(
                Check(
                    name,
                    missing_status,
                    "not installed" + ("" if serving_gpu else " (needed for GPU prefill only)"),
                    _CUTE_INSTALL,
                )
            )
            continue
        floor = next((floors[d] for d in dists if d in floors), None)
        if floor and version and version_key(version) < version_key(floor):
            checks.append(
                Check(
                    name,
                    FAIL if serving_gpu else WARN,
                    f"{version} is older than the {floor} floor turbo-attn requires",
                    f"pip install --upgrade '{dists[0]}>={floor}'",
                )
            )
            continue
        floor_note = f" (floor {floor})" if floor else ""
        checks.append(Check(name, OK, f"{version or 'version unknown'}{floor_note}"))
    return checks


def check_nvcc(path: str | None, release: str | None, *, serving_gpu: bool) -> Check:
    if path is None:
        return Check(
            "nvcc",
            WARN if serving_gpu else INFO,
            "not found: kernels not already baked or fetched from the kernel store cannot be built",
            "install the CUDA toolkit, or set CUDA_HOME",
        )
    return Check("nvcc", OK, f"{release or 'version unknown'} at {path}")


def _nearest_existing(path: pathlib.Path) -> pathlib.Path:
    while not path.exists() and path != path.parent:
        path = path.parent
    return path


def check_dir(label: str, path: pathlib.Path, *, explicit: bool) -> Check:
    """Report a cache directory and whether tkv can write to it. Creates nothing."""
    if path.is_dir():
        if os.access(path, os.W_OK | os.X_OK):
            return Check(label, OK, f"{path} (writable)")
        state = "exists but is not writable"
    elif path.exists():
        state = "exists and is not a directory"
    else:
        anchor = _nearest_existing(path)
        if anchor.is_dir() and os.access(anchor, os.W_OK | os.X_OK):
            return Check(label, OK, f"{path} (not created yet; its parent {anchor} is writable)")
        state = f"does not exist and {anchor} is not writable"
    return Check(
        label,
        FAIL if explicit else WARN,
        f"{path} {state}",
        "point TKV_CACHE_DIR at a writable directory",
    )


def check_cache_dirs(environ: Mapping[str, str] | None = None) -> list[Check]:
    env = os.environ if environ is None else environ
    try:
        explicit = bool(env.get("TKV_CACHE_DIR", "").strip())
        checks = [check_dir("cache dir", cache_dir(), explicit=explicit)]
    except TkvConfigError as exc:
        return [Check("cache dir", FAIL, f"cannot resolve: {exc}")]
    for label, var in (
        ("tune dir", "TKV_TUNE_DIR"),
        ("baked kernels", "TKV_BAKED_KERNEL_DIR"),
        ("kernel share", "TKV_KERNEL_SHARE_DIR"),
    ):
        value = env.get(var, "").strip()
        if value:
            path = pathlib.Path(value)
            if path.is_dir():
                checks.append(Check(label, OK, f"{path} (from {var})"))
            else:
                checks.append(Check(label, WARN, f"{path} (from {var}) does not exist"))
    return checks


def check_kernel_store(*, network: bool) -> Check:
    """The kernel store as configured; contacted only with ``network=True``."""
    try:
        flags = tkv_flags()
    except TkvConfigError:
        return Check("kernel store", INFO, "not checked: the TKV_* configuration is invalid")
    url = flags.kernel_store_url.strip()
    if url.lower() in ("", "off"):
        return Check("kernel store", INFO, "off (TKV_KERNEL_STORE_URL): kernels build locally")
    credentials = "read credentials set" if flags.kernel_store_access_key else "anonymous reads"
    detail = f"{url} ({credentials})"
    if not network:
        return Check("kernel store", INFO, f"{detail}; not contacted (use --network to test)")
    try:
        request = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(request, timeout=flags.kernel_store_timeout_s):
            pass
    except urllib.error.HTTPError as exc:
        # An HTTP status, even 403/404, means the endpoint answered.
        return Check("kernel store", OK, f"{detail}; reachable (HTTP {exc.code})")
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return Check(
            "kernel store",
            WARN,
            f"{detail}; unreachable: {exc}",
            "kernels will build locally; set TKV_KERNEL_STORE_URL=off to stop trying",
        )
    return Check("kernel store", OK, f"{detail}; reachable")


def check_env(environ: Mapping[str, str] | None = None) -> list[Check]:
    env = os.environ if environ is None else environ
    unknown = diagnose_unknown_tkv_envs(env)
    set_count = sum(1 for k, v in env.items() if k.startswith("TKV_") and v.strip())
    checks = []
    if unknown:
        checks.append(
            Check(
                "tkv env",
                FAIL,
                f"unknown TKV_* variable(s): {format_unknown_tkv_envs(unknown)}",
                "fix the spelling or unset them; `tkv config --doc` lists every flag",
            )
        )
    try:
        tkv_flags()
    except TkvConfigError as exc:
        checks.append(Check("tkv config", FAIL, str(exc), "`tkv config --check` repeats this"))
    if not checks:
        checks.append(Check("tkv env", OK, f"{set_count} TKV_* variable(s) set, all valid"))
    return checks


def check_engines(
    probes: Mapping[str, tuple[bool, str | None]], plugin_names: Iterable[str]
) -> list[Check]:
    checks = []
    for name, _ in ENGINES:
        found, version = probes[name]
        if not found:
            checks.append(Check(name, INFO, "not installed"))
            continue
        note = ""
        if name == "vllm":
            note = (
                ", tkv plugin entry point registered"
                if "tkv" in set(plugin_names)
                else ", tkv plugin entry point NOT registered"
            )
        checks.append(Check(name, OK, f"{version or 'version unknown'}{note}"))
    return checks


# ── assembly ────────────────────────────────────────────────────────────────


def _vllm_plugin_names() -> list[str]:
    try:
        return [ep.name for ep in importlib.metadata.entry_points(group="vllm.general_plugins")]
    except Exception:  # a corrupt third-party dist must not take the doctor down
        return []


def diagnose(*, network: bool = False) -> list[Check]:
    """Probe this machine and return every check, in reading order."""
    gpus = probe_gpus()
    serving_gpu = any(prefill_arch_supported(g.capability[0]) for g in gpus)
    cute = {name: probe_module(module, dists) for name, module, dists in CUTE_PACKAGES}
    engines = {name: probe_module(module, (name,)) for name, module in ENGINES}
    nvcc_path, nvcc_release = probe_nvcc()
    checks = [
        check_tkv(),
        check_python(),
        check_torch(gpus),
        check_driver(probe_driver_version(), gpus),
        *check_gpus(gpus),
        *check_cute(cute, cute_floors(), serving_gpu=serving_gpu),
        check_nvcc(nvcc_path, nvcc_release, serving_gpu=serving_gpu),
        *check_cache_dirs(),
        check_kernel_store(network=network),
        *check_env(),
        *check_engines(engines, _vllm_plugin_names()),
    ]
    return checks


def exit_code(checks: Iterable[Check]) -> int:
    "Return the process exit status for the checks."
    return 1 if any(c.status == FAIL for c in checks) else 0


_TAGS = {OK: "[ ok ]", INFO: "[info]", WARN: "[WARN]", FAIL: "[FAIL]"}


def render(checks: Sequence[Check]) -> str:
    "Format checks as a human-readable report."
    width = max(len(c.name) for c in checks)
    lines = []
    for c in checks:
        lines.append(f"{_TAGS[c.status]} {c.name:<{width}}  {c.detail}")
        if c.fix and c.status in (WARN, FAIL, INFO):
            lines.append(f"       {'':<{width}}  fix: {c.fix}")
    failed = sum(c.status == FAIL for c in checks)
    warned = sum(c.status == WARN for c in checks)
    lines.append("")
    lines.append(
        "tkv doctor: no problems found" if not failed else f"tkv doctor: {failed} problem(s) found"
    )
    if warned:
        lines[-1] += f", {warned} warning(s)"
    return "\n".join(lines)


def render_json(checks: Sequence[Check]) -> str:
    return json.dumps(
        {"ok": exit_code(checks) == 0, "checks": [dataclasses.asdict(c) for c in checks]},
        indent=2,
    )
