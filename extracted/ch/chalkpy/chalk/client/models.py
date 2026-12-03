from __future__ import annotations

import abc
import dataclasses
import json
import os
import traceback
import uuid
from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta, timezone
from enum import Enum, IntEnum
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Literal, Optional, Tuple, TypeAlias, Union

import numpy as np

from chalk.byte_transmit.model import ByteBaseModel, ByteDict
from chalk.client._internal_models.models import OfflineQueryGivensVersion
from chalk.features import Feature
from chalk.features._encoding.json import FeatureEncodingOptions
from chalk.features.resolver import Resolver
from chalk.features.tag import EnvironmentId
from chalk.ml import ModelEncoding, ModelType
from chalk.ml.utils import ModelClass
from chalk.prompts import Prompt
from chalk.queries.query_context import ContextJsonDict
from chalk.utils.df_utils import read_parquet
from chalk.utils.duration import timedelta_to_duration
from chalk.utils.missing_dependency import missing_dependency_exception
from chalk.utils.pandas_utils import require_pandas
from chalk.utils.pydanticutil.sdk import USE_PYDANTIC_V2

if TYPE_CHECKING:
    import pandas as pd
    import polars as pl
    from chalkcompute import RetryPolicy  # pyright: ignore[reportMissingImports]
    from pydantic import BaseModel, Extra, Field, validator

    from chalk._reporting.models import BatchOpKind, BatchOpStatus
    from chalk.client.model_deployment import ModelDeployment

    def root_validator(*, skip_on_failure: bool) -> Callable[[Any], Any]:
        def _identity(x: Any) -> Any:
            return x

        return _identity

    def field_serializer(_: str, **kwargs: Any) -> Callable[[Any], Any]:
        def _identity(x: Any) -> Any:
            return x

        return _identity

else:
    from chalk.utils.pydanticutil.sdk import BaseModel, Extra, Field, root_validator, validator

    if USE_PYDANTIC_V2:
        from pydantic import field_serializer

MAX_STR_LENGTH = 10_000

CPU_REGEX = r"^(\d+(\.\d+)?m?)$"
MEMORY_REGEX = r"^\d+([EPTGMK]i|[EPTGMk])?$"

TIMEDELTA_PREFIX = "delta:"  # used to disambiguate datetimes and timedeltas in string form

FeatureReference: TypeAlias = Union[str, Any]
UnloadResolvers: TypeAlias = Literal["*"] | Sequence[Resolver | str] | Mapping[Resolver | str, tuple[Any, ...]] | None

_CHALK_DEBUG_FULL_TRACE = os.getenv("CHALK_DEBUG_FULL_TRACE") == "1"


def _category_for_error_code(c: Union[ErrorCode, str]) -> ErrorCodeCategory:
    c = ErrorCode[c]
    return {
        ErrorCode.PARSE_FAILED: ErrorCodeCategory.REQUEST,
        ErrorCode.RESOLVER_NOT_FOUND: ErrorCodeCategory.REQUEST,
        ErrorCode.INVALID_QUERY: ErrorCodeCategory.REQUEST,
        ErrorCode.VALIDATION_FAILED: ErrorCodeCategory.FIELD,
        ErrorCode.RESOLVER_FAILED: ErrorCodeCategory.FIELD,
        ErrorCode.RESOLVER_TIMED_OUT: ErrorCodeCategory.FIELD,
        ErrorCode.UPSTREAM_FAILED: ErrorCodeCategory.FIELD,
        ErrorCode.UNAUTHENTICATED: ErrorCodeCategory.NETWORK,
        ErrorCode.UNAUTHORIZED: ErrorCodeCategory.NETWORK,
        ErrorCode.INTERNAL_SERVER_ERROR: ErrorCodeCategory.NETWORK,
        ErrorCode.CANCELLED: ErrorCodeCategory.NETWORK,
        ErrorCode.DEADLINE_EXCEEDED: ErrorCodeCategory.NETWORK,
    }[c]


class OnlineQueryContext(BaseModel):
    """Context in which to execute a query."""

    environment: Optional[str] = None
    """
    The environment under which to run the resolvers.
    API tokens can be scoped to an # environment.
    If no environment is specified in the query,
    but the token supports only a single environment,
    then that environment will be taken as the scope
    for executing the request.
    """

    tags: Optional[List[str]] = None
    """
    The tags used to scope the resolvers.
    More information at https://docs.chalk.ai/docs/resolver-tags
    """

    required_resolver_tags: Optional[List[str]] = None


class OfflineQueryContext(BaseModel):
    environment: Optional[str] = None
    """
    The environment under which to run the resolvers.
    API tokens can be scoped to an # environment.
    If no environment is specified in the query,
    but the token supports only a single environment,
    then that environment will be taken as the scope
    for executing the request.
    """


class ErrorCode(str, Enum):
    """The detailed error code.

    For a simpler category of error, see `ErrorCodeCategory`.
    """

    PARSE_FAILED = "PARSE_FAILED"
    """The query contained features that do not exist."""

    RESOLVER_NOT_FOUND = "RESOLVER_NOT_FOUND"
    """
    A resolver was required as part of running the dependency
    graph that could not be found.
    """

    INVALID_QUERY = "INVALID_QUERY"
    """
    The query is invalid. All supplied features need to be
    rooted in the same top-level entity.
    """

    VALIDATION_FAILED = "VALIDATION_FAILED"
    """
    A feature value did not match the expected schema
    (e.g. `incompatible type "int"; expected "str"`)
    """

    RESOLVER_FAILED = "RESOLVER_FAILED"
    """The resolver for a feature errored."""

    RESOLVER_TIMED_OUT = "RESOLVER_TIMED_OUT"
    """The resolver for a feature timed out."""

    UPSTREAM_FAILED = "UPSTREAM_FAILED"
    """
    A crash in a resolver that was to produce an input for
    the resolver crashed, and so the resolver could not run
    crashed, and so the resolver could not run.
    """

    UNAUTHENTICATED = "UNAUTHENTICATED"
    """The request was submitted with an invalid authentication header."""

    UNAUTHORIZED = "UNAUTHORIZED"
    """The supplied credentials do not provide the right authorization to execute the request."""

    INTERNAL_SERVER_ERROR = "INTERNAL_SERVER_ERROR"
    """An unspecified error occurred."""

    CANCELLED = "CANCELLED"
    """The operation was cancelled, typically by the caller."""

    DEADLINE_EXCEEDED = "DEADLINE_EXCEEDED"
    """The deadline expired before the operation could complete."""


class ErrorCodeCategory(str, Enum):
    """The category of an error.

    For more detailed error information, see `ErrorCode`
    """

    REQUEST = "REQUEST"
    """
    Request errors are raised before execution of your
    resolver code. They may occur due to invalid feature
    names in the input or a request that cannot be satisfied
    by the resolvers you have defined.
    """

    FIELD = "FIELD"
    """
    Field errors are raised while running a feature resolver
    for a particular field. For this type of error, you'll
    find a feature and resolver attribute in the error type.
    When a feature resolver crashes, you will receive null
    value in the response. To differentiate from a resolver
    returning a null value and a failure in the resolver,
    you need to check the error schema.
    """

    NETWORK = "NETWORK"
    """
    Network errors are thrown outside your resolvers.
    For example, your request was unauthenticated,
    connection failed, or an error occurred within Chalk.
    """


class ChalkException(BaseModel, frozen=True):
    """Information about an exception from a resolver run."""

    kind: str
    """The name of the class of the exception."""

    message: str
    """The message taken from the exception."""

    stacktrace: str
    """The stacktrace produced by the code."""

    internal_stacktrace: Optional[str] = None
    """The stacktrace produced by the code, full detail."""

    @classmethod
    def from_exception(cls, exc: BaseException) -> "ChalkException":
        return ChalkException.create(
            kind=type(exc).__name__,
            message=str(exc),
            stacktrace="".join(traceback.format_exception(exc)),
        )

    @classmethod
    def create(
        cls,
        kind: str,
        message: str,
        stacktrace: str,
        internal_stacktrace: Optional[str] = None,
    ) -> "ChalkException":
        return ChalkException(
            kind=kind,
            message=message[0:MAX_STR_LENGTH],
            stacktrace=stacktrace[-MAX_STR_LENGTH:],
            internal_stacktrace=internal_stacktrace[-MAX_STR_LENGTH:] if internal_stacktrace is not None else None,
        )


class ChalkError(BaseModel, frozen=True):
    """
    The `ChalkError` describes an error from running a resolver
    or from a feature that can't be validated.
    """

    code: ErrorCode
    """The type of the error."""

    category: ErrorCodeCategory = ErrorCodeCategory.NETWORK
    """
    The category of the error, given in the type field for the error codes.
    This will be one of "REQUEST", "NETWORK", and "FIELD".
    """

    message: str
    """A readable description of the error message."""

    display_primary_key: Optional[str] = None
    """
    A human-readable hint that can be used to identify the entity that this error is associated with.
    """

    display_primary_key_fqn: Optional[str] = None
    """
    If provided, can be used to add additional context to 'display_primary_key'.
    """

    exception: Optional[ChalkException] = None
    """The exception that caused the failure, if applicable."""

    feature: Optional[str] = None
    """
    The fully qualified name of the failing feature, e.g. `user.identity.has_voip_phone`.
    """

    resolver: Optional[str] = None
    """
    The fully qualified name of the failing resolver, e.g. `my.project.get_fraud_score`.
    """

    def is_resolver_runtime_error(self) -> bool:
        """
        Returns True if the error indicates an issue with user's resolver, rather than an internal Chalk failure.
        """
        return self.code in (ErrorCode.RESOLVER_FAILED, ErrorCode.RESOLVER_TIMED_OUT, ErrorCode.UPSTREAM_FAILED)

    def copy_for_feature(self, feature: str) -> "ChalkError":
        return self.copy(update={"feature": feature})

    def copy_for_pkey(self, pkey: Union[str, int]) -> "ChalkError":
        return self.copy(update={"display_primary_key": str(pkey)})

    @classmethod
    def create(
        cls,
        code: ErrorCode,
        message: str,
        category: Optional[ErrorCodeCategory] = None,
        display_primary_key: Optional[str] = None,
        display_primary_key_fqn: Optional[str] = None,
        exception: Optional[ChalkException] = None,
        feature: Optional[str] = None,
        resolver: Optional[str] = None,
    ) -> "ChalkError":
        category = category or _category_for_error_code(code)
        if not _CHALK_DEBUG_FULL_TRACE:
            # Truncate the message to a specified maximum length.
            message = message[0:MAX_STR_LENGTH]

        _HAS_CHALK_TRACE = "[has chalk trace]"
        if _CHALK_DEBUG_FULL_TRACE and _HAS_CHALK_TRACE not in message:
            # Include a stack trace if it's not already present and the super-verbose
            # full trace flag is enabled.
            import traceback

            formatted_stack = traceback.format_stack()[:-1]  # Exclude this validation function.
            start_stack_from = 0
            for i in range(len(formatted_stack)):
                if "run_endpoint_function" in formatted_stack[i]:
                    # This function occurs in the stack trace before the actual entry into the engine-
                    # everything before it is boilerplate.
                    start_stack_from = i + 1
            message = (
                f"{message}\n{_HAS_CHALK_TRACE}\n"
                + "[" * 200
                + "\n"
                + "\n".join(formatted_stack[start_stack_from:])
                + "\n"
                + "]" * 200
                + "\n"
            )

        return ChalkError(
            code=code,
            category=category,
            message=message,
            display_primary_key=display_primary_key,
            display_primary_key_fqn=display_primary_key_fqn,
            exception=exception,
            feature=feature,
            resolver=resolver,
        )

    @staticmethod
    def from_proto(proto_error: Any) -> "ChalkError":
        _ERROR_CODE_MAP = {
            0: ErrorCode.INTERNAL_SERVER_ERROR,  # UNSPECIFIED
            1: ErrorCode.PARSE_FAILED,
            2: ErrorCode.RESOLVER_NOT_FOUND,
            3: ErrorCode.INVALID_QUERY,
            4: ErrorCode.VALIDATION_FAILED,
            5: ErrorCode.RESOLVER_FAILED,
            6: ErrorCode.RESOLVER_TIMED_OUT,
            7: ErrorCode.UPSTREAM_FAILED,
            8: ErrorCode.UNAUTHENTICATED,
            9: ErrorCode.UNAUTHORIZED,
            10: ErrorCode.CANCELLED,
            11: ErrorCode.DEADLINE_EXCEEDED,
        }

        _ERROR_CATEGORY_MAP = {
            0: ErrorCodeCategory.NETWORK,  # UNSPECIFIED
            1: ErrorCodeCategory.REQUEST,
            2: ErrorCodeCategory.FIELD,
        }
        return ChalkError(
            code=_ERROR_CODE_MAP.get(int(proto_error.code), ErrorCode.INTERNAL_SERVER_ERROR),
            category=_ERROR_CATEGORY_MAP.get(int(proto_error.category), ErrorCodeCategory.NETWORK),
            message=proto_error.message,
            display_primary_key=proto_error.display_primary_key or None,
            display_primary_key_fqn=proto_error.display_primary_key_fqn or None,
            feature=proto_error.feature or None,
            resolver=proto_error.resolver or None,
        )

    if TYPE_CHECKING:
        # Defining __hash__ only when type checking
        # since pydantic provides a hash for frozen models
        def __hash__(self) -> int: ...


class ResolverRunStatus(str, Enum):
    """Status of a scheduled resolver run."""

    RECEIVED = "received"
    """The request to run the resolver has been received, and is running or scheduled."""

    SUCCEEDED = "succeeded"
    """The resolver run failed."""

    FAILED = "failed"
    """The resolver run succeeded."""


class ResolverRunResponse(BaseModel):
    """Status of a scheduled resolver run."""

    id: str
    """The ID of the resolver run."""

    status: ResolverRunStatus
    """The current status of the resolver run."""


class AggregateBackfillStatus(str, Enum):
    """Status of an aggregate backfill."""

    INITIALIZING = "initializing"
    """The backfill's jobs are being created."""

    INIT_FAILED = "init_failed"
    """The backfill's jobs could not be created."""

    SKIPPED = "skipped"
    """The backfill had no work to do."""

    QUEUED = "queued"
    """The backfill's jobs have been created and are waiting to run."""

    WORKING = "working"
    """The backfill's jobs are running."""

    COMPLETED = "completed"
    """Every job in the backfill finished successfully."""

    FAILED = "failed"
    """At least one job in the backfill failed."""

    CANCELED = "canceled"
    """The backfill was canceled before finishing."""

    UNKNOWN = "unknown"
    """The server reported a status this version of `chalkpy` does not recognize."""


class AggregateBackfillCostEstimate(BaseModel):
    """The planner's cost estimate for a single sub-backfill."""

    max_buckets: int
    """The largest number of tile buckets the sub-backfill could write."""

    expected_buckets: int
    """The number of tile buckets the sub-backfill is expected to write."""

    expected_bytes: int
    """The number of bytes the sub-backfill is expected to write."""

    expected_storage_cost: float
    """The expected storage cost, in dollars, of the data the sub-backfill writes."""

    expected_runtime: Optional[timedelta] = None
    """How long the sub-backfill is expected to take, if the planner could estimate it."""


class AggregateBackfillPlan(BaseModel):
    """One sub-backfill that the planner split an aggregate backfill request into."""

    features: List[str]
    """The aggregate features this sub-backfill computes."""

    estimate: AggregateBackfillCostEstimate
    """The planner's cost estimate for this sub-backfill."""

    resolver: Optional[str] = None
    """The resolver this sub-backfill runs, if it resolves from a resolver."""

    datetime_feature: Optional[str] = None
    """The feature this sub-backfill buckets on."""

    lower_bound: Optional[datetime] = None
    """The start of the time range this sub-backfill covers, if bounded."""

    upper_bound: Optional[datetime] = None
    """The end of the time range this sub-backfill covers, if bounded."""

    bucket_duration: Optional[timedelta] = None
    """The width of each tile bucket this sub-backfill writes."""

    max_retention: Optional[timedelta] = None
    """The longest retention across the aggregations this sub-backfill serves."""

    group_by: List[str] = []
    """The features this sub-backfill groups by."""

    filters_description: Optional[str] = None
    """A human-readable description of the filters applied to the source data."""

    input_sql: Optional[str] = None
    """The SQL this sub-backfill runs to resolve event data, if it resolves from SQL."""


class AggregateBackfillJob(BaseModel):
    """The aggregate backfill row covering every job a single request launched."""

    id: str
    """The aggregate backfill id. Use this to poll the backfill's status."""

    status: AggregateBackfillStatus
    """The current status of the backfill."""

    features: List[str] = []
    """Every aggregate feature this backfill covers."""

    resolvers: List[str] = []
    """Every resolver this backfill runs."""

    query_tags: List[str] = []
    """The resolver tags the backfill's jobs run with."""

    environment_id: Optional[str] = None
    """The environment the backfill runs in."""

    resolver: Optional[str] = None
    """The resolver the request named, if it named one."""

    agent_id: Optional[str] = None
    """The id of the user or service token that triggered the backfill."""

    deployment_id: Optional[str] = None
    """The deployment the backfill's jobs run against."""

    plan_hash: Optional[str] = None
    """The hash of the plan the backfill was created from."""

    cron_aggregate_backfill_id: Optional[str] = None
    """The id of the cron aggregate backfill that created this backfill, if any."""

    cron_aggregate_backfill_name: Optional[str] = None
    """The name of the cron aggregate backfill that created this backfill, if any."""

    created_at: Optional[datetime] = None
    """When the backfill was created."""

    updated_at: Optional[datetime] = None
    """When the backfill was last updated."""


class AggregateBackfillResponse(BaseModel):
    """The result of triggering an aggregate backfill."""

    job: Optional[AggregateBackfillJob] = None
    """The backfill that was created, or `None` when the request was a `plan_only` dry run.

    A dry run creates nothing, so there is no id to poll.
    """

    sub_backfills: List[AggregateBackfillPlan] = []
    """The planner's split of the request, one entry per sub-backfill, each with its cost estimate."""

    @property
    def features(self) -> List[str]:
        """Every aggregate feature covered by the request, across all sub-backfills."""
        return list({f: None for sub_backfill in self.sub_backfills for f in sub_backfill.features})


class WhoAmIResponse(BaseModel):
    """Response for checking the authenticated user."""

    user: str
    """The ID of the user or service token making the query."""

    environment_id: Optional[str] = None
    """The environment under which the client's queries will be run, unless overridden"""

    team_id: Optional[str] = None
    """The team ID pertaining to the client"""


class FeatureResolutionMeta(BaseModel, frozen=True):
    """Detailed metadata about the execution of an online query."""

    chosen_resolver_fqn: str
    """The name of the resolver that computed the feature value."""

    cache_hit: bool
    """Whether the feature request was satisfied by a cached value."""

    primitive_type: Optional[str] = None
    """
    Primitive type name for the feature, e.g. `str` for `some_feature: str`.
    Returned only if query-level 'include_meta' is True.
    """

    version: int = 1
    """
    The version that was selected for this feature. Defaults to `default_version`, if query
    does not specify a constraint. If no versioning information is provided on the feature definition,
    the default version is `1`.
    """


class FeatureResult(BaseModel):
    field: str
    """
    The name of the feature requested, e.g. 'user.identity.has_voip_phone'.
    """

    value: Any = None  # Value should be a TJSON type
    """
    The value of the requested feature.
    If an error was encountered in resolving this feature,
    this field will be empty.
    """

    pkey: Any = None
    """The primary key of the resolved feature."""

    error: Optional[ChalkError] = None
    """
    The error code encountered in resolving this feature.
    If no error occurred, this field is empty.
    """

    valid: Optional[bool] = None
    """
    Whether the feature was resolved successfully.
    """

    ts: Optional[datetime] = None
    """
    The time at which this feature was computed.
    This value could be significantly in the past if you're using caching.
    """

    meta: Optional[FeatureResolutionMeta] = None
    """Detailed information about how this feature was computed."""

    metadata_val: Optional[int] = None
    """
    Value of the internal metadata that encodes information about how this feature was computed.
    """


class ExchangeCredentialsRequest(BaseModel):
    client_id: str
    client_secret: str
    grant_type: str
    scope: Optional[str] = None


class ExchangeCredentialsResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int
    # expires_at: datetime
    api_server: str
    primary_environment: Optional[str] = None
    engines: Optional[Mapping[str, str]] = None
    grpc_engines: Optional[Mapping[str, str]] = None
    environment_id_to_name: Optional[Mapping[str, str]] = None


class OfflineQueryInput(BaseModel):
    columns: List[str]
    values: List[List[Any]]  # Values should be of type TJSON


class OfflineQueryInputSql(BaseModel):
    """Input to an offline query specified as a Chalk SQL query instead
    of literal data.

    Alternative to OfflineQueryInput or OfflineQueryInputUri."""

    input_sql: str


class OfflineQueryInputDataFramePlan(BaseModel):
    """
    Input to an offline query specified as a chalkdf DataFrame instead
    of literal data.
    """

    plan_proto_bytes: str
    """Base64-encoded DataFramePlan proto bytes. Used for plans < ~256 KiB"""

    # TODO: upload plans larger than 256 KiB and transmit URI of upload instead


class OnlineQueryRequest(BaseModel):
    inputs: Mapping[str, Any]  # Values should be of type TJSON
    outputs: List[str]
    expression_outputs: List[str] = Field(default_factory=list)
    now: Optional[str] = None  # iso format so we can json
    staleness: Optional[Mapping[str, str]] = None
    context: Optional[OnlineQueryContext] = None
    include_meta: bool = True
    explain: Union[bool, Literal["only"]] = False
    correlation_id: Optional[str] = None
    query_name: Optional[str] = None
    query_name_version: Optional[str] = None
    deployment_id: Optional[str] = None
    branch_id: Optional[str] = None
    meta: Optional[Mapping[str, str]] = None
    store_plan_stages: Optional[bool] = False
    encoding_options: FeatureEncodingOptions = FeatureEncodingOptions()
    planner_options: Optional[Mapping[str, Any]] = None
    query_context: Optional[ContextJsonDict] = None
    value_metrics_tag_by_features: Tuple[str, ...] = ()
    overlay_graph: Optional[str] = None  # base64-encoded chalk.graph.v1.OverlayGraph proto
    input_schema_hint: Optional[Mapping[str, str]] = None
    """
    This is an optional mapping used to specify the intended schema of a has_many input,
    which is used in cases where the schema cannot be inferred from the values (e.g. if the input is empty).

    It maps the name of an input column to a projection string describing its columns. Example:
    ```
    input_schema_hint = { "user.txns": "user.txns[txn.id,txn.amount]" }
    ```
    specifies that the input `user.txns` has schema `User.txns[Txn.id, Txn.amount]`.

    The has_many value itself is passed as a list-of-structs like `User.txns: [Txn(id=1, amount=123)]`,
    which means that if it's empty as in `User.txns: []` the "set of passed columns" is ambiguous.

    This schema ambiguity causes the server to guess the schema of the has_many, which will impact
    whether we can re-use a cached query plan or need to construct a new query plan.
    """


@dataclasses.dataclass
class OnlineQuery:
    input: Union[Mapping[FeatureReference, Sequence[Any]], Any]
    output: Sequence[str]
    staleness: Optional[Mapping[str, str]] = None
    tags: Optional[Sequence[str]] = None
    required_resolver_tags: Optional[Sequence[str]] = None
    value_metrics_tag_by_features: Sequence[str] = ()
    planner_options: Optional[Mapping[str, Any]] = None
    query_name: Optional[str] = None
    query_name_version: Optional[str] = None


def resolve_multi_query_query_name(
    query: OnlineQuery,
    query_name: Optional[str],
    query_name_version: Optional[str],
) -> tuple[Optional[str], Optional[str]]:
    if query.query_name is not None:
        return query.query_name, query.query_name_version
    if query.query_name_version is not None:
        raise ValueError("Passed 'query_name_version' without 'query_name'.")
    if query_name is None and query_name_version is not None:
        raise ValueError("Passed 'query_name_version' without 'query_name'.")
    return query_name, query_name_version


class OnlineQueryManyRequest(BaseModel):
    inputs: Mapping[str, List[Any]]
    outputs: List[str]
    expression_outputs: List[str] = Field(default_factory=list)
    now: Optional[List[str]] = None
    staleness: Optional[Mapping[str, str]] = None
    context: Optional[OnlineQueryContext] = None
    include_meta: bool = True
    explain: bool = False
    correlation_id: Optional[str] = None
    query_name: Optional[str] = None
    query_name_version: Optional[str] = None
    deployment_id: Optional[str] = None
    branch_id: Optional[str] = None
    meta: Optional[Mapping[str, str]] = None
    store_plan_stages: Optional[bool] = False
    query_context: Optional[ContextJsonDict] = None
    encoding_options: FeatureEncodingOptions = FeatureEncodingOptions()
    value_metrics_tag_by_features: Tuple[str, ...] = ()
    overlay_graph: Optional[str] = None
    input_schema_hint: Optional[Mapping[str, str]] = None
    """See `OnlineQueryRequest.input_schema_hint`."""


class MultiUploadFeaturesRequest(ByteBaseModel):
    features: List[str]
    table_compression: str
    table_bytes: bytes


class MultiUploadFeaturesResponse(BaseModel):
    operation_id: str
    errors: List[ChalkError]


class PersistenceSettings(BaseModel):
    persist_online_storage: Optional[bool] = None
    persist_offline_storage: Optional[bool] = None


class TriggerResolverRunRequest(BaseModel):
    resolver_fqn: str
    upper_bound: Optional[str] = None
    lower_bound: Optional[str] = None
    timestamping_mode: Literal["feature_time", "online_store_write_time"] = "feature_time"
    persistence_settings: Optional[PersistenceSettings] = None
    override_target_image_tag: Optional[str] = None
    idempotency_key: Optional[str] = None


class QueryMeta(BaseModel, extra=Extra.allow):
    execution_duration_s: float
    """
    The time, expressed in seconds, that Chalk spent executing this query.
    """

    deployment_id: Optional[str] = None
    """
    The id of the deployment that served this query.
    """

    environment_id: Optional[str] = None
    """
    The id of the environment that served this query. Not intended to be human readable, but helpful for support.
    """

    environment_name: Optional[str] = None
    """
    The short name of the environment that served this query. For example: "dev" or "prod".
    """

    query_id: Optional[str] = None
    """
    A unique ID generated and persisted by Chalk for this query. All computed features, metrics, and logs are
    associated with this ID. Your system can store this ID for audit and debugging workflows.
    """

    query_timestamp: Optional[datetime] = None
    """
    At the start of query execution, Chalk computes 'datetime.now()'. This value is used to timestamp computed features.
    """

    query_hash: Optional[str] = None
    """
    Deterministic hash of the 'structure' of the query. Queries that have the same input/output features will
    typically have the same hash; changes may be observed over time as we adjust implementation details.
    """

    explain_output: Optional[str] = None
    """
    An unstructured string containing diagnostic information about the query execution. Only included if `explain` is True.
    """


class OnlineQueryResponse(BaseModel):
    data: List[FeatureResult]
    errors: Optional[List[ChalkError]] = None
    meta: Optional[QueryMeta] = None

    def for_fqn(self, fqn: str):
        return next((x for x in self.data if x.field == fqn), None)

    class Config:
        json_encoders = {
            np.integer: int,
            np.floating: float,
        }

    if USE_PYDANTIC_V2:

        @field_serializer("data", when_used="json")
        def _serialize_data(self, data: List[FeatureResult]):
            # V2's json_encoders do not apply to values annotated as Any.
            def encode_numpy(value: Any):
                if isinstance(value, np.integer):
                    return int(value)
                if isinstance(value, np.floating):
                    return float(value)
                raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")

            return [
                result.model_dump(mode="json", fallback=encode_numpy)  # pyright: ignore[reportAttributeAccessIssue]
                for result in data
            ]


@dataclasses.dataclass
class BulkUploadFeaturesResult:
    errors: List[ChalkError]
    trace_id: Optional[str] = None


@dataclasses.dataclass
class BulkOnlineQueryResult:
    """
    Represents the result of a single `OnlineQuery`, returned by
    `query_bulk`.

    The `scalars_df` member holds the primary results of the `OnlineQuery`.
    Access this data using `to_polars()` or `to_pandas()`.
    """

    scalars_df: Optional[pl.DataFrame]
    groups_dfs: Optional[Dict[str, pl.DataFrame]]  # change to chalk df whenever we figure out pydantic
    errors: Optional[List[ChalkError]]
    meta: Optional[QueryMeta]
    trace_id: Optional[str] = None
    """Chalk Support can use this trace ID to investigate a query if an internal error occurs."""

    def to_polars(self) -> pl.DataFrame:
        """
        Allows access to the results of an `OnlineQuery` submitted to `query_bulk` as a Polars dataframe.
        """
        try:
            import polars as pl
        except ImportError:
            raise missing_dependency_exception("chalkpy[runtime]")

        return self.scalars_df if self.scalars_df is not None else pl.DataFrame()

    def to_pandas(self) -> pd.DataFrame:
        """
        Allows access to the results of an `OnlineQuery` submitted to `query_bulk` as a Pandas dataframe.
        """
        pd = require_pandas()
        if self.scalars_df is not None:
            return self.scalars_df.to_pandas()
        else:
            return pd.DataFrame()

    # def get_feature_value(self, pkey: str | int, f: FeatureReference):
    #     f_casted = ensure_feature(f)
    #     if f_casted.is_has_many:
    #         return self.groups_dfs[f_casted.root_fqn]
    #     else:
    #         return self.scalars_df[0][f_casted.root_fqn].item()


@dataclasses.dataclass
class BulkOnlineQueryResponse:
    results: List[BulkOnlineQueryResult]
    global_errors: List[ChalkError] = dataclasses.field(default_factory=list)
    """Errors that don't correspond to a specific individual query."""

    trace_id: Optional[str] = None
    """Chalk Support can use this trace ID to investigate a query if an internal error occurs."""

    def __getitem__(self, item: int):
        """
        Support `client.query_bulk(...)[0]` syntax.
        """
        return self.results[item]


class SpineSqlRequest(BaseModel):
    sql_query: str


class OfflineQueryInputUri(BaseModel):
    """
    Offline query input that was uploaded to cloud storage by the user.
    We need to figure out how to shard this data when creating jobs.
    The uris aren't in any bucket.
    """

    parquet_uri: str
    """A list of global uris of the sharded parquet files"""

    start_row: Optional[int] = None
    """The start row to read the parquet file from"""

    end_row: Optional[int] = None
    """The end row to read the parquet file from"""

    is_iceberg: bool = False
    """"If this is `True`, this represents an Iceberg source"""

    iceberg_snapshot_id: Optional[int] = None
    """The snapshot_id to use if parquet_uri points to an Iceberg metadata file"""

    iceberg_start_partition: Optional[int] = None
    """The index of the first partition file to load"""

    iceberg_end_partition: Optional[int] = None
    """One-after the index of the last partition file to load"""

    iceberg_filter: Optional[str] = None
    """A SQL filter string applied to the Iceberg source table."""

    aws_role_arn: Optional[str] = None
    """An AWS role arn to assume while performing Iceberg read operations"""

    aws_region: Optional[str] = None
    """The AWS region to query while performing Iceberg read operations"""

    column_name_to_feature_name: Optional[dict[str, Union[str, list[str]]]] = None
    """An optional remapping from column name to (namespace-qualified) Chalk feature names"""


def OfflineQueryIcebergUri(
    *,
    iceberg_uri: str,
    snapshot_id: Optional[int] = None,
    filter: Optional[str] = None,
    aws_role_arn: Optional[str] = None,
    aws_region: Optional[str] = None,
    column_name_to_feature_name: Optional[dict[str, Union[str, list[str]]]] = None,
    start_partition: Optional[int] = None,
    end_partition: Optional[int] = None,
):
    """
    Creates a query input for an Iceberg table.

    - `iceberg_uri`: The URI of a Glue table `glue://<account_id>/<database>/<table_name>` or the S3
      URI of an Iceberg metadata file `s3://example_bucket/example_table/00001-abcdef123.metadata.json`.

    - `snapshot_id`: The snapshot ID of the Iceberg table to read. If `None`, uses the current snapshot.

    - `filter`: A SQL filter expression applied as a filter to the rows of the Iceberg table.
    Iceberg filters can contain logical operations (AND, OR, NOT) and comparison between columns and constants.

    - `aws_role_arn`: A role to assume before accessing the Iceberg table.

    - `aws_region`: The region to load the Iceberg table from.

    - `column_name_to_feature_name`: A mapping from Iceberg column name to Chalk feature name.
    A column can be mapped to a single feature: `user_id: str(User.id)` or to multiple, e.g.
    `created_time: [str(User.created_time), "__ts__"]` to provide an input time column.
    """
    return OfflineQueryInputUri(
        is_iceberg=True,
        parquet_uri=iceberg_uri,
        iceberg_snapshot_id=snapshot_id,
        iceberg_start_partition=start_partition,
        iceberg_end_partition=end_partition,
        iceberg_filter=filter,
        aws_role_arn=aws_role_arn,
        aws_region=aws_region,
        column_name_to_feature_name=column_name_to_feature_name,
    )


class UploadedParquetShardedOfflineQueryInput(BaseModel):
    """
    Offline query input that is sharded parquet files uploaded to cloud storage.
    """

    filenames: Tuple[str, ...] = Field(description="A list of filenames of the sharded parquet files")
    version: OfflineQueryGivensVersion = Field(description="Version of how the inputs is represented in a table")


def _matches_pattern(pattern: str):
    if USE_PYDANTIC_V2:
        return Field(default=None, pattern=pattern)
    return Field(default=None, pattern=pattern, regex=pattern)


class OfflineQueryWriteTo(BaseModel):
    """Destination to which the query's output rows should be written directly by the engine.

    Mirrors the `chalk.common.v1.OfflineQueryWriteTo` proto oneof: exactly one destination
    field must be set. Today the only supported destination is a storage URI, but richer
    transports (e.g. structured sink configurations) may be added later.
    """

    uri: Optional[str] = None
    """A storage URI (e.g. `s3://bucket/path`) that is a valid destination for a velox `TableWriteNode`."""

    @root_validator(skip_on_failure=True)
    def _validate_exactly_one_destination(cls, values: Dict[str, Any]):
        if values.get("uri") is None:
            raise ValueError("write_to requires exactly one destination; provide 'uri'")
        return values


class ResourceRequests(BaseModel):
    """
    Override resource requests for processes with isolated resources, e.g., offline queries and cron jobs.
    Note that making these too large could prevent your job from being scheduled, so please test
    before using these in a recurring pipeline.
    """

    cpu: Optional[str] = _matches_pattern(r"^(\d+(\.\d+)?m?)$")
    """
    CPU requests: Increasing this will make some Chalk operations that are parallel and CPU-bound faster.
    Default unit is physical CPU cores, i.e. "8" means 8 CPU cores, "0.5" means half of a CPU core.
    An alternative unit is "millicore", which is one-thousandth of a CPU core, i.e. 500m is half of a CPU core.
    """

    memory: Optional[str] = _matches_pattern(MEMORY_REGEX)
    """
    Memory requests: you can use these to give your pod more memory, i.e. to prevent especially large jobs from OOMing.
    Default unit is bytes, i.e. 1000000000 is 1 gigabyte of memory.
    You can also specify a suffix such as K, M, or G for kilobytes, megabytes, and gigabytes, respectively.
    It's also possible to use the power of two equivalents, such as Ki, Mi, and Gi.
    """

    ephemeral_volume_size: Optional[str] = _matches_pattern(MEMORY_REGEX)
    """Chalk can use this for spilling intermediate state of some large computations, i.e.
    joins, aggregations, and sorting.
    Default unit is bytes, i.e. 1000000000 is 1 gigabyte of memory.
    You can also specify a suffix such as K, M, or G for kilobytes, megabytes, and gigabytes, respectively.
    It's also possible to use the power of two equivalents, such as Ki, Mi, and Gi.
    """

    ephemeral_storage: Optional[str] = _matches_pattern(MEMORY_REGEX)
    """Ephemeral storage for miscellaneous file system access.
    Should probably not be below 1Gi to ensure there's enough space for the Docker image, etc.
    Should also not be too high or else the pod will not be scheduled.
    """

    resource_group: Optional[str] = None
    """Resource group to use for this job. If not specified, the default resource group will be used."""


class OfflineQueryDeadlineOptions(BaseModel):
    """
    Specification for setting deadlines for shards of the query or the entire query itself.
    """

    shard_deadline: Union[timedelta, str, None] = None
    """
    Maximum amount of time a query shard can work before being failed.
    """

    retry_on_shard_deadline: Optional[bool] = None
    """
    Whether to retry when the per-shard deadline is triggered. Will default to false.
    """

    query_deadline: Union[timedelta, str, None] = None
    """
    Maximum amount of time that the entire query can work before being failed.
    """

    def with_chalk_durations(self) -> OfflineQueryDeadlineOptions:
        return OfflineQueryDeadlineOptions(
            shard_deadline=(
                timedelta_to_duration(self.shard_deadline)
                if isinstance(self.shard_deadline, timedelta)
                else self.shard_deadline
            ),
            retry_on_shard_deadline=self.retry_on_shard_deadline,
            query_deadline=(
                timedelta_to_duration(self.query_deadline)
                if isinstance(self.query_deadline, timedelta)
                else self.query_deadline
            ),
        )


class NamespaceFilter(BaseModel, frozen=True, extra="forbid"):
    """Inclusive feature-time bounds for one namespace, normalized to UTC."""

    feature_time_min: datetime | None = None
    feature_time_max: datetime | None = None

    @validator("feature_time_min", "feature_time_max", pre=True)
    def _parse_bound(cls, bound: Any) -> datetime | None:
        if bound is None or isinstance(bound, datetime):
            return bound
        if isinstance(bound, str):
            return datetime.fromisoformat(bound.replace("Z", "+00:00"))
        raise ValueError("namespace_filters bounds must be datetime values or ISO timestamps")

    @root_validator(skip_on_failure=True)
    def _validate_bounds(cls, values: Dict[str, Any]):
        for key in ("feature_time_min", "feature_time_max"):
            bound = values.get(key)
            if bound is not None:
                if bound.utcoffset() is None:
                    raise ValueError("namespace_filters timestamps must include a timezone")
                values[key] = bound.astimezone(timezone.utc)
        lower, upper = values.get("feature_time_min"), values.get("feature_time_max")
        if lower is None and upper is None:
            raise ValueError("namespace_filters requires at least one non-null bound")
        if lower is not None and upper is not None and lower > upper:
            raise ValueError("namespace_filters feature_time_min must be <= feature_time_max")
        return values


class CreateOfflineQueryJobRequest(BaseModel):
    namespace_filters: Mapping[str, NamespaceFilter] | None = None

    @validator("namespace_filters")
    def _validate_namespace_filters(
        cls, value: Mapping[str, NamespaceFilter] | None
    ) -> Mapping[str, NamespaceFilter] | None:
        if value is not None and (not value or any(not namespace for namespace in value)):
            raise ValueError("namespace_filters must name at least one non-empty namespace")
        return value

    def dict(self, **kwargs: Any) -> Dict[str, Any]:
        data = super().dict(**kwargs)
        # The HTTP client sends dict() directly. Preserve its ISO-string payload while
        # keeping validated datetime bounds on the model, including inherited requests.
        if data.get("namespace_filters") is not None:
            data["namespace_filters"] = {
                namespace: {
                    key: bound.isoformat() if isinstance(bound, datetime) else bound
                    for key, bound in bounds.items()
                    if bound is not None
                }
                for namespace, bounds in data["namespace_filters"].items()
            }
        return data

    output: List[str]
    """A list of output feature root fqns to query"""

    output_expressions: List[str] = Field(default_factory=list)
    """A list of underscore expressions to compute as query outputs, encoded as
    b64-serialized `FeatureExpression` protos"""

    required_output: List[str] = Field(default_factory=list)
    """A list of required output feature root fqns"""

    required_output_expressions: List[str] = Field(default_factory=list)
    """A list of required underscore expressions feature root fqns, , encoded as b64-serialized FeatureExpression protos"""

    destination_format: str
    """The desired output format. Should be 'CSV' or 'PARQUET'"""

    job_id: Optional[uuid.UUID] = None
    """A unique job id. If not specified, one will be auto generated by the server. If specified by the client,
    then jobs with the same ID will be rejected."""

    input: Union[
        OfflineQueryInput,
        Tuple[OfflineQueryInput, ...],
        None,
        UploadedParquetShardedOfflineQueryInput,
        OfflineQueryInputUri,
        OfflineQueryInputSql,
        OfflineQueryInputDataFramePlan,
    ] = None
    """Any givens"""

    max_samples: Optional[int] = None
    """The maximum number of samples. If `None`, no limit"""

    # Defaults to ``OFFLINE_QUERY_MAX_CACHE_AGE_SECS`` in the chalkengine config
    max_cache_age_secs: Optional[int] = None
    """The maximum staleness, in seconds, for how old the view on the offline store can be.
    That is, data ingested within this interval will not be reflected in this offline query.
    Set to ``0`` to ignore the cache. If not specified, it defaults to 30 minutes.
    """

    observed_at_lower_bound: Optional[str] = None
    """The lower bound for the observed at timestamp (inclusive). If not specified, defaults to the beginning of time"""

    observed_at_upper_bound: Optional[str] = None
    """The upper bound for the observed at timestamp (inclusive). If not specified, defaults to the end of time."""

    inserted_at_lower_bound: Optional[str] = None
    """The lower bound for the inserted at timestamp (inclusive). Filters on when each row was written to the
    offline store. If not specified, defaults to the beginning of time."""

    inserted_at_upper_bound: Optional[str] = None
    """The upper bound for the inserted at timestamp (inclusive). Filters on when each row was written to the
    offline store. If not specified, defaults to the end of time."""

    dataset_name: Optional[str] = None
    branch: Optional[str] = None
    recompute_features: Union[bool, List[str]] = False
    sample_features: Optional[List[str]] = None
    store_plan_stages: bool = False
    explain: Union[bool, Literal["only"]] = False  # only is deprecated, leaving for backcompat
    tags: Optional[List[str]] = None
    required_resolver_tags: Optional[List[str]] = None
    """
    If specified, all resolvers invoked as part of this query must be tagged with all of these tags.
    Can be used to ensure that expensive resolvers are not executed.
    """

    correlation_id: Optional[str] = None
    query_context: Optional[ContextJsonDict] = None
    planner_options: Optional[Mapping[str, Any]] = None
    use_multiple_computers: bool = False

    spine_sql_query: Optional[Union[str, SpineSqlRequest]] = None

    recompute_request_revision_id: Optional[str] = None
    resources: Optional[ResourceRequests] = None
    env_overrides: Optional[Dict[str, str]] = None

    override_target_image_tag: Optional[str] = None
    enable_profiling: bool = False
    """Enable engine profiling for the job"""

    store_online: bool = False
    store_offline: bool = False

    num_shards: Optional[int] = None
    num_workers: Optional[int] = None
    feature_for_lower_upper_bound: Optional[str] = None

    completion_deadline: Union[None, str, OfflineQueryDeadlineOptions] = None
    max_retries: Optional[int] = None

    use_job_queue: bool = False

    overlay_graph: Optional[str] = None

    query_name: Optional[str] = None
    query_name_version: Optional[str] = None

    use_metaplanner: bool | None = None
    """Tells the API server whether we want this query to use the metaplanner.

    None means the server chooses whether to use the metaplanner.
    """

    unload_resolvers: Optional[List[Dict[str, Any]]] = None
    """Resolvers to pre-compute and unload from shard jobs. Each entry is a dict with 'fqn' and optional 'partition_by', or {"any": []} to auto-detect all eligible resolvers."""

    write_to: Optional[OfflineQueryWriteTo] = None
    """Optional destination to write query outputs to directly."""

    @root_validator(skip_on_failure=True)
    def _validate_multiple_computers(cls, values: Dict[str, Any]):
        if values["input"] is None or isinstance(
            values["input"],
            (
                UploadedParquetShardedOfflineQueryInput,
                OfflineQueryInputUri,
                OfflineQueryInputSql,
                OfflineQueryInputDataFramePlan,
            ),
        ):
            return values
        expected_use_multiple_computers = isinstance(values["input"], tuple)
        if values["use_multiple_computers"] != expected_use_multiple_computers:
            raise ValueError("input should be tuple or uploaded shards exactly when use_multiple_computers is True")
        return values


class OutputExpression(BaseModel):
    base64_proto: str
    python_repr: str
    output_column_name: Optional[str] = None


class CreatePromptEvaluationRequest(CreateOfflineQueryJobRequest):
    prompts: List[Prompt]
    dataset_id: Optional[str] = None
    dataset_revision_id: Optional[str] = None
    reference_output: Optional[Union[OutputExpression, str]] = None
    evaluators: Optional[List[str]] = None
    related_evaluation_ids: Optional[List[str]] = None
    meta: Optional[Mapping[str, str]] = None
    overlay_graph: Optional[str] = None


class ComputeResolverOutputRequest(BaseModel):
    input: OfflineQueryInput
    resolver_fqn: str
    branch: Optional[str] = None
    environment: Optional[str] = None


class DatasetJobStatusRequest(BaseModel):
    job_id: Optional[str] = None  # same as revision_id
    dataset_id: Optional[str] = None
    dataset_name: Optional[str] = None
    ignore_errors: bool = False
    skip_failed_shards: bool = False
    query_inputs: bool = False


class DatasetRecomputeRequest(BaseModel):
    dataset_name: Optional[str] = None
    branch: str
    dataset_id: Optional[str] = None
    revision_id: Optional[str] = None
    features: List[str]


class RecomputeResolverOutputRequest(BaseModel):
    persistent_id: str
    resolver_fqn: str
    branch: Optional[str] = None
    environment: Optional[str] = None


class ComputeResolverOutputResponse(BaseModel):
    job_id: str
    persistent_id: str
    errors: Optional[List[ChalkError]] = None


class OfflineQueryRequest(BaseModel):
    """V1 OfflineQueryRequest. Not used by the current Chalk Client."""

    output: List[str]  # output features which can be null
    input: Optional[OfflineQueryInput] = None
    dataset: Optional[str] = None
    resources: Optional[ResourceRequests] = None
    max_samples: Optional[int] = None
    max_cache_age_secs: Optional[int] = None
    required_outputs: List[str] = Field(default_factory=list)  # output features which cannot be null


class OfflineQueryResponse(BaseModel):
    """V1 OfflineQueryResponse. Not used by the current Chalk Client."""

    columns: List[str]
    output: List[List[Any]]  # values should be of TJSON types
    errors: Optional[List[ChalkError]] = None


class CreateOfflineQueryJobResponse(BaseModel):
    """
    Attributes:
        job_id: A job ID, which can be used to retrieve the results.
    """

    job_id: uuid.UUID
    version: int = 1  # Field is deprecated
    errors: Optional[List[ChalkError]] = None


@dataclasses.dataclass
class NamedQueryMetadata:
    """Metadata for a named query returned from the API."""

    name: str
    input: List[str]
    output: List[str]
    query_version: Optional[str] = None
    tags: Optional[List[str]] = None
    description: Optional[str] = None
    owner: Optional[str] = None
    meta: Optional[Dict[str, str]] = None
    staleness: Optional[Dict[str, timedelta]] = None
    planner_options: Optional[Dict[str, str]] = None
    additional_logged_features: Optional[List[str]] = None
    valid_plan_not_required: Optional[bool] = None

    @staticmethod
    def from_proto(proto_nq: Any) -> "NamedQueryMetadata":
        """Convert a proto NamedQuery to the dataclass version."""
        # Convert proto Duration to timedelta
        staleness = None
        if proto_nq.staleness:
            staleness = {
                k: timedelta(seconds=v.seconds, microseconds=v.nanos / 1000) for k, v in proto_nq.staleness.items()
            }

        return NamedQueryMetadata(
            name=proto_nq.name,
            query_version=proto_nq.query_version if proto_nq.HasField("query_version") else None,
            input=list(proto_nq.input),
            output=list(proto_nq.output),
            tags=list(proto_nq.tags) if proto_nq.tags else None,
            description=proto_nq.description if proto_nq.HasField("description") else None,
            owner=proto_nq.owner if proto_nq.HasField("owner") else None,
            meta=dict(proto_nq.meta) if proto_nq.meta else None,
            staleness=staleness,
            planner_options=dict(proto_nq.planner_options) if proto_nq.planner_options else None,
            additional_logged_features=(
                list(proto_nq.additional_logged_features) if proto_nq.additional_logged_features else None
            ),
            valid_plan_not_required=(
                proto_nq.valid_plan_not_required if proto_nq.HasField("valid_plan_not_required") else None
            ),
        )


class CreateBranchResponse(BaseModel):
    branch_already_exists: bool
    errors: Optional[List[ChalkError]] = None


class RedeployResponse(BaseModel):
    kind: str
    """The kind of redeploy operation that was performed."""
    deployment_id: Optional[str] = None
    """The new deployment ID. Populated for kind='redeploy'."""
    build_id: Optional[str] = None
    """The build/job ID. Populated for kind='rebuild', 'reindex', and 'shadow_build'."""
    nonfatal_errors: Optional[List[str]] = None
    """Non-fatal errors encountered. Populated for kind='patch'."""


class ColumnMetadata(BaseModel):
    """This entire model is deprecated."""

    feature_fqn: str
    """The root FQN of the feature for a column"""

    column_name: str
    """The name of the column that corresponds to this feature"""

    dtype: str
    """The data type for this feature"""
    # This field is currently a JSON-stringified version of the SerializeDType property
    # Using a string instead of a pydantic model the SerializedDType encoding does not affect
    # the api layer


class GetOfflineQueryJobResponse(BaseModel):
    is_finished: bool
    """Whether the export job is finished (it runs asynchronously)"""

    version: int = 1  # Backwards compatibility
    """Version number representing the format of the data. The client uses this version number
    to properly decode and load the query results into DataFrames."""

    urls: List[str]
    """A list of short-lived, authenticated URLs that the client can download to retrieve the exported data."""

    errors: Optional[List[ChalkError]] = None

    # deprecated
    columns: Optional[List[ColumnMetadata]] = None
    """Expected columns for the dataframe, including data type information"""


class QueryStatus(IntEnum):
    PENDING_SUBMISSION = 1
    """Pending submission to the database."""

    SUBMITTED = 2
    """Submitted to the database, but not yet running."""

    RUNNING = 3
    """Running in the database."""

    ERROR = 4
    """Error with either submitting or running the job."""

    EXPIRED = 5
    """The job did not complete before an expiration deadline, so there are no results."""

    CANCELLED = 6
    """Manually cancelled before it errored or finished successfully."""

    SUCCESSFUL = 7  #
    """Successfully ran the job."""


class DatasetSampleFilter(BaseModel):
    lower_bound: Union[datetime, timedelta, None] = None
    upper_bound: Union[datetime, timedelta, None] = None
    max_samples: Optional[int] = None


class DatasetFilter(BaseModel):
    sample_filters: DatasetSampleFilter = Field(default_factory=DatasetSampleFilter)
    max_cache_age_secs: Optional[float] = None


class DatasetPartitionResponse(BaseModel):
    performance_summary: Optional[str] = None


class DatasetRevisionResponse(BaseModel):
    dataset_name: Optional[str] = None
    dataset_id: Optional[uuid.UUID] = None
    environment_id: EnvironmentId
    revision_id: Optional[uuid.UUID] = None  # Currently, the revision ID is the job ID that created the revision
    creator_id: str
    outputs: List[str]
    created_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    terminated_at: Optional[datetime] = None
    givens_uri: Optional[str] = None
    status: QueryStatus
    filters: DatasetFilter
    num_partitions: Optional[int] = None
    partitions: Optional[List[DatasetPartitionResponse]] = None
    num_bytes: Optional[int] = None
    num_rows: Optional[int] = None
    output_uris: str
    output_version: int
    branch: Optional[str] = None
    dashboard_url: Optional[str] = None
    num_computers: int = 1
    errors: Optional[List[ChalkError]] = None
    metadata: Optional[Mapping[str, Any]] = None
    query_has_errors: bool = False


class SetDatasetRevisionMetadataRequest(BaseModel):
    metadata: Mapping[str, Any]


class SetDatasetRevisionMetadataResponse(BaseModel):
    revision_id: str
    errors: Optional[List[ChalkError]] = None


class DatasetIcebergConversionResponse(BaseModel):
    """Result of promoting a dataset revision to a self-contained Iceberg table.

    Returned by :meth:`chalk.client.Dataset.promote_to_iceberg` /
    :meth:`chalk.client.DatasetRevision.promote_to_iceberg`. The revision's parquet is registered
    in place (no data is rewritten); ``metadata_location`` points at the Iceberg ``metadata.json``.

    The table is self-contained and is **not** registered in any Iceberg catalog — you are
    responsible for registering ``metadata_location`` in your own catalog (Glue, Polaris, BigLake,
    etc.) if you want catalog-managed, name-based discovery. A failed promotion raises rather than
    returning this model.
    """

    revision_id: str
    table_location: str
    metadata_location: str
    num_data_files: int
    num_rows: int
    # Read back from the written metadata.json; may be None if that read-back fails. Iceberg
    # snapshot ids are 63-bit longs, returned as a string to avoid JSON/JS integer-precision loss.
    snapshot_id: Optional[str] = None
    table_uuid: Optional[str] = None


class DatasetRecomputeResponse(DatasetRevisionResponse):
    num_computers: Literal[1] = 1  # pyright: ignore[reportIncompatibleVariableOverride]

    @classmethod
    def from_revision_response(
        cls, revision: DatasetRevisionResponse, errors: Optional[List[ChalkError]] = None
    ) -> "DatasetRecomputeResponse":
        return cls(
            revision_id=revision.revision_id,
            environment_id=revision.environment_id,
            creator_id=revision.creator_id,
            outputs=revision.outputs,
            givens_uri=revision.givens_uri,
            status=revision.status,
            filters=revision.filters,
            num_partitions=revision.num_partitions,
            output_uris=revision.output_uris,
            output_version=revision.output_version,
            num_bytes=revision.num_bytes,
            num_rows=revision.num_rows,
            created_at=revision.created_at,
            started_at=revision.started_at,
            terminated_at=revision.terminated_at,
            dataset_name=revision.dataset_name,
            dataset_id=revision.dataset_id,
            branch=revision.branch,
            dashboard_url=revision.dashboard_url,
            errors=errors,
            num_computers=1,
            query_has_errors=revision.query_has_errors,
        )


class DatasetResponse(BaseModel):
    is_finished: bool
    """Whether the export job is finished (it runs asynchronously)"""

    version: int = 1  # Backwards compatibility
    """Version number representing the format of the data. The client uses this version number
    to properly decode and load the query results into DataFrames."""

    environment_id: EnvironmentId
    dataset_id: Optional[uuid.UUID] = None
    dataset_name: Optional[str] = None
    revisions: List[DatasetRevisionResponse]
    errors: Optional[List[ChalkError]] = None


class DatasetRevisionResponseType(str, Enum):
    SUMMARY = "summary"
    """
    A summary of the output table
    """

    PREVIEW = "preview"
    """
    A preview (e.g. df.head()) of the output table
    """


class DatasetRevisionStatus(str, Enum):
    UNSPECIFIED = "UNSPECIFIED"
    UNKNOWN = "UNKNOWN"
    WORKING = "WORKING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELED = "CANCELED"
    QUEUED = "QUEUED"


@dataclasses.dataclass
class DatasetMeta:
    """Lightweight metadata about a dataset, suitable for displaying
    in list views."""

    id: uuid.UUID
    latest_status: DatasetRevisionStatus
    rows: int
    dataset_name: Optional[str] = None
    created_at: Optional[datetime] = None

    @staticmethod
    def from_proto(proto_response: Any) -> "DatasetMeta":
        from datetime import timezone

        def _ts(ts: Any) -> Optional[datetime]:
            if ts and (ts.seconds or ts.nanos):
                return datetime.fromtimestamp(ts.seconds + ts.nanos / 1e9, tz=timezone.utc)
            return None

        _status_map = {
            0: DatasetRevisionStatus.UNSPECIFIED,
            1: DatasetRevisionStatus.UNKNOWN,
            2: DatasetRevisionStatus.WORKING,
            3: DatasetRevisionStatus.COMPLETED,
            4: DatasetRevisionStatus.FAILED,
            5: DatasetRevisionStatus.CANCELED,
            6: DatasetRevisionStatus.QUEUED,
        }

        revision = proto_response.most_recent_revision
        return DatasetMeta(
            id=uuid.UUID(proto_response.id),
            dataset_name=proto_response.dataset_name or None,
            created_at=_ts(proto_response.created_at),
            latest_status=_status_map.get(revision.status, DatasetRevisionStatus.UNSPECIFIED),
            rows=revision.num_rows_calculated,
        )


@dataclasses.dataclass
class ListDatasetsResponse:
    """Response from ``ChalkClient.list_datasets``.

    A page of datasets in the active environment, plus a cursor for
    pagination.
    """

    datasets: List[DatasetMeta]
    """The datasets in this page, ordered by creation time."""

    cursor: Optional[str] = None
    """Cursor to pass to the next ``list_datasets`` call, or ``None`` if no more pages exist."""

    @staticmethod
    def from_proto(proto_response: Any) -> "ListDatasetsResponse":
        return ListDatasetsResponse(
            datasets=[DatasetMeta.from_proto(d) for d in proto_response.datasets],
            cursor=proto_response.cursor or None,
        )


class ShardBatchKey(BaseModel):
    shard_id: int
    """
    The identifier for the shard (or 'pod') on which the offline query was run.
    In standard offline queries, this value is always '0'.
    In asynchronous offline queries, this value is 0-indexed and
    incremented for every shard run on a kube pod.
    """

    batch_id: int
    """
    The identifier for the batch run on a single pod/server.
    In most cases, this value is '0', but offline queries may be multi-batch
    in the case of large primary key spines.
    """

    class Config:
        frozen = True

    def __hash__(self):
        return hash((self.shard_id, self.batch_id))

    def __str__(self):
        return f"{self.shard_id}_{self.batch_id}"

    @classmethod
    def from_str(cls, key_str: str) -> "ShardBatchKey":
        shard_id, batch_id = map(int, key_str.split("_"))
        return cls(shard_id=shard_id, batch_id=batch_id)


def read_parquet_with_shard_batch_columns(key: ShardBatchKey, url: str) -> pl.DataFrame:
    try:
        import polars as pl
    except ImportError:
        raise missing_dependency_exception("chalkpy[runtime]")
    return read_parquet(url).with_columns(
        [pl.lit(key.shard_id).alias("shard_id"), pl.lit(key.batch_id).alias("batch_id")]
    )


class DatasetRevisionInfoResponse(BaseModel):
    revision_id: uuid.UUID
    type: DatasetRevisionResponseType
    urls: Optional[Mapping[ShardBatchKey, str]] = None
    error: Optional[str] = None
    query_has_errors: bool = False

    class Config:
        json_encoders = {ShardBatchKey: lambda v: str(v)}

    if USE_PYDANTIC_V2:

        @field_serializer("urls")
        def _serialize_urls(self, urls: Optional[Mapping[ShardBatchKey, str]]):
            # V2 otherwise converts model keys to unhashable dictionaries before
            # the legacy dict() override gets a chance to stringify them.
            return None if urls is None else {str(k): v for k, v in urls.items()}

    @validator("urls", pre=True)  # pyright: ignore[reportUntypedFunctionDecorator]
    def parse_shard_batch_key_map(
        cls, value: Optional[Union[Mapping[str, str], Mapping[ShardBatchKey, str]]]
    ) -> Union[Mapping[ShardBatchKey, str], None]:
        if value is None:
            return None
        return {(ShardBatchKey.from_str(k) if isinstance(k, str) else k): v for k, v in value.items()}

    def dict(self, **kwargs: Any) -> Dict[str, Any]:
        d = super().dict(**kwargs)
        if d.get("urls") is not None:
            d["urls"] = {str(k): v for k, v in d["urls"].items()}
        return d

    def json(self, *args: Any, **kwargs: Any) -> str:
        data = self.dict()
        if data.get("revision_id"):
            data["revision_id"] = str(data["revision_id"])
        return json.dumps(data, **kwargs)

    def get_shard_batch_keys(self) -> List[ShardBatchKey]:
        if self.urls is None or len(self.urls) == 0:
            default_err_msg = f"dataset revision '{self.revision_id}' {self.type.value} could not be found"
            raise ValueError(self.error or default_err_msg)
        return list(self.urls.keys())

    def concat_urls(self) -> pl.DataFrame:
        try:
            import polars as pl
        except ImportError:
            raise missing_dependency_exception("chalkpy[runtime]")
        assert self.urls is not None, "check self.urls is not None before this call"
        dfs = [read_parquet_with_shard_batch_columns(key, url) for key, url in self.urls.items()]
        return pl.concat(dfs)

    def to_polars(self, shard_batch_key: Optional[ShardBatchKey] = None) -> pl.LazyFrame:
        raise NotImplementedError("not implemented for base class")

    def to_pandas(self, shard_batch_key: Optional[ShardBatchKey] = None) -> pd.DataFrame:
        raise NotImplementedError("not implemented for base class")


class DatasetRevisionSummaryResponse(DatasetRevisionInfoResponse):
    type: DatasetRevisionResponseType = DatasetRevisionResponseType.SUMMARY

    def to_polars(self, shard_batch_key: Optional[ShardBatchKey] = None) -> pl.LazyFrame:
        if self.urls is None or len(self.urls) == 0:
            default_err_msg = f"dataset revision '{self.revision_id}' {self.type.value} could not be found"
            raise ValueError(self.error or default_err_msg)
        if shard_batch_key is None:
            return self.concat_urls().lazy()
        else:
            if shard_batch_key in self.urls:
                return read_parquet_with_shard_batch_columns(shard_batch_key, self.urls[shard_batch_key]).lazy()
            raise ValueError(f"ShardBatchKey {shard_batch_key} not found in return")

    def to_pandas(self, shard_batch_key: Optional[ShardBatchKey] = None) -> pd.DataFrame:
        require_pandas()
        if self.urls is None or len(self.urls) == 0:
            default_err_msg = f"dataset revision '{self.revision_id}' {self.type.value} could not be found"
            raise ValueError(self.error or default_err_msg)
        if shard_batch_key is None:
            return self.concat_urls().to_pandas()
        else:
            if shard_batch_key in self.urls:
                return read_parquet_with_shard_batch_columns(shard_batch_key, self.urls[shard_batch_key]).to_pandas()
            raise ValueError(f"ShardBatchKey {shard_batch_key} not found in return")


class DatasetRevisionPreviewResponse(DatasetRevisionInfoResponse):
    type: DatasetRevisionResponseType = DatasetRevisionResponseType.PREVIEW

    def to_polars(self, shard_batch_key: Optional[ShardBatchKey] = None) -> pl.LazyFrame:
        if self.urls is None or len(self.urls) == 0:
            default_err_msg = f"dataset revision '{self.revision_id}' {self.type.value} could not be found"
            raise ValueError(self.error or default_err_msg)
        if shard_batch_key is None:
            return self.concat_urls().lazy()
        else:
            if shard_batch_key in self.urls:
                return read_parquet_with_shard_batch_columns(shard_batch_key, self.urls[shard_batch_key]).lazy()
            raise ValueError(f"ShardBatchKey {shard_batch_key} not found in return")

    def to_pandas(self, shard_batch_key: Optional[ShardBatchKey] = None) -> pd.DataFrame:
        require_pandas()
        if self.urls is None or len(self.urls) == 0:
            default_err_msg = f"dataset revision '{self.revision_id}' {self.type.value} could not be found"
            raise ValueError(self.error or default_err_msg)
        if shard_batch_key is None:
            return self.concat_urls().to_pandas()
        else:
            if shard_batch_key in self.urls:
                return read_parquet_with_shard_batch_columns(shard_batch_key, self.urls[shard_batch_key]).to_pandas()
            raise ValueError(f"ShardBatchKey {shard_batch_key} not found in return")


class SingleEntityUpdate(BaseModel):
    entity_type: Literal["feature", "resolver"]
    entity_fqn: str
    entity_shortname: str

    @classmethod
    def for_resolver(cls, resolver: Resolver) -> "SingleEntityUpdate":
        return cls(
            entity_type="resolver",
            entity_fqn=resolver.fqn,
            entity_shortname=resolver.fqn.split(".")[-1],
        )

    @classmethod
    def for_feature(cls, feature: Feature) -> "SingleEntityUpdate":
        return cls(
            entity_type="feature",
            entity_fqn=feature.fqn,
            entity_shortname=feature.name,
        )


class UpdateGraphEntityResponse(BaseModel):
    """
    Represents the result of live updating a graph entity like a resolver or feature class.
    This may result in multiple individual resolvers/features being updated, e.g. if the user
    adds a new feature class w/ multiple new fields.
    """

    added: Optional[List[SingleEntityUpdate]] = None
    modified: Optional[List[SingleEntityUpdate]] = None
    removed: Optional[List[SingleEntityUpdate]] = None

    errors: Optional[List[ChalkError]] = None


class UpdateResolverResponse(BaseModel):
    updated_fqn: Optional[str] = None
    """The resolver fqn that was updated (may not be the same as the one that was requested)"""

    is_new: Optional[bool] = None
    """Whether a new resolver was created, or if an existing one was replaced"""

    errors: Optional[List[ChalkError]] = None


class FeatureObservationDeletionRequest(BaseModel):
    """
    Represents a request to target particular feature observations for deletion. Note that
    the "features" and "tags" fields are mutually exclusive -- either only one of them is
    specified, or neither is specified, in which case deletion will proceed for all
    features of the primary keys specified.
    """

    namespace: str
    """
    The namespace in which the features targeted for deletion reside.
    """

    features: Optional[List[str]] = None
    """
    An optional list of the feature names of the features that should be deleted
    for the targeted primary keys. Not specifying this and not specifying the "tags" field
    will result in all features being targeted for deletion for the specified primary keys.
    Note that this parameter and the "tags" parameter are mutually exclusive.
    """

    tags: Optional[List[str]] = None
    """
    An optional list of tags that specify features that should be targeted for deletion.
    If a feature has a tag in this list, its observations for the primary keys you listed
    will be targeted for deletion. Not specifying this and not specifying the "features"
    field will result in all features being targeted for deletion for the specified primary
    keys. Note that this parameter and the "features" parameter are mutually exclusive.
    """

    primary_keys: List[str]
    """
    The primary keys of the observations that should be targeted for deletion.
    """

    retain_offline: bool = False
    """
    If `True`, the given observations will not be removed from the offline store. (False by default)
    """

    retain_online: bool = False
    """
    If `True`, the given observations will not be removed from the online store. (False by default)
    """


class FeatureObservationDeletionResponse(BaseModel):
    """
    Contains ChalkErrors for any failures, if any, that might have occurred when trying
    to delete the features that were requested.
    """

    errors: Optional[List[ChalkError]] = None


class FeatureDropRequest(BaseModel):
    namespace: str
    """Namespace in which the features targeted for drop reside."""

    features: List[str]
    """Names of the features that should be dropped."""

    retain_offline: bool = False
    """
    If `True`, the given features will not be removed from the offline store. (False by default)
    """

    retain_online: bool = False
    """
    If `True`, the given features will not be removed from the online store. (False by default)
    """


class FeatureDropResponse(BaseModel):
    """
    Contains ChalkErrors for any failures, if any, that might have occurred when trying
    to drop the features that were requested.
    """

    errors: Optional[List[ChalkError]] = None


class GetIncrementalProgressResponse(BaseModel):
    """
    Returns information about the current state of an incremental resolver.
    Specifically, the recorded timestamps that the resolver uses to process recent data.
    If both timestamp fields are returned as None, this means the current resolver hasn't
    run yet or hasn't stored any progress data. The next time it runs it will ingest all historical data

    More information at https://docs.chalk.ai/docs/sql#incremental-queries
    """

    environment_id: EnvironmentId

    resolver_fqn: str
    """The fully qualified name of the given resolver."""

    query_name: Optional[str] = None

    max_ingested_timestamp: Optional[datetime] = None
    """The latest timestamp found in ingested data."""

    last_execution_timestamp: Optional[datetime] = None
    """The latest timestamp at which the resolver was run. If configured to do so, the
    resolver uses this timestamp instead of max_ingested_timestamp to filter input data.
    If `None`, this means that this value isn't currently used by this resolver.
    """

    errors: Optional[List[ChalkError]] = None


class SetIncrementalProgressRequest(BaseModel):
    """
    Sets the current state of an incremental resolver, specifically the timestamps it uses
    to filter inputs to only recent data, to the given timestamps.

    More information at https://docs.chalk.ai/docs/sql#incremental-queries
    """

    max_ingested_timestamp: Optional[datetime] = None
    """The latest timestamp found in ingested data.
    Timestamp must have a timezone specified.
    """

    last_execution_timestamp: Optional[datetime] = None
    """The latest time the resolver was run. If configured to do so, the
    resolver uses this timestamp instead of max_ingested_timestamp to filter input data.
    Timestamp must have a timezone specified.
    """


class BranchDeployRequest(BaseModel):
    branch_name: str
    """Name of the branch. If branch does not exist, it will be created."""

    create_only: bool = False
    """If `True`, tries to create a new branch returns an error if the branch already exists."""

    source_deployment_id: Optional[str] = None
    """Use the given deployment's source on the branch. If `None`, the latest active deployment will be used."""


class BranchDeployResponse(BaseModel):
    branch_name: str
    new_branch_created: bool = False  # deprecated field, API Server takes care of this logic now.

    source_deployment_id: str
    branch_deployment_id: str

    proto_graph_b64: Optional[str] = None
    proto_export_b64: Optional[str] = None
    errors: List[ChalkError] = Field(default_factory=list)


class BranchStartRequest(BaseModel):
    branch_environment_id: str
    """
    The environment id of the branch to start.
    """


class BranchStartResponse(BaseModel):
    status: Union[Literal["ok"], Literal["error"]]
    message: str


BranchIdParam: TypeAlias = Union[None, str, "ellipsis"]
"""
Type used for the 'branch' parameter in calls to the Chalk Client.
The branch can either be:
 1. A string that is used as the branch name for the request
 2. None, in which case the request is _not_ sent to a branch server,
 3. Ellipsis (...), indicating that the branch name (or lack thereof) is
    inferred from the ChalkClient's current branch.
"""


class StreamResolverTestStatus(str, Enum):
    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"


class StreamResolverTestMessagePayload(BaseModel):
    key: Optional[str] = None
    message_str: Optional[str] = None
    message_bytes: Optional[str] = None
    timestamp: Optional[datetime] = None
    headers: list[tuple[str, bytes]] | None = None

    class Config:
        # Add custom encoders to make `datetime` JSON serializable
        json_encoders = {
            datetime: lambda v: v.isoformat(),  # Converts datetime to ISO 8601 string
        }

    if USE_PYDANTIC_V2:

        @field_serializer("timestamp")
        def _serialize_timestamp(self, timestamp: Optional[datetime]):
            return None if timestamp is None else timestamp.isoformat()

        @field_serializer("headers")
        def _serialize_headers(self, headers: list[tuple[str, bytes]] | None):
            return None if headers is None else [(key, value.decode("unicode_escape")) for key, value in headers]

    def dict(self, *args: Any, **kwargs: Any):
        original_dict = super().dict(*args, **kwargs)
        if USE_PYDANTIC_V2:
            # Field serializers also apply when this model is nested in a request.
            return original_dict
        encoders = self.Config.json_encoders
        if original_headers := original_dict.get("headers"):
            new_headers: list[tuple[str, str]] = []
            for hk, hv in original_headers:
                new_headers.append((hk, hv.decode("unicode_escape")))
            original_dict["headers"] = new_headers
        return {
            key: (encoders[type(value)](value) if type(value) in encoders else value)
            for key, value in original_dict.items()
        }


class DataQualityTestAssertion(BaseModel):
    """One compiled check on the wire.

    Mirrors `CompiledCheck.to_assertion()` field for field, and is built from it rather than
    from hand-picked attributes, so a new field added there travels without this model having
    to learn about it.
    """

    name: str
    sql: str
    terminate_on_failure: bool
    kind: Optional[str] = None
    description: Optional[str] = None
    source_sql: Optional[str] = None
    preview_sql: Optional[str] = None


class DataQualityTestRequest(BaseModel):
    """Wire form of a `ChalkClient.test_dqm` call."""

    query_id: str
    stage: str
    assertions: List[DataQualityTestAssertion]


class DataQualityProjection(BaseModel):
    """One value a data quality check reported.

    Which field carries the value is decided by `kind`, which the check's own output column
    name declared: `_metric` populates `value`, `_distribution` populates `buckets`, and
    `_check` populates `success`. The others stay unset rather than defaulting, so a null
    `value` on a check never has to be interpreted.
    """

    name: str
    """The output column name with its kind suffix stripped, e.g. `row_count` for
    `row_count_metric`."""

    column: str
    """The output column name as written, including the suffix."""

    kind: str
    """One of `metric`, `distribution`, `check`."""

    failed: bool
    """Only a `check` can fail; a metric and a distribution are reports."""

    value: Optional[float] = None
    buckets: List[float] = Field(default_factory=list)
    success: Optional[bool] = None
    error: Optional[str] = None

    def __str__(self) -> str:
        if self.kind == "metric":
            return f"{self.name}={self.value}"
        if self.kind == "distribution":
            return f"{self.name}=<{len(self.buckets)} buckets>"
        suffix = f" ({self.error})" if self.error else ""
        return f"{self.name}={'pass' if self.success else 'FAIL'}{suffix}"


class DataQualityCheckResult(BaseModel):
    """What one check reported, or why it could not run."""

    name: str
    passed: bool
    terminate_on_failure: bool
    projections: List[DataQualityProjection] = Field(default_factory=list)

    kind: Optional[str] = None
    """How the check was written -- `bool`, `bad_rows`, `metric`, `distribution` or `sql`.
    What tells a bad-rows count of 3 apart from a metric that happens to be 3."""

    description: Optional[str] = None

    preview_sql: Optional[str] = None
    """A query returning the rows behind this verdict, for a check whose finding *is* rows.
    Not run for you: run it to look at them, which is usually the next thing you want when a
    `sql_bad_rows` check trips while you are drafting it."""

    error: Optional[str] = None
    """Set when the check could not be executed at all -- bad SQL, an unknown column, or a
    query that did not aggregate down to one row. The other checks in the same call still
    report normally, which is the point of testing them: one broken draft must not hide what
    the checks beside it found."""


class DataQualityTestResponse(BaseModel):
    """The result of `ChalkClient.test_dqm`."""

    query_id: str
    stage: str

    passed: bool
    """False when any check failed, or could not run."""

    would_terminate: bool
    """Whether a scheduled query carrying these checks would have failed this stage and
    cancelled its downstream work. Distinct from `passed` because a check declared with
    `terminate_on_failure=False` reports its failure without gating."""

    checked_uri_count: int
    """How many parquet files the checks read."""

    columns: List[str] = Field(default_factory=list)
    """The checked table's columns. Worth reading first: feature columns are dotted and must
    be quoted in the check's SQL, and a stage pointed at the wrong table shows up here."""

    assertions: List[DataQualityCheckResult] = Field(default_factory=list)

    def __str__(self) -> str:
        verdict = "passed" if self.passed else ("FAILED (would terminate)" if self.would_terminate else "FAILED")
        lines = [f"Data quality checks on {self.stage} of {self.query_id}: {verdict}"]
        for assertion in self.assertions:
            if assertion.error is not None:
                lines.append(f"  [{assertion.name}] could not run: {assertion.error}")
                continue
            gating = "" if assertion.terminate_on_failure else " (advisory)"
            for projection in assertion.projections:
                lines.append(f"  [{assertion.name}] {projection}{gating}")
            if assertion.description is not None:
                lines.append(f"      {assertion.description}")
            # Only for a check that actually tripped: on a passing one the offending rows are
            # by definition empty, and offering to go look at them would be noise.
            if not assertion.passed and assertion.preview_sql is not None:
                lines.append(f"      offending rows: {assertion.preview_sql}")
        return "\n".join(lines)


class StreamResolverTestRequest(BaseModel):
    resolver_fqn: str
    num_messages: Optional[int] = None
    test_messages: Optional[List[StreamResolverTestMessagePayload]] = None
    kafka_auto_offset_reset: Optional[Literal["earliest", "latest"]] = "earliest"
    static_stream_resolver_b64: Optional[str] = None


class StreamResolverTestResponse(BaseModel):
    status: StreamResolverTestStatus
    data_uri: Optional[str] = None
    errors: Optional[List[ChalkError]] = None
    message: Optional[str] = None

    @property
    def features(self) -> pl.DataFrame:
        if self.data_uri is None:
            raise ValueError(
                (
                    "Features were not saved to storage. "
                    "Please inspect 'ResolverTestResponse.errors' and 'ResolverTestResponse.message'."
                )
            )
        return read_parquet(self.data_uri)


class FeatherBodyType(str, Enum):
    TABLE = "TABLE"
    RECORD_BATCHES = "RECORD_BATCHES"


class OnlineQueryResultFeather(ByteBaseModel):
    has_data: bool
    scalar_data: bytes
    groups_data: ByteDict
    errors: Optional[List[str]]  # inner str is json of ChalkError to mimic Optional[List[ChalkError]]
    meta: Optional[str]  # inner str is json of QueryMeta to mimic Optional[QueryMeta]


class OnlineQueryResponseFeather(ByteBaseModel):
    query_results_bytes: ByteDict


class ResolverReplayResponse(BaseModel):
    urls: Optional[List[str]] = None
    error: Optional[str] = None


class UploadFeaturesRequest(BaseModel):
    input: Mapping[str, List[Any]]  # Values should be of type List[TJSON]
    preview_deployment_id: Optional[str] = None
    correlation_id: Optional[str] = None
    query_name: Optional[str] = None
    meta: Optional[Mapping[str, str]] = None


class UploadFeaturesResponse(BaseModel):
    errors: List[ChalkError]
    """Errors that occurred during feature upload, if any."""

    trace_id: Optional[str] = None
    """If an internal error occurs, this trace ID can be sent to Chalk Support to help debug the root cause."""


class PlanQueryRequest(BaseModel):
    inputs: List[str]
    outputs: List[str]
    expression_outputs: List[str] = Field(default_factory=list)
    staleness: Optional[Mapping[str, str]] = None
    context: Optional[OnlineQueryContext] = None
    query_name: Optional[str] = None
    query_name_version: Optional[str] = None
    deployment_id: Optional[str] = None
    branch_id: Optional[str] = None
    meta: Optional[Mapping[str, str]] = None
    num_input_rows: Optional[int] = None
    explain: bool = False
    store_plan_stages: bool = False
    encoding_options: FeatureEncodingOptions = FeatureEncodingOptions()
    planner_options: Mapping[str, Any] | None = None


class FeatureSchema(BaseModel):
    fqn: str
    primitive_type: Optional[str] = None
    rich_type: Optional[str] = None
    nullable: bool
    pyarrow_dtype: str


class PlanQueryResponse(BaseModel):
    rendered_plan: Optional[str] = None
    output_schema: List[FeatureSchema]
    errors: List[ChalkError]
    structured_plan: Optional[str] = None
    serialized_plan_proto_bytes: Optional[str] = None
    serialized_pre_optimization_logical_plan_proto_bytes: Optional[List[str]] = None
    serialized_post_optimization_logical_plan_proto_bytes: Optional[str] = None


class IngestDatasetRequest(BaseModel):
    revision_id: str
    """The ID of the dataset revision to ingest"""

    branch: Optional[str] = None
    """The branch to ingest the dataset into"""

    outputs: List[str]
    """The output features to return from the dataset"""

    store_online: bool
    """Whether to store the dataset into the online store"""

    store_offline: bool
    """Whether to store the dataset into the offline store"""

    enable_profiling: bool = False
    """Enable engine profiling for the ingestion"""

    planner_options: Optional[Mapping[str, Any]] = None

    online_timestamping_mode: Optional[str] = None
    explain: bool = False


class AnnotatedSignedUploadURL(BaseModel):
    signed_url: str
    """Signed URLs which can be uploaded to using PUT requests"""

    filename: str
    """Filenames which the signed URLs correspond to"""


class OfflineQueryParquetUploadURLResponse(BaseModel):
    # there is one pair of url for each partition
    urls: Tuple[AnnotatedSignedUploadURL, ...]
    """Signed URLs which can be uploaded to using PUT requests"""


class FeatureStatistics(BaseModel):
    feature_fqn: str
    count: int
    null_count: int
    zero_count: Optional[int] = None
    mean: Optional[float] = None
    std: Optional[float] = None
    max: Optional[float] = None
    min: Optional[float] = None
    # each tuple is of the form (percentile, value) where 0 (minimum) <= percentile <= 1 (maximum)
    approx_percentiles: Optional[List[Tuple[float, float]]] = None
    logical_type: Optional[str] = None


class FeatureStatisticsResponse(BaseModel):
    data: List[FeatureStatistics]


class PingRequest(BaseModel):
    num: Optional[int] = None


class PingResponse(BaseModel):
    num: int


class ModelUploadUrlResponse(BaseModel):
    model_artifact_id: str
    upload_urls: Mapping[str, str]


class RegisterModelResponse(BaseModel):
    model_id: str
    model_name: str
    description: str
    metadata: Mapping[str, Any]
    created_by: str
    created_at: Optional[datetime] = None


class RegisterModelVersionResponse(BaseModel):
    model_id: str
    model_name: str
    model_version: int
    artifact: Any = None
    aliases: List[str]
    created_by: str
    created_at: Optional[datetime] = None


class RegisterModelArtifactResponse(BaseModel):
    artifact_id: str
    path: str
    spec: Any = None
    metadata: Mapping[str, Any]
    created_by: str
    created_at: Optional[datetime] = None


@dataclasses.dataclass(frozen=True)
class ModelArtifactSpec:
    model_type: Optional[ModelType]  # None for image-only models (no serialized artifact)
    model_class: Optional[ModelClass]
    model_encoding: Optional[ModelEncoding]
    model_files: List[str]
    additional_files: List[str]
    input_schema: Any
    output_schema: Any
    metadata: Mapping[str, Any]
    input_features: list[str]
    output_features: list[str]
    dependencies: List[str]


@dataclasses.dataclass(frozen=True)
class DownloadModelArtifactResult:
    model_name: str
    model_version: int
    model_artifact: ModelArtifactSpec
    downloaded_model_files: List[str]
    downloaded_additional_files: List[str]


@dataclasses.dataclass(frozen=True)
class ModelNamespaceResponse:
    """A model namespace (all versions). Informational; not callable."""

    model_id: str
    model_name: str
    description: Optional[str]
    metadata: Mapping[str, Any]
    created_by: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    archived_at: Optional[datetime] = None
    latest_model_version: Optional[Any] = None


@dataclasses.dataclass(frozen=True)
class ModelVersionResponse(abc.ABC):
    """A registered model version; see RegisteredModelVersion / DeployedModelVersion."""

    model_id: str
    """Server-assigned id of the model namespace this version belongs to."""

    model_name: str
    """Name of the model namespace, e.g. ``"RiskScoreModel"``."""

    version: int
    """Version number within the namespace. Versions are immutable once registered."""

    created_by: str
    created_at: Optional[datetime] = None
    model_artifact: Optional[ModelArtifactSpec] = None
    """The registered artifact (files, schemas, dependencies), when one was uploaded."""

    input_features: List[str] = dataclasses.field(default_factory=list)
    """Input feature names, in the order ``remote()`` binds positional arguments."""

    output_features: List[str] = dataclasses.field(default_factory=list)
    """Output feature names produced by the model."""

    @abc.abstractmethod
    def remote(self, *args: Any, **kwargs: Any) -> Any:
        """Invoke the deployed model with one row of feature values, returning its output."""
        ...

    @abc.abstractmethod
    def defer(self, *args: Any, **kwargs: Any) -> Any:
        """Enqueue the same call ``remote()`` would make, returning a handle immediately."""
        ...


@dataclasses.dataclass(frozen=True)
class RegisteredModelVersion(ModelVersionResponse):
    """A version that is registered but not deployed.

    `ChalkClient.get_model_version` returns this when the version has no deployment
    serving it. It carries the same metadata as a `DeployedModelVersion` but cannot be
    invoked — deploy it with ``create_model_deployment()`` first.
    """

    def remote(self, *args: Any, **kwargs: Any) -> Any:
        """Always raises: this version is not deployed.

        Raises
        ------
        ModelNotDeployedError
            Every call. Deploy the version with ``create_model_deployment()``
            to get a `DeployedModelVersion`, whose ``remote()`` invokes the model.
        """
        from chalk.client._model_remote import ModelNotDeployedError

        raise ModelNotDeployedError(
            f"Model {self.model_name!r} v{self.version} is not deployed. "
            + "Deploy it with `create_model_deployment()` before calling `.remote()`."
        )

    def defer(self, *args: Any, **kwargs: Any) -> Any:
        from chalk.client._model_remote import ModelNotDeployedError

        raise ModelNotDeployedError(
            f"Model {self.model_name!r} v{self.version} is not deployed. "
            + "Deploy it with `create_model_deployment()` before calling `.defer()`."
        )


@dataclasses.dataclass(frozen=True)
class DeployedModelVersion(ModelVersionResponse):
    """A deployed version. ``remote()`` and ``defer()`` call the `ModelDeployment` serving it."""

    _deployment: Any = dataclasses.field(default=None, repr=False, compare=False)

    @property
    def deployment(self) -> "ModelDeployment":
        """The deployment this version resolved to, which ``remote()`` and ``defer()`` call."""
        return self._deployment

    def with_options(self, *, retries: Optional[Union[int, RetryPolicy]] = None) -> "DeployedModelVersion":
        """Return a scoped model handle with the selected invocation retry policy."""
        return dataclasses.replace(self, _deployment=self._deployment.with_options(retries=retries))

    def remote(self, *args: Any, **kwargs: Any) -> Any:
        """Invoke the model with one row of feature values, blocking until it responds.

        Calls `deployment`; see `ModelDeployment.remote`. Redeploying or rolling back that
        deployment changes its selected version, and this handle follows it, so ``version``
        is the version looked up, not necessarily the one serving the call.

        Examples
        --------
        >>> from chalk.client import ChalkClient
        >>> model = ChalkClient().get_model_version("RiskScoreModel")
        >>> model.remote(txn_amount=42.0, account_age_days=365)
        0.83
        >>> model.remote(42.0, 365)  # positional, in input_features order
        0.83
        """
        return self._deployment.remote(*args, **kwargs)

    def defer(self, *args: Any, **kwargs: Any) -> Any:
        """Enqueue this call on `deployment`'s queue, returning a ``ModelCallHandle``.

        See `ModelDeployment.defer`; ``handle.get()`` returns what ``remote()`` would have.
        """
        return self._deployment.defer(*args, **kwargs)


class CreateModelTrainingJobResponse(BaseModel):
    success: bool
    task_id: Optional[str] = None
    """The server-side task id for the training run. This is the value to pass
    as ``run_id`` to ``ChalkClient.promote_model_artifact`` when promoting an
    artifact produced by this run. Optional for backwards compatibility with
    callers that constructed the response manually."""


class ScheduledQueryRunStatus(str, Enum):
    """Status of a scheduled query run."""

    UNSPECIFIED = "UNSPECIFIED"
    INITIALIZING = "INITIALIZING"
    INIT_FAILED = "INIT_FAILED"
    SKIPPED = "SKIPPED"
    QUEUED = "QUEUED"
    WORKING = "WORKING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELED = "CANCELED"


@dataclasses.dataclass
class OfflineQueryInfo:
    """Metadata for an offline query backing a scheduled query run."""

    operation_id: str
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    status: Optional[str] = None
    has_errors: Optional[bool] = None
    dataset_id: Optional[str] = None
    dataset_name: Optional[str] = None

    @staticmethod
    def from_proto(proto: Any) -> "OfflineQueryInfo":
        from datetime import timezone

        def _ts(ts: Any) -> Optional[datetime]:
            if ts and (ts.seconds or ts.nanos):
                return datetime.fromtimestamp(ts.seconds + ts.nanos / 1e9, tz=timezone.utc)
            return None

        _status_map = {
            0: "UNSPECIFIED",
            1: "UNKNOWN",
            2: "WORKING",
            3: "FAILED",
            4: "COMPLETED",
            5: "CANCELED",
            6: "QUEUED",
        }

        return OfflineQueryInfo(
            operation_id=proto.operation_id,
            created_at=_ts(proto.created_at),
            completed_at=_ts(proto.completed_at),
            status=_status_map.get(proto.status, None) if proto.HasField("status") else None,
            has_errors=proto.has_errors if proto.HasField("has_errors") else None,
            dataset_id=proto.dataset_id if proto.HasField("dataset_id") else None,
            dataset_name=proto.dataset_name if proto.HasField("dataset_name") else None,
        )


@dataclasses.dataclass
class OfflineQueryProfilePercentileStats:
    p50: float
    p75: float
    p90: float
    p99: float
    p_max: float

    @staticmethod
    def from_proto(proto: Any) -> "OfflineQueryProfilePercentileStats":
        return OfflineQueryProfilePercentileStats(
            p50=proto.p50,
            p75=proto.p75,
            p90=proto.p90,
            p99=proto.p99,
            p_max=proto.p_max,
        )


@dataclasses.dataclass
class OfflineQueryProfileSummaryRow:
    source: str
    metric: str
    count: int
    stats: Optional[OfflineQueryProfilePercentileStats] = None

    @staticmethod
    def from_proto(proto: Any) -> "OfflineQueryProfileSummaryRow":
        return OfflineQueryProfileSummaryRow(
            source=proto.source,
            metric=proto.metric,
            count=proto.count,
            stats=(OfflineQueryProfilePercentileStats.from_proto(proto.stats) if proto.HasField("stats") else None),
        )


@dataclasses.dataclass
class OfflineQueryProfileSummary:
    operation_id: str
    status: str
    shard_count: int
    performance_shards: int
    pod_names: List[str]
    rows: List[OfflineQueryProfileSummaryRow]
    warnings: List[str]

    @staticmethod
    def from_proto(proto: Any) -> "OfflineQueryProfileSummary":
        _status_map = {
            0: "UNSPECIFIED",
            1: "UNKNOWN",
            2: "WORKING",
            3: "FAILED",
            4: "COMPLETED",
            5: "CANCELED",
            6: "QUEUED",
        }

        return OfflineQueryProfileSummary(
            operation_id=proto.operation_id,
            status=_status_map.get(proto.status, "UNKNOWN"),
            shard_count=proto.shard_count,
            performance_shards=proto.performance_shards,
            pod_names=list(proto.pod_names),
            rows=[OfflineQueryProfileSummaryRow.from_proto(row) for row in proto.rows],
            warnings=list(proto.warnings),
        )


@dataclasses.dataclass
class WorkflowExecutionInfo:
    """Metadata for a workflow execution backing a scheduled query run."""

    id: str
    created_at: Optional[datetime] = None
    finalized_at: Optional[datetime] = None
    status: Optional[str] = None
    kind: Optional[str] = None

    @staticmethod
    def from_proto(proto: Any) -> "WorkflowExecutionInfo":
        from datetime import timezone

        def _ts(ts: Any) -> Optional[datetime]:
            if ts and (ts.seconds or ts.nanos):
                return datetime.fromtimestamp(ts.seconds + ts.nanos / 1e9, tz=timezone.utc)
            return None

        _status_map = {
            0: "UNSPECIFIED",
            1: "QUEUED",
            2: "WORKING",
            3: "COMPLETED",
            4: "FAILED",
            5: "CANCELED",
        }
        _kind_map = {
            0: "UNSPECIFIED",
            1: "MANUAL",
            2: "CRON",
            3: "SCHEDULED_QUERY",
        }

        return WorkflowExecutionInfo(
            id=proto.id,
            created_at=_ts(proto.created_at),
            finalized_at=_ts(proto.finalized_at) if proto.HasField("finalized_at") else None,
            status=_status_map.get(proto.status, None),
            kind=_kind_map.get(proto.kind, None),
        )


@dataclasses.dataclass
class ScheduledQueryRun:
    """A single scheduled query run."""

    id: int
    environment_id: str
    deployment_id: str
    run_id: str
    cron_query_id: int
    cron_query_schedule_id: int
    cron_name: str
    gcr_execution_id: str
    gcr_job_name: str
    offline_query_id: str
    created_at: datetime
    updated_at: datetime
    status: ScheduledQueryRunStatus
    blocker_operation_id: str
    workflow_execution_id: Optional[str] = None
    offline_query_meta: Optional[OfflineQueryInfo] = None
    workflow_execution: Optional[WorkflowExecutionInfo] = None

    @staticmethod
    def from_proto(proto_run: Any) -> "ScheduledQueryRun":
        """Convert a proto ScheduledQueryRun to the dataclass version."""
        from datetime import timezone

        # Map proto status enum to our enum
        status_map = {
            0: ScheduledQueryRunStatus.UNSPECIFIED,
            1: ScheduledQueryRunStatus.INITIALIZING,
            2: ScheduledQueryRunStatus.INIT_FAILED,
            3: ScheduledQueryRunStatus.SKIPPED,
            4: ScheduledQueryRunStatus.QUEUED,
            5: ScheduledQueryRunStatus.WORKING,
            6: ScheduledQueryRunStatus.COMPLETED,
            7: ScheduledQueryRunStatus.FAILED,
            8: ScheduledQueryRunStatus.CANCELED,
        }

        # Helper to convert proto Timestamp to datetime
        def _timestamp_to_datetime(ts: Any) -> datetime:
            return datetime.fromtimestamp(ts.seconds + ts.nanos / 1e9, tz=timezone.utc)

        return ScheduledQueryRun(
            id=proto_run.id,
            environment_id=proto_run.environment_id,
            deployment_id=proto_run.deployment_id,
            run_id=proto_run.run_id,
            cron_query_id=proto_run.cron_query_id,
            cron_query_schedule_id=proto_run.cron_query_schedule_id,
            cron_name=proto_run.cron_name,
            gcr_execution_id=proto_run.gcr_execution_id,
            gcr_job_name=proto_run.gcr_job_name,
            offline_query_id=proto_run.offline_query_id,
            created_at=_timestamp_to_datetime(proto_run.created_at),
            updated_at=_timestamp_to_datetime(proto_run.updated_at),
            status=status_map.get(proto_run.status, ScheduledQueryRunStatus.UNSPECIFIED),
            blocker_operation_id=proto_run.blocker_operation_id,
            workflow_execution_id=proto_run.workflow_execution_id or None,
        )


@dataclasses.dataclass
class OfflineQueryReport:
    operation_kind: BatchOpKind
    status: BatchOpStatus
    environment_id: str
    deployment_id: str
    started_at: Optional[datetime]
    ended_at: Optional[datetime]
    all_errors: Optional[List[ChalkError]] = None


@dataclasses.dataclass
class JobQueueItem:
    """A single job in the data plane job queue."""

    id: int
    job_name: Optional[str] = None
    state: Optional[str] = None
    kind: Optional[str] = None
    operation_id: Optional[str] = None
    environment_id: Optional[str] = None
    deployment_id: Optional[str] = None
    resource_group: Optional[str] = None
    workflow_execution_id: Optional[str] = None
    created_at: Optional[datetime] = None
    scheduled_at: Optional[datetime] = None
    finalized_at: Optional[datetime] = None

    @staticmethod
    def from_proto(proto: Any) -> "JobQueueItem":
        from datetime import timezone

        def _ts(ts: Any) -> Optional[datetime]:
            if ts and (ts.seconds or ts.nanos):
                return datetime.fromtimestamp(ts.seconds + ts.nanos / 1e9, tz=timezone.utc)
            return None

        _state_map = {
            0: "UNSPECIFIED",
            1: "SCHEDULED",
            2: "RUNNING",
            3: "COMPLETED",
            4: "FAILED",
            5: "CANCELED",
            6: "NOT_READY",
            7: "WAITING",
        }
        _kind_map = {
            0: "UNSPECIFIED",
            1: "ASYNC_OFFLINE_QUERY",
            2: "SCHEDULED_QUERY",
            3: "SCRIPT_TASK",
            4: "CHALKSQL_RUN",
            5: "DATAFRAME_RUN",
        }

        return JobQueueItem(
            id=proto.id,
            job_name=proto.job_name if proto.HasField("job_name") else None,
            state=_state_map.get(proto.state, "UNSPECIFIED"),
            kind=_kind_map.get(proto.kind, "UNSPECIFIED"),
            operation_id=proto.operation_id if proto.HasField("operation_id") else None,
            environment_id=proto.environment_id or None,
            deployment_id=proto.deployment_id or None,
            resource_group=proto.resource_group or None,
            workflow_execution_id=proto.workflow_execution_id if proto.HasField("workflow_execution_id") else None,
            created_at=_ts(proto.created_at),
            scheduled_at=_ts(proto.scheduled_at) if proto.HasField("scheduled_at") else None,
            finalized_at=_ts(proto.finalized_at) if proto.HasField("finalized_at") else None,
        )


@dataclasses.dataclass
class ManualTriggerScheduledQueryResponse:
    """Response from manually triggering a scheduled query."""

    scheduled_query_run: ScheduledQueryRun

    @staticmethod
    def from_proto(proto_response: Any) -> "ManualTriggerScheduledQueryResponse":
        """Convert a proto ManualTriggerScheduledQueryResponse to the dataclass version."""
        return ManualTriggerScheduledQueryResponse(
            scheduled_query_run=ScheduledQueryRun.from_proto(proto_response.scheduled_query_run),
        )


class OfflineStoreTable(BaseModel, frozen=True):
    """Describes a single offline store table for a feature at a given internal version."""

    fqn: str
    """The fully-qualified name of the feature this table stores (e.g. ``user.fico_score``)."""

    internal_version: int
    """The internal version of the feature this table corresponds to."""

    table_name: str
    """The offline store table name in the warehouse (e.g. ``feat_<58-hex-chars>``)."""


class TeamMember(BaseModel, frozen=True):
    """A member of your Chalk team. ``deactivated_at`` is set only for deactivated members, which ``list_team_members`` returns when ``include_deactivated=True``."""

    id: str
    """The member's Chalk user id."""

    name: Optional[str]
    """The member's display name, or ``None`` if none is set."""

    email: Optional[str]
    """The member's email address, or ``None`` if none is recorded."""

    deactivated_at: Optional[datetime]
    """When the member was deactivated, in UTC, or ``None`` if they are still active."""

    @staticmethod
    def from_proto(proto: Any) -> "TeamMember":
        """Convert a proto ``User`` to a ``TeamMember``."""
        from datetime import timezone

        return TeamMember(
            id=proto.id,
            name=proto.name if proto.HasField("name") else None,
            email=proto.email if proto.HasField("email") else None,
            deactivated_at=(
                datetime.fromtimestamp(proto.deactivated_at.seconds + proto.deactivated_at.nanos / 1e9, tz=timezone.utc)
                if proto.HasField("deactivated_at")
                else None
            ),
        )
