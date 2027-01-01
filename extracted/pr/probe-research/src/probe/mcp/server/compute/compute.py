"""Register the read-only `compute` tool: the team's clusters, machines, GPUs, jobs and queue (`tools/reads/compute.py`)."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from probe.mcp.server.samples_args import _SampleText, _SampleTexts
from probe.mcp.server.limits import TokenBudget
from probe.mcp.server.tool_runner import _tool
from probe.mcp.server.tool_text import (
    COMPUTE_DESCRIPTION,
    _CP_BUCKET_DOC,
    _CP_CAPACITY_DOC,
    _CP_CLUSTER_DOC,
    _CP_GPU_DOC,
    _CP_INCLUDE_CLEARED_DOC,
    _CP_KEYS_DOC,
    _CP_MACHINE_DOC,
    _CP_PROVIDER_DOC,
    _CP_RUN_DOC,
    _CP_SINCE_DOC,
    _CP_STATE_DOC,
    _CP_UNTIL_DOC,
    _CP_VIEW_DOC,
    _RESP_BUDGET_DOC,
    _RESP_CURSOR_DOC,
)
from probe.mcp.tools.reads.compute import ComputeQuery, ComputeView


def register_compute(mcp, svc) -> None:
    """Register `compute` on the server, read-only (compute agent tools T5)."""

    @mcp.tool(description=COMPUTE_DESCRIPTION)
    @_tool
    def compute(
        view: Annotated[ComputeView, Field(description=_CP_VIEW_DOC)],
        cluster: Annotated[_SampleText, Field(description=_CP_CLUSTER_DOC)] = "",
        machine: Annotated[_SampleText, Field(description=_CP_MACHINE_DOC)] = "",
        run: Annotated[_SampleText, Field(description=_CP_RUN_DOC)] = "",
        state: Annotated[_SampleText, Field(description=_CP_STATE_DOC)] = "",
        capacity: Annotated[_SampleText, Field(description=_CP_CAPACITY_DOC)] = "",
        provider: Annotated[_SampleText, Field(description=_CP_PROVIDER_DOC)] = "",
        keys: Annotated[_SampleTexts, Field(description=_CP_KEYS_DOC)] = None,
        gpu: Annotated[_SampleText, Field(description=_CP_GPU_DOC)] = "",
        since: Annotated[_SampleText, Field(description=_CP_SINCE_DOC)] = "",
        until: Annotated[_SampleText, Field(description=_CP_UNTIL_DOC)] = "",
        bucket: Annotated[_SampleText, Field(description=_CP_BUCKET_DOC)] = "",
        include_cleared: Annotated[bool, Field(description=_CP_INCLUDE_CLEARED_DOC)] = False,
        token_budget: Annotated[TokenBudget, Field(description=_RESP_BUDGET_DOC)] = 2000,
        cursor: Annotated[str | None, Field(description=_RESP_CURSOR_DOC)] = None,
    ) -> dict:
        query = ComputeQuery(
            cluster=cluster, machine=machine, run=run, state=state, capacity=capacity, provider=provider,
            keys=list(keys or ()), gpu=gpu, from_at=since, to_at=until, bucket=bucket,
            should_include_cleared=include_cleared, cursor=cursor, token_budget=token_budget,
        )  # fmt: skip
        with svc() as service:
            return service.read_compute(view, query)
