# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Registry of prefill and decode loader formats."

from __future__ import annotations

import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tkv.errors import TkvKernelError
from tkv.kernels.loaders.loader import _fn_identity

# Directory the decode kernel's headers are included from.
KERNELS_DIR = Path(__file__).resolve().parents[1]

#: Decode roles a format can serve. ``decode`` is the single-token split-K
#: entry, ``mtp`` the multi-token verify entry, ``swa`` the sliding-window
#: launcher.
DECODE_ROLES = frozenset({"decode", "mtp", "swa"})

PREFILL_REGISTER_API = "tkv.kernels.loaders.registry.register_prefill_format"
DECODE_REGISTER_API = "tkv.kernels.loaders.registry.register_decode_format"


class LoaderRegistryError(TkvKernelError):
    """Base of the registry's own errors."""


class UnregisteredLoaderError(LoaderRegistryError, NotImplementedError):
    "Loader class has no registered format."


class DuplicateRegistrationError(LoaderRegistryError, ValueError):
    """A loader class that already has a registration for this role."""


class InvalidRegistrationError(LoaderRegistryError, ValueError):
    """A registration that cannot work (missing header, role without a launch)."""


def default_prefill_cache_key(loader: Any) -> tuple:
    "Return the loader contribution to the prefill kernel-cache key."
    return (
        loader.kind,
        _fn_identity(loader.fill_K),
        _fn_identity(loader.fill_V),
        loader.cache_axes,
    )


@dataclass(frozen=True)
class PreparedPrefillKV:
    "Loader tensors prepared for prefill kernel compilation and launch."

    compile_kwargs: Mapping[str, Any]
    launch_tensors: tuple[Any, ...]


@dataclass(frozen=True)
class PrefillRequest:
    "Request details used to check prefill format support."

    head_dim: int
    num_splits: int
    is_varlen: bool
    is_paged: bool


def _no(*_a: Any, **_k: Any) -> bool:
    return False


def _no_reason(*_a: Any, **_k: Any) -> str | None:
    return None


def _no_validation(**_k: Any) -> None:
    return None


def _two_byte_elements(_loader: Any) -> int:
    return 2


@dataclass(frozen=True)
class PrefillFormat:
    """Everything the prefill dispatcher needs from one loader class.

    Required hooks:

    ``geometry(loader, *, head_dim, is_varlen, is_paged, tile_n) -> (S_kv, H_kv)``
        The KV extent and KV-head count read off the loader's tensors, after
        validating whatever the format can check on them (packed row widths).
        A paged loader has no sequence axis: return ``tile_n + 1`` there.
    ``prepare(loader) -> PreparedPrefillKV``
        Contiguity, bit-casts and layout pinning, once per call.
    ``compile(loader, prepared, request) -> compiled``
        Build the kernel on a cache miss. ``request`` is the dict of every
        compile-time argument the dispatcher resolved (tile sizes, flags,
        sample tensors; the keys are the ``_get_compiled_kernel_*`` keyword
        names), so a format forwards the ones its kernel class takes.

    Optional hooks, each defaulting to the conservative answer:

    ``cache_key(loader) -> tuple``
        The loader's part of the kernel-cache key; defaults to
        :func:`default_prefill_cache_key`. It must change whenever the
        compiled kernel would.
    ``validate_dtypes(*, cache_axes, q_dtype, k_format_dtypes, v_format_dtypes, is_paged)``
        Assert the dtypes the fill expects; runs once per distinct signature.
    ``element_size(loader) -> int``
        Bytes per source element for the scheduler's tile pick (1, 2 or 4).
    ``unsupported_reason(loader, request) -> str | None``
        Text for a call this format cannot serve, ``None`` when it can. The
        dispatcher raises it as a ``ValueError``.
    ``warpspec_ok`` / ``packed_k_ok`` / ``reg_prefetch_ok(loader, head_dim) -> bool``
        Tile and mainloop variants the format's fill supports. False opts out.
    ``ring_row_bytes(loader, head_dim) -> int``
        Bytes one key's K and V take in the mainloop's ``num_stages`` cp.async
        ring beside the bf16 tiles (0: the ring stages bf16 tiles themselves),
        or ``None`` when this call's tensors cannot take the ring.
    ``split_kv``
        Whether the format has a split-KV implementation.
    ``min_capability``
        Lowest ``(major, minor)`` device the fill is built for, or ``None``.
    """

    loader_cls: type
    name: str
    geometry: Callable[..., tuple[int, int]]
    prepare: Callable[[Any], PreparedPrefillKV]
    compile: Callable[[Any, PreparedPrefillKV, Mapping[str, Any]], Callable[..., Any]]
    cache_key: Callable[[Any], tuple] = default_prefill_cache_key
    validate_dtypes: Callable[..., None] = _no_validation
    element_size: Callable[[Any], int] = _two_byte_elements
    unsupported_reason: Callable[[Any, PrefillRequest], str | None] = _no_reason
    warpspec_ok: Callable[[Any, int], bool] = _no
    packed_k_ok: Callable[[Any, int], bool] = _no
    reg_prefetch_ok: Callable[[Any, int], bool] = _no
    ring_row_bytes: Callable[[Any, int], int | None] = lambda loader, head_dim: None
    split_kv: bool = False
    min_capability: tuple[int, int] | None = None


@dataclass(frozen=True)
class DecodeFormat:
    "Binding between a decode loader class and its C++ implementation."

    loader_cls: type
    name: str
    cuh: str
    roles: frozenset[str]
    codec: bool = True
    launch: Mapping[str, Callable[..., Any]] = field(default_factory=dict)
    builtin: bool = False


class _Registry:
    """Class-keyed registry with an MRO-resolving, lock-guarded slow path."""

    def __init__(self, role: str, api: str) -> None:
        self._role = role
        self._api = api
        self._lock = threading.Lock()
        self._entries: dict[type, Any] = {}
        self._resolved: dict[type, Any] = {}

    def register(self, fmt: Any, *, replace: bool = False) -> None:
        with self._lock:
            if fmt.loader_cls in self._entries and not replace:
                have = self._entries[fmt.loader_cls]
                if have == fmt:
                    # The identical format again: a module that registers at
                    # import time was imported a second time (a reload, or a
                    # fresh import in the same process). Nothing changed.
                    return
                raise DuplicateRegistrationError(
                    f"{self._role} loader class {_qualname(fmt.loader_cls)} is already registered "
                    f"as format {have.name!r}; pass replace=True to {self._api} to override it "
                    "deliberately"
                )
            # Copy on write: a concurrent lock-free reader sees the old or the
            # new mapping, never one mid-update.
            self._entries = {**self._entries, fmt.loader_cls: fmt}
            self._resolved = {}

    def unregister(self, loader_cls: type) -> None:
        with self._lock:
            entries = dict(self._entries)
            entries.pop(loader_cls, None)
            self._entries = entries
            self._resolved = {}

    def resolve(self, loader: Any, who: str) -> Any:
        cls = type(loader)
        fmt = self._resolved.get(cls)
        if fmt is not None:
            return fmt
        with self._lock:
            for base in cls.__mro__:
                fmt = self._entries.get(base)
                if fmt is not None:
                    self._resolved = {**self._resolved, cls: fmt}
                    return fmt
            known = ", ".join(sorted(f.name for f in self._entries.values())) or "none"
        kind = getattr(loader, "kind", None) or getattr(loader, "loader_name", None)
        raise UnregisteredLoaderError(
            f"{who}: no {self._role} format is registered for loader class "
            f"{_qualname(cls)} (kind={kind!r}). Register one with {self._api}(...) when the "
            f"module that defines the loader is imported; registered formats: {known}. "
            "See docs/writing_a_loader.md."
        )

    def formats(self) -> list[Any]:
        return list(self._entries.values())


def _qualname(cls: type) -> str:
    return f"{cls.__module__}.{cls.__qualname__}"


_PREFILL = _Registry("prefill", PREFILL_REGISTER_API)
_DECODE = _Registry("decode", DECODE_REGISTER_API)


def register_prefill_format(fmt: PrefillFormat, *, replace: bool = False) -> PrefillFormat:
    "Register a prefill format for its loader class."
    _PREFILL.register(fmt, replace=replace)
    return fmt


def unregister_prefill_format(loader_cls: type) -> None:
    "Remove a prefill format registration."
    _PREFILL.unregister(loader_cls)


def prefill_format_for(loader: Any, who: str = "turbo_prefill") -> PrefillFormat:
    """The prefill registration serving ``loader``, or :class:`UnregisteredLoaderError`."""
    return _PREFILL.resolve(loader, who)


def prefill_formats() -> list[PrefillFormat]:
    return _PREFILL.formats()


def register_decode_format(
    fmt: DecodeFormat, *, replace: bool = False, kernels_dir: Path | None = None
) -> DecodeFormat:
    "Register a decode format for its loader class."
    unknown = fmt.roles - DECODE_ROLES
    if unknown:
        raise InvalidRegistrationError(
            f"decode format {fmt.name!r} names unknown roles {sorted(unknown)}; "
            f"roles are {sorted(DECODE_ROLES)}"
        )
    header = Path(fmt.cuh)
    if not header.is_absolute():
        header = (kernels_dir or KERNELS_DIR) / header
    if not header.is_file():
        raise InvalidRegistrationError(
            f"decode format {fmt.name!r}: loader header {header} does not exist. The C++ loader "
            "struct must be written first: the .cu includes it and instantiates the kernel "
            "template on it (docs/writing_a_loader.md)"
        )
    if not fmt.builtin:
        missing = fmt.roles - set(fmt.launch)
        if missing:
            raise InvalidRegistrationError(
                f"decode format {fmt.name!r} serves roles {sorted(missing)} but has no "
                "launch callable for them"
            )
    _DECODE.register(fmt, replace=replace)
    return fmt


def unregister_decode_format(loader_cls: type) -> None:
    _DECODE.unregister(loader_cls)


def decode_format_for(loader: Any, role: str, who: str) -> DecodeFormat:
    "Return the decode format serving a loader and role."
    fmt = _DECODE.resolve(loader, who)
    if role not in fmt.roles:
        raise NotImplementedError(
            f"{who}: decode format {fmt.name!r} (loader class {_qualname(type(loader))}) does "
            f"not serve the {role!r} entry; it serves {sorted(fmt.roles)}. Add the role to its "
            f"{DECODE_REGISTER_API} registration together with the C++ wrapper that implements it"
        )
    return fmt


def decode_formats() -> list[DecodeFormat]:
    return _DECODE.formats()
