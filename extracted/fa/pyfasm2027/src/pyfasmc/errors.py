"""Structured errors and source location metadata for pyfasmc."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SourceSpan:
    """1-based source location in a Python input file."""

    line: int
    col: int
    end_line: int | None = None
    end_col: int | None = None

    def format(self, filename: str = "<input>") -> str:
        return f"{filename}:{self.line}:{self.col}"

    def to_dict(self) -> dict[str, int]:
        data: dict[str, int] = {"line": self.line, "col": self.col}
        if self.end_line is not None:
            data["end_line"] = self.end_line
        if self.end_col is not None:
            data["end_col"] = self.end_col
        return data


UNKNOWN_SPAN = SourceSpan(line=0, col=0)


class PyFasmcError(Exception):
    """Base error for all compiler diagnostics."""

    def __init__(
        self,
        message: str,
        *,
        span: SourceSpan | None = None,
        filename: str = "<input>",
    ) -> None:
        self.message = message
        self.span = span
        self.filename = filename
        loc = f"{span.format(filename)}: " if span and span.line > 0 else f"{filename}: "
        super().__init__(f"{loc}{message}")


class UnsupportedFeatureError(PyFasmcError):
    """Raised when Python source uses a construct outside the supported subset."""


class CompileTypeError(PyFasmcError):
    """Raised on missing/invalid annotations or static type mismatches."""


class FrontendError(PyFasmcError):
    """Raised on syntax or semantic validation failures before IR lowering."""


class FasmAssemblyError(PyFasmcError):
    """Raised when FASM fails to assemble generated code."""

    def __init__(
        self,
        message: str,
        *,
        asm_line: int | None = None,
        raw_output: str = "",
        span: SourceSpan | None = None,
        filename: str = "<input>",
    ) -> None:
        self.asm_line = asm_line
        self.raw_output = raw_output
        asm_info = f" (asm line {asm_line})" if asm_line is not None else ""
        super().__init__(f"{message}{asm_info}", span=span, filename=filename)


class DriverError(PyFasmcError):
    """Raised when FASM binary or SDK layout cannot be resolved."""
