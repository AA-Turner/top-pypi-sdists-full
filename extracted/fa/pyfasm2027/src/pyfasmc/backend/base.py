"""Abstract backend interface shared across target platforms."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from pyfasmc.backend.emitter import EmitResult
from pyfasmc.ir.nodes import IRModule


class TargetBackend(ABC):
    """Common code generation contract for Win64 and Linux64 backends."""

    target_name: str
    default_suffix: str

    def __init__(self, sdk_path: Path | None = None, *, opt_level: int = 1) -> None:
        self.sdk_path = sdk_path
        self.opt_level = opt_level

    @abstractmethod
    def emit_module(self, module: IRModule) -> EmitResult:
        """Lower a typed IRModule to FASM assembly and a Python-to-ASM SourceMap."""
