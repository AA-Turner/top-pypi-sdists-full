"""AMD GPU model names by PCI device id: read by the SDK (`sdk/hardware/resources/amd.py`, sysfs) and the CLI's
Kubernetes node reads (`shared/compute_connect/gpu_node.py`, the `amd.com/gpu.device-id` label). Public: the SDK
ships it. probe-node's `internal/gpu/amdarch` holds the same table (tests/shared/compute_connect/test_gpu_node.py
compares them)."""

from __future__ import annotations

#: amd-smi's names; ids from AMD's pci.ids entries.
AMD_MODEL_BY_DEVICE_ID = {
    0x74A1: "AMD Instinct MI300X",
    0x74A5: "AMD Instinct MI325X",
    0x75A0: "AMD Instinct MI350X",
    0x75A3: "AMD Instinct MI355X",
}


def get_amd_model_name(device_id: int | None) -> str | None:
    """amd-smi's name for a PCI device id; None for an id the table does not hold."""
    return AMD_MODEL_BY_DEVICE_ID.get(device_id) if device_id is not None else None


def parse_device_id(text: str | None) -> int | None:
    """`75a3`, `0x75A3` (a label's or sysfs' spelling) -> 0x75A3; None when it is not hex."""
    value = (text or "").strip().lower().removeprefix("0x")
    if not value or len(value) > 4 or any(char not in "0123456789abcdef" for char in value):
        return None
    return int(value, 16)
