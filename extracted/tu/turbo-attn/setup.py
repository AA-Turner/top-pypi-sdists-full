# SPDX-License-Identifier: Apache-2.0
"""Setuptools entry point with build-profile support."""

from __future__ import annotations

import os
import pathlib
import subprocess

from setuptools import find_packages, setup
from setuptools.command.build_py import build_py


def _require_setuptools_scm() -> None:
    """Require setuptools-scm to provide the dynamic project version."""
    try:
        import setuptools_scm  # noqa: F401
    except ImportError as exc:
        raise SystemExit(
            "turbo-attn: setuptools-scm is not importable, so the dynamic "
            "[project].version would resolve to 0.0.0. Install it "
            "(`pip install 'setuptools-scm>=8.0'`) or drop "
            "--no-build-isolation."
        ) from exc


def _require_release_tag() -> None:
    """Require a reachable release tag for Git checkout builds."""
    if not pathlib.Path(".git").exists():
        return
    if any(k.startswith("SETUPTOOLS_SCM_PRETEND_VERSION") for k in os.environ):
        return
    try:
        subprocess.run(
            ["git", "describe", "--tags", "--match", "v[0-9]*", "--abbrev=0"],
            check=True,
            capture_output=True,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(
            "turbo-attn: no reachable `v*` tag in this checkout, so setuptools-scm "
            "would invent a 0.1.devN version. Fetch the tags "
            "(`git fetch --tags --unshallow`) or set "
            "SETUPTOOLS_SCM_PRETEND_VERSION_FOR_TURBO_ATTN."
        ) from exc


_require_setuptools_scm()
_require_release_tag()

_PROFILE = os.environ.get("TKV_PROFILE", "full").strip().lower()
_VALID_PROFILES = {"full", "runtime"}
if _PROFILE not in _VALID_PROFILES:
    raise SystemExit(f"TKV_PROFILE={_PROFILE!r} unrecognised; expected one of {_VALID_PROFILES}")

_RUNTIME_EXCLUDES = (
    # Engine plugin shims (vLLM + SGLang) — bring own runtime.
    "tkv.integrations",
    "tkv.integrations.*",
    # DeepSeek MLA codec helpers — runtime-side glue; consumers that
    # need MLA pull tkv.runtime.mla.* explicitly.
    "tkv.runtime.mla",
    "tkv.runtime.mla.*",
    # Alternate attention dispatchers (turbo_prefill / turbo_prefill_paged_loader /
    # mtp / decode_attend / prewarm) — consumers that need them import via
    # tkv.runtime.attend.* explicitly. Slim consumers go through
    # tkv.runtime.attention.TQRunState directly.
    "tkv.runtime.attend",
    "tkv.runtime.attend.*",
    # vLLM OOM-snapshot diagnostic.
    "tkv.debug",
    "tkv.debug.*",
)


def _is_public_wheel_store(name: str) -> bool:
    """Exclude internal EXL3 calibration stores from public wheel bundles."""
    return "-exl3-" not in name


class _BuildPyWithStores(build_py):
    """Copy public calibration JSON files into the wheel's package data."""

    def run(self) -> None:
        super().run()
        # An editable install maps tkv to this source tree; nothing written to build_lib is ever read.
        if getattr(self, "editable_mode", False):
            return
        source = pathlib.Path("calibrations")
        if not source.is_dir():
            return
        target = pathlib.Path(self.build_lib) / "tkv" / "data" / "calibrations"
        target.mkdir(parents=True, exist_ok=True)
        for store in sorted(source.glob("*.json")):
            if _is_public_wheel_store(store.name):
                self.copy_file(str(store), str(target / store.name))
        # Ship standalone C ABI header (include/tkv.h) and built libtkv.so / _tkv_capi*.so when present.
        tkv_h = pathlib.Path("include/tkv.h")
        if tkv_h.is_file():
            inc_dst = pathlib.Path(self.build_lib) / "tkv" / "_c_api" / "include"
            inc_dst.mkdir(parents=True, exist_ok=True)
            self.copy_file(str(tkv_h), str(inc_dst / "tkv.h"))
        for lib_src_dir in (pathlib.Path("tkv/_c_api/lib"), pathlib.Path("c_api/build")):
            if lib_src_dir.is_dir():
                lib_dst = pathlib.Path(self.build_lib) / "tkv" / "_c_api" / "lib"
                lib_dst.mkdir(parents=True, exist_ok=True)
                for pat in ("libtkv.so", "_tkv_capi*.so", "*.fatbin"):
                    for artifact in sorted(lib_src_dir.glob(pat)):
                        dst_file = lib_dst / artifact.name
                        if not dst_file.exists():
                            self.copy_file(str(artifact), str(dst_file))
        _write_change_manifest(
            pathlib.Path(self.build_lib) / "tkv", self.distribution.get_version()
        )


def _write_change_manifest(package: pathlib.Path, version: str) -> None:
    """Ship tkv/change_manifest.py's manifest of this tree, with what changed since the previous release."""
    import importlib.util
    import json

    spec = importlib.util.spec_from_file_location("_tkv_change_manifest", "tkv/change_manifest.py")
    cm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cm)
    manifest = cm.build(".", release=version)
    previous = cm.previous_release(".") if pathlib.Path(".git").exists() else None
    if previous:
        try:
            manifest = cm.with_changes_since(manifest, ".", previous)
        except (OSError, subprocess.CalledProcessError) as exc:
            print(f"[tkv setup] change manifest: no changed_since ({previous}: {exc})", flush=True)
    out = package / cm.SHIPPED
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, sort_keys=True) + "\n")


setup_kwargs: dict = {"cmdclass": {"build_py": _BuildPyWithStores}}
if _PROFILE == "runtime":
    packages = find_packages(include=["tkv*"], exclude=list(_RUNTIME_EXCLUDES))
    setup_kwargs["packages"] = packages
    print(
        f"[tkv setup] TKV_PROFILE=runtime: shipping {len(packages)} packages "
        f"(excluding integrations, runtime/mla, runtime/attend, debug)",
        flush=True,
    )

setup(**setup_kwargs)
