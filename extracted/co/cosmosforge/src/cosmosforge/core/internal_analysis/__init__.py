"""Registered internal analyses and their evidence policies."""

from dataclasses import dataclass
from itertools import chain
from types import ModuleType
from typing import Callable

from . import audit, summary, tbs


@dataclass(frozen=True)
class AnalysisSpec:
    report_key: str
    contract: ModuleType
    summarize: Callable
    example: Callable | None = None
    allow_partial: bool = False
    accept_verified_timeout: bool = False


ANALYSES = {
    "tbs-analyze": AnalysisSpec("tbs", tbs, summary.summarize, tbs.example),
    "trace-audit": AnalysisSpec("trace_audit", audit, audit.summarize,
                                allow_partial=True, accept_verified_timeout=True),
}

EVIDENCE_CHECKS = tuple(ANALYSES)
MODEL_CHECKS = ("rubrics", *EVIDENCE_CHECKS)


def summaries(checks, reports, total):
    """Keep missing reports in the denominator without fabricating task outcomes."""
    result = {}
    for name, spec in ANALYSES.items():
        if name in checks:
            missing = total - len(reports)
            tasks = chain(reports, ({} for _ in range(missing)))
            result[spec.report_key + "_summary"] = {**spec.summarize(tasks), "total": max(total, len(reports))}
    return result
