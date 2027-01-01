"""Small synchronous-owner CUDA driver binding for a loaded native encoder.

No CUDA runtime, tensor framework or compiler is loaded by this module.
All commands on this handle use one nonblocking stream and an explicitly
retained primary context. Host buffers stay live across their own copies.
"""

from __future__ import annotations
import ctypes as ct
from contextlib import contextmanager
import os
import threading

I = ct.c_int
U = ct.c_uint
P = ct.c_void_p
S = ct.c_size_t
D = ct.c_uint64
F = ct.c_float


class DriverError(RuntimeError):
    pass


class Device:
    def __init__(self, image, ordinal=0):
        lib = self.lib = ct.CDLL("libcuda.so.1")
        self._ctx = P()
        self._stream = P()
        self._module = P()
        self._owner = threading.get_ident()
        self._blocks = {}
        self._pinned = []
        self._events = []
        self.total = self.peak = 0

        def bind(name, *args):
            f = getattr(lib, "cu" + name)
            f.argtypes, f.restype = list(args), I
            return f

        self._error = bind("GetErrorString", I, P)
        self._push = bind("CtxPushCurrent_v2", P)
        self._pop = bind("CtxPopCurrent_v2", P)
        self._release = bind("DevicePrimaryCtxRelease_v2", I)
        self._destroy = bind("StreamDestroy_v2", P)
        self._sync = bind("StreamSynchronize", P)
        self._unload = bind("ModuleUnload", P)
        self._get = bind("ModuleGetFunction", P, P, ct.c_char_p)
        self._attr = bind("FuncSetAttribute", P, I, I)
        self._launch = bind("LaunchKernel", P, U, U, U, U, U, U, U, P, P, P)
        self._free = bind("MemFree_v2", D)
        self._alloc = bind("MemAlloc_v2", P, S)
        self._halloc = bind("MemHostAlloc", P, S, U)
        self._hfree = bind("MemFreeHost", P)
        self._h2d = bind("MemcpyHtoDAsync_v2", D, P, S, P)
        self._d2h = bind("MemcpyDtoHAsync_v2", P, D, S, P)
        self._memset = bind("MemsetD8Async", D, ct.c_ubyte, S, P)
        self._create_event = bind("EventCreate", P, U)
        self._record = bind("EventRecord", P, P)
        self._destroy_event = bind("EventDestroy_v2", P)
        self._elapsed = bind("EventElapsedTime", P, P, P)
        self._meminfo = bind("MemGetInfo_v2", P, P)
        self._call(bind("Init", U), 0)
        dev = I()
        self._call(bind("DeviceGet", P, I), ct.byref(dev), ordinal)
        self.ordinal = ordinal
        self.id = dev.value
        attr = bind("DeviceGetAttribute", P, I, I)
        v = I()
        self._call(attr, ct.byref(v), 75, dev)
        major = v.value
        self._call(attr, ct.byref(v), 76, dev)
        self.capability = major, v.value
        self._call(bind("DevicePrimaryCtxRetain", P, I), ct.byref(self._ctx), dev)
        try:
            with self.current():
                self._call(bind("StreamCreate", P, U), ct.byref(self._stream), 1)
                self._call(
                    bind("ModuleLoad", P, ct.c_char_p), ct.byref(self._module), os.fsencode(image)
                )
                self.initial_free, self.size = self.memory()
        except Exception:
            self.close()
            raise

    def _call(self, f, *args):
        status = f(*args)
        if status:
            detail = ct.c_char_p()
            self._error(status, ct.byref(detail))
            raise DriverError(f"{f.__name__}: {status}: {detail.value!r}")

    @contextmanager
    def current(self):
        if threading.get_ident() != self._owner or not self._ctx:
            raise DriverError("Closed handle or attempted cross-thread use")
        self._call(self._push, self._ctx)
        try:
            yield self
        finally:
            ctx = P()
            self._call(self._pop, ct.byref(ctx))
            if ctx.value != self._ctx.value:
                raise DriverError("CUDA context stack changed during a native call")

    def memory(self):
        free, size = S(), S()
        self._call(self._meminfo, ct.byref(free), ct.byref(size))
        return free.value, size.value

    def sync(self):
        self._call(self._sync, self._stream)

    def allocate(self, n):
        n = int(n)
        if n <= 0 or n >= 1 << 63:
            raise ValueError("Invalid device allocation")
        ptr = D()
        self._call(self._alloc, ct.byref(ptr), n)
        self._blocks[ptr.value] = n
        self.total += n
        self.peak = max(self.peak, self.total)
        return ptr.value

    def free(self, ptr):
        self._call(self._free, ptr)
        self.total -= self._blocks.pop(ptr)

    def pinned(self, n):
        p = P()
        self._call(self._halloc, ct.byref(p), n, 0)
        self._pinned.append(p)
        return (ct.c_uint8 * n).from_address(p.value)

    def upload(self, ptr, a):
        if not a.flags.c_contiguous:
            raise ValueError("Non-contiguous host source")
        self._call(self._h2d, ptr, a.ctypes.data, a.nbytes, self._stream)

    def download(self, a, ptr):
        if not a.flags.c_contiguous or not a.flags.writeable:
            raise ValueError("Invalid host destination")
        self._call(self._d2h, a.ctypes.data, ptr, a.nbytes, self._stream)

    def zeros(self, ptr, n):
        self._call(self._memset, ptr, 0, n, self._stream)

    def tensor_map(self, data, width, height, box):
        # Binary16-sized channels, 128-byte swizzled rows. The map lives
        # on the host until the driver copies its value into the launch.
        if (
            data % 16
            or width % 64
            or width < 64
            or not 0 < height < 1 << 32
            or box not in (128, 256)
        ):
            raise ValueError("Invalid matrix layout for a tensor map")
        encode = self.lib.cuTensorMapEncodeTiled
        encode.argtypes = [P, I, U, P, P, P, P, P, I, I, I, I]
        encode.restype = I
        storage = (ct.c_ubyte * (128 + 63))()
        pointer = (ct.addressof(storage) + 63) & -64
        self._call(
            encode,
            pointer,
            9,
            2,
            data,
            (D * 2)(width, height),
            (D * 1)(width * 2),
            (U * 2)(64, box),
            (U * 2)(1, 1),
            0,
            3,
            0,
            0,
        )
        return (storage, pointer)

    def kernel(self, name, block, signature, shared=0, *, stream=None):
        # The invocation closes over its stack arguments. cuLaunchKernel
        # copies them before return. Multiple handles use separate stacks.
        f = P()
        self._call(self._get, ct.byref(f), self._module, name.encode("ascii"))
        if shared > 48 * 1024:
            self._call(self._attr, f, 8, shared)
        fields = tuple(None if ch == "t" else {"i": I, "p": D, "f": F}[ch]() for ch in signature)
        params = (P * len(fields))(*(ct.addressof(v) if v is not None else 0 for v in fields))
        api = self._launch
        stream = self._stream if stream is None else stream

        def run(nx, ny, *values):
            if len(values) != len(fields) or nx < 1 or ny < 1:
                raise ValueError(f"Invalid arguments or grid for {name}")
            for i, (field, value) in enumerate(zip(fields, values)):
                if field is None:
                    params[i] = value[1]
                else:
                    field.value = value
            status = api(f, nx, ny, 1, block, 1, 1, shared, stream, params, None)
            if status:
                raise DriverError(f"CUDA launch error {status}: {name} grid={nx}, {ny}")

        return run

    def event(self):
        e = P()
        self._call(self._create_event, ct.byref(e), 0)
        self._events.append(e)
        self._call(self._record, e, self._stream)
        return e

    def seconds(self, start, end):
        result = F()
        self._call(self._elapsed, ct.byref(result), start, end)
        return result.value * 1.0e-3

    def clear_events(self):
        while self._events:
            self._call(self._destroy_event, self._events.pop())

    def close(self):
        if not self._ctx:
            return
        ctx = self._ctx
        pushed = self._push(ctx) == 0
        try:
            if pushed:
                if self._stream:
                    self._sync(self._stream)
                while self._events:
                    self._destroy_event(self._events.pop())
                if self._module:
                    self._unload(self._module)
                    self._module = P()
                for ptr in tuple(self._blocks):
                    self._blocks.pop(ptr, None)
                    self._free(ptr)
                while self._pinned:
                    self._hfree(self._pinned.pop())
                if self._stream:
                    self._destroy(self._stream)
                    self._stream = P()
        finally:
            if pushed:
                out = P()
                self._pop(ct.byref(out))
            self._release(self.id)
            self._ctx = P()
