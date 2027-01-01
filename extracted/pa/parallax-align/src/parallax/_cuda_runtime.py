"""CUDA primary contexts and streams shared with the compiled search kernels.

This module uses the driver API. It never installs, patches or rebinds
another library's modules or its allocators. Memory belonging to a stream
is released *after* all users, including independent target upload streams.
"""

from __future__ import annotations
from collections import deque
from contextlib import contextmanager
import ctypes as ct
import os
from functools import lru_cache
from pathlib import Path
from sys import is_finalizing
import threading
from types import SimpleNamespace

from ._cuda_driver import Device as Module, DriverError, I, U, P, D, S

IMAGE = Path(__file__).resolve().parent / "_native" / "encoder.fatbin"
_tls = threading.local()
_guard = threading.RLock()
_cards = {}


class OutOfMemoryError(MemoryError):
    """Allocation on the current card failed."""


@lru_cache(None)
def _library():
    lib = ct.CDLL("libcuda.so.1")
    for name, args in {
        "Init": (U,),
        "DeviceGetCount": (P,),
        "DeviceGet": (P, I),
        "DeviceGetAttribute": (P, I, I),
        "DeviceGetName": (P, I, I),
        "DriverGetVersion": (P,),
        "CtxSetCurrent": (P,),
        "CtxGetCurrent": (P,),
        "CtxGetDevice": (P,),
        "CtxPushCurrent_v2": (P,),
        "CtxPopCurrent_v2": (P,),
        "DeviceGetDefaultMemPool": (P, I),
        "MemPoolTrimTo": (P, S),
        "StreamCreate": (P, U),
        "StreamWaitEvent": (P, P, U),
        "EventQuery": (P,),
        "EventSynchronize": (P,),
        "StreamIsCapturing": (P, P),
        "MemAllocAsync": (P, S, P),
        "MemFreeAsync": (D, P),
        "MemcpyDtoDAsync_v2": (D, D, S, P),
        "MemsetD32Async": (D, U, S, P),
    }.items():
        fn = getattr(lib, "cu" + name)
        fn.argtypes, fn.restype = list(args), I
    if lib.cuInit(0):
        raise DriverError("Cannot initialize CUDA")
    return lib


def _read(fn, *args, kind=I):
    data = kind()
    rc = fn(ct.byref(data), *args)
    if rc:
        raise DriverError(f"{fn.__name__}: CUDA error {rc}")
    return data.value


@lru_cache(None)
def raw_device_count():
    try:
        return _read(_library().cuDeviceGetCount)
    except (AttributeError, OSError, DriverError):
        return 0


@lru_cache(None)
def resolve_image() -> Path | None:
    if IMAGE.is_file():
        return IMAGE
    from ._native_loader import _native_cache_dir
    cache_img = _native_cache_dir(create=False) / "encoder.fatbin"
    if cache_img.is_file():
        return cache_img
    if os.environ.get("PARALLAX_NO_AUTO_CUDA") == "1" or raw_device_count() <= 0:
        return None
    csrc = Path(__file__).resolve().parent / "csrc"
    enc_src = csrc / "encoder.cu"
    if not enc_src.is_file():
        return None
    try:
        import hashlib
        from ._native_loader import _find_nvcc, _native_cache_dir
        from ._cuda_build import build_image
        nvcc = _find_nvcc()
        if not nvcc:
            return None
        h = hashlib.sha256()
        for p in sorted(list(csrc.glob("*.cuh")) + [enc_src]):
            h.update(p.name.encode("utf-8"))
            h.update(p.read_bytes())
        tag = h.hexdigest()[:12]
        out = _native_cache_dir() / f"encoder_{tag}.fatbin"
        if out.is_file():
            return out
        build_image(nvcc, enc_src, out, ())
        return out if out.is_file() else None
    except Exception:
        return None


@lru_cache(None)
def device_count():
    try:
        if resolve_image() is None:
            return 0
        return raw_device_count()
    except (AttributeError, OSError, DriverError):
        return 0


def current_device():
    lib = _library()
    if _read(lib.cuCtxGetCurrent, kind=P):
        return _read(lib.cuCtxGetDevice)
    return 0


class Name(str):
    """A resolved native model device; a plain CUDA string is not an owner."""


def owns(value):
    return isinstance(value, (Name, Address)) and str(value).startswith("cuda")


class Address:
    """Fully resolved card number, not an ambient context or a memory pointer."""

    __slots__ = ("type", "index")

    def __init__(self, value="cuda", index=None):
        if isinstance(value, int):
            kind, idx = "cuda", value
        elif isinstance(value, Address):
            kind, idx = value.type, value.index
        else:
            kind, _, suffix = str(value).partition(":")
            idx = int(suffix) if suffix else index
        if kind not in ("cuda", "cpu") or (idx is not None and idx < 0):
            raise ValueError("Invalid device: " + str(value))
        self.type = kind
        self.index = current_device() if idx is None and kind == "cuda" else idx

    def __str__(self):
        return self.type if self.index is None else f"{self.type}:{self.index}"

    def __eq__(self, other):
        return isinstance(other, Address) and self.index == other.index and self.type == other.type

    def __hash__(self):
        return hash((self.type, self.index))


def _ordinal(value=None):
    return current_device() if value is None else Address(value).index


@lru_cache(None)
def _properties(index):
    lib = _library()
    dev = _read(lib.cuDeviceGet, index)

    def attr(name):
        return _read(lib.cuDeviceGetAttribute, name, dev)

    name = ct.create_string_buffer(256)
    if lib.cuDeviceGetName(name, 256, dev):
        raise DriverError("Failed to retrieve CUDA card name")
    return SimpleNamespace(
        name=name.value.decode(),
        major=attr(75),
        minor=attr(76),
        multi_processor_count=attr(16),
        l2_cache_size=attr(38),
        pools=bool(attr(115)),
        driver=_read(lib.cuDriverGetVersion),
    )


def get_device_properties(device=None):
    return _properties(_ordinal(device))


def is_available():
    return device_count() > 0


@lru_cache(None)
def _eligible(index):
    if index is None or index >= device_count():
        return False
    p = _properties(index)
    return p.pools and (p.major, p.minor) in ((8, 9), (9, 0))


def enabled(device=None):
    if isinstance(device, Address):
        return device.type == "cuda"
    if device is not None and not (
        isinstance(device, int)
        or isinstance(device, str)
        and (device.startswith("cuda") or device == "auto")
    ):
        return False
    if not device_count():
        return False
    return _eligible(_ordinal(None if device == "auto" else device))


class _Card(Module):
    """One immutable loaded image, with handles specific to each host stream."""

    def __init__(self, index):
        super().__init__(resolve_image() or IMAGE, index)
        self.api = _library()
        self.pool = _read(self.api.cuDeviceGetDefaultMemPool, self.id, kind=P)
        self.default = Stream._default(self)
        self.lock = threading.RLock()
        self.live = 0
        self.high_water = 0

    def charge(self, change):
        with self.lock:
            self.live += change
            self.high_water = max(self.high_water, self.live)

    def bind(self):
        if _read(self.api.cuCtxGetCurrent, kind=P) != self._ctx.value:
            self._call(self.api.cuCtxSetCurrent, self._ctx)
        return self


def card(dev=None):
    idx = _ordinal(dev)
    with _guard:
        obj = _cards.get(idx)
        if obj is None:
            if idx is None or not _eligible(idx):
                raise ValueError("Native device image unavailable for requested card")
            obj = _cards[idx] = _Card(idx)
    return obj.bind()


def set_device(dev):
    card(dev)


@contextmanager
def device(dev):
    lib = _library()
    old = _read(lib.cuCtxGetCurrent, kind=P)
    try:
        yield card(dev)
    finally:
        if lib.cuCtxSetCurrent(old):
            raise DriverError("Cannot restore the previous CUDA context")


def mem_get_info(dev=None):
    return card(dev).memory()


def memory_allocated(dev=None):
    c = card(dev)
    with c.lock:
        return c.live


memory_reserved = memory_allocated


def max_memory_allocated(dev=None):
    return card(dev).high_water


def is_current_stream_capturing():
    st = current_stream()
    state = I()
    st.card._call(st.card.api.cuStreamIsCapturing, st.cuda_stream, ct.byref(state))
    return bool(state.value)


def finish_transfers(index):
    # A stream-ordered free becomes eligible for reuse after the last
    # device use, not as soon as Python drops an array reference.
    with _guard:
        active = _cards.get(index)
    if active is not None:
        with device(index):
            current_stream(index).synchronize()
            active._call(active.api.cuMemPoolTrimTo, active.pool, 0)


def trim_if_active():
    if _cards:
        active = _cards.get(current_device())
        if active is not None:
            active._call(active.api.cuMemPoolTrimTo, active.pool, 0)


def empty_cache():
    c = card()
    c._call(c.api.cuMemPoolTrimTo, c.pool, 0)


class Stream:
    @classmethod
    def _default(cls, owner):
        obj = cls.__new__(cls)
        obj._start(owner, 0)
        return obj

    def __init__(self, device=None):
        c = card(device)
        self._start(c, _read(c.api.cuStreamCreate, 1, kind=P))

    def _start(self, c, ptr):
        self.card = c
        self.device = Address(c.ordinal)
        self.cuda_stream = ptr
        self._kernels = threading.local()
        self._pending = deque()
        self._bytes = 0
        self._lock = threading.RLock()

    def kernel(self, name, signature, threads=256, shared=0):
        cache = getattr(self._kernels, "cache", None)
        if cache is None:
            cache = self._kernels.cache = {}
        key = (name, signature, threads, shared)
        if key not in cache:
            cache[key] = self.card.kernel(name, threads, signature, shared, stream=self.cuda_stream)
        return cache[key]

    def _event(self):
        event = P()
        c = self.card
        c._call(c._create_event, ct.byref(event), 2)
        c._call(c._record, event, self.cuda_stream)
        return event

    def wait_stream(self, other):
        if self.card is not other.card:
            raise ValueError("Cannot exchange buffers across cards")
        if self is other:
            return
        event = other._event()
        c = self.card
        try:
            c._call(c.api.cuStreamWaitEvent, self.cuda_stream, event, 0)
        finally:
            c._call(c._destroy_event, event)

    def _release_copies(self, completed):
        # Keep pageable as well as page-locked sources alive until transfer.
        c = self.card
        while self._pending:
            e, x = self._pending[0]
            if not completed:
                status = c.api.cuEventQuery(e)
                if status == 600:  # CUDA_ERROR_NOT_READY
                    if self._bytes <= _properties(c.ordinal).l2_cache_size:
                        break
                    c._call(c.api.cuEventSynchronize, e)
                elif status:
                    c._destroy_event(e)
                    self._bytes -= x.nbytes
                    self._pending.popleft()
                    raise DriverError(f"Pending CUDA copy: {status}")
            c._call(c._destroy_event, e)
            self._bytes -= x.nbytes
            self._pending.popleft()

    def upload(self, ptr, source):
        if not source.flags.c_contiguous:
            raise ValueError("CUDA upload requires contiguous host data")
        c = self.card
        with self._lock:
            c._call(c._h2d, ptr, source.ctypes.data, source.nbytes, self.cuda_stream)
            self._pending.append((self._event(), source))
            self._bytes += source.nbytes
            self._release_copies(False)

    def synchronize(self):
        with self._lock:
            self.card._call(self.card._sync, self.cuda_stream)
            self._release_copies(True)

    def __del__(self, shutdown=is_finalizing):
        if shutdown():
            return
        ptr = getattr(self, "cuda_stream", 0)
        if not ptr:
            return
        c = self.card
        if not c._push(c._ctx):
            try:
                self.synchronize()
                c._call(c._destroy, ptr)
            finally:
                c._pop(ct.byref(P()))


def current_stream(device=None):
    c = card(device)
    return getattr(_tls, "streams", {}).get(c.ordinal, c.default)


def default_stream(device=None):
    return card(device).default


@contextmanager
def stream(selected):
    with device(selected.device):
        old = getattr(_tls, "streams", {})
        _tls.streams = {**old, selected.device.index: selected}
        try:
            yield selected
        finally:
            _tls.streams = old


class Storage:
    """Owning allocation, shared by carved-out array views."""

    def __init__(self, st, size):
        self.ptr = 0
        self.owner = st
        self.extra = None
        self.size = size
        if size:
            c = st.card
            ptr = D()
            rc = c.api.cuMemAllocAsync(ct.byref(ptr), size, st.cuda_stream)
            if rc == 2:
                raise OutOfMemoryError(f"Allocation of {size} CUDA bytes failed")
            if rc:
                raise DriverError(f"CUDA allocation failed: {rc}")
            self.ptr = ptr.value
            c.charge(size)

    def register(self):
        c = self.owner.card
        self.used(getattr(_tls, "streams", {}).get(c.ordinal, c.default))

    def used(self, st):
        if st is self.owner:
            return
        if st.card is not self.owner.card:
            raise ValueError("Array and execution stream are on different cards")
        if self.extra is None:
            self.extra = set()
        self.extra.add(st)

    def __del__(self, shutdown=is_finalizing):
        if shutdown():
            return
        if not getattr(self, "ptr", 0):
            return
        st = self.owner
        c = st.card
        if not c._push(c._ctx):
            try:
                if self.extra:
                    for user in self.extra:
                        st.wait_stream(user)
                c._call(c.api.cuMemFreeAsync, self.ptr, st.cuda_stream)
                c.charge(-self.size)
            finally:
                c._pop(ct.byref(P()))
