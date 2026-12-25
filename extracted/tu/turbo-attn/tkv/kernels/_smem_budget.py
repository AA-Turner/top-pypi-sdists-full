# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Per-architecture opt-in dynamic shared-memory limits for CUDA kernels."

from __future__ import annotations

import functools
import re

#: sm_86 / sm_89 / sm_120 / sm_121: 99 KB. The kernels' own fallback when the
#: define is absent (``#ifndef TKV_SMEM_OPTIN`` in each consuming unit);
#: ``tests/kernels/test_smem_budget.py`` parses those units against this value.
SMEM_OPTIN_DEFAULT = 99 * 1024

#: Opt-in shared memory per block, bytes, keyed by the ``-gencode`` digits.
SMEM_OPTIN_BY_ARCH: dict[str, int] = {
    "80": 163 * 1024,
    "86": 99 * 1024,
    "89": 99 * 1024,
    "90": 227 * 1024,
    "100": 227 * 1024,
    "103": 227 * 1024,
    "120": 99 * 1024,
    "121": 99 * 1024,
}

#: The define the consuming kernels read.
SMEM_OPTIN_DEFINE = "TKV_SMEM_OPTIN"


@functools.lru_cache(maxsize=16)
def device_smem_optin(device_index: int | None = None) -> int | None:
    """Query the active CUDA device's opt-in shared memory per block, or None if unavailable."""
    try:
        import torch

        if not torch.cuda.is_available():
            return None
        dev = torch.cuda.current_device() if device_index is None else int(device_index)
        props = torch.cuda.get_device_properties(dev)
        val = getattr(props, "shared_memory_per_block_optin", None)
        if val is not None and int(val) > 0:
            return int(val)
    except Exception:  # noqa: BLE001 -- no CUDA driver / runtime
        return None
    return None


def _active_device_smem_for_arch(arch: str) -> int | None:
    """Return the live CUDA device's opt-in SMEM if its SM matches ``arch``, else None."""
    try:
        import torch

        if not torch.cuda.is_available():
            return None
        dev = torch.cuda.current_device()
        props = torch.cuda.get_device_properties(dev)
        if f"{props.major}{props.minor}" == str(arch):
            return device_smem_optin(dev)
    except Exception:  # noqa: BLE001 -- no CUDA driver / runtime
        return None
    return None


def smem_optin_for_archs(archs: list[str] | tuple[str, ...]) -> int:
    "Return the shared-memory limit for a set of build architectures."
    if not archs:
        return SMEM_OPTIN_DEFAULT
    if len(archs) == 1:
        live = _active_device_smem_for_arch(str(archs[0]))
        if live is not None:
            return live
    return min(SMEM_OPTIN_BY_ARCH.get(str(a), SMEM_OPTIN_DEFAULT) for a in archs)


def smem_optin_cflags(archs: list[str] | tuple[str, ...]) -> list[str]:
    "Return compiler flags setting the shared-memory limit for architectures."
    value = smem_optin_for_archs(archs)
    if value == SMEM_OPTIN_DEFAULT:
        return []
    return [f"-D{SMEM_OPTIN_DEFINE}={value}"]


def gencode_archs(flags: list[str]) -> list[str]:
    """The ``code=sm_<NN>`` archs a ``-gencode`` flag list compiles for."""
    return [m.group(1) for f in flags for m in re.finditer(r"code=sm_(\d+)", f)]


@functools.lru_cache(maxsize=1)
def build_smem_optin() -> int:
    "Return the shared-memory limit used to compile this process's kernels."
    from tkv.kernels._jit_common import gencode_flags

    try:
        archs = gencode_archs(gencode_flags())
    except Exception:  # noqa: BLE001 -- no driver and no TORCH_CUDA_ARCH_LIST
        archs = []
    return smem_optin_for_archs(archs)


@functools.lru_cache(maxsize=16)
def _sm_smem_capacity(device_index: int) -> tuple[int, int]:
    "Return the shared-memory capacity and per-CTA reservation of a device."
    from cuda.bindings import runtime as rt

    attrs = rt.cudaDeviceAttr
    out = []
    for attr in (
        attrs.cudaDevAttrMaxSharedMemoryPerMultiprocessor,
        attrs.cudaDevAttrReservedSharedMemoryPerBlock,
    ):
        err, value = rt.cudaDeviceGetAttribute(attr, int(device_index))
        if err != rt.cudaError_t.cudaSuccess:
            raise RuntimeError(
                f"cudaDeviceGetAttribute({attr.name}) on device {device_index}: {err}"
            )
        out.append(int(value))
    return out[0], out[1]


def ctas_fit_per_sm(ctas: int, smem_bytes: int, device_index: int | None = None) -> bool:
    "Return whether the requested CTAs fit concurrently on one SM."
    from tkv.kernels import cute_offline

    target = cute_offline.active()
    if target is not None:
        # An offline compile has no card: every supported arch's SM holds its
        # per-block opt-in plus one 1 KiB per-CTA reservation.
        per_sm, reserved = target.smem_optin + _CTA_RESERVED, _CTA_RESERVED
    else:
        if device_index is None:
            import torch

            device_index = torch.cuda.current_device()
        per_sm, reserved = _sm_smem_capacity(int(device_index))
    return int(ctas) * (int(smem_bytes) + reserved) <= per_sm


_CTA_RESERVED = 1024
