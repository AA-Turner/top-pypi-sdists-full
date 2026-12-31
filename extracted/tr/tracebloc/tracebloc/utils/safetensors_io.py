"""SafeTensors weight emit — the SDK's tensor-weight serializer.

The SDK uploads a dataset owner's pre-trained weights to the platform; for the
**tensor** framework (PyTorch) that file must be SafeTensors (no code-execution
surface), not pickle. This is the SDK-side **mirror** of the
engine / averaging ``safetensors_io`` — kept byte-compatible by the shared
wire-format spec: a single ``__metadata__`` key holding one canonical JSON
envelope, tensors keyed by name (PyTorch) or by zero-padded index. The SDK
uploads no index-keyed file; that layout stays for the shared golden files.

Non-tensor frameworks (sklearn / XGBoost / LightGBM / CatBoost / lifelines /
sksurv) keep the pickle path on upload. The one non-tensor payload read here is
a lifelines model's coefficients (``tracebloc.downloads.lifelines_weights``).
"""

from __future__ import annotations

import json
import struct
from collections.abc import Collection, Mapping
from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    import numpy as np
    import torch

FORMAT_VERSION = "1"
TRACEBLOC_FORMAT = "weights"

FRAMEWORK_PYTORCH = "pytorch"
FRAMEWORK_TENSORFLOW = "tensorflow"

LAYOUT_NAMED = "named"
LAYOUT_POSITIONAL = "positional-indexed"

# On-disk extension for a SafeTensors weight file.
WEIGHTS_EXTENSION = "safetensors"

# The whole envelope lives under ONE metadata key as canonical JSON — a
# multi-key ``__metadata__`` map serializes to nondeterministic bytes (the
# backing Rust HashMap re-randomizes order per save), which would break the
# cross-repo golden-byte contract.
_ENVELOPE_KEY = "tracebloc"
_RESERVED_TENSOR_KEY = "__metadata__"

# The ``payload_kind`` an envelope without one has: absolute weights. Writers
# omit the default, so their bytes match the engine's and averaging's.
PAYLOAD_WEIGHTS = "weights"


FORMAT_SAFETENSORS = "safetensors"
FORMAT_LEGACY = "legacy"

_MAX_HEADER_BYTES = 100 * 1024 * 1024


def detect_format(head: bytes | None) -> str:
    """Classify a weight payload by its leading bytes: SafeTensors vs legacy.

    A SafeTensors file starts with an 8-byte little-endian header length
    (``0 < n <= 100MB``) followed by a JSON object (``{``); a torch ``.pth`` ZIP
    (``PK\\x03\\x04``) and a pickle (``0x80``) never match. Check order mirrors
    the engine's ``detect_format``: ZIP, then the structural SafeTensors test,
    then the pickle opcode.
    """
    if not head or len(head) < 9:
        return FORMAT_LEGACY
    if head[:4] == b"PK\x03\x04":
        return FORMAT_LEGACY
    # SafeTensors BEFORE the pickle 0x80 check: a SafeTensors header length is
    # an arbitrary little-endian u64, so its first byte can legitimately be
    # 0x80 (e.g. a 0x180-byte header) — which must NOT be mistaken for the
    # pickle PROTO opcode. The (valid length) + '{' at offset 8 signature is
    # specific; a real pickled weight list has ~0x00 at offset 8, never '{'.
    header_len = struct.unpack("<Q", head[:8])[0]
    if 0 < header_len <= _MAX_HEADER_BYTES and head[8:9] == b"{":
        return FORMAT_SAFETENSORS
    return FORMAT_LEGACY


def load_weights_safetensors(path: str) -> dict[str, np.ndarray[Any, Any]]:
    """Deserialize a SafeTensors file (path) -> ``{name: ndarray}``."""
    from safetensors.numpy import load_file  # pyright: ignore[reportUnknownVariableType]

    return cast("dict[str, np.ndarray[Any, Any]]", load_file(path))


def load_weights_with_envelope(path: str) -> tuple[dict[str, Any], Any]:
    """``({name: ndarray}, envelope)`` of a SafeTensors file, parsed by
    ``safetensors`` alone.

    Mirror of the engine's ``load_weights_safetensors`` for a path: the envelope
    is unwrapped from its single key and an absent ``payload_kind`` reads as
    :data:`PAYLOAD_WEIGHTS`. Raises what ``safetensors`` raises for a file that
    is not a SafeTensors container, and ``ValueError`` for an envelope that is
    not JSON.
    """
    from safetensors import safe_open

    with cast(Any, safe_open(path, framework="np")) as handle:
        meta: dict[str, str] = handle.metadata() or {}
        tensors: dict[str, Any] = {key: handle.get_tensor(key) for key in handle.keys()}
    if _ENVELOPE_KEY not in meta:
        return tensors, meta
    envelope: Any = json.loads(meta[_ENVELOPE_KEY])
    if isinstance(envelope, dict):
        fields = cast("dict[str, Any]", envelope)
        fields.setdefault("payload_kind", PAYLOAD_WEIGHTS)
        return tensors, fields
    return tensors, envelope


def read_weights_envelope(path: str) -> Any:
    """Extract the RFC 0004 envelope from a SafeTensors file (path).

    Mirror of the engine's ``_read_metadata``: unwraps the single-key
    envelope back to the flat metadata dict, falling back to the raw
    ``__metadata__`` map for files not written by
    :func:`save_weights_safetensors`. Returns ``{}`` for foreign or
    malformed headers — the envelope is advisory on the read side, so
    this never raises.
    """
    try:
        with open(path, "rb") as f:
            prefix = f.read(8)
            if len(prefix) < 8:
                return {}
            header_len = struct.unpack("<Q", prefix)[0]
            if not 0 < header_len <= _MAX_HEADER_BYTES:
                return {}
            header: Any = json.loads(f.read(header_len))
        meta: Any = header.get(_RESERVED_TENSOR_KEY) or {}
        if _ENVELOPE_KEY in meta:
            return json.loads(meta[_ENVELOPE_KEY])
        return meta
    except (OSError, ValueError):
        return {}


def save_weights_safetensors(
    tensors: Mapping[str, Any],
    *,
    framework: str,
    layout: str,
    producer: str = "sdk",
    extra_metadata: Mapping[str, Any] | None = None,
) -> bytes:
    """Serialize a ``{name: ndarray}`` tensor dict to SafeTensors bytes.

    Arrays are made C-contiguous (SafeTensors requires it). The RFC 0004
    envelope is stored under a single ``__metadata__`` key as canonical JSON so
    identical inputs serialize to identical bytes. ``extra_metadata`` is merged
    into the envelope, as the engine's writer does (a survival payload's schema).
    """
    # Imported on first use: `import tracebloc` reaches this module, and a
    # top-level numpy import would load numpy for every caller.
    import numpy as np
    from safetensors.numpy import save as _st_save

    if _RESERVED_TENSOR_KEY in tensors:
        raise ValueError(
            f"{_RESERVED_TENSOR_KEY!r} is reserved by SafeTensors and cannot be a "
            f"tensor name — the resulting file would fail to load"
        )
    clean = {key: np.ascontiguousarray(value) for key, value in tensors.items()}
    metadata = _envelope_metadata(len(clean), framework, layout, producer, extra_metadata)
    return _st_save(clean, metadata=metadata)


def _envelope_metadata(
    count: int,
    framework: str,
    layout: str,
    producer: str,
    extra_metadata: Mapping[str, Any] | None = None,
) -> dict[str, str]:
    """The ``__metadata__`` map: the RFC 0004 envelope as one canonical JSON value."""
    envelope = {
        "tracebloc_format": TRACEBLOC_FORMAT,
        "format_version": FORMAT_VERSION,
        "framework": framework,
        "layout": layout,
        "tensor_count": str(count),
        "producer": producer,
    }
    if extra_metadata:
        envelope.update(extra_metadata)
    return {_ENVELOPE_KEY: json.dumps(envelope, sort_keys=True, separators=(",", ":"))}


def save_torch_weights_safetensors(
    tensors: Mapping[str, torch.Tensor], *, layout: str, producer: str = "sdk"
) -> bytes:
    """Serialize a ``{name: torch.Tensor}`` dict to SafeTensors bytes, any dtype kept.

    For the dtypes numpy lacks, bfloat16 above all, which
    :func:`save_weights_safetensors` cannot carry. The envelope is the same.
    A tensor that shares storage with an earlier one (tied weights) is copied:
    ``safetensors`` refuses shared storage, and the platform reads every name.
    """
    from safetensors.torch import save as _st_save_torch

    if _RESERVED_TENSOR_KEY in tensors:
        raise ValueError(
            f"{_RESERVED_TENSOR_KEY!r} is reserved by SafeTensors and cannot be a "
            f"tensor name — the resulting file would fail to load"
        )
    clean: dict[str, torch.Tensor] = {}
    storages: set[int] = set()
    for key, value in tensors.items():
        tensor = value.detach().cpu().contiguous()
        if tensor.untyped_storage().data_ptr() in storages:
            tensor = tensor.clone()
        storages.add(tensor.untyped_storage().data_ptr())
        clean[key] = tensor
    metadata = _envelope_metadata(len(clean), FRAMEWORK_PYTORCH, layout, producer)
    return _st_save_torch(clean, metadata=metadata)


def load_torch_safetensors(path: str) -> dict[str, torch.Tensor]:
    """A SafeTensors file (path) -> ``{name: torch.Tensor}``, bfloat16 kept."""
    from safetensors.torch import load_file  # pyright: ignore[reportUnknownVariableType]

    return load_file(path)


def bf16_keys(state: Mapping[str, Any], model: Any = None) -> frozenset[str]:
    """The names of ``state``'s bfloat16 tensors.

    With the ``model`` that ``state`` was loaded into, also the names ``state``
    leaves out because the model ties them to one of those tensors.
    """
    keys = frozenset(
        key for key, value in state.items() if str(getattr(value, "dtype", "")) == "torch.bfloat16"
    )
    if not keys or model is None:
        return keys
    return keys | (tied_names(model.state_dict(), keys) - state.keys())


def _memory(value: Any) -> tuple[Any, ...] | None:
    """What identifies the memory ``value`` views, or None if it holds none yet."""
    import torch
    from torch.nn.parameter import is_lazy

    if not isinstance(value, torch.Tensor) or value.is_meta or is_lazy(value):
        return None
    return (
        value.device,
        value.untyped_storage().data_ptr(),
        value.storage_offset(),
        value.shape,
        value.stride(),
        value.dtype,
    )


def tied_names(state: Mapping[str, Any], names: Collection[str]) -> frozenset[str]:
    """The names in ``state``, other than ``names``, whose tensor is one of theirs.

    Only the very same tensor counts. One that overlaps a named tensor in part
    could hold values the named one does not.
    """
    named = {_memory(state[name]) for name in names if name in state} - {None}
    return frozenset(
        name for name, value in state.items() if name not in names and _memory(value) in named
    )


def refuse_complex(state: Mapping[str, Any]) -> None:
    """Raise ``ValueError`` if ``state`` holds a complex tensor.

    Weights are uploaded as real numbers, and torch drops the imaginary part of
    a complex tensor it casts to real with no more than a warning.
    """
    names = [
        name
        for name, value in state.items()
        if str(getattr(value, "dtype", "")).startswith("torch.complex")
    ]
    if names:
        raise ValueError(
            f"{len(names)} complex weight tensor(s), e.g. {names[:3]}: complex weights "
            f"are not supported, and casting them to real numbers would drop the "
            f"imaginary part. Store the real and imaginary parts as separate real tensors."
        )


def _upload_dtype(value: torch.Tensor) -> torch.Tensor:
    """``value`` as float32, or unchanged if it holds integers, which float32 would round."""
    import torch

    if value.is_floating_point() or value.dtype == torch.bool:
        return value.float()
    return value


def emit_torch_state(
    state: Mapping[str, torch.Tensor], keep_bf16: frozenset[str] = frozenset()
) -> bytes:
    """A PyTorch ``state_dict`` as upload SafeTensors bytes, named layout.

    Every tensor is written as float32 except integers, which keep their dtype,
    and those named in ``keep_bf16``, which are written as bfloat16: weights
    shipped in bf16 because in fp32 they are over the weights cap stay under it.
    A complex tensor raises ``ValueError``.
    """
    refuse_complex(state)
    if not keep_bf16:
        tensors = {name: _upload_dtype(value.cpu()).numpy() for name, value in state.items()}
        return save_weights_safetensors(
            tensors, framework=FRAMEWORK_PYTORCH, layout=LAYOUT_NAMED
        )
    import torch

    cast = {
        name: value.to(torch.bfloat16) if name in keep_bf16 else _upload_dtype(value)
        for name, value in state.items()
    }
    return save_torch_weights_safetensors(cast, layout=LAYOUT_NAMED)
