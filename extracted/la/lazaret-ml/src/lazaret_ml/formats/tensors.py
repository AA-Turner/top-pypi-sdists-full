"""Tensors read from weight files, hashed, and written as safetensors. Runs in the worker.

A tensor's hash is the SHA256 of its data in C order, little-endian. Before and after a
rebuild the name, dtype, shape and hash of every tensor must be the same.

Readers parse strictly and never run anything from the file:

- :func:`read_safetensors` uses the header checks in :mod:`lazaret_ml.formats.headers`.
- :func:`read_torch` reads a PyTorch checkpoint, zip or legacy (from before torch 1.6),
  with an unpickler that only knows the handful of functions PyTorch uses to rebuild
  tensors. Any other global, storage views, bytes after the last storage, or anything
  but a flat mapping of names to tensors is an error. The one exception is training state
  under a well-known name, such as ``optimizer`` or ``step``: it is left out and reported.
"""

from __future__ import annotations

import hashlib
import io
import json
import math
import pickle
import struct
import zipfile
from collections import OrderedDict
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

import numpy as np

from lazaret_ml.formats import headers

MAX_DIMS = 32
MAX_PICKLE_BYTES = 256 * 1024 * 1024
# Header padding: safetensors writers pad the JSON header to a multiple of 8 bytes.
ALIGN = 8

# PyTorch storage classes and the safetensors dtype they hold.
STORAGES = {
    "FloatStorage": "F32",
    "HalfStorage": "F16",
    "BFloat16Storage": "BF16",
    "DoubleStorage": "F64",
    "LongStorage": "I64",
    "IntStorage": "I32",
    "ShortStorage": "I16",
    "CharStorage": "I8",
    "ByteStorage": "U8",
    "BoolStorage": "BOOL",
    "Float8_e5m2Storage": "F8_E5M2",
    "Float8_e4m3fnStorage": "F8_E4M3",
}
ITEM_BYTES = {
    "F32": 4,
    "F16": 2,
    "BF16": 2,
    "F64": 8,
    "I64": 8,
    "I32": 4,
    "I16": 2,
    "I8": 1,
    "U8": 1,
    "BOOL": 1,
    "F8_E5M2": 1,
    "F8_E4M3": 1,
}
# What training scripts save next to the weights. Only these names may hold something other
# than a tensor: any other name could be weights in a layout this reader does not know.
TRAINING_STATE = frozenset(
    {
        "optimizer",
        "optimizer_state_dict",
        "optimizer_states",
        "scheduler",
        "scheduler_state_dict",
        "lr_scheduler",
        "lr_schedulers",
        "scaler",
        "grad_scaler",
        "epoch",
        "step",
        "global_step",
        "iteration",
        "loss",
        "best_loss",
    }
)
# numpy types used only to move bytes around: same item size, no arithmetic.
_MOVER = {1: np.uint8, 2: np.uint16, 4: np.uint32, 8: np.uint64}


class TensorError(Exception):
    """A weight file is malformed, or holds something other than plain tensors."""


@dataclass(frozen=True)
class TensorHash:
    dtype: str
    shape: tuple[int, ...]
    sha256: str

    def as_list(self) -> list[Any]:
        return [self.dtype, list(self.shape), self.sha256]


@dataclass(frozen=True)
class Extras:
    """Training state left out of a checkpoint."""

    names: list[str]
    tensors: int  # tensors inside it, such as an optimizer's averages
    text: int  # characters of text inside it


def tensor_hash(dtype: str, shape: tuple[int, ...], data: bytes) -> TensorHash:
    return TensorHash(dtype, shape, hashlib.sha256(data).hexdigest())


# -- safetensors ---------------------------------------------------------------------


def read_safetensors(
    path: Path,
) -> tuple[dict[str, str], Iterator[tuple[str, str, tuple[int, ...], bytes]]]:
    """Check a safetensors file strictly; return its metadata and its tensors in name order."""
    header, data_size = headers.read_header(path)
    errors: list[str] = []
    entries = dict(header)
    metadata = entries.get("__metadata__") or {}
    names = headers.check_header(entries, data_size, errors)
    if errors:
        raise TensorError("; ".join(errors[: headers.MAX_ERRORS]))
    for name in names:
        dtype = entries[name]["dtype"]
        if dtype not in ITEM_BYTES:
            raise TensorError(f"{name[:100]}: dtype {dtype} is not supported for rebuild yet")
    start = path.stat().st_size - data_size

    def tensors() -> Iterator[tuple[str, str, tuple[int, ...], bytes]]:
        with path.open("rb") as handle:
            for name in sorted(names):
                entry = entries[name]
                begin, end = entry["data_offsets"]
                handle.seek(start + begin)
                data = handle.read(end - begin)
                if len(data) != end - begin:
                    raise TensorError(f"{name[:100]}: file ends inside the tensor")
                yield name, entry["dtype"], tuple(entry["shape"]), data

    return dict(metadata), tensors()


def write_safetensors_from(
    path: Path,
    layout: Sequence[tuple[str, str, tuple[int, ...], int]],
    tensors: Iterator[tuple[str, str, tuple[int, ...], bytes]],
    metadata: dict[str, str] | None = None,
) -> dict[str, TensorHash]:
    """Write a safetensors file whose layout (name, dtype, shape, byte length) is known
    up front, streaming the data one tensor at a time in name order."""
    planned = sorted(layout, key=lambda item: item[0])
    header: dict[str, Any] = {}
    if metadata:
        header["__metadata__"] = dict(sorted(metadata.items()))
    offset = 0
    for name, dtype, shape, length in planned:
        if name in header or name == "__metadata__":
            raise TensorError(f"duplicate tensor name {name[:100]!r}")
        header[name] = {
            "dtype": dtype,
            "shape": list(shape),
            "data_offsets": [offset, offset + length],
        }
        offset += length
    raw = json.dumps(header, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    raw += b" " * (-(len(raw) + 8) % ALIGN)

    hashes: dict[str, TensorHash] = {}
    expected = iter(planned)
    with path.open("xb") as out:
        out.write(struct.pack("<Q", len(raw)))
        out.write(raw)
        for name, dtype, shape, data in tensors:
            want = next(expected, None)
            if want is None or want[:3] != (name, dtype, shape) or want[3] != len(data):
                raise TensorError(f"{name[:100]}: does not match the planned layout")
            out.write(data)
            hashes[name] = tensor_hash(dtype, shape, data)
    if next(expected, None) is not None:
        raise TensorError("fewer tensors than planned")
    return hashes


# -- PyTorch checkpoints ---------------------------------------------------------------


class _Sealed:
    """Pickle's BUILD opcode may not change these objects after they are checked."""

    __slots__ = ()

    def __setstate__(self, state: object) -> None:
        raise TensorError("checkpoint tries to change an object's state")


class _Storage(_Sealed):
    __slots__ = ("dtype", "key", "numel")

    def __init__(self, dtype: str, key: str, numel: int) -> None:
        self.dtype = dtype
        self.key = key
        self.numel = numel


class _StorageType(_Sealed):
    __slots__ = ("dtype",)

    def __init__(self, dtype: str) -> None:
        self.dtype = dtype


class _Tensor(_Sealed):
    __slots__ = ("offset", "shape", "storage", "stride")

    def __init__(
        self, storage: _Storage, offset: int, shape: tuple[int, ...], stride: tuple[int, ...]
    ) -> None:
        self.storage = storage
        self.offset = offset
        self.shape = shape
        self.stride = stride


def _ints(value: object, what: str) -> tuple[int, ...]:
    if not isinstance(value, tuple | list) or len(value) > MAX_DIMS:
        raise TensorError(f"{what} is not a short tuple")
    if not all(type(v) is int and v >= 0 for v in value):
        raise TensorError(f"{what} holds something other than non-negative integers")
    return tuple(value)


def _rebuild_tensor(
    storage: object, offset: object, size: object, stride: object, *rest: object
) -> _Tensor:
    if not isinstance(storage, _Storage):
        raise TensorError("tensor is not backed by a storage")
    if type(offset) is not int or offset < 0:
        raise TensorError("tensor offset is not a non-negative integer")
    shape, strides = _ints(size, "tensor size"), _ints(stride, "tensor stride")
    if len(shape) != len(strides):
        raise TensorError("tensor size and stride differ in length")
    # requires_grad, backward hooks and metadata: allowed only when empty.
    for extra in rest:
        if extra not in (None, False, True) and not (isinstance(extra, dict) and not extra):
            raise TensorError("tensor carries hooks or metadata")
    return _Tensor(storage, offset, shape, strides)


def _rebuild_parameter(
    data: object, requires_grad: object = False, hooks: object = None, *rest: object
) -> _Tensor:
    if not isinstance(data, _Tensor):
        raise TensorError("parameter does not wrap a tensor")
    if hooks not in (None,) and not (isinstance(hooks, dict) and not hooks):
        raise TensorError("parameter carries hooks")
    if rest and not all(isinstance(r, dict) and not r for r in rest):
        raise TensorError("parameter carries state")
    return data


class _TensorClass(_Sealed):
    """Stands in for torch.Tensor and torch.nn.Parameter in _rebuild_from_type_v2."""

    __slots__ = ()


def _rebuild_from_type(func: object, kind: object, args: object, state: object) -> _Tensor:
    if func not in (_rebuild_tensor, _rebuild_parameter) or kind is not _TensorClass:
        raise TensorError("tensor of an unknown type")
    if not isinstance(args, tuple):
        raise TensorError("tensor arguments are not a tuple")
    if state and not (isinstance(state, dict) and not state):
        raise TensorError("tensor carries state")
    return func(*args)


_GLOBALS: dict[tuple[str, str], object] = {
    ("torch._utils", "_rebuild_tensor_v2"): _rebuild_tensor,
    ("torch._utils", "_rebuild_tensor"): _rebuild_tensor,
    ("torch._utils", "_rebuild_parameter"): _rebuild_parameter,
    ("torch._tensor", "_rebuild_from_type_v2"): _rebuild_from_type,
    ("torch", "Tensor"): _TensorClass,
    ("torch.nn.parameter", "Parameter"): _TensorClass,
    ("collections", "OrderedDict"): OrderedDict,
    **{("torch", name): _StorageType(dtype) for name, dtype in STORAGES.items()},
}


class _Unpickler(pickle.Unpickler):
    def find_class(self, module: str, name: str) -> Any:  # noqa: ANN401
        found = _GLOBALS.get((module, name))
        if found is None:
            raise TensorError(f"checkpoint uses {module[:60]}.{name[:60]}, which is not allowed")
        return found

    def persistent_load(self, pid: Any) -> _Storage:  # noqa: ANN401
        if not (isinstance(pid, tuple) and len(pid) == 5 and pid[0] == "storage"):
            raise TensorError("checkpoint has an unknown persistent reference")
        _, kind, key, _location, numel = pid
        if not isinstance(kind, _StorageType):
            raise TensorError("storage of an unknown type")
        if not isinstance(key, str) or not key.isdigit() or len(key) > 20:
            raise TensorError("storage key is not a number")
        if type(numel) is not int or numel < 0:
            raise TensorError("storage size is not a non-negative integer")
        return _Storage(kind.dtype, key, numel)


def _archive(zf: zipfile.ZipFile) -> str:
    names = zf.namelist()
    if len(names) != len(set(names)):
        raise TensorError("checkpoint archive has duplicate entries")
    pickles = [n for n in names if PurePosixPath(n).name == "data.pkl" and n.count("/") == 1]
    if len(pickles) != 1:
        raise TensorError("checkpoint archive must hold exactly one <name>/data.pkl")
    prefix = pickles[0].split("/", 1)[0]
    order = f"{prefix}/byteorder"
    if order in names and zf.read(order).strip() not in {b"little", b""}:
        raise TensorError("big-endian checkpoints are not supported")
    return prefix


def read_torch(
    path: Path,
) -> tuple[
    list[tuple[str, str, tuple[int, ...], int]],
    Callable[[], Iterator[tuple[str, str, tuple[int, ...], bytes]]],
    Extras,
]:
    """Parse a PyTorch checkpoint, zip or legacy. Returns the layout (name, dtype, shape,
    byte length), a function that yields each tensor's contiguous data in name order, and
    the training state that was left out."""
    with path.open("rb") as handle:  # a missing or unreadable file is an OSError
        start = handle.read(2)
    if zipfile.is_zipfile(path):
        return _read_zip(path)
    if start == b"\x80\x02":
        return _read_legacy(path)
    raise TensorError("not a PyTorch checkpoint (zip or legacy format)")


def _training_state(name: str, value: object) -> tuple[list[_Tensor], int]:
    """The tensors and the amount of text in training state. Only plain values are allowed."""
    tensors: list[_Tensor] = []
    text = 0
    seen: set[int] = set()
    todo = [value]
    while todo:
        item = todo.pop()
        if item is None or isinstance(item, bool | int | float):
            continue
        if isinstance(item, str):
            text += len(item)
            continue
        if id(item) in seen:  # shared or circular
            continue
        seen.add(id(item))
        if isinstance(item, _Tensor):
            tensors.append(item)
        elif isinstance(item, dict):
            todo.extend(item.keys())
            todo.extend(item.values())
        elif isinstance(item, list | tuple):
            todo.extend(item)
        else:
            raise TensorError(f"{name}: training state holds something other than plain values")
    return tensors, text


def _layout(
    state: object,
) -> tuple[
    dict[str, _Tensor],
    dict[str, _Storage],
    list[tuple[str, str, tuple[int, ...], int]],
    Extras,
]:
    if not isinstance(state, dict) or not state:
        raise TensorError("checkpoint is not a mapping of tensor names to tensors")
    storages: dict[str, _Storage] = {}
    layout = []

    def check(name: str, tensor: _Tensor) -> None:
        _check_bounds(name, tensor)
        seen = storages.setdefault(tensor.storage.key, tensor.storage)
        if seen.dtype != tensor.storage.dtype or seen.numel != tensor.storage.numel:
            raise TensorError(f"{name[:100]}: storage {tensor.storage.key} is described two ways")

    kept: dict[str, _Tensor] = {}
    dropped: list[str] = []
    dropped_tensors = dropped_text = 0
    for name, tensor in state.items():
        if isinstance(name, str) and name in TRAINING_STATE and not isinstance(tensor, _Tensor):
            inside, text = _training_state(name, tensor)
            for extra in inside:
                check(name, extra)
            dropped.append(name)
            dropped_tensors += len(inside)
            dropped_text += text
            continue
        if not isinstance(name, str) or not isinstance(tensor, _Tensor):
            raise TensorError(f"{str(name)[:100]}: is not a tensor")
        check(name, tensor)
        kept[name] = tensor
        item = ITEM_BYTES[tensor.storage.dtype]
        layout.append((name, tensor.storage.dtype, tensor.shape, math.prod(tensor.shape) * item))
    if not kept:
        raise TensorError("checkpoint holds training state but no weights")
    return kept, storages, layout, Extras(dropped, dropped_tensors, dropped_text)


def _zip_layout(
    zf: zipfile.ZipFile,
) -> tuple[
    str,
    dict[str, _Tensor],
    dict[str, _Storage],
    list[tuple[str, str, tuple[int, ...], int]],
    Extras,
]:
    prefix = _archive(zf)
    info = zf.getinfo(f"{prefix}/data.pkl")
    if info.file_size > MAX_PICKLE_BYTES:
        raise TensorError("data.pkl is too large")
    state = _unpickle(_Unpickler(io.BytesIO(zf.read(info))), "data.pkl")
    tensors, storages, layout, extras = _layout(state)
    for key, storage in storages.items():
        try:
            size = zf.getinfo(f"{prefix}/data/{key}").file_size
        except KeyError:
            raise TensorError(f"storage {key} is missing from the archive") from None
        if size != storage.numel * ITEM_BYTES[storage.dtype]:
            raise TensorError(f"storage {key} holds {size} bytes, not {storage.numel} items")
    return prefix, tensors, storages, layout, extras


def storage_members(path: Path) -> set[str]:
    """The archive entries that ``data.pkl`` uses as tensor numbers, and as nothing else."""
    with zipfile.ZipFile(path) as zf:
        prefix, _, storages, _, _ = _zip_layout(zf)
    return {f"{prefix}/data/{key}" for key in storages}


def _read_zip(
    path: Path,
) -> tuple[
    list[tuple[str, str, tuple[int, ...], int]],
    Callable[[], Iterator[tuple[str, str, tuple[int, ...], bytes]]],
    Extras,
]:
    with zipfile.ZipFile(path) as zf:
        prefix, tensors, _, layout, extras = _zip_layout(zf)

    def data() -> Iterator[tuple[str, str, tuple[int, ...], bytes]]:
        cache: tuple[str, bytes] | None = None
        with zipfile.ZipFile(path) as zf:
            for name in sorted(tensors):
                tensor = tensors[name]
                key = tensor.storage.key
                if cache is None or cache[0] != key:
                    payload = zf.read(f"{prefix}/data/{key}")
                    expected = tensor.storage.numel * ITEM_BYTES[tensor.storage.dtype]
                    if len(payload) != expected:
                        raise TensorError(f"storage {key} changed size while reading the archive")
                    cache = (key, payload)
                yield name, tensor.storage.dtype, tensor.shape, _contiguous(tensor, cache[1])

    return layout, data, extras


# The legacy format (torch.save before 1.6, or with _use_new_zipfile_serialization=False)
# is five pickles in a row: a magic number, the protocol version, a dict describing the
# machine, the state dict, and the list of storage keys. Then each storage in that order:
# its element count as a little-endian int64, followed by its bytes.
LEGACY_MAGIC = 0x1950A86A20F9469CFC6C
LEGACY_PROTOCOL = 1001


class _Bounded(io.RawIOBase):
    """A window on a file that stops a pickle from reading more than ``limit`` bytes."""

    def __init__(self, handle: io.BufferedReader, limit: int) -> None:
        self.handle = handle
        self.left = limit

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: Any) -> int:  # noqa: ANN401 - a writable buffer
        if self.left <= 0:
            raise TensorError("a pickle in the checkpoint is too large")
        view = memoryview(buffer)[: self.left]
        count = self.handle.readinto(view)
        self.left -= count
        return count


class _PlainUnpickler(pickle.Unpickler):
    """For the pickles around the state dict: plain values only."""

    def find_class(self, module: str, name: str) -> Any:  # noqa: ANN401
        raise TensorError(f"checkpoint header uses {module[:60]}.{name[:60]}, which is not allowed")

    def persistent_load(self, pid: Any) -> Any:  # noqa: ANN401
        raise TensorError("checkpoint header has a persistent reference")


class _LegacyUnpickler(_Unpickler):
    def persistent_load(self, pid: Any) -> _Storage:  # noqa: ANN401
        if not (isinstance(pid, tuple) and len(pid) == 6 and pid[0] == "storage"):
            raise TensorError("checkpoint has an unknown persistent reference")
        if pid[5] is not None:
            raise TensorError("storage views are not supported")
        return super().persistent_load(pid[:5])


def _unpickle(unpickler: pickle.Unpickler, what: str) -> object:
    try:
        return unpickler.load()
    except TensorError:
        raise
    except Exception as exc:  # any unpickling problem means a malformed file
        raise TensorError(f"cannot read {what}: {type(exc).__name__}") from None


def _read_legacy(
    path: Path,
) -> tuple[
    list[tuple[str, str, tuple[int, ...], int]],
    Callable[[], Iterator[tuple[str, str, tuple[int, ...], bytes]]],
    Extras,
]:
    offsets: dict[str, int] = {}
    with path.open("rb") as handle:

        def plain(what: str) -> object:
            stream = _Bounded(handle, MAX_PICKLE_BYTES)
            return _unpickle(_PlainUnpickler(stream), what)

        if plain("the magic number") != LEGACY_MAGIC:
            raise TensorError("not a PyTorch checkpoint (wrong magic number)")
        if plain("the protocol version") != LEGACY_PROTOCOL:
            raise TensorError("unknown legacy checkpoint protocol version")
        info = plain("the system info")
        if not isinstance(info, dict) or info.get("little_endian") is not True:
            raise TensorError("big-endian checkpoints are not supported")
        stream = _Bounded(handle, MAX_PICKLE_BYTES)
        state = _unpickle(_LegacyUnpickler(stream), "the state dict")
        tensors, storages, layout, extras = _layout(state)
        keys = plain("the storage keys")
        if not isinstance(keys, list) or not all(isinstance(k, str) for k in keys):
            raise TensorError("storage key list is malformed")
        if len(set(keys)) != len(keys) or set(keys) != set(storages):
            raise TensorError("storage key list does not match the tensors")
        size = path.stat().st_size
        for key in keys:
            storage = storages[key]
            count = handle.read(8)
            if len(count) != 8 or struct.unpack("<q", count)[0] != storage.numel:
                raise TensorError(f"storage {key} does not hold {storage.numel} items")
            offsets[key] = handle.tell()
            end = offsets[key] + storage.numel * ITEM_BYTES[storage.dtype]
            if end > size:
                raise TensorError(f"storage {key} reaches past the end of the file")
            handle.seek(end)
        if handle.tell() != size:
            raise TensorError("checkpoint has bytes after the last storage")

    def data() -> Iterator[tuple[str, str, tuple[int, ...], bytes]]:
        cache: tuple[str, bytes] | None = None
        with path.open("rb") as handle:
            for name in sorted(tensors):
                tensor = tensors[name]
                key = tensor.storage.key
                if cache is None or cache[0] != key:
                    handle.seek(offsets[key])
                    cache = (
                        key,
                        handle.read(tensor.storage.numel * ITEM_BYTES[tensor.storage.dtype]),
                    )
                yield name, tensor.storage.dtype, tensor.shape, _contiguous(tensor, cache[1])

    return layout, data, extras


def _check_bounds(name: str, tensor: _Tensor) -> None:
    if math.prod(tensor.shape) == 0:
        return
    last = tensor.offset + sum(
        (d - 1) * s for d, s in zip(tensor.shape, tensor.stride, strict=True)
    )
    if last >= tensor.storage.numel:
        raise TensorError(f"{name[:100]}: reaches past the end of its storage")


def _contiguous(tensor: _Tensor, raw: bytes) -> bytes:
    item = ITEM_BYTES[tensor.storage.dtype]
    count = math.prod(tensor.shape)
    if count == 0:
        return b""
    values: np.ndarray = np.frombuffer(raw, dtype=_MOVER[item])
    view = np.lib.stride_tricks.as_strided(
        values[tensor.offset :],
        shape=tensor.shape,
        strides=tuple(s * item for s in tensor.stride),
        writeable=False,
    )
    # Items are moved, never interpreted, so the host's byte order does not matter.
    return np.ascontiguousarray(view).tobytes()
