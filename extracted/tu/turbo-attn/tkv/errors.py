# SPDX-License-Identifier: Apache-2.0
"Defines the exception types raised by tkv."

from __future__ import annotations

__all__ = [
    "TkvApiMismatch",
    "TkvCalibrationError",
    "TkvConfigError",
    "TkvError",
    "TkvKernelError",
    "TkvStoreError",
    "TkvUnsupportedError",
    "UnsupportedFeatureError",
]


class TkvError(Exception):
    """Base class of every error tkv raises on purpose."""


class TkvConfigError(TkvError, ValueError):
    """An argument or ``TKV_*`` setting the caller supplied is invalid."""


class TkvUnsupportedError(TkvError, NotImplementedError):
    "An unsupported model, engine, GPU, or feature."


class UnsupportedFeatureError(TkvUnsupportedError):
    "A feature unsupported by the engine's tkv path."


class TkvCalibrationError(TkvError):
    """A calibration store, corpus or fit is missing, stale or inconsistent."""


class TkvKernelError(TkvError):
    """A kernel cannot be built, found, selected or launched."""


class TkvStoreError(TkvError):
    """The kernel object store cannot be read, verified or published to."""


class TkvApiMismatch(TkvError):
    "The installed tkv and engine use incompatible APIs."
