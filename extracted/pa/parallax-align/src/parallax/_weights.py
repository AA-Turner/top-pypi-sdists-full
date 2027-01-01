"""Read grouped weights without importing PyTorch or executing a pickle.

The PyTorch archive stores uncompressed arrays and a pickle describing
views of those arrays. Only a data grammar for this one encoder is
accepted. No pickle callable, module, class or constructor is invoked.
"""

from __future__ import annotations
from dataclasses import dataclass
import os
import pickletools
import struct
import sys
import zipfile
import numpy as np

from ._checkpoint import checked_load, _digest, _identity

_DTYPES = {
    "torch CharStorage": "i1",
    "torch HalfStorage": "<f2",
    "torch FloatStorage": "<f4",
    "torch BFloat16Storage": "<u2",
}
_TENSOR = "torch._utils _rebuild_tensor_v2"
_MAP = "collections OrderedDict"


@dataclass(frozen=True)
class Storage:
    dtype: str
    name: str
    count: int


@dataclass(frozen=True)
class Record:
    block: Storage
    offset: int
    shape: tuple[int, ...]
    strides: tuple[int, ...]

    @property
    def count(self):
        import math

        return math.prod(self.shape)

    @property
    def dtype(self):
        return np.dtype(self.block.dtype)

    @property
    def size(self):
        return self.count * self.dtype.itemsize


def _require(ok, reason):
    if not ok:
        raise ValueError(f"Unsupported grouped checkpoint: {reason}")


def _tensor(args):
    _require(len(args) == 6, "tensor record")
    block, offset, shape, strides, grad, hooks = args
    _require(type(block) is Storage and type(offset) is int and offset >= 0, "storage")
    _require(type(shape) is type(strides) is tuple and len(shape) == len(strides), "rank")
    _require(1 <= len(shape) <= 5 and grad is False and hooks == {}, "tensor type")
    record = Record(block, offset, shape, strides)
    length = 1
    for dim, stride in zip(reversed(shape), reversed(strides)):
        _require(
            type(dim) is type(stride) is int and dim > 0 and (stride == length or dim == 1),
            "noncontiguous tensor",
        )
        length *= dim
    _require(offset + length <= block.count, "storage span")
    return record


def _dictionary(buf):
    stack = []
    memo = {}
    groups = []
    for opcode, arg, position in pickletools.genops(buf):
        op = opcode.name
        if op == "PROTO":
            _require(position == 0 and arg == 2, "protocol")
        elif op in ("BININT", "BININT1", "BININT2", "LONG1", "BINUNICODE"):
            stack.append(arg)
        elif op == "NEWFALSE":
            stack.append(False)
        elif op == "NEWTRUE":
            stack.append(True)
        elif op == "NONE":
            stack.append(None)
        elif op == "EMPTY_TUPLE":
            stack.append(())
        elif op == "EMPTY_DICT":
            stack.append({})
        elif op == "MARK":
            groups.append(len(stack))
        elif op == "GLOBAL":
            _require(arg in _DTYPES or arg in (_MAP, _TENSOR), "global tag")
            stack.append((arg,))
        elif op in ("BINPUT", "LONG_BINPUT"):
            _require(arg not in memo, "duplicate reference")
            memo[arg] = stack[-1]
        elif op in ("BINGET", "LONG_BINGET"):
            stack.append(memo[arg])
        elif op in ("TUPLE", "TUPLE1", "TUPLE2", "TUPLE3"):
            i = groups.pop() if op == "TUPLE" else len(stack) - int(op[-1])
            stack[i:] = [tuple(stack[i:])]
        elif op in ("SETITEM", "SETITEMS"):
            i = groups.pop() if op == "SETITEMS" else len(stack) - 2
            _require(i > 0 and (len(stack) - i) % 2 == 0 and type(stack[i - 1]) is dict, "map")
            target = stack[i - 1]
            for j in range(i, len(stack), 2):
                key = stack[j]
                _require(type(key) is str and key not in target, "duplicate or non-text key")
                target[key] = stack[j + 1]
            del stack[i:]
        elif op == "BINPERSID":
            kind, spec, name, device, size = stack.pop()
            _require(
                kind == "storage" and type(spec) == tuple and len(spec) == 1 and spec[0] in _DTYPES,
                "array tag",
            )
            _require(
                device == "cpu"
                and type(name) is str
                and name.isdecimal()
                and type(size) is int
                and size > 0,
                "array size",
            )
            stack.append(Storage(_DTYPES[spec[0]], name, size))
        elif op == "REDUCE":
            args, spec = stack.pop(), stack.pop()
            _require(type(args) is tuple, "arguments")
            if spec == (_MAP,) and not args:
                stack.append({})
            else:
                _require(spec == (_TENSOR,), "unsupported view")
                stack.append(_tensor(args))
        elif op == "STOP":
            _require(
                position + 1 == len(buf)
                and not groups
                and len(stack) == 1
                and type(stack[0]) is dict,
                "footer",
            )
            return stack[0]
        else:
            raise ValueError(f"Unsupported checkpoint record {op}")
    raise ValueError("No checkpoint footer")


class Generation:
    """Checkpoint identity owned by one model, never a process-wide cache.

    We may drop device weights before alignment and reacquire them for a
    later pass. The first read always verifies the entire checkpoint, even
    if another model has already used this file. Reacquisition may read
    only the same generation, including on systems supporting atomic rename.
    """

    def __init__(self, path):
        self.path = path
        self.stamp = _identity(path.stat())
        self.sha256 = None

    def _check(self, stat):
        if _identity(stat) != self.stamp:
            raise RuntimeError(f"Checkpoint changed while in use: {self.path}")

    def read(self, consume):
        def load():
            with self.path.open("rb") as stream:
                self._check(os.fstat(stream.fileno()))
                result = consume(stream)
                self._check(os.fstat(stream.fileno()))
            return result

        self._check(self.path.stat())
        digest = self.sha256
        if digest is None:
            digest, result = checked_load(self.path, lambda p: _digest(p)[1], load)
        else:
            result = load()
        self._check(self.path.stat())
        self.sha256 = digest
        return result


class Archive:
    def __init__(self, file):
        self.fd = file.fileno()
        _require(sys.byteorder == "little", "endianness")
        with zipfile.ZipFile(file) as z:
            names = z.namelist()
            indexes = [path for path in names if path.endswith("/data.pkl")]
            _require(len(indexes) == 1 and len(names) == len(set(names)), "archive members")
            prefix = indexes[0][: -len("data.pkl")]
            _require(z.read(prefix + "byteorder") == b"little", "byte order")
            info = _dictionary(z.read(indexes[0]))
            _require(
                info.get("_format") == "int8_group_v1" and info.get("group_size") == 32,
                "group format",
            )
            self.weights, self.scales = info["weights"], info["scales"]
            self.offsets = {}
            for section in (self.weights, self.scales):
                _require(type(section) is dict, "tensor maps")
                for tensor in section.values():
                    _require(type(tensor) is Record, "tensor expected")
                    name = prefix + "data/" + tensor.block.name
                    zi = z.getinfo(name)
                    _require(
                        zi.compress_type == zipfile.ZIP_STORED and not zi.flag_bits & 1,
                        "archive compression",
                    )
                    _require(
                        zi.file_size == tensor.dtype.itemsize * tensor.block.count,
                        "storage size mismatch",
                    )
                    hdr = os.pread(self.fd, 30, zi.header_offset)
                    _require(hdr[:4] == b"PK\x03\x04", "local member header")
                    start = zi.header_offset + 30 + sum(struct.unpack_from("<HH", hdr, 26))
                    self.offsets[tensor] = start + tensor.offset * tensor.dtype.itemsize
                    _require(start + zi.file_size <= z.start_dir, "truncated storage")
        _require(self.scales.keys() <= self.weights.keys(), "orphan scale")
        for k, s in self.scales.items():
            w = self.weights[k]
            _require(w.dtype == np.int8 and s.dtype == np.float16, "unsupported quantized type")
            grouped = (*w.shape[:-1], w.shape[-1] // 32, 1)
            per_channel = (w.shape[0],) + (1,) * (len(w.shape) - 1)
            _require(
                s.shape == per_channel or (w.shape[-1] % 32 == 0 and s.shape == grouped),
                "scale shape",
            )

    def read(self, record, target=None):
        if target is None:
            target = np.empty(record.shape, record.dtype)
        _require(
            target.flags.c_contiguous
            and target.nbytes == record.size
            and target.dtype == record.dtype,
            "read buffer",
        )
        view = memoryview(target).cast("B")
        offset = self.offsets[record]
        while view:
            n = os.preadv(self.fd, [view], offset)
            if n == 0:
                raise EOFError("Unexpected EOF while reading checkpoint")
            view = view[n:]
            offset += n
        return target

    def floats(self, key):
        w = self.read(self.weights[key])
        if w.dtype == np.uint16:
            return (w.astype(np.uint32) << 16).view(np.float32)
        y = w.astype(np.float32)
        if key in self.scales:
            s = self.read(self.scales[key]).astype(np.float32)
            if s.ndim == w.ndim + 1:
                y.reshape(*s.shape[:-1], 32)[:] *= s
            else:
                y *= s
        _require(np.isfinite(y).all(), "non-finite weights")
        return y


def bf16(values):
    x = np.ascontiguousarray(values, np.float32).view(np.uint32)
    return ((x + (0x7FFF + ((x >> 16) & 1))) >> 16).astype("<u2")
