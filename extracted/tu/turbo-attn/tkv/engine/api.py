# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Engine API and capability compatibility for serving engines."

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from tkv import version
from tkv.bundle import SCHEMA_VERSION
from tkv.errors import TkvApiMismatch, TkvConfigError

__all__ = ["API_VERSION", "CAPABILITY_BACKING", "EngineApi", "engine_api", "require"]

#: ``(major, minor)`` of the engine-facing surface.
API_VERSION: tuple[int, int] = (1, 1)

#: Capability name -> dotted path of the documented function or class that
#: provides it. Append only.
CAPABILITY_BACKING: Mapping[str, str] = {
    "attend.ancestor_mask": "tkv.runtime.attention.TKVCore",
    "boot.steps": "tkv.engine.boot.BootPlan",
    "memory.plan": "tkv.runtime.memory_plan.held_now",
    "prewarm.prefill_kernels": "tkv.runtime.attend.prewarm.prewarm_prefill_kernels",
    "prewarm.verify_splits": "tkv.runtime.attend.verify_split_sweep.tune_codec_verify_splits",
    "ring.lanes": "tkv.runtime.recent_ring.RingPlan",
    "ring.slot_keyed": "tkv.kernels.loaders.ring_slots.SlotRing",
}


@dataclass(frozen=True)
class EngineApi:
    """What the installed tkv offers an engine."""

    api_version: tuple[int, int]
    package_version: str
    #: Commit the wheel was built from; None for a build that did not record one.
    commit: str | None
    #: Calibration store schema this tkv loads.
    store_schema: int
    capabilities: frozenset[str]


def engine_api() -> EngineApi:
    """The installed tkv's engine API, package version, commit and capabilities."""
    return EngineApi(
        api_version=API_VERSION,
        package_version=version.get(),
        commit=version.commit(),
        store_schema=SCHEMA_VERSION,
        capabilities=frozenset(CAPABILITY_BACKING),
    )


def _as_api_version(value: object) -> tuple[int, int]:
    if (
        isinstance(value, tuple)
        and len(value) == 2
        and all(isinstance(n, int) and not isinstance(n, bool) and n >= 0 for n in value)
    ):
        return (value[0], value[1])
    raise TkvConfigError(
        f"require(min_api={value!r}): expected a (major, minor) tuple of non-negative ints, "
        "for example (1, 0)"
    )


def require(
    *,
    min_api: tuple[int, int],
    capabilities: Iterable[str] = (),
    store_schema: int | None = None,
) -> EngineApi:
    "Validate installed engine API, capabilities, and store schema; return its metadata."
    want = _as_api_version(min_api)
    names = [capabilities] if isinstance(capabilities, str) else list(capabilities)
    api = engine_api()
    have = api.api_version
    installed = f"turbo-attn {api.package_version} (engine API {have[0]}.{have[1]})"
    asked = f"engine API {want[0]}.{want[1]}"

    if have[0] < want[0] or (have[0] == want[0] and have[1] < want[1]):
        raise TkvApiMismatch(
            f"this engine needs {asked} or newer, but {installed} is installed. "
            "Upgrade turbo-attn: pip install -U turbo-attn (the release that carries "
            f"{asked} is listed in the API version history of docs/public_api.md)."
        )
    if have[0] > want[0]:
        raise TkvApiMismatch(
            f"this engine was written for {asked}, but {installed} has removed or changed "
            f"symbols of API {want[0]}.x. Upgrade the engine integration (vLLM or SGLang "
            f"plugin, arbi-serve) to a release built for API {have[0]}.x, or install a "
            f"turbo-attn release of API {want[0]}.x."
        )
    missing = sorted({n for n in names if n not in api.capabilities})
    if missing:
        raise TkvApiMismatch(
            f"this engine needs the capabilities {missing}, which {installed} does not "
            "provide. Upgrade turbo-attn to a release that lists them "
            "(tkv.engine.engine_api().capabilities; docs/public_api.md), or turn off the "
            "engine setting that needs them."
        )
    if store_schema is not None and store_schema != api.store_schema:
        side = "turbo-attn" if store_schema > api.store_schema else "the calibration store"
        raise TkvApiMismatch(
            f"this engine reads calibration stores of schema {store_schema}, but {installed} "
            f"loads schema {api.store_schema}. Upgrade {side} so both use one schema."
        )
    return api
