"""The contiguous buffers used by the compiled CUDA search interface.

A buffer is a typed span. Reshaping and slicing never transfer data. The
only host copies are explicit uploads and downloads. All kernel launches,
allocations and source lifetimes are ordered on the owning CUDA streams.
"""

from __future__ import annotations
import math
import operator
import numpy as np

from . import _cuda_runtime as cuda

# Module-level dtype and device names are used by the CUDA search ABI.
device = cuda.Address
int64, int32, int16, int8, uint8 = np.int64, np.int32, np.int16, np.int8, np.uint8
float32, float64, bool = np.float32, np.float64, np.bool_
long = int64


def _dims(shape):
    if isinstance(shape, (int, np.integer)):
        return (int(shape),)
    return tuple(map(operator.index, shape))


def _size(shape, dtype):
    shape = _dims(shape)
    dtype = np.dtype(dtype)
    if any(x < 0 for x in shape) or dtype.kind not in "biuf" or not dtype.isnative:
        raise ValueError("Unexpected device buffer shape or dtype")
    size = math.prod(shape) * dtype.itemsize
    if size > np.iinfo(np.intp).max:
        raise OverflowError("Device buffer is too large")
    return shape, dtype, size


def empty(shape, *, dtype, device):
    shape, dtype, size = _size(shape, dtype)
    return Buffer(cuda.Storage(cuda.current_stream(device), size), shape, dtype, 0)


def empty_like(other, *, dtype=None):
    return empty(other.shape, dtype=other.dtype if dtype is None else dtype, device=other.device)


def zeros(shape, *, dtype, device):
    return empty(shape, dtype=dtype, device=device).zero_()


def zeros_like(other, *, dtype=None):
    return empty_like(other, dtype=dtype).zero_()


def full(shape, value, *, dtype, device):
    a = empty(shape, dtype=dtype, device=device)
    octets = np.asarray(value, dtype=dtype).tobytes()
    if len(set(octets)) == 1:
        return a._fill(octets[0])
    if len(octets) == 4:
        return a._fill32(int.from_bytes(octets, "little"))
    return upload(np.full(a.shape, value, dtype=a.dtype), device)


def upload(source, device, *, dtype=None):
    src = np.ascontiguousarray(source, dtype=dtype)
    target = empty(src.shape, dtype=src.dtype, device=device)
    if src.nbytes:
        target.store.owner.upload(target.data_ptr(), src)
    return target


def _blocks(n, threads=256):
    return (n + threads - 1) // threads


def _operator(arr, name, signature, threads=256):
    return cuda.current_stream(arr.device).kernel(name, signature, threads)


class Buffer:
    __slots__ = ("store", "shape", "dtype", "offset", "ndim", "nbytes", "device")
    is_cuda = True

    def __init__(self, store, shape, dtype, offset):
        self.store = store
        self.shape = shape
        self.dtype = dtype
        self.offset = offset
        self.ndim = len(shape)
        self.nbytes = math.prod(shape) * dtype.itemsize
        self.device = store.owner.device
        if offset < 0 or offset + self.nbytes > store.size:
            raise IndexError("Device buffer span exceeds allocation")

    def __len__(self):
        return self.shape[0]

    def numel(self):
        return self.nbytes // self.dtype.itemsize

    def element_size(self):
        return self.dtype.itemsize

    def is_contiguous(self):
        return True

    def contiguous(self):
        return self

    def data_ptr(self):
        self.store.register()
        return self.store.ptr + self.offset

    def new_empty(self, shape):
        return empty(shape, dtype=self.dtype, device=self.device)

    def record_stream(self, stream):
        self.store.used(stream)

    def _fill(self, val):
        if self.nbytes:
            st = cuda.current_stream(self.device)
            st.card._call(st.card._memset, self.data_ptr(), val, self.nbytes, st.cuda_stream)
        return self

    def _fill32(self, word):
        if self.nbytes:
            st = cuda.current_stream(self.device)
            st.card._call(cuda._library().cuMemsetD32Async, self.data_ptr(), word, self.numel(), st.cuda_stream)
        return self

    def zero_(self):
        return self._fill(0)

    def reshape(self, *dims):
        shape = _dims(dims[0] if len(dims) == 1 else dims)
        if shape.count(-1) == 1 and math.prod(shape) != 0:
            j = shape.index(-1)
            shape = shape[:j] + (self.numel() // (-math.prod(shape)),) + shape[j + 1 :]
        if min(shape, default=0) < 0 or math.prod(shape) != self.numel():
            raise ValueError("Mismatch between view and storage size")
        return Buffer(self.store, shape, self.dtype, self.offset)

    def __getitem__(self, key):
        n = len(self)
        stride = math.prod(self.shape[1:]) * self.dtype.itemsize
        if isinstance(key, slice):
            i, j, step = key.indices(n)
            if step != 1:
                raise IndexError("Only contiguous device intervals are supported")
            shape = (max(0, j - i), *self.shape[1:])
        else:
            i = operator.index(key)
            if i < 0:
                i += n
            if not 0 <= i < n:
                raise IndexError("Row index exceeds buffer")
            shape = self.shape[1:]
        return Buffer(self.store, shape, self.dtype, self.offset + i * stride)

    def copy_(self, src):
        if self.shape != src.shape or self.dtype != src.dtype:
            raise ValueError("Device copy requires identical shape and dtype")
        st = cuda.current_stream(self.device)
        if self.nbytes:
            if isinstance(src, np.ndarray):
                st.upload(self.data_ptr(), np.ascontiguousarray(src))
            elif src.device != self.device:
                raise ValueError("Cannot copy across cards")
            else:
                st.card._call(
                    st.card.api.cuMemcpyDtoDAsync_v2,
                    self.data_ptr(),
                    src.data_ptr(),
                    self.nbytes,
                    st.cuda_stream,
                )
        return self

    def download(self, out=None):
        if out is None:
            out = np.empty(self.shape, self.dtype)
        elif (not isinstance(out, np.ndarray) or out.shape != self.shape or out.dtype != self.dtype
              or not out.flags.c_contiguous or not out.flags.writeable):
            raise ValueError("Device download requires a matching writable contiguous destination")
        if self.nbytes:
            st = cuda.current_stream(self.device)
            st.card._call(
                st.card._d2h, out.ctypes.data, self.data_ptr(), self.nbytes, st.cuda_stream
            )
            st.synchronize()
        return out

    def item(self):
        if self.numel() != 1:
            raise ValueError("Not a scalar")
        return self.download().item()

    def index_select(self, dim, rows):
        return index_select(self, dim, rows, out=self.new_empty((len(rows), *self.shape[1:])))

    def scatter_(self, dim, rows, src):
        return _move(self, src, dim, rows, True)

    def __sub__(self, origin):
        return sub(self, origin, out=empty_like(self))

    def __gt__(self, limit):
        if self.dtype not in (np.int32, np.int64):
            raise TypeError("Expected integer counts")
        out = empty_like(self, dtype=np.bool_)
        n = self.numel()
        if n:
            fn = _operator(self, "exclude_counts", "ppiip")
            fn(_blocks(n), 1, self.data_ptr(), out.data_ptr(), int(limit), self.element_size(), n)
        return out

    def logical_or_(self, other):
        if (
            self.dtype != np.bool_
            or other.dtype != self.dtype
            or self.shape != other.shape
            or other.device != self.device
        ):
            raise TypeError("Expected two matching exclusion masks")
        n = self.numel()
        if n:
            _operator(self, "combine_masks", "ppp")(
                _blocks(n), 1, self.data_ptr(), other.data_ptr(), n
            )
        return self

    def masked_fill_(self, mask, value):
        if (
            self.dtype != np.int32
            or mask.dtype != np.bool_
            or self.shape != mask.shape
            or mask.device != self.device
            or value != 0
        ):
            raise TypeError("Expected posting counts and a matching exclusion mask")
        n = self.numel()
        if n:
            _operator(self, "filter_counts", "ppp")(
                _blocks(n), 1, self.data_ptr(), mask.data_ptr(), n
            )
        return self

    def add_(self, freq):
        if (
            self.dtype != np.int64
            or freq.dtype != np.int32
            or freq.shape != self.shape
            or freq.device != self.device
        ):
            raise TypeError("Expected signed partials and wide totals")
        n = self.numel()
        if n:
            _operator(self, "add_counts", "ppp")(_blocks(n), 1, self.data_ptr(), freq.data_ptr(), n)
        return self

    def cumsum_(self, dim):
        return cumsum(self, dim, dtype=self.dtype, out=self)


def sub(offsets, origin, *, out):
    if (
        offsets.device != out.device
        or offsets.dtype != out.dtype
        or offsets.shape != out.shape
        or offsets.dtype != int64
    ):
        raise ValueError("Expected signed 64-bit offsets")
    n = offsets.numel()
    if n:
        _operator(out, "rebase", "pppp")(
            _blocks(n), 1, offsets.data_ptr(), out.data_ptr(), int(origin), n
        )
    return out


def _move(dst, src, dim, rows, inverse):
    indexed, linear = (dst, src) if inverse else (src, dst)
    if (
        dim != 0
        or rows.ndim != 1
        or rows.dtype not in (np.int64, np.int32)
        or len(linear) != len(rows)
        or src.dtype != dst.dtype
        or src.shape[1:] != dst.shape[1:]
        or rows.device != dst.device
        or dst.device != src.device
    ):
        raise ValueError("Invalid row permutation")
    if linear.nbytes:
        stride = linear.nbytes // len(linear)
        launch = _operator(dst, "copy_rows", "pppppiii")
        launch(
            _blocks(linear.nbytes),
            1,
            dst.data_ptr(),
            src.data_ptr(),
            rows.data_ptr(),
            len(rows),
            len(indexed),
            stride,
            rows.element_size(),
            int(inverse),
        )
    return dst


def index_select(source, dim, rows, *, out):
    return _move(out, source, dim, rows, False)


def cat(buffers):
    result = buffers[0].new_empty(sum(x.numel() for x in buffers))
    offset = 0
    for part in buffers:
        result[offset : offset + part.numel()].copy_(part.reshape(-1))
        offset += part.numel()
    return result


def cumsum(src, dim, *, dtype, out):
    if (
        dim != 0
        or src.ndim != 1
        or src.device != out.device
        or src.shape != out.shape
        or src.dtype not in (int32, int64)
        or out.dtype != dtype
        or out.dtype not in (int32, int64)
        or src.element_size() > out.element_size()
    ):
        raise ValueError("Invalid posting prefix-sum buffers")
    n = src.numel()
    if not n:
        return out
    blocks = _blocks(n)
    partial = out.new_empty(blocks) if blocks > 1 else None
    kernel = _operator(out, "count_scan", "ppppii")
    kernel(
        blocks,
        1,
        src.data_ptr(),
        out.data_ptr(),
        partial.data_ptr() if partial is not None else 0,
        n,
        src.element_size(),
        out.element_size(),
    )
    if partial is not None:
        partial.cumsum_(0)
        _operator(out, "accumulate_scan", "pppi")(
            blocks, 1, out.data_ptr(), partial.data_ptr(), n, out.element_size()
        )
    return out


def read_limits(tails):
    return cat(tuple(t.reshape(-1) for t in tails)).download().tolist()


def posting_offsets(offsets, flags):
    # A run head marks an entire target, not an individual residue.  The
    # first and last offsets are included even for empty rows.
    points = np.flatnonzero(flags.download()).astype(np.int64, copy=False)
    if len(points) == len(offsets):
        return None, None
    starts = offsets.download()
    ids = points[:-1]
    sizes = starts[ids + 1] - starts[ids]
    result = np.empty(len(points), np.int64)
    result[0] = 0
    np.cumsum(sizes, out=result[1:])
    return upload(points, offsets.device), upload(result, offsets.device)


def merge_postings(keys, ids, scores, base):
    if (
        ids.shape != scores.shape
        or ids.ndim != 2
        or ids.device != scores.device
        or ids.dtype != int32
        or scores.dtype != float32
        or (
            keys is not None
            and (keys.shape != ids.shape or keys.device != ids.device or keys.dtype != int64)
        )
    ):
        raise ValueError("Incompatible target posting intervals")
    out = empty_like(ids, dtype=int64)
    n = ids.numel()
    if n:
        _operator(out, "merge_postings", "ppppiip")(
            _blocks(n),
            1,
            keys.data_ptr() if keys is not None else 0,
            ids.data_ptr(),
            scores.data_ptr(),
            out.data_ptr(),
            int(base),
            ids.shape[1],
            n,
        )
    return out


def read_postings(keys, on_device):
    ids = empty_like(keys, dtype=int32)
    scores = None if on_device else empty_like(keys, dtype=float32)
    n = keys.numel()
    if n:
        _operator(ids, "read_postings", "pppp")(
            _blocks(n),
            1,
            keys.data_ptr(),
            ids.data_ptr(),
            0 if scores is None else scores.data_ptr(),
            n,
        )
    return ids if on_device else (ids.download(), scores.download())


def all_nonnegative(x):
    if x.dtype != float32:
        raise TypeError("Expected a binary32 bias vector")
    flag = zeros(1, dtype=int32, device=x.device)
    if x.numel():
        _operator(flag, "negative_or_nan", "ppp")(
            _blocks(x.numel()), 1, x.data_ptr(), flag.data_ptr(), x.numel()
        )
    return x.numel() > 0 and not flag.item()
