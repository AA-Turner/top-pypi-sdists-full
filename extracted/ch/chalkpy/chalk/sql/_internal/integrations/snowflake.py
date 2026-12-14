from __future__ import annotations

import base64
import collections
import concurrent.futures
import contextlib
import dataclasses
import functools
import io
import json
import os
import queue
import typing
import uuid
from typing import TYPE_CHECKING, Any, Callable, Mapping, NewType, Optional, Sequence, cast

import meteorjson
import packaging.version
import pyarrow
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from chalk.clogging import chalk_logger
from chalk.features import Feature
from chalk.features._encoding.converter import FeatureConverter
from chalk.integrations.named import create_integration_variable, load_integration_variable
from chalk.sql._internal.query_execution_parameters import QueryExecutionParameters
from chalk.sql._internal.query_registry import QUERY_REGISTRY, CancellableQuery
from chalk.sql._internal.sql_source import BaseSQLSource, SQLSourceKind, validate_dtypes_for_efficient_execution
from chalk.sql.finalized_query import FinalizedChalkQuery
from chalk.utils.collections import FrozenOrderedSet
from chalk.utils.df_utils import is_list_like, pa_array_to_pl_series
from chalk.utils.environment_parsing import env_var_bool
from chalk.utils.missing_dependency import missing_dependency_exception
from chalk.utils.pl_helpers import str_json_decode_compat
from chalk.utils.threading import DEFAULT_IO_EXECUTOR, MultiSemaphore, shutdown_prefetch_workers
from chalk.utils.tracing import safe_incr, safe_set_gauge

if TYPE_CHECKING:
    from snowflake.connector.connection import SnowflakeConnection
    from snowflake.connector.cursor import SnowflakeCursor
    from snowflake.connector.result_batch import ResultBatch
    from sqlalchemy.engine import Connection, Dialect
    from sqlalchemy.engine.url import URL
    from sqlalchemy.sql.ddl import CreateTable, DropTable
    from sqlalchemy.sql.schema import Table


@functools.cache
def _get_supported_sqlalchemy_types_for_pa_querying() -> tuple[type, ...]:
    """Return SQLAlchemy types supported by Snowflake Arrow execution."""
    try:
        import sqlalchemy as sa
    except ImportError:
        return ()

    return (
        sa.BigInteger,
        sa.Boolean,
        sa.BINARY,
        sa.BLOB,
        sa.LargeBinary,
        sa.Float,
        sa.Integer,
        sa.Time,
        sa.String,
        sa.Text,
        sa.VARBINARY,
        sa.DateTime,
        sa.Date,
        sa.SmallInteger,
        sa.BIGINT,
        sa.BOOLEAN,
        sa.CHAR,
        sa.DATETIME,
        sa.FLOAT,
        sa.INTEGER,
        sa.SMALLINT,
        sa.TEXT,
        sa.TIMESTAMP,
        sa.VARCHAR,
    )


@functools.lru_cache(None)
def _has_new_fetch_arrow_all():
    # The api for fetch arrow all changed in v3.7.0 to include force_return_table
    # See https://github.com/snowflakedb/snowflake-connector-python/blob/3cced62f2d31b84299b544222c836a275a6d45a2/src/snowflake/connector/cursor.py#L1344
    import snowflake.connector

    return packaging.version.parse(snowflake.connector.__version__) >= packaging.version.parse("3.7.0")


_WorkerId = NewType("_WorkerId", int)


def _stage_prefix(unload_job_identifier: str, snowflake_unload_stage: str) -> str:
    prefix = snowflake_unload_stage
    if not prefix.endswith("/"):
        prefix += "/"
    prefix += unload_job_identifier
    if not prefix.endswith("/"):
        prefix += "/"
    return prefix


def _rewrite_query_for_unload(
    sql: str, unload_job_identifier: str, snowflake_unload_stage: str, snowflake_storage_integration: Optional[str]
):
    rewritten_sql = sql.rstrip(";\n ")
    prefix = _stage_prefix(unload_job_identifier, snowflake_unload_stage)
    storage_integration_clause = (
        f'STORAGE_INTEGRATION = "{snowflake_storage_integration}" '
        if snowflake_storage_integration is not None and not prefix.startswith("@")
        else ""
    )
    # Named stages start with '@' and are bare identifiers — must not be quoted.
    # External cloud URLs (s3://, gcs://, azure://, etc.) are string literals and must be single-quoted.
    # See: https://docs.snowflake.com/en/sql-reference/sql/copy-into-location
    quoted_prefix = prefix if prefix.startswith("@") else f"'{prefix}'"
    new_query = f"""
    COPY INTO {quoted_prefix} FROM ({rewritten_sql}) {storage_integration_clause}file_format = (type = 'parquet') overwrite=true header=true; /* {json.dumps({"unload_job_identifier": unload_job_identifier})} */
    """
    return new_query


_UNLOAD_UNSUPPORTED_TIMESTAMP_TYPE_NAMES = FrozenOrderedSet(("TIMESTAMP_LTZ", "TIMESTAMP_TZ"))


def _rewrite_tz_timestamps_to_ntz_for_unload(
    cursor: SnowflakeCursor,
    sql: str,
    named_params: Mapping[str, Any],
    dialect: Dialect,
) -> str:
    """Snowflake refuses to unload TIMESTAMP_LTZ/TZ columns to Parquet (error 100171).

    Wraps ``sql`` in a projection that normalizes any TZ-typed result column to its UTC
    instant as TIMESTAMP_NTZ, leaving every other column (name, order, and type) as-is.
    Column types come from a describe-only round trip, so this also covers text queries
    with no SQLAlchemy type information. Returns ``sql`` unchanged when no TZ column
    exists or when the result shape cannot be projected safely (duplicate column names,
    describe failure) — in those cases the COPY INTO keeps its current behavior.
    """
    if env_var_bool("CHALK_SNOWFLAKE_UNLOAD_DISABLE_TZ_TIMESTAMP_REWRITE"):
        return sql
    try:
        import sqlalchemy as sa
        from snowflake.connector.constants import FIELD_ID_TO_NAME
        from sqlalchemy.sql.elements import quoted_name

        from chalk.sql._internal.integrations.snowflake_compiler_overrides import snowflake_timestamp_to_utc_ntz
    except ImportError:
        raise missing_dependency_exception("chalkpy[snowflake]")
    try:
        described = cursor.describe(sql, named_params)
    except Exception:
        chalk_logger.warning("Failed to describe the Snowflake unload query; unloading it unmodified.", exc_info=True)
        return sql
    column_names = [c.name for c in described]
    tz_column_names = {
        c.name for c in described if FIELD_ID_TO_NAME.get(c.type_code) in _UNLOAD_UNSUPPORTED_TIMESTAMP_TYPE_NAMES
    }
    if not tz_column_names:
        return sql
    if len(set(column_names)) != len(column_names):
        chalk_logger.warning(
            "The Snowflake unload query returns TIMESTAMP_LTZ/TZ columns, which Snowflake cannot unload"
            + " to Parquet, but its duplicate column names prevent rewriting them to TIMESTAMP_NTZ;"
            + " unloading it unmodified."
        )
        return sql
    projections: list[Any] = []
    for name in column_names:
        column = sa.column(quoted_name(name, quote=True))
        if name in tz_column_names:
            projections.append(snowflake_timestamp_to_utc_ntz(column).label(quoted_name(name, quote=True)))
        else:
            projections.append(column)
    select_clause = str(sa.select(*projections).compile(dialect=dialect))
    return f"{select_clause} FROM ({sql.rstrip('; ' + chr(10))})"


class ResultHandle(typing.Protocol):
    @property
    def estimated_uncompressed_size(self) -> int | None:
        return None

    def to_arrow(self, connection: SnowflakeConnection | None) -> pyarrow.Table: ...


@dataclasses.dataclass(frozen=True)
class ResultBatchResultHandle(ResultHandle):
    result_batch: ResultBatch

    @property
    def estimated_uncompressed_size(self) -> int | None:
        return self.result_batch.uncompressed_size

    @property
    def num_rows(self) -> int | None:
        return self.result_batch.rowcount

    def to_arrow(self, connection: SnowflakeConnection | None):
        from snowflake.connector.result_batch import ArrowResultBatch

        if isinstance(self.result_batch, ArrowResultBatch):
            return self.result_batch.to_arrow(connection)
        else:
            return self.result_batch.to_arrow()


@dataclasses.dataclass
class UnloadedStorageFileResultHandle(ResultHandle):
    uri: str
    compressed_size: int

    def __post_init__(self):
        # Snowflake unload storage locations may point to gcs:// instead of gs://, since gcs:// is recognized
        # by Snowflake (see https://docs.snowflake.com/en/user-guide/data-load-gcs-config).
        # Support for gcs:// is not normalized across other GCS libraries, so we coerce to gs:// here.
        if self.uri.startswith("gcs://"):
            normalized_uri = "gs://" + self.uri[len("gcs://") :]
            self.uri = normalized_uri

    @property
    def estimated_uncompressed_size(self) -> int | None:
        # this is a (hopefully) conservative estimate.
        return self.compressed_size * 8

    def to_arrow(self, connection: SnowflakeConnection | None):
        import polars as pl

        chalk_logger.info(f"Loading table from {self.uri}")
        return pl.read_parquet(source=self.uri).to_arrow()


def _align_table_to_expected_schema(tbl: pa.Table, expected_output_schema: pa.Schema) -> list[pa.Array]:
    """Project tbl onto expected_output_schema.

    Falls back to case-insensitive name matching for Snowflake's uppercase-folded identifiers; missing or ambiguously-cased columns become nulls.
    """
    exact_names = set(tbl.schema.names)
    ci_groups: dict[str, list[str]] = collections.defaultdict(list)
    for name in tbl.schema.names:
        ci_groups[name.lower()].append(name)

    def resolve(name: str) -> str | None:
        if name in exact_names:
            return name
        matches = ci_groups.get(name.lower(), [])
        return matches[0] if len(matches) == 1 else None

    arrays: list[pa.Array] = []
    for field in expected_output_schema:
        actual_name = resolve(field.name)
        if actual_name is None:
            arrays.append(pa.nulls(len(tbl), field.type))
            continue
        col = tbl.column(actual_name)
        if col.type != field.type:
            col = pc.cast(col, field.type)
        if isinstance(col, pa.ChunkedArray):
            col = col.combine_chunks()
        arrays.append(col)
    return arrays


_SNOWFLAKE_ACCOUNT_ID_NAME = "SNOWFLAKE_ACCOUNT_ID"
_SNOWFLAKE_WAREHOUSE_NAME = "SNOWFLAKE_WAREHOUSE"
_SNOWFLAKE_USER_NAME = "SNOWFLAKE_USER"
_SNOWFLAKE_PASSWORD_NAME = "SNOWFLAKE_PASSWORD"
_SNOWFLAKE_DATABASE_NAME = "SNOWFLAKE_DATABASE"
_SNOWFLAKE_SCHEMA_NAME = "SNOWFLAKE_SCHEMA"
_SNOWFLAKE_ROLE_NAME = "SNOWFLAKE_ROLE"
_SNOWFLAKE_PRIVATE_KEY_B64_NAME = "SNOWFLAKE_PRIVATE_KEY_B64"
_SNOWFLAKE_UNLOAD_STAGE_NAME = "SNOWFLAKE_UNLOAD_STAGE"
_SNOWFLAKE_UNLOAD_STORAGE_INTEGRATION_NAME = "SNOWFLAKE_UNLOAD_STORAGE_INTEGRATION"
_SNOWFLAKE_UNLOAD_EXTERNAL_LOCATION_NAME = "SNOWFLAKE_UNLOAD_EXTERNAL_LOCATION"
_SNOWFLAKE_WAREHOUSE_BY_RESOURCE_GROUP_NAME = "SNOWFLAKE_WAREHOUSE_BY_RESOURCE_GROUP"
# The default resource group has several spellings, and a process outside any resource group has none.
# The fixed order keeps a mapping with several default spellings resolving the same way everywhere.
_DEFAULT_RESOURCE_GROUP_KEYS = ("default", "default_resource_group", "")


def _load_integration_engine_args(name: Optional[str], override: Optional[Mapping[str, str]]) -> dict[str, Any]:
    """Read a named integration's ENGINE_ARGUMENTS JSON, i.e. the config set in the dashboard."""
    raw = load_integration_variable(integration_name=name, name="ENGINE_ARGUMENTS", override=override)
    if raw is None:
        return {}
    engine_args = json.loads(raw)
    if not isinstance(engine_args, dict):
        raise ValueError(f"ENGINE_ARGUMENTS for integration {name!r} must be a JSON object")
    return cast("dict[str, Any]", engine_args)


def _parse_warehouse_by_resource_group(raw: str) -> dict[str, str]:
    if not raw.strip():
        return {}
    parsed = json.loads(raw)
    if not isinstance(parsed, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in parsed.items()):
        raise ValueError(f"{_SNOWFLAKE_WAREHOUSE_BY_RESOURCE_GROUP_NAME} must be a JSON object of strings to strings")
    return cast("dict[str, str]", parsed)


class SnowflakeCancellableQuery(CancellableQuery):
    def __init__(self):
        super().__init__()

    def cancel(self) -> None:
        chalk_logger.info("Cancelling Snowflake query")
        # TODO: Implement cancellation
        pass


class SnowflakeSourceImpl(BaseSQLSource):
    def __init__(
        self,
        *,
        name: Optional[str] = None,
        account_identifier: Optional[str] = None,
        warehouse: Optional[str] = None,
        user: Optional[str] = None,
        password: Optional[str] = None,
        db: Optional[str] = None,
        schema: Optional[str] = None,
        role: Optional[str] = None,
        private_key_b64: Optional[str] = None,
        unload_stage: Optional[str] = None,
        unload_storage_integration: Optional[str] = None,
        unload_external_location: Optional[str] = None,
        engine_args: Optional[dict[str, Any]] = None,
        executor: Optional[concurrent.futures.ThreadPoolExecutor] = None,
        integration_variable_override: Optional[Mapping[str, str]] = None,
        permission_tags: list[str] | None = None,
        warehouse_by_resource_group: Optional[Mapping[str, str]] = None,
    ):
        try:
            import snowflake.connector  # noqa
            import snowflake.sqlalchemy  # noqa
            from cryptography.hazmat.backends import default_backend
            from cryptography.hazmat.primitives import serialization
        except ModuleNotFoundError:
            raise missing_dependency_exception("chalkpy[snowflake]")
        del snowflake  # unused

        self.account_identifier = account_identifier or load_integration_variable(
            integration_name=name, name=_SNOWFLAKE_ACCOUNT_ID_NAME, override=integration_variable_override
        )
        self.warehouse = warehouse or load_integration_variable(
            integration_name=name, name=_SNOWFLAKE_WAREHOUSE_NAME, override=integration_variable_override
        )
        self.warehouse_by_resource_group: dict[str, str] = dict(
            warehouse_by_resource_group
            or load_integration_variable(
                integration_name=name,
                name=_SNOWFLAKE_WAREHOUSE_BY_RESOURCE_GROUP_NAME,
                override=integration_variable_override,
                parser=_parse_warehouse_by_resource_group,
            )
            or {}
        )
        self.user = user or load_integration_variable(
            integration_name=name, name=_SNOWFLAKE_USER_NAME, override=integration_variable_override
        )
        self.password = password or load_integration_variable(
            integration_name=name, name=_SNOWFLAKE_PASSWORD_NAME, override=integration_variable_override
        )
        self.db = db or load_integration_variable(
            integration_name=name, name=_SNOWFLAKE_DATABASE_NAME, override=integration_variable_override
        )
        self.schema = schema or load_integration_variable(
            integration_name=name, name=_SNOWFLAKE_SCHEMA_NAME, override=integration_variable_override
        )
        self.role = role or load_integration_variable(
            integration_name=name, name=_SNOWFLAKE_ROLE_NAME, override=integration_variable_override
        )
        private_key_b64_str = private_key_b64
        if isinstance(private_key_b64_str, bytes):
            private_key_b64_str = private_key_b64_str.decode("utf-8")
        private_key_b64_str = private_key_b64_str or load_integration_variable(
            integration_name=name, name=_SNOWFLAKE_PRIVATE_KEY_B64_NAME, override=integration_variable_override
        )
        if private_key_b64_str is not None:
            private_key_b64_str = private_key_b64_str.strip()
        # A present-but-blank value means "no key-pair auth", not "authenticate with the empty
        # key". load_integration_variable returns "" rather than None when the override map or
        # the environment holds an empty string, and "" is not None, so without this the empty
        # string reaches load_pem_private_key below and fails the whole data source at import.
        self.private_key_b64: Optional[str] = private_key_b64_str or None
        self.unload_stage = unload_stage or load_integration_variable(
            integration_name=name, name=_SNOWFLAKE_UNLOAD_STAGE_NAME, override=integration_variable_override
        )
        self.unload_storage_integration = unload_storage_integration or load_integration_variable(
            integration_name=name,
            name=_SNOWFLAKE_UNLOAD_STORAGE_INTEGRATION_NAME,
            override=integration_variable_override,
        )
        self.unload_external_location = unload_external_location or load_integration_variable(
            integration_name=name,
            name=_SNOWFLAKE_UNLOAD_EXTERNAL_LOCATION_NAME,
            override=integration_variable_override,
        )
        self.executor = executor or DEFAULT_IO_EXECUTOR

        if engine_args is None:
            engine_args = {}
        connect_args = {
            "client_prefetch_threads": min((os.cpu_count() or 1) * 2, 32),
            "client_session_keep_alive": True,
            "application_name": "chalkai_featurepipelines",
            "application": "chalkai_featurepipelines",
        }
        if self.private_key_b64:
            # From https://docs.snowflake.com/en/developer-guide/python-connector/python-connector-connect#label-python-key-pair-authn-rotation
            try:
                raw_bytes = base64.b64decode(self.private_key_b64)
                private_key = serialization.load_pem_private_key(raw_bytes, password=None, backend=default_backend())
            except Exception as e:
                prefix = f"{name}_" if name else ""
                variable_name = f"{prefix}{_SNOWFLAKE_PRIVATE_KEY_B64_NAME}"
                # This runs at import time, so a bad key takes down the whole source with a
                # message from `cryptography` that names neither the variable nor the encoding
                # it expected. Say both.
                raise ValueError(
                    f"The Snowflake private key in '{variable_name}' could not be read. It must be the base64 "
                    + "encoding of an unencrypted PEM private key -- the whole file, including the "
                    + "'-----BEGIN PRIVATE KEY-----' and '-----END PRIVATE KEY-----' lines. Passing the PEM "
                    + "text itself, a key that is already base64 (double-encoding it), or the body of a .p8 "
                    + "file without its header and footer lines will all fail here."
                ) from e
            private_key_bytes = private_key.private_bytes(
                encoding=serialization.Encoding.DER,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            )
            connect_args = connect_args | {"private_key": private_key_bytes}
        # BaseSQLSource merges the named integration's ENGINE_ARGUMENTS with setdefault, but it
        # runs after this, so any default set here would beat the dashboard's config. Fold that
        # config in first: explicit argument > dashboard config > default.
        engine_args = {
            **_load_integration_engine_args(name=name, override=integration_variable_override),
            **engine_args,
        }
        engine_args.setdefault("pool_size", 20)
        engine_args.setdefault("max_overflow", 60)
        # connect_args merges per key, so configuring one arg does not drop the defaults above.
        engine_args["connect_args"] = connect_args | dict(engine_args.get("connect_args") or {})

        BaseSQLSource.__init__(
            self, name=name, engine_args=engine_args, async_engine_args={}, permission_tags=permission_tags
        )
        # A top-level "host" engine arg is shorthand for connect_args["host"] (a custom hostname
        # the driver connects to instead of <account>.snowflakecomputing.com, e.g. through a
        # PrivateLink or proxy). create_engine() rejects a host kwarg, so it must be folded into
        # connect_args; an explicit connect_args host wins over the shorthand. This runs after
        # BaseSQLSource.__init__ because that constructor setdefault-merges the named
        # integration's ENGINE_ARGUMENTS into both raw dicts, which can reintroduce the key.
        for raw_args in (self._raw_engine_args, self._raw_async_engine_args):
            args_host = raw_args.pop("host", None)
            if args_host is not None:
                raw_args.setdefault("connect_args", {}).setdefault("host", args_host)

    kind = SQLSourceKind.snowflake

    def warehouse_for_resource_group(self, resource_group: str | None) -> str | None:
        """This resource group's entry in `warehouse_by_resource_group`, falling back to `warehouse`."""
        if resource_group is None or resource_group in _DEFAULT_RESOURCE_GROUP_KEYS:
            keys = _DEFAULT_RESOURCE_GROUP_KEYS
        else:
            keys = (resource_group,)
        for key in keys:
            warehouse = self.warehouse_by_resource_group.get(key)
            if warehouse and warehouse.strip():
                return warehouse
        return self.warehouse

    def resolve_unload_stage(self, query_execution_parameters: QueryExecutionParameters) -> str | None:
        return self.unload_stage or query_execution_parameters.snowflake.snowflake_unload_stage

    def resolve_unload_storage_integration(self, query_execution_parameters: QueryExecutionParameters) -> str | None:
        return self.unload_storage_integration or query_execution_parameters.snowflake.snowflake_storage_integration

    def resolve_unload_external_location(self, query_execution_parameters: QueryExecutionParameters) -> str | None:
        return self.unload_external_location or query_execution_parameters.snowflake.snowflake_unload_external_location

    def get_sqlglot_dialect(self) -> str | None:
        return "snowflake"

    def local_engine_url(self) -> URL:
        from sqlalchemy.engine.url import URL

        query = {
            k: v
            for k, v in (
                {
                    "database": self.db,
                    "schema": self.schema,
                    "warehouse": self.warehouse_for_resource_group(os.getenv("CHALK_RESOURCE_GROUP")),
                    "role": self.role,
                }
            ).items()
            if v is not None
        }
        return URL.create(
            drivername="snowflake",
            username=self.user,
            password=self.password,
            host=self.account_identifier,
            query=query,
        )

    def convert_db_types(self, v: Any, converter: FeatureConverter):
        """
        Overload this if a given DB type needs custom type conversion
        """
        if (is_list_like(converter.pyarrow_dtype) or pa.types.is_struct(converter.pyarrow_dtype)) and isinstance(
            v, (str, bytes)
        ):
            # Need to json-decode these types
            v = meteorjson.loads(v)
        return converter.from_rich_to_primitive(v, missing_value_strategy="default_or_allow")

    def _create_storage_client_from_bucket_url(self, bucket_url: str):
        """Create a storage client from a bucket URL (gs://bucket or s3://bucket)."""
        from chalk.utils.storage_client import GCSStorageClient, S3StorageClient

        if os.getenv("CLOUD_PROVIDER") == "GCP" and not bucket_url.startswith("gs://"):
            bucket_url = "gs://" + bucket_url

        if os.getenv("CLOUD_PROVIDER") == "AWS" and not bucket_url.startswith("s3://"):
            bucket_url = "s3://" + bucket_url

        if bucket_url.startswith("gs://"):
            bucket_name = bucket_url[5:]

            try:
                import google.cloud.storage

                gcs_client = google.cloud.storage.Client()
                return GCSStorageClient(gcs_client=gcs_client, gcs_executor=self.executor, bucket=bucket_name)
            except ImportError:
                raise missing_dependency_exception("chalkpy[runtime]")
        elif bucket_url.startswith("s3://"):
            bucket_name = bucket_url[5:]
            try:
                import boto3

                s3_client = boto3.client("s3")
                return S3StorageClient(bucket=bucket_name, s3_client=s3_client, executor=self.executor)
            except ImportError:
                raise missing_dependency_exception("chalkpy[runtime]")
        else:
            raise ValueError(f"Unsupported bucket URL format: {bucket_url}. Must start with gs:// or s3://")

    @contextlib.contextmanager
    def _create_temp_table(
        self,
        create_temp_table: CreateTable,
        temp_table: Table,
        drop_temp_table: DropTable,
        connection: Connection,
        temp_value: pa.Table,
    ):
        from snowflake.connector import pandas_tools

        snowflake_cnx = cast("SnowflakeConnection", connection.connection.dbapi_connection)

        # Dual write to cloud storage if configured (read env var directly as this is a temp debugging param)
        storage_bucket = os.getenv("PARQUET_PLAN_STAGES_STORAGE_BUCKET")

        if storage_bucket and env_var_bool("CHALK_RETAIN_SNOWFLAKE_TEMPTABLES"):
            try:
                storage_client = self._create_storage_client_from_bucket_url(storage_bucket)
                # Generate a unique filename for the temp table data
                temp_table_filename = f"snowflake_temp_tables/{temp_table.name}_{uuid.uuid4()}.parquet"

                # Write the table to parquet format
                parquet_buffer = io.BytesIO()
                pq.write_table(temp_value, parquet_buffer)
                parquet_buffer.seek(0)

                # Upload to cloud storage
                chalk_logger.info(
                    f"Uploading temp table {temp_table.name} to cloud storage: {storage_bucket}/{temp_table_filename}"
                )
                storage_client.upload_object(
                    filename=temp_table_filename,
                    content_type="application/octet-stream",
                    data=parquet_buffer,
                    metadata={"table_name": str(temp_table.name), "num_rows": str(temp_value.num_rows)},
                )
                chalk_logger.info(f"Successfully uploaded temp table to cloud storage")
            except Exception as e:
                chalk_logger.error(f"Failed to dual-write temp table to cloud storage: {e}", exc_info=True)
                # Continue even if cloud storage write fails

        with snowflake_cnx.cursor() as cursor:
            chalk_logger.info(
                f"Creating temporary table {temp_table.name} in Snowflake with {temp_value.num_rows} rows."
            )
            cursor.execute(create_temp_table.compile(dialect=self.get_sqlalchemy_dialect()).string)
            try:
                pandas_tools.write_pandas(
                    cursor.connection,
                    temp_value.to_pandas(),
                    str(temp_table.name),
                )
                yield
            finally:
                # "temp table", to snowflake, means that it belongs to the session. However, we keep using the same Snowflake session
                if not env_var_bool("CHALK_RETAIN_SNOWFLAKE_TEMPTABLES", default=False):
                    chalk_logger.info(f"Dropping temporary table {temp_table.name} in Snowflake.")
                    cursor.execute(drop_temp_table.compile(dialect=self.get_sqlalchemy_dialect()).string)
                else:
                    chalk_logger.warning(f"Skipping dropping temporary table {temp_table.name} in Snowflake.")

    def _postprocess_table(self, features: Mapping[str, Feature], tbl: pa.Table):
        columns: list[pa.Array] = []
        column_names: list[str] = []
        chalk_logger.info(
            f"Received a PyArrow table from Snowflake with {len(tbl)} rows; {len(tbl.column_names)} columns; {tbl.nbytes=}; {tbl.schema=}"
        )

        for col_name, feature in features.items():
            try:
                column = tbl[col_name]
                expected_type = feature.converter.pyarrow_dtype
                actual_type = tbl.schema.field(col_name).type
                if (
                    pa.types.is_list(expected_type)
                    or pa.types.is_large_list(expected_type)
                    or pa.types.is_fixed_size_list(expected_type)
                ):
                    if pa.types.is_string(actual_type) or pa.types.is_large_string(actual_type):
                        series = pa_array_to_pl_series(tbl[col_name])
                        column = (
                            str_json_decode_compat(series, feature.converter.polars_dtype)
                            .to_arrow()
                            .cast(expected_type)
                        )
                if pa.types.is_struct(expected_type):
                    if pa.types.is_string(actual_type):
                        series = pa_array_to_pl_series(tbl[col_name])
                        column = (
                            str_json_decode_compat(series, feature.converter.polars_dtype)
                            .to_arrow()
                            .cast(expected_type)
                        )
                if actual_type != expected_type:
                    column = column.cast(options=pc.CastOptions(target_type=expected_type, allow_time_truncate=True))
                if isinstance(column, pa.ChunkedArray):
                    column = column.combine_chunks()
                columns.append(column)
                column_names.append(feature.root_fqn)
            except:
                chalk_logger.error(f"Failed to deserialize column '{col_name}' into '{feature}'", exc_info=True)
                raise

        return pa.RecordBatch.from_arrays(arrays=columns, names=column_names)

    def _download_worker(
        self,
        result_handles: queue.Queue[ResultHandle],
        sem: MultiSemaphore | None,
        pa_table_queue: queue.Queue[tuple[pa.Table, int] | _WorkerId],
        worker_idx: _WorkerId,
    ):
        try:
            while True:
                try:
                    x = result_handles.get_nowait()
                except queue.Empty:
                    break
                acquired = 0
                weight = x.estimated_uncompressed_size
                as_arrow = None
                if weight is None:
                    # This is possible if the chunk is "local", which I think snowflake does for small result batches
                    as_arrow: pyarrow.Table = x.to_arrow(None)
                    weight = as_arrow.nbytes
                if sem:
                    if weight > sem.initial_value:
                        # If the file is larger than the maximum size, we'll truncate it, so this file will be the only one being downloaded
                        weight = sem.initial_value
                    if weight > 0:
                        # No need to acquire the semaphore for empty tables
                        if not sem.acquire(weight):
                            raise RuntimeError("Failed to acquire semaphore for snowflake download")
                        acquired = weight
                        safe_set_gauge("chalk.snowflake.remaining_prefetch_bytes", sem.get_value())
                try:
                    if as_arrow is None:
                        with self.get_engine().connect() as connection:
                            # Reusing an existing connection from the pool to avoid re-establishing sessions, tls handshakes, etc...
                            snowflake_cnx = cast(
                                "SnowflakeConnection",
                                connection.connection.dbapi_connection,
                            )
                            as_arrow = x.to_arrow(snowflake_cnx)
                    pa_table_queue.put((as_arrow, weight))
                    # The consumer owns the weight now, and releases it once it has yielded the chunk.
                    acquired = 0
                finally:
                    # A failed download never reaches the queue, so nobody downstream would ever
                    # release its weight. Hand it back here instead of shrinking the budget for
                    # the rest of this query.
                    if sem is not None and acquired > 0:
                        sem.release(acquired)
        finally:
            # At the end, putting the worker id to signal that this worker is done
            pa_table_queue.put(worker_idx)

    def supports_inefficient_fallback(self) -> bool:
        return False

    def _execute_query_efficient(
        self,
        finalized_query: FinalizedChalkQuery,
        columns_to_features: Callable[[Sequence[str]], Mapping[str, Feature]],
        connection: Optional[Connection],
        query_execution_parameters: QueryExecutionParameters,
    ):
        # these imports are safe because the only way we end up here is if we have a valid SnowflakeSource constructed,
        # which already gates this import
        import snowflake.connector
        from sqlalchemy.sql import Select

        if isinstance(finalized_query.query, Select):
            validate_dtypes_for_efficient_execution(
                finalized_query.query, _get_supported_sqlalchemy_types_for_pa_querying()
            )

        result_handles: queue.Queue[ResultHandle] = queue.Queue()  # Using a queue since we'll be concurrently reading
        with (
            self.get_engine().connect() if connection is None else contextlib.nullcontext(connection)
        ) as sqlalchemy_cnx:
            con = cast(
                snowflake.connector.SnowflakeConnection,
                sqlalchemy_cnx.connection.dbapi_connection,
            )
            chalk_logger.info("Established connection with Snowflake")
            sql, positional_params, named_params = self.compile_query(finalized_query)
            assert len(positional_params) == 0, "using named param style"
            with contextlib.ExitStack() as exit_stack:
                for (
                    _,
                    temp_value,
                    create_temp_table,
                    temp_table,
                    drop_temp_table,
                ) in finalized_query.temp_tables.values():
                    exit_stack.enter_context(
                        self._create_temp_table(
                            create_temp_table,
                            temp_table,
                            drop_temp_table,
                            sqlalchemy_cnx,
                            temp_value,
                        )
                    )
                with con.cursor() as cursor:
                    job_id = str(uuid.uuid4())
                    unload_stage = self.resolve_unload_stage(query_execution_parameters)
                    unload_storage_integration = self.resolve_unload_storage_integration(query_execution_parameters)
                    if unload_stage is not None:
                        sql = _rewrite_tz_timestamps_to_ntz_for_unload(
                            cursor=cursor,
                            sql=sql,
                            named_params=named_params,
                            dialect=self.get_sqlalchemy_dialect(),
                        )
                        original_sql = sql
                        chalk_logger.info(
                            f"Executing query to unload data to Snowflake stage for unload {job_id=} {unload_stage}"
                        )
                        sql = _rewrite_query_for_unload(
                            sql=sql,
                            unload_job_identifier=job_id,
                            snowflake_unload_stage=unload_stage,
                            snowflake_storage_integration=unload_storage_integration,
                        )
                    if env_var_bool("CHALK_SNOWFLAKE_TIMEZONE_UTC"):
                        chalk_logger.info(f"Setting Snowflake timezone to UTC")
                        cursor.execute(f"ALTER SESSION SET TIMEZONE = 'UTC';")

                    # add the query to the QueryRegistry so we can clean up on shutdown
                    chalk_logger.info(f"Compiled query: {repr(sql)}")
                    cancellable_query = SnowflakeCancellableQuery()
                    QUERY_REGISTRY.register_query(cancellable_query)
                    res = cursor.execute(sql, named_params)
                    query_id = cursor.sfqid if hasattr(cursor, "sfqid") else None
                    if query_id:
                        chalk_logger.info(f"Executed Snowflake query. Query ID: {query_id}. Fetching results.")
                    else:
                        chalk_logger.info("Executed Snowflake query. Fetching results.")
                    QUERY_REGISTRY.unregister_query(cancellable_query)

                    assert res is not None

                    empty_batch_with_schema = None
                    if unload_stage is not None:
                        # get the uris of the files that were unloaded
                        prefix = _stage_prefix(
                            job_id,
                            unload_stage,
                        )
                        stage_list_cursor = cursor.execute(f"LIST {prefix}")
                        list_query_id = cursor.sfqid if hasattr(cursor, "sfqid") else None
                        if list_query_id:
                            chalk_logger.info(f"Executed LIST query. Query ID: {list_query_id}")
                        if stage_list_cursor is None:
                            chalk_logger.error("Failed to enumerate unloaded files in Snowflake stage")
                            raise ValueError("Failed to enumerate unloaded files in Snowflake stage")
                        stage_list = stage_list_cursor.fetchall()
                        chalk_logger.info(f"Found {len(stage_list)} files in Snowflake stage at prefix: {prefix}")
                        for row in stage_list:
                            # name/size/md5/last_modified
                            result_handles.put_nowait(
                                UnloadedStorageFileResultHandle(uri=row[0], compressed_size=row[1])
                            )
                        if cursor.rowcount == 0:
                            cursor.execute(original_sql, named_params)
                            schema_query_id = cursor.sfqid if hasattr(cursor, "sfqid") else None
                            if schema_query_id:
                                chalk_logger.info(
                                    f"Executed Snowflake query to get empty batch with schema. Query ID: {schema_query_id}. Fetching results."
                                )
                            else:
                                chalk_logger.info(
                                    "Executed Snowflake query to get empty batch with schema. Fetching results."
                                )
                            empty_batch_with_schema = (
                                cursor.fetch_arrow_all(True) if _has_new_fetch_arrow_all() else None
                            )
                    else:
                        chalk_logger.info("Fetching arrow tables from Snowflake.")
                        for batch in cursor.get_result_batches() or []:
                            result_handles.put_nowait(ResultBatchResultHandle(batch))
                        empty_batch_with_schema = (
                            cursor.fetch_arrow_all(True)
                            if cursor.rowcount == 0 and _has_new_fetch_arrow_all()
                            else None
                        )
        yield from self._yield_from_result_handles(
            result_handles, query_execution_parameters, columns_to_features, empty_batch_with_schema
        )

    def _yield_from_result_handles(
        self,
        result_handles: queue.Queue[ResultHandle],
        query_execution_parameters: QueryExecutionParameters,
        columns_to_features: Callable[[Sequence[str]], Mapping[str, Feature]],
        empty_batch_with_schema: pa.Table | None,
    ):
        yielded = False
        max_weight = query_execution_parameters.max_prefetch_size_bytes
        if max_weight <= 0:
            max_weight = None
        pa_table_queue: queue.Queue[tuple[pa.Table, int] | _WorkerId] = queue.Queue()
        sem = None if max_weight is None else MultiSemaphore(max_weight)
        assert query_execution_parameters.num_client_prefetch_threads >= 1

        futures = {
            _WorkerId(i): self.executor.submit(
                self._download_worker,
                result_handles,
                sem,
                pa_table_queue,
                _WorkerId(i),
            )
            for i in range(query_execution_parameters.num_client_prefetch_threads)
        }
        schema: pa.Schema | None = None
        try:
            while len(futures) > 0:
                x = pa_table_queue.get()
                if isinstance(x, int):
                    # It's a _WorkerId, meaning that this download worker is done
                    # We'll pop this worker from the futures list, and then await the result
                    # This will raise if the download worker crashed, which is what we want, or be a no-op if the download worker succeeded
                    futures.pop(x).result()
                    continue
                tbl, weight = x
                if schema is None:
                    schema = tbl.schema
                try:
                    if len(tbl) == 0:
                        continue
                    assert isinstance(tbl, pa.Table)
                    features = columns_to_features(tbl.schema.names)
                    yield self._postprocess_table(features, tbl)
                    safe_incr("chalk.snowflake.downloaded_bytes", tbl.nbytes or 0)
                    safe_incr("chalk.snowflake.downloaded_rows", tbl.num_rows or 0)
                    yielded = True
                finally:
                    # Releasing the semaphore post-yield to better respect the limit
                    if sem is not None and weight > 0:
                        sem.release(weight)
                        safe_set_gauge("chalk.snowflake.remaining_prefetch_bytes", sem.get_value())
            if not yielded and query_execution_parameters.yield_empty_batches:
                if schema is not None:
                    features = columns_to_features(schema.names)
                    yield pa.RecordBatch.from_arrays(
                        arrays=[[] for _ in features],
                        names=[x.root_fqn for x in features.values()],
                    )
                    return
                elif empty_batch_with_schema is not None:
                    features = columns_to_features(empty_batch_with_schema.schema.names)
                    yield self._postprocess_table(features, empty_batch_with_schema)
        finally:
            shutdown_prefetch_workers(result_handles, pa_table_queue, sem, futures)

    def execute_query_efficient_raw(
        self,
        finalized_query: FinalizedChalkQuery,
        expected_output_schema: pa.Schema,
        connection: Optional[Connection],
        query_execution_parameters: QueryExecutionParameters,
    ) -> typing.Iterable[pa.RecordBatch]:
        """Execute query efficiently for Snowflake and return raw PyArrow RecordBatches."""
        import snowflake.connector
        from sqlalchemy.sql import Select

        if isinstance(finalized_query.query, Select):
            validate_dtypes_for_efficient_execution(
                finalized_query.query, _get_supported_sqlalchemy_types_for_pa_querying()
            )

        result_handles: queue.Queue[ResultHandle] = queue.Queue()
        with (
            self.get_engine().connect() if connection is None else contextlib.nullcontext(connection)
        ) as sqlalchemy_cnx:
            con = cast(
                snowflake.connector.SnowflakeConnection,
                sqlalchemy_cnx.connection.dbapi_connection,
            )
            sql, positional_params, named_params = self.compile_query(finalized_query)
            assert len(positional_params) == 0, "using named param style"
            with contextlib.ExitStack() as exit_stack:
                for (
                    _,
                    temp_value,
                    create_temp_table,
                    temp_table,
                    drop_temp_table,
                ) in finalized_query.temp_tables.values():
                    exit_stack.enter_context(
                        self._create_temp_table(
                            create_temp_table,
                            temp_table,
                            drop_temp_table,
                            sqlalchemy_cnx,
                            temp_value,
                        )
                    )
                with con.cursor() as cursor:
                    if env_var_bool("CHALK_SNOWFLAKE_TIMEZONE_UTC"):
                        chalk_logger.info(f"Setting Snowflake timezone to UTC")
                        cursor.execute(f"ALTER SESSION SET TIMEZONE = 'UTC';")

                    job_id = str(uuid.uuid4())
                    unload_stage = self.resolve_unload_stage(query_execution_parameters)
                    unload_storage_integration = self.resolve_unload_storage_integration(query_execution_parameters)
                    if unload_stage is not None:
                        sql = _rewrite_tz_timestamps_to_ntz_for_unload(
                            cursor=cursor,
                            sql=sql,
                            named_params=named_params,
                            dialect=self.get_sqlalchemy_dialect(),
                        )
                        sql = _rewrite_query_for_unload(
                            sql=sql,
                            unload_job_identifier=job_id,
                            snowflake_unload_stage=unload_stage,
                            snowflake_storage_integration=unload_storage_integration,
                        )

                    cancellable_query = SnowflakeCancellableQuery()
                    QUERY_REGISTRY.register_query(cancellable_query)
                    res = cursor.execute(sql, named_params)
                    QUERY_REGISTRY.unregister_query(cancellable_query)

                    assert res is not None

                    if unload_stage is not None:
                        # Handle unloaded files
                        prefix = _stage_prefix(
                            job_id,
                            unload_stage,
                        )
                        stage_list_cursor = cursor.execute(f"LIST {prefix}")
                        if stage_list_cursor is None:
                            raise ValueError("Failed to enumerate unloaded files in Snowflake stage")
                        stage_list = stage_list_cursor.fetchall()
                        for row in stage_list:
                            result_handles.put_nowait(
                                UnloadedStorageFileResultHandle(uri=row[0], compressed_size=row[1])
                            )
                    else:
                        for batch in cursor.get_result_batches() or []:
                            result_handles.put_nowait(ResultBatchResultHandle(batch))

        # Process result handles directly
        while not result_handles.empty():
            try:
                result_handle = result_handles.get_nowait()
                tbl = result_handle.to_arrow(con if "con" in locals() else None)

                if len(tbl) == 0:
                    continue

                arrays = _align_table_to_expected_schema(tbl, expected_output_schema)
                batch = pa.RecordBatch.from_arrays(arrays, schema=expected_output_schema)
                yield batch
            except queue.Empty:
                break

    @classmethod
    def register_sqlalchemy_compiler_overrides(cls):
        try:
            from chalk.sql._internal.integrations.snowflake_compiler_overrides import register_snowflake_compiler_hooks
        except ImportError:
            raise missing_dependency_exception("chalkpy[snowflake]")
        register_snowflake_compiler_hooks()

    def _recreate_integration_variables(self) -> dict[str, str]:
        return {
            k: v
            for k, v in [
                create_integration_variable(_SNOWFLAKE_ACCOUNT_ID_NAME, self.name, self.account_identifier),
                create_integration_variable(_SNOWFLAKE_WAREHOUSE_NAME, self.name, self.warehouse),
                create_integration_variable(
                    _SNOWFLAKE_WAREHOUSE_BY_RESOURCE_GROUP_NAME,
                    self.name,
                    self.warehouse_by_resource_group or None,
                    serializer=json.dumps,
                ),
                create_integration_variable(_SNOWFLAKE_USER_NAME, self.name, self.user),
                create_integration_variable(_SNOWFLAKE_PASSWORD_NAME, self.name, self.password),
                create_integration_variable(_SNOWFLAKE_DATABASE_NAME, self.name, self.db),
                create_integration_variable(_SNOWFLAKE_SCHEMA_NAME, self.name, self.schema),
                create_integration_variable(_SNOWFLAKE_ROLE_NAME, self.name, self.role),
                create_integration_variable(_SNOWFLAKE_PRIVATE_KEY_B64_NAME, self.name, self.private_key_b64),
                create_integration_variable(_SNOWFLAKE_UNLOAD_STAGE_NAME, self.name, self.unload_stage),
                create_integration_variable(
                    _SNOWFLAKE_UNLOAD_STORAGE_INTEGRATION_NAME, self.name, self.unload_storage_integration
                ),
                create_integration_variable(
                    _SNOWFLAKE_UNLOAD_EXTERNAL_LOCATION_NAME, self.name, self.unload_external_location
                ),
            ]
            if v is not None
        }
