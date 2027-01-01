"""Choosing an array owner is an execution decision, not a model setting.

Explicit framework devices retain their own stream and allocator.  The native
runner and its CUDA buffers use the driver's primary context on each card.
Neither implementation ever converts a device pointer owned by the other.
"""

from __future__ import annotations
from functools import wraps
import numpy as np
from . import _cuda_runtime as driver
from ._errors import missing_structural_backend


def select(device):
    """Discover the hardware at startup, before arrays have an owner."""
    if driver.enabled(device):
        from . import _cuda_arrays

        return _cuda_arrays
    return backend(device)


class _CpuCudaStub:
    OutOfMemoryError = MemoryError

    @staticmethod
    def is_available():
        return False

    @staticmethod
    def empty_cache():
        pass


class _CpuBackend:
    cuda = _CpuCudaStub

    @staticmethod
    def device(value="cpu", index=None):
        return driver.Address("cpu")


def backend(device):
    if driver.owns(device):
        from . import _cuda_arrays

        return _cuda_arrays
    try:
        import torch

        return torch
    except ImportError as exc:
        if device is None or str(device).partition(":")[0] in ("cpu", "auto"):
            return _CpuBackend
        raise (missing_structural_backend(exc) or exc)


def send(source, device, *, dtype=None, non_blocking=False):
    if driver.owns(device):
        from ._cuda_arrays import Buffer, upload

        if isinstance(source, Buffer):
            # Repair batches can be assembled on the same card. Borrow a
            # view as-is, never round-trip it through NumPy or a framework.
            if (
                source.device != driver.Address(device)
                or dtype is not None
                and source.dtype != np.dtype(dtype)
            ):
                raise ValueError("Incompatible device buffer owner or dtype")
            return source
        return upload(source, device, dtype=dtype)
    import torch

    if isinstance(source, np.ndarray):
        source = torch.from_numpy(source)
    return source.to(device, dtype=dtype, non_blocking=non_blocking)


def fetch(array):
    if isinstance(array, np.ndarray):
        return array
    if isinstance(array.device, driver.Address):
        return array.download()
    return array.cpu().numpy()


def inference(fn):
    """Lazy guard for operations implemented by the framework only."""

    @wraps(fn)
    def invoke(*args, **kwargs):
        import torch

        with torch.no_grad():
            return fn(*args, **kwargs)

    return invoke
