"""Read-only task-library projections for the monitor."""

import time
from threading import Lock
from typing import Literal

from pydantic import BaseModel, Field

from ..history import HISTORY_DAYS
from . import view
from .index import Collector as Collector

_READ_LOCK = Lock()


class ResultsQuery(BaseModel):
    days: int = Field(default=14, ge=1, le=HISTORY_DAYS)
    cohort: Literal["dual", "evaluated", "all"] = "dual"
    search: str = Field(default="", max_length=160)
    tab: Literal["overview", "browse", "traces", "quality", "relation", "accounts"] = "overview"
    unit: Literal["trial", "task"] = "trial"
    x: Literal["steps", "tokens", "job_seconds"] = "steps"
    y: Literal["steps", "tokens", "job_seconds"] = "tokens"
    mode: Literal["pair", "cross"] = "pair"
    row_by: Literal["owner", "folder", "domain", "field", "method", "model", "harness", "backend"] = "owner"
    missing: Literal["", "owner", "folder", "domain", "field", "method", "model", "harness", "backend"] = ""
    source: Literal["", "account", "supplier"] = ""
    outcome: Literal["", "full", "other"] = ""
    folder: str = Field(default="", max_length=180)
    owner: str = Field(default="", max_length=180)
    domain: str = Field(default="", max_length=180)
    field: str = Field(default="", max_length=180)
    method: str = Field(default="", max_length=180)
    model: str = Field(default="", max_length=180)
    harness: str = Field(default="", max_length=180)
    backend: str = Field(default="", max_length=180)
    measure: Literal["mean", "steps", "tokens", "job_seconds"] = "mean"
    group: Literal["owner", "folder", "domain", "field", "method", "model", "harness", "backend"] = "domain"
    order: Literal["latest", "task", "mean"] = "latest"
    offset: int = Field(default=0, ge=0, le=10**7)
    band: int | None = Field(default=None, ge=0, le=9)


def read_results(path, query, csv=False):
    epoch = int(time.time() // 15) * 15
    kwargs = query.model_dump()
    if query.tab == "traces" and "measure" not in query.model_fields_set:
        kwargs["measure"] = "steps"
    if query.tab == "traces" and "group" not in query.model_fields_set:
        kwargs["group"] = "owner"
    dimensions = {key: kwargs.pop(key) for key in view.DIMENSIONS}
    # Read the SQL projection once per short cache window for concurrent visitors.
    with _READ_LOCK:
        rows, positions = view.catalog(path, epoch, query.days)
    return (view.export if csv else view.report)(rows, positions=positions, dimensions=dimensions, **kwargs)
