"""Register the read-only `episodes` tool: an RL run's episodes, task rows, live rollouts and weights
(`tools/reads/samples/episodes.py`). Its views were `samples` views until 2026-12-18 (`MOVED_VIEWS`)."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from probe.mcp.server.limits import TokenBudget
from probe.mcp.server.samples_args import _EpisodeKey, _SampleText, _SampleTexts, _SnapshotText, _TaskKey
from probe.mcp.server.tool_runner import _tool
from probe.mcp.server.tool_text import (
    EPISODES_DESCRIPTION,
    _EP_AFTER_DOC,
    _EP_DIRECTION_DOC,
    _EP_EPISODE_DOC,
    _EP_EPOCH_OF_DOC,
    _EP_FILTER_DOC,
    _EP_GROUP_BY_DOC,
    _EP_HUNG_AFTER_DOC,
    _EP_LIMIT_DOC,
    _EP_MIXED_ONLY_DOC,
    _EP_ORDER_DOC,
    _EP_ROLLOUT_DOC,
    _EP_SAMPLE_DOC,
    _EP_SEARCH_DOC,
    _EP_SNAPSHOT_DOC,
    _EP_SORT_DOC,
    _EP_SPLIT_DOC,
    _EP_STATE_DOC,
    _EP_STEP_DOC,
    _EP_TASK_DOC,
    _EP_TASK_SEARCH_DOC,
    _EP_TEXT_DOC,
    _EP_THEN_BY_DOC,
    _EP_VIEW_DOC,
    _RESP_BUDGET_DOC,
    _RESP_CURSOR_DOC,
    _SM_RUN_DOC,
)
from probe.mcp.tools.reads.samples import EpisodesView, SamplesQuery, SamplesSort, SortDirection


def register_episodes(mcp, svc) -> None:
    """Register `episodes`, read-only. `svc` is the server's service lease (`create_server`)."""

    @mcp.tool(description=EPISODES_DESCRIPTION)
    @_tool
    def episodes(
        view: Annotated[EpisodesView, Field(description=_EP_VIEW_DOC)],
        run: Annotated[_SampleText, Field(description=_SM_RUN_DOC)] = "",
        episode: Annotated[_EpisodeKey, Field(description=_EP_EPISODE_DOC)] = "",
        epoch_of: Annotated[_SampleText, Field(description=_EP_EPOCH_OF_DOC)] = "",
        sample: Annotated[_SampleText, Field(description=_EP_SAMPLE_DOC)] = "",
        rollout: Annotated[_SampleText, Field(description=_EP_ROLLOUT_DOC)] = "",
        task: Annotated[_TaskKey, Field(description=_EP_TASK_DOC)] = "",
        step: Annotated[Annotated[int, Field(ge=0)] | Literal["all"] | None, Field(description=_EP_STEP_DOC)] = None,
        split: Annotated[_SampleText, Field(description=_EP_SPLIT_DOC)] = "",
        group_by: Annotated[_SampleText, Field(description=_EP_GROUP_BY_DOC)] = "",
        order: Annotated[_SampleText, Field(description=_EP_ORDER_DOC)] = "",
        text: Annotated[int | None, Field(ge=0, le=1_000_000, description=_EP_TEXT_DOC)] = None,
        state: Annotated[_SampleTexts, Field(description=_EP_STATE_DOC)] = None,
        hung_after: Annotated[_SampleText, Field(description=_EP_HUNG_AFTER_DOC)] = "",
        after: Annotated[int | None, Field(ge=0, description=_EP_AFTER_DOC)] = None,
        filter: Annotated[_SampleText, Field(max_length=64, description=_EP_FILTER_DOC)] = "",
        search: Annotated[_SampleText, Field(description=_EP_SEARCH_DOC)] = "",
        task_search: Annotated[_SampleText, Field(description=_EP_TASK_SEARCH_DOC)] = "",
        mixed_only: Annotated[bool | None, Field(description=_EP_MIXED_ONLY_DOC)] = None,
        snapshot: Annotated[_SnapshotText, Field(description=_EP_SNAPSHOT_DOC)] = "",
        sort: Annotated[SamplesSort | None, Field(description=_EP_SORT_DOC)] = None,
        direction: Annotated[SortDirection | None, Field(description=_EP_DIRECTION_DOC)] = None,
        then_by: Annotated[_SampleText, Field(max_length=512, description=_EP_THEN_BY_DOC)] = "",
        limit: Annotated[int | None, Field(ge=1, le=1000, description=_EP_LIMIT_DOC)] = None,
        token_budget: Annotated[TokenBudget, Field(description=_RESP_BUDGET_DOC)] = 2000,
        cursor: Annotated[str | None, Field(description=_RESP_CURSOR_DOC)] = None,
    ) -> dict:
        query = SamplesQuery(
            run=run, episode=episode, epoch_of=epoch_of, sample=sample, rollout=rollout, task=task, step=step,
            split=split, group_by=group_by, order=order, text=text, state=list(state or ()), hung_after=hung_after,
            after=after, filter=filter, search=search, task_search=task_search, show_mixed_only=mixed_only,
            snapshot=snapshot, sort=sort or "", direction=direction or "", then_by=then_by, cursor=cursor,
            limit=limit,
        )  # fmt: skip
        with svc() as service:
            return service.read_episodes(view, query)
