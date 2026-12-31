"""In-proc NVML floor: per-device GPU sampling + per-process attribution.

Coords always carry the PHYSICAL NVML index. CUDA_VISIBLE_DEVICES (integer, GPU-<uuid>, or MIG)
restricts which devices this run is attributed to; CUDA ordinals are remapped by it, so anything
ordinal-based would hit the wrong GPU on shared machines. Unresolvable MIG entries fall back to ALL
devices (machine-scope beats mis-attribution); DCGM-exporter is the MIG-correct path.
"""

from __future__ import annotations

import os
from collections.abc import Mapping

from probe.generated.metric_names import (
    HW_GPU_MEMORY_USED_BYTES,
    HW_GPU_POWER_WATTS,
    HW_GPU_TEMP,
    HW_GPU_UTILIZATION,
    HW_PROCESS_GPU_MEMORY_BYTES,
)

from probe.sdk.hardware.types import HwSample

_UNSET = object()


class NvidiaResource:
    def __init__(self, nvml, pid: int, visible: set[int] | None, spec: str | None = None) -> None:
        self._nvml = nvml
        self._pid = pid
        self._visible = visible  # None means "all devices"
        self._spec = spec  # the CUDA_VISIBLE_DEVICES it was opened with
        self._err = getattr(nvml, "NVMLError", Exception)

    @classmethod
    def create(cls, nvml=None, pid: int | None = None, visible_devices=_UNSET, *, strict_visible=False,
               env: Mapping[str, str] | None = None):  # fmt: skip
        if nvml is None:
            try:
                import pynvml as nvml  # lazy: absence disables the source
            except ImportError:
                return None
        try:
            nvml.nvmlInit()
        except Exception:
            return None  # availability probe: no NVML, no source, no error
        try:
            count = nvml.nvmlDeviceGetCount()
        except Exception:
            count = 0
        if count == 0:  # a leftover NVML on an AMD host lists nothing: give the next GPU reader its turn
            cls(nvml, 0, None).close()
            return None
        if pid is None:
            pid = os.getpid()
        if visible_devices is _UNSET:
            visible_devices = (os.environ if env is None else env).get("CUDA_VISIBLE_DEVICES")
        res = cls(nvml, pid, None, visible_devices)
        res._visible = res._resolve_visible(visible_devices)
        if strict_visible and visible_devices is not None and res._visible is None:
            res.close()
            return None
        return res

    # -- visibility ---------------------------------------------------------
    def _uuid_index(self) -> dict[str, int]:
        n = self._nvml.nvmlDeviceGetCount()
        out = {}
        for i in range(n):
            try:
                out[self._nvml.nvmlDeviceGetUUID(self._nvml.nvmlDeviceGetHandleByIndex(i))] = i
            except self._err:
                continue
        return out

    def _resolve_visible(self, spec) -> set[int] | None:
        if spec is None:
            return None
        entries = [e.strip() for e in str(spec).split(",") if e.strip()]
        if not entries:
            return set()  # CUDA_VISIBLE_DEVICES="" means NO devices
        by_uuid = self._uuid_index()
        count = self._nvml.nvmlDeviceGetCount()
        result: set[int] = set()
        for entry in entries:
            if entry.lstrip("-").isdigit():
                idx = int(entry)
                if 0 <= idx < count:
                    result.add(idx)
            elif entry.startswith("MIG-GPU-"):
                # Older MIG spelling embeds the parent: MIG-GPU-<uuid>/<gi>/<ci>
                parent = entry[4:].split("/")[0]
                if parent in by_uuid:
                    result.add(by_uuid[parent])
                else:
                    return None
            elif entry.startswith("MIG-"):
                return None  # modern MIG uuid: parent unknowable here
            elif entry in by_uuid:
                result.add(by_uuid[entry])
            else:
                return None  # unrecognized entry: machine-scope over mis-attribution
        return result

    # -- resource contract --------------------------------------------------
    def probe(self) -> dict:
        n = self._nvml.nvmlDeviceGetCount()
        names, totals = [], []
        for i in range(n):
            h = self._nvml.nvmlDeviceGetHandleByIndex(i)
            try:
                name, total = str(self._nvml.nvmlDeviceGetName(h)), int(self._nvml.nvmlDeviceGetMemoryInfo(h).total)
            except self._err:
                name, total = "unknown", 0  # one entry in each list, so the two stay aligned
            names.append(name)
            totals.append(total)
        cuda = self._nvml.nvmlSystemGetCudaDriverVersion_v2()
        return {
            "gpu_count": n,
            "gpu_names": names,
            "gpu_memory_total_bytes": totals,
            "driver_version": str(self._nvml.nvmlSystemGetDriverVersion()),
            "cuda_driver_version": f"{cuda // 1000}.{(cuda % 1000) // 10}",
        }

    def get_device_uuid(self, index: int) -> str:
        return str(self._nvml.nvmlDeviceGetUUID(self._nvml.nvmlDeviceGetHandleByIndex(index)))

    def get_visible_uuids(self) -> list[str]:
        """A modern MIG entry (`MIG-<uuid>`) is its own UUID, sent as written."""
        if self._visible is None:
            migs = [e.strip() for e in str(self._spec or "").split(",") if e.strip().startswith("MIG-")]
            if migs:
                return migs
            indices: list[int] = list(range(self._nvml.nvmlDeviceGetCount()))
        else:
            indices = sorted(self._visible)
        return [self.get_device_uuid(index) for index in indices]

    def sample(self, ts: float) -> list[HwSample]:
        samples: list[HwSample] = []
        count = self._nvml.nvmlDeviceGetCount()
        indices = range(count) if self._visible is None else sorted(self._visible)
        for i in indices:
            try:
                h = self._nvml.nvmlDeviceGetHandleByIndex(i)
            except self._err:
                continue
            coords = {"gpu": i}
            # Each metric guarded individually: one glitched sensor must not take out the others.
            try:
                util = float(self._nvml.nvmlDeviceGetUtilizationRates(h).gpu)
                samples.append(
                    HwSample(HW_GPU_UTILIZATION, util, coords, "mean", ("min",))
                )
            except self._err:
                pass
            try:
                samples.append(
                    HwSample(
                        HW_GPU_MEMORY_USED_BYTES,
                        float(self._nvml.nvmlDeviceGetMemoryInfo(h).used),
                        coords,
                        "max",
                    )
                )
            except self._err:
                pass
            try:
                samples.append(
                    HwSample(
                        HW_GPU_POWER_WATTS,
                        self._nvml.nvmlDeviceGetPowerUsage(h) / 1000.0,
                        coords,
                        "mean",
                    )
                )
            except self._err:
                pass
            try:
                samples.append(
                    HwSample(
                        HW_GPU_TEMP,
                        float(
                            self._nvml.nvmlDeviceGetTemperature(
                                h, getattr(self._nvml, "NVML_TEMPERATURE_GPU", 0)
                            )
                        ),
                        coords,
                        "max",
                    )
                )
            except self._err:
                pass
            try:
                ours = sum(
                    int(p.usedGpuMemory or 0)
                    for p in self._nvml.nvmlDeviceGetComputeRunningProcesses(h)
                    if p.pid == self._pid
                )
                if ours:
                    samples.append(
                        HwSample(HW_PROCESS_GPU_MEMORY_BYTES, float(ours), coords, "max")
                    )
            except self._err:
                pass
        return samples

    def close(self) -> None:
        try:
            self._nvml.nvmlShutdown()
        except self._err:
            pass
