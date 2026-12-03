from __future__ import annotations
import typing
from typing import Union
from typing import List
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Annotated
from pydantic import TypeAdapter
from typing import Dict
from .utils.base_model import BaseModel
from .evaluation_metric_set import EvaluationMetricSet


class JobsListOutcomesResponse(BaseModel):
    """JobsListOutcomesResponse

    :param items: items
    :type items: List[JobsListOutcomesResponseItemsItem]
    :param total: total
    :type total: JobsListOutcomesResponseTotal
    :param total_rows: total_rows
    :type total_rows: JobsListOutcomesResponseTotalRows
    :param summary: summary
    :type summary: JobsListOutcomesResponseSummary
    :param next_cursor: Opaque cursor for the next page, or null on the last page. Pass it back unchanged as cursor; its contents and format may change without notice.
    :type next_cursor: str
    :param prev_cursor: Opaque cursor for the previous page, or null on the first page. Pass it back unchanged as cursor; its contents and format may change without notice.
    :type prev_cursor: str
    :param pagination: pagination, defaults to None
    :type pagination: JobsListOutcomesResponsePagination, optional
    """

    items: List[JobsListOutcomesResponseItemsItem]
    total: JobsListOutcomesResponseTotal
    total_rows: JobsListOutcomesResponseTotalRows
    summary: JobsListOutcomesResponseSummary
    next_cursor: Optional[str] = Field(
        description="Opaque cursor for the next page, or null on the last page. Pass it back unchanged as cursor; its contents and format may change without notice."
    )
    prev_cursor: Optional[str] = Field(
        description="Opaque cursor for the previous page, or null on the first page. Pass it back unchanged as cursor; its contents and format may change without notice."
    )
    pagination: Optional[JobsListOutcomesResponsePagination] = Field(default=None)


class JobsListOutcomesResponseItemsItem(BaseModel):
    """JobsListOutcomesResponseItemsItem

    :param id: id
    :type id: str
    :param name: name
    :type name: str
    :param task_name: task_name
    :type task_name: str
    :param source: source
    :type source: str
    :param agent_name: agent_name
    :type agent_name: str
    :param agent_version: agent_version
    :type agent_version: str
    :param model_provider: model_provider
    :type model_provider: str
    :param model_name: model_name
    :type model_name: str
    :param reward: reward
    :type reward: JobsListOutcomesResponseItemsItemReward
    :param evals: evals
    :type evals: Dict[str, EvaluationMetricSet]
    :param input_tokens: input_tokens
    :type input_tokens: JobsListOutcomesResponseItemsItemInputTokens
    :param output_tokens: output_tokens
    :type output_tokens: JobsListOutcomesResponseItemsItemOutputTokens
    :param cache_tokens: cache_tokens
    :type cache_tokens: JobsListOutcomesResponseItemsItemCacheTokens
    :param cache_write_tokens: cache_write_tokens
    :type cache_write_tokens: JobsListOutcomesResponseItemsItemCacheWriteTokens
    :param cost_usd: cost_usd
    :type cost_usd: JobsListOutcomesResponseItemsItemCostUsd
    :param error_type: error_type
    :type error_type: str
    :param started_at: started_at
    :type started_at: str
    :param finished_at: finished_at
    :type finished_at: str
    :param status: status
    :type status: str
    :param hosted_error: hosted_error
    :type hosted_error: str
    :param attempt: attempt
    :type attempt: JobsListOutcomesResponseItemsItemAttempt
    :param n_attempts: n_attempts
    :type n_attempts: JobsListOutcomesResponseItemsItemNAttempts
    :param is_scored: is_scored
    :type is_scored: bool
    :param job_id: job_id
    :type job_id: str
    :param job_name: job_name
    :type job_name: str
    :param config_values: config_values
    :type config_values: Dict[str, str]
    :param group_key: group_key
    :type group_key: Dict[str, str]
    :param hosted_error_code: hosted_error_code
    :type hosted_error_code: str
    :param hosted_phase: hosted_phase
    :type hosted_phase: str
    :param is_paused: is_paused
    :type is_paused: bool
    :param paused_at: paused_at
    :type paused_at: str
    """

    id: str
    name: str
    task_name: str
    source: Optional[str]
    agent_name: Optional[str]
    agent_version: Optional[str]
    model_provider: Optional[str]
    model_name: Optional[str]
    reward: Optional[JobsListOutcomesResponseItemsItemReward]
    evals: Dict[str, EvaluationMetricSet]
    input_tokens: Optional[JobsListOutcomesResponseItemsItemInputTokens]
    output_tokens: Optional[JobsListOutcomesResponseItemsItemOutputTokens]
    cache_tokens: Optional[JobsListOutcomesResponseItemsItemCacheTokens]
    cache_write_tokens: Optional[JobsListOutcomesResponseItemsItemCacheWriteTokens]
    cost_usd: Optional[JobsListOutcomesResponseItemsItemCostUsd]
    error_type: Optional[str]
    started_at: Optional[str]
    finished_at: Optional[str]
    status: str
    hosted_error: Optional[str]
    attempt: JobsListOutcomesResponseItemsItemAttempt
    n_attempts: JobsListOutcomesResponseItemsItemNAttempts
    is_scored: bool
    job_id: str
    job_name: Optional[str]
    config_values: Dict[str, str]
    group_key: Dict[str, str]
    hosted_error_code: Optional[str]
    hosted_phase: Optional[str]
    is_paused: bool
    paused_at: Optional[str]


JobsListOutcomesResponseItemsItemRewardOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponseItemsItemReward
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponseItemsItemReward = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponseItemsItemReward
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponseItemsItemReward_adapter = TypeAdapter(
    JobsListOutcomesResponseItemsItemReward
)


JobsListOutcomesResponseItemsItemInputTokensOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponseItemsItemInputTokens
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponseItemsItemInputTokens = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponseItemsItemInputTokens
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponseItemsItemInputTokens_adapter = TypeAdapter(
    JobsListOutcomesResponseItemsItemInputTokens
)


JobsListOutcomesResponseItemsItemOutputTokensOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponseItemsItemOutputTokens
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponseItemsItemOutputTokens = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponseItemsItemOutputTokens
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponseItemsItemOutputTokens_adapter = TypeAdapter(
    JobsListOutcomesResponseItemsItemOutputTokens
)


JobsListOutcomesResponseItemsItemCacheTokensOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponseItemsItemCacheTokens
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponseItemsItemCacheTokens = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponseItemsItemCacheTokens
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponseItemsItemCacheTokens_adapter = TypeAdapter(
    JobsListOutcomesResponseItemsItemCacheTokens
)


JobsListOutcomesResponseItemsItemCacheWriteTokensOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponseItemsItemCacheWriteTokens
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponseItemsItemCacheWriteTokens = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponseItemsItemCacheWriteTokens
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponseItemsItemCacheWriteTokens_adapter = TypeAdapter(
    JobsListOutcomesResponseItemsItemCacheWriteTokens
)


JobsListOutcomesResponseItemsItemCostUsdOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponseItemsItemCostUsd
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponseItemsItemCostUsd = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponseItemsItemCostUsd
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponseItemsItemCostUsd_adapter = TypeAdapter(
    JobsListOutcomesResponseItemsItemCostUsd
)


JobsListOutcomesResponseItemsItemAttemptOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponseItemsItemAttempt
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponseItemsItemAttempt = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponseItemsItemAttempt
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponseItemsItemAttempt_adapter = TypeAdapter(
    JobsListOutcomesResponseItemsItemAttempt
)


JobsListOutcomesResponseItemsItemNAttemptsOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponseItemsItemNAttempts
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponseItemsItemNAttempts = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponseItemsItemNAttempts
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponseItemsItemNAttempts_adapter = TypeAdapter(
    JobsListOutcomesResponseItemsItemNAttempts
)


# Rebuild model to resolve forward references from submodels
JobsListOutcomesResponseItemsItem.model_rebuild()


JobsListOutcomesResponseTotalOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponseTotal
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponseTotal = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponseTotal
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponseTotal_adapter = TypeAdapter(JobsListOutcomesResponseTotal)


JobsListOutcomesResponseTotalRowsOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponseTotalRows
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponseTotalRows = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponseTotalRows
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponseTotalRows_adapter = TypeAdapter(
    JobsListOutcomesResponseTotalRows
)


class JobsListOutcomesResponseSummary(BaseModel):
    """JobsListOutcomesResponseSummary

    :param reward: reward
    :type reward: str
    :param reward_names: reward_names
    :type reward_names: List[str]
    :param min: min
    :type min: JobsListOutcomesResponseSummaryMin
    :param max: max
    :type max: JobsListOutcomesResponseSummaryMax
    :param values: values
    :type values: List[JobsListOutcomesResponseSummaryValuesItem]
    :param legend: legend
    :type legend: Dict[str, JobsListOutcomesResponseSummaryLegendValue]
    :param config_keys: config_keys
    :type config_keys: List[str]
    :param row_keys: Ordered identities of the complete row groups returned on this page.
    :type row_keys: List[List[JobsListOutcomesResponseSummaryRowKeysItemItem]]
    """

    reward: str
    reward_names: List[str]
    min: Optional[JobsListOutcomesResponseSummaryMin]
    max: Optional[JobsListOutcomesResponseSummaryMax]
    values: List[JobsListOutcomesResponseSummaryValuesItem]
    legend: Dict[str, JobsListOutcomesResponseSummaryLegendValue]
    config_keys: List[str]
    row_keys: List[List[JobsListOutcomesResponseSummaryRowKeysItemItem]] = Field(
        description="Ordered identities of the complete row groups returned on this page."
    )


JobsListOutcomesResponseSummaryMinOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponseSummaryMin
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponseSummaryMin = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponseSummaryMin
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponseSummaryMin_adapter = TypeAdapter(
    JobsListOutcomesResponseSummaryMin
)


JobsListOutcomesResponseSummaryMaxOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponseSummaryMax
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponseSummaryMax = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponseSummaryMax
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponseSummaryMax_adapter = TypeAdapter(
    JobsListOutcomesResponseSummaryMax
)


JobsListOutcomesResponseSummaryValuesItemOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponseSummaryValuesItem
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponseSummaryValuesItem = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponseSummaryValuesItem
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponseSummaryValuesItem_adapter = TypeAdapter(
    JobsListOutcomesResponseSummaryValuesItem
)


JobsListOutcomesResponseSummaryLegendValueOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponseSummaryLegendValue
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponseSummaryLegendValue = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponseSummaryLegendValue
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponseSummaryLegendValue_adapter = TypeAdapter(
    JobsListOutcomesResponseSummaryLegendValue
)


# Union type for JobsListOutcomesResponseSummaryRowKeysItemItem
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponseSummaryRowKeysItemItem = Union[str, List[str]]
# TypeAdapter for runtime validation of JobsListOutcomesResponseSummaryRowKeysItemItem
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponseSummaryRowKeysItemItem_adapter = TypeAdapter(
    JobsListOutcomesResponseSummaryRowKeysItemItem
)


# Rebuild model to resolve forward references from submodels
JobsListOutcomesResponseSummary.model_rebuild()


class JobsListOutcomesResponsePagination(BaseModel):
    """JobsListOutcomesResponsePagination

    :param page: page
    :type page: JobsListOutcomesResponsePaginationPage
    :param page_size: page_size
    :type page_size: JobsListOutcomesResponsePaginationPageSize
    :param row_offset: row_offset
    :type row_offset: JobsListOutcomesResponsePaginationRowOffset
    :param total_pages: total_pages
    :type total_pages: JobsListOutcomesResponsePaginationTotalPages
    """

    page: JobsListOutcomesResponsePaginationPage
    page_size: JobsListOutcomesResponsePaginationPageSize
    row_offset: JobsListOutcomesResponsePaginationRowOffset
    total_pages: JobsListOutcomesResponsePaginationTotalPages


JobsListOutcomesResponsePaginationPageOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponsePaginationPage
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponsePaginationPage = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponsePaginationPage
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponsePaginationPage_adapter = TypeAdapter(
    JobsListOutcomesResponsePaginationPage
)


JobsListOutcomesResponsePaginationPageSizeOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponsePaginationPageSize
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponsePaginationPageSize = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponsePaginationPageSize
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponsePaginationPageSize_adapter = TypeAdapter(
    JobsListOutcomesResponsePaginationPageSize
)


JobsListOutcomesResponsePaginationRowOffsetOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponsePaginationRowOffset
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponsePaginationRowOffset = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponsePaginationRowOffset
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponsePaginationRowOffset_adapter = TypeAdapter(
    JobsListOutcomesResponsePaginationRowOffset
)


JobsListOutcomesResponsePaginationTotalPagesOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for JobsListOutcomesResponsePaginationTotalPages
# Pydantic will attempt to validate against each type in order
JobsListOutcomesResponsePaginationTotalPages = Union[float, str]
# TypeAdapter for runtime validation of JobsListOutcomesResponsePaginationTotalPages
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

JobsListOutcomesResponsePaginationTotalPages_adapter = TypeAdapter(
    JobsListOutcomesResponsePaginationTotalPages
)


# Rebuild model to resolve forward references from submodels
JobsListOutcomesResponsePagination.model_rebuild()


# Rebuild model to resolve forward references from submodels
JobsListOutcomesResponse.model_rebuild()
