"""A queue's user-facing values, and the spelling of its resource and accelerator caps.

Shared by ``remote.Queue`` and the ``flyte create/get/update queue`` commands,
which offer the values as choices when they are defined: nothing here imports
``flyteplugins.union.remote``.
"""

from __future__ import annotations

import functools
import re
from typing import Mapping, get_args

from flyteidl2.core import tasks_pb2 as _tasks_pb2

PRIORITY_VALUES = ("min", "medium", "max")
STATUS_VALUES = ("active", "draining", "drained", "deleting", "deleted")
SCHEDULING_VALUES = ("strict_fifo", "greedy_capacity")

# The closed set of resource names a queue cap may carry — the dimensions the
# leasor actually accounts for. Mirrors `queueMaxResourceNames` in the cluster
# service: anything else (STORAGE included) is rejected there because a cap on
# it would be silently unenforced. GPUs are not capped here: a queue caps them
# per accelerator type through max_accelerators only.
MAX_RESOURCE_NAMES = ("cpu", "memory", "ephemeral_storage")

# A queue with no scheduling policy. The default queue and a cluster's co-named
# queue are created this way by the server; the leasor orders such a queue by
# the fairness field (project round-robin) and skips an action that does not
# fit, rather than in enqueue order. Not a value Queue.create/update accept.
SCHEDULING_UNSPECIFIED = "unspecified"


def normalize_resource_name(value: str) -> str:
    """Canonical lower-case form of a queue-cap resource name, or ValueError.

    Accepts any case and ``-``/``_`` interchangeably (``CPU``,
    ``ephemeral-storage``). Only the three enforceable names pass; ``gpu`` is
    refused with a pointer to ``max_accelerators``.
    """
    v = str(value).strip().lower().replace("-", "_")
    if v == "gpu":
        raise ValueError(
            "Invalid max_resources name 'gpu': GPUs are capped per accelerator type with "
            "max_accelerators (for example T4=2), not as a total"
        )
    if v not in MAX_RESOURCE_NAMES:
        raise ValueError(
            f"Invalid max_resources name '{value}': not an enforceable queue resource. "
            f"Must be one of: {', '.join(MAX_RESOURCE_NAMES)}"
        )
    return v


def format_max_resources(max_resources: Mapping[str, str]) -> str:
    """One-line ``name=quantity, ...`` rendering for tables; "" when uncapped."""
    return ", ".join(f"{k}={v}" for k, v in max_resources.items())


# --- Accelerator caps (QueueSpec.max_accelerators) -------------------------
#
# A cap is keyed by an accelerator *selector*: class + device caps one model
# across its partitions, and a partition size one MIG/TPU slice size. The
# NVIDIA class alone (nvidia_gpu, no device) caps the GPUs requested without a
# device: it does not limit requests that name one, and the server accepts a
# class-only cap for NVIDIA only. When a default GPU type is set in Settings,
# the leasor treats an untyped request as that type, so it counts against that
# type's cap instead. When the scheduler assigns an untyped GPU a device
# (resource-aware scheduling), it counts against that device's cap too. The wire
# form is a cluster.AcceleratorCapacity carrying a GPUAccelerator whose
# partitioning is always declared (unpartitioned when no partition is named);
# users type shorthand. GPUs are capped only this way — there is no total GPU cap.

_CLASS_ENUM = _tasks_pb2.GPUAccelerator.DeviceClass

# Canonical class token (the leasor's spelling, also its metric label) and the
# shorthands accepted for it.
_CLASS_TOKENS: dict[str, _tasks_pb2.GPUAccelerator.DeviceClass] = {
    "nvidia_gpu": _CLASS_ENUM.NVIDIA_GPU,
    "google_tpu": _CLASS_ENUM.GOOGLE_TPU,
    "amazon_neuron": _CLASS_ENUM.AMAZON_NEURON,
    "amd_gpu": _CLASS_ENUM.AMD_GPU,
    "habana_gaudi": _CLASS_ENUM.HABANA_GAUDI,
}
_CLASS_ALIASES: dict[str, str] = {
    "gpu": "nvidia_gpu",
    "nvidia": "nvidia_gpu",
    "tpu": "google_tpu",
    "neuron": "amazon_neuron",
    "amd": "amd_gpu",
    "gaudi": "habana_gaudi",
}
_CLASS_NAME_BY_ENUM: dict[int, str] = {v: k for k, v in _CLASS_TOKENS.items()}
# The SDK's device-class names (flyte._resources.DeviceClass) to the wire enum.
_SDK_CLASS_TO_ENUM: dict[str, _tasks_pb2.GPUAccelerator.DeviceClass] = {
    "GPU": _CLASS_ENUM.NVIDIA_GPU,
    "TPU": _CLASS_ENUM.GOOGLE_TPU,
    "NEURON": _CLASS_ENUM.AMAZON_NEURON,
    "AMD_GPU": _CLASS_ENUM.AMD_GPU,
    "HABANA_GAUDI": _CLASS_ENUM.HABANA_GAUDI,
}

# Canonical accelerator names: flyteidl2.core.AcceleratorModel's
# accelerator_name strings (flyteorg/flyte#8078), the one list the server,
# the settings service and the dataplane key against — `<vendor>-<model>
# [-<memory>][-<variant>]`, lower case. A cap names its device by one of
# these; nothing else is written. The enum is numbered in blocks of 100 per
# DeviceClass (NVIDIA 1-99, TPU 100+, Neuron 200+, AMD 300+, Gaudi 400+,
# Apple Silicon 500+).
_MODEL_BLOCK_CLASS: dict[int, _tasks_pb2.GPUAccelerator.DeviceClass] = {
    0: _CLASS_ENUM.NVIDIA_GPU,
    1: _CLASS_ENUM.GOOGLE_TPU,
    2: _CLASS_ENUM.AMAZON_NEURON,
    3: _CLASS_ENUM.AMD_GPU,
    4: _CLASS_ENUM.HABANA_GAUDI,
}
# Apple Silicon arrived in flyteidl2 2.0.52; an older one has neither the
# class nor any 500+ model.
if "APPLE_SILICON" in _CLASS_ENUM.keys():
    _MODEL_BLOCK_CLASS[5] = _CLASS_ENUM.Value("APPLE_SILICON")
# A block this version does not know (a device class added to flyteidl2 later)
# is left out rather than failing the import.
CANONICAL_ACCELERATORS: dict[str, _tasks_pb2.GPUAccelerator.DeviceClass] = {
    value.GetOptions().Extensions[_tasks_pb2.accelerator_name]: _MODEL_BLOCK_CLASS[value.number // 100]
    for value in _tasks_pb2.AcceleratorModel.DESCRIPTOR.values
    if value.number != _tasks_pb2.ACCELERATOR_MODEL_UNSPECIFIED and value.number // 100 in _MODEL_BLOCK_CLASS
}
# The enum value each canonical name belongs to, set on the cap beside the
# device string (GPUAccelerator.accelerator_model).
_ACCELERATOR_MODEL: dict[str, int] = {
    value.GetOptions().Extensions[_tasks_pb2.accelerator_name]: value.number
    for value in _tasks_pb2.AcceleratorModel.DESCRIPTOR.values
    if value.number != _tasks_pb2.ACCELERATOR_MODEL_UNSPECIFIED
}

# The vendor prefix a canonical name carries, per SDK device class: the task
# shorthand `A100 80G` of class GPU is `nvidia-a100-80gb`.
_SDK_CLASS_PREFIX: dict[str, str] = {
    "GPU": "nvidia-",
    "TPU": "google-tpu-",
    "NEURON": "aws-",
    "AMD_GPU": "amd-",
    "HABANA_GAUDI": "habana-",
}


# Every spelling that stands for a canonical accelerator -> that name: the
# task shorthand users write (`T4`, `A100 80G`, `V5E`), the device string an
# SDK puts on the wire for it (`nvidia-tesla-t4`, `tpu-v5-lite-podslice`), and
# the canonical name itself. Lower-cased keys. Built from the SDK's own tables,
# so a cap typed the way a task is written resolves to the name it stands for.
# Built on first use: the SDK's device map is costly to import, and the CLI
# imports this module at startup.
@functools.cache
def _legacy_to_canonical() -> dict[str, str]:
    from flyte._internal.runtime.resources_serde import ACCELERATOR_DEVICE_MAP
    from flyte._resources import _DeviceClassType

    table: dict[str, str] = {name: name for name in CANONICAL_ACCELERATORS}
    for literal, sdk_class in _DeviceClassType.items():
        for value in get_args(literal):
            dev = str(value)
            candidate = _SDK_CLASS_PREFIX[sdk_class] + re.sub(r"(\d+)g$", r"\1gb", dev.lower().replace(" ", "-"))
            if candidate in CANONICAL_ACCELERATORS:
                table[dev.lower()] = candidate
                table[ACCELERATOR_DEVICE_MAP.get(dev, dev).lower()] = candidate
    for dev, wire in ACCELERATOR_DEVICE_MAP.items():
        # Wire spellings with no SDK shorthand today (nvidia-tesla-k80 for K80).
        candidate = wire.lower().replace("nvidia-tesla-", "nvidia-")
        if candidate in CANONICAL_ACCELERATORS:
            table.setdefault(wire.lower(), candidate)
            table.setdefault(dev.lower(), candidate)
    return table


def canonical_accelerator(device: str) -> str | None:
    """The canonical name a device spelling stands for (``T4``,
    ``nvidia-tesla-t4`` and ``nvidia-t4`` are all ``nvidia-t4``), or None when
    it is not one of the canonical accelerators."""
    return _legacy_to_canonical().get(str(device).strip().lower())


ACCELERATOR_OTHER = "other"


def _bad_selector(text: str, why: str) -> ValueError:
    return ValueError(
        f"Invalid max_accelerators selector '{text}': {why}. Name a device by its canonical name "
        f"(nvidia-t4, nvidia-a100-80gb, google-tpu-v5e, ...; the task shorthand T4, A100, V5E is "
        f"accepted and resolved to it), optionally with a partition (nvidia-a100/1g.5gb), or nvidia_gpu "
        f"(also gpu) alone to cap the GPUs requested without a device. Canonical names: "
        f"{', '.join(CANONICAL_ACCELERATORS)}."
    )


def parse_accelerator_selector(text: str) -> _tasks_pb2.GPUAccelerator:
    """Turn a selector the user typed into the GPUAccelerator a cap carries.

    Accepted forms: ``CLASS``, ``DEVICE``, ``DEVICE/PARTITION``, ``CLASS/DEVICE``
    and ``CLASS/DEVICE/PARTITION``. ``CLASS`` alone must be ``nvidia_gpu``: it
    caps the GPUs requested without a device, and the server accepts a cap
    without a device for NVIDIA only.
    ``DEVICE`` must stand for one of the canonical accelerators
    (``CANONICAL_ACCELERATORS``): the canonical name itself (``nvidia-t4``), or
    the task shorthand / an SDK's wire spelling of it (``T4``,
    ``nvidia-tesla-t4``), case-insensitive — the cap always carries the
    canonical name. ``CLASS`` is ``nvidia_gpu``, ``google_tpu``,
    ``amazon_neuron``, ``amd_gpu`` or ``habana_gaudi`` (``gpu``, ``tpu``,
    ``neuron``, ``amd``, ``gaudi`` are accepted); given with a device it must
    be that device's class.
    """
    raw = str(text).strip()
    parts = [p.strip() for p in raw.split("/")]
    if not raw or any(p == "" for p in parts) or len(parts) > 3:
        raise _bad_selector(text, "expected CLASS, DEVICE, DEVICE/PARTITION or CLASS/DEVICE[/PARTITION]")
    class_token = _CLASS_ALIASES.get(parts[0].lower(), parts[0].lower())
    if class_token in _CLASS_TOKENS:
        class_enum = _CLASS_TOKENS[class_token]
        rest = parts[1:]
        if not rest:
            if class_enum != _CLASS_ENUM.NVIDIA_GPU:
                raise _bad_selector(text, "a cap without a device is supported for NVIDIA GPUs only; name the device")
            # The cluster service requires every cap to declare its partitioning
            # (validateQueueMaxAccelerators), the class-only entry included.
            return _tasks_pb2.GPUAccelerator(device_class=class_enum, unpartitioned=True)
        device_text, partition = rest[0], (rest[1] if len(rest) > 1 else "")
    else:
        if len(parts) > 2:
            raise _bad_selector(text, f"'{parts[0]}' is not an accelerator class")
        class_enum = None
        device_text, partition = parts[0], (parts[1] if len(parts) > 1 else "")
    device = canonical_accelerator(device_text)
    if device is None:
        raise _bad_selector(text, f"'{device_text}' is not a canonical accelerator or a spelling of one")
    device_class = CANONICAL_ACCELERATORS[device]
    if class_enum is not None and class_enum != device_class:
        raise _bad_selector(
            text, f"{device} is a {_CLASS_NAME_BY_ENUM.get(device_class, str(device_class))} device, not {class_token}"
        )
    acc = _tasks_pb2.GPUAccelerator(
        device_class=device_class, device=device, accelerator_model=_ACCELERATOR_MODEL[device]
    )
    if partition:
        acc.partition_size = partition
    else:
        # The wire requires the partitioning to be declared; for a cap,
        # unpartitioned means every partition size of the device.
        acc.unpartitioned = True
    return acc


def format_accelerator_selector(acc: _tasks_pb2.GPUAccelerator) -> str:
    """Canonical ``class[/device[/partition]]`` spelling of a cap's accelerator, the
    device by its canonical name; round-trips through ``parse_accelerator_selector``."""
    out = _CLASS_NAME_BY_ENUM.get(acc.device_class, str(acc.device_class))
    if acc.device:
        # A cap written before the canonical names (nvidia-tesla-t4) reads back
        # as the name it stands for; a device with none is shown as stored.
        out += "/" + (canonical_accelerator(acc.device) or acc.device)
    if acc.HasField("partition_size") and acc.partition_size:
        out += "/" + acc.partition_size
    return out


def format_max_accelerators(max_accelerators: Mapping[str, int]) -> str:
    """One-line ``selector=count, ...`` rendering for tables; "" when uncapped."""
    return ", ".join(f"{k}={v}" for k, v in max_accelerators.items())
