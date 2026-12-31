# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Canonical definition of TKV kernel-artifact names, arch tags, sidecars, and store keys."

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import NamedTuple

#: Prefix for torch-free device-only module generations (``dev-<12 hex>``).
DEVICE_GEN_PREFIX = "dev-"

#: Arch tag for host-only launch adapters that carry no device code.
NOARCH = "noarch"

#: Suffix marking a torch-free device-only module name.
DEVICE_MODULE_SUFFIX = "_dev"

#: Binary artifact suffixes for compiled kernel modules.
BINARY_SUFFIXES: tuple[str, ...] = (".so", ".fatbin")

#: Sidecar suffixes published beside each compiled kernel binary.
SOURCES_SIDECAR_SUFFIX = ".sources.sha256"
BINARY_SIDECAR_SUFFIX = ".so.sha256"

#: Object-store namespace prefix for TKV kernel artifacts.
STORE_PREFIX = "tkv/v1"

#: A device arch -> the arch whose PLAIN cubins it runs with the same feature
#: set, so a build for the latter serves it. CUDA runs an ``sm_X.y`` cubin on
#: any ``X.z >= y``, but across e.g. 8.6 -> 8.9 a build compiles the newer
#: arch's ``__CUDA_ARCH__`` paths (fp8) to nothing, so the rule is opted into
#: per pair rather than applied by major. GB10 (12.1) and consumer Blackwell
#: (12.0) share one ISA; tkv emits no arch-specific (``sm_120a``) cubin, so
#: every ``sm120`` build is a plain one.
RUNS_PLAIN_CUBINS_OF: dict[int, int] = {121: 120}

_TORCH_GEN_RE = re.compile(r"^[0-9a-f]{16}$")
_DEVICE_GEN_RE = re.compile(r"^dev-[0-9a-f]{12}$")
_ARCH_TAG_RE = re.compile(r"^(?:sm[0-9]+(?:_[0-9]+)*|noarch)$")
_ENTRY_RE = re.compile(
    r"^(?P<gen>[0-9a-f]{16}|dev-[0-9a-f]{12})/"
    r"(?P<name>[A-Za-z0-9_]+)-(?P<key>[0-9a-f]{16})-"
    r"(?P<arch>sm[0-9]+(?:_[0-9]+)*|noarch)$"
)
_OBJECT_KEY_RE = re.compile(
    r"^tkv/v1/(?P<gen>[^/]+)/(?P<arch>[^/]+)/(?P<name>.+)-(?P<key>[0-9a-f]{16})\.(?P<ext>[a-z]+)$"
)


class ModuleEntry(NamedTuple):
    "Parsed components of a content-keyed manifest entry ``<gen>/<name>-<key>-<arch>``."

    generation: str
    name: str
    key: str
    arch_tag: str


def is_device_generation(generation: str) -> bool:
    "Return whether ``generation`` is a torch-free device generation (``dev-<12 hex>``)."
    return bool(_DEVICE_GEN_RE.match(generation))


def is_valid_generation(generation: str) -> bool:
    "Return whether ``generation`` is a valid torch-build (16-hex) or device generation."
    return bool(_TORCH_GEN_RE.match(generation) or _DEVICE_GEN_RE.match(generation))


def is_device_module_name(module_name: str) -> bool:
    "Return whether ``module_name`` is a device-only module (ending in ``_dev``)."
    return module_name.endswith(DEVICE_MODULE_SUFFIX)


def format_arch_tag(archs: Iterable[int]) -> str:
    "Format a sequence of SM arch numbers into an arch tag (``sm89``, ``sm86_89``, or ``noarch``)."
    items = tuple(archs)
    return "sm" + "_".join(str(a) for a in items) if items else NOARCH


def parse_arch_tag(tag: str) -> frozenset[int] | None:
    "Return the SM archs covered by ``tag`` (``sm89``, ``sm86_89``, ``noarch``), or ``None``."
    if tag == NOARCH:
        return frozenset()
    if not tag.startswith("sm"):
        return None
    try:
        return frozenset(int(a) for a in tag[2:].split("_"))
    except ValueError:
        return None


def arch_set_covers(have: Iterable[int], want: Iterable[int]) -> bool:
    "Return whether a build for ``have`` runs on every arch in ``want``."
    have_set = set(have)
    return all(w in have_set or RUNS_PLAIN_CUBINS_OF.get(w) in have_set for w in want)


def coverage_rank(have: Iterable[int], want: Iterable[int]) -> tuple[int, int]:
    "Rank builds that cover ``want`` (exact arch match first, then narrowest)."
    have_set = set(have)
    return (0 if set(want) <= have_set else 1, len(have_set))


def _normalize_arch(arch: int | str) -> int | None:
    if isinstance(arch, int):
        return arch
    raw = arch.strip().lower()
    if raw.startswith("sm_"):
        raw = raw[3:]
    elif raw.startswith("sm"):
        raw = raw[2:]
    raw = raw.replace(".", "")
    try:
        return int(raw)
    except ValueError:
        return None


def arch_tag_serves(tag: str, arch: int | str) -> bool:
    "Return whether ``tag`` (``noarch``, ``sm89``, ``sm86_89``, ...) serves device ``arch``."
    if tag == NOARCH:
        return True
    have = parse_arch_tag(tag)
    want = _normalize_arch(arch)
    if have is None or want is None:
        return False
    return arch_set_covers(have, (want,))


def device_arch_tags(archs: Iterable[int]) -> list[str]:
    "Return the index arch tags a process on ``archs`` reads, including plain-cubin aliases."
    tags: list[str] = []
    for a in archs:
        for x in (int(a), RUNS_PLAIN_CUBINS_OF.get(int(a))):
            if x is not None and f"sm{x}" not in tags:
                tags.append(f"sm{x}")
    return tags


def parse_entry(entry: str) -> ModuleEntry | None:
    "Parse ``<generation>/<name>-<key>-<archtag>`` into a :class:`ModuleEntry`, or ``None``."
    m = _ENTRY_RE.match(entry)
    if not m:
        return None
    return ModuleEntry(m.group("gen"), m.group("name"), m.group("key"), m.group("arch"))


def format_entry(generation: str, name: str, key: str, arch_tag: str) -> str:
    "Format a content-keyed manifest entry ``<generation>/<name>-<key>-<archtag>``."
    return f"{generation}/{name}-{key}-{arch_tag}"


def entry_name(entry: str) -> str:
    "Extract the module name from a manifest entry ``<gen>/<name>-<key>-<arch>``."
    parsed = parse_entry(entry)
    if parsed is not None:
        return parsed.name
    return entry.rsplit("/", 1)[-1].rsplit("-", 2)[0]


def sidecar_names(module_name: str) -> tuple[str, str]:
    "Return ``(sources_sidecar, binary_sidecar)`` filenames for ``module_name``."
    return (f"{module_name}{SOURCES_SIDECAR_SUFFIX}", f"{module_name}{BINARY_SIDECAR_SUFFIX}")


def object_key(generation: str, arch_tag: str, module_name: str, key: str, ext: str) -> str:
    "Build a store object key ``tkv/v1/<gen>/<arch>/<name>-<key>.<ext>``."
    return f"{STORE_PREFIX}/{generation}/{arch_tag}/{module_name}-{key}.{ext.lstrip('.')}"


def parse_object_key(obj: str) -> dict[str, str] | None:
    "Return the parts of a store object key, or ``None`` when ``obj`` is not one."
    m = _OBJECT_KEY_RE.match(obj)
    return m.groupdict() if m else None


def object_key_module_name(obj: str) -> str | None:
    "Return the module name encoded in a store object key, or ``None``."
    parts = parse_object_key(obj)
    return parts["name"] if parts is not None else None
