"""GPU resources, one front door (D18): `open_gpu_resource()` tries each vendor's in-process reader in order and
returns the first one present. Callers read GPUs only through `GpuResource`, never a vendor class."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any, Protocol

from probe.sdk.hardware.types import HwSample

#: "Read the device mask from the environment" (each vendor its own variables).
UNSET: Any = object()


class GpuResource(Protocol):
    def probe(self) -> dict:
        """Static inventory: gpu_count, gpu_names, gpu_memory_total_bytes, driver_version when known."""

    def sample(self, ts: float) -> list[HwSample]:
        """`hw/gpu/*` and `hw/proc/gpu_memory_bytes` for the visible GPUs; coords carry the physical index."""

    def get_device_uuid(self, index: int) -> str: ...

    def get_visible_uuids(self) -> list[str]:
        """The UUIDs of the GPUs this process is attributed to (the join keys' `gpu_uuids`)."""

    def close(self) -> None: ...


def read_device_mask(env: Mapping[str, str]) -> str | None:
    """The device list a framework's GPU ordinals index: `HIP_VISIBLE_DEVICES` on AMD (HIP reads CUDA's name when
    its own is unset), else `CUDA_VISIBLE_DEVICES`. None when neither is set."""
    return env["HIP_VISIBLE_DEVICES"] if "HIP_VISIBLE_DEVICES" in env else env.get("CUDA_VISIBLE_DEVICES")


def open_gpu_resource(visible_devices=UNSET, *, is_strict: bool = False, env: Mapping[str, str] | None = None,
                      nvml: Any = None, root: Path | str = "/") -> GpuResource | None:  # fmt: skip
    """NVIDIA first, then AMD; None when neither is present. `visible_devices` replaces the CUDA/HIP-level mask;
    `is_strict` gives None for a mask that names no GPU here. `nvml` and `root` are test seams."""
    from probe.sdk.hardware.resources.amd import AmdResource
    from probe.sdk.hardware.resources.nvidia import NvidiaResource

    mask = {} if visible_devices is UNSET else {"visible_devices": visible_devices}
    openers = (
        lambda: NvidiaResource.create(nvml=nvml, env=env, strict_visible=is_strict, **mask),
        lambda: AmdResource.create(root=root, env=env, is_strict=is_strict, **mask),
    )
    for create in openers:
        resource = create()
        if resource is not None:
            return resource
    return None
