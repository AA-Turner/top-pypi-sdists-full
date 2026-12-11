from __future__ import annotations

import base64
import collections.abc
import contextlib
import html
import inspect
import itertools
import json
import os
import pathlib
import random
import re
import socket
import string
import subprocess
import sys
import time
import traceback
import uuid
import warnings
from concurrent.futures import Future, ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError
from datetime import date, datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Collection,
    Dict,
    Iterable,
    List,
    Literal,
    Mapping,
    MutableMapping,
    NoReturn,
    Optional,
    Sequence,
    Tuple,
    Type,
    TypeVar,
    Union,
    cast,
    overload,
)
from urllib.parse import urljoin

import pyarrow as pa
import requests
import requests.structures
from requests import HTTPError
from requests.adapters import DEFAULT_POOLBLOCK, DEFAULT_POOLSIZE, DEFAULT_RETRIES, HTTPAdapter
from typing_extensions import override
from urllib3 import Retry

import chalk._repr.utils as repr_utils
from chalk._reporting.models import BatchOpStatus, BatchReport, BatchReportResponse
from chalk._reporting.progress import ProgressService
from chalk._upload_features.utils import to_multi_upload_inputs
from chalk._version import __version__ as chalkpy_version
from chalk.client._chalkdf_import import is_chalkdf_dataframe
from chalk.client._internal_models.models import INDEX_COL_NAME, TS_COL_NAME, OfflineQueryGivensVersion
from chalk.client.client import ChalkClient
from chalk.client.client_headers import (
    CHALK_BRANCH_ID_HEADER,
    CHALK_CLIENT_ID_HEADER,
    CHALK_DEPLOYMENT_TAG_HEADER,
    CHALK_DEPLOYMENT_TYPE_HEADER,
    CHALK_ENV_ID_HEADER,
    CHALK_FEATURES_VERSIONED_HEADER,
    CHALK_PREVIEW_DEPLOYMENT_HEADER,
    CHALK_QUERY_NAME_HEADER,
    CHALK_SERVER_HEADER,
)
from chalk.client.dataset import (
    DatasetImpl,
    DatasetRevisionImpl,
    DatasetVersion,
    dataset_from_response,
    load_dataset,
    load_schema,
)
from chalk.client.exc import CHALK_TRACE_ID_KEY, ChalkAuthException, ChalkBaseException, ChalkCustomException
from chalk.client.model_deployment import (
    DEPLOY_MODEL_VERSION_DEPRECATION,
    ListModelDeploymentRevisionsResponse,
    ListModelDeploymentsResponse,
    ModelDeployment,
    ModelDeploymentRevision,
    ModelDeploymentSpec,
    QueuePolicy,
)
from chalk.client.models import (
    TIMEDELTA_PREFIX,
    AggregateBackfillResponse,
    BranchDeployRequest,
    BranchDeployResponse,
    BranchIdParam,
    BulkOnlineQueryResponse,
    BulkOnlineQueryResult,
    ChalkError,
    ChalkException,
    ComputeResolverOutputRequest,
    ComputeResolverOutputResponse,
    CreateModelTrainingJobResponse,
    CreateOfflineQueryJobRequest,
    CreateOfflineQueryJobResponse,
    CreatePromptEvaluationRequest,
    DataQualityTestAssertion,
    DataQualityTestRequest,
    DataQualityTestResponse,
    DatasetIcebergConversionResponse,
    DatasetJobStatusRequest,
    DatasetResponse,
    DatasetRevisionPreviewResponse,
    DatasetRevisionSummaryResponse,
    DownloadModelArtifactResult,
    ErrorCode,
    ExchangeCredentialsRequest,
    ExchangeCredentialsResponse,
    FeatureDropRequest,
    FeatureDropResponse,
    FeatureObservationDeletionRequest,
    FeatureObservationDeletionResponse,
    FeatureResult,
    FeatureStatisticsResponse,
    GetIncrementalProgressResponse,
    GetOfflineQueryJobResponse,
    IngestDatasetRequest,
    JobQueueItem,
    ListDatasetsResponse,
    ManualTriggerScheduledQueryResponse,
    ModelNamespaceResponse,
    ModelVersionResponse,
    MultiUploadFeaturesRequest,
    MultiUploadFeaturesResponse,
    NamedQueryMetadata,
    NamespaceFilter,
    OfflineQueryContext,
    OfflineQueryDeadlineOptions,
    OfflineQueryInfo,
    OfflineQueryInput,
    OfflineQueryInputDataFramePlan,
    OfflineQueryInputSql,
    OfflineQueryInputUri,
    OfflineQueryParquetUploadURLResponse,
    OfflineQueryProfileSummary,
    OfflineQueryReport,
    OfflineQueryWriteTo,
    OfflineStoreTable,
    OnlineQuery,
    OnlineQueryContext,
    OnlineQueryManyRequest,
    OnlineQueryRequest,
    OnlineQueryResponse,
    OnlineQueryResponseFeather,
    OnlineQueryResultFeather,
    OutputExpression,
    PersistenceSettings,
    PingRequest,
    PingResponse,
    PlanQueryRequest,
    PlanQueryResponse,
    QueryMeta,
    RedeployResponse,
    RegisteredModelVersion,
    RegisterModelResponse,
    RegisterModelVersionResponse,
    ResolverReplayResponse,
    ResolverRunResponse,
    ResourceRequests,
    ScheduledQueryRun,
    SetDatasetRevisionMetadataRequest,
    SetDatasetRevisionMetadataResponse,
    SetIncrementalProgressRequest,
    StreamResolverTestMessagePayload,
    StreamResolverTestRequest,
    StreamResolverTestResponse,
    TeamMember,
    TriggerResolverRunRequest,
    UnloadResolvers,
    UploadedParquetShardedOfflineQueryInput,
    UploadFeaturesRequest,
    UploadFeaturesResponse,
    WhoAmIResponse,
    WorkflowExecutionInfo,
    resolve_multi_query_query_name,
)
from chalk.client.response import Dataset, FeatureReference, OnlineQueryResult
from chalk.client.serialization.query_serialization import MULTI_QUERY_MAGIC_STR, write_query_to_buffer
from chalk.config.auth_config import load_token
from chalk.config.project_config import load_project_config
from chalk.config.web_identity import (
    WEB_IDENTITY_TOKEN_FILE_ENV_VAR,
    WebIdentityTokenError,
    get_web_identity_token,
    invalidate_web_identity_token,
    web_identity_token_file_from_env,
)
from chalk.features import (
    DataFrame,
    Feature,
    FeatureNotFoundException,
    FeatureWrapper,
    ensure_feature,
    live_updates,
    unwrap_feature,
)
from chalk.features._encoding.inputs import (
    InputSchemaHint,
    encode_relaxed_shape_input_column,
    input_schema_hint_to_projection_strings,
    recursive_encode_inputs,
    validate_iterable_values_in_mapping,
)
from chalk.features._encoding.json import FeatureEncodingOptions
from chalk.features._encoding.outputs import encode_outputs, encode_partition_expr
from chalk.features.feature_set import Features, is_feature_set_class
from chalk.features.pseudofeatures import CHALK_TS_FEATURE
from chalk.features.resolver import Resolver, StreamResolver
from chalk.features.tag import BranchId, DeploymentId, EnvironmentId
from chalk.importer import CHALK_IMPORT_FLAG
from chalk.ml import ModelClass, ModelEncoding, ModelRunCriterion, ModelType
from chalk.ml.model_file_transfer import SourceConfig
from chalk.parsed._proto.utils import encode_proto_to_b64
from chalk.parsed.branch_state import BranchGraphSummary
from chalk.parsed.to_proto import ToProtoConverter
from chalk.prompts import Prompt
from chalk.queries.data_quality import DataQualityCheck, check_env_overrides, resolve_test_stage
from chalk.queries.query_context import ContextJsonDict, JsonValue
from chalk.scalinggroup.spec import (
    AutoScalingSpec,
    ComputeClass,
    DeleteScalingGroupResponse,
    ExecutionBackend,
    GrpcReadinessProbe,
    GrpcStartupProbe,
    ListScalingGroupsResponse,
    ScalingGroup,
    ScalingGroupResourceRequest,
)
from chalk.utils import notebook
from chalk.utils.collections import FrozenOrderedSet
from chalk.utils.df_utils import chunk_table, pa_table_to_pl_df, table_from_arrow_ipc, table_to_arrow_ipc
from chalk.utils.duration import parse_chalk_duration, timedelta_to_duration, translate_windowed_fqn
from chalk.utils.environment_parsing import env_var_bool
from chalk.utils.log_with_context import get_logger
from chalk.utils.missing_dependency import missing_dependency_exception
from chalk.utils.notebook import resolve_script_entrypoint, resolve_train_script, validate_train_script
from chalk.utils.pandas_utils import is_pandas_dataframe, require_pandas
from chalk.utils.pydanticutil.pydantic_compat import get_pydantic_model_json, is_pydantic_basemodel_instance
from chalk.utils.retry import retry_call, retry_if_exception_message, wait_exponential_jitter
from chalk.utils.string import s
from chalk.utils.tracing import current_or_new_trace_context, current_trace_context, inject_trace_context, safe_trace
from chalk_rs import parse_datetime as _parse_datetime

if TYPE_CHECKING:
    import ssl

    import pandas as pd
    import polars as pl
    from polars._typing import PolarsDataType
    from pydantic import BaseModel, ValidationError
    from rich.table import Table

    from chalk.client._chalkdf_import import ChalkDfDataFrame
    from chalk.client._internal_models.check import Result
    from chalk.client.client_grpc import ChalkGRPCClient
    from chalk.integrations import IcebergWriteTo
    from chalk.queries.named_query import NamedQuery
    from chalk.testing import FeatureAssertion, StreamMessage, UploadFeatures
    from chalk.workflows import WorkflowDefinition
    from chalk.workflows._remote import ChalkAuthorization, WorkflowRunHandle

    QueryInput = Union[Mapping[FeatureReference, Any], pd.DataFrame, pl.DataFrame, DataFrame]
    QueryInputTime = Union[Sequence[datetime], datetime, None]
else:
    from chalk.utils.pydanticutil.sdk import BaseModel, ValidationError


_logger = get_logger(__name__)

_RETRYABLE_OFFLINE_QUERY_STATUS_EXCEPTIONS = (
    requests.exceptions.ConnectionError,
    requests.exceptions.Timeout,
    requests.exceptions.ChunkedEncodingError,
)


def _is_retryable_offline_query_status_exception(exc: Exception) -> bool:
    """Retry transient transport failures and server errors while polling job status."""
    if isinstance(exc, _RETRYABLE_OFFLINE_QUERY_STATUS_EXCEPTIONS):
        return True
    return retry_if_exception_message(r"\b5\d\d\b|dialing")(exc)


PROMPT_EVALUATION_DEPRECATION = "prompt_evaluation() is deprecated; use Evaluations (chalkcompute.Evaluation) instead."

T = TypeVar("T")


class _ChalkHTTPException(BaseModel):
    detail: str
    trace: Optional[str] = None
    errors: Optional[List[ChalkError]] = None


class _BranchDeploymentInfo(BaseModel):
    deployment_id: str
    created_at: datetime


class _BranchInfo(BaseModel):
    name: str
    latest_deployment: Optional[str] = None
    latest_deployment_time: Optional[datetime] = None
    deployments: List[_BranchDeploymentInfo]


class _BranchMetadataResponse(BaseModel):
    branches: List[_BranchInfo]

    def __str__(self):
        def _make_line(info: _BranchInfo) -> str:
            latest_str = ""
            if info.latest_deployment_time and info.latest_deployment_time:
                latest_str = f" -- latest: {info.latest_deployment_time.isoformat()} ({info.latest_deployment})"
            return f"* `{info.name}`:\t{len(info.deployments)} deployments" + latest_str

        return "\n".join(_make_line(bi) for bi in self.branches)


def _do_query_errors_match(
    actual: FrozenOrderedSet[ChalkError],
    expected: FrozenOrderedSet[ChalkError],
) -> bool:
    return actual == expected


def _do_resultsets_match(
    actual: Sequence[Any],
    expected: Sequence[Any],
    float_rel_tolerance: float = 1e-6,
    float_abs_tolerance: float = 1e-12,
) -> bool:
    if len(actual) != len(expected):
        return False
    for a in actual:
        matched = False
        for i, e in enumerate(expected):
            if _does_result_match(a, e, float_rel_tolerance, float_abs_tolerance):
                matched = True
                expected = [x for j, x in enumerate(expected) if j != i]
                break
        if not matched:
            return False
    return True


def _get_caller(frames: int = 1) -> Optional[str]:
    frames += 1
    frame = inspect.currentframe()
    for _ in range(frames):
        if frame:
            frame = frame.f_back
    if frame:
        return f"{frame.f_code.co_filename}:{frame.f_lineno}"
    return "<unknown>"


def _fail_test(message: str, frames: int = 1) -> NoReturn:
    caller = _get_caller(frames=frames + 1)
    try:
        import pytest
    except ImportError:
        pytest = None

    if pytest and caller:
        pytest.fail(f"{caller}: {message}", pytrace=False)
    elif pytest:
        pytest.fail(message)

    raise AssertionError(f"{caller}: {message}")


def _does_result_match(
    a: Result,
    e: Result,
    float_rel_tolerance: float = 1e-6,
    float_abs_tolerance: float = 1e-12,
) -> bool:
    try:
        import polars as pl
        import polars.testing as pl_test
    except ImportError:
        raise missing_dependency_exception("chalkpy[runtime]")

    if a.fqn != e.fqn:
        return False
    elif a.pkey != e.pkey:
        return False
    elif a.cache_hit != e.cache_hit:
        return False
    elif isinstance(e.error, ErrorCode):
        # If all we expect is an error code, then match the error code
        return isinstance(a.error, ChalkError) and a.error.code == e.error
    elif e.error is not None:
        assert isinstance(e.error, ChalkError), f"Failed to validate result: the error {e.error} must be a ChalkError!"
        return a.error == e.error
    elif a.error is not None:
        # If no error is expected, then there must not have been an error, and the values must match
        return False

    expected_value = e.value
    if isinstance(expected_value, DataFrame):
        expected_value = expected_value.to_polars().collect()
    if isinstance(a.value, pl.DataFrame) and isinstance(expected_value, pl.DataFrame):
        try:
            pl_test.assert_frame_equal(
                a.value,
                expected_value,
                check_column_order=False,
                check_row_order=False,
            )
        except AssertionError as exc:
            print(exc)
            return False
        else:
            return True
    elif not isinstance(a.value, pl.DataFrame) and not isinstance(expected_value, pl.DataFrame):
        maybe_feature = Feature.from_root_fqn(a.fqn)
        if maybe_feature.is_feature_time or maybe_feature.is_scalar:
            converter = maybe_feature.converter
            if maybe_feature.is_has_many_subfeature:
                try:
                    expected_value = sorted(converter.from_rich_to_json(v) for v in expected_value)  # type: ignore

                except TypeError:
                    expected_value = sorted(
                        [converter.from_rich_to_json(v) for v in expected_value],  # type: ignore
                        key=json.dumps,
                    )
            else:
                expected_value = converter.from_rich_to_json(expected_value, missing_value_strategy="allow")
        if isinstance(a.value, float) and isinstance(expected_value, (float, int)):
            from chalk.utils.comparison import floats_are_close

            return floats_are_close(a.value, expected_value, float_rel_tolerance, float_abs_tolerance)
        return a.value == expected_value
    return False


def _validate_offline_query_inputs(
    inputs: Mapping[Union[str, Feature, Any], Any],
) -> Mapping[str, Any]:
    """Validate the mapping's values and normalize its keys (features, feature references,
    plain strings, ...) to root-fqn strings."""
    if len(inputs) == 0:
        return {}

    def _is_scalar(v: Any):
        return not isinstance(v, collections.abc.Iterable) or isinstance(v, str)

    scalar_values = {k: v for (k, v) in inputs.items() if _is_scalar(v)}
    if len(scalar_values) == len(inputs):
        return {str(k): [v] for (k, v) in inputs.items()}
    elif len(scalar_values) > 0:
        first_key = next(iter(scalar_values.keys()))
        error_msg = (
            f"Failed to parse query inputs: offline_query() expects multiple input values for each feature. "
            f"Found a single value of type {type(inputs[first_key])} for key '{str(first_key)}'."
        )
        raise ValueError(error_msg)
    else:
        validated_inputs = {str(k): v for (k, v) in inputs.items()}
        length = None
        for k, v in validated_inputs.items():
            if length is None:
                length = len(list(v))
            elif length != len(list(v)):
                raise ChalkBaseException(
                    errors=[
                        ChalkError.create(
                            code=ErrorCode.VALIDATION_FAILED,
                            message=(
                                f"This query specified {length} output row{s(length)}, "
                                + f"but the `{k}` argument contains {len(list(v))} value{s(len(list(v)))}."
                            ),
                        )
                    ],
                )
        return validated_inputs


def _pandas_to_arrow_table(dataframe: Any) -> pa.Table:
    dataframe = dataframe.rename(columns={k: str(k) for k in dataframe.columns})
    dataframe.columns = dataframe.columns.astype("string")
    return pa.Table.from_pandas(dataframe, preserve_index=False)


def _query_input_to_arrow_table(query_input: QueryInput) -> pa.Table:
    # polars is optional here: a polars DataFrame input can only exist if polars is installed.
    try:
        import polars as pl
    except ImportError:
        pl = None

    if isinstance(query_input, DataFrame):
        return query_input.to_pyarrow()
    elif pl is not None and isinstance(query_input, pl.DataFrame):
        return query_input.to_arrow()
    elif isinstance(query_input, pa.Table):
        return query_input
    elif isinstance(query_input, pa.RecordBatch):
        return pa.Table.from_batches([query_input])
    elif is_pandas_dataframe(query_input):
        return _pandas_to_arrow_table(query_input)
    elif isinstance(query_input, collections.abc.Mapping):  # pyright: ignore[reportUnnecessaryIsInstance]
        # Note: prefer to build pyarrow collections directly instead of trying to
        # round-trip the data through polars, since polars cannot natively represent
        # some important types (e.g. a has-many feature list[struct[...]]) and instead
        # produces Object columns, which get exported to arrow as `fixed_size_binary[8]`
        # as the raw object pointer bytes.
        validated_input = _validate_offline_query_inputs(query_input)
        columns: dict[str, Union[pa.Array, pa.ChunkedArray]] = {}
        for column_name, values in validated_input.items():
            try:
                feature = Feature.from_root_fqn(column_name)
            except FeatureNotFoundException:
                feature = None
            columns[column_name] = encode_relaxed_shape_input_column(feature, values, column_name=column_name)
        return pa.Table.from_pydict(columns)
    else:
        pd = require_pandas()
        return _pandas_to_arrow_table(pd.DataFrame(cast(Any, query_input)))


def _get_column_names(query_input: QueryInput) -> List[str]:
    """
    Get a list of output column names from a QueryInput object
    """
    return _query_input_to_arrow_table(query_input).column_names


def _offline_query_inputs_should_be_uploaded(
    inputs: Union[QueryInput, Tuple[QueryInput, ...], List[QueryInput]],
    row_limit: int = 100,
) -> bool:
    try:
        import polars as pl
    except ImportError:
        pl = None
    if isinstance(inputs, (list, tuple)):
        if len(inputs) > row_limit:
            return True
        inputs_as_list: List[QueryInput] = list(inputs)
    else:
        inputs_as_list: List[QueryInput] = [inputs]

    for single_input in inputs_as_list:
        if isinstance(single_input, collections.abc.Mapping):
            num_rows = max(len(v) if hasattr(v, "__len__") else 1 for v in single_input.values())
        elif isinstance(single_input, DataFrame):
            num_rows = single_input.shape[0]
        elif pl is not None and isinstance(single_input, pl.DataFrame):
            num_rows = single_input.height
        elif is_pandas_dataframe(single_input):
            num_rows = single_input.shape[0]
        else:
            num_rows = single_input.shape[0]

        if num_rows > row_limit:
            return True

    return False


def _offline_query_inputs_to_parquet(
    offline_query_inputs: Sequence[tuple[QueryInput, QueryInputTime]],
) -> List[pa.Table]:
    """
    Convert a list of OfflineQueryInput objects to a list of pyarrow Tables in the format
    OfflineQueryGivensVersion.SINGLE_TS_COL_NAME_WITH_URI_PREFIX
    """
    offset = 0
    tables: List[pa.Table] = []
    for single_input, single_input_times in offline_query_inputs:
        input_table = _query_input_to_arrow_table(single_input)
        fields: List[pa.Field] = []
        for i, column_fqn in enumerate(input_table.column_names):
            existing_field = input_table.schema.field(i)
            try:
                f = Feature.from_root_fqn(column_fqn)
            except FeatureNotFoundException:
                field = existing_field
            else:
                if (
                    f.is_has_many
                    and (pa.types.is_large_list(existing_field.type) or pa.types.is_list(existing_field.type))
                    and pa.types.is_struct(existing_field.type.value_type)
                ):
                    # Has-many inputs may deliberately provide a subset of the child
                    # columns. Keep the provided schema: casting to the feature's full
                    # dtype would null-fill unprovided columns, making them
                    # indistinguishable from explicitly-given nulls.
                    field = existing_field
                else:
                    field = pa.field(column_fqn, f.converter.pyarrow_dtype)
            try:
                input_table.column(i).cast(field.type)
            except Exception as e:
                raise ValueError(
                    f"Could not cast column '{column_fqn}' of original type '{input_table.schema.field(i).type}' to feature type '{field.type}': {e}"
                )
            fields.append(field)
        schema = pa.schema(fields)
        input_table = input_table.cast(schema)

        if single_input_times is None:
            single_input_times = datetime.now(timezone.utc)
        if isinstance(single_input_times, datetime):
            single_input_times = [single_input_times for _ in range(len(input_table))]
        local_tz = datetime.now(timezone.utc).astimezone().tzinfo

        single_input_times = [x.replace(tzinfo=local_tz) if x.tzinfo is None else x for x in single_input_times]
        single_input_times = [x.astimezone(timezone.utc) for x in single_input_times]

        if TS_COL_NAME not in input_table.column_names:
            if len(single_input_times) != len(input_table):
                raise ChalkBaseException(
                    errors=[
                        ChalkError.create(
                            code=ErrorCode.VALIDATION_FAILED,
                            message=(
                                f"This query specified {len(input_table)} output row{s(len(input_table))}, "
                                + f"but the `input_times` argument contains {len(single_input_times)} value{s(len(single_input_times))}."
                            ),
                        )
                    ],
                )
            input_table = input_table.append_column(
                TS_COL_NAME, pa.array(single_input_times, pa.timestamp("us", "UTC"))
            )
        input_table = input_table.append_column(
            INDEX_COL_NAME,
            pa.array(range(offset, offset + len(input_table)), type=pa.int64()),
        )

        offset += len(input_table)
        tables.append(input_table if isinstance(input_table, pa.Table) else pa.Table.from_batches([input_table]))
    return tables


def _to_offline_query_input(
    input: QueryInput,
    input_times: QueryInputTime,
) -> OfflineQueryInput:
    input_table = _query_input_to_arrow_table(input)
    columns = input_table.column_names
    matrix: List[List[Any]] = [input_table.column(i).to_pylist() for i in range(input_table.num_columns)]

    columns_fqn = [str(c) for c in (*columns, CHALK_TS_FEATURE)]
    if input_times is None:
        input_times = datetime.now(timezone.utc)
    if isinstance(input_times, datetime):
        input_times = [input_times for _ in range(input_table.num_rows)]
    local_tz = datetime.now(timezone.utc).astimezone().tzinfo

    matrix.append(
        [(x.replace(tzinfo=local_tz) if x.tzinfo is None else x).astimezone(timezone.utc) for x in input_times]
    )

    for col_index, column in enumerate(matrix):
        for row_index, value in enumerate(column):
            try:
                f = Feature.from_root_fqn(columns_fqn[col_index])
            except FeatureNotFoundException:
                # The feature is not in the graph, so passing the value as-is and hoping it's possible
                # to json-serialize it
                encoded_feature = value
            else:
                encoded_feature = f.converter.from_rich_to_json(
                    value,
                    missing_value_strategy="error",
                )

            matrix[col_index][row_index] = encoded_feature

    return OfflineQueryInput(
        columns=columns_fqn,
        values=matrix,
    )


def _upload_table_parquet(
    table: pa.Table,
    url: str,
) -> None:
    try:
        import pyarrow.parquet as pq
    except ImportError:
        raise missing_dependency_exception("chalkpy[runtime]")
    written_bytes = BytesIO()
    pq.write_table(table, written_bytes)
    written_bytes.seek(0)
    if url.startswith("file://"):
        # for locally uploaded input parquet files to work
        full_path = pathlib.Path(url[len("file://") :])
        full_path.parent.mkdir(parents=True, exist_ok=True)
        with open(full_path, "wb") as f:
            f.write(written_bytes.getvalue())
            return
    headers = {}
    if ".blob.core.windows.net" in url:
        headers["x-ms-blob-type"] = "BlockBlob"

    def _do_put() -> None:
        # Rewind before every attempt (including retries) -- a prior failed attempt
        # may have advanced the buffer's read position.
        written_bytes.seek(0)
        resp = requests.put(url, data=written_bytes, headers=headers, timeout=120)
        resp.raise_for_status()

    # Application-level retry:
    # Match on exception *type*, not message text: requests.exceptions.ConnectionError
    # (and friends) don't reliably embed their own class name in str(exc) -- e.g.
    # str(requests.exceptions.ConnectionError("Connection reset by peer")) is just
    # "Connection reset by peer", with no "ConnectionError" substring to match on.
    # SSLError and ProxyError subclass ConnectionError; ConnectTimeout/ReadTimeout
    # subclass Timeout.
    _RETRYABLE_UPLOAD_EXCEPTIONS = (
        requests.exceptions.ConnectionError,
        requests.exceptions.Timeout,
        requests.exceptions.ChunkedEncodingError,
    )
    retry_call(
        _do_put,
        attempts=4,
        retry_if=lambda exc: isinstance(exc, _RETRYABLE_UPLOAD_EXCEPTIONS),
        wait=wait_exponential_jitter(initial=1, max_seconds=15),
    )


def _convert_datetime_param(
    param_name: Literal["lower_bound", "upper_bound", "lower_bound_inserted_at", "upper_bound_inserted_at"],
    param: datetime | str | None,
) -> datetime | None:
    """Takes an API parameter representing an optional datetime value and converts it into a datetime object."""
    if param is None:
        return None

    if isinstance(param, str):
        # Note: If the ISO 8601 string doesn't contain a timezone, we assume the timezone is UTC.
        # This is different behavior from the original datetime param, which tries to infer the caller's local timezone.
        # Going forward, we want to always assume UTC when no timezone is provided.
        # However, to maintain backwards compatibility, datetime-type params will continue to infer local timezone.
        try:
            param = datetime.fromisoformat(param)
        except ValueError:
            raise ValueError(
                f'Passed {param_name}="{param}", but {param_name} expects a datetime string in ISO 8601 format.'
            )

        if param.tzinfo is None:
            # Don't convert the datetime object with "astimezone", just slap on UTC timezone without changing the numbers
            return param.replace(tzinfo=timezone.utc)
        return param
    elif param.tzinfo is None:
        # Infer local timezone when the parameter is passed as a datetime object with no timezone
        return param.astimezone()

    return param


def _convert_datetime_or_timedelta_param(
    param_name: Literal["lower_bound", "upper_bound", "lower_bound_inserted_at", "upper_bound_inserted_at"],
    param: datetime | timedelta | str | None,
):
    if isinstance(param, timedelta):
        return param
    try:
        return _convert_datetime_param(param_name, param)
    except ValueError:
        try:
            return parse_chalk_duration(cast(str, param))
        except ValueError:
            raise ValueError(
                f'Passed {param_name}="{param}", but {param_name} should be a datetime string or duration.'
            )


def encode_unload_resolvers(
    unload_resolvers: UnloadResolvers,
) -> list[dict[str, Any]] | None:
    """Encode unload_resolvers into the wire format (list of spec dicts).

    Accepts either:
    - The literal "*" (or the single-element sequence ["*"]) to unload all eligible resolvers.
    - A list of resolver FQNs or Resolver objects (no partitioning).
    - A dict mapping resolver -> tuple of partition-by expressions.
    """
    if unload_resolvers is None:
        return None

    def to_fqn(resolver: str | Resolver) -> str:
        match resolver:
            case "*":  # Technically redundant with the case below it, but safer to do this.
                return "*"
            case str():
                return resolver
            case Resolver():
                return resolver.fqn

    # "*" → [{"fqn": "*"}] (sentinel value which tells server to auto-detect unload resolvers)
    if unload_resolvers == "*":  # unload_resolvers="all"
        return [{"fqn": "*"}]

    if isinstance(unload_resolvers, Mapping):
        result = list[dict[str, Any]]()  # unload_resolvers={"fqn1": (partition1,), "*": ()}
        for resolver, partition_exprs in unload_resolvers.items():
            fqn = to_fqn(resolver)
            partition_by = [encode_partition_expr(expr) for expr in partition_exprs]
            if fqn == "*" and partition_by:
                raise ValueError(f"Autounload selector '{fqn}' does not accept partition expressions.")
            result.append({"fqn": fqn, "partition_by": partition_by})
        return result
    else:
        items = list(unload_resolvers)  # unload_resolvers=["fqn1", "*"]
        # "*" in sequence -> sentinel to select everything else
        return [{"fqn": to_fqn(r)} for r in items]


def _validate_context_dict(data: Any) -> ContextJsonDict | None:
    if data is None:
        return None
    if isinstance(data, str):
        data = json.loads(data)
    if not isinstance(data, collections.abc.Mapping):
        raise TypeError(f"Query context must be a mapping, got {type(data)}")
    for key, value in data.items():
        if not isinstance(key, str):
            raise TypeError(f"Context keys must be strings, got {type(key)}")
        if not isinstance(value, (str, int, float, bool, type(None))):
            raise TypeError(
                f"Invalid type for value at key '{key}': {type(value)}. Must be str, int, float, bool, or None."
            )
    return dict(data)


_DEFAULT_SOCKET_OPTIONS: list[tuple[int, int, int]] = [
    (socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1),
]
if hasattr(socket, "TCP_KEEPIDLE"):  # Linux
    _DEFAULT_SOCKET_OPTIONS.append(
        (socket.IPPROTO_TCP, socket.TCP_KEEPIDLE, 15)  # pyright: ignore[reportAttributeAccessIssue]
    )
elif hasattr(socket, "TCP_KEEPALIVE"):  # macOS
    _DEFAULT_SOCKET_OPTIONS.append(
        (socket.IPPROTO_TCP, socket.TCP_KEEPALIVE, 15)  # pyright: ignore[reportAttributeAccessIssue]
    )
if hasattr(socket, "TCP_KEEPINTVL"):
    _DEFAULT_SOCKET_OPTIONS.append(
        (socket.IPPROTO_TCP, socket.TCP_KEEPINTVL, 60)  # pyright: ignore[reportAttributeAccessIssue]
    )
if hasattr(socket, "TCP_KEEPCNT"):
    _DEFAULT_SOCKET_OPTIONS.append(
        (socket.IPPROTO_TCP, socket.TCP_KEEPCNT, 5)  # pyright: ignore[reportAttributeAccessIssue]
    )


class _ChalkHTTPAdapter(HTTPAdapter):
    """
    Allows for customization such as specifying an SSLContext for all requests.
    """

    def __init__(
        self,
        pool_connections: int = DEFAULT_POOLSIZE,
        pool_maxsize: int = DEFAULT_POOLSIZE,
        max_retries: int | Retry = DEFAULT_RETRIES,
        pool_block: bool = DEFAULT_POOLBLOCK,
        ssl_context: ssl.SSLContext | None = None,
    ):
        self.ssl_context = ssl_context
        super().__init__(
            pool_connections=pool_connections,
            pool_maxsize=pool_maxsize,
            max_retries=max_retries,
            pool_block=pool_block,
        )

    def init_poolmanager(
        self,
        connections: int,
        maxsize: int,
        block: bool = DEFAULT_POOLBLOCK,
        **pool_kwargs: Any,
    ):
        if self.ssl_context is not None:
            pool_kwargs["ssl_context"] = self.ssl_context
        pool_kwargs.setdefault("socket_options", _DEFAULT_SOCKET_OPTIONS)
        return super().init_poolmanager(connections, maxsize, block, **pool_kwargs)


window_function_regex = re.compile(r"^(.*)__(\d+)__$")
HTML_REPR_MAX_CELL_WIDTH = 50


def render_fqn(name: str) -> str:
    if name.endswith("__all__"):
        return f"{name[:-7]}[all]"

    window_match = window_function_regex.match(name)

    if window_match:
        base_name, seconds_str = window_match.groups()
        seconds = int(seconds_str)

        days, seconds = divmod(seconds, 86400)
        hours, seconds = divmod(seconds, 3600)
        minutes, seconds = divmod(seconds, 60)

        time_parts: List[str] = []
        if days > 0:
            time_parts.append(f"{days}d")
        if hours > 0:
            time_parts.append(f"{hours}h")
        if minutes > 0:
            time_parts.append(f"{minutes}m")
        if seconds > 0:
            time_parts.append(f"{seconds}s")

        time_str = "".join(time_parts)
        name = f"{base_name}[{time_str}]"

    return name


@contextlib.contextmanager
def _console_status_or_static_line(console: Any, message: str):
    """`rich`'s Jupyter spinner animates via ipywidgets and `clear_output`;
    frontends without those (Chalk's hosted notebook) accumulate one output
    line per spinner frame, so print a single static line there instead."""
    if notebook.is_notebook() and not notebook.notebook_supports_ipywidgets():
        # Use stdout directly. Rich detects Jupyter and emits an HTML ``pre``
        # even for a static line, which makes notebook CSS treat it like a code
        # block and also syntax-highlights values such as numbers and ``None``.
        print(message)
        yield
    else:
        with console.status(message, spinner="dots"):
            yield


def _repr_html_table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    def format_cell(value: Any) -> str:
        text = str(value)
        if len(text) >= HTML_REPR_MAX_CELL_WIDTH:
            text = text[: HTML_REPR_MAX_CELL_WIDTH - 4] + "..."
        return html.escape(text, quote=False)

    header_cells = "\n".join(f"      <th>{format_cell(header)}</th>" for header in headers)
    body_rows = []
    for row_index, row in enumerate(rows):
        cells = "\n".join(f"      <td>{format_cell(value)}</td>" for value in row)
        body_rows.append(
            "\n".join(
                [
                    "    <tr>",
                    f"      <th>{row_index}</th>",
                    cells,
                    "    </tr>",
                ]
            )
        )
    body_html = "\n".join(body_rows)
    return f"""<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {{
        vertical-align: middle;
    }}

    .dataframe tbody tr th {{
        vertical-align: top;
    }}

    .dataframe thead th {{
        text-align: right;
    }}
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
{header_cells}
    </tr>
  </thead>
  <tbody>
{body_html}
  </tbody>
</table>
</div>"""


def _repr_text_table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    if not rows:
        return f"Empty DataFrame\nColumns: [{', '.join(headers)}]\nIndex: []"

    text_rows = [[str(value).replace("\n", "\\n") for value in row] for row in rows]
    column_widths = [
        max(len(header), *(len(row[col_index]) for row in text_rows)) for col_index, header in enumerate(headers)
    ]
    index_width = max(len(str(len(text_rows) - 1)), 1)

    lines = [
        f"{'':>{index_width}}  "
        + "  ".join(header.rjust(column_widths[col_index]) for col_index, header in enumerate(headers))
    ]
    for row_index, row in enumerate(text_rows):
        lines.append(
            f"{row_index:>{index_width}}  "
            + "  ".join(value.ljust(column_widths[col_index]) for col_index, value in enumerate(row))
        )
    return "\n".join(lines)


class OnlineQueryResponseImpl(OnlineQueryResult):
    data: List[FeatureResult]
    warnings: List[str]
    meta: Optional[QueryMeta]

    def __init__(
        self,
        data: List[FeatureResult],
        errors: List[ChalkError],
        warnings: List[str],
        meta: Optional[QueryMeta] = None,
        translate_fqns: bool = False,
    ):
        super().__init__()
        self.data = data
        self.errors = errors
        self.warnings = warnings
        self.meta = meta

        for d in self.data:
            if d.value is not None:
                try:
                    f = Feature.from_root_fqn(d.field)
                except FeatureNotFoundException:
                    self.warnings.append(
                        f"Return data {d.field}:{d.value} cannot be decoded. Attempting to JSON decode"
                    )
                else:
                    if f.is_has_many:
                        if isinstance(d.value, dict):
                            # Has-manys are returned by the HTTP server in a columnar format, i.e.:
                            # {"columns": ["book.id", "book.title"], "values": [[1, 2], ["Dune", "Children of Dune"]]}
                            # FeatureConverter expects a list of structs, i.e.:
                            # [{"book.id": 1, "book.title": "Dune"}, {"book.id": 2, "book.title": "Children of Dune"}]
                            cols = d.value["columns"]
                            vals = d.value["values"]
                            vals_flattened = list(zip(*vals))
                            d.value = f.converter.from_json_to_rich(
                                [{k: v for k, v in zip(cols, row)} for row in vals_flattened]
                            )
                        elif isinstance(d.value, list):
                            d.value = f.converter.from_json_to_rich(d.value)
                        else:
                            raise ValueError(f"Unexpected value format for has-many feature {f}: {d.value}")

                    elif f.is_has_many_subfeature:
                        # TODO we might need mulitple levels of nesting for has-many-has-many's
                        assert isinstance(d.value, collections.abc.Iterable)
                        d.value = [f.converter.from_json_to_rich(v) for v in d.value]
                    else:
                        d.value = f.converter.from_json_to_rich(d.value)

        if translate_fqns:
            for d in self.data:
                d.field = translate_windowed_fqn(d.field)
        self._values = {d.field: d for d in self.data}

    def _df_repr(self) -> List[Dict[str, Any]]:
        return [{"Feature": x.field, "Value": repr_utils.get_repr_value(x.value)} for x in self.data]

    def _repr_rows(self) -> List[Tuple[str, object]]:
        values = self.to_dict(prefix=False)
        return [(render_fqn(feature), repr_utils.get_repr_value(value)) for feature, value in values.items()]

    def _repr_html_(self):
        df_html = _repr_html_table(
            ["Feature", "Value"],
            self._repr_rows(),
        )

        errors_html = ""
        if self.errors:
            errors_html = (
                "<br />"
                + "<h4>Errors</h4>"
                + "<ul>"
                + "\n".join(
                    [f"<li>{html.escape(str(e.code.value))}: {html.escape(str(e.message))}</li>" for e in self.errors]
                )
                + "</ul>"
            )
        return f"{df_html}{errors_html}"

    def __repr__(self) -> str:
        lines: List[str] = []
        for e in self.errors or []:
            nice_code = str(e.code.value).replace("_", " ").capitalize()
            # {str(e.category.value).capitalize()}
            lines.append(
                f"### {nice_code}{e.feature and f' ({e.feature})' or ''}{e.resolver and f' ({e.resolver})' or ''}"
            )
            lines.append(e.message)
            lines.append("")

            metadata = {
                "Exception Kind": e.exception and e.exception.kind,
                "Exception Message": e.exception and e.exception.message,
                "Stacktrace": e.exception and e.exception.stacktrace,
            }
            metadata = {k: v for k, v in metadata.items() if v is not None}
            for k, v in metadata.items():
                lines.append(f"*{k}*")
                lines.append("")
                lines.append(v)
        errs = "\n".join(lines)
        return _repr_text_table(["Feature", "Value"], self._repr_rows()) + "\n" + errs

    def __str__(self):
        lines: List[str] = []
        for e in self.errors or []:
            nice_code = str(e.code.value).replace("_", " ").capitalize()
            # {str(e.category.value).capitalize()}
            lines.append(
                f"### {nice_code}{e.feature and f' ({e.feature})' or ''}{e.resolver and f' ({e.resolver})' or ''}"
            )
            lines.append(e.message)
            lines.append("")

            metadata = {
                "Exception Kind": e.exception and e.exception.kind,
                "Exception Message": e.exception and e.exception.message,
                "Stacktrace": e.exception and e.exception.stacktrace,
            }
            metadata = {k: v for k, v in metadata.items() if v is not None}
            for k, v in metadata.items():
                lines.append(f"*{k}*")
                lines.append("")
                lines.append(v)
        errs = "\n".join(lines)
        return _repr_text_table(["Feature", "Value"], self._repr_rows()) + "\n" + errs

    def _repr_markdown_(self):
        lines: List[str] = []
        if self.errors is not None and len(self.errors) > 0:
            lines.append(f"## {len(self.errors)} Errors")
            lines.append("")
            for e in self.errors:
                nice_code = str(e.code.value).replace("_", " ").capitalize()
                # {str(e.category.value).capitalize()}
                lines.append(
                    f"### {nice_code}{e.feature and f' ({e.feature})' or ''}{e.resolver and f' ({e.resolver})' or ''}"
                )
                lines.append(e.message)
                lines.append("")

                metadata = {
                    "Exception Kind": e.exception and e.exception.kind,
                    "Exception Message": e.exception and e.exception.message,
                    "Stacktrace": e.exception and e.exception.stacktrace,
                }
                metadata = {k: v for k, v in metadata.items() if v is not None}
                for k, v in metadata.items():
                    lines.append(f"*{k}*")
                    lines.append("")
                    lines.append(v)
        main = "\n"
        if len(self.data) > 0:
            import polars as pl

            lines.append("")
            try:
                content = str(pl.DataFrame(self._df_repr()))
                split = content.split("\n")
                main = "\n".join(itertools.chain(split[1:3], split[5:]))
            except:
                main = _repr_text_table(["Feature", "Value"], self._repr_rows())
        lines.append("## Features")
        lines.append("```")
        lines.append(main)
        lines.append("```")
        return "\n".join(lines)

    def get_feature(self, feature: Any) -> Optional[FeatureResult]:
        # Typing `feature` as Any, as the Features will be typed as the underlying datatypes, not as Feature
        return self._values.get(str(feature))

    def get_feature_value(self, feature: Any) -> Optional[Any]:
        # Typing `feature` as Any, as the Features will be typed as the underlying datatypes, not as Feature
        v = self.get_feature(feature)
        return v and v.value

    def to_dict(self, prefix: bool = True) -> Dict[str, Any]:
        if prefix:
            return {f.field: f.value for f in self.data}
        return {f.field.split(".", maxsplit=2)[-1]: f.value for f in self.data}


def _get_overlay_graph_b64() -> str | None:
    overlay_graph = live_updates.build_overlay_graph()
    overlay_graph_b64: str | None = None
    if overlay_graph is not None:
        overlay_graph_b64 = encode_proto_to_b64(overlay_graph, deterministic=True)
    return overlay_graph_b64


def _auth_failure_detail(response: requests.Response) -> str:
    """`HTTP <status>: <server message>` for an auth failure, without response headers."""
    message = None
    try:
        body = response.json()
        if isinstance(body, Mapping):
            message = body.get("detail") or body.get("message")
    except Exception:
        pass
    return f"HTTP {response.status_code}: {message}" if message else f"HTTP {response.status_code}"


class ChalkAPIClientImpl(ChalkClient):
    __name__ = "ChalkClient"
    __qualname__ = "chalk.client.ChalkClient"

    latest_client: Optional[ChalkAPIClientImpl] = None

    def __repr__(self):
        branch_text = ""
        if self._branch is not None:
            branch_text = f", branch='{self._branch}'"
        return f"chalk.client.ChalkClient<{branch_text}>"

    def __new__(cls, *args: Any, **kwargs: Any) -> ChalkAPIClientImpl:
        return object.__new__(ChalkAPIClientImpl)

    def __init__(  # pyright: ignore[reportMissingSuperCall]
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        environment: Optional[EnvironmentId] = None,
        api_server: Optional[str] = None,
        query_server: Optional[str] = None,
        branch: Optional[BranchId] | Literal[True] = None,
        deployment_tag: Optional[str] = None,
        preview_deployment_id: Optional[DeploymentId] = None,
        _skip_cache: bool = False,
        session: Optional[requests.Session] = None,
        additional_headers: Optional[Mapping[str, str]] = None,
        default_job_timeout: float | timedelta | None = None,
        default_request_timeout: float | timedelta | None = None,
        default_connect_timeout: float | timedelta | None = None,
        local: bool = False,
        ssl_context: ssl.SSLContext | None = None,
        pool_maxsize: Optional[int] = None,
    ):
        if CHALK_IMPORT_FLAG.get() is True:
            raise RuntimeError(
                "Attempting to instantiate a Chalk client while importing source modules is forbidden. "
                + "Please exclude this file from import using your `.chalkignore` file "
                + "(see https://docs.chalk.ai/cli/apply), or wrap this query in a function that is not called upon import."
            )

        self.default_status_report_timeout = timedelta(minutes=10)

        if default_job_timeout is not None and isinstance(default_job_timeout, timedelta):
            default_job_timeout = default_job_timeout.total_seconds()
        self.default_job_timeout = default_job_timeout

        if default_request_timeout is not None and isinstance(default_request_timeout, timedelta):
            default_request_timeout = default_request_timeout.total_seconds()
        self.default_request_timeout = default_request_timeout

        if default_connect_timeout is not None and isinstance(default_connect_timeout, timedelta):
            default_connect_timeout = default_connect_timeout.total_seconds()
        self.default_connect_timeout = default_connect_timeout

        if session is None:
            session = requests.Session()
            retries = Retry(connect=3, read=3)
            adapter_kwargs: dict[str, Any] = {}
            if pool_maxsize:
                adapter_kwargs["pool_maxsize"] = pool_maxsize
            session.mount(
                "https://",
                _ChalkHTTPAdapter(max_retries=retries, ssl_context=ssl_context, **adapter_kwargs),
            )
            session.mount("http://", _ChalkHTTPAdapter(max_retries=retries, **adapter_kwargs))

        self.session = session

        if local and branch is None:
            branch = "chalk_local_" + "".join(random.choice(string.ascii_uppercase + string.digits) for _ in range(10))

        if branch is not None and deployment_tag is not None:
            raise ValueError("Cannot specify both `branch` and `deployment_tag`.")

        if branch is True:
            # pick up the local git branch
            try:
                result = subprocess.run(
                    ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                    stdout=subprocess.PIPE,
                    text=True,
                    check=True,
                )
                branch = result.stdout.strip().replace("/", "-")
            except subprocess.CalledProcessError as e:
                raise ValueError(
                    "Could not find the current git branch from the working directory. "
                    + "Try running this script from your git repository. "
                    + e.stderr
                )

        self._preview_deployment_id: str | None = preview_deployment_id
        self._client_id: str | None = client_id
        self._deployment_tag: str | None = deployment_tag
        self._client_secret: str | None = client_secret
        self._query_server: str | None = query_server
        self._branch: str | None = branch
        self._skip_token_cache: bool = _skip_cache
        self._api_server: str | None = api_server
        self._env_id_to_engine_url_map: Mapping[str, str] | None = None
        self._env_id_to_env_name_map: Mapping[str, str] | None = None
        self._env_name_to_env_id_map: Mapping[str, str] | None = None
        self._token_primary_environment: str | None = None
        """The environment the last credential exchange said the token belongs to."""
        self._access_token: str | None = None
        self._grpc_clients: dict[EnvironmentId | None, ChalkGRPCClient] = {}

        self._default_headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": f"chalkpy-{chalkpy_version}",
            CHALK_FEATURES_VERSIONED_HEADER: "true",
        }
        if additional_headers:
            self._default_headers.update(additional_headers)
        # Captured before any exchange: the client later writes its own minted token
        # into `_default_headers`, which must not read as caller-managed auth.
        self._caller_supplied_authorization = any(k.lower() == "authorization" for k in (additional_headers or {}))

        self._primary_environment: EnvironmentId | None = environment
        # Whether the caller chose the environment in code, so an auth error can say
        # `Remove environment="..."`. Otherwise it came from env vars or `chalk login`.
        self._environment_from_argument = environment is not None

        # Rotating auth is resolved here rather than lazily in
        # `_exchange_credentials`, which only consults `load_token` when one of the
        # client id, secret, or api server is missing
        self._web_identity_token_file: str | None = web_identity_token_file_from_env()
        if self._web_identity_token_file is not None:
            web_identity_config = load_token(
                client_id=None,
                client_secret=None,
                active_environment=self._primary_environment,
                api_server=self._api_server,
                skip_cache=self._skip_token_cache,
            )
            assert web_identity_config is not None, "load_token always returns a config on the web identity path"
            self._client_id = None
            self._client_secret = None
            self._api_server = web_identity_config.apiServer
            self._primary_environment = web_identity_config.activeEnvironment

        self.__class__.latest_client = self
        if notebook.is_notebook():
            if local:
                raise ValueError("Cannot use local mode in a notebook")

            # Register Cell Magics
            self._register_cell_magics()

            if branch is None:
                self.whoami()

            else:
                self._load_branches(timeout=...)

        if local:
            if branch is None:
                raise ValueError("Cannot use local mode without a branch")

            chalklocal = os.path.expanduser("~/.chalk/bin/chalk")
            if not os.path.exists(chalklocal):
                raise FileNotFoundError("Chalk CLI not found in ~/.chalk/bin/chalk, so cannot local apply")

            result = subprocess.run(
                [chalklocal, "apply", "--branch", branch],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0:
                raise RuntimeError(
                    f"Failed to apply branch '{branch}' using local source. Underlying error:\n {result.stderr}\n{result.stdout}"
                )

    @property
    def _grpc_client(self) -> ChalkGRPCClient:
        return self._get_grpc_client()

    def _get_grpc_client(self, environment: EnvironmentId | None = None) -> ChalkGRPCClient:
        resolved_environment = environment or self._primary_environment
        grpc_client = self._grpc_clients.get(resolved_environment)
        if grpc_client is None:
            from chalk.client.client_grpc import ChalkGRPCClient

            grpc_client = ChalkGRPCClient(
                client_id=self._client_id,
                client_secret=self._client_secret,
                environment=resolved_environment,
                api_server=self._api_server,
            )
            self._grpc_clients[resolved_environment] = grpc_client
        return grpc_client

    @property
    def api(self):  # pyright: ignore[reportMissingSuperCall]
        """Access Chalk management APIs (e.g. data sources).

        Returns an ``APINamespace`` providing ``client.api.datasources`` and other
        management interfaces.  The underlying gRPC client is created lazily on
        first access and reuses the same credentials as this client.
        """
        if not hasattr(self, "_api_namespace"):
            from chalk.client.api import APINamespace

            self._api_namespace = APINamespace(self._grpc_client._stub_refresher)  # pyright: ignore[reportPrivateUsage]
        return self._api_namespace

    def _exchange_credentials(self):
        if self._web_identity_token_file is not None:
            raise RuntimeError(
                "Credentials are not exchanged when "
                + f"{WEB_IDENTITY_TOKEN_FILE_ENV_VAR} is set; the token file supplies the bearer token directly"
            )
        _logger.debug("Performing a credentials exchange")
        if self._client_id is None or self._client_secret is None or self._api_server is None:
            token = load_token(
                client_id=self._client_id,
                client_secret=self._client_secret,
                active_environment=self._primary_environment,
                api_server=self._api_server,
                skip_cache=self._skip_token_cache,
            )
            if token is None:
                raise ChalkAuthException()
            self._client_id = token.clientId
            self._client_secret = token.clientSecret
            assert token.apiServer is not None, "load_token always provides a valid apiServer"
            self._api_server = token.apiServer
            self._primary_environment = token.activeEnvironment

        resp = self.session.request(
            method="post",
            url=urljoin(self._api_server, "v1/oauth/token"),
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            json=ExchangeCredentialsRequest(
                client_id=self._client_id,
                client_secret=self._client_secret,
                grant_type="client_credentials",
            ).dict(),
            timeout=self.default_request_timeout,
        )
        if resp.status_code in (401, 403):
            # The exchange checks the client ID and secret together, and its response doesn't
            # say which one failed. Raised as HTTPError, as before this message existed, so
            # callers that catch HTTPError and read its response still do.
            raise HTTPError(
                f"Chalk rejected client ID {self._client_id} with its client secret: one of them is wrong, "
                + "or the secret has expired. Nothing was run. Check both, or run `chalk login` again. "
                + f"({_auth_failure_detail(resp)})",
                response=resp,
            )
        resp.raise_for_status()
        response_json = resp.json()
        try:
            creds = ExchangeCredentialsResponse(**response_json)
        except ValidationError:
            raise HTTPError(response=resp)

        self._save_credentials_response(creds)

        # FIXME: We should NOT be using the X-Chalk-Client-Id for anything, as it is NOT authenticated
        self._default_headers[CHALK_CLIENT_ID_HEADER] = self._client_id

    def _save_credentials_response(self, creds: ExchangeCredentialsResponse):
        self._access_token = creds.access_token
        self._default_headers["Authorization"] = f"Bearer {creds.access_token}"
        self._token_primary_environment = creds.primary_environment
        if self._primary_environment is None:
            self._primary_environment = creds.primary_environment
        self._env_id_to_engine_url_map = creds.engines
        self._env_id_to_env_name_map = creds.environment_id_to_name
        if self._env_id_to_env_name_map is not None:
            self._env_name_to_env_id_map = {v: k for k, v in self._env_id_to_env_name_map.items()}

    def _get_headers(
        self,
        environment_override: Optional[str],
        preview_deployment_id: str | None | ellipsis,
        branch: str | None | ellipsis,
        metadata_request: bool,
    ) -> MutableMapping[str, str]:
        x_chalk_env_id = environment_override or self._primary_environment
        headers: MutableMapping[str, str] = requests.structures.CaseInsensitiveDict()
        headers.update(self._default_headers)  # shallow copy
        if x_chalk_env_id is not None:
            headers[CHALK_ENV_ID_HEADER] = x_chalk_env_id
        if self._deployment_tag is not None:
            headers[CHALK_DEPLOYMENT_TAG_HEADER] = self._deployment_tag
        if preview_deployment_id is ...:
            if self._preview_deployment_id is not None:
                headers[CHALK_PREVIEW_DEPLOYMENT_HEADER] = self._preview_deployment_id
        elif preview_deployment_id is not None:
            headers[CHALK_PREVIEW_DEPLOYMENT_HEADER] = preview_deployment_id

        branch = self._resolve_branch(branch)
        if branch is not None:
            headers[CHALK_BRANCH_ID_HEADER] = branch

        if not metadata_request and CHALK_DEPLOYMENT_TYPE_HEADER not in headers and branch is None:
            headers[CHALK_DEPLOYMENT_TYPE_HEADER] = "engine"

        if self._web_identity_token_file is not None:
            headers["Authorization"] = f"Bearer {get_web_identity_token(self._web_identity_token_file).value}"

        return headers

    @staticmethod
    def _raise_if_200_with_errors(response: BaseModel):
        errors = getattr(response, "errors", None)
        if errors and isinstance(errors, list) and all(isinstance(e, ChalkError) for e in errors):
            errors = cast(List[ChalkError], errors)
            raise ChalkBaseException(errors=errors)

    @staticmethod
    def _raise_if_200_with_non_resolver_errors(response: BaseModel):
        errors = getattr(response, "errors", None)
        if errors and isinstance(errors, list) and all(isinstance(e, ChalkError) for e in errors):
            if any(not e.is_resolver_runtime_error() for e in errors):
                errors = cast(List[ChalkError], errors)
                raise ChalkBaseException(errors=errors)
            else:
                # Do nothing: we want to maintain the dataset with the resolver errors, but we should inform the user!
                message = """!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
WARNING: One or more resolvers failed to run. This
is very likely not a problem with Chalk, but rather
your resolvers. You can debug your resolvers through
use of the 'resolver_replay' functionality:
https://docs.chalk.ai/docs/debugging-queries#resolver-replay
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
"""
                if notebook.is_notebook():
                    print(message)
                else:
                    _logger.info(message)

    @staticmethod
    def _raise_if_http_error(response: requests.Response):
        if response.status_code < 400:
            return

        def _standardized_raise():
            try:
                standardized_exception = _ChalkHTTPException.parse_obj(response.json())
            except Exception:
                pass
            else:
                raise ChalkBaseException(
                    errors=standardized_exception.errors,
                    trace_id=standardized_exception.trace,
                    detail=standardized_exception.detail,
                )

        def _fallback_raise():
            trace_id = None
            if hasattr(response, "headers"):
                trace_id = response.headers.get(CHALK_TRACE_ID_KEY)

            detail = response.text
            try:
                response_json = response.json()
                if isinstance(response_json, Mapping):
                    detail = response_json.get("detail", detail)
            except requests.exceptions.JSONDecodeError:
                pass

            status_code = response.status_code
            known_error_code = None
            if status_code == 401:
                known_error_code = ErrorCode.UNAUTHENTICATED
            elif status_code == 403:
                known_error_code = ErrorCode.UNAUTHORIZED

            chalk_error = ChalkError.create(
                code=known_error_code or ErrorCode.INTERNAL_SERVER_ERROR,
                message=f"{status_code} {detail}",
            )
            raise ChalkBaseException(errors=[chalk_error], trace_id=trace_id)

        _standardized_raise()
        _fallback_raise()

    @overload
    def _request(
        self,
        method: str,
        uri: str,
        response: None,
        json: Optional[BaseModel],
        *,
        environment_override: Optional[str],
        preview_deployment_id: Optional[str],
        branch: Optional[Union[BranchId, ellipsis]],
        data: Optional[bytes] = None,
        metadata_request: bool = True,
        extra_headers: Mapping[str, str] | None = None,
        timeout: float | None | ellipsis = ...,
        connect_timeout: float | None | ellipsis = ...,
    ) -> requests.Response: ...

    @overload
    def _request(
        self,
        method: str,
        uri: str,
        response: Type[T],
        json: Optional[BaseModel],
        *,
        environment_override: Optional[str],
        preview_deployment_id: str | None | ellipsis,
        branch: str | None | ellipsis,
        data: Optional[bytes] = None,
        metadata_request: bool = True,
        extra_headers: Mapping[str, str] | None = None,
        timeout: float | None | ellipsis = ...,
        connect_timeout: float | None | ellipsis = ...,
    ) -> T: ...

    def _do_request_inner(
        self,
        method: str,
        uri: str,
        json: Optional[BaseModel],
        *,
        host: str,
        environment_override: str | None,
        preview_deployment_id: str | None | ellipsis,
        extra_headers: Mapping[str, str] | None,
        metadata_request: bool,
        branch: str | None | ellipsis,
        data: Optional[bytes] = None,
        timeout: float | None | ellipsis,
        connect_timeout: float | None | ellipsis,
    ):
        json_body = json and json.dict()
        headers = self._get_headers(
            environment_override=environment_override,
            preview_deployment_id=preview_deployment_id,
            branch=branch,
            metadata_request=metadata_request,
        )
        if extra_headers:
            headers.update(extra_headers)
        if (
            CHALK_BRANCH_ID_HEADER in headers
            and isinstance(json, CreateOfflineQueryJobRequest)
            and json.use_multiple_computers
        ):
            del headers[CHALK_BRANCH_ID_HEADER]

        url = urljoin(host, uri)
        if (
            not env_var_bool("CHALK_SKIP_BRANCH_SERVER_STATUS_CHECK")
            and headers.get(CHALK_BRANCH_ID_HEADER)
            and headers.get(CHALK_ENV_ID_HEADER)
            and self._api_server is not None
        ):
            status_url = urljoin(self._api_server, "/v1/branches/start")
            status_headers: MutableMapping[str, str] = requests.structures.CaseInsensitiveDict(self._default_headers)
            status_headers[CHALK_ENV_ID_HEADER] = headers[CHALK_ENV_ID_HEADER]
            if self._web_identity_token_file is not None:
                status_headers["Authorization"] = headers["Authorization"]
            # Use the same timeout logic for branch server checks
            if timeout is ...:
                branch_timeout = self.default_request_timeout
            else:
                branch_timeout = timeout
            if connect_timeout is ...:
                branch_connect_timeout = self.default_connect_timeout
            else:
                branch_connect_timeout = connect_timeout

            if branch_connect_timeout is not None and branch_timeout is not None:
                branch_timeout_value = (branch_connect_timeout, branch_timeout)
            elif branch_timeout is not None:
                branch_timeout_value = branch_timeout
            elif branch_connect_timeout is not None:
                branch_timeout_value = (branch_connect_timeout, branch_connect_timeout)
            else:
                branch_timeout_value = None

            r = self.session.request(
                method="POST",
                headers=status_headers,
                url=status_url,
                timeout=branch_timeout_value,
            )
            # Only loop if the branch server needs to be started
            try:
                resp_json = r.json()
            except requests.exceptions.JSONDecodeError as e:
                r.raise_for_status()
                raise ValueError(f"Unexpected response when starting branch server: {r.text}") from e
            if resp_json.get("status") == "error":
                print(
                    "The branch server is offline. Starting the server is expected to take 2 minutes but could take longer.\n"
                )
                print("Waiting for the branch server to come online...")

                for attempt in range(90):
                    r = self.session.request(
                        method="POST",
                        headers=status_headers,
                        url=status_url,
                        timeout=branch_timeout_value,
                    )
                    try:
                        resp_json = r.json()
                    except requests.exceptions.ConnectionError:
                        resp_json = {}
                    except requests.exceptions.JSONDecodeError as e:
                        r.raise_for_status()
                        raise ValueError(f"Unexpected response when starting branch server: {r.text}") from e
                    if resp_json.get("status") == "ok":
                        break
                    if attempt in {14, 29, 44, 59, 74}:
                        print("Still waiting for the branch server to come online...")
                    time.sleep(4)

                if resp_json.get("status") != "ok":
                    raise ChalkCustomException("The branch server did not start. Retry your query.")

                print("The branch server is online.\n")

        if timeout is ...:
            timeout = self.default_request_timeout
        if connect_timeout is ...:
            connect_timeout = self.default_connect_timeout

        # If both connect_timeout and timeout are specified, use a tuple
        if connect_timeout is not None and timeout is not None:
            timeout_value = (connect_timeout, timeout)
        elif timeout is not None:
            timeout_value = timeout
        elif connect_timeout is not None:
            # If only connect_timeout is specified, use it for both connect and read
            timeout_value = (connect_timeout, connect_timeout)
        else:
            timeout_value = None

        return self.session.request(
            method=method,
            headers=headers,
            url=url,
            json=json_body,
            data=data,
            timeout=timeout_value,
        )

    def _get_engine_host(self, environment_override: Optional[str]) -> str | None:
        """
        Returns the host to use for data-plane requests to the engine. May fall back to
        the metadata plane api server host if no engine host can be determined.

        Parameters
        ----------
        environment_override
            Optional user-provided environment name or id.

        Returns
        -------
        str | None
            Host for direct engine (data-plane) requests.
        """

        # always respect user-provided query_server override
        if self._query_server is not None:
            return self._query_server

        # if we have no environment information, we likely have not done creds exchange yet.
        # there's no way to determine an engine host here, so just fall back to api server
        env_id_or_name: str | None = environment_override or self._primary_environment
        if env_id_or_name is None:
            return self._api_server

        # get the correct engine url given a valid env id or env name
        if self._env_id_to_engine_url_map is not None:
            if env_id_or_name in self._env_id_to_engine_url_map:
                return self._env_id_to_engine_url_map[env_id_or_name]
            elif self._env_name_to_env_id_map is not None and env_id_or_name in self._env_name_to_env_id_map:
                env_id = self._env_name_to_env_id_map[env_id_or_name]
                return self._env_id_to_engine_url_map.get(env_id, self._api_server)

        # env name or id is invalid, or we failed to auth, so fall back to api server
        return self._api_server

    def _resolve_branch(self, branch: str | None | ellipsis) -> str | None:
        if branch is None:
            return None
        elif branch is ...:
            return self._branch
        else:
            return branch

    def _get_request_host(
        self,
        metadata_request: bool,
        environment_override: Optional[str],
        branch: str | None | ellipsis,
    ) -> str:
        """
        Returns the hostname to use for any requests made by the Chalk Client, whether they are
        metadata-plane-only requests or data-plane requests (to the engine).

        Parameters
        ----------
        metadata_request
            Is this a metadata-plane-only request? If so, we always use the API server.
        environment_override
            Optional user-provided environment name or id.
        branch
            Optional user-provided branch name or id, or ellipsis to indicate "use the branch if we
            have one configured". If a branch name is available, then we must always use the API server,
            which is responsible for resolving the correct branch deployment.

        Returns
        -------
        str
            Host to use for any request made by the Chalk Client.
        """
        branch = self._resolve_branch(branch)
        if branch is not None:
            host = self._api_server
        elif metadata_request:
            host = self._api_server
        else:
            host = self._get_engine_host(environment_override)

        return host or "https://api.chalk.ai"

    def _has_authorization_header(self) -> bool:
        return self._caller_supplied_authorization

    def _environment_label(self, environment: str) -> str:
        """The environment's name when the exchange told us one, else what we were given."""
        if self._env_id_to_env_name_map is not None:
            return self._env_id_to_env_name_map.get(environment, environment)
        return environment

    def _is_same_environment(self, a: str, b: str) -> bool:
        """Whether `a` and `b` name the same environment, by ID or by name."""
        if a == b:
            return True
        names = self._env_id_to_env_name_map or {}
        return names.get(a) == b or names.get(b) == a

    def _token_cannot_access(self, requested: str) -> Tuple[bool, Optional[str]]:
        """Whether the exchanged token evidently can't reach `requested`.

        Returns (mismatch, the token's own environment if known). Only service tokens
        are bound to one environment; a `chalk login` token's primary environment is
        just its default, so it is only checked against the environments it can see.
        """
        token_env = self._token_primary_environment
        is_service_token = self._client_id is not None and self._client_id.startswith("token-")
        if is_service_token and token_env is not None and not self._is_same_environment(requested, token_env):
            return True, token_env
        names = self._env_id_to_env_name_map
        if names and requested not in names and requested not in names.values():
            return True, token_env if is_service_token else None
        return False, None

    def _auth_rejected_exception(
        self, r: requests.Response, *, environment_override: Optional[str]
    ) -> ChalkCustomException:
        """Explain a 401/403 that survived the retry, by the credential that failed.

        Each message says what was rejected, that nothing ran, and what to change.
        The status and server message go in `detail`; response headers are left out.
        """
        detail = _auth_failure_detail(r)
        requested = environment_override or self._primary_environment
        from_argument = environment_override is not None or self._environment_from_argument

        if self._web_identity_token_file is not None:
            path = self._web_identity_token_file
            try:
                token = get_web_identity_token(path)
            except WebIdentityTokenError:
                token = None
            if token is not None and token.expires_at is not None and token.expires_at <= time.time():
                expired_at = datetime.fromtimestamp(token.expires_at, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
                return ChalkCustomException(
                    f"The token in {path} expired at {expired_at}. Nothing was run. "
                    + f"Check that the process writing {WEB_IDENTITY_TOKEN_FILE_ENV_VAR} is still refreshing it.",
                    detail=detail,
                )
            if (
                token is not None
                and token.environment_id is not None
                and requested is not None
                and not self._is_same_environment(requested, token.environment_id)
            ):
                # Without the exchange's name map, `requested` may be the token's own environment
                # given by name, so this states both facts instead of asserting a mismatch.
                token_env = token.environment_id
                use = (
                    f'Change environment="{requested}" to environment="{token_env}"'
                    if from_argument
                    else f"Use environment {token_env}"
                )
                return ChalkCustomException(
                    f"Chalk rejected the token in {path}. It is for environment {token_env}, and this request "
                    + f"asked for {requested}. Nothing was run. {use}, or write a token for {requested} to this file.",
                    detail=detail,
                )
            return ChalkCustomException(
                f"Chalk rejected the token in {path} (named by {WEB_IDENTITY_TOKEN_FILE_ENV_VAR}). Nothing was run. "
                + "Check that the process writing this file writes a current token"
                + (f" for environment {requested}." if requested else "."),
                detail=detail,
            )

        if self._has_authorization_header():
            return ChalkCustomException(
                "Chalk rejected the Authorization header passed in additional_headers. Nothing was run. "
                + "Pass a current bearer token, or remove the header so the client signs in with its client ID and secret.",
                detail=detail,
            )

        if requested is not None:
            mismatch, token_env = self._token_cannot_access(requested)
            if mismatch and token_env is not None:
                fix = (
                    f'Change environment="{requested}" to environment="{token_env}", '
                    + f"or create an access token for {requested}."
                    if from_argument
                    else f"Use environment {self._environment_label(token_env)}, or create an access token for {requested}."
                )
                return ChalkCustomException(
                    f"This access token belongs to environment {self._environment_label(token_env)}, "
                    + f"so it can't run in {requested}. Nothing was run. {fix}",
                    detail=detail,
                )
            if mismatch:
                return ChalkCustomException(
                    f"This token can't access environment {requested}, so nothing was run. "
                    + (f'Check environment="{requested}", or use' if from_argument else "Use")
                    + f" an access token created for {requested}.",
                    detail=detail,
                )

        environment_clause = f" for environment {self._environment_label(requested)}" if requested else ""
        return ChalkCustomException(
            f"Chalk rejected the access token for client ID {self._client_id or '<unknown>'}{environment_clause} "
            + f"(API server {self._api_server or '<unknown>'}). Nothing was run. "
            + "Run `chalk login` again, or check that this client ID has access to that environment.",
            detail=detail,
        )

    def _request(
        self,
        method: str,
        uri: str,
        response: Optional[Type[T]],
        json: Optional[BaseModel],
        *,
        environment_override: Optional[str],
        preview_deployment_id: str | None | ellipsis,
        branch: str | None | ellipsis,
        data: Optional[bytes] = None,
        metadata_request: bool = True,
        extra_headers: Mapping[str, str] | None = None,
        timeout: float | None | ellipsis = ...,
        connect_timeout: float | None | ellipsis = ...,
    ) -> T | requests.Response:
        # If we don't have an access token, we cannot make a request.
        # Always fetch an access token if we do not have one before making a request.
        # If we fetched an access token during this call and we get 401/403 on this request,
        # then do not retry the credential exchange again.
        # Additional Note: if the user has explicitly provided an Authorization header, we should
        # not attempt to exchange credentials, as they are explicitly managing auth themselves.
        allow_credential_exchange: bool
        if self._web_identity_token_file is not None:
            # Rotating auth: `_get_headers` supplies a fresh bearer token on every
            # request, so there is nothing to exchange up front. A 401/403 is still
            # worth one retry, since the producer may have rotated the file after we
            # cached it but before the cache deadline lapsed.
            allow_credential_exchange = True
        elif self._has_authorization_header():
            # The caller is managing auth themselves. Exchanging here would overwrite
            # their header and surface a credentials error in place of the real one.
            allow_credential_exchange = False
        elif self._access_token is None:
            self._exchange_credentials()
            allow_credential_exchange = False
        else:
            allow_credential_exchange = True

        host = self._get_request_host(
            metadata_request=metadata_request,
            environment_override=environment_override,
            branch=branch,
        )

        r = self._do_request_inner(
            method=method,
            host=host,
            uri=uri,
            json=json,
            environment_override=environment_override,
            preview_deployment_id=preview_deployment_id,
            branch=branch,
            data=data,
            metadata_request=metadata_request,
            extra_headers=extra_headers,
            timeout=timeout,
            connect_timeout=connect_timeout,
        )

        if r.status_code in (401, 403) and allow_credential_exchange:
            if self._web_identity_token_file is not None:
                # Drop the cached token so the retry re-reads the file, picking up a
                # rotation that landed after we cached the previous token.
                invalidate_web_identity_token(self._web_identity_token_file)
            else:
                # It is possible that credentials expired, or that we changed permissions since we last
                # got a token. Exchange them and try again
                self._exchange_credentials()
            host = self._get_request_host(
                metadata_request=metadata_request,
                environment_override=environment_override,
                branch=branch,
            )

            r = self._do_request_inner(
                method=method,
                host=host,
                uri=uri,
                json=json,
                environment_override=environment_override,
                preview_deployment_id=preview_deployment_id,
                branch=branch,
                data=data,
                metadata_request=metadata_request,
                extra_headers=extra_headers,
                timeout=timeout,
                connect_timeout=connect_timeout,
            )
        if r.status_code in (401, 403):
            raise self._auth_rejected_exception(r, environment_override=environment_override)
        self._raise_if_http_error(response=r)
        if response is None:
            return r
        try:
            resp_json = r.json()
        except requests.exceptions.JSONDecodeError as e:
            raise ValueError(f"Unexpected response: {r.status_code} {r.text}") from e
        return response(**resp_json)

    def _load_branches(self, timeout: float | None | ellipsis):
        result = self._request(
            method="GET",
            uri="/v1/branches",
            response=_BranchMetadataResponse,
            json=None,
            environment_override=None,
            preview_deployment_id=None,
            branch=self._branch,
            timeout=timeout,
        )
        our_branch = next((b for b in result.branches if b.name == self._branch), None)
        if our_branch is None:
            project_config = load_project_config()
            if project_config:
                project_path = Path(project_config.local_path).parent
            else:
                project_path = "<Your Chalk project directory>"
            branch_names = list(reversed(sorted(result.branches, key=lambda b: str(b.latest_deployment_time))))
            limit = 10
            available_branches = "\n".join(f"  - {b.name}" for b in branch_names[:limit])
            if len(branch_names) > limit:
                available_text = f"The {limit} most recently used branches are:"
            else:
                available_text = "Available branches are:"
            raise ChalkCustomException(
                f"""Your client is set up to use a branch '{self._branch}' that does not exist. {available_text}

{available_branches}

To deploy new features and resolvers in a Jupyter notebook, you must first create a branch from the Chalk CLI.

>>> cd "{project_path}" && chalk apply --branch "{self._branch}"

Then, you can run this cell again and see your new work! For more docs on applying changes to branches, see:

https://docs.chalk.ai/cli/apply
"""
            )

    def whoami(self) -> WhoAmIResponse:
        return self._request(
            method="GET",
            uri="/v1/who-am-i",
            response=WhoAmIResponse,
            json=None,
            environment_override=None,
            preview_deployment_id=None,
            metadata_request=True,
            branch=None,
        )

    # TODO can we go ahead and expose this model to clients? Seems useful
    def _get_branch_info(self) -> _BranchMetadataResponse:
        result = self._request(
            method="GET",
            uri="/v1/branches",
            response=_BranchMetadataResponse,
            json=None,
            environment_override=None,
            preview_deployment_id=None,
            branch=None,
        )
        return result

    def delete_branch(self, name: str) -> None:
        self._grpc_client._delete_branch(name)  # pyright: ignore[reportPrivateUsage]

    def get_branches(self) -> List[str]:
        branches = self._get_branch_info().branches
        return sorted([b.name for b in branches])

    def get_branch(self) -> Optional[str]:
        return self._branch

    def set_branch(self, branch_name: Optional[str]):
        if branch_name is not None:
            branches = self._get_branch_info().branches
            if not any(x.name == branch_name for x in branches):
                raise ValueError(
                    (
                        f"A branch with the name '{branch_name}' does not exist in this environment. Run ChalkClient.create_branch(branch_name) to create a new branch. "
                        f"To see a list of available branches, use ChalkClient.get_branches()."
                    )
                )
        self._branch = branch_name

        message = f"Branch set to '{branch_name}'"
        if not notebook.is_notebook():
            _logger.info(message)
        else:
            print(message)

    def upload_features(
        self,
        input: Mapping[FeatureReference, Any],
        branch: Optional[Union[BranchId, ellipsis]] = ...,
        environment: Optional[EnvironmentId] = None,
        preview_deployment_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        query_name: Optional[str] = None,
        meta: Optional[Mapping[str, str]] = None,
    ) -> List[ChalkError]:
        encoded_inputs, _ = recursive_encode_inputs(input)

        # Convert to a bulk style request
        for k, v in encoded_inputs.items():
            encoded_inputs[k] = [v]

        request = UploadFeaturesRequest(
            input=cast(Mapping[str, List[Any]], encoded_inputs),
            preview_deployment_id=preview_deployment_id,
            correlation_id=correlation_id,
            query_name=query_name,
            meta=meta,
        )

        extra_headers: dict[str, str] = {}
        if query_name is not None:
            extra_headers[CHALK_QUERY_NAME_HEADER] = query_name

        resp = self._request(
            method="POST",
            uri="/v1/upload_features",
            json=request,
            environment_override=environment,
            preview_deployment_id=preview_deployment_id,
            branch=branch,
            response=UploadFeaturesResponse,
            extra_headers=extra_headers,
        )
        return resp.errors

    def multi_upload_features(
        self,
        input: Union[
            List[Mapping[Union[str, Feature, Any], Any]],
            Mapping[Union[str, Feature, Any], List[Any]],
            pd.DataFrame,
            pl.DataFrame,
            DataFrame,
        ],
        branch: Union[BranchId, ellipsis, None] = ...,
        environment: Optional[EnvironmentId] = None,
        preview_deployment_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        meta: Optional[Mapping[str, str]] = None,
    ) -> Optional[List[ChalkError]]:
        table_compression: Literal["lz4", "zstd", "uncompressed"] = "uncompressed"
        try:
            tables = to_multi_upload_inputs(input)
        except ChalkBaseException as e:
            return e.errors
        except Exception as e:
            return [
                ChalkError.create(
                    code=ErrorCode.INVALID_QUERY,
                    message="Client failed to convert inputs to a multi-upload request",
                    exception=ChalkException.create(
                        kind=type(e).__name__,
                        message=str(e),
                        stacktrace=traceback.format_exc(),
                    ),
                )
            ]

        errors: List[ChalkError] = []
        for table in tables:
            features: List[str] = [field.name for field in table.schema]
            request = MultiUploadFeaturesRequest(
                features=features,
                table_compression=table_compression,
                table_bytes=table_to_arrow_ipc(table, compression=table_compression),
            )
            resp = self._request(
                method="POST",
                uri="/v1/upload_features/multi",
                data=request.serialize(),
                json=None,
                response=MultiUploadFeaturesResponse,
                environment_override=environment,
                preview_deployment_id=preview_deployment_id,
                branch=branch,
                metadata_request=True,
            )
            errors.extend(resp.errors)

        return errors

    def _display_feature_search(self, features: dict[str, Any]):
        if not notebook.notebook_supports_ipywidgets():
            return
        from IPython.core.display_functions import display
        from ipywidgets import widgets

        layout = widgets.Layout(width="auto")
        search = widgets.Combobox(
            placeholder="Select A Feature",
            options=list(features.keys()),
            ensure_option=True,
            disabled=False,
            continuous_update=False,
            layout=layout,
        )
        output0 = widgets.Output()
        display(search, output0)

        def on_feature_select(_):
            with output0:
                output0.clear_output()
                table = features[search.value]
                display(table)

        search.observe(on_feature_select, names="value")

    def _register_cell_magics(self):
        try:
            from IPython.core.magic import register_cell_magic
        except ImportError:
            _logger.warning("Failed to register cell magics, IPython not found")
            return

        from chalk.utils.notebook import register_resolver_from_cell_magic

        def sql_resolver(line: str, cell: str | None):
            """Parses the cell as a SQL string resolver and uploads it to the branch"""
            from chalk.sql._internal.sql_file_resolver import SQLStringResult

            register_resolver_from_cell_magic(
                sql_string_result=SQLStringResult(
                    path=re.sub(r"[^A-Za-z_\-0-9]+", "_", line.strip()),
                    sql_string=cell,
                    error=None,
                )
            )

        register_cell_magic(sql_resolver)

        def chalksql(line: str, cell: str | None):
            """Execute a SQL query against the Chalk SQL engine and display results.

            Usage:
                %%chalksql
                SELECT * FROM my_table LIMIT 10
            """
            import io

            import pyarrow.parquet as pq

            client = ChalkAPIClientImpl.latest_client
            if client is None:
                raise RuntimeError("No ChalkClient has been instantiated. Create one first with ChalkClient().")

            sql = cell.strip() if cell else ""
            if not sql:
                raise ValueError("No SQL provided in cell body.")

            response = client._grpc_client.run_sql(sql, branch=client._branch)

            if response.errors:
                error_msgs = [e.message for e in response.errors]
                raise RuntimeError(f"SQL query failed: {'; '.join(error_msgs)}")

            if response.parquet:
                table = pq.read_table(io.BytesIO(response.parquet))
                df = table.to_pandas()
                from IPython.display import display

                display(df)
            else:
                print(f"Query completed (query_id={response.query_id}), but no data was returned.")

        register_cell_magic(chalksql)

    def load_features(
        self,
        branch: BranchIdParam = ...,
    ):
        if not notebook.is_notebook():
            raise ValueError("'ChalkClient().load_features()' must be called in a notebook.")

        if notebook.notebook_features_loaded.get() is True:
            print("Notebook features already loaded. To reload features, first restart the kernel.")
            return

        if branch is ...:
            branch = self._branch

        from rich.console import Console
        from rich.markup import escape
        from rich.style import Style
        from rich.table import Table

        from chalk._reporting.rich.color import SHADOWY_LAVENDER, UNDERLYING_CYAN

        console = Console()

        feature_source = "the main deployment" if branch is None else f"branch {branch!r}"
        with _console_status_or_static_line(console, f"Loading features from {feature_source}"):
            result = self._grpc_client._get_python_codegen(branch=branch)  # type: ignore

        if result.errors:
            raise ChalkBaseException(detail="Failed to generate features")

        # access the calling frame so that globals can be loaded into the notebook

        import types as _types

        _chalk_notebook_module_name = "__chalk_notebook_features__"
        _chalk_mod = _types.ModuleType(_chalk_notebook_module_name)
        sys.modules[_chalk_notebook_module_name] = _chalk_mod
        features_raw = _chalk_mod.__dict__

        exec(result.codegen, features_raw)

        frame = inspect.currentframe()
        assert frame is not None
        caller_frame = frame.f_back
        assert caller_frame is not None

        feature_sets = {k: v for k, v in features_raw.items() if hasattr(v, "__is_features__")}

        max_name_len = 0
        max_type_len = 0
        has_descriptions = False
        for fs in feature_sets.values():
            for f in fs.__chalk_features_raw__:
                max_name_len = max(max_name_len, len(f.name))
                max_type_len = max(max_type_len, len(str(f.typ).strip("'")))

                if has_descriptions or f.description:
                    has_descriptions = True

        features_processed: dict[str, Table] = {}

        for k, v in feature_sets.items():
            seen = set()
            table = Table(title=k, title_justify="left", width=max_name_len + max_type_len + 10)
            table.add_column(
                "Feature",
                justify="left",
                style=Style(color=UNDERLYING_CYAN),
                no_wrap=True,
            )
            table.add_column("Type", style=Style(color=SHADOWY_LAVENDER))
            if has_descriptions:
                table.add_column("Description", style=Style(color=SHADOWY_LAVENDER), overflow="fold")

            for f in v.__chalk_features_raw__:
                feature_type = str(f.typ).strip("'")

                name = f.name
                if name in seen:
                    continue
                seen.add(name)

                if f.is_windowed_pseudofeature:
                    name = render_fqn(f.name)

                if f.is_windowed:
                    window = f.typ.parsed_annotation
                    windowed_type = getattr(window, "__name__", None) or str(window)
                    feature_type = f"Windowed[{windowed_type}]"

                if f.primary:
                    name = f"{name} [blue]★[/blue]"
                if f.is_has_many:
                    name = f"{name} [blue]⇶[/blue]"
                if f.is_has_one:
                    name = f"{name} [blue]→[/blue]"
                if has_descriptions:
                    table.add_row(name, escape(feature_type).strip("'"), f.description)
                table.add_row(name, escape(feature_type).strip("'"))

            features_processed[k] = table

        caller_frame.f_globals.update(features_raw)
        notebook.notebook_features_loaded.set(True)
        if notebook.notebook_supports_ipywidgets():
            try:
                self._display_feature_search(features_processed)
            except Exception:
                for table in features_processed.values():
                    console.print(table)
        else:
            # No interactive feature search without widget support; keep the
            # output compact instead of dumping every feature-set table.
            names = ", ".join(sorted(features_processed))
            feature_set_count = len(features_processed)
            feature_set_label = "feature set" if feature_set_count == 1 else "feature sets"
            print(f"Loaded {feature_set_count} {feature_set_label}" + (f": {names}" if names else ""))

    def query(
        self,
        input: Union[Mapping[FeatureReference, Any], Any],
        output: Sequence[FeatureReference] = (),
        now: Optional[datetime] = None,
        staleness: Optional[Mapping[FeatureReference, str]] = None,
        environment: Optional[EnvironmentId] = None,
        tags: Optional[List[str]] = None,
        preview_deployment_id: Optional[str] = None,
        branch: Union[BranchId, None, ellipsis] = ...,
        correlation_id: Optional[str] = None,
        query_name: Optional[str] = None,
        query_name_version: Optional[str] = None,
        include_meta: bool = False,
        meta: Optional[Mapping[str, str]] = None,
        explain: bool = False,
        store_plan_stages: bool = False,
        encoding_options: Optional[FeatureEncodingOptions] = None,
        required_resolver_tags: Optional[List[str]] = None,
        planner_options: Optional[Mapping[str, Union[str, int, bool]]] = None,
        request_timeout: float | ellipsis | None = ...,
        connect_timeout: float | ellipsis | None = ...,
        headers: Mapping[str, str] | None = None,
        query_context: Mapping[str, JsonValue] | str | None = None,
        trace: bool = False,
        translate_fqns: bool = False,
        value_metrics_tag_by_features: Sequence[FeatureReference] = (),
        input_schema_hint: Optional[InputSchemaHint] = None,
    ) -> OnlineQueryResponseImpl:
        trace_context = current_or_new_trace_context() if trace else current_trace_context()
        with safe_trace("query"):
            if branch is ...:
                branch = self._branch
            extra_headers: dict[str, str] = {}
            if query_name is not None:
                extra_headers[CHALK_QUERY_NAME_HEADER] = query_name
            if headers:
                extra_headers.update(headers)
            if trace_context is not None:
                extra_headers = cast(dict[str, str], inject_trace_context(extra_headers, trace_context))

            encoded_inputs, all_warnings = recursive_encode_inputs(input)
            encoded_outputs = encode_outputs(output)
            outputs = encoded_outputs.string_outputs
            encoded_value_metrics_tag_by_features = encode_outputs(value_metrics_tag_by_features).string_outputs

            now_str = None
            if now is not None:
                if now.tzinfo is None:
                    now = now.astimezone(tz=timezone.utc)
                now_str = now.isoformat()

            staleness_encoded = {}
            if staleness is not None:
                for k, v in staleness.items():
                    if isinstance(k, str):
                        # It's a feature set
                        staleness_encoded[k] = v
                    elif is_feature_set_class(k):
                        staleness_encoded[k.namespace] = v
                    else:
                        staleness_encoded[ensure_feature(k).root_fqn] = v

            request = OnlineQueryRequest(
                inputs=encoded_inputs,
                outputs=outputs,
                expression_outputs=encoded_outputs.feature_expressions_base64,
                now=now_str,
                staleness=staleness_encoded,
                context=OnlineQueryContext(
                    environment=environment,
                    tags=tags,
                    required_resolver_tags=required_resolver_tags,
                ),
                deployment_id=preview_deployment_id,
                branch_id=branch,
                correlation_id=correlation_id,
                query_name=query_name,
                query_name_version=query_name_version,
                meta=meta,
                explain=explain,
                include_meta=bool(include_meta or explain),
                store_plan_stages=store_plan_stages,
                encoding_options=encoding_options or FeatureEncodingOptions(),
                planner_options=planner_options,
                value_metrics_tag_by_features=tuple(encoded_value_metrics_tag_by_features),
                query_context=_validate_context_dict(query_context),
                overlay_graph=_get_overlay_graph_b64(),
                # Servers that predate this field ignore it (and then cannot pin the schema of
                # empty has-many givens, exactly as before).
                input_schema_hint=(
                    input_schema_hint_to_projection_strings(input_schema_hint)
                    if input_schema_hint is not None
                    else None
                ),
            )

            resp = self._request(
                method="POST",
                uri="/v1/query/online",
                json=request,
                response=OnlineQueryResponse,
                environment_override=environment,
                preview_deployment_id=preview_deployment_id,
                branch=branch,
                metadata_request=False,
                extra_headers=extra_headers,
                timeout=request_timeout,
                connect_timeout=connect_timeout,
            )
            return OnlineQueryResponseImpl(
                data=resp.data,
                errors=resp.errors or [],
                warnings=all_warnings,
                meta=resp.meta,
                translate_fqns=translate_fqns,
            )

    def multi_query(
        self,
        queries: list[OnlineQuery],
        environment: Optional[EnvironmentId] = None,
        preview_deployment_id: Optional[str] = None,
        branch: Optional[Union[BranchId, ellipsis]] = ...,
        correlation_id: Optional[str] = None,
        query_name: Optional[str] = None,
        query_name_version: Optional[str] = None,
        query_context: Mapping[str, JsonValue] | str | None = None,
        meta: Optional[Mapping[str, str]] = None,
        use_feather: Optional[bool] = True,  # deprecated
        compression: Optional[str] = "uncompressed",
    ) -> BulkOnlineQueryResponse:
        if branch is ...:
            branch = self._branch
        extra_headers: dict[str, str] = {}
        if query_name is not None:
            extra_headers[CHALK_QUERY_NAME_HEADER] = query_name
        trace_context = current_trace_context()
        if trace_context is not None:
            extra_headers = cast(dict[str, str], inject_trace_context(extra_headers, trace_context))

        buffer = BytesIO()
        buffer.write(MULTI_QUERY_MAGIC_STR)

        for query in queries:
            tags = query.tags
            encoded_inputs = {str(k): v for k, v in query.input.items()}
            outputs = encode_outputs(query.output).string_outputs
            encoded_value_metrics_tag_by_features = encode_outputs(query.value_metrics_tag_by_features).string_outputs
            resolved_query_name, resolved_query_name_version = resolve_multi_query_query_name(
                query, query_name, query_name_version
            )
            request = OnlineQueryManyRequest(
                inputs=cast(Mapping[str, List[Any]], encoded_inputs),
                outputs=outputs,
                staleness=(
                    {}
                    if query.staleness is None
                    else {ensure_feature(k).root_fqn: v for k, v in query.staleness.items()}
                ),
                context=OnlineQueryContext(
                    environment=environment,
                    tags=None if tags is None else list(tags),
                ),
                deployment_id=preview_deployment_id,
                branch_id=branch,
                correlation_id=correlation_id,
                query_name=resolved_query_name,
                query_name_version=resolved_query_name_version,
                meta=meta,
                query_context=_validate_context_dict(query_context),
                value_metrics_tag_by_features=tuple(encoded_value_metrics_tag_by_features),
                overlay_graph=_get_overlay_graph_b64(),
            )

            write_query_to_buffer(buffer, request, compression=compression)

        buffer.seek(0)
        resp = self._request(
            method="POST",
            uri="/v1/query/feather",
            data=buffer.getvalue(),
            json=None,
            response=None,
            environment_override=environment,
            preview_deployment_id=preview_deployment_id,
            branch=branch,
            metadata_request=False,
            extra_headers=extra_headers,
        )

        if resp.headers.get("Content-Type") == "application/octet-stream":
            all_responses = OnlineQueryResponseFeather.deserialize(resp.content)

            bulk_results = []
            for (
                query_name,
                serialized_single_result,
            ) in all_responses.query_results_bytes.items():
                single_feather_result = OnlineQueryResultFeather.deserialize(serialized_single_result)
                scalars_df = None
                groups_dfs = None
                query_meta = QueryMeta(**json.loads(single_feather_result.meta)) if single_feather_result.meta else None
                errors = (
                    [ChalkError.create(**json.loads(error_json_str)) for error_json_str in single_feather_result.errors]
                    if single_feather_result.errors
                    else None
                )
                if single_feather_result.has_data:
                    scalars_pa = table_from_arrow_ipc(single_feather_result.scalar_data)
                    scalars_pl = pa_table_to_pl_df(scalars_pa)
                    scalars_df = scalars_pl

                    groups_dfs = {}
                    for (
                        feature_name,
                        feature_results_bytes,
                    ) in single_feather_result.groups_data.items():
                        feature_pa = table_from_arrow_ipc(feature_results_bytes)
                        feature_pl = pa_table_to_pl_df(feature_pa)
                        groups_dfs[feature_name] = feature_pl

                bulk_result = BulkOnlineQueryResult(
                    scalars_df=scalars_df,
                    groups_dfs=groups_dfs,
                    errors=errors,
                    meta=query_meta,
                )
                bulk_results.append(bulk_result)
            return BulkOnlineQueryResponse(results=bulk_results)
        else:
            raise ChalkBaseException(
                errors=None,
                detail="Unexpected response from server -- failed to receive Feather encoded data.",
            )

    def query_bulk(
        self,
        input: Union[Mapping[FeatureReference, Sequence[Any]], Any],
        output: Sequence[FeatureReference] = (),
        now: Optional[Sequence[datetime]] = None,
        staleness: Optional[Mapping[FeatureReference, str]] = None,
        context: Optional[OnlineQueryContext] = None,  # Deprecated.
        environment: Optional[EnvironmentId] = None,
        store_plan_stages: bool = False,
        tags: Optional[List[str]] = None,
        required_resolver_tags: Optional[List[str]] = None,
        preview_deployment_id: Optional[str] = None,
        branch: Optional[Union[BranchId, ellipsis]] = ...,
        correlation_id: Optional[str] = None,
        query_name: Optional[str] = None,
        query_name_version: Optional[str] = None,
        query_context: Mapping[str, JsonValue] | str | None = None,
        meta: Optional[Mapping[str, str]] = None,
        explain: bool = False,
        request_timeout: float | ellipsis | None = ...,
        headers: Mapping[str, str] | None = None,
        translate_fqns: bool = False,
        trace: bool = False,
        value_metrics_tag_by_features: Sequence[FeatureReference] = (),
    ) -> BulkOnlineQueryResponse:
        if branch is ...:
            branch = self._branch
        extra_headers: dict[str, str] = {}
        if query_name is not None:
            extra_headers[CHALK_QUERY_NAME_HEADER] = query_name
        if headers:
            extra_headers.update(headers)
        trace_context = current_or_new_trace_context() if trace else current_trace_context()
        if trace_context is not None:
            extra_headers = cast(dict[str, str], inject_trace_context(extra_headers, trace_context))

        now_str = None
        if now is not None:
            now_str = []
            for ts in now:
                if ts.tzinfo is None:
                    ts = ts.astimezone(tz=timezone.utc)
                now_str.append(ts.isoformat())

        staleness_encoded = {}
        if staleness is not None:
            for k, v in staleness.items():
                if is_feature_set_class(k):
                    for f in k.features:
                        staleness_encoded[f.root_fqn] = v
                else:
                    staleness_encoded[ensure_feature(k).root_fqn] = v

        environment = environment or (context and context.environment)
        tags = tags or (context and context.tags)
        # TODO: We're doing a lame encoding here b/c recursive_encode will treat our lists
        #       as json to serialize.
        # encoded_inputs, encoding_warnings = recursive_encode(input)
        validate_iterable_values_in_mapping(input, method_name="ChalkClient.query_bulk(...)")
        encoded_inputs = {str(k): v for k, v in input.items()}
        encoded_outputs = encode_outputs(output)
        encoded_value_metrics_tag_by_features = encode_outputs(value_metrics_tag_by_features).string_outputs
        request = OnlineQueryManyRequest(
            inputs=cast(Mapping[str, List[Any]], encoded_inputs),
            outputs=encoded_outputs.string_outputs,
            expression_outputs=encoded_outputs.feature_expressions_base64,
            now=now_str,
            staleness=staleness_encoded,
            context=OnlineQueryContext(
                environment=environment,
                tags=tags,
                required_resolver_tags=required_resolver_tags,
            ),
            deployment_id=preview_deployment_id,
            branch_id=branch,
            correlation_id=correlation_id,
            query_name=query_name,
            query_name_version=query_name_version,
            query_context=_validate_context_dict(query_context),
            meta=meta,
            store_plan_stages=store_plan_stages,
            explain=explain,
            value_metrics_tag_by_features=tuple(encoded_value_metrics_tag_by_features),
            overlay_graph=_get_overlay_graph_b64(),
        )

        buffer = BytesIO()

        buffer.write(MULTI_QUERY_MAGIC_STR)
        write_query_to_buffer(buffer, request, compression="uncompressed")

        buffer.seek(0)

        resp = self._request(
            method="POST",
            uri="/v1/query/feather",
            data=buffer.getvalue(),
            json=None,
            response=None,
            environment_override=environment,
            preview_deployment_id=preview_deployment_id,
            branch=branch,
            metadata_request=False,
            extra_headers=extra_headers,
            timeout=request_timeout,
        )

        import polars as pl

        assert (
            resp.headers.get("Content-Type") == "application/octet-stream"
        ), "The response wasn't in the expected byte format!"
        all_responses = OnlineQueryResponseFeather.deserialize(resp.content)

        bulk_results = []
        for (
            query_name,
            serialized_single_result,
        ) in all_responses.query_results_bytes.items():
            single_feather_result = OnlineQueryResultFeather.deserialize(serialized_single_result)
            scalars_df = None
            groups_dfs = None
            query_meta = QueryMeta(**json.loads(single_feather_result.meta)) if single_feather_result.meta else None
            errors = (
                [ChalkError.create(**json.loads(error_json_str)) for error_json_str in single_feather_result.errors]
                if single_feather_result.errors
                else None
            )
            if single_feather_result.has_data:
                scalars_pa = table_from_arrow_ipc(single_feather_result.scalar_data)
                scalars_pl = pa_table_to_pl_df(scalars_pa)
                assert isinstance(scalars_pl, pl.DataFrame)
                scalars_df = scalars_pl

                groups_dfs = {}
                for (
                    feature_name,
                    feature_results_bytes,
                ) in single_feather_result.groups_data.items():
                    feature_pa = table_from_arrow_ipc(feature_results_bytes)
                    feature_pl = pa_table_to_pl_df(feature_pa)
                    groups_dfs[feature_name] = feature_pl

            bulk_result = BulkOnlineQueryResult(
                scalars_df=scalars_df,
                groups_dfs=groups_dfs,
                errors=errors,
                meta=query_meta,
            )
            bulk_results.append(bulk_result)
        if translate_fqns:
            for bulk_result in bulk_results:
                if bulk_result.scalars_df is not None:
                    rename_map = {
                        col: translate_windowed_fqn(col)
                        for col in bulk_result.scalars_df.columns
                        if translate_windowed_fqn(col) != col
                    }
                    if rename_map:
                        bulk_result.scalars_df = bulk_result.scalars_df.rename(rename_map)
        return BulkOnlineQueryResponse(results=bulk_results)

    def offline_query(
        self,
        input: Union[
            QueryInput,
            OfflineQueryInputUri,
            Tuple[QueryInput, ...],
            List[QueryInput],
            ChalkDfDataFrame,
            str,
            None,
        ] = None,
        input_times: Union[Sequence[datetime], datetime, Sequence[Sequence[datetime]], None] = None,
        output: Sequence[FeatureReference] = (),
        required_output: Sequence[FeatureReference] = (),
        environment: Optional[EnvironmentId] = None,
        dataset_name: Optional[str] = None,
        branch: Optional[Union[BranchId, ellipsis]] = ...,
        # distinguished from user explicitly specifying branch=None
        correlation_id: str | None = None,
        query_context: Mapping[str, JsonValue] | str | None = None,
        max_samples: Optional[int] = None,
        wait: bool = False,
        show_progress: bool | ellipsis = ...,
        timeout: float | timedelta | ellipsis | None = ...,
        recompute_features: Union[bool, List[FeatureReference]] = False,
        sample_features: Optional[List[FeatureReference]] = None,
        lower_bound: datetime | timedelta | str | None = None,
        upper_bound: datetime | timedelta | str | None = None,
        lower_bound_inserted_at: datetime | timedelta | str | None = None,
        upper_bound_inserted_at: datetime | timedelta | str | None = None,
        store_plan_stages: bool = False,
        explain: bool = False,
        tags: Optional[List[str]] = None,
        required_resolver_tags: Optional[List[str]] = None,
        planner_options: Optional[Mapping[str, Union[str, int, bool]]] = None,
        spine_sql_query: str | None = None,
        resources: ResourceRequests | None = None,
        run_asynchronously: bool = False,
        store_online: bool = False,
        store_offline: bool = False,
        num_shards: int | None = None,
        num_workers: int | None = None,
        completion_deadline: Union[timedelta, OfflineQueryDeadlineOptions, None] = None,
        max_retries: int | None = None,
        query_name: str | None = None,
        query_name_version: str | None = None,
        include_meta: Optional[
            bool
        ] = None,  # unused, undocumented. provided to make switching online_query -> offline_query easier.
        use_multiple_computers: bool = False,
        upload_input_as_table: bool = True,
        env_overrides: dict[str, str] | None = None,
        enable_profiling: bool = False,
        override_target_image_tag: Optional[str] = None,
        use_job_queue: bool = False,
        *,  # Keyword-only: these were added later and must not be passed positionally.
        input_sql: str | None = None,
        use_metaplanner: bool | None = None,
        unload_resolvers: UnloadResolvers = None,
        feature_for_lower_upper_bound: Optional[FeatureReference] = None,
        write_to: str | IcebergWriteTo | None = None,
        input_checks: Collection[Union[str, DataQualityCheck]] = (),
        output_checks: Collection[Union[str, DataQualityCheck]] = (),
        namespace_filters: Mapping[str, NamespaceFilter | Mapping[str, datetime | None]] | None = None,
    ) -> DatasetImpl:
        from chalk.integrations.iceberg import IcebergWriteTo, iceberg_write_to_source_name

        if isinstance(write_to, IcebergWriteTo):
            write_to = write_to.to_write_to_uri()
        iceberg_write_to_source_name(write_to)

        parsed_namespace_filters: Mapping[str, NamespaceFilter] | None = None
        if namespace_filters is not None:
            parsed_namespace_filters = {
                namespace: NamespaceFilter.parse_obj(bounds) for namespace, bounds in namespace_filters.items()
            }

        run_asynchronously = (
            use_multiple_computers
            or use_job_queue
            or run_asynchronously
            or num_shards is not None
            or num_workers is not None
            or (use_metaplanner is not None and use_metaplanner)
            or bool(input_checks)
            or bool(output_checks)
        )

        if input_checks or output_checks:
            if use_metaplanner is False:
                raise ValueError(
                    "Data quality checks are sequenced by the metaplanner, so they cannot be run with "
                    + "`use_metaplanner=False`."
                )
            env_overrides = {
                **(env_overrides or {}),
                **check_env_overrides(
                    input=input_checks,
                    output=output_checks,
                    query_name=query_name,
                ),
            }

        if env_overrides is not None and not run_asynchronously:
            warnings.warn(
                "env_overrides is only supported for asynchronous offline queries (run_asynchronously=True) and will be ignored.",
                UserWarning,
                stacklevel=2,
            )

        if store_offline and self._resolve_branch(branch) is not None:
            warnings.warn(
                (
                    "Branch deployments read from the online and offline stores but never write to them, so "
                    + "`store_offline=True` has no effect on a branch: this query's results won't be stored "
                    + "offline. Run the query without a branch to store its results."
                ),
                UserWarning,
                stacklevel=2,
            )

        lower_bound = _convert_datetime_or_timedelta_param("lower_bound", lower_bound)
        upper_bound = _convert_datetime_or_timedelta_param("upper_bound", upper_bound)
        lower_bound_inserted_at = _convert_datetime_or_timedelta_param(
            "lower_bound_inserted_at", lower_bound_inserted_at
        )
        upper_bound_inserted_at = _convert_datetime_or_timedelta_param(
            "upper_bound_inserted_at", upper_bound_inserted_at
        )

        if len(output) == 0 and len(required_output) == 0 and query_name is None:
            raise ValueError("Either 'output' or 'required_output' must be specified.")
        if query_name is None and query_name_version is not None:
            raise ValueError("Passed 'query_name_version' without 'query_name'.")

        if isinstance(num_shards, int) and num_shards < 1:
            raise ValueError("num_shards must be greater than 0")
        if isinstance(num_workers, int) and num_workers < 1:
            raise ValueError("num_workers must be greater than 0")
        if num_shards is not None and num_workers is None:
            num_workers = num_shards
        if num_workers is not None and num_shards is None:
            num_shards = num_workers
        if num_workers is not None and num_shards is not None and num_workers > num_shards:
            num_workers = num_shards

        optional_encoded_outputs = encode_outputs(output)
        optional_output_root_fqns = optional_encoded_outputs.string_outputs
        optional_output_expressions = optional_encoded_outputs.feature_expressions_base64
        required_encoded_outputs = encode_outputs(required_output)
        required_output_root_fqns = required_encoded_outputs.string_outputs
        required_output_expressions = required_encoded_outputs.feature_expressions_base64

        context = OfflineQueryContext(environment=environment)

        _check_exclusive_options(
            {
                "input": input,
                "input_sql": input_sql,
                "max_samples": max_samples,
            }
        )
        if input_sql is not None:
            if input_times is not None:
                raise ValueError(
                    f"Cannot specify `input_sql` and `input_times` together. Instead, the Chalk SQL query may output a `{TS_COL_NAME}` column"
                )
            if num_shards is not None and not use_metaplanner:
                raise ValueError("Cannot specify `input_sql` and `num_shards` together unless using the metaplanner")
            if num_workers is not None and not use_metaplanner:
                raise ValueError("Cannot specify `input_sql` and `num_workers` together unless using the metaplanner")

        # Set query_input
        if input is not None:
            # Set query_input from input
            if isinstance(input, OfflineQueryInputUri):
                query_input = input
            elif isinstance(input, str):
                query_input = OfflineQueryInputUri(
                    parquet_uri=input,
                    start_row=None,
                    end_row=None,
                )
            elif is_chalkdf_dataframe(input):
                if input_times is not None:
                    raise ValueError(
                        f"Cannot specify chalkdf as input and `input_times` together. Instead, the chalkdf run may output a `{TS_COL_NAME}` column"
                    )
                if num_shards is not None and not use_metaplanner:
                    raise ValueError(
                        "Cannot specify chalkdf as input and `num_shards` together unless using the metaplanner"
                    )
                if num_workers is not None and not use_metaplanner:
                    raise ValueError(
                        "Cannot specify chalkdf as input and `num_workers` together unless using the metaplanner"
                    )

                try:
                    proto = input._to_proto()  # pyright: ignore[reportPrivateUsage]
                except TypeError as e:
                    raise ValueError(
                        (
                            "The provided chalkdf DataFrame cannot be serialized as a plan. "
                            "Use the chalkdf API to construct it, or materialize it first "
                            "and pass `df.to_arrow()` as input instead."
                        )
                    ) from e
                plan_bytes = proto.SerializeToString(deterministic=True)

                query_input = OfflineQueryInputDataFramePlan(
                    plan_proto_bytes=base64.b64encode(plan_bytes).decode("ascii")
                )
            else:
                # by this point, should be
                # Union[QueryInput, List[QueryInput], Tuple[QueryInput, ...]]
                if isinstance(input, (list, tuple)):
                    input_times_tuple: Sequence[QueryInputTime] = (
                        [None] * len(input)
                        if input_times is None
                        else [input_times for _ in input] if isinstance(input_times, datetime) else input_times
                    )
                    run_asynchronously = True
                    multi_input = list(zip(input, input_times_tuple))
                else:
                    # Just a QueryInput
                    multi_input = [(input, cast(None, input_times))]

                # defaulting to uploading input as table if inputs are large
                if upload_input_as_table or _offline_query_inputs_should_be_uploaded(input) or num_shards:
                    with ThreadPoolExecutor(thread_name_prefix="offline_query_upload_input") as upload_input_executor:
                        query_input = self._upload_offline_query_input(
                            multi_input,
                            context=context,
                            branch=branch,
                            executor=upload_input_executor,
                            num_shards=num_shards,
                        )
                elif run_asynchronously:
                    query_input = tuple(_to_offline_query_input(x, t) for x, t in multi_input)
                else:
                    assert len(multi_input) == 1, "We should default to running asynchronously if inputs is partitioned"
                    query_input = _to_offline_query_input(*multi_input[0])
        elif input_sql is not None:
            query_input = OfflineQueryInputSql(input_sql=input_sql)
        else:
            query_input = None

        response = self._create_dataset_job(
            optional_output=optional_output_root_fqns,
            required_output=required_output_root_fqns,
            query_input=query_input,
            spine_sql_query=spine_sql_query,
            dataset_name=dataset_name,
            branch=branch,
            correlation_id=correlation_id,
            query_context=_validate_context_dict(query_context),
            context=context,
            max_samples=max_samples,
            recompute_features=recompute_features,
            sample_features=sample_features,
            lower_bound=lower_bound,
            upper_bound=upper_bound,
            lower_bound_inserted_at=lower_bound_inserted_at,
            upper_bound_inserted_at=upper_bound_inserted_at,
            namespace_filters=parsed_namespace_filters,
            store_plan_stages=store_plan_stages,
            tags=tags,
            required_resolver_tags=required_resolver_tags,
            planner_options=planner_options,
            run_asynchronously=run_asynchronously,
            explain=explain,
            resources=resources,
            env_overrides=env_overrides,
            enable_profiling=enable_profiling,
            store_online=store_online,
            store_offline=store_offline,
            override_target_image_tag=override_target_image_tag,
            num_shards=num_shards,
            num_workers=num_workers,
            feature_for_lower_upper_bound=(
                str(feature_for_lower_upper_bound) if feature_for_lower_upper_bound is not None else None
            ),
            completion_deadline=completion_deadline,
            max_retries=max_retries,
            optional_output_expressions=optional_output_expressions,
            required_output_expressions=required_output_expressions,
            use_job_queue=use_job_queue,
            query_name=query_name,
            query_name_version=query_name_version,
            use_metaplanner=use_metaplanner,
            unload_resolvers=encode_unload_resolvers(unload_resolvers),
            write_to=write_to,
        )

        initialized_dataset = dataset_from_response(response, self)

        revision = initialized_dataset.revisions[-1]
        assert isinstance(revision, DatasetRevisionImpl)
        # Storing timeout for when we call dataset revision methods that
        # require polling
        revision.timeout = timeout
        revision.show_progress = show_progress

        if not wait:
            return initialized_dataset

        revision.wait_for_completion(
            show_progress=show_progress if isinstance(show_progress, bool) else True,
            timeout=timeout,
            caller_method="offline_query",
        )
        initialized_dataset.is_finished = True
        return initialized_dataset

    def run_scheduled_query(
        self,
        name: str,
        planner_options: Optional[Mapping[str, Any]] = None,
        incremental_resolvers: Optional[Sequence[str]] = None,
        max_samples: Optional[int] = None,
        env_overrides: Optional[Mapping[str, str]] = None,
        *,  # Keyword-only: these were added later and must not be passed positionally.
        unload_resolvers: UnloadResolvers = None,
        branch: BranchId | None | ellipsis = ...,
    ) -> ManualTriggerScheduledQueryResponse:
        """
        Manually trigger a scheduled query request.

        Parameters
        ----------
        name
            The name of the scheduled query to be triggered.
        incremental_resolvers
            If set to None, Chalk will incrementalize resolvers in the query's root namespaces.
            If set to a list of resolvers, this set will be used for incrementalization.
            Incremental resolvers must return a feature time in its output, and must return a `DataFrame`.
            Most commonly, this will be the name of a SQL file resolver. Chalk will ingest all new data
            from these resolvers and propagate changes to values in the root namespace.
        max_samples
            The maximum number of samples to compute.
        env_overrides:
            A dictionary of environment values to override during this specific triggered query.
        branch
            The branch whose scheduled query to run, on that branch's latest deployment.
            Omit it to use the client's branch, or pass `None` to run the mainline deployment's.

        Other Parameters
        ----------------
        planner_options
            A dictionary of options to pass to the planner.
            These are typically provided by Chalk Support for specific use cases.

        Returns
        -------
        ManualTriggerScheduledQueryResponse
            A response message containing metadata around the triggered run.

        Examples
        --------
        >>> from chalk.client.client_grpc import ChalkGRPCClient
        >>> ChalkGRPCClient().run_scheduled_query(
        ...     name="my_scheduled_query",
        ... )
        """
        encoded_unload_resolvers = encode_unload_resolvers(unload_resolvers)

        return self._grpc_client.run_scheduled_query(
            name=name,
            planner_options=planner_options,
            incremental_resolvers=incremental_resolvers,
            max_samples=max_samples,
            env_overrides=env_overrides,
            unload_resolvers=encoded_unload_resolvers,
            branch=self._resolve_branch(branch),
        )

    def get_scheduled_query_run_history(
        self, name: str, limit: int = 10, include_run_details: bool = False
    ) -> List[ScheduledQueryRun]:
        """
        Get the run history for a scheduled query.

        Parameters
        ----------
        name
            The name of the scheduled query.
        limit
            The maximum number of runs to return. Defaults to 10.
        include_run_details
            Whether or not to populate the metadata fields of each run.

        Returns
        -------
        list[ScheduledQueryRun]
            A response message containing the list of scheduled query runs.

        Examples
        --------
        >>> from chalk.client import ChalkClient
        >>> ChalkClient().get_scheduled_query_run_history(
        ...     name="my_scheduled_query",
        ...     limit=20,
        ... )
        """
        return self._grpc_client.get_scheduled_query_run_history(
            name=name, limit=limit, include_run_details=include_run_details
        )

    def get_scheduled_query_run_details(
        self, scheduled_run: ScheduledQueryRun
    ) -> Union[WorkflowExecutionInfo, OfflineQueryInfo, None]:
        """Fetch the offline query or workflow execution metadata underlying a scheduled query run."""
        return self._grpc_client.get_scheduled_query_run_details(scheduled_run)

    def list_jobs(
        self,
        state: Optional[
            Literal["scheduled", "running", "completed", "failed", "canceled", "not_ready", "waiting"]
        ] = None,
        kind: Optional[
            Literal["async_offline_query", "scheduled_query", "script_task", "chalksql_run", "dataframe_run"]
        ] = None,
        operation_id: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[JobQueueItem]:
        """List jobs in the data plane job queue."""
        return self._grpc_client.list_jobs(
            state=state,
            kind=kind,
            operation_id=operation_id,
            limit=limit,
            offset=offset,
        )

    def get_offline_query_report(self, offline_query_id: str) -> Optional[OfflineQueryReport]:
        """
        Get the batch report associated with the offline query in environment.

        Parameters
        ----------
        offline_query_id
            Offline query's ID.

        environment_id
            Environment ID of offline query.

        Returns
        -------
        Optional[OfflineQueryReport]
            The OfflineQueryReport object if it exists.
        """
        return self._grpc_client.get_offline_query_report(offline_query_id)

    def get_offline_query_profile_summary(self, offline_query_id: str) -> OfflineQueryProfileSummary:
        return self._grpc_client.get_offline_query_profile_summary(offline_query_id=offline_query_id)

    def get_online_query_input_values(
        self,
        query: Union[OnlineQueryResult, str],
        query_timestamp: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        return self._grpc_client.get_online_query_input_values(query, query_timestamp=query_timestamp)

    def redeploy(
        self,
        deployment_id: Optional[str] = None,
        build_profile: Optional[Literal["o3_no_profiling", "o3_profiling", "o2_no_profiling", "o2_profiling"]] = None,
        deployment_tags: Optional[List[str]] = None,
        base_image_override: Optional[str] = None,
        force_rebuild_dockerfile: bool = False,
        display_description: Optional[str] = None,
    ) -> RedeployResponse:
        """Full rebuild and deploy using this deployment's source."""
        return self._grpc_client.redeploy(
            deployment_id=deployment_id,
            build_profile=build_profile,
            deployment_tags=deployment_tags,
            base_image_override=base_image_override,
            force_rebuild_dockerfile=force_rebuild_dockerfile,
            display_description=display_description,
        )

    def rollback_deployment(self, deployment_id: str) -> RedeployResponse:
        """Instantly redeploy using this deployment's pre-built image."""
        return self._grpc_client.rollback_deployment(deployment_id=deployment_id)

    def suspend_environment(self, environment_id: EnvironmentId) -> None:
        """Suspend an environment, spinning down its cloud resources."""
        if not environment_id:
            raise ValueError("`environment_id` is required to avoid accidentally suspending the wrong environment.")
        return self._get_grpc_client(environment_id).suspend_environment(environment_id)

    def resume_environment(self, environment_id: EnvironmentId) -> None:
        """Resume a suspended environment, spinning its cloud resources back up."""
        if not environment_id:
            raise ValueError("`environment_id` is required to avoid accidentally resuming the wrong environment.")
        return self._get_grpc_client(environment_id).resume_environment(environment_id)

    def rebuild_deployment(
        self,
        deployment_id: str,
        new_image_tag: str,
        build_profile: Optional[Literal["o3_no_profiling", "o3_profiling", "o2_no_profiling", "o2_profiling"]] = None,
        base_image_override: Optional[str] = None,
        force_rebuild_dockerfile: bool = False,
    ) -> RedeployResponse:
        """Build a new image from this deployment's source without deploying."""
        return self._grpc_client.rebuild_deployment(
            deployment_id=deployment_id,
            new_image_tag=new_image_tag,
            build_profile=build_profile,
            base_image_override=base_image_override,
            force_rebuild_dockerfile=force_rebuild_dockerfile,
        )

    def patch_deployment(self, deployment_id: Optional[str] = None) -> RedeployResponse:
        """Patch deployment config and restart pods without a new build."""
        return self._grpc_client.patch_deployment(deployment_id=deployment_id)

    def get_named_query_metadata(
        self,
        name: str,
        query_version: str | None = None,
        branch: str | None = None,
    ) -> List[NamedQueryMetadata]:
        """
        Get the metadata associated with named queries.

        Parameters
        ----------
        name
            The name of the named query.
        query_version
            The query version of the named query. Returns all versions of the named query by default.
        branch
            The branch name to get the named query from. By default will use the mainline deployment.

        Returns
        -------
        list[ScheduledQueryRun]
            A response message containing the list of metadata of named queries.

        Examples
        --------
        >>> from chalk.client import ChalkClient
        >>> ChalkClient().get_named_query_metadata(
        ...     name="my_named_query",
        ...     query_version="1.1.0",
        ... )
        """
        if not branch:
            branch = self.get_branch()

        # TODO update underlying logic to be done server side and/or not split between GRPC and python client.

        # named queries aren't easily available until full chalk apply, so grabbing through layered logic
        if branch:
            _branch_metadata_response = self._get_branch_info()
            latest_deployment_id = next(
                (
                    branch_info.latest_deployment
                    for branch_info in _branch_metadata_response.branches
                    if branch_info.name == branch
                ),
                None,
            )
            if not latest_deployment_id:
                raise FileNotFoundError(f"Could not find a deployment associated with branch: {branch}")

            desired_named_query_list = [
                x
                for x in self._grpc_client.get_graph(latest_deployment_id).named_queries
                if x.name == name and (not query_version or x.query_version == query_version)
            ]
            return [NamedQueryMetadata.from_proto(nq) for nq in desired_named_query_list]

        return self._grpc_client.get_named_query_metadata(
            name=name,
            query_version=query_version,
        )

    def get_offline_store_table_name(
        self,
        feature: Any,
        include_historical: bool = False,
    ) -> "str | list[str]":
        return self._grpc_client.get_offline_store_table_name(
            feature=feature,
            include_historical=include_historical,
        )

    def get_all_offline_store_table_names(
        self,
        deployment_id: "str | None" = None,
    ) -> "list[OfflineStoreTable]":
        return self._grpc_client.get_all_offline_store_table_names(
            deployment_id=deployment_id,
        )

    def get_feature_from_offline_store_table_name(
        self,
        table_name: str,
        deployment_id: "str | None" = None,
    ) -> "OfflineStoreTable | None":
        return self._grpc_client.get_feature_from_offline_store_table_name(
            table_name=table_name,
            deployment_id=deployment_id,
        )

    def cancel_offline_query(
        self,
        offline_query_id: str,
    ) -> None:
        self._grpc_client.cancel_offline_query(offline_query_id=offline_query_id)

    def prompt_evaluation(
        self,
        prompts: list[Prompt],
        dataset_name: str | None = None,
        dataset_id: str | None = None,
        revision_id: str | None = None,
        reference_output: str | FeatureReference | None = None,
        evaluators: list[str] | None = None,
        meta: Mapping[str, str] | None = None,
        input: Union[QueryInput, Tuple[QueryInput, ...], List[QueryInput], str, None] = None,
        input_times: Union[Sequence[datetime], datetime, Sequence[Sequence[datetime]], None] = None,
        output: Sequence[FeatureReference] = (),
        required_output: Sequence[FeatureReference] = (),
        environment: Optional[EnvironmentId] = None,
        branch: Optional[Union[BranchId, ellipsis]] = ...,
        # distinguished from user explicitly specifying branch=None
        correlation_id: str | None = None,
        query_context: Mapping[str, JsonValue] | str | None = None,
        max_samples: Optional[int] = None,
        wait: bool = False,
        show_progress: bool | ellipsis = ...,
        timeout: float | timedelta | ellipsis | None = ...,
        recompute_features: Union[bool, List[FeatureReference]] = False,
        sample_features: Optional[List[FeatureReference]] = None,
        lower_bound: datetime | timedelta | str | None = None,
        upper_bound: datetime | timedelta | str | None = None,
        store_plan_stages: bool = False,
        explain: bool = False,
        tags: Optional[List[str]] = None,
        required_resolver_tags: Optional[List[str]] = None,
        planner_options: Optional[Mapping[str, Union[str, int, bool]]] = None,
        spine_sql_query: str | None = None,
        resources: ResourceRequests | None = None,
        run_asynchronously: bool = False,
        store_online: bool = False,
        store_offline: bool = False,
        num_shards: int | None = None,
        num_workers: int | None = None,
        completion_deadline: timedelta | None = None,
        max_retries: int | None = None,
        include_meta: Optional[
            bool
        ] = None,  # unused, undocumented. provided to make switching online_query -> offline_query easier.
        use_multiple_computers: bool = False,
        upload_input_as_table: bool = True,
        env_overrides: dict[str, str] | None = None,
        enable_profiling: bool = False,
        override_target_image_tag: Optional[str] = None,
        use_job_queue: bool = False,
        *,  # Keyword-only: these were added later and must not be passed positionally.
        feature_for_lower_upper_bound: Optional[FeatureReference] = None,
    ) -> Dataset:
        """Evaluate explicit prompt definitions, rejecting retired names before any requests."""
        warnings.warn(PROMPT_EVALUATION_DEPRECATION, DeprecationWarning, stacklevel=2)
        if any(isinstance(prompt, str) for prompt in prompts):
            raise ValueError("Named prompts are no longer supported. Pass explicit chalk.prompts.Prompt objects.")
        if (
            sum(
                [
                    dataset_name is not None,
                    dataset_id is not None,
                    revision_id is not None,
                    input is not None,
                ]
            )
            != 1
        ):
            if input is None or dataset_name is None:
                raise ValueError(
                    "'ChalkClient.prompt_evaluation' must be called with exactly one of 'dataset_name', 'dataset_id', 'revision_id' or 'input'"
                )
        if input is None:
            dataset = self.get_dataset(
                dataset_name=dataset_name,
                dataset_id=dataset_id,
                revision_id=revision_id,
                environment=environment,
            )
        else:
            dataset = None

        run_asynchronously = (
            use_multiple_computers
            or use_job_queue
            or run_asynchronously
            or num_shards is not None
            or num_workers is not None
        )

        lower_bound = _convert_datetime_or_timedelta_param("lower_bound", lower_bound)
        upper_bound = _convert_datetime_or_timedelta_param("upper_bound", upper_bound)
        try:
            import polars as pl
        except ImportError:
            raise missing_dependency_exception("chalkpy[runtime]")
        del pl  # unused

        if isinstance(num_shards, int) and num_shards < 1:
            raise ValueError("num_shards must be greater than 0")
        if isinstance(num_workers, int) and num_workers < 1:
            raise ValueError("num_workers must be greater than 0")
        if num_shards is not None and num_workers is None:
            num_workers = num_shards
        if num_workers is not None and num_shards is None:
            num_shards = num_workers
        if num_workers is not None and num_shards is not None and num_workers > num_shards:
            num_workers = num_shards

        if input is not None:
            # add the input columns to the output columns
            output = list(output)
            if isinstance(input, str):
                pass
            elif isinstance(input, (list, tuple)):
                for inp in input:
                    output += _get_column_names(inp)
            else:
                output += _get_column_names(input)

        optional_encoded_outputs = encode_outputs(output)
        optional_output_root_fqns = optional_encoded_outputs.string_outputs
        optional_output_expressions = optional_encoded_outputs.feature_expressions_base64
        required_encoded_outputs = encode_outputs(required_output)
        required_output_root_fqns = required_encoded_outputs.string_outputs
        required_output_expressions = required_encoded_outputs.feature_expressions_base64

        context = OfflineQueryContext(environment=environment)

        if input is None:
            query_input = None
        elif isinstance(input, str):
            query_input = OfflineQueryInputUri(
                parquet_uri=input,
                start_row=None,
                end_row=None,
            )
        else:
            if isinstance(input, (list, tuple)):
                input_times_tuple: Sequence[QueryInputTime] = (
                    [None] * len(input)
                    if input_times is None
                    else [input_times for _ in input] if isinstance(input_times, datetime) else input_times
                )
                run_asynchronously = True
                multi_input = list(zip(input, input_times_tuple))
            else:
                multi_input = [(input, cast(None, input_times))]

            # defaulting to uploading input as table if inputs are large
            if upload_input_as_table or (len(multi_input) > 0 and len(multi_input[0][0]) > 100) or num_shards:
                with ThreadPoolExecutor(thread_name_prefix="offline_query_upload_input") as upload_input_executor:
                    query_input = self._upload_offline_query_input(
                        multi_input,
                        context=context,
                        branch=branch,
                        executor=upload_input_executor,
                        num_shards=num_shards,
                    )
            elif run_asynchronously:
                query_input = tuple(_to_offline_query_input(x, t) for x, t in multi_input)
            else:
                assert len(multi_input) == 1, "We should default to running asynchronously if inputs is partitioned"
                query_input = _to_offline_query_input(*multi_input[0])

        if not (
            isinstance(recompute_features, list)
            or isinstance(recompute_features, bool)  # pyright: ignore[reportUnnecessaryIsInstance]
        ):
            raise ValueError("The value for 'recompute_features' must be either a bool for a list of features.")
        if sample_features is not None and not isinstance(
            sample_features, list
        ):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise ValueError("The value for 'sample_features' must be a list of features.")
        if isinstance(recompute_features, list):
            recompute_features = [
                unwrap_feature(f).fqn if isinstance(f, FeatureWrapper) else f for f in recompute_features
            ]
        if isinstance(sample_features, list):
            sample_features = [unwrap_feature(f).fqn if isinstance(f, FeatureWrapper) else f for f in sample_features]
        if isinstance(recompute_features, list) and isinstance(sample_features, list):
            intersection = set(recompute_features) & set(sample_features)
            if len(intersection) > 0:
                raise ValueError(
                    "Features in 'recompute_features' and 'sample_features' arguments must not overlap. "
                    + f"Intersection as specified is {sorted(list(intersection))}"
                )

        def process_bound(bound: datetime | timedelta | None) -> str | None:
            if isinstance(bound, datetime):
                if bound.tzinfo is None:
                    bound = bound.astimezone()
                return bound.isoformat()
            if isinstance(bound, timedelta):
                return TIMEDELTA_PREFIX + timedelta_to_duration(bound)
            return None

        lower_bound_str = process_bound(lower_bound)
        upper_bound_str = process_bound(upper_bound)
        if branch is ...:
            branch = self._branch
        if reference_output is not None:
            reference_output_encoded = encode_outputs([reference_output])
            if (
                len(reference_output_encoded.feature_expressions_proto) == 1
                and len(reference_output_encoded.feature_expressions_base64) == 1
            ):
                encoded_reference_output = OutputExpression(
                    base64_proto=reference_output_encoded.feature_expressions_base64[0],
                    python_repr=repr(reference_output),
                    output_column_name=reference_output_encoded.feature_expressions_proto[0].output_column_name,
                )
            elif len(reference_output_encoded.string_outputs) == 1:
                encoded_reference_output = reference_output_encoded.string_outputs[0]
            else:
                raise ValueError(f"Could not parse reference output: {reference_output}")
        else:
            encoded_reference_output = None

        request = CreatePromptEvaluationRequest(
            prompts=prompts,
            dataset_id=str(dataset.dataset_id) if dataset is not None else None,
            dataset_revision_id=str(dataset.revisions[-1].revision_id) if dataset is not None else None,
            reference_output=encoded_reference_output,
            evaluators=evaluators,
            meta=meta,
            output=optional_output_root_fqns,
            output_expressions=optional_output_expressions or [],
            required_output=required_output_root_fqns,
            required_output_expressions=required_output_expressions or [],
            destination_format="PARQUET",
            input=query_input,
            max_samples=max_samples,
            branch=branch,
            recompute_features=recompute_features,
            sample_features=sample_features,
            observed_at_lower_bound=lower_bound_str,
            observed_at_upper_bound=upper_bound_str,
            store_plan_stages=store_plan_stages,
            correlation_id=correlation_id,
            query_context=_validate_context_dict(query_context),
            explain=explain,
            tags=tags,
            required_resolver_tags=required_resolver_tags,
            planner_options=planner_options,
            use_multiple_computers=run_asynchronously,
            spine_sql_query=spine_sql_query,
            resources=resources,
            env_overrides=env_overrides,
            enable_profiling=enable_profiling,
            store_online=store_online,
            store_offline=store_offline,
            override_target_image_tag=override_target_image_tag,
            num_shards=num_shards,
            num_workers=num_workers,
            feature_for_lower_upper_bound=feature_for_lower_upper_bound,
            completion_deadline=timedelta_to_duration(completion_deadline) if completion_deadline is not None else None,
            max_retries=max_retries,
            use_job_queue=use_job_queue,
            overlay_graph=_get_overlay_graph_b64(),
        )

        response = self._request(
            method="POST",
            uri="/v1/prompt/evaluate",
            response=DatasetResponse,
            json=request,
            environment_override=environment,
            preview_deployment_id=None,
            branch=branch,
        )

        self._raise_if_200_with_non_resolver_errors(response=response)
        initialized_dataset = dataset_from_response(response, self)  # pyright: ignore[reportArgumentType]

        revision = initialized_dataset.revisions[-1]
        assert isinstance(revision, DatasetRevisionImpl)
        # Storing timeout for when we call dataset revision methods that
        # require polling
        revision.timeout = timeout
        revision.show_progress = show_progress

        if not wait:
            return initialized_dataset

        revision.wait_for_completion(
            show_progress=show_progress if isinstance(show_progress, bool) else True,
            timeout=timeout,
            caller_method="prompt_evaluation",
        )
        initialized_dataset.is_finished = True
        return initialized_dataset

    def get_operation_feature_statistics(self, operation_id: uuid.UUID) -> FeatureStatisticsResponse:
        """
        Fetches statistics for an operation's outputs.
        """
        return self._request(
            "GET",
            f"/v1/operations/{operation_id}/feature_statistics",
            FeatureStatisticsResponse,
            json=None,
            environment_override=None,
            preview_deployment_id=None,
            branch=None,
        )

    def ingest_dataset(
        self,
        request: IngestDatasetRequest,
        context: OfflineQueryContext,
    ) -> DatasetImpl:
        response = self._request(
            method="POST",
            uri="/v4/ingest_dataset",
            json=request,
            response=DatasetResponse,
            environment_override=context.environment,
            preview_deployment_id=None,
            branch=None,
            metadata_request=True,
        )
        ingestion_dataset = dataset_from_response(response, self)
        self._raise_if_200_with_errors(response=response)
        return ingestion_dataset.wait(show_progress=False, caller_name="ingest_dataset")

    def sample(
        self,
        output: Sequence[FeatureReference] = (),
        required_output: Sequence[FeatureReference] = (),
        output_id: bool = False,
        output_ts: Union[bool, str] = False,
        max_samples: Optional[int] = None,
        dataset: Optional[str] = None,
        branch: BranchId | None | ellipsis = ...,
        environment: Optional[EnvironmentId] = None,
        tags: Optional[List[str]] = None,
        timeout: float | timedelta | ellipsis | None = ...,
    ) -> pd.DataFrame:
        context = OfflineQueryContext(environment=environment)
        outputs_encoded = encode_outputs(output)
        required_outputs_encoded = encode_outputs(required_output)

        if len(output) == 0 and len(required_output) == 0:
            raise ValueError("Either 'output' or 'required_output' must be specified.")

        return self._create_and_await_offline_query_job(
            query_input=None,
            optional_output=outputs_encoded.string_outputs,
            required_output=required_outputs_encoded.string_outputs,
            optional_output_expressions=outputs_encoded.feature_expressions_base64,
            required_output_expressions=required_outputs_encoded.feature_expressions_base64,
            max_samples=max_samples,
            context=context,
            output_id=output_id,
            output_ts=output_ts,
            dataset_name=dataset,
            branch=branch,
            preview_deployment_id=None,
            timeout=timeout,
            tags=tags,
        )

    @overload
    def get_dataset(
        self,
        dataset_name: str,
        environment: EnvironmentId | None = None,
    ) -> Dataset: ...

    @overload
    def get_dataset(
        self,
        *,
        revision_id: str | uuid.UUID,
        environment: EnvironmentId | None = None,
    ) -> Dataset: ...

    @overload
    def get_dataset(
        self,
        *,
        job_id: str | uuid.UUID,
        environment: EnvironmentId | None = None,
    ) -> Dataset: ...

    @overload
    def get_dataset(
        self,
        *,
        dataset_id: str | uuid.UUID,
        environment: EnvironmentId | None = None,
    ) -> Dataset: ...

    @overload
    def get_dataset(
        self,
        *,
        dataset_name: str | None = None,
        dataset_id: str | uuid.UUID | None = None,
        revision_id: str | uuid.UUID | None = None,
        job_id: str | uuid.UUID | None = None,
        environment: EnvironmentId | None = None,
    ) -> Dataset: ...

    def list_datasets(
        self,
        *,
        cursor: str | None = None,
        limit: int | None = None,
        search: str | None = None,
    ) -> ListDatasetsResponse:
        """
        List datasets in the current environment.

        Returns a single page of datasets ordered by creation time, along
        with a cursor for fetching the next page if more results are
        available. Datasets are scoped to the active environment.

        cursor
            Opaque pagination token returned in the ``cursor`` field of a
            previous ``list_datasets`` response. Pass it back verbatim to
            fetch the next page. On the first call, leave as ``None``.
        limit
            Maximum number of datasets to return in this page. Defaults to
            ``100`` on the server when not provided.
        search
            Case-insensitive substring filter applied to dataset names.

        Returns
        -------
        ListDatasetsResponse
            A page of dataset metadata. The ``cursor`` field on the response
            will be empty when there are no further pages to fetch.

        Examples
        --------
        >>> from chalk.client import ChalkClient
        >>> client = ChalkClient()

        List the most recent datasets:

        >>> response = client.list_datasets()
        >>> for dataset in response.datasets:
        ...     print(dataset.dataset_name, dataset.latest_status)

        Paginate through all datasets in pages of 10:

        >>> response = client.list_datasets(limit=10)
        >>> while response.cursor:
        ...     response = client.list_datasets(cursor=response.cursor, limit=10)
        """
        return self._grpc_client.list_datasets(
            cursor=cursor,
            limit=limit,
            search=search,
        )

    def get_dataset(
        self,
        dataset_name: Optional[str] = None,
        environment: Optional[EnvironmentId] = None,
        *,
        dataset_id: str | uuid.UUID | None = None,
        revision_id: str | uuid.UUID | None = None,
        job_id: str | uuid.UUID | None = None,
    ) -> Dataset:
        if (
            sum(
                [
                    dataset_name is not None,
                    dataset_id is not None,
                    revision_id is not None,
                    job_id is not None,
                ]
            )
            != 1
        ):
            raise ValueError(
                "'ChalkClient.get_dataset' must be called with exactly one of 'dataset_name', 'dataset_id' or 'job_id'"
            )

        if revision_id is not None:
            response: DatasetResponse = self._get_dataset_from_job_id(
                job_id=revision_id,
                environment=environment,
                branch=None,
            )
        elif job_id is not None:
            response: DatasetResponse = self._get_dataset_from_job_id(
                job_id=job_id,
                environment=environment,
                branch=None,
            )
        elif dataset_id is not None:
            response: DatasetResponse = self._get_dataset_from_name_or_id(
                dataset_name_or_id=str(dataset_id), environment=environment, branch=None
            )
        elif dataset_name is not None:
            response: DatasetResponse = self._get_dataset_from_name_or_id(
                dataset_name_or_id=dataset_name, environment=environment, branch=None
            )
        else:
            raise ValueError(
                "'ChalkClient.get_dataset' must be called with exactly one of 'dataset_name', 'dataset_id' or 'job_id'"
            )
        if response.errors:
            raise ChalkCustomException(
                message=f"Failed to download dataset `{dataset_name or dataset_id or job_id}`",
                errors=response.errors,
            )
        return dataset_from_response(response, self)

    def create_dataset(
        self,
        input: QueryInput,
        dataset_name: Optional[str] = None,
        environment: Optional[EnvironmentId] = None,
        branch: Optional[Union[BranchId, ellipsis]] = ...,
        wait: bool = False,
        show_progress: bool | ellipsis = ...,
        timeout: float | timedelta | ellipsis | None = ...,
    ) -> DatasetImpl:
        output = _get_column_names(input)
        if len(output) == 0:
            raise ValueError("'input' must be specified.")

        optional_encoded_outputs = encode_outputs(output)
        optional_output_root_fqns = optional_encoded_outputs.string_outputs
        optional_output_expressions = optional_encoded_outputs.feature_expressions_base64

        context = OfflineQueryContext(environment=environment)

        if isinstance(input, str):
            query_input = OfflineQueryInputUri(
                parquet_uri=input,
                start_row=None,
                end_row=None,
            )
        else:
            # defaulting to uploading input as table if inputs are large
            if len(input) > 100:
                with ThreadPoolExecutor(thread_name_prefix="offline_query_upload_input") as upload_input_executor:
                    query_input = self._upload_offline_query_input(
                        [(input, None)],
                        context=context,
                        branch=branch,
                        executor=upload_input_executor,
                        num_shards=None,
                    )
            else:
                query_input = _to_offline_query_input(input, None)

        response = self._create_dataset_job(
            query_input=query_input,
            dataset_name=dataset_name,
            optional_output=optional_output_root_fqns,
            optional_output_expressions=optional_output_expressions,
            branch=branch,
            required_output=[],
            spine_sql_query=None,
            correlation_id=None,
            query_context=None,
            context=context,
            max_samples=None,
            recompute_features=True,  # always recompute
            sample_features=None,
            lower_bound=None,
            upper_bound=None,
            store_plan_stages=False,
            tags=None,
            required_resolver_tags=None,
            planner_options=None,
            run_asynchronously=False,
            explain=False,
            resources=None,
            env_overrides=None,
            enable_profiling=False,
            store_online=False,
            store_offline=False,
            override_target_image_tag=None,
            num_shards=None,
            num_workers=None,
            feature_for_lower_upper_bound=None,
            completion_deadline=None,
            max_retries=None,
            required_output_expressions=None,
        )

        initialized_dataset = dataset_from_response(response, self)

        revision = initialized_dataset.revisions[-1]
        assert isinstance(revision, DatasetRevisionImpl)
        # Storing timeout for when we call dataset revision methods that
        # require polling
        revision.timeout = timeout
        revision.show_progress = show_progress

        if not wait:
            return initialized_dataset

        revision.wait_for_completion(
            show_progress=show_progress if isinstance(show_progress, bool) else True,
            timeout=timeout,
            caller_method="offline_query",
        )
        initialized_dataset.is_finished = True
        return initialized_dataset

    def set_dataset_revision_metadata(
        self,
        environment: EnvironmentId,
        revision_id: str | uuid.UUID,
        metadata: Mapping[str, Any],
    ):
        response = self._request(
            method="POST",
            uri=f"/dataset/{revision_id}/metadata",
            response=SetDatasetRevisionMetadataResponse,
            environment_override=environment,
            json=SetDatasetRevisionMetadataRequest(metadata=metadata),
            preview_deployment_id=None,
            branch=None,
            metadata_request=False,
        )

        if response.errors:
            raise ChalkCustomException(
                message=f"Failed to set metadata '{metadata}' for dataset revision: `{revision_id}`",
                errors=response.errors,
            )

    def convert_revision_to_iceberg(
        self,
        environment: EnvironmentId,
        revision_id: str | uuid.UUID,
    ) -> DatasetIcebergConversionResponse:
        # A failed promotion is returned by the engine as a non-2xx response, which `_request`
        # turns into a raised exception before parsing — so a returned model is always a success.
        return self._request(
            method="POST",
            uri=f"/v1/dataset/{revision_id}/iceberg",
            response=DatasetIcebergConversionResponse,
            json=None,
            environment_override=environment,
            preview_deployment_id=None,
            branch=None,
            metadata_request=False,
        )

    def get_revision_iceberg_table(
        self,
        environment: EnvironmentId,
        revision_id: str | uuid.UUID,
    ) -> DatasetIcebergConversionResponse:
        return self._request(
            method="GET",
            uri=f"/v1/dataset/{revision_id}/iceberg",
            response=DatasetIcebergConversionResponse,
            json=None,
            environment_override=environment,
            preview_deployment_id=None,
            branch=None,
            metadata_request=False,
        )

    def delete_features(
        self,
        namespace: str,
        features: Optional[List[str]],
        tags: Optional[List[str]],
        primary_keys: List[str],
        environment: Optional[EnvironmentId] = None,
        branch: Optional[Union[BranchId, ellipsis]] = ...,
        retain_offline: bool = False,
        retain_online: bool = False,
    ) -> FeatureObservationDeletionResponse:
        if branch is ...:
            branch = self._branch
        if branch is not None:
            raise NotImplementedError(
                (
                    f"Feature deletion is not currently supported for branch deployments. Client is currently connected to the branch '{branch}'."
                    f"Please specify `branch=None`."
                )
            )
        _logger.debug(
            (
                f"Performing deletion in environment {environment if environment else 'default'} and namespace "
                f"{namespace} with targets that match the following criteria: features={features}, tags={tags}, "
                f"and primary_keys={primary_keys}"
            )
        )

        return self._request(
            method="DELETE",
            uri="/v1/features/rows",
            json=FeatureObservationDeletionRequest(
                namespace=namespace,
                features=features,
                tags=tags,
                primary_keys=primary_keys,
                retain_offline=retain_offline,
                retain_online=retain_online,
            ),
            response=FeatureObservationDeletionResponse,
            environment_override=environment,
            preview_deployment_id=None,
            branch=branch,
        )

    def drop_features(
        self,
        namespace: str,
        features: List[str],
        environment: Optional[EnvironmentId] = None,
        branch: Optional[Union[BranchId, ellipsis]] = ...,
        retain_offline: bool = False,
        retain_online: bool = False,
    ) -> FeatureDropResponse:
        if branch is ...:
            branch = self._branch
        if branch is not None:
            raise NotImplementedError(
                (
                    f"Feature dropping is not currently supported for branch deployments. Client is currently connected to the branch '{branch}'."
                    f"Please specify `branch=None`."
                )
            )
        _logger.debug(
            (
                f"Performing feature drop in environment {environment if environment else 'default'} and namespace "
                f"{namespace} for the following features:{features}."
            )
        )
        return self._request(
            method="DELETE",
            uri="/v1/features/columns",
            json=FeatureDropRequest(
                namespace=namespace,
                features=features,
                retain_offline=retain_offline,
                retain_online=retain_online,
            ),
            response=FeatureDropResponse,
            environment_override=environment,
            preview_deployment_id=None,
            branch=branch,
        )

    def trigger_resolver_run(
        self,
        resolver_fqn: str,
        environment: Optional[EnvironmentId] = None,
        preview_deployment_id: Optional[str] = None,
        branch: Optional[Union[BranchId, ellipsis]] = ...,
        upper_bound: datetime | str | None = None,
        lower_bound: datetime | str | None = None,
        store_online: bool = True,
        store_offline: bool = True,
        timestamping_mode: Literal["feature_time", "online_store_write_time"] = "feature_time",
        idempotency_key: Optional[str] = None,
        override_target_image_tag: str | None = None,
    ) -> ResolverRunResponse:
        if branch is ...:
            branch = self._branch

        if branch is not None:
            raise NotImplementedError(
                (
                    f"Triggering resolver runs is not currently supported for branch deployments."
                    f"Client is currently connected to the branch '{branch}'. Please specify `branch=None`."
                )
            )
        if preview_deployment_id is None:
            preview_deployment_id = self._preview_deployment_id
        _logger.debug(f"Triggering resolver {resolver_fqn} to run")

        lower_bound = _convert_datetime_param("lower_bound", lower_bound)
        upper_bound = _convert_datetime_param("upper_bound", upper_bound)

        return self._request(
            method="POST",
            uri="/v1/runs/trigger",
            json=TriggerResolverRunRequest(
                resolver_fqn=resolver_fqn,
                lower_bound=lower_bound and lower_bound.isoformat(),
                upper_bound=upper_bound and upper_bound.isoformat(),
                timestamping_mode=timestamping_mode,
                persistence_settings=PersistenceSettings(
                    persist_online_storage=store_online,
                    persist_offline_storage=store_offline,
                ),
                override_target_image_tag=override_target_image_tag,
                idempotency_key=idempotency_key,
            ),
            response=ResolverRunResponse,
            environment_override=environment,
            preview_deployment_id=preview_deployment_id,
            branch=branch,
        )

    def get_run_status(
        self,
        run_id: str,
        environment: Optional[EnvironmentId] = None,
        preview_deployment_id: Optional[str] = None,
        branch: Optional[Union[BranchId, ellipsis]] = ...,
    ) -> ResolverRunResponse:
        if branch is ...:
            branch = self._branch
        if branch is not None:
            raise NotImplementedError(
                (
                    f"Triggering resolver runs is not currently supported for branch deployments."
                    f"Client is currently connected to the branch '{branch}'. Please specify `branch=None`."
                )
            )
        response = self._request(
            method="GET",
            uri=f"/v1/runs/{run_id}",
            response=ResolverRunResponse,
            json=None,
            environment_override=environment,
            preview_deployment_id=preview_deployment_id,
            branch=branch,
        )

        return response

    def _create_and_await_offline_query_job(
        self,
        optional_output: List[str],
        required_output: List[str],
        optional_output_expressions: List[str],
        required_output_expressions: List[str],
        query_input: Optional[OfflineQueryInput],
        max_samples: Optional[int],
        dataset_name: Optional[str],
        branch: BranchId | None | ellipsis,
        context: OfflineQueryContext,
        output_id: bool,
        output_ts: Union[bool, str],
        preview_deployment_id: Optional[str],
        tags: Optional[List[str]],
        timeout: float | timedelta | ellipsis | None,
    ) -> pd.DataFrame:
        if branch is ...:
            branch = self._branch
        req = CreateOfflineQueryJobRequest(
            output=optional_output,
            output_expressions=optional_output_expressions,
            required_output=required_output,
            required_output_expressions=required_output_expressions,
            destination_format="PARQUET",
            input=query_input,
            max_samples=max_samples,
            dataset_name=dataset_name,
            branch=branch,
            recompute_features=True,
            tags=tags,
        )
        response = self._create_offline_query_job(
            request=req,
            context=context,
            preview_deployment_id=preview_deployment_id,
            branch=branch,
        )
        self._raise_if_200_with_errors(response=response)
        if timeout is None:
            deadline = None
        else:
            if timeout is ...:
                timeout = self.default_status_report_timeout
            if not isinstance(timeout, timedelta):
                timeout = timedelta(seconds=timeout)
            deadline = datetime.now() + timeout
        while deadline is None or datetime.now() < deadline:
            status = self.get_job_status_v4(
                request=DatasetJobStatusRequest(
                    job_id=str(response.job_id),
                    ignore_errors=False,
                    query_inputs=False,
                ),
                environment=context and context.environment,
                branch=branch,
            )
            if status.is_finished:
                break
            time.sleep(0.5)
        else:
            raise TimeoutError(
                "Offline query job did not complete before timeout. The job may have failed or may still be running."
            )
        if status.errors:
            raise ChalkBaseException(errors=status.errors)
        return load_dataset(
            uris=status.urls,
            output_features=[*optional_output, *required_output],
            version=DatasetVersion(status.version),
            output_id=output_id,
            output_ts=output_ts,
            columns=status.columns,
            return_type="pandas",
        )

    @overload
    def load_dataset(
        self,
        job_id: uuid.UUID,
        outputs: Sequence[str] | None,
        output_id: bool,
        output_ts: bool | str,
        context: Optional[OfflineQueryContext],
        branch: Optional[BranchId],
        ignore_errors: bool,
        query_inputs: bool,
        return_type: Literal["polars_dataframe"],
        skip_failed_shards: bool = False,
    ) -> pl.DataFrame: ...

    @overload
    def load_dataset(
        self,
        job_id: uuid.UUID,
        outputs: Sequence[str] | None,
        output_id: bool,
        output_ts: bool | str,
        context: Optional[OfflineQueryContext],
        branch: Optional[BranchId],
        ignore_errors: bool,
        query_inputs: bool,
        return_type: Literal["polars_lazyframe"],
        skip_failed_shards: bool = False,
    ) -> pl.LazyFrame: ...

    @overload
    def load_dataset(
        self,
        job_id: uuid.UUID,
        outputs: Sequence[str] | None,
        output_id: bool,
        output_ts: bool | str,
        context: Optional[OfflineQueryContext],
        branch: Optional[BranchId],
        ignore_errors: bool,
        query_inputs: bool,
        return_type: Literal["pandas"],
        skip_failed_shards: bool = False,
    ) -> pd.DataFrame: ...

    @overload
    def load_dataset(
        self,
        job_id: uuid.UUID,
        outputs: Sequence[str] | None,
        output_id: bool,
        output_ts: bool | str,
        context: Optional[OfflineQueryContext],
        branch: Optional[BranchId],
        ignore_errors: bool,
        query_inputs: bool,
        return_type: Literal["pyarrow"],
        skip_failed_shards: bool = False,
    ) -> pa.Table: ...

    def load_dataset(
        self,
        job_id: uuid.UUID,
        outputs: Sequence[str] | None,
        output_id: bool,
        output_ts: bool | str,
        context: Optional[OfflineQueryContext],
        branch: Optional[BranchId],
        ignore_errors: bool,
        query_inputs: bool,
        return_type: Literal["polars_dataframe", "polars_lazyframe", "pandas", "pyarrow"],
        skip_failed_shards: bool = False,
    ) -> pa.Table | pl.LazyFrame | pl.DataFrame | pd.DataFrame:
        status = self.get_job_status_v4(
            request=DatasetJobStatusRequest(
                job_id=str(job_id),
                ignore_errors=ignore_errors,
                query_inputs=query_inputs,
                skip_failed_shards=skip_failed_shards,
            ),
            environment=context and context.environment,
            branch=branch,
        )
        return load_dataset(
            uris=status.urls,
            output_features=outputs,
            return_type=return_type,
            version=DatasetVersion(status.version),
            columns=status.columns,
            output_id=output_id,
            output_ts=output_ts,
        )

    def load_schema(
        self,
        job_id: uuid.UUID,
        context: OfflineQueryContext,
        branch: Optional[BranchId],
        ignore_errors: bool,
    ) -> pa.Schema:
        status = self.get_job_status_v4(
            request=DatasetJobStatusRequest(
                job_id=str(job_id),
                ignore_errors=ignore_errors,
                query_inputs=False,
            ),
            environment=context and context.environment,
            branch=branch,
        )
        return load_schema(status.urls)

    def recompute_dataset(
        self,
        dataset_name: Optional[str],
        revision_id: uuid.UUID,
        features: List[Union[str, Any]] | None,
        branch: BranchId | None,
        environment: Optional[EnvironmentId],
        num_shards: int,
        correlation_id: str | None = None,
        wait: bool = False,
        show_progress: bool | ellipsis = ...,
        store_plan_stages: bool = False,
        explain: bool = False,
        tags: Optional[List[str]] = None,
        required_resolver_tags: Optional[List[str]] = None,
        planner_options: Optional[Mapping[str, Union[str, int, bool]]] = None,
        run_asynchronously: bool = False,
        timeout: float | timedelta | ellipsis | None = ...,
    ) -> DatasetImpl:
        encoded_outputs = encode_outputs((features or []))
        output_root_fqns = encoded_outputs.string_outputs
        output_expressions = encoded_outputs.feature_expressions_base64
        req = CreateOfflineQueryJobRequest(
            output=output_root_fqns,
            output_expressions=output_expressions,
            required_output=[],
            destination_format="PARQUET",
            # server will understand that we have num_shards
            input=(
                UploadedParquetShardedOfflineQueryInput(
                    filenames=tuple("" for _ in range(num_shards)),
                    version=OfflineQueryGivensVersion.SINGLE_TS_COL_NAME_WITH_URI_PREFIX,
                )
                if run_asynchronously
                else None
            ),
            dataset_name=dataset_name,
            branch=branch,
            recompute_features=output_root_fqns if len(output_root_fqns) > 0 else True,
            store_plan_stages=store_plan_stages,
            correlation_id=correlation_id,
            explain=explain,
            tags=tags,
            required_resolver_tags=required_resolver_tags,
            use_multiple_computers=run_asynchronously,
            planner_options=planner_options,
            recompute_request_revision_id=str(revision_id),
        )
        response = self._create_dataset_request(
            request=req,
            context=OfflineQueryContext(environment=environment),
            preview_deployment_id=None,
            branch=branch,
        )
        self._raise_if_200_with_non_resolver_errors(response=response)

        initialized_dataset = dataset_from_response(response, self)

        revision = initialized_dataset.revisions[-1]
        assert isinstance(revision, DatasetRevisionImpl)
        # Storing timeout for when we call dataset revision methods that
        # require polling
        revision.timeout = timeout
        revision.show_progress = show_progress

        if not wait:
            return initialized_dataset

        revision.wait_for_completion(
            show_progress=show_progress if isinstance(show_progress, bool) else True,
            timeout=timeout,
            caller_method="recompute",
        )
        initialized_dataset.is_finished = True
        return initialized_dataset

    def _upload_offline_query_input(
        self,
        offline_query_inputs: Sequence[tuple[QueryInput, QueryInputTime]],
        context: OfflineQueryContext,
        branch: BranchId | ellipsis | None,
        executor: ThreadPoolExecutor,
        num_shards: int | None = None,
    ) -> UploadedParquetShardedOfflineQueryInput:
        tables = _offline_query_inputs_to_parquet(offline_query_inputs)
        if num_shards is not None:
            if len(tables) != 1:
                raise ValueError(
                    f"The inputs for this query have already been partitioned into {len(tables)} shards. "
                    + f"The number of shards explicitly specified ({num_shards}) will be ignored."
                )
            elif num_shards > tables[0].num_rows:
                raise ValueError(
                    f"The number of shards ({num_shards}) is greater than the number of rows in the input data ({tables[0].num_rows}). "
                    + "Please specify a smaller number of shards."
                )
            else:
                tables = chunk_table(tables[0], num_shards)
        num_partitions = num_shards or len(offline_query_inputs)
        url_response = self._get_offline_query_input_upload_url(
            num_partitions=num_partitions,
            context=context,
            branch=branch,
        )
        if len(tables) != len(url_response.urls):
            raise ValueError(
                f"The number of signed upload URLs is {len(url_response.urls)}; the number of input partitions ({num_partitions}) must be equal. "
            )

        futs: List[Future[None]] = []
        for annotated_url, table in zip(url_response.urls, tables):
            futs.append(
                executor.submit(
                    _upload_table_parquet,
                    table,
                    annotated_url.signed_url,
                )
            )
        for fut in futs:
            fut.result()
        return UploadedParquetShardedOfflineQueryInput(
            filenames=tuple(annotated_url.filename for annotated_url in url_response.urls),
            version=OfflineQueryGivensVersion.SINGLE_TS_COL_NAME_WITH_URI_PREFIX,
        )

    def _get_offline_query_input_upload_url(
        self,
        num_partitions: int,
        context: OfflineQueryContext,
        branch: BranchId | ellipsis | None,
    ) -> OfflineQueryParquetUploadURLResponse:
        response = self._request(
            method="GET",
            uri=f"/v1/offline_query_parquet_upload_url/{num_partitions}",
            json=None,
            response=OfflineQueryParquetUploadURLResponse,
            environment_override=context.environment,
            preview_deployment_id=None,
            branch=branch,
            metadata_request=True,
        )
        self._raise_if_200_with_errors(response=response)
        return response

    def _create_dataset_job(
        self,
        optional_output: List[str],
        required_output: List[str],
        query_input: Union[
            Tuple[OfflineQueryInput, ...],
            Optional[OfflineQueryInput],
            UploadedParquetShardedOfflineQueryInput,
            OfflineQueryInputUri,
            OfflineQueryInputSql,
            OfflineQueryInputDataFramePlan,
        ],
        max_samples: Optional[int],
        dataset_name: Optional[str],
        branch: BranchId | ellipsis | None,
        context: OfflineQueryContext,
        correlation_id: Optional[str] = None,
        query_context: ContextJsonDict | None = None,
        recompute_features: Union[bool, List[FeatureReference]] = False,
        sample_features: Optional[List[FeatureReference]] = None,
        lower_bound: datetime | timedelta | None = None,
        upper_bound: datetime | timedelta | None = None,
        lower_bound_inserted_at: datetime | timedelta | None = None,
        upper_bound_inserted_at: datetime | timedelta | None = None,
        store_plan_stages: bool = False,
        explain: bool = False,
        tags: Optional[List[str]] = None,
        required_resolver_tags: Optional[List[str]] = None,
        planner_options: Optional[Mapping[str, Union[str, int, bool]]] = None,
        run_asynchronously: bool = False,
        spine_sql_query: str | None = None,
        resources: ResourceRequests | None = None,
        env_overrides: Optional[Dict[str, str]] = None,
        enable_profiling: bool = False,
        store_online: bool = False,
        store_offline: bool = False,
        override_target_image_tag: Optional[str] = None,
        num_shards: int | None = None,
        num_workers: int | None = None,
        feature_for_lower_upper_bound: Optional[str] = None,
        completion_deadline: Union[timedelta, OfflineQueryDeadlineOptions, None] = None,
        max_retries: int | None = None,
        optional_output_expressions: Optional[List[str]] = None,
        required_output_expressions: Optional[List[str]] = None,
        use_job_queue: bool = False,
        query_name: str | None = None,
        query_name_version: str | None = None,
        use_metaplanner: bool | None = False,
        unload_resolvers: list[dict[str, Any]] | None = None,
        write_to: str | None = None,
        namespace_filters: Mapping[str, NamespaceFilter] | None = None,
    ) -> DatasetResponse:
        if not (
            isinstance(recompute_features, list)
            or isinstance(recompute_features, bool)  # pyright: ignore[reportUnnecessaryIsInstance]
        ):
            raise ValueError("The value for 'recompute_features' must be either a bool for a list of features.")
        if sample_features is not None and not isinstance(
            sample_features, list
        ):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise ValueError("The value for 'sample_features' must be a list of features.")
        if isinstance(recompute_features, list):
            recompute_features = [
                unwrap_feature(f).fqn if isinstance(f, FeatureWrapper) else f for f in recompute_features
            ]
        if isinstance(sample_features, list):
            sample_features = [unwrap_feature(f).fqn if isinstance(f, FeatureWrapper) else f for f in sample_features]
        if isinstance(recompute_features, list) and isinstance(sample_features, list):
            intersection = set(recompute_features) & set(sample_features)
            if len(intersection) > 0:
                raise ValueError(
                    "Features in 'recompute_features' and 'sample_features' arguments must not overlap. "
                    + f"Intersection as specified is {sorted(list(intersection))}"
                )

        def process_bound(bound: datetime | timedelta | None) -> str | None:
            if isinstance(bound, datetime):
                if bound.tzinfo is None:
                    bound = bound.astimezone()
                return bound.isoformat()
            if isinstance(bound, timedelta):
                return TIMEDELTA_PREFIX + timedelta_to_duration(bound)
            return None

        lower_bound_str = process_bound(lower_bound)
        upper_bound_str = process_bound(upper_bound)
        lower_bound_inserted_at_str = process_bound(lower_bound_inserted_at)
        upper_bound_inserted_at_str = process_bound(upper_bound_inserted_at)
        if branch is ...:
            branch = self._branch

        retyped_completion_deadline: Union[None, str, OfflineQueryDeadlineOptions] = None
        if isinstance(completion_deadline, OfflineQueryDeadlineOptions):
            retyped_completion_deadline = completion_deadline.with_chalk_durations()
        elif isinstance(completion_deadline, timedelta):
            retyped_completion_deadline = timedelta_to_duration(completion_deadline)

        req = CreateOfflineQueryJobRequest(
            output=optional_output,
            output_expressions=optional_output_expressions or [],
            required_output=required_output,
            required_output_expressions=required_output_expressions or [],
            destination_format="PARQUET",
            input=query_input,
            max_samples=max_samples,
            dataset_name=dataset_name,
            branch=branch,
            recompute_features=recompute_features,
            sample_features=sample_features,
            observed_at_lower_bound=lower_bound_str,
            observed_at_upper_bound=upper_bound_str,
            inserted_at_lower_bound=lower_bound_inserted_at_str,
            inserted_at_upper_bound=upper_bound_inserted_at_str,
            namespace_filters=namespace_filters,
            store_plan_stages=store_plan_stages,
            correlation_id=correlation_id,
            query_context=query_context,
            explain=explain,
            tags=tags,
            required_resolver_tags=required_resolver_tags,
            planner_options=planner_options,
            use_multiple_computers=run_asynchronously,
            spine_sql_query=spine_sql_query,
            resources=resources,
            env_overrides=env_overrides,
            enable_profiling=enable_profiling,
            store_online=store_online,
            store_offline=store_offline,
            override_target_image_tag=override_target_image_tag,
            num_shards=num_shards,
            num_workers=num_workers,
            feature_for_lower_upper_bound=feature_for_lower_upper_bound,
            completion_deadline=retyped_completion_deadline,
            max_retries=max_retries,
            use_job_queue=use_job_queue,
            overlay_graph=_get_overlay_graph_b64(),
            query_name=query_name,
            query_name_version=query_name_version,
            use_metaplanner=use_metaplanner,
            unload_resolvers=unload_resolvers,
            write_to=OfflineQueryWriteTo(uri=write_to) if write_to is not None else None,
        )

        response = self._create_dataset_request(
            request=req,
            context=context,
            preview_deployment_id=None,
            branch=branch,
        )
        self._raise_if_200_with_non_resolver_errors(response=response)
        return response

    def compute_resolver_output(
        self,
        input: Union[Mapping[Union[str, Feature], Any], pl.DataFrame, pd.DataFrame, DataFrame],
        input_times: List[datetime],
        resolver: str,
        context: Optional[OfflineQueryContext] = None,
        preview_deployment_id: Optional[str] = None,
        branch: BranchId | None | ellipsis = ...,
        timeout: timedelta | float | ellipsis | None = ...,
    ) -> pl.DataFrame:
        if context is None:
            context = OfflineQueryContext()
        query_input = _to_offline_query_input(input, input_times)
        request = ComputeResolverOutputRequest(input=query_input, resolver_fqn=resolver)
        response = self._request(
            method="POST",
            uri="/v1/compute_resolver_output",
            json=request,
            response=ComputeResolverOutputResponse,
            environment_override=context.environment,
            preview_deployment_id=preview_deployment_id,
            branch=branch,
        )
        self._raise_if_200_with_errors(response=response)

        if timeout is None:
            deadline = None
        else:
            if timeout is ...:
                timeout = self.default_status_report_timeout
            if not isinstance(timeout, timedelta):
                timeout = timedelta(seconds=timeout)
            deadline = datetime.now() + timeout
        while deadline is None or datetime.now() < deadline:
            status = self._get_compute_job_status(
                job_id=response.job_id,
                context=context,
                preview_deployment_id=preview_deployment_id,
                branch=branch,
                timeout=None if timeout is None else timeout.total_seconds(),
            )
            if status.is_finished:
                break
            time.sleep(0.5)
        else:
            raise TimeoutError(
                f"Computing outputs for resolver {resolver} did not finish before the timeout. The job may still be running or may have failed."
            )

        return load_dataset(
            uris=status.urls,
            version=status.version,
            executor=None,
            columns=status.columns,
            return_type="polars_dataframe",
        )

    def create_branch(
        self,
        branch_name: str,
        create_only: bool = False,
        switch: bool = True,
        source_deployment_id: Optional[str] = None,
        environment: Optional[EnvironmentId] = None,
    ) -> BranchDeployResponse:
        available_branches = self.get_branches()
        if branch_name in available_branches and create_only:
            raise RuntimeError(
                (
                    f"The branch `{branch_name}` already exists."
                    f" To connect your client to an existing branch, specify the 'branch' parameter when "
                    f"creating a ChalkClient. Available branches are: {available_branches}"
                )
            )

        request = BranchDeployRequest(
            branch_name=branch_name,
            create_only=create_only,
            source_deployment_id=source_deployment_id,
        )
        try:
            resp = self._request(
                method="POST",
                uri=f"/v1/branches/{branch_name}/source",
                response=BranchDeployResponse,
                json=request,
                branch=...,
                environment_override=environment,
                preview_deployment_id=None,
            )
        except ChalkBaseException as e:
            raise ChalkCustomException.from_base(e, f"Failed to deploy branch `{branch_name}`.")

        if notebook.is_notebook():
            self._display_branch_creation_response(resp)

            if switch:
                self.set_branch(branch_name)
            else:
                self._display_button_to_change_branch(branch_name)
        return resp

    def _display_branch_creation_response(self, resp: BranchDeployResponse):
        from IPython.display import display_markdown

        if resp.new_branch_created:
            prefix = "Created new "
        else:
            prefix = "Deployed "
        text = f"{prefix} branch `{resp.branch_name}` with source from deployment `{resp.source_deployment_id}`."
        display_markdown(text, raw=True)

    def _display_button_to_change_branch(self, branch_name: str):
        if not notebook.is_notebook():
            return
        if not notebook.notebook_supports_ipywidgets():
            print(f'Call client.set_branch("{branch_name}") to switch this client to the new branch.')
            return
        try:
            from IPython.core.display_functions import display
            from ipywidgets import widgets

            layout = widgets.Layout(width="auto")
            button0 = widgets.Button(
                description=f"Set current branch to '{branch_name}'",
                tooltip=f'Equivalent to client.set_branch("{branch_name}")',
                layout=layout,
            )
            output0 = widgets.Output()
            display(button0, output0)

            def on_button_clicked0(_):
                with output0:
                    old_branch = self._branch
                    self._branch = branch_name
                    old_branch_text = ""
                    if old_branch is not None:
                        old_branch_text = f" from `{old_branch}`"
                    from IPython.display import display_markdown

                    display_markdown(
                        f"Set branch for Chalk client{old_branch_text} to `{branch_name}`.",
                        raw=True,
                    )

            button0.on_click(on_button_clicked0)
        except Exception:
            pass

    def get_or_create_branch(
        self,
        branch_name: str,
        source_branch_name: Optional[str] = None,
        source_deployment_id: Optional[str] = None,
    ):
        available_branches = self.get_branches()

        if source_branch_name is not None and source_deployment_id is not None:
            raise RuntimeError(
                "Both 'source_branch_name' and 'source_deployment_id' cannot be specified at the same time."
            )

        if branch_name in available_branches:
            print(
                (
                    f"Branch {branch_name} already exists. Client is being updated to point to that branch, "
                    "but a new deployment is not being created."
                )
            )

        else:
            try:
                from rich.console import Console

                console = Console()
                with _console_status_or_static_line(console, f"Creating branch {branch_name!r}"):
                    resp = self._grpc_client._create_branch(  # type: ignore
                        branch_name=branch_name,
                        source_branch_name=source_branch_name,
                        source_deployment_id=source_deployment_id,
                    )
                if resp.branch_already_exists:
                    print(
                        (
                            f"Created a new branch deployment on `{branch_name}`, but `{branch_name}` already existed. "
                            "It is possible someone recently created this branch."
                        )
                    )

                if resp.errors:
                    raise ChalkBaseException(errors=resp.errors)

            except ChalkBaseException as e:
                raise ChalkCustomException.from_base(e, f"Failed to deploy branch `{branch_name}`.")

        self.set_branch(branch_name)

    def _get_compute_job_status(
        self,
        job_id: str,
        context: OfflineQueryContext,
        preview_deployment_id: str | None | ellipsis,
        branch: BranchId | None | ellipsis,
        timeout: float | None | ellipsis,
    ) -> GetOfflineQueryJobResponse:
        return self._request(
            method="GET",
            uri=f"/v1/compute_resolver_output/{job_id}",
            response=GetOfflineQueryJobResponse,
            json=None,
            environment_override=context.environment,
            preview_deployment_id=preview_deployment_id,
            branch=branch,
            timeout=timeout,
        )

    def _create_dataset_request(
        self,
        request: CreateOfflineQueryJobRequest,
        context: OfflineQueryContext,
        preview_deployment_id: str | None,
        branch: BranchId | None | ellipsis,
    ) -> DatasetResponse:
        response = self._request(
            method="POST",
            uri="/v4/offline_query",
            json=request,
            response=DatasetResponse,
            environment_override=context.environment,
            preview_deployment_id=preview_deployment_id,
            branch=branch,
            # all offline query requests should be routed through api server
            metadata_request=True,
        )
        return response

    def _create_offline_query_job(
        self,
        request: CreateOfflineQueryJobRequest,
        context: OfflineQueryContext,
        preview_deployment_id: Optional[str],
        branch: Optional[BranchId] = None,
    ):
        response = self._request(
            method="POST",
            uri="/v2/offline_query",
            json=request,
            response=CreateOfflineQueryJobResponse,
            environment_override=context.environment,
            preview_deployment_id=preview_deployment_id,
            branch=branch,
        )
        return response

    def get_job_status_v4(
        self,
        request: DatasetJobStatusRequest,
        environment: Optional[EnvironmentId],
        branch: Optional[BranchId],
    ) -> GetOfflineQueryJobResponse:
        return retry_call(
            lambda: self._request(
                method="POST",
                uri="/v4/offline_query/status",
                response=GetOfflineQueryJobResponse,
                environment_override=environment,
                json=request,
                preview_deployment_id=None,
                branch=branch,
            ),
            attempts=5,
            retry_if=_is_retryable_offline_query_status_exception,
            wait=wait_exponential_jitter(),
        )

    def get_revision_summary(
        self,
        revision_id: str,
        environment: Optional[EnvironmentId],
    ) -> DatasetRevisionSummaryResponse:
        return self._request(
            method="GET",
            uri=f"/v4/offline_query/{revision_id}/summary",
            response=DatasetRevisionSummaryResponse,
            environment_override=environment,
            json=None,
            preview_deployment_id=None,
            branch=None,
        )

    def get_revision_preview(
        self,
        revision_id: str,
        environment: Optional[EnvironmentId],
    ) -> DatasetRevisionPreviewResponse:
        return self._request(
            method="GET",
            uri=f"/v4/offline_query/{revision_id}/preview",
            response=DatasetRevisionPreviewResponse,
            environment_override=environment,
            json=None,
            preview_deployment_id=None,
            branch=None,
        )

    def _get_dataset_from_name_or_id(
        self,
        *,
        dataset_name_or_id: str,
        environment: Optional[EnvironmentId],
        branch: Optional[BranchId],
    ) -> DatasetResponse:
        return self._request(
            method="GET",
            uri=f"/v3/offline_query/{dataset_name_or_id}",
            response=DatasetResponse,
            environment_override=environment,
            json=None,
            preview_deployment_id=None,
            branch=branch,
        )

    def _get_dataset_from_job_id(
        self,
        *,
        job_id: str | uuid.UUID,
        environment: Optional[EnvironmentId],
        branch: Optional[BranchId],
        timeout: float | None | ellipsis = ...,
    ) -> DatasetResponse:
        return self._request(
            method="GET",
            uri=f"/v4/offline_query/{job_id}",
            response=DatasetResponse,
            environment_override=environment,
            json=None,
            preview_deployment_id=None,
            branch=branch,
            timeout=timeout,
        )

    def get_anonymous_dataset(
        self,
        revision_id: str,
        environment: Optional[EnvironmentId],
        branch: Optional[BranchId],
    ) -> DatasetImpl:
        try:
            response = self._get_dataset_from_job_id(
                job_id=revision_id,
                environment=environment,
                branch=branch,
            )
        except ChalkBaseException as e:
            raise ChalkCustomException.from_base(
                e,
                message=f"Failed to get dataset for revision id '{revision_id}'.",
            )

        return dataset_from_response(response, self)

    def get_batch_report(
        self,
        operation_id: uuid.UUID,
        environment_id: EnvironmentId,
        computer_id: int,
        timeout: float | None | ellipsis = ...,
    ) -> Optional[BatchReport]:
        if computer_id == 0:
            uri = f"/v4/offline_query/{operation_id}/status"
        else:
            uri = f"/v4/offline_query/{operation_id}/status/{computer_id}"
        try:
            response = self._request(
                method="GET",
                uri=uri,
                response=BatchReportResponse,
                json=None,
                metadata_request=True,
                environment_override=environment_id,
                preview_deployment_id=None,
                branch=None,  # request should always go to api server
                timeout=timeout,
            )
        except Exception:
            return None

        return response.report

    def get_resolver_replay(
        self,
        environment_id: EnvironmentId,
        revision_id: uuid.UUID,
        resolver_fqn: str,
        branch: Optional[BranchId],
        timeout: float | timedelta | ellipsis | None,
    ) -> ResolverReplayResponse:
        if timeout is None:
            deadline = None
        else:
            if timeout is ...:
                timeout = self.default_status_report_timeout
            if not isinstance(timeout, timedelta):
                timeout = timedelta(seconds=timeout)
            deadline = datetime.now() + timeout
        while deadline is None or datetime.now() < deadline:
            status = self.get_job_status_v4(
                request=DatasetJobStatusRequest(
                    job_id=str(revision_id),
                    ignore_errors=False,
                    query_inputs=False,
                ),
                environment=environment_id,
                branch=branch,
            )
            if status.is_finished:
                break
            time.sleep(0.5)
        else:
            raise TimeoutError("Resolver replay timed out. The job may still be running or may have failed.")
        return self._request(
            method="GET",
            uri=f"/v4/resolver_replay/{revision_id}/{resolver_fqn}",
            response=ResolverReplayResponse,
            json=None,
            preview_deployment_id=None,
            environment_override=environment_id,
            branch=branch,
        )

    def await_operation_completion(
        self,
        operation_id: uuid.UUID,
        environment_id: EnvironmentId,
        show_progress: bool,
        caller_method: Optional[str],
        num_shards: int,
        timeout: float | timedelta | ellipsis | None,
        raise_on_dataset_failure: bool,
        branch: Optional[BranchId] = None,
    ):
        if timeout is ...:
            timeout = self.default_status_report_timeout

        latest_status: GetOfflineQueryJobResponse | None = None
        latest_num_shards = num_shards

        def is_operation_finished() -> bool:
            nonlocal latest_status
            status = self.get_job_status_v4(
                request=DatasetJobStatusRequest(
                    job_id=str(operation_id),
                    query_inputs=False,
                ),
                environment=environment_id,
                branch=branch,
            )
            latest_status = status
            return status.is_finished

        def get_num_shards() -> int | None:
            nonlocal latest_num_shards
            dataset = self._get_dataset_from_job_id(
                job_id=operation_id,
                environment=environment_id,
                branch=branch,
            )
            if not dataset.revisions:
                return None
            refreshed_num_shards = dataset.revisions[-1].num_partitions
            if refreshed_num_shards is not None and refreshed_num_shards > 0:
                latest_num_shards = refreshed_num_shards
            return refreshed_num_shards

        progress_service = ProgressService(
            operation_id=operation_id,
            client=self,
            caller_method=caller_method,
            environment_id=environment_id,
            num_shards=num_shards,
            show_progress=show_progress,
            is_operation_finished=is_operation_finished,
            get_num_shards=get_num_shards,
            did_operation_succeed=lambda: latest_status is not None and not latest_status.errors,
        )
        reports_by_shard = progress_service.await_operation(
            must_fail_on_resolver_error=raise_on_dataset_failure,
            timeout=timeout,
        )

        # A mocked ProgressService may not invoke the status callback. In production, returning
        # from await_operation always means the parent status was terminal.
        if latest_status is None or not latest_status.errors or not raise_on_dataset_failure:
            return

        enrichment_deadline = time.monotonic() + 5
        try:
            final_num_shards = self._get_final_num_shards_for_failure(
                operation_id=operation_id,
                environment_id=environment_id,
                branch=branch,
                deadline=enrichment_deadline,
            )
        except Exception as exc:
            _logger.debug("Unable to get final offline query shard count: %s", exc)
            final_num_shards = None

        cached_reports = reports_by_shard if isinstance(reports_by_shard, dict) else {}
        effective_num_shards = final_num_shards or max(latest_num_shards, len(cached_reports))
        detailed_reports = self._collect_final_batch_reports(
            operation_id=operation_id,
            environment_id=environment_id,
            num_shards=effective_num_shards,
            reports_by_shard=cached_reports,
            deadline=enrichment_deadline,
        )
        detailed_errors: list[ChalkError] = []
        trace_id: str | None = None
        for shard_id in sorted(detailed_reports):
            report = detailed_reports[shard_id]
            report_errors = report.all_errors or ([report.error] if report.error is not None else [])
            for error in report_errors:
                if error not in detailed_errors:
                    detailed_errors.append(error)
            if trace_id is None:
                trace_id = (report.operation_metadata or {}).get(CHALK_TRACE_ID_KEY)

        if detailed_errors:
            raise ChalkBaseException(trace_id=trace_id, errors=detailed_errors)
        raise ChalkBaseException(errors=latest_status.errors)

    def _get_final_num_shards_for_failure(
        self,
        *,
        operation_id: uuid.UUID,
        environment_id: EnvironmentId,
        branch: Optional[BranchId],
        deadline: float,
    ) -> int | None:
        timeout = max(0.0, deadline - time.monotonic())
        if timeout <= 0:
            return None
        dataset = self._get_dataset_from_job_id(
            job_id=operation_id,
            environment=environment_id,
            branch=branch,
            timeout=timeout,
        )
        if not dataset.revisions:
            return None
        final_num_shards = dataset.revisions[-1].num_partitions
        return final_num_shards if final_num_shards is not None and final_num_shards > 0 else None

    def _collect_final_batch_reports(
        self,
        *,
        operation_id: uuid.UUID,
        environment_id: EnvironmentId,
        num_shards: int,
        reports_by_shard: Mapping[int, BatchReport],
        deadline: float | None = None,
    ) -> dict[int, BatchReport]:
        """Best-effort final report sweep used only to preserve detailed failure errors."""
        collected = dict(reports_by_shard)
        if deadline is None:
            deadline = time.monotonic() + 5

        def remaining_budget() -> float:
            return max(0.0, deadline - time.monotonic())

        def report_needs_refresh(shard_id: int) -> bool:
            report = collected.get(shard_id)
            if report is None:
                return True
            return report.status != BatchOpStatus.COMPLETED and not (
                report.status == BatchOpStatus.FAILED and (report.all_errors or report.error)
            )

        while True:
            missing = [shard_id for shard_id in range(num_shards) if report_needs_refresh(shard_id)]
            if not missing or time.monotonic() >= deadline:
                return collected

            executor = ThreadPoolExecutor(max_workers=min(8, len(missing)))
            try:
                futures = {
                    shard_id: executor.submit(
                        self.get_batch_report,
                        operation_id,
                        environment_id,
                        shard_id,
                        timeout=remaining_budget(),
                    )
                    for shard_id in missing
                }
                for shard_id, future in futures.items():
                    remaining = remaining_budget()
                    if remaining <= 0:
                        return collected
                    try:
                        report = future.result(timeout=remaining)
                    except FutureTimeoutError:
                        _logger.debug("Timed out getting final batch report for shard %s", shard_id)
                        return collected
                    except Exception as exc:
                        _logger.debug("Unable to get final batch report for shard %s: %s", shard_id, exc)
                        continue
                    if report is not None:
                        collected[shard_id] = report
            finally:
                executor.shutdown(wait=False, cancel_futures=True)

            if any(report_needs_refresh(shard_id) for shard_id in range(num_shards)):
                time.sleep(min(0.25, remaining_budget()))

    def _get_upsert_graph_gql_from_branch(
        self,
        branch: Union[BranchId, ellipsis, None] = ...,
        environment: Optional[EnvironmentId] = None,
    ) -> dict:
        if branch is ...:
            branch = self._branch
        if branch is None:
            raise RuntimeError(
                "No branch specified or set in client. This method only works for branch deployments. Please specify `branch=<branch_name>`"
            )
        available_branches = self.get_branches()
        if branch not in available_branches:
            raise RuntimeError(
                (
                    f"The branch `{branch}` does not exist. "
                    f"Available branches are: {available_branches}. "
                    f"To create a branch, use `ChalkClient.create_branch(...)`"
                )
            )
        result = self._request(
            method="GET",
            uri=f"/v1/branch/{branch}/graph_gql",
            environment_override=environment,
            branch=branch,
            response=None,  # get the JSON
            preview_deployment_id=None,
            json=None,
        )
        try:
            return result.json()
        except requests.exceptions.JSONDecodeError as e:
            result.raise_for_status()
            raise ValueError(f"Unexpected response when getting branch: {result.status_code} {result.text}") from e

    def reset_branch(self, branch: BranchIdParam = ..., environment: Optional[EnvironmentId] = None):
        if branch is ...:
            branch = self._branch
        if branch is None:
            raise RuntimeError(
                "No branch specified or set in client. This method only works for branch deployments. Please specify `branch=<branch_name>`"
            )
        available_branches = self.get_branches()
        if branch not in available_branches:
            raise RuntimeError(
                (
                    f"The branch `{branch}` does not exist. "
                    f"Available branches are: {available_branches}. "
                    f"To create a branch, use `ChalkClient.create_branch(...)`"
                )
            )
        self._request(
            method="POST",
            uri=f"/v1/branch/{branch}/reset",
            environment_override=environment,
            branch=branch,
            response=None,
            preview_deployment_id=None,
            json=None,
        )

    def branch_state(
        self,
        branch: Union[BranchId, ellipsis, None] = ...,
        environment: Optional[EnvironmentId] = None,
    ) -> BranchGraphSummary:
        if branch is ...:
            branch = self._branch
        if branch is None:
            raise RuntimeError(
                "No branch specified or set in client. This method only works for branch deployments. Please specify `branch=<branch_name>`"
            )
        available_branches = self.get_branches()
        if branch not in available_branches:
            raise RuntimeError(
                (
                    f"The branch `{branch}` does not exist. "
                    f"Available branches are: {available_branches}. "
                    f"To create a branch, use `ChalkClient.create_branch(...)`"
                )
            )
        result = self._request(
            method="GET",
            uri=f"/v1/branch/{branch}/graph_state",
            environment_override=environment,
            branch=branch,
            response=None,  # get the JSON
            preview_deployment_id=None,
            json=None,
        )
        try:
            resp_json = result.json()
        except requests.exceptions.JSONDecodeError as e:
            result.raise_for_status()
            raise RuntimeError(
                f"Unexpected result when getting branch state: {result.status_code} {result.text}"
            ) from e
        return BranchGraphSummary.from_dict(resp_json)  # type: ignore

    def test_dqm(
        self,
        query_id: Union[str, uuid.UUID],
        *,
        input_checks: Collection[Union[str, DataQualityCheck]] = (),
        output_checks: Collection[Union[str, DataQualityCheck]] = (),
        environment: Optional[EnvironmentId] = None,
        branch: Union[BranchId, ellipsis, None] = ...,
        timeout: Union[float, ellipsis, None] = ...,
    ) -> DataQualityTestResponse:
        stage, checks = resolve_test_stage(input=input_checks, output=output_checks)
        request = DataQualityTestRequest(
            query_id=str(query_id),
            stage=stage.value,
            # Built from `to_assertion()` rather than from hand-picked attributes: it is the
            # one definition of an assertion's wire shape, shared with the specs a scheduled
            # query ships, so a test run cannot describe a check differently from the way a
            # real run describes it -- and a field added there travels without an edit here.
            assertions=[DataQualityTestAssertion(**check.to_assertion()) for check in checks],
        )
        return self._request(
            method="POST",
            uri="/v1/dqm/test",
            json=request,
            response=DataQualityTestResponse,
            environment_override=environment,
            preview_deployment_id=None,
            branch=branch,
            # Data plane: the check is a real query over the table the previous run wrote, so
            # it runs on the engine rather than the metadata plane.
            metadata_request=False,
            # A check aggregates the whole table, so on a large output it can outlast a
            # request timeout that is fine for an online query. Exposed so a caller can raise
            # it for one call rather than reconfiguring the client.
            timeout=timeout,
        )

    def test_streaming_resolver(
        self,
        resolver: Union[str, Resolver],
        num_messages: Optional[int] = None,
        message_filepath: Optional[str] = None,
        message_keys: Optional[List[Optional[str]]] = None,
        message_bodies: Optional[List[Union[str, bytes, BaseModel]]] = None,
        message_headers: list[list[tuple[str, bytes]]] | None = None,
        message_timestamps: Optional[List[Union[str, datetime]]] = None,
        branch: Union[BranchId, ellipsis, None] = ...,
        environment: Optional[EnvironmentId] = None,
        kafka_auto_offset_reset: Optional[Literal["earliest", "latest"]] = "earliest",
    ) -> StreamResolverTestResponse:
        resolver_fqn = resolver.fqn if isinstance(resolver, Resolver) else resolver
        static_stream_resolver_b64: str | None = None
        if isinstance(resolver, StreamResolver) and resolver.feature_expressions:
            proto_resolver = ToProtoConverter.convert_stream_resolver(resolver)
            static_stream_resolver_b64 = base64.b64encode(proto_resolver.SerializeToString(deterministic=True)).decode(
                "utf-8"
            )

        if num_messages is None and message_filepath is None and message_bodies is None:
            raise ValueError("One of 'num_messages', 'message_filepath', or 'message_bodies' must be provided.")
        payloads = (
            self._validate_test_stream_resolver_inputs(
                message_filepath=message_filepath,
                message_keys=message_keys,
                message_bodies=message_bodies,
                message_timestamps=message_timestamps,
                message_headers=message_headers,
            )
            if message_bodies is not None or message_filepath is not None
            else None
        )
        request = StreamResolverTestRequest(
            resolver_fqn=resolver_fqn,
            num_messages=num_messages,
            test_messages=payloads,
            kafka_auto_offset_reset=kafka_auto_offset_reset,
            static_stream_resolver_b64=static_stream_resolver_b64,
        )
        result = self._request(
            method="POST",
            uri="/v1/test_stream_resolver",
            environment_override=environment,
            json=request,
            branch=branch,
            response=StreamResolverTestResponse,
            preview_deployment_id=None,
        )
        return result

    def _validate_test_stream_resolver_inputs(
        self,
        message_filepath: Optional[str] = None,
        message_keys: Optional[List[Optional[str]]] = None,
        message_bodies: Optional[List[Union[str, bytes, BaseModel]]] = None,
        message_timestamps: Optional[List[Union[str, datetime]]] = None,
        message_headers: list[list[tuple[str, bytes]]] | None = None,
    ) -> List[StreamResolverTestMessagePayload]:
        if message_filepath and (message_keys or message_bodies):
            raise ValueError("Only one of 'message_filepath' or ('message_keys' and 'message_bodies') can be provided.")
        if message_filepath:
            message_keys = []
            message_bodies = []
            message_timestamps = []
            with open(message_filepath) as file:
                for i, line in enumerate(file):
                    try:
                        json_message = json.loads(line.rstrip())
                        if "message_body" not in json_message:
                            raise ValueError(f"Key 'message_body' missing from line {i + 1}")
                        message_keys.append(json_message.get("message_key"))
                        message_body = json_message["message_body"]
                        if isinstance(message_body, str):
                            message_bodies.append(message_body)  # Already a JSON string
                        else:
                            message_bodies.append(json.dumps(message_body))  # Convert object to JSON string
                        if "message_timestamp" in json_message:
                            timestamp_string = json_message["message_timestamp"]
                            message_timestamps.append(timestamp_string)
                    except Exception as e:
                        raise ValueError(f"Could not parse line {line} from file {message_filepath}: error {e}")

        if message_bodies is None or len(message_bodies) == 0:
            raise ValueError("No message bodies provided")
        if message_keys is None:
            message_keys_list = [None] * len(message_bodies)
        else:
            message_keys_list = message_keys
        if message_headers is None:
            message_headers = [[] for _ in message_bodies]
        if len(message_keys_list) != len(message_bodies):
            raise ValueError(
                (
                    "The length of 'message_keys' and the length of 'message_bodies' must be equal and nonzero. "
                    + f"{len(message_keys_list)} != {len(message_bodies)}"
                )
            )
        if message_timestamps and len(message_bodies) != len(message_timestamps):
            raise ValueError(
                (
                    "The length of 'message_keys' and the length of 'message_timestamps' must be equal and nonzero. "
                    + f"{len(message_bodies)} != {len(message_bodies)}"
                )
            )
        if message_timestamps:
            timestamp_datetimes = []
            for timestamp in message_timestamps:
                try:
                    if isinstance(timestamp, str):
                        timestamp = _parse_datetime(timestamp)
                    if not isinstance(timestamp, datetime):  # pyright: ignore[reportUnnecessaryIsInstance]
                        raise ValueError(f"value '{timestamp}' must be a datetime")
                    if timestamp.tzinfo is None:
                        raise ValueError(f"value '{timestamp}' must be timezone aware")
                    timestamp_datetimes.append(timestamp)
                except Exception as e:
                    raise ValueError(f"Could not parse value '{timestamp}' as timezone-aware timestamp, {e}")
        else:
            timestamp_datetimes = [None] * len(message_bodies)

        payloads: List[StreamResolverTestMessagePayload] = []
        first_type = type(message_bodies[0])
        for i, (message, key, timestamp, headers) in enumerate(
            zip(
                message_bodies,
                message_keys_list,
                timestamp_datetimes,
                message_headers,
                strict=True,
            )
        ):
            if not isinstance(message, first_type):
                raise ValueError(
                    f"All messages must be of the same type. Found {type(message)} for message at index {i},"
                    + f" while the first message (index 0) has type {first_type}"
                )
            if isinstance(message, bytes):
                payloads.append(
                    StreamResolverTestMessagePayload(
                        key=key,
                        message_str=None,
                        message_bytes=base64.b64encode(message).decode("utf-8"),
                        timestamp=timestamp,
                        headers=headers,
                    )
                )
            elif is_pydantic_basemodel_instance(message):
                payloads.append(
                    StreamResolverTestMessagePayload(
                        key=key,
                        message_str=get_pydantic_model_json(message),
                        message_bytes=None,
                        timestamp=timestamp,
                        headers=headers,
                    )
                )
            else:  # str
                payloads.append(
                    StreamResolverTestMessagePayload(
                        key=key,
                        message_str=str(message),
                        message_bytes=None,
                        timestamp=timestamp,
                        headers=headers,
                    )
                )

        return payloads

    @override
    def plan_query(
        self,
        input: Optional[Sequence[FeatureReference]] = None,
        output: Optional[Sequence[FeatureReference]] = None,
        staleness: Optional[Mapping[FeatureReference, str]] = None,
        environment: Optional[EnvironmentId] = None,
        tags: Optional[List[str]] = None,
        preview_deployment_id: str | None | ellipsis = ...,
        branch: str | None | ellipsis = ...,
        query_name: Optional[str] = None,
        query_name_version: Optional[str] = None,
        meta: Optional[Mapping[str, str]] = None,
        store_plan_stages: bool = False,
        explain: bool = False,
        num_input_rows: Optional[int] = None,
        headers: Mapping[str, str] | None = None,
        planner_options: Mapping[str, Any] | None = None,
        named_query: Optional[NamedQuery] = None,
    ) -> PlanQueryResponse:
        if named_query is not None:
            if named_query.errors:
                errors_str = "\n".join(str(e) for e in named_query.errors)
                raise ValueError(f"Cannot plan named query '{named_query.name}' because it has errors:\n{errors_str}")
            # A `named_query` is the complete source of truth for these fields, and takes
            # precedence over any overlapping arguments that were also passed. Warn about
            # ignored arguments so the caller isn't surprised that their values had no effect.
            ignored_args = [
                name
                for name, value in (
                    ("input", input),
                    ("output", output),
                    ("staleness", staleness),
                    ("tags", tags),
                    ("query_name", query_name),
                    ("query_name_version", query_name_version),
                    ("meta", meta),
                    ("planner_options", planner_options),
                )
                if value is not None
            ]
            if ignored_args:
                warnings.warn(
                    f"`plan_query` received a `named_query` along with the argument(s): {', '.join(ignored_args)}. "
                    + "These values are ignored because the provided `NamedQuery` object takes precedence.",
                    stacklevel=2,
                )
            input = named_query.input
            output = named_query.output
            staleness = named_query.staleness
            tags = named_query.tags
            query_name = named_query.name
            query_name_version = named_query.version
            meta = named_query.meta
            planner_options = named_query.planner_options

        if input is None or output is None:
            raise ValueError(
                "`plan_query` requires both `input` and `output` to be specified, "
                + "either directly or via a `named_query`."
            )

        encoded_inputs = encode_outputs(input).string_outputs
        outputs = encode_outputs(output).string_outputs
        if branch is ...:
            branch = self._branch

        if preview_deployment_id is ...:
            preview_deployment_id = self._preview_deployment_id

        staleness_encoded = {}
        if staleness is not None:
            for k, v in staleness.items():
                if is_feature_set_class(k):
                    for f in k.features:
                        staleness_encoded[f.root_fqn] = v
                else:
                    staleness_encoded[ensure_feature(k).root_fqn] = v

        request = PlanQueryRequest(
            inputs=encoded_inputs,
            outputs=outputs,
            staleness=staleness_encoded,
            context=OnlineQueryContext(
                environment=environment,
                tags=tags,
            ),
            deployment_id=preview_deployment_id,
            branch_id=branch,
            query_name=query_name,
            query_name_version=query_name_version,
            meta=meta,
            store_plan_stages=store_plan_stages,
            explain=explain,
            num_input_rows=num_input_rows,
            planner_options=planner_options,
        )

        extra_headers: dict[str, str] = {}
        if query_name is not None:
            extra_headers[CHALK_QUERY_NAME_HEADER] = query_name
        if headers:
            extra_headers.update(headers)

        resp = self._request(
            method="POST",
            uri="/v1/query/plan",
            json=request,
            response=PlanQueryResponse,
            environment_override=environment,
            preview_deployment_id=preview_deployment_id,
            branch=branch,
            metadata_request=False,
            extra_headers=extra_headers,
        )
        return resp

    def _run_serialized_query(
        self,
        serialized_plan_bytes: bytes,
        input: Union[Mapping[FeatureReference, Sequence[Any]], pa.Table],
        output: Sequence[FeatureReference] = (),
        staleness: Optional[Mapping[FeatureReference, str]] = None,
        context: Optional[OnlineQueryContext] = None,
        query_name: Optional[str] = None,
        query_name_version: Optional[str] = None,
        correlation_id: Optional[str] = None,
        include_meta: bool = False,
        explain: bool = False,
        store_plan_stages: bool = False,
        meta: Optional[Mapping[str, str]] = None,
        headers: Mapping[str, str] | None = None,
    ) -> BulkOnlineQueryResult:
        """Run a query using a pre-serialized plan.

        This is a protected method for internal use and testing.

        Parameters
        ----------
        serialized_plan_bytes
            The serialized BatchPlan protobuf bytes
        input
            The input data, either as a mapping of features to values or as a PyArrow table
        output
            The output features to compute
        staleness
            Maximum staleness overrides for features
        context
            Query context including environment and tags
        query_name
            The name of the query
        query_name_version
            The version of the query
        correlation_id
            Correlation ID for logging
        include_meta
            Whether to include metadata in the response
        explain
            Whether to include explain output
        store_plan_stages
            Whether to store plan stages
        meta
            Customer metadata tags
        headers
            Additional headers to provide with the request

        Returns
        -------
        OnlineQueryResult
            The query result
        """
        # Convert input to PyArrow table if needed
        if isinstance(input, Mapping):
            # Convert mapping to PyArrow table
            table_dict = {}
            for feat_ref, values in input.items():
                feat_name = str(feat_ref)
                # Ensure values is a list
                if not isinstance(values, list):
                    values = [values]
                table_dict[feat_name] = values
            input_table = pa.Table.from_pydict(table_dict)
        else:
            input_table = input

        # Encode outputs
        outputs_encoded = encode_outputs(output).string_outputs if output else []

        # Encode staleness
        staleness_encoded = {}
        if staleness is not None:
            for k, v in staleness.items():
                if is_feature_set_class(k):
                    for f in k.features:
                        staleness_encoded[f.root_fqn] = v
                else:
                    staleness_encoded[ensure_feature(k).root_fqn] = v

        # Create FeatherRequestHeader
        from chalk.client.models import OnlineQueryContext as OQC

        header_dict = {
            "outputs": outputs_encoded,
            "expression_outputs": [],
            "staleness": staleness_encoded if staleness_encoded else None,
            "context": (context or OQC()).dict(),
            "include_meta": include_meta,
            "explain": explain,
            "correlation_id": correlation_id,
            "query_name": query_name,
            "query_name_version": query_name_version,
            "meta": meta,
            "store_plan_stages": store_plan_stages,
        }
        header_json = json.dumps(header_dict).encode("utf-8")

        # Serialize the input table to feather format
        feather_bytes = table_to_arrow_ipc(input_table, compression="lz4")

        # Build the request body:
        # 1. First 8 bytes: int64 (big-endian) - length of serialized plan
        # 2. Next N bytes: serialized BatchPlan protobuf
        # 3. Next 8 bytes: int64 (big-endian) - length of header JSON
        # 4. Next M bytes: UTF-8 encoded JSON header (FeatherRequestHeader)
        # 5. Next 8 bytes: int64 (big-endian) - length of feather data
        # 6. Remaining bytes: feather-encoded input data
        request_body = BytesIO()
        request_body.write(len(serialized_plan_bytes).to_bytes(8, byteorder="big"))
        request_body.write(serialized_plan_bytes)
        request_body.write(len(header_json).to_bytes(8, byteorder="big"))
        request_body.write(header_json)
        request_body.write(len(feather_bytes).to_bytes(8, byteorder="big"))
        request_body.write(feather_bytes)

        # Make the HTTP request
        response = self._request(
            method="POST",
            uri="/v1/query/run",
            response=None,  # We'll handle the response manually
            json=None,
            data=request_body.getvalue(),
            environment_override=None,
            preview_deployment_id=None,
            branch=None,
            metadata_request=False,
            extra_headers=headers,
        )

        if not isinstance(response, requests.Response):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError("Expected requests.Response")

        if response.status_code != 200:
            raise RuntimeError(f"Request failed with status {response.status_code}: {response.text}")

        # Deserialize the response
        result = OnlineQueryResultFeather.deserialize(response.content)

        # Convert feather bytes back to a dataframe
        scalars_df = None
        if result.scalar_data:
            scalars_table = table_from_arrow_ipc(result.scalar_data)
            scalars_df = pa_table_to_pl_df(scalars_table)

        # Parse errors from JSON strings back to ChalkError objects
        errors = []
        if result.errors:
            for error_json in result.errors:
                try:
                    error_dict = json.loads(error_json)
                    errors.append(ChalkError(**error_dict))
                except Exception:
                    # If parsing fails, create a generic error
                    errors.append(ChalkError.create(code=ErrorCode.PARSE_FAILED, message=str(error_json)))

        # Parse meta if present
        query_meta = None
        if result.meta:
            try:
                query_meta = QueryMeta(**json.loads(result.meta))
            except Exception:
                pass

        # Return as BulkOnlineQueryResult
        return BulkOnlineQueryResult(
            scalars_df=scalars_df,
            groups_dfs=None,
            errors=errors if errors else None,
            meta=query_meta,
        )

    def _to_value(self, x: FeatureResult):
        f: Feature = Feature.from_root_fqn(x.field)

        if f.is_has_many_subfeature:
            schema: dict[str, PolarsDataType] = {}
            if isinstance(x.value, DataFrame):
                df = x.value.to_polars().collect()
            elif isinstance(x.value, pl.DataFrame):
                df = x.value
            else:
                for col in x.value["columns"]:
                    if col == INDEX_COL_NAME:
                        continue
                    sub_f: Feature = Feature.from_root_fqn(col)
                    assert sub_f.is_has_one or sub_f.is_feature_time or sub_f.is_has_one or sub_f.is_has_many
                    schema[col] = sub_f.converter.polars_dtype
                df = pl.DataFrame(
                    {col: x.value["values"][i] for (i, col) in enumerate(x.value["columns"]) if col != INDEX_COL_NAME},
                    schema=schema,
                )
            return df
        elif f.is_scalar or f.is_feature_time:
            return f.converter.from_rich_to_json(x.value)
        else:
            return x.value

    def check_stream_scenario(
        self,
        *messages: StreamMessage | FeatureAssertion | UploadFeatures,
        seed_online_store: Mapping[FeatureReference, Any] | None = None,
        branch: Optional[Union[BranchId, ellipsis]] = ...,
        environment: EnvironmentId | None = None,
        float_rel_tolerance: float = 1e-6,
        float_abs_tolerance: float = 1e-12,
        show_table: bool = False,
    ) -> None:
        from chalk.testing import _parse_stream_messages  # pyright: ignore[reportPrivateUsage]
        from chalk.testing import FeatureAssertion, StreamMessage, UploadFeatures

        tree = None
        first_failure_msg: Optional[str] = None
        event_idx = 0
        assert_idx = 0
        upload_idx = 0
        if show_table:
            from rich.console import Group
            from rich.text import Text
            from rich.tree import Tree

            tree = Tree(Text("Stream Scenario", style="bold"))

        steps: list[Any] = list(messages)
        if seed_online_store:
            steps.insert(0, UploadFeatures(inputs=seed_online_store))

        def _do_upload_features_step(step_inputs: Mapping[Any, Any]) -> dict[Any, list[Any]]:
            if not step_inputs:
                raise ValueError("UploadFeatures.inputs must not be empty.")
            bulk: dict[Any, list[Any]] = {}
            row_counts: dict[int, list[Any]] = {}
            for feat, value in step_inputs.items():
                if isinstance(value, (list, tuple)):
                    values_list = list(value)
                else:
                    values_list = [value]
                bulk[feat] = values_list
                row_counts.setdefault(len(values_list), []).append(feat)
            if len(row_counts) > 1:
                summary = ", ".join(
                    f"{n} row{'s' if n != 1 else ''}: {[str(f) for f in feats]}"
                    for n, feats in sorted(row_counts.items())
                )
                raise ValueError(
                    f"UploadFeatures.inputs has mismatched row counts across features ({summary}). "
                    + "All features must agree on row count."
                )
            grpc_branch = branch if branch is not ... else self._branch
            resp = self._get_grpc_client(environment=environment).upload_features(
                inputs=bulk,
                update_mataggs=False,
                branch=grpc_branch,
            )
            if resp.errors:
                raise RuntimeError(f"upload_features failed: {resp.errors}")
            return bulk

        for step in steps:
            if isinstance(step, StreamMessage):
                resolver = step.stream_resolver
                if resolver is None:
                    raise ValueError("StreamMessage.stream_resolver is required for check_stream_scenario.")
                if not resolver.feature_expressions:
                    raise ValueError(
                        f"Stream resolver '{resolver.fqn}' has no feature expressions; "
                        + "check_stream_scenario only works with resolvers created via make_stream_resolver."
                    )
                # _parse_stream_messages returns one group of rows per message: a
                # scalar parse yields one row, a fan-out (list-returning) parse yields
                # many, and a filtered-out message yields none. Upload each row.
                parsed_groups = _parse_stream_messages(resolver, [step.message])
                feature_time_feat = next(
                    (f for f in resolver.feature_expressions.keys() if f.is_feature_time),
                    None,
                )
                for parsed_row in parsed_groups[0]:
                    features_to_upload: dict[Any, Any] = dict(parsed_row)
                    if step.timestamp is not None and feature_time_feat is not None:
                        features_to_upload[feature_time_feat] = step.timestamp
                    # gRPC upload_features with update_mataggs=True drives mataggs; REST does not.
                    bulk_inputs = {k: [v] for k, v in features_to_upload.items()}
                    grpc_branch = branch if branch is not ... else self._branch
                    resp = self._get_grpc_client(environment=environment).upload_features(
                        inputs=bulk_inputs,
                        update_mataggs=True,
                        branch=grpc_branch,
                    )
                    if resp.errors:
                        raise RuntimeError(f"upload_features failed: {resp.errors}")
                    if tree is not None:
                        event_idx += 1
                        tree.add(
                            Group(
                                Text.assemble(
                                    ("●  ", "bold cyan"),
                                    (f"Event {event_idx}", "bold cyan"),
                                    (
                                        f"  @  {step.timestamp.isoformat()}" if step.timestamp is not None else "",
                                        "dim",
                                    ),
                                ),
                                self._render_event_detail_table(step, resolver, features_to_upload),
                            )
                        )
            elif isinstance(step, UploadFeatures):
                bulk = _do_upload_features_step(step.inputs)
                if tree is not None:
                    upload_idx += 1
                    tree.add(
                        Group(
                            Text.assemble(
                                ("▲  ", "bold magenta"),
                                (f"Upload {upload_idx}", "bold magenta"),
                            ),
                            self._render_upload_features_table(bulk),
                        )
                    )
            elif isinstance(step, FeatureAssertion):
                rows, mismatches = self._compute_assertion_rows(
                    step,
                    branch=branch,
                    environment=environment,
                    float_rel_tolerance=float_rel_tolerance,
                    float_abs_tolerance=float_abs_tolerance,
                )
                if tree is not None:
                    assert_idx += 1
                    glyph_style = "bold red" if mismatches else "bold green"
                    tree.add(
                        Group(
                            Text.assemble(
                                ("◆  ", glyph_style),
                                (f"Assertion {assert_idx}", glyph_style),
                            ),
                            self._render_check_table(rows),
                        )
                    )
                    if mismatches and first_failure_msg is None:
                        lines = "\n".join(f"  {fqn}: expected {e!r}, got {a!r}" for fqn, e, a in mismatches)
                        first_failure_msg = f"check_stream_scenario assertion failed:\n{lines}"
                elif mismatches:
                    from rich.console import Console

                    Console().print(self._render_check_table(rows))
                    lines = "\n".join(f"  {fqn}: expected {e!r}, got {a!r}" for fqn, e, a in mismatches)
                    _fail_test(f"check_stream_scenario assertion failed:\n{lines}", frames=1)
            else:
                raise TypeError(
                    f"check_stream_scenario expected StreamMessage, FeatureAssertion, or UploadFeatures; got {type(step).__name__}."
                )

        if tree is not None:
            from rich.console import Console

            Console().print(tree)
        if first_failure_msg is not None:
            _fail_test(first_failure_msg, frames=1)

    @staticmethod
    def _expand_features_for_assertion(fi: Features) -> dict[Any, Any]:
        """Expand `Windowed` parents into per-bucket child Features (e.g.
        ``count_mat_agg__86400__``) so the online query targets pseudofeatures."""
        from chalk.features.feature_set import CURRENT_FEATURE_REGISTRY
        from chalk.features.feature_wrapper import unwrap_feature
        from chalk.streams import get_name_with_duration

        feature_sets = CURRENT_FEATURE_REGISTRY.get().get_feature_sets()
        out: dict[Any, Any] = {}
        for feat in fi.features:
            if not hasattr(fi, feat.attribute_name):
                continue
            val = getattr(fi, feat.attribute_name)
            if feat.is_windowed:
                if not isinstance(val, dict):
                    raise TypeError(
                        f"Windowed feature {feat.fqn} expects a dict {{window: value}}, got {type(val).__name__}"
                    )
                parent_cls = feature_sets[feat.namespace]
                for bucket, bucket_val in val.items():
                    child_attr = get_name_with_duration(feat.attribute_name, bucket)
                    child_wrapper = getattr(parent_cls, child_attr, None)
                    if child_wrapper is None:
                        durations = ", ".join(f"'{x}s'" for x in feat.window_durations)
                        raise ValueError(
                            f"Unsupported window '{bucket}' for {feat.fqn}; available durations: {durations}"
                        )
                    out[unwrap_feature(child_wrapper)] = bucket_val
            else:
                out[feat] = val
        return out

    def _compute_assertion_rows(
        self,
        assertion: FeatureAssertion,
        *,
        branch: BranchId | None | ellipsis,
        environment: EnvironmentId | None,
        float_rel_tolerance: float,
        float_abs_tolerance: float,
    ) -> tuple[list[tuple[str, Any, Any, bool]], list[tuple[str, Any, Any]]]:
        """Query the assertion's input, compare against expected; return (all_rows, mismatches)."""
        from chalk.testing import _values_match  # pyright: ignore[reportPrivateUsage]

        input_dict = self._expand_features_for_assertion(assertion.input)
        expected = self._expand_features_for_assertion(assertion.output)
        result = self.query(
            input=input_dict,
            output=list(expected.keys()),
            branch=branch,
            environment=environment,
        )
        rows: list[tuple[str, Any, Any, bool]] = []
        for feat, expected_val in expected.items():
            actual = result.get_feature(feat)
            actual_val = actual.value if actual is not None else None
            ok = _values_match(expected_val, actual_val, float_rel_tolerance, float_abs_tolerance)
            rows.append((feat.fqn, expected_val, actual_val, ok))
        mismatches = [(fqn, e, a) for fqn, e, a, ok in rows if not ok]
        return rows, mismatches

    @staticmethod
    def _render_check_table(rows: list[tuple[str, Any, Any, bool]]) -> "Table":
        """`client.check`-style Kind/Name/Value table: single green Match row
        on agreement, paired red Expect/Actual rows on mismatch."""
        from rich.table import Table
        from rich.text import Text

        tbl = Table(title="Chalk Feature Value Check Table", title_justify="left")
        tbl.add_column("Kind", max_width=10)
        tbl.add_column("Name", overflow="fold", max_width=100)
        tbl.add_column("Value", max_width=60)
        for fqn, exp_v, act_v, ok in sorted(rows, key=lambda r: r[0]):
            if ok:
                tbl.add_row(Text("Match", style="bold green"), fqn, str(exp_v))
            else:
                tbl.add_row(Text("Expect", style="bold red"), fqn, str(exp_v))
                tbl.add_row(Text("Actual", style="bold red"), fqn, str(act_v))
        return tbl

    @staticmethod
    def _render_event_detail_table(
        step: "StreamMessage",
        resolver: Any,
        parsed: dict[Any, Any],
    ) -> "Table":
        """Small Field/Value table summarizing one StreamMessage's payload —
        used as the body of an event node when show_table=True."""
        from rich import box
        from rich.table import Table

        # Cap displayed strings so multi-KB payloads don't balloon the transcript.
        # The full payload is still uploaded; only the rendered table is truncated.
        MAX = 200

        def _truncate(s: str, total_len: int, unit: str = "chars") -> str:
            if len(s) <= MAX:
                return s
            return f"{s[:MAX]}… [{total_len} {unit} total]"

        try:
            raw_full = step.message.decode("utf-8")
            raw = _truncate(raw_full, len(step.message), unit="bytes")
        except UnicodeDecodeError:
            raw_repr = repr(step.message)
            raw = _truncate(raw_repr, len(step.message), unit="bytes")

        def _fmt(value: Any) -> str:
            if isinstance(value, datetime):
                return value.isoformat()
            if isinstance(value, date):
                return value.isoformat()
            return repr(value)

        groups: dict[str, list[tuple[str, Any]]] = {}
        for k, v in parsed.items():
            cls_name = getattr(getattr(k, "features_cls", None), "__name__", None) or getattr(k, "namespace", "")
            field_name = getattr(k, "name", None) or str(k)
            groups.setdefault(cls_name, []).append((field_name, v))
        blocks: list[str] = []
        for cls_name, fields in groups.items():
            field_lines = ",\n".join(f"  {name}={_fmt(value)}" for name, value in fields)
            blocks.append(f"{cls_name}(\n{field_lines}\n)")
        parsed_full = "\n".join(blocks)
        parsed_str = _truncate(parsed_full, len(parsed_full))

        t = Table(box=box.HEAVY_HEAD, show_header=True)
        t.add_column("Field", max_width=12, style="dim")
        t.add_column("Value", overflow="fold", max_width=100)
        t.add_row("resolver", getattr(resolver, "fqn", str(resolver)))
        if step.timestamp is not None:
            t.add_row("timestamp", step.timestamp.isoformat())
        t.add_row("raw", raw)
        t.add_row("parsed", parsed_str)
        return t

    @staticmethod
    def _render_upload_features_table(bulk: Mapping[Any, list[Any]]) -> "Table":
        """Field/Value table summarizing one UploadFeatures step — used as the
        body of an upload node when show_table=True."""
        from rich import box
        from rich.table import Table

        MAX = 200

        def _fmt(values: list[Any]) -> str:
            if len(values) == 1:
                s = repr(values[0])
            else:
                s = repr(values)
            if len(s) <= MAX:
                return s
            return f"{s[:MAX]}… [{len(s)} chars total]"

        t = Table(box=box.HEAVY_HEAD, show_header=True)
        t.add_column("Feature", max_width=60, style="dim")
        t.add_column("Value", overflow="fold", max_width=100)
        row_count = next((len(v) for v in bulk.values()), 0)
        t.add_row("rows", str(row_count))
        for feat, values in bulk.items():
            t.add_row(str(feat), _fmt(values))
        return t

    def check(
        self,
        input: Union[Mapping[FeatureReference, Any], Any],
        assertions: Union[Mapping[FeatureReference, Any], Any],
        cache_hits: Iterable[str | Any] | None = None,
        feature_errors: Mapping[str | Any, Any] | None = None,
        query_errors: Optional[Collection[ChalkError]] = None,
        now: Optional[datetime] = None,
        staleness: Optional[Mapping[FeatureReference, str]] = None,
        tags: Optional[List[str]] = None,
        query_name: Optional[str] = None,
        query_name_version: Optional[str] = None,
        encoding_options: Optional[FeatureEncodingOptions] = None,
        required_resolver_tags: Optional[List[str]] = None,
        planner_options: Optional[Mapping[str, Union[str, int, bool]]] = None,
        request_timeout: float | ellipsis | None = ...,
        headers: Mapping[str, str] | None = None,
        query_context: Mapping[str, JsonValue] | str | None = None,
        value_metrics_tag_by_features: Sequence[FeatureReference] = (),
        show_table: bool = False,
        float_rel_tolerance: float = 1e-6,
        float_abs_tolerance: float = 1e-12,
        prefix: bool = True,
        show_matches: bool = True,
    ):
        from rich.console import Console
        from rich.table import Table

        from chalk.client._internal_models.check import Color, ManyQueryInputsCheckerWrapper, Result

        try:
            import polars as pl
            import polars.testing as pl_test
        except:
            raise missing_dependency_exception("chalkpy[runtime]")

        console = Console()

        if isinstance(input, ManyQueryInputsCheckerWrapper):
            is_many_query = True
            parsed_inputs = input.inputs
        else:
            is_many_query = False
            if isinstance(input, Features):
                input = {
                    k: getattr(input, k.attribute_name) for k in input.features if hasattr(input, k.attribute_name)
                }
            parsed_inputs = dict(input)
        del input

        feature_errors = {str(k): v for k, v in feature_errors.items()} if feature_errors else {}
        cache_hits = {str(v) for v in cache_hits} if cache_hits else set()

        if is_many_query and isinstance(assertions, DataFrame):
            outputs = list(assertions.to_polars().columns)
        elif is_many_query and isinstance(assertions, pl.DataFrame):
            outputs = list(assertions.columns)
        else:
            values = {
                str(k): (ensure_feature(k).converter.from_rich_to_json(val, missing_value_strategy="allow"))
                for (k, val) in (
                    dict(assertions.items()).items()
                    if not is_many_query or not isinstance(assertions, list)
                    else (
                        {
                            k: [dict(feat.items())[k] for feat in assertions]
                            for k in dict(next(iter(assertions))).keys()
                        }.items()
                        if assertions
                        else {}
                    )
                )
            } or {}
            outputs = list(values.keys())

        staleness = None if staleness is None else {str(k): v for k, v in staleness.items()}
        all_keys = set(outputs)

        expected: list[Result] = []
        if not is_many_query:
            assert isinstance(values, dict)
            for key in all_keys:
                if is_many_query:
                    values_for_key = values.get(key)
                    assert (
                        values_for_key is not None
                    ), f"The feature {repr(key)} does not appear in the expected outputs {values}"
                else:
                    values_for_key = [values.get(key)]
                expected.extend(
                    [
                        Result(
                            fqn=key,
                            value=v,
                            error=feature_errors.get(key, None),
                            cache_hit=key in cache_hits,
                        )
                        for v in values_for_key  # type: ignore
                        if v is not ...
                    ]
                )

        if headers is None:
            headers = {}

        headers = dict(headers)

        retry_pattern = re.compile(r"503|upstream connect error|connection termination|reset reason")
        max_retries = 5

        last_exception = None
        for attempt in range(max_retries):
            try:
                if is_many_query:
                    if isinstance(now, (str, datetime)):
                        nows = [now] * len(next(iter(parsed_inputs.values())))
                    else:
                        nows = now
                    if nows is not None:
                        nows = [datetime.fromisoformat(now) if isinstance(now, str) else now for now in nows]
                    assert not planner_options, "Planner options are not supported with query_bulk"

                    resp = self.query_bulk(
                        input=parsed_inputs,
                        output=outputs,
                        query_name=query_name,
                        query_name_version=query_name_version,
                        query_context=query_context,
                        now=nows,
                        staleness=staleness,
                        tags=tags,
                        headers=headers,
                    )
                    resp_errors = list(resp.global_errors)
                    for x in resp.results:
                        if x.errors:
                            resp_errors.extend(x.errors)
                    resp_df = resp.results[0].scalars_df
                    resp_data = None
                    meta = resp.results[0].meta
                    assert isinstance(meta, QueryMeta)
                else:
                    assert isinstance(now, (str, datetime)) or now is None

                    resp = self.query(
                        input=parsed_inputs,
                        output=outputs,
                        query_name=query_name,
                        query_name_version=query_name_version,
                        query_context=query_context,
                        now=datetime.fromisoformat(now) if isinstance(now, str) else now,
                        staleness=staleness,
                        tags=tags,
                        planner_options=planner_options,
                        include_meta=True,
                        headers=headers,
                    )
                    resp_errors = list(resp.errors or ())
                    resp_data = resp.data
                    resp_df = None
                    meta = resp.meta
                    assert isinstance(meta, QueryMeta)

                break

            except Exception as e:
                last_exception = e
                if retry_pattern.search(str(e)):
                    if attempt < max_retries - 1:
                        # Exponential backoff with jitter
                        base_wait = 2**attempt
                        jitter = random.uniform(0, base_wait)
                        wait_time = base_wait + jitter
                        time.sleep(wait_time)
                    continue
                else:
                    raise
        else:
            # All retries exhausted
            if last_exception:
                raise last_exception
            else:
                # This shouldn't happen, but satisfies type checker
                raise RuntimeError("All retries exhausted but no exception recorded")

        def _canonicalize_error(x: ChalkError, expected: Optional[ChalkError] = None):
            """
            Canonicalize error for comparison. If expected is provided, only compare
            fields that are non-None in the expected error.
            """
            update = {}

            # Always normalize exception stacktraces if exception exists
            if x.exception is not None:
                update["exception"] = x.exception.copy(update={"stacktrace": "", "internal_stacktrace": None})

            # If expected is provided, clear fields that are None in expected (meaning we don't care about them)
            if expected is not None:
                if expected.feature is None:
                    update["feature"] = None
                if expected.resolver is None:
                    update["resolver"] = None
                if expected.display_primary_key is None:
                    update["display_primary_key"] = None
                if expected.display_primary_key_fqn is None:
                    update["display_primary_key_fqn"] = None
                if expected.exception is None:
                    update["exception"] = None

            return x.copy(update=update) if update else x

        # Canonicalize expected errors first (without reference)
        query_errors_list = [_canonicalize_error(x) for x in (query_errors or [])]

        # Canonicalize actual errors with reference to expected ones
        # For each actual error, find matching expected error and canonicalize accordingly
        actual_errors_list = []
        for actual in resp_errors or []:
            # Find the best matching expected error (by code and message)
            matching_expected = None
            for query_error in query_errors_list:
                if actual.code == query_error.code and actual.message == query_error.message:
                    matching_expected = query_error
                    break
            actual_errors_list.append(_canonicalize_error(actual, matching_expected))

        query_errors = FrozenOrderedSet(query_errors_list)
        actual_errors = FrozenOrderedSet(actual_errors_list)

        if not _do_query_errors_match(actual_errors, query_errors):
            errors_expected = len(query_errors) > 0

            safe = actual_errors & query_errors
            errors_table = Table(title="Chalk Query Error Check Table", title_justify="left")

            if errors_expected:
                errors_table.add_column("Kind", max_width=7)

            include_code = any(q.code for q in query_errors) or any(q.code for q in actual_errors)
            if include_code:
                errors_table.add_column("Code", max_width=32, overflow="fold")

            include_feature = any(q.feature for q in query_errors) or any(q.feature for q in actual_errors)
            if include_feature:
                errors_table.add_column("Feat", max_width=20, justify="left")

            include_resolver = any(q.resolver for q in query_errors) or any(q.resolver for q in actual_errors)
            if include_resolver:
                errors_table.add_column("Res", max_width=20, justify="left")

            errors_table.add_column("Message", justify="left", overflow="fold")

            include_exception = any(q.exception for q in query_errors) or any(q.exception for q in actual_errors)
            if include_exception:
                errors_table.add_column("Exc", max_width=30)

            table_errors = []
            for e in query_errors:
                if errors_expected:
                    row = [Color.render("Match", Color.G) if e in safe else Color.render("Expect", Color.R)]

                if include_code:
                    row.append(str(e.code))

                if include_feature:
                    row.append(e.feature and render_fqn(e.feature))

                if include_resolver:
                    row.append(e.resolver)

                row.append(e.message)

                if include_exception:
                    row.append(str(e.exception))

            for e in actual_errors:
                row = []
                if errors_expected and e not in safe:
                    row.append(Color.render("Expect", Color.R))

                if include_code:
                    row.append(str(e.code))

                if include_feature:
                    row.append(e.feature and render_fqn(e.feature))

                if include_resolver:
                    row.append(e.resolver)

                row.append(e.message)

                if include_exception:
                    row.append(str(e.exception))
                table_errors.append(row)

            # sorting by message, which is either the last or before last value in the row
            for row in sorted(table_errors, key=lambda k: k[(-1 - include_exception)]):
                errors_table.add_row(*row)

            print("\n")
            console.print(errors_table)
            _fail_test("errors differed -- see output table above")

        if resp_data is not None:
            # set of features that were asserted on
            expected_features = {e.fqn for e in expected}

            actuals = [
                Result(
                    x.field,
                    self._to_value(x),
                    False if x.meta is None else x.meta.cache_hit,
                    x.error,
                )
                for x in resp_data
                if x.field in expected_features  # Filter to only asserted features
            ]

            feature_mismatch = not _do_resultsets_match(actuals, expected, float_rel_tolerance, float_abs_tolerance)
            if feature_mismatch or show_table:
                no_expectations = len(expected) == 0

                result_table = Table(title="Chalk Feature Value Check Table", title_justify="left")
                result_table.add_column("Kind", max_width=10)
                result_table.add_column("Name", overflow="fold", max_width=100)
                result_table.add_column("Value", max_width=60)
                safe = []

                for x in actuals:
                    if any(_does_result_match(x, e, float_rel_tolerance, float_abs_tolerance) for e in expected):
                        safe.append(x.fqn)  # use fqns, since __eq__ might behave weirdly for feature values

                include_errors = any(k.error for k in expected) or any(k.error for k in actuals)
                if include_errors:
                    result_table.add_column("Err", max_width=60)

                include_cache = any(k.cache_hit for k in expected) or any(k.cache_hit for k in actuals)
                if include_cache:
                    result_table.add_column("Cache Hit", max_width=5, justify="center")

                table_results = []
                for k in expected:
                    fqn = k.fqn and render_fqn(k.fqn)
                    is_safe = k.fqn in safe
                    if is_safe and not show_matches:
                        continue
                    row = [
                        Color.render("Match", Color.G) if is_safe else Color.render("Expect", Color.R),
                        fqn if prefix else fqn.split(".")[-1],
                        str(k.value),
                    ]
                    if include_errors:
                        row.append(str(k.error))
                    if include_cache:
                        row.append("✓" if k.cache_hit else "")
                    table_results.append(row)

                for k in actuals:
                    if k.fqn in safe:
                        continue
                    fqn = k.fqn and render_fqn(k.fqn)
                    row = [
                        Color.render(
                            "Actual",
                            Color.G if k.fqn in safe or no_expectations else Color.R,
                        ),
                        fqn if prefix else fqn.split(".")[-1],
                        str(k.value),
                    ]
                    if include_errors:
                        row.append(str(k.error))
                    if include_cache:
                        row.append("✓" if k.cache_hit else "")
                    table_results.append(row)

                for row in sorted(table_results, key=lambda k: k[1]):
                    result_table.add_row(*row)

                print("\n")
                console.print(result_table)
                if feature_mismatch and not no_expectations:
                    print({a.fqn: a.value for a in actuals})
                    _fail_test("results differed -- see output table above")
        else:
            if isinstance(values, pl.DataFrame):
                expected_df = values
            else:
                expected_df = DataFrame(values).to_polars().collect()
            if resp_df is None:
                if not actual_errors:
                    _fail_test("there were no errors and no results")
            else:
                resp_df = resp_df.select(expected_df.columns)
                pl_test.assert_frame_equal(
                    resp_df,
                    expected_df,
                    check_column_order=False,
                    check_row_order=False,
                )
        return None

    def set_incremental_cursor(
        self,
        *,
        resolver: str | Resolver | None = None,
        scheduled_query: str | None = None,
        max_ingested_timestamp: datetime | None = None,
        last_execution_timestamp: datetime | None = None,
    ) -> None:
        if scheduled_query is None and resolver is None:
            raise ValueError("Either scheduled_query or resolver must be provided")
        if scheduled_query is not None and resolver is not None:
            raise ValueError("Exactly one of scheduled_query or resolver must be provided")

        if scheduled_query is not None:
            url = f"/v1/incremental_progress/named_query/{scheduled_query}"
        else:
            url = f"/v1/resolvers/{str(resolver)}/incremental_progress"

        result = self._request(
            method="POST",
            uri=url,
            data=SetIncrementalProgressRequest(
                max_ingested_timestamp=(
                    max_ingested_timestamp.astimezone(tz=timezone.utc) if max_ingested_timestamp else None
                ),
                last_execution_timestamp=(
                    last_execution_timestamp.astimezone(tz=timezone.utc) if last_execution_timestamp else None
                ),
            )
            .json()
            .encode("utf-8"),
            json=None,
            response=None,
            branch=None,
            preview_deployment_id=None,
            environment_override=None,
        )
        result.raise_for_status()

        return None

    def get_incremental_cursor(
        self,
        *,
        resolver: str | Resolver | None = None,
        scheduled_query: str | None = None,
    ) -> GetIncrementalProgressResponse:
        if scheduled_query is None and resolver is None:
            raise ValueError("Either scheduled_query or resolver must be provided")
        if scheduled_query is not None and resolver is not None:
            raise ValueError("Exactly one of scheduled_query or resolver must be provided")

        if scheduled_query is not None:
            url = f"/v1/incremental_progress/named_query/{scheduled_query}"
        else:
            url = f"/v1/resolvers/{str(resolver)}/incremental_progress"

        return self._request(
            method="GET",
            uri=url,
            json=None,
            response=GetIncrementalProgressResponse,
            branch=None,
            preview_deployment_id=None,
            environment_override=None,
        )

    def ping_engine(self, num: Optional[int] = None) -> int:
        return self._request(
            method="POST",
            uri="/ping",
            json=PingRequest(num=num),
            response=PingResponse,
            branch=None,
            preview_deployment_id=None,
            environment_override=None,
            metadata_request=False,
            extra_headers={CHALK_SERVER_HEADER: "go-api"},
        ).num

    def get_model(
        self,
        name: str,
        version: Optional[int] = None,
        environment: Optional[EnvironmentId] = None,
    ) -> Union[ModelNamespaceResponse, ModelVersionResponse]:
        client = self._get_grpc_client(environment=environment)
        if version is None:
            warnings.warn(
                "`get_model` is deprecated. Use `get_model_namespace` for namespace-level info.",
                DeprecationWarning,
                stacklevel=2,
            )
            return client.get_model_namespace(name=name)
        warnings.warn(
            "`get_model` is deprecated. Use `get_model_version` to retrieve a version and call `.remote()`.",
            DeprecationWarning,
            stacklevel=2,
        )
        return client.get_model_version(name=name, version=version)

    def get_model_namespace(
        self,
        name: str,
        environment: Optional[EnvironmentId] = None,
    ) -> ModelNamespaceResponse:
        return self._get_grpc_client(environment=environment).get_model_namespace(name=name)

    def get_model_version(
        self,
        name: str,
        version: Optional[int] = None,
        environment: Optional[EnvironmentId] = None,
        *,
        deployment_id: Optional[str] = None,
        deployment_name: Optional[str] = None,
    ) -> ModelVersionResponse:
        return self._get_grpc_client(environment=environment).get_model_version(
            name=name, version=version, deployment_id=deployment_id, deployment_name=deployment_name
        )

    def register_model_namespace(
        self,
        name: str,
        description: str,
        metadata: Optional[Mapping[str, Any]] = None,
        environment: Optional[EnvironmentId] = None,
    ) -> RegisterModelResponse:
        return self._get_grpc_client(environment=environment).register_model_namespace(
            name=name,
            description=description,
            metadata=metadata,
        )

    def register_model_version(
        self,
        name: str,
        model_type: Optional[ModelType] = None,
        model_class: Optional[ModelClass] = None,
        model_encoding: Optional[ModelEncoding] = None,
        aliases: Optional[List[str]] = None,
        model: Optional[Any] = None,
        additional_files: Optional[List[str]] = None,
        model_paths: Optional[List[str]] = None,
        input_schema: Optional[Any] = None,
        output_schema: Optional[Any] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        input_features: Optional[list[str]] = None,
        output_features: Optional[list[str]] = None,
        source_config: Optional[SourceConfig] = None,
        dependencies: Optional[List[str]] = None,
        model_image: Optional[str] = None,
        skip_volume_upload: bool = False,
        environment: Optional[EnvironmentId] = None,
    ) -> RegisterModelVersionResponse:
        return self._get_grpc_client(environment=environment).register_model_version(
            name=name,
            aliases=aliases,
            model_type=model_type,
            model_class=model_class,
            model_encoding=model_encoding,
            model=model,
            model_paths=model_paths,
            additional_files=additional_files,
            input_schema=input_schema,
            output_schema=output_schema,
            metadata=metadata,
            input_features=input_features,
            output_features=output_features,
            source_config=source_config,
            dependencies=dependencies,
            model_image=model_image,
            skip_volume_upload=skip_volume_upload,
        )

    def delete_model_namespace(
        self,
        name: str,
        environment: Optional[EnvironmentId] = None,
    ) -> ModelNamespaceResponse:
        return self._get_grpc_client(environment=environment).delete_model_namespace(name=name)

    def delete_model_version(
        self,
        name: str,
        version: int,
        environment: Optional[EnvironmentId] = None,
    ) -> RegisteredModelVersion:
        return self._get_grpc_client(environment=environment).delete_model_version(name=name, version=version)

    def create_model_deployment(
        self,
        name: str,
        model_name: str,
        model_version: int,
        scaling: Optional[AutoScalingSpec] = None,
        resources: Optional[ScalingGroupResourceRequest] = None,
        handler: Optional[str] = None,
        env_vars: Optional[Mapping[str, str]] = None,
        secrets: Optional[Sequence[Any]] = None,
        readiness_probe: Optional[GrpcReadinessProbe] = None,
        startup_probe: Optional[GrpcStartupProbe] = None,
        validate: bool = True,
        wait_ready: bool = True,
        wait_timeout: float = 300,
        environment: Optional[EnvironmentId] = None,
        chalk_workload_identity: bool = False,
        retries: Optional[int] = None,
        queue_policy: Optional[QueuePolicy] = None,
        compute_class: Optional[ComputeClass] = None,
        execution_target: Optional[ExecutionBackend] = None,
    ) -> ModelDeployment:
        return self._get_grpc_client(environment=environment).create_model_deployment(
            name=name,
            model_name=model_name,
            model_version=model_version,
            scaling=scaling,
            resources=resources,
            handler=handler,
            env_vars=env_vars,
            secrets=secrets,
            readiness_probe=readiness_probe,
            startup_probe=startup_probe,
            validate=validate,
            wait_ready=wait_ready,
            wait_timeout=wait_timeout,
            chalk_workload_identity=chalk_workload_identity,
            retries=retries,
            queue_policy=queue_policy,
            compute_class=compute_class,
            execution_target=execution_target,
        )

    def get_model_deployment(
        self,
        *,
        id: Optional[str] = None,
        name: Optional[str] = None,
        include_deleted: bool = False,
        environment: Optional[EnvironmentId] = None,
    ) -> ModelDeployment:
        return self._get_grpc_client(environment=environment).get_model_deployment(
            id=id, name=name, include_deleted=include_deleted
        )

    def list_model_deployments(
        self,
        *,
        model_name: Optional[str] = None,
        model_version: Optional[int] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        include_deleted: bool = False,
        environment: Optional[EnvironmentId] = None,
    ) -> ListModelDeploymentsResponse:
        return self._get_grpc_client(environment=environment).list_model_deployments(
            model_name=model_name,
            model_version=model_version,
            cursor=cursor,
            limit=limit,
            include_deleted=include_deleted,
        )

    def update_model_deployment(
        self,
        *,
        id: Optional[str] = None,
        name: Optional[str] = None,
        spec: ModelDeploymentSpec,
        validate: bool = True,
        wait_ready: bool = True,
        wait_timeout: float = 300,
        environment: Optional[EnvironmentId] = None,
    ) -> ModelDeployment:
        return self._get_grpc_client(environment=environment).update_model_deployment(
            id=id,
            name=name,
            spec=spec,
            validate=validate,
            wait_ready=wait_ready,
            wait_timeout=wait_timeout,
        )

    def rollback_model_deployment(
        self,
        *,
        id: Optional[str] = None,
        name: Optional[str] = None,
        revision_id: str,
        wait_ready: bool = True,
        wait_timeout: float = 300,
        environment: Optional[EnvironmentId] = None,
    ) -> ModelDeployment:
        return self._get_grpc_client(environment=environment).rollback_model_deployment(
            id=id,
            name=name,
            revision_id=revision_id,
            wait_ready=wait_ready,
            wait_timeout=wait_timeout,
        )

    def delete_model_deployment(
        self,
        *,
        id: Optional[str] = None,
        name: Optional[str] = None,
        environment: Optional[EnvironmentId] = None,
    ) -> ModelDeployment:
        return self._get_grpc_client(environment=environment).delete_model_deployment(id=id, name=name)

    def get_model_deployment_revision(
        self,
        revision_id: str,
        *,
        deployment_id: Optional[str] = None,
        deployment_name: Optional[str] = None,
        include_deleted: bool = False,
        environment: Optional[EnvironmentId] = None,
    ) -> ModelDeploymentRevision:
        return self._get_grpc_client(environment=environment).get_model_deployment_revision(
            revision_id,
            deployment_id=deployment_id,
            deployment_name=deployment_name,
            include_deleted=include_deleted,
        )

    def list_model_deployment_revisions(
        self,
        *,
        deployment_id: Optional[str] = None,
        deployment_name: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        include_deleted: bool = False,
        environment: Optional[EnvironmentId] = None,
    ) -> ListModelDeploymentRevisionsResponse:
        return self._get_grpc_client(environment=environment).list_model_deployment_revisions(
            deployment_id=deployment_id,
            deployment_name=deployment_name,
            cursor=cursor,
            limit=limit,
            include_deleted=include_deleted,
        )

    def deploy_model_version_to_scaling_group(
        self,
        name: str,
        model_name: str,
        model_version: int,
        scaling: Optional["AutoScalingSpec"] = None,
        resources: Optional["ScalingGroupResourceRequest"] = None,
        handler: Optional[str] = None,
        env_vars: Optional[Dict[str, str]] = None,
        secrets: Optional[List[Any]] = None,
        readiness_probe: Optional["GrpcReadinessProbe"] = None,
        startup_probe: Optional["GrpcStartupProbe"] = None,
        environment: Optional[EnvironmentId] = None,
        chalk_workload_identity: bool = False,
        validate: bool = True,
        retries: Optional[int] = None,
        queue_policy: Optional[QueuePolicy] = None,
        compute_class: Optional[ComputeClass] = None,
        execution_target: Optional[ExecutionBackend] = None,
    ) -> dict[str, Any]:
        """Deprecated: use `create_model_deployment`. Deploys without waiting for readiness."""
        warnings.warn(DEPLOY_MODEL_VERSION_DEPRECATION, DeprecationWarning, stacklevel=2)
        _scaling = scaling or AutoScalingSpec()
        _resources = resources or ScalingGroupResourceRequest()

        grpc_client = self._get_grpc_client(environment=environment)
        return grpc_client._deploy_model_version_to_scaling_group(  # pyright: ignore[reportPrivateUsage]
            name=name,
            model_name=model_name,
            model_version=model_version,
            min_replicas=_scaling.min_replicas,
            max_replicas=_scaling.max_replicas,
            target_cpu_utilization_percentage=_scaling.target_cpu_utilization_percentage,
            cpu=_resources.cpu,
            memory=_resources.memory,
            gpu=_resources.gpu,
            handler=handler,
            env_vars=env_vars,
            validate=validate,
            secrets=secrets,
            readiness_probe=readiness_probe,
            startup_probe=startup_probe,
            chalk_workload_identity=chalk_workload_identity,
            retries=retries,
            queue_policy=queue_policy,
            compute_class=compute_class,
            execution_target=execution_target,
        )

    def list_scaling_groups(self, environment: Optional[EnvironmentId] = None) -> ListScalingGroupsResponse:
        """List all scaling groups in the current environment.

        Parameters
        ----------
        environment
            Environment to list scaling groups in.

        Returns
        -------
        ListScalingGroupsResponse
            Response containing a list of scaling groups.
        """
        return self._get_grpc_client(environment=environment).list_scaling_groups()

    def get_scaling_group(
        self,
        name: Optional[str] = None,
        id: Optional[str] = None,
        environment: Optional[EnvironmentId] = None,
    ) -> ScalingGroup:
        """Get a scaling group by name or id.

        Parameters
        ----------
        name
            Name of the scaling group.
        id
            ID of the scaling group.
        environment
            Environment to get the scaling group from.

        Returns
        -------
        ScalingGroup
            The scaling group details.
        """
        return self._get_grpc_client(environment=environment).get_scaling_group(name=name, id=id)

    def delete_scaling_group(
        self,
        name: Optional[str] = None,
        id: Optional[str] = None,
        environment: Optional[EnvironmentId] = None,
    ) -> DeleteScalingGroupResponse:
        """Delete a scaling group by name or id.

        Parameters
        ----------
        name
            Name of the scaling group to delete.
        id
            ID of the scaling group to delete.
        environment
            Environment to delete the scaling group from.

        Returns
        -------
        DeleteScalingGroupResponse
            Response containing the deleted scaling group details.
        """
        return self._get_grpc_client(environment=environment).delete_scaling_group(name=name, id=id)

    def download_model_artifact(
        self,
        name: str,
        version: int,
        download_dir: Optional[str] = None,
        environment: Optional[EnvironmentId] = None,
    ) -> DownloadModelArtifactResult:
        return self._get_grpc_client(environment=environment).download_model_artifact(
            name=name,
            version=version,
            download_dir=download_dir,
        )

    def promote_model_artifact(
        self,
        name: str,
        model_artifact_id: Optional[str] = None,
        run_id: Optional[str] = None,
        run_name: Optional[str] = None,
        criterion: Optional[ModelRunCriterion] = None,
        aliases: Optional[List[str]] = None,
        model_image: Optional[Any] = None,
        dependencies: Optional[List[str]] = None,
        python_version: Optional[str] = None,
        input_features: Optional[list[str]] = None,
        output_features: Optional[list[str]] = None,
        environment: Optional[EnvironmentId] = None,
    ) -> RegisterModelVersionResponse:
        return self._get_grpc_client(environment=environment).promote_model_artifact(
            name=name,
            model_artifact_id=model_artifact_id,
            run_id=run_id,
            run_name=run_name,
            criterion=criterion,
            aliases=aliases,
            model_image=model_image,
            dependencies=dependencies,
            python_version=python_version,
            input_features=input_features,
            output_features=output_features,
        )

    def train_model(
        self,
        experiment_name: str,
        train_fn: Optional[Callable[[], None]] = None,
        config: Optional[Mapping[str, Any]] = None,
        branch: Optional[Union[BranchId, ellipsis]] = ...,
        resources: Optional[ResourceRequests] = None,
        env_overrides: Optional[Mapping[str, str]] = None,
        enable_profiling: bool = False,
        max_retries: int = 0,
        train_script: Optional[str] = None,
        entrypoint: Optional[str] = None,
        environment: Optional[EnvironmentId] = None,
    ) -> CreateModelTrainingJobResponse:
        if branch is ...:
            branch = self._branch

        if train_fn is None and train_script is None:
            raise ValueError("One of train_fn or train_script must be provided.")
        if entrypoint is not None and train_fn is not None:
            raise ValueError("'entrypoint' is only valid with 'train_script', not 'train_fn'.")

        takes_argument = config is not None

        if train_fn is not None:
            if not callable(train_fn):
                raise ValueError("train_fn must be a callable function.")
            fn_name = train_fn.__name__
            nargs = len(inspect.signature(train_fn).parameters)
        else:
            assert train_script is not None
            fn_name = resolve_script_entrypoint(train_script, entrypoint)
            validate_train_script(train_script, fn_name, takes_argument)
            nargs = int(takes_argument)

        if nargs == 0:
            if config is not None:
                raise ValueError("train function must accept a 'config' parameter to use the provided config.")
            config_str = None
        elif nargs == 1:
            if config is None:
                raise ValueError("train function must not accept a 'config' parameter when no config is provided.")
            try:
                config_str = json.dumps({"kwargs": {"config": config}})
            except TypeError as e:
                raise ValueError("config must be JSON serializable.") from e
        else:
            raise ValueError(f"train function must take 0 or 1 parameters, got {nargs}.")

        if train_fn is not None:
            script = resolve_train_script(train_fn, train_script, takes_argument=takes_argument)
        else:
            assert train_script is not None
            script = train_script

        client_grpc = self._get_grpc_client(environment=environment)

        task_response = client_grpc.create_model_training_job(
            script=script,
            function_name=fn_name,
            experiment_name=experiment_name,
            config=config_str,
            branch=branch,
            resources=resources,
            env_overrides=env_overrides,
            enable_profiling=enable_profiling,
        )

        client_grpc.follow_model_training_job(operation_id=task_response.task_id)

        return CreateModelTrainingJobResponse(success=True, task_id=task_response.task_id)

    def trigger_aggregate_backfill(
        self,
        features: list[str],
        lower_bound: datetime | None = None,
        upper_bound: datetime | None = None,
        resolver: str | None = None,
        query_tags: list[str] | None = None,
        store_offline: bool | None = None,
        allow_empty_tiles: bool = True,
        exact: bool = False,
        enable_profiling: bool = False,
        resource_group: str | None = None,
        input_sql: str | None = None,
        num_shards: int | None = None,
        plan_only: bool = False,
        store_online_summaries: bool | None = None,
        branch: str | None = None,
        overlay_branch_tiles: bool | None = None,
    ) -> AggregateBackfillResponse:
        return self._grpc_client.trigger_aggregate_backfill(
            features=features,
            lower_bound=lower_bound,
            upper_bound=upper_bound,
            resolver=resolver,
            query_tags=query_tags,
            store_offline=store_offline,
            allow_empty_tiles=allow_empty_tiles,
            exact=exact,
            enable_profiling=enable_profiling,
            resource_group=resource_group,
            input_sql=input_sql,
            num_shards=num_shards,
            plan_only=plan_only,
            store_online_summaries=store_online_summaries,
            branch=branch,
            overlay_branch_tiles=overlay_branch_tiles,
        )

    def _workflow_auth_context(
        self, environment: Optional[EnvironmentId]
    ) -> tuple[str | None, ChalkAuthorization, str | None]:
        """Returns (api_server, authorization, environment_id) for reaching the
        environment's workflow orchestrator.

        `authorization` reads the client's current Authorization header on every call, so a
        long-lived orchestrator connection that fetches new access tokens keeps working after the
        header it started with expires. Asked to renew, it does what a rejected request does
        elsewhere in this client: re-read a rotating web identity token or exchange credentials
        again. A caller-supplied header is passed through unchanged and never renewed.
        """
        if (
            self._web_identity_token_file is None
            and self._access_token is None
            and not self._has_authorization_header()
        ):
            self._exchange_credentials()

        def current_headers() -> MutableMapping[str, str]:
            return self._get_headers(
                environment_override=environment,
                preview_deployment_id=None,
                branch=None,
                metadata_request=True,
            )

        def authorization(renew: bool) -> str | None:
            if renew and not self._has_authorization_header():
                if self._web_identity_token_file is not None:
                    invalidate_web_identity_token(self._web_identity_token_file)
                else:
                    self._exchange_credentials()
            return current_headers().get("Authorization")

        return self._api_server, authorization, current_headers().get(CHALK_ENV_ID_HEADER)

    def trigger_workflow(
        self,
        workflow: WorkflowDefinition | str,
        input: Optional[Mapping[str, Any]] = None,
        *,
        workflow_id: Optional[str] = None,
        environment: Optional[EnvironmentId] = None,
        wait: bool = False,
        task_queue: Optional[str] = None,
    ) -> Union[WorkflowRunHandle, Any]:
        from chalk.workflows import _remote

        api_server, authorization, environment_id = self._workflow_auth_context(environment)
        return _remote.trigger_workflow(
            workflow,
            input,
            api_server=api_server,
            authorization=authorization,
            environment_id=environment_id,
            workflow_id=workflow_id,
            task_queue=task_queue,
            wait=wait,
        )

    def send_workflow_message(
        self,
        workflow_id: str,
        name: str,
        payload: Any = None,
        *,
        run_id: Optional[str] = None,
        environment: Optional[EnvironmentId] = None,
    ) -> None:
        from chalk.workflows import _remote

        api_server, authorization, environment_id = self._workflow_auth_context(environment)
        _remote.send_message(
            workflow_id,
            name,
            payload,
            run_id=run_id,
            api_server=api_server,
            bearer_token=authorization(False),
            environment_id=environment_id,
        )

    def cancel_workflow(
        self,
        workflow_id: str,
        *,
        run_id: Optional[str] = None,
        reason: Optional[str] = None,
        environment: Optional[EnvironmentId] = None,
    ) -> None:
        from chalk.workflows import _remote

        api_server, authorization, environment_id = self._workflow_auth_context(environment)
        _remote.cancel_workflow(
            workflow_id,
            run_id=run_id,
            reason=reason,
            api_server=api_server,
            bearer_token=authorization(False),
            environment_id=environment_id,
        )

    def run_workflow(
        self,
        workflow: WorkflowDefinition,
        input: Optional[Mapping[str, Any]] = None,
        *,
        workflow_id: Optional[str] = None,
        environment: Optional[EnvironmentId] = None,
    ) -> Any:
        from chalk.workflows import _remote

        api_server, authorization, environment_id = self._workflow_auth_context(environment)
        return _remote.run_workflow(
            workflow,
            input,
            api_server=api_server,
            authorization=authorization,
            environment_id=environment_id,
            workflow_id=workflow_id,
        )

    def list_team_members(self, include_deactivated: bool = False) -> "list[TeamMember]":
        return self._grpc_client.list_team_members(include_deactivated=include_deactivated)


def _check_exclusive_options(options: dict[str, Any | None]):
    filled_options = {k: v for k, v in options.items() if v is not None}
    if len(filled_options) > 1:
        raise ValueError(
            f"Only one of the options: {', '.join(filled_options.keys())} can be specified (they are mutually exclusive options)."
        )
