"""Runs dbt projects as dltHub jobs and reports them as pipeline runs."""

from typing import TYPE_CHECKING, Any

from dlthub.dbt.exceptions import (
    DbtJobConfigurationError,
    DbtJobException,
    DbtRunReportFailed,
    DbtRunResultsMissing,
)
from dlthub.dbt.job import DbtRunOutcome, run
from dlthub.dbt.dbt_job import DbtJob

if TYPE_CHECKING:
    from dlthub.dbt.decorators import DbtJobFactory, dbt

__all__ = [
    "run",
    "dbt",
    "DbtRunOutcome",
    "DbtJob",
    "DbtJobFactory",
    "DbtJobException",
    "DbtJobConfigurationError",
    "DbtRunReportFailed",
    "DbtRunResultsMissing",
]

_JOB_NAMES = ("dbt", "DbtJobFactory")


def __getattr__(name: str) -> Any:
    # loaded on first use: the dbt job needs a dlt that runs a job with `JobFactory.run`, the
    # rest of the package does not
    if name in _JOB_NAMES:
        from dlthub.dbt import decorators

        return getattr(decorators, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
