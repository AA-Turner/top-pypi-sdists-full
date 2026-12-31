"""In-proc AMD floor from Linux sysfs (no ROCm library): per-GPU use, VRAM, power, temperature, plus this process's
VRAM from KFD. Coords carry the physical index (amd-smi order = PCI address order); the visible set starts from the
render nodes this process can open (a Kubernetes pod sees host-wide sysfs, O1), then ROCR/HIP masks narrow it (D18).
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from probe.foundation.gpu_models.gpu_models import get_amd_model_name
from probe.generated.metric_names import (
    HW_GPU_MEMORY_USED_BYTES,
    HW_GPU_POWER_WATTS,
    HW_GPU_TEMP,
    HW_GPU_UTILIZATION,
    HW_PROCESS_GPU_MEMORY_BYTES,
)
from probe.sdk.hardware.resources.gpu import read_device_mask
from probe.sdk.hardware.types import HwSample

_UNSET = object()
AMD_VENDOR_ID = 0x1002
_HOST_PID_NS_INODE = 0xEFFFFFFC  # the kernel's initial pid namespace (PROC_PID_INIT_INO)
_CARD = re.compile(r"card\d+")
_BDF = re.compile(r"[0-9a-fA-F]{4}:[0-9a-fA-F]{2}:[0-9a-fA-F]{2}\.[0-7]")


@dataclass(frozen=True)
class AmdGpu:
    index: int  # physical: position in PCI address order
    bdf: str
    device_dir: Path  # /sys/class/drm/cardN/device
    unique_id: int | None
    uuid: str  # amd-smi's spelling; "" without unique_id
    name: str
    render_node: str | None  # renderD<N>
    kfd_gpu_id: int | None  # None on a partitioned GPU: KFD has one id per partition
    is_partitioned: bool  # compute partition mode other than SPX (ROCr then numbers partitions, not GPUs)

    def is_named_by(self, entry: str) -> bool:
        """`entry` is amd-smi's UUID or ROCr's `GPU-<unique_id hex>`."""
        entry = entry.strip().lower()
        if self.uuid and entry == self.uuid:
            return True
        if entry.startswith("gpu-") and self.unique_id is not None:
            try:
                return int(entry[4:], 16) == self.unique_id
            except ValueError:
                return False
        return False


def make_amd_uuid(unique_id: int, device_id: int) -> str:
    """amd-smi's UUID from the PCI `unique_id` and `device` (8 of 8 real MI355X matched; probe-node uses the same)."""
    serial = unique_id
    return f"{serial >> 56:02x}ff{device_id:04x}-0000-1000-80{(serial >> 48) & 0xFF:02x}-{serial & 0xFFFFFFFFFFFF:012x}"


class AmdResource:
    def __init__(self, root: Path, gpus: list[AmdGpu], accessible: list[AmdGpu], visible: list[int],
                 pid: int | None) -> None:  # fmt: skip
        self._root = root
        self._gpus = gpus  # every AMD GPU on the host, PCI order
        self._accessible = accessible  # the ones this process can open
        self._visible = visible  # physical indices, sorted
        self._pid = pid  # a host pid (KFD's), or None: no per-process VRAM

    @classmethod
    def create(cls, root: Path | str = "/", pid: int | None = None, visible_devices=_UNSET, *,
               is_strict: bool = False, env: Mapping[str, str] | None = None):  # fmt: skip
        """None when this process can use no AMD GPU: no `/dev/kfd`, no AMD card, or no openable render node.
        `visible_devices` None or unset: read HIP/CUDA from `env`. `pid`: a host pid (default: ours, if it is one)."""
        root = Path(root)
        env = os.environ if env is None else env
        try:
            if not _has_kfd(root):
                return None
            gpus = _find_gpus(root)
            accessible = [gpu for gpu in gpus if gpu.render_node and _can_open(root / "dev" / "dri" / gpu.render_node)]
        except OSError:
            return None
        if not accessible:
            return None
        if pid is None and _is_host_pid_namespace():
            pid = os.getpid()
        resource = cls(root, gpus, accessible, [], pid)
        visible, is_resolved = resource._resolve_visible(env, visible_devices)
        if is_strict and not is_resolved:
            return None
        resource._visible = sorted(visible)
        return resource

    # -- visibility ---------------------------------------------------------
    def _resolve_visible(self, env: Mapping[str, str], visible_devices) -> tuple[list[int], bool]:
        """torch-ROCm's order: ROCR picks from device-access order, then HIP (else CUDA) indexes within ROCR's list;
        an explicit `visible_devices` stands in for HIP/CUDA. A mask naming no GPU here leaves the list as the level
        before gave it (machine-scope, bounded by device access and every mask that resolved); the flag is False then.
        """
        if visible_devices is _UNSET or visible_devices is None:
            visible_devices = read_device_mask(env)
        masks = [mask for mask in (env.get("ROCR_VISIBLE_DEVICES"), visible_devices) if mask is not None]
        if masks and any(gpu.is_partitioned for gpu in self._accessible):
            return [gpu.index for gpu in self._accessible], False  # ROCr numbers partitions: no mask maps to GPUs
        picked, is_resolved = list(self._accessible), True
        for mask in masks:
            narrowed = self._pick(picked, mask)
            if narrowed is None:
                is_resolved = False
            else:
                picked = narrowed
        return [gpu.index for gpu in picked], is_resolved

    def _pick(self, gpus: list[AmdGpu], spec: str) -> list[AmdGpu] | None:
        out: list[AmdGpu] = []
        for entry in (e.strip() for e in str(spec).split(",")):
            if not entry:
                continue  # "" means NO devices, as CUDA_VISIBLE_DEVICES=""
            if entry.lstrip("-").isdigit():
                index = int(entry)
                found = gpus[index] if 0 <= index < len(gpus) else None
            else:
                found = next((gpu for gpu in gpus if gpu.is_named_by(entry)), None)
                if found is None and not any(gpu.is_named_by(entry) for gpu in self._gpus):
                    return None  # names no GPU here: machine-scope over mis-attribution
            if found is not None and found not in out:
                out.append(found)
        return out

    # -- resource contract --------------------------------------------------
    def probe(self) -> dict:
        """Inventory of the GPUs this process can open (as NVML's count in a container)."""
        totals = [_read_int(gpu.device_dir / "mem_info_vram_total") or 0 for gpu in self._accessible]
        out = {
            "gpu_count": len(self._accessible),
            "gpu_names": [gpu.name for gpu in self._accessible],
            "gpu_memory_total_bytes": totals,
        }
        version = _read_text(self._root / "sys" / "module" / "amdgpu" / "version")
        if version:
            out["driver_version"] = version
        return out

    def get_device_uuid(self, index: int) -> str:
        gpu = self._gpus[index]
        return gpu.uuid or gpu.bdf

    def get_visible_uuids(self) -> list[str]:
        return [self._gpus[i].uuid for i in self._visible if self._gpus[i].uuid]

    def sample(self, ts: float) -> list[HwSample]:
        samples: list[HwSample] = []
        for index in self._visible:
            gpu = self._gpus[index]
            coords = {"gpu": index}
            busy = _read_int(gpu.device_dir / "gpu_busy_percent")
            if busy is not None:
                samples.append(HwSample(HW_GPU_UTILIZATION, float(busy), coords, "mean", ("min",)))
            used = _read_int(gpu.device_dir / "mem_info_vram_used")
            if used is not None:
                samples.append(HwSample(HW_GPU_MEMORY_USED_BYTES, float(used), coords, "max"))
            hwmon = _find_hwmon(gpu.device_dir)
            if hwmon is not None:
                power = _read_int(hwmon / "power1_input")
                if power is None:
                    power = _read_int(hwmon / "power1_average")
                if power is not None:
                    samples.append(HwSample(HW_GPU_POWER_WATTS, power / 1e6, coords, "mean"))  # uW
                temps = [temp for path in sorted(hwmon.glob("temp*_input")) if (temp := _read_int(path)) is not None]
                if temps:
                    samples.append(HwSample(HW_GPU_TEMP, max(temps) / 1000.0, coords, "max"))  # m deg C
            if gpu.kfd_gpu_id and self._pid is not None:
                ours = _read_int(self._root / "sys/class/kfd/kfd/proc" / str(self._pid) / f"vram_{gpu.kfd_gpu_id}")
                if ours:
                    samples.append(HwSample(HW_PROCESS_GPU_MEMORY_BYTES, float(ours), coords, "max"))
        return samples

    def close(self) -> None:
        pass  # files are opened per read


# -- sysfs reads ----------------------------------------------------------------
def _find_gpus(root: Path) -> list[AmdGpu]:
    """Every AMD card once, in PCI address order (amd-smi's); `cardN` numbers do not follow it."""
    by_bdf: dict[str, Path] = {}
    drm = root / "sys" / "class" / "drm"
    for card in sorted(drm.glob("card*")) if drm.is_dir() else []:
        if not _CARD.fullmatch(card.name):
            continue  # card0-DP-1 and other connectors
        device = card / "device"
        if _read_int(device / "vendor", base=16) != AMD_VENDOR_ID:
            continue
        bdf = os.path.basename(os.path.realpath(device))
        if _BDF.fullmatch(bdf):
            by_bdf.setdefault(bdf.lower(), device)
    kfd_ids = _load_kfd_gpu_ids(root)
    gpus = []
    for index, bdf in enumerate(sorted(by_bdf)):
        device = by_bdf[bdf]
        pci = root / "sys" / "bus" / "pci" / "devices" / bdf
        unique_id = _read_int(pci / "unique_id", base=16)
        device_id = _read_int(pci / "device", base=16)
        uuid = make_amd_uuid(unique_id, device_id) if unique_id is not None and device_id is not None else ""
        renders = sorted(p.name for p in (device / "drm").glob("renderD*"))
        # KFD's location_id can carry the partition number, so the partition mode file is the reliable sign.
        is_partitioned = (_read_text(device / "current_compute_partition") or "SPX").upper() != "SPX"
        kfd_gpu_id = None if is_partitioned else kfd_ids.get(_to_pci_address(bdf))
        gpus.append(AmdGpu(index, bdf, device, unique_id, uuid, _get_model_name(device, device_id),
                           renders[0] if renders else None, kfd_gpu_id, is_partitioned))  # fmt: skip
    return gpus


def _get_model_name(device: Path, device_id: int | None) -> str:
    """The device-id table first, as probe-node and amd-smi: a driver's `product_name` says "AMD Instinct MI355 OAM"
    where they say "AMD Instinct MI355X" (T19). Then `product_name`, then a generic name."""
    name = get_amd_model_name(device_id) or _read_text(device / "product_name")
    if name:
        return name
    return "AMD GPU" if device_id is None else f"AMD GPU 0x{device_id:04x}"


def _load_kfd_gpu_ids(root: Path) -> dict[tuple[int, int], int]:
    """KFD's gpu_id by PCI address, from topology `properties` (domain, location_id = bus<<8 | dev<<3 | fn).
    An address on two nodes (a partition) maps to none, as probe-node's kfd.go."""
    out: dict[tuple[int, int], int] = {}
    seen: set[tuple[int, int]] = set()
    nodes = root / "sys" / "class" / "kfd" / "kfd" / "topology" / "nodes"
    for node in sorted(nodes.iterdir()) if nodes.is_dir() else []:
        gpu_id = _read_int(node / "gpu_id")
        if not gpu_id:
            continue  # a CPU node
        props = {}
        for line in (_read_text(node / "properties") or "").splitlines():
            fields = line.split()
            if len(fields) == 2 and fields[1].isdigit():
                props[fields[0]] = int(fields[1])
        if "domain" not in props or "location_id" not in props:
            continue
        address = (props["domain"], props["location_id"])
        if address in seen:
            out.pop(address, None)
        else:
            out[address] = gpu_id
        seen.add(address)
    return out


def _to_pci_address(bdf: str) -> tuple[int, int]:
    domain, bus, rest = bdf.split(":")
    device, function = rest.split(".")
    return int(domain, 16), int(bus, 16) << 8 | int(device, 16) << 3 | int(function, 16)


def _find_hwmon(device: Path) -> Path | None:
    found = sorted((device / "hwmon").glob("hwmon*"))
    return found[0] if found else None


def _has_kfd(root: Path) -> bool:
    """`/dev/kfd` is here and its mode allows us. Not opened: an open starts a KFD process context for us."""
    path = root / "dev" / "kfd"
    return path.exists() and os.access(path, os.R_OK | os.W_OK)


def _can_open(path: Path) -> bool:
    """A real read-write open (O1): mode bits alone pass a node the device cgroup or a nodev mount refuses."""
    try:
        os.close(os.open(path, os.O_RDWR | os.O_CLOEXEC))
    except OSError:
        return False
    return True


def _is_host_pid_namespace() -> bool:
    """KFD names host pids; ours is one only in the host's pid namespace (bare metal, a hostPID pod)."""
    try:
        return os.stat("/proc/self/ns/pid").st_ino == _HOST_PID_NS_INODE
    except OSError:
        return False


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text().strip() or None
    except (OSError, UnicodeDecodeError):
        return None


def _read_int(path: Path, base: int = 10) -> int | None:
    text = _read_text(path)
    if text is None:
        return None
    try:
        return int(text, base)
    except ValueError:
        return None
