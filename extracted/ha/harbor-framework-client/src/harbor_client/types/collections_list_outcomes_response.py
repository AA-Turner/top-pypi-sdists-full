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


class CollectionsListOutcomesResponse(BaseModel):
    """CollectionsListOutcomesResponse

    :param items: items
    :type items: List[CollectionsListOutcomesResponseItemsItem]
    :param total: total
    :type total: CollectionsListOutcomesResponseTotal
    :param total_rows: total_rows
    :type total_rows: CollectionsListOutcomesResponseTotalRows
    :param summary: summary
    :type summary: CollectionsListOutcomesResponseSummary
    :param next_cursor: Opaque cursor for the next page, or null on the last page. Pass it back unchanged as cursor; its contents and format may change without notice.
    :type next_cursor: str
    :param prev_cursor: Opaque cursor for the previous page, or null on the first page. Pass it back unchanged as cursor; its contents and format may change without notice.
    :type prev_cursor: str
    :param pagination: pagination, defaults to None
    :type pagination: CollectionsListOutcomesResponsePagination, optional
    """

    items: List[CollectionsListOutcomesResponseItemsItem]
    total: CollectionsListOutcomesResponseTotal
    total_rows: CollectionsListOutcomesResponseTotalRows
    summary: CollectionsListOutcomesResponseSummary
    next_cursor: Optional[str] = Field(
        description="Opaque cursor for the next page, or null on the last page. Pass it back unchanged as cursor; its contents and format may change without notice."
    )
    prev_cursor: Optional[str] = Field(
        description="Opaque cursor for the previous page, or null on the first page. Pass it back unchanged as cursor; its contents and format may change without notice."
    )
    pagination: Optional[CollectionsListOutcomesResponsePagination] = Field(
        default=None
    )


class CollectionsListOutcomesResponseItemsItem(BaseModel):
    """CollectionsListOutcomesResponseItemsItem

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
    :type reward: CollectionsListOutcomesResponseItemsItemReward
    :param evals: evals
    :type evals: Dict[str, EvaluationMetricSet]
    :param input_tokens: input_tokens
    :type input_tokens: CollectionsListOutcomesResponseItemsItemInputTokens
    :param output_tokens: output_tokens
    :type output_tokens: CollectionsListOutcomesResponseItemsItemOutputTokens
    :param cache_tokens: cache_tokens
    :type cache_tokens: CollectionsListOutcomesResponseItemsItemCacheTokens
    :param cache_write_tokens: cache_write_tokens
    :type cache_write_tokens: CollectionsListOutcomesResponseItemsItemCacheWriteTokens
    :param cost_usd: cost_usd
    :type cost_usd: CollectionsListOutcomesResponseItemsItemCostUsd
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
    :type attempt: CollectionsListOutcomesResponseItemsItemAttempt
    :param n_attempts: n_attempts
    :type n_attempts: CollectionsListOutcomesResponseItemsItemNAttempts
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
    reward: Optional[CollectionsListOutcomesResponseItemsItemReward]
    evals: Dict[str, EvaluationMetricSet]
    input_tokens: Optional[CollectionsListOutcomesResponseItemsItemInputTokens]
    output_tokens: Optional[CollectionsListOutcomesResponseItemsItemOutputTokens]
    cache_tokens: Optional[CollectionsListOutcomesResponseItemsItemCacheTokens]
    cache_write_tokens: Optional[
        CollectionsListOutcomesResponseItemsItemCacheWriteTokens
    ]
    cost_usd: Optional[CollectionsListOutcomesResponseItemsItemCostUsd]
    error_type: Optional[str]
    started_at: Optional[str]
    finished_at: Optional[str]
    status: str
    hosted_error: Optional[str]
    attempt: CollectionsListOutcomesResponseItemsItemAttempt
    n_attempts: CollectionsListOutcomesResponseItemsItemNAttempts
    is_scored: bool
    job_id: str
    job_name: Optional[str]
    config_values: Dict[str, str]
    group_key: Dict[str, str]
    hosted_error_code: Optional[str]
    hosted_phase: Optional[str]
    is_paused: bool
    paused_at: Optional[str]


CollectionsListOutcomesResponseItemsItemRewardOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponseItemsItemReward
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponseItemsItemReward = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponseItemsItemReward
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponseItemsItemReward_adapter = TypeAdapter(
    CollectionsListOutcomesResponseItemsItemReward
)


CollectionsListOutcomesResponseItemsItemInputTokensOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponseItemsItemInputTokens
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponseItemsItemInputTokens = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponseItemsItemInputTokens
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponseItemsItemInputTokens_adapter = TypeAdapter(
    CollectionsListOutcomesResponseItemsItemInputTokens
)


CollectionsListOutcomesResponseItemsItemOutputTokensOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponseItemsItemOutputTokens
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponseItemsItemOutputTokens = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponseItemsItemOutputTokens
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponseItemsItemOutputTokens_adapter = TypeAdapter(
    CollectionsListOutcomesResponseItemsItemOutputTokens
)


CollectionsListOutcomesResponseItemsItemCacheTokensOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponseItemsItemCacheTokens
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponseItemsItemCacheTokens = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponseItemsItemCacheTokens
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponseItemsItemCacheTokens_adapter = TypeAdapter(
    CollectionsListOutcomesResponseItemsItemCacheTokens
)


CollectionsListOutcomesResponseItemsItemCacheWriteTokensOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponseItemsItemCacheWriteTokens
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponseItemsItemCacheWriteTokens = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponseItemsItemCacheWriteTokens
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponseItemsItemCacheWriteTokens_adapter = TypeAdapter(
    CollectionsListOutcomesResponseItemsItemCacheWriteTokens
)


CollectionsListOutcomesResponseItemsItemCostUsdOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponseItemsItemCostUsd
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponseItemsItemCostUsd = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponseItemsItemCostUsd
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponseItemsItemCostUsd_adapter = TypeAdapter(
    CollectionsListOutcomesResponseItemsItemCostUsd
)


CollectionsListOutcomesResponseItemsItemAttemptOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponseItemsItemAttempt
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponseItemsItemAttempt = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponseItemsItemAttempt
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponseItemsItemAttempt_adapter = TypeAdapter(
    CollectionsListOutcomesResponseItemsItemAttempt
)


CollectionsListOutcomesResponseItemsItemNAttemptsOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponseItemsItemNAttempts
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponseItemsItemNAttempts = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponseItemsItemNAttempts
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponseItemsItemNAttempts_adapter = TypeAdapter(
    CollectionsListOutcomesResponseItemsItemNAttempts
)


# Rebuild model to resolve forward references from submodels
CollectionsListOutcomesResponseItemsItem.model_rebuild()


CollectionsListOutcomesResponseTotalOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponseTotal
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponseTotal = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponseTotal
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponseTotal_adapter = TypeAdapter(
    CollectionsListOutcomesResponseTotal
)


CollectionsListOutcomesResponseTotalRowsOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponseTotalRows
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponseTotalRows = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponseTotalRows
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponseTotalRows_adapter = TypeAdapter(
    CollectionsListOutcomesResponseTotalRows
)


class CollectionsListOutcomesResponseSummary(BaseModel):
    """CollectionsListOutcomesResponseSummary

    :param reward: reward
    :type reward: str
    :param reward_names: reward_names
    :type reward_names: List[str]
    :param min: min
    :type min: CollectionsListOutcomesResponseSummaryMin
    :param max: max
    :type max: CollectionsListOutcomesResponseSummaryMax
    :param values: values
    :type values: List[CollectionsListOutcomesResponseSummaryValuesItem]
    :param legend: legend
    :type legend: Dict[str, CollectionsListOutcomesResponseSummaryLegendValue]
    :param config_keys: config_keys
    :type config_keys: List[str]
    :param row_keys: Ordered identities of the complete row groups returned on this page.
    :type row_keys: List[List[CollectionsListOutcomesResponseSummaryRowKeysItemItem]]
    """

    reward: str
    reward_names: List[str]
    min: Optional[CollectionsListOutcomesResponseSummaryMin]
    max: Optional[CollectionsListOutcomesResponseSummaryMax]
    values: List[CollectionsListOutcomesResponseSummaryValuesItem]
    legend: Dict[str, CollectionsListOutcomesResponseSummaryLegendValue]
    config_keys: List[str]
    row_keys: List[List[CollectionsListOutcomesResponseSummaryRowKeysItemItem]] = Field(
        description="Ordered identities of the complete row groups returned on this page."
    )


CollectionsListOutcomesResponseSummaryMinOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponseSummaryMin
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponseSummaryMin = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponseSummaryMin
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponseSummaryMin_adapter = TypeAdapter(
    CollectionsListOutcomesResponseSummaryMin
)


CollectionsListOutcomesResponseSummaryMaxOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponseSummaryMax
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponseSummaryMax = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponseSummaryMax
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponseSummaryMax_adapter = TypeAdapter(
    CollectionsListOutcomesResponseSummaryMax
)


CollectionsListOutcomesResponseSummaryValuesItemOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponseSummaryValuesItem
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponseSummaryValuesItem = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponseSummaryValuesItem
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponseSummaryValuesItem_adapter = TypeAdapter(
    CollectionsListOutcomesResponseSummaryValuesItem
)


CollectionsListOutcomesResponseSummaryLegendValueOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponseSummaryLegendValue
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponseSummaryLegendValue = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponseSummaryLegendValue
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponseSummaryLegendValue_adapter = TypeAdapter(
    CollectionsListOutcomesResponseSummaryLegendValue
)


# Union type for CollectionsListOutcomesResponseSummaryRowKeysItemItem
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponseSummaryRowKeysItemItem = Union[str, List[str]]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponseSummaryRowKeysItemItem
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponseSummaryRowKeysItemItem_adapter = TypeAdapter(
    CollectionsListOutcomesResponseSummaryRowKeysItemItem
)


# Rebuild model to resolve forward references from submodels
CollectionsListOutcomesResponseSummary.model_rebuild()


class CollectionsListOutcomesResponsePagination(BaseModel):
    """CollectionsListOutcomesResponsePagination

    :param page: page
    :type page: CollectionsListOutcomesResponsePaginationPage
    :param page_size: page_size
    :type page_size: CollectionsListOutcomesResponsePaginationPageSize
    :param row_offset: row_offset
    :type row_offset: CollectionsListOutcomesResponsePaginationRowOffset
    :param total_pages: total_pages
    :type total_pages: CollectionsListOutcomesResponsePaginationTotalPages
    """

    page: CollectionsListOutcomesResponsePaginationPage
    page_size: CollectionsListOutcomesResponsePaginationPageSize
    row_offset: CollectionsListOutcomesResponsePaginationRowOffset
    total_pages: CollectionsListOutcomesResponsePaginationTotalPages


CollectionsListOutcomesResponsePaginationPageOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponsePaginationPage
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponsePaginationPage = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponsePaginationPage
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponsePaginationPage_adapter = TypeAdapter(
    CollectionsListOutcomesResponsePaginationPage
)


CollectionsListOutcomesResponsePaginationPageSizeOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponsePaginationPageSize
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponsePaginationPageSize = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponsePaginationPageSize
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponsePaginationPageSize_adapter = TypeAdapter(
    CollectionsListOutcomesResponsePaginationPageSize
)


CollectionsListOutcomesResponsePaginationRowOffsetOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponsePaginationRowOffset
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponsePaginationRowOffset = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponsePaginationRowOffset
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponsePaginationRowOffset_adapter = TypeAdapter(
    CollectionsListOutcomesResponsePaginationRowOffset
)


CollectionsListOutcomesResponsePaginationTotalPagesOne = typing.Union[
    typing.Literal["Infinity", "-Infinity", "NaN"], typing.Any
]


# Union type for CollectionsListOutcomesResponsePaginationTotalPages
# Pydantic will attempt to validate against each type in order
CollectionsListOutcomesResponsePaginationTotalPages = Union[float, str]
# TypeAdapter for runtime validation of CollectionsListOutcomesResponsePaginationTotalPages
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

CollectionsListOutcomesResponsePaginationTotalPages_adapter = TypeAdapter(
    CollectionsListOutcomesResponsePaginationTotalPages
)


# Rebuild model to resolve forward references from submodels
CollectionsListOutcomesResponsePagination.model_rebuild()


# Rebuild model to resolve forward references from submodels
CollectionsListOutcomesResponse.model_rebuild()
