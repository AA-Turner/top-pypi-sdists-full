"""Registered internal analyses and their evidence policies."""

from dataclasses import dataclass
from types import ModuleType
from typing import Callable

from . import audit, tbs


@dataclass(frozen=True)
class AnalysisSpec:
    report_key: str
    contract: ModuleType
    example: Callable | None = None
    allow_partial: bool = False
    accept_verified_timeout: bool = False


ANALYSES = {
    "tbs-analyze": AnalysisSpec("tbs", tbs, tbs.example),
    "trace-audit": AnalysisSpec("trace_audit", audit, allow_partial=True, accept_verified_timeout=True),
}
