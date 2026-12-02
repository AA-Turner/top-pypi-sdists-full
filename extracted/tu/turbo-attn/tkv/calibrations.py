# SPDX-License-Identifier: Apache-2.0
"Shipped calibration stores, indexed by model name."

from __future__ import annotations

from pathlib import Path

from tkv.bundle.schema import BUNDLE_VERSION_TOKEN
from tkv.config import tkv_flags
from tkv.errors import TkvCalibrationError

__all__ = ["cache_path", "find", "names", "path", "resolve"]

_SUFFIX = f"_{BUNDLE_VERSION_TOKEN}.json"
_PACKAGED = Path(__file__).resolve().parent / "data" / "calibrations"
_CHECKOUT = Path(__file__).resolve().parents[1] / "calibrations"


def _store_dir() -> Path:
    for candidate in (_PACKAGED, _CHECKOUT):
        if candidate.is_dir():
            return candidate
    raise TkvCalibrationError(
        "this tkv install carries no calibration stores (neither "
        f"{_PACKAGED} nor {_CHECKOUT} exists). Make one for your model with "
        "`python -m tkv.auto_calibrate --model <model> --output <file>`."
    )


def names() -> list[str]:
    """Model names with a shipped store at the current schema version, sorted."""
    return sorted(p.name[: -len(_SUFFIX)] for p in _store_dir().glob(f"*{_SUFFIX}"))


def path(name: str) -> Path:
    "Return the shipped store for a model name, or raise TkvCalibrationError if unavailable."
    found = _store_dir() / f"{name.lower()}{_SUFFIX}"
    if not found.is_file():
        raise TkvCalibrationError(
            f"no shipped calibration store for {name!r} at schema {BUNDLE_VERSION_TOKEN}; "
            f"shipped: {', '.join(names()) or 'none'}. Make one with "
            f"`python -m tkv.auto_calibrate --model <model> --output <file>`."
        )
    return found


def cache_path(model: str) -> Path:
    "Return the cache path for a model's fitted calibration store."
    cache_dir = tkv_flags().calibration_cache or str(Path.home() / ".cache" / "tkv" / "allocations")
    return Path(cache_dir) / f"{_model_name(model)}_{BUNDLE_VERSION_TOKEN}.json"


def find(model: str, fingerprint: dict | None = None) -> Path | None:
    "Find a shipped calibration store matching a checkpoint, or return None."
    name = _model_name(model).lower()
    if name in names():
        return path(name)
    from tkv.bundle.fingerprint import checkpoint_fingerprint, identity_matches

    want = fingerprint if fingerprint is not None else checkpoint_fingerprint(model)
    if not want or not want.get("weights_sample"):
        return None
    for shipped in names():
        stamp = _shipped_stamp(shipped)
        if stamp is not None and identity_matches(stamp, want):
            return path(shipped)
    return None


_STAMPS: dict[str, dict | None] = {}


def _shipped_stamp(name: str) -> dict | None:
    """The fingerprint a shipped store was stamped with, read once per process."""
    if name not in _STAMPS:
        import json

        try:
            model = json.loads(path(name).read_text(encoding="utf-8")).get("model") or {}
        except (OSError, ValueError, TkvCalibrationError):
            model = {}
        stamp = model.get("fingerprint")
        _STAMPS[name] = stamp if isinstance(stamp, dict) else None
    return _STAMPS[name]


def resolve(model: str) -> Path | None:
    "Resolve a model's shipped or cached calibration store, or return None."
    shipped = find(model)
    if shipped is not None:
        return shipped
    cached = cache_path(model)
    return cached if cached.is_file() else None


def _model_name(model: str) -> str:
    return Path(model.rstrip("/")).name
