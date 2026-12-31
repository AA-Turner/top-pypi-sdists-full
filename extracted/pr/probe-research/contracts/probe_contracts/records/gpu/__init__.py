"""The Gpu record and its status."""

from .gpu import Gpu
from .status import GPU_STATUS_WORDS, GpuStatus

__all__ = ["GPU_STATUS_WORDS", "Gpu", "GpuStatus"]
