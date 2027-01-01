"""pyfasmc: strict static Python-subset compiler targeting FASM Modern SDK."""

from __future__ import annotations

from pyfasmc.errors import (
    CompileTypeError,
    DriverError,
    FasmAssemblyError,
    FrontendError,
    PyFasmcError,
    SourceSpan,
    UnsupportedFeatureError,
)

__version__ = "0.199.0"

__all__ = [
    "CompileTypeError",
    "DriverError",
    "FasmAssemblyError",
    "FrontendError",
    "PyFasmcError",
    "SourceSpan",
    "UnsupportedFeatureError",
    "__version__",
]
