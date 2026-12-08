from chalk._gen.chalk.auth.v1 import permissions_pb2 as _permissions_pb2
from chalk._gen.chalk.common.v1 import chalk_error_pb2 as _chalk_error_pb2
from chalk._gen.chalk.common.v1 import column_profile_pb2 as _column_profile_pb2
from chalk._gen.chalk.common.v1 import resources_pb2 as _resources_pb2
from chalk._gen.chalk.common.v2 import table_pb2 as _table_pb2
from chalk._gen.chalk.utils.v1 import sensitive_pb2 as _sensitive_pb2
from google.protobuf import struct_pb2 as _struct_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import (
    ClassVar as _ClassVar,
    Iterable as _Iterable,
    Mapping as _Mapping,
    Optional as _Optional,
    Union as _Union,
)

DESCRIPTOR: _descriptor.FileDescriptor

class ExecuteSqlAsyncExecutionMode(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    EXECUTE_SQL_ASYNC_EXECUTION_MODE_UNSPECIFIED: _ClassVar[ExecuteSqlAsyncExecutionMode]
    EXECUTE_SQL_ASYNC_EXECUTION_MODE_IN_PROCESS: _ClassVar[ExecuteSqlAsyncExecutionMode]
    EXECUTE_SQL_ASYNC_EXECUTION_MODE_ASYNC: _ClassVar[ExecuteSqlAsyncExecutionMode]

EXECUTE_SQL_ASYNC_EXECUTION_MODE_UNSPECIFIED: ExecuteSqlAsyncExecutionMode
EXECUTE_SQL_ASYNC_EXECUTION_MODE_IN_PROCESS: ExecuteSqlAsyncExecutionMode
EXECUTE_SQL_ASYNC_EXECUTION_MODE_ASYNC: ExecuteSqlAsyncExecutionMode

class SqlQueryInfo(_message.Message):
    __slots__ = ("operation_id", "created_at", "finished_at")
    OPERATION_ID_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    FINISHED_AT_FIELD_NUMBER: _ClassVar[int]
    operation_id: str
    created_at: _timestamp_pb2.Timestamp
    finished_at: _timestamp_pb2.Timestamp
    def __init__(
        self,
        operation_id: _Optional[str] = ...,
        created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        finished_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...

class ExecuteSqlSyncQueryRequestOptions(_message.Message):
    __slots__ = ("resource_group", "return_arrow_ipc")
    RESOURCE_GROUP_FIELD_NUMBER: _ClassVar[int]
    RETURN_ARROW_IPC_FIELD_NUMBER: _ClassVar[int]
    resource_group: str
    return_arrow_ipc: bool
    def __init__(self, resource_group: _Optional[str] = ..., return_arrow_ipc: bool = ...) -> None: ...

class ExecuteSqlAsyncQueryRequestOptions(_message.Message):
    __slots__ = ("execution_mode", "resource_group", "env_overrides", "resources", "enable_profiling", "branch")
    class EnvOverridesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    EXECUTION_MODE_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_GROUP_FIELD_NUMBER: _ClassVar[int]
    ENV_OVERRIDES_FIELD_NUMBER: _ClassVar[int]
    RESOURCES_FIELD_NUMBER: _ClassVar[int]
    ENABLE_PROFILING_FIELD_NUMBER: _ClassVar[int]
    BRANCH_FIELD_NUMBER: _ClassVar[int]
    execution_mode: ExecuteSqlAsyncExecutionMode
    resource_group: str
    env_overrides: _containers.ScalarMap[str, str]
    resources: _resources_pb2.ResourceRequests
    enable_profiling: bool
    branch: str
    def __init__(
        self,
        execution_mode: _Optional[_Union[ExecuteSqlAsyncExecutionMode, str]] = ...,
        resource_group: _Optional[str] = ...,
        env_overrides: _Optional[_Mapping[str, str]] = ...,
        resources: _Optional[_Union[_resources_pb2.ResourceRequests, _Mapping]] = ...,
        enable_profiling: bool = ...,
        branch: _Optional[str] = ...,
    ) -> None: ...

class ExecuteSqlResultPersistenceSettings(_message.Message):
    __slots__ = ("enabled", "incremental", "discard_results")
    ENABLED_FIELD_NUMBER: _ClassVar[int]
    INCREMENTAL_FIELD_NUMBER: _ClassVar[int]
    DISCARD_RESULTS_FIELD_NUMBER: _ClassVar[int]
    enabled: bool
    incremental: bool
    discard_results: bool
    def __init__(self, enabled: bool = ..., incremental: bool = ..., discard_results: bool = ...) -> None: ...

class GetOfflineQueryInputsRequest(_message.Message):
    __slots__ = ("revision_id", "offline_query_id", "resource_group")
    REVISION_ID_FIELD_NUMBER: _ClassVar[int]
    OFFLINE_QUERY_ID_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_GROUP_FIELD_NUMBER: _ClassVar[int]
    revision_id: str
    offline_query_id: str
    resource_group: str
    def __init__(
        self,
        revision_id: _Optional[str] = ...,
        offline_query_id: _Optional[str] = ...,
        resource_group: _Optional[str] = ...,
    ) -> None: ...

class GetOfflineQueryInputsResponse(_message.Message):
    __slots__ = ("response", "generated_query")
    RESPONSE_FIELD_NUMBER: _ClassVar[int]
    GENERATED_QUERY_FIELD_NUMBER: _ClassVar[int]
    response: ExecuteSqlQueryResponse
    generated_query: str
    def __init__(
        self,
        response: _Optional[_Union[ExecuteSqlQueryResponse, _Mapping]] = ...,
        generated_query: _Optional[str] = ...,
    ) -> None: ...

class GetOfflineQueryPreviewRequest(_message.Message):
    __slots__ = ("revision_id", "offline_query_id", "resource_group")
    REVISION_ID_FIELD_NUMBER: _ClassVar[int]
    OFFLINE_QUERY_ID_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_GROUP_FIELD_NUMBER: _ClassVar[int]
    revision_id: str
    offline_query_id: str
    resource_group: str
    def __init__(
        self,
        revision_id: _Optional[str] = ...,
        offline_query_id: _Optional[str] = ...,
        resource_group: _Optional[str] = ...,
    ) -> None: ...

class GetOfflineQueryPreviewResponse(_message.Message):
    __slots__ = ("response", "generated_query")
    RESPONSE_FIELD_NUMBER: _ClassVar[int]
    GENERATED_QUERY_FIELD_NUMBER: _ClassVar[int]
    response: ExecuteSqlQueryResponse
    generated_query: str
    def __init__(
        self,
        response: _Optional[_Union[ExecuteSqlQueryResponse, _Mapping]] = ...,
        generated_query: _Optional[str] = ...,
    ) -> None: ...

class GetOfflineQueryStatsRequest(_message.Message):
    __slots__ = ("revision_id", "offline_query_id", "resource_group")
    REVISION_ID_FIELD_NUMBER: _ClassVar[int]
    OFFLINE_QUERY_ID_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_GROUP_FIELD_NUMBER: _ClassVar[int]
    revision_id: str
    offline_query_id: str
    resource_group: str
    def __init__(
        self,
        revision_id: _Optional[str] = ...,
        offline_query_id: _Optional[str] = ...,
        resource_group: _Optional[str] = ...,
    ) -> None: ...

class GetOfflineQueryStatsResponse(_message.Message):
    __slots__ = ("response", "generated_query")
    RESPONSE_FIELD_NUMBER: _ClassVar[int]
    GENERATED_QUERY_FIELD_NUMBER: _ClassVar[int]
    response: ExecuteSqlQueryResponse
    generated_query: str
    def __init__(
        self,
        response: _Optional[_Union[ExecuteSqlQueryResponse, _Mapping]] = ...,
        generated_query: _Optional[str] = ...,
    ) -> None: ...

class ExecuteSqlQueryRequest(_message.Message):
    __slots__ = (
        "query",
        "correlation_id",
        "persistence_settings",
        "max_memory_bytes",
        "datasource_name",
        "sync_options",
        "async_options",
        "compilation_options",
        "column_profile_options",
        "tables",
        "metadata",
        "use_rust_sql_parser",
    )
    class CompilationOptionsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: _struct_pb2.Value
        def __init__(
            self, key: _Optional[str] = ..., value: _Optional[_Union[_struct_pb2.Value, _Mapping]] = ...
        ) -> None: ...

    class TablesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: _table_pb2.Table
        def __init__(
            self, key: _Optional[str] = ..., value: _Optional[_Union[_table_pb2.Table, _Mapping]] = ...
        ) -> None: ...

    class MetadataEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    QUERY_FIELD_NUMBER: _ClassVar[int]
    CORRELATION_ID_FIELD_NUMBER: _ClassVar[int]
    PERSISTENCE_SETTINGS_FIELD_NUMBER: _ClassVar[int]
    MAX_MEMORY_BYTES_FIELD_NUMBER: _ClassVar[int]
    DATASOURCE_NAME_FIELD_NUMBER: _ClassVar[int]
    SYNC_OPTIONS_FIELD_NUMBER: _ClassVar[int]
    ASYNC_OPTIONS_FIELD_NUMBER: _ClassVar[int]
    COMPILATION_OPTIONS_FIELD_NUMBER: _ClassVar[int]
    COLUMN_PROFILE_OPTIONS_FIELD_NUMBER: _ClassVar[int]
    TABLES_FIELD_NUMBER: _ClassVar[int]
    METADATA_FIELD_NUMBER: _ClassVar[int]
    USE_RUST_SQL_PARSER_FIELD_NUMBER: _ClassVar[int]
    query: str
    correlation_id: str
    persistence_settings: ExecuteSqlResultPersistenceSettings
    max_memory_bytes: int
    datasource_name: str
    sync_options: ExecuteSqlSyncQueryRequestOptions
    async_options: ExecuteSqlAsyncQueryRequestOptions
    compilation_options: _containers.MessageMap[str, _struct_pb2.Value]
    column_profile_options: _column_profile_pb2.ColumnProfileOptions
    tables: _containers.MessageMap[str, _table_pb2.Table]
    metadata: _containers.ScalarMap[str, str]
    use_rust_sql_parser: bool
    def __init__(
        self,
        query: _Optional[str] = ...,
        correlation_id: _Optional[str] = ...,
        persistence_settings: _Optional[_Union[ExecuteSqlResultPersistenceSettings, _Mapping]] = ...,
        max_memory_bytes: _Optional[int] = ...,
        datasource_name: _Optional[str] = ...,
        sync_options: _Optional[_Union[ExecuteSqlSyncQueryRequestOptions, _Mapping]] = ...,
        async_options: _Optional[_Union[ExecuteSqlAsyncQueryRequestOptions, _Mapping]] = ...,
        compilation_options: _Optional[_Mapping[str, _struct_pb2.Value]] = ...,
        column_profile_options: _Optional[_Union[_column_profile_pb2.ColumnProfileOptions, _Mapping]] = ...,
        tables: _Optional[_Mapping[str, _table_pb2.Table]] = ...,
        metadata: _Optional[_Mapping[str, str]] = ...,
        use_rust_sql_parser: bool = ...,
    ) -> None: ...

class CancelSqlQueryRequest(_message.Message):
    __slots__ = ("operation_id",)
    OPERATION_ID_FIELD_NUMBER: _ClassVar[int]
    operation_id: str
    def __init__(self, operation_id: _Optional[str] = ...) -> None: ...

class CancelSqlQueryResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class SignedOutputUris(_message.Message):
    __slots__ = ("uris",)
    URIS_FIELD_NUMBER: _ClassVar[int]
    uris: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, uris: _Optional[_Iterable[str]] = ...) -> None: ...

class ExecuteSqlSyncQueryResponsePayload(_message.Message):
    __slots__ = ("parquet_response", "arrow_ipc", "signed_output_uris")
    PARQUET_RESPONSE_FIELD_NUMBER: _ClassVar[int]
    ARROW_IPC_FIELD_NUMBER: _ClassVar[int]
    SIGNED_OUTPUT_URIS_FIELD_NUMBER: _ClassVar[int]
    parquet_response: bytes
    arrow_ipc: bytes
    signed_output_uris: SignedOutputUris
    def __init__(
        self,
        parquet_response: _Optional[bytes] = ...,
        arrow_ipc: _Optional[bytes] = ...,
        signed_output_uris: _Optional[_Union[SignedOutputUris, _Mapping]] = ...,
    ) -> None: ...

class ExecuteSqlAsyncQueryResponsePayload(_message.Message):
    __slots__ = ("operation_id", "execution_mode")
    OPERATION_ID_FIELD_NUMBER: _ClassVar[int]
    EXECUTION_MODE_FIELD_NUMBER: _ClassVar[int]
    operation_id: str
    execution_mode: ExecuteSqlAsyncExecutionMode
    def __init__(
        self,
        operation_id: _Optional[str] = ...,
        execution_mode: _Optional[_Union[ExecuteSqlAsyncExecutionMode, str]] = ...,
    ) -> None: ...

class ExecuteSqlQueryResponse(_message.Message):
    __slots__ = (
        "query_id",
        "parquet",
        "sync_payload",
        "async_payload",
        "errors",
        "performance_summary",
        "column_profiles",
    )
    QUERY_ID_FIELD_NUMBER: _ClassVar[int]
    PARQUET_FIELD_NUMBER: _ClassVar[int]
    SYNC_PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    ASYNC_PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    ERRORS_FIELD_NUMBER: _ClassVar[int]
    PERFORMANCE_SUMMARY_FIELD_NUMBER: _ClassVar[int]
    COLUMN_PROFILES_FIELD_NUMBER: _ClassVar[int]
    query_id: str
    parquet: bytes
    sync_payload: ExecuteSqlSyncQueryResponsePayload
    async_payload: ExecuteSqlAsyncQueryResponsePayload
    errors: _containers.RepeatedCompositeFieldContainer[_chalk_error_pb2.ChalkError]
    performance_summary: str
    column_profiles: _containers.RepeatedCompositeFieldContainer[_column_profile_pb2.ColumnProfile]
    def __init__(
        self,
        query_id: _Optional[str] = ...,
        parquet: _Optional[bytes] = ...,
        sync_payload: _Optional[_Union[ExecuteSqlSyncQueryResponsePayload, _Mapping]] = ...,
        async_payload: _Optional[_Union[ExecuteSqlAsyncQueryResponsePayload, _Mapping]] = ...,
        errors: _Optional[_Iterable[_Union[_chalk_error_pb2.ChalkError, _Mapping]]] = ...,
        performance_summary: _Optional[str] = ...,
        column_profiles: _Optional[_Iterable[_Union[_column_profile_pb2.ColumnProfile, _Mapping]]] = ...,
    ) -> None: ...

class ExecuteSqlQueryStreamRequest(_message.Message):
    __slots__ = ("request",)
    REQUEST_FIELD_NUMBER: _ClassVar[int]
    request: ExecuteSqlQueryRequest
    def __init__(self, request: _Optional[_Union[ExecuteSqlQueryRequest, _Mapping]] = ...) -> None: ...

class ExecuteSqlQueryStreamResponse(_message.Message):
    __slots__ = ("query_id", "started", "chunk", "completed", "progress")
    QUERY_ID_FIELD_NUMBER: _ClassVar[int]
    STARTED_FIELD_NUMBER: _ClassVar[int]
    CHUNK_FIELD_NUMBER: _ClassVar[int]
    COMPLETED_FIELD_NUMBER: _ClassVar[int]
    PROGRESS_FIELD_NUMBER: _ClassVar[int]
    query_id: str
    started: SqlQueryStreamStarted
    chunk: SqlQueryResultChunk
    completed: SqlQueryStreamCompleted
    progress: SqlQueryResultProgress
    def __init__(
        self,
        query_id: _Optional[str] = ...,
        started: _Optional[_Union[SqlQueryStreamStarted, _Mapping]] = ...,
        chunk: _Optional[_Union[SqlQueryResultChunk, _Mapping]] = ...,
        completed: _Optional[_Union[SqlQueryStreamCompleted, _Mapping]] = ...,
        progress: _Optional[_Union[SqlQueryResultProgress, _Mapping]] = ...,
    ) -> None: ...

class SqlQueryStreamStarted(_message.Message):
    __slots__ = ("arrow_schema",)
    ARROW_SCHEMA_FIELD_NUMBER: _ClassVar[int]
    arrow_schema: bytes
    def __init__(self, arrow_schema: _Optional[bytes] = ...) -> None: ...

class SqlQueryResultChunk(_message.Message):
    __slots__ = ("parquet", "chunk_index", "num_rows")
    PARQUET_FIELD_NUMBER: _ClassVar[int]
    CHUNK_INDEX_FIELD_NUMBER: _ClassVar[int]
    NUM_ROWS_FIELD_NUMBER: _ClassVar[int]
    parquet: bytes
    chunk_index: int
    num_rows: int
    def __init__(
        self, parquet: _Optional[bytes] = ..., chunk_index: _Optional[int] = ..., num_rows: _Optional[int] = ...
    ) -> None: ...

class SqlQueryStreamCompleted(_message.Message):
    __slots__ = ("errors", "performance_summary", "total_rows", "column_profiles")
    ERRORS_FIELD_NUMBER: _ClassVar[int]
    PERFORMANCE_SUMMARY_FIELD_NUMBER: _ClassVar[int]
    TOTAL_ROWS_FIELD_NUMBER: _ClassVar[int]
    COLUMN_PROFILES_FIELD_NUMBER: _ClassVar[int]
    errors: _containers.RepeatedCompositeFieldContainer[_chalk_error_pb2.ChalkError]
    performance_summary: str
    total_rows: int
    column_profiles: _containers.RepeatedCompositeFieldContainer[_column_profile_pb2.ColumnProfile]
    def __init__(
        self,
        errors: _Optional[_Iterable[_Union[_chalk_error_pb2.ChalkError, _Mapping]]] = ...,
        performance_summary: _Optional[str] = ...,
        total_rows: _Optional[int] = ...,
        column_profiles: _Optional[_Iterable[_Union[_column_profile_pb2.ColumnProfile, _Mapping]]] = ...,
    ) -> None: ...

class SqlQueryResultProgress(_message.Message):
    __slots__ = ("attempt_id", "partitions", "rows", "completed", "rows_produced")
    ATTEMPT_ID_FIELD_NUMBER: _ClassVar[int]
    PARTITIONS_FIELD_NUMBER: _ClassVar[int]
    ROWS_FIELD_NUMBER: _ClassVar[int]
    COMPLETED_FIELD_NUMBER: _ClassVar[int]
    ROWS_PRODUCED_FIELD_NUMBER: _ClassVar[int]
    attempt_id: str
    partitions: int
    rows: int
    completed: SqlQueryStreamCompleted
    rows_produced: int
    def __init__(
        self,
        attempt_id: _Optional[str] = ...,
        partitions: _Optional[int] = ...,
        rows: _Optional[int] = ...,
        completed: _Optional[_Union[SqlQueryStreamCompleted, _Mapping]] = ...,
        rows_produced: _Optional[int] = ...,
    ) -> None: ...

class ReadSqlQueryResultsRequest(_message.Message):
    __slots__ = (
        "operation_id",
        "attempt_id",
        "partition",
        "row_offset",
        "max_rows",
        "metadata_only",
        "after_partitions",
        "wait_timeout_ms",
    )
    OPERATION_ID_FIELD_NUMBER: _ClassVar[int]
    ATTEMPT_ID_FIELD_NUMBER: _ClassVar[int]
    PARTITION_FIELD_NUMBER: _ClassVar[int]
    ROW_OFFSET_FIELD_NUMBER: _ClassVar[int]
    MAX_ROWS_FIELD_NUMBER: _ClassVar[int]
    METADATA_ONLY_FIELD_NUMBER: _ClassVar[int]
    AFTER_PARTITIONS_FIELD_NUMBER: _ClassVar[int]
    WAIT_TIMEOUT_MS_FIELD_NUMBER: _ClassVar[int]
    operation_id: str
    attempt_id: str
    partition: int
    row_offset: int
    max_rows: int
    metadata_only: bool
    after_partitions: int
    wait_timeout_ms: int
    def __init__(
        self,
        operation_id: _Optional[str] = ...,
        attempt_id: _Optional[str] = ...,
        partition: _Optional[int] = ...,
        row_offset: _Optional[int] = ...,
        max_rows: _Optional[int] = ...,
        metadata_only: bool = ...,
        after_partitions: _Optional[int] = ...,
        wait_timeout_ms: _Optional[int] = ...,
    ) -> None: ...

class ReadSqlQueryResultsResponse(_message.Message):
    __slots__ = ("progress", "arrow_ipc", "next_partition", "next_row_offset", "page_rows")
    PROGRESS_FIELD_NUMBER: _ClassVar[int]
    ARROW_IPC_FIELD_NUMBER: _ClassVar[int]
    NEXT_PARTITION_FIELD_NUMBER: _ClassVar[int]
    NEXT_ROW_OFFSET_FIELD_NUMBER: _ClassVar[int]
    PAGE_ROWS_FIELD_NUMBER: _ClassVar[int]
    progress: SqlQueryResultProgress
    arrow_ipc: bytes
    next_partition: int
    next_row_offset: int
    page_rows: int
    def __init__(
        self,
        progress: _Optional[_Union[SqlQueryResultProgress, _Mapping]] = ...,
        arrow_ipc: _Optional[bytes] = ...,
        next_partition: _Optional[int] = ...,
        next_row_offset: _Optional[int] = ...,
        page_rows: _Optional[int] = ...,
    ) -> None: ...

class SqlQueryResultManifest(_message.Message):
    __slots__ = ("progress", "output_uri")
    PROGRESS_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_URI_FIELD_NUMBER: _ClassVar[int]
    progress: SqlQueryResultProgress
    output_uri: str
    def __init__(
        self, progress: _Optional[_Union[SqlQueryResultProgress, _Mapping]] = ..., output_uri: _Optional[str] = ...
    ) -> None: ...

class PlanSqlQueryRequest(_message.Message):
    __slots__ = ("query", "use_rust_sql_parser")
    QUERY_FIELD_NUMBER: _ClassVar[int]
    USE_RUST_SQL_PARSER_FIELD_NUMBER: _ClassVar[int]
    query: str
    use_rust_sql_parser: bool
    def __init__(self, query: _Optional[str] = ..., use_rust_sql_parser: bool = ...) -> None: ...

class PlanSqlQueryResponse(_message.Message):
    __slots__ = ("logical_plan", "query_plan_json", "errors")
    LOGICAL_PLAN_FIELD_NUMBER: _ClassVar[int]
    QUERY_PLAN_JSON_FIELD_NUMBER: _ClassVar[int]
    ERRORS_FIELD_NUMBER: _ClassVar[int]
    logical_plan: str
    query_plan_json: str
    errors: _containers.RepeatedCompositeFieldContainer[_chalk_error_pb2.ChalkError]
    def __init__(
        self,
        logical_plan: _Optional[str] = ...,
        query_plan_json: _Optional[str] = ...,
        errors: _Optional[_Iterable[_Union[_chalk_error_pb2.ChalkError, _Mapping]]] = ...,
    ) -> None: ...

class GetDbCatalogsRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class DbCatalogInfo(_message.Message):
    __slots__ = ("catalog_name", "catalog_type", "description", "backend", "supports_datasource_query")
    CATALOG_NAME_FIELD_NUMBER: _ClassVar[int]
    CATALOG_TYPE_FIELD_NUMBER: _ClassVar[int]
    DESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    BACKEND_FIELD_NUMBER: _ClassVar[int]
    SUPPORTS_DATASOURCE_QUERY_FIELD_NUMBER: _ClassVar[int]
    catalog_name: str
    catalog_type: str
    description: str
    backend: str
    supports_datasource_query: bool
    def __init__(
        self,
        catalog_name: _Optional[str] = ...,
        catalog_type: _Optional[str] = ...,
        description: _Optional[str] = ...,
        backend: _Optional[str] = ...,
        supports_datasource_query: bool = ...,
    ) -> None: ...

class GetDbCatalogsResponse(_message.Message):
    __slots__ = ("catalog_names", "catalogs", "errors")
    CATALOG_NAMES_FIELD_NUMBER: _ClassVar[int]
    CATALOGS_FIELD_NUMBER: _ClassVar[int]
    ERRORS_FIELD_NUMBER: _ClassVar[int]
    catalog_names: _containers.RepeatedScalarFieldContainer[str]
    catalogs: _containers.RepeatedCompositeFieldContainer[DbCatalogInfo]
    errors: _containers.RepeatedCompositeFieldContainer[_chalk_error_pb2.ChalkError]
    def __init__(
        self,
        catalog_names: _Optional[_Iterable[str]] = ...,
        catalogs: _Optional[_Iterable[_Union[DbCatalogInfo, _Mapping]]] = ...,
        errors: _Optional[_Iterable[_Union[_chalk_error_pb2.ChalkError, _Mapping]]] = ...,
    ) -> None: ...

class GetDbSchemasRequest(_message.Message):
    __slots__ = ("catalog", "db_schema_filter_pattern", "errors")
    CATALOG_FIELD_NUMBER: _ClassVar[int]
    DB_SCHEMA_FILTER_PATTERN_FIELD_NUMBER: _ClassVar[int]
    ERRORS_FIELD_NUMBER: _ClassVar[int]
    catalog: str
    db_schema_filter_pattern: str
    errors: _containers.RepeatedCompositeFieldContainer[_chalk_error_pb2.ChalkError]
    def __init__(
        self,
        catalog: _Optional[str] = ...,
        db_schema_filter_pattern: _Optional[str] = ...,
        errors: _Optional[_Iterable[_Union[_chalk_error_pb2.ChalkError, _Mapping]]] = ...,
    ) -> None: ...

class DbSchemaInfo(_message.Message):
    __slots__ = ("catalog_name", "db_schema_name")
    CATALOG_NAME_FIELD_NUMBER: _ClassVar[int]
    DB_SCHEMA_NAME_FIELD_NUMBER: _ClassVar[int]
    catalog_name: str
    db_schema_name: str
    def __init__(self, catalog_name: _Optional[str] = ..., db_schema_name: _Optional[str] = ...) -> None: ...

class GetDbSchemasResponse(_message.Message):
    __slots__ = ("schemas", "errors")
    SCHEMAS_FIELD_NUMBER: _ClassVar[int]
    ERRORS_FIELD_NUMBER: _ClassVar[int]
    schemas: _containers.RepeatedCompositeFieldContainer[DbSchemaInfo]
    errors: _containers.RepeatedCompositeFieldContainer[_chalk_error_pb2.ChalkError]
    def __init__(
        self,
        schemas: _Optional[_Iterable[_Union[DbSchemaInfo, _Mapping]]] = ...,
        errors: _Optional[_Iterable[_Union[_chalk_error_pb2.ChalkError, _Mapping]]] = ...,
    ) -> None: ...

class GetTablesRequest(_message.Message):
    __slots__ = ("catalog", "db_schema_filter_pattern", "table_name_filter_pattern", "include_schemas")
    CATALOG_FIELD_NUMBER: _ClassVar[int]
    DB_SCHEMA_FILTER_PATTERN_FIELD_NUMBER: _ClassVar[int]
    TABLE_NAME_FILTER_PATTERN_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_SCHEMAS_FIELD_NUMBER: _ClassVar[int]
    catalog: str
    db_schema_filter_pattern: str
    table_name_filter_pattern: str
    include_schemas: bool
    def __init__(
        self,
        catalog: _Optional[str] = ...,
        db_schema_filter_pattern: _Optional[str] = ...,
        table_name_filter_pattern: _Optional[str] = ...,
        include_schemas: bool = ...,
    ) -> None: ...

class TableInfo(_message.Message):
    __slots__ = ("catalog_name", "db_schema_name", "table_name", "table_arrow_schema")
    CATALOG_NAME_FIELD_NUMBER: _ClassVar[int]
    DB_SCHEMA_NAME_FIELD_NUMBER: _ClassVar[int]
    TABLE_NAME_FIELD_NUMBER: _ClassVar[int]
    TABLE_ARROW_SCHEMA_FIELD_NUMBER: _ClassVar[int]
    catalog_name: str
    db_schema_name: str
    table_name: str
    table_arrow_schema: bytes
    def __init__(
        self,
        catalog_name: _Optional[str] = ...,
        db_schema_name: _Optional[str] = ...,
        table_name: _Optional[str] = ...,
        table_arrow_schema: _Optional[bytes] = ...,
    ) -> None: ...

class GetTablesResponse(_message.Message):
    __slots__ = ("tables", "errors")
    TABLES_FIELD_NUMBER: _ClassVar[int]
    ERRORS_FIELD_NUMBER: _ClassVar[int]
    tables: _containers.RepeatedCompositeFieldContainer[TableInfo]
    errors: _containers.RepeatedCompositeFieldContainer[_chalk_error_pb2.ChalkError]
    def __init__(
        self,
        tables: _Optional[_Iterable[_Union[TableInfo, _Mapping]]] = ...,
        errors: _Optional[_Iterable[_Union[_chalk_error_pb2.ChalkError, _Mapping]]] = ...,
    ) -> None: ...

class SqlQueryProgressInfo(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class SqlQueryFailedInfo(_message.Message):
    __slots__ = ("errors",)
    ERRORS_FIELD_NUMBER: _ClassVar[int]
    errors: _containers.RepeatedCompositeFieldContainer[_chalk_error_pb2.ChalkError]
    def __init__(self, errors: _Optional[_Iterable[_Union[_chalk_error_pb2.ChalkError, _Mapping]]] = ...) -> None: ...

class PollSqlQueryRequest(_message.Message):
    __slots__ = ("operation_id", "column_profile_options")
    OPERATION_ID_FIELD_NUMBER: _ClassVar[int]
    COLUMN_PROFILE_OPTIONS_FIELD_NUMBER: _ClassVar[int]
    operation_id: str
    column_profile_options: _column_profile_pb2.ColumnProfileOptions
    def __init__(
        self,
        operation_id: _Optional[str] = ...,
        column_profile_options: _Optional[_Union[_column_profile_pb2.ColumnProfileOptions, _Mapping]] = ...,
    ) -> None: ...

class PollSqlQueryResponse(_message.Message):
    __slots__ = ("info", "progress", "response", "failed", "performance_summary_uri", "column_profiles")
    INFO_FIELD_NUMBER: _ClassVar[int]
    PROGRESS_FIELD_NUMBER: _ClassVar[int]
    RESPONSE_FIELD_NUMBER: _ClassVar[int]
    FAILED_FIELD_NUMBER: _ClassVar[int]
    PERFORMANCE_SUMMARY_URI_FIELD_NUMBER: _ClassVar[int]
    COLUMN_PROFILES_FIELD_NUMBER: _ClassVar[int]
    info: SqlQueryInfo
    progress: SqlQueryProgressInfo
    response: ExecuteSqlSyncQueryResponsePayload
    failed: SqlQueryFailedInfo
    performance_summary_uri: str
    column_profiles: _containers.RepeatedCompositeFieldContainer[_column_profile_pb2.ColumnProfile]
    def __init__(
        self,
        info: _Optional[_Union[SqlQueryInfo, _Mapping]] = ...,
        progress: _Optional[_Union[SqlQueryProgressInfo, _Mapping]] = ...,
        response: _Optional[_Union[ExecuteSqlSyncQueryResponsePayload, _Mapping]] = ...,
        failed: _Optional[_Union[SqlQueryFailedInfo, _Mapping]] = ...,
        performance_summary_uri: _Optional[str] = ...,
        column_profiles: _Optional[_Iterable[_Union[_column_profile_pb2.ColumnProfile, _Mapping]]] = ...,
    ) -> None: ...
