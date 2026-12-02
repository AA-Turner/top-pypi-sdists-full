from __future__ import annotations

import concurrent.futures
import contextlib
import os
from typing import TYPE_CHECKING, Any, Callable, Dict, Iterable, Mapping, Optional, Sequence, Union, cast

import pyarrow as pa
import pyarrow.compute as pc

from chalk.clogging import chalk_logger
from chalk.features import Feature
from chalk.integrations.named import create_integration_variable, load_integration_variable
from chalk.sql._internal.query_execution_parameters import QueryExecutionParameters
from chalk.sql._internal.sql_source import BaseSQLSource, SQLSourceKind
from chalk.sql.finalized_query import FinalizedChalkQuery
from chalk.utils.df_utils import pa_array_to_pl_series
from chalk.utils.log_with_context import get_logger
from chalk.utils.missing_dependency import missing_dependency_exception
from chalk.utils.pl_helpers import str_json_decode_compat
from chalk.utils.threading import DEFAULT_IO_EXECUTOR
from chalk.utils.tracing import safe_incr, safe_trace

if TYPE_CHECKING:
    from databricks.sql.client import Connection as DatabricksConnection
    from sqlalchemy.engine import Connection
    from sqlalchemy.engine.url import URL

_logger = get_logger(__name__)


_DATABRICKS_HOST_NAME = "DATABRICKS_HOST"
_DATABRICKS_HTTP_PATH_NAME = "DATABRICKS_HTTP_PATH"
_DATABRICKS_TOKEN_NAME = "DATABRICKS_TOKEN"
_DATABRICKS_DATABASE_NAME = "DATABRICKS_DATABASE"
_DATABRICKS_PORT_NAME = "DATABRICKS_PORT"
_DATABRICKS_CLIENT_ID_NAME = "DATABRICKS_CLIENT_ID"
_DATABRICKS_CLIENT_SECRET_NAME = "DATABRICKS_CLIENT_SECRET"
_DATABRICKS_TEMP_CATALOG_NAME = "DATABRICKS_TEMP_CATALOG"
_DATABRICKS_TEMP_SCHEMA_NAME = "DATABRICKS_TEMP_SCHEMA"


class DatabricksSourceImpl(BaseSQLSource):
    kind = SQLSourceKind.databricks

    def __init__(
        self,
        host: Optional[str] = None,
        http_path: Optional[str] = None,
        access_token: Optional[str] = None,
        db: Optional[str] = None,
        port: Optional[Union[int, str]] = None,
        name: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        engine_args: Optional[Dict[str, Any]] = None,
        executor: Optional[concurrent.futures.ThreadPoolExecutor] = None,
        integration_variable_override: Optional[Mapping[str, str]] = None,
        permission_tags: list[str] | None = None,
        temp_catalog: Optional[str] = None,
        temp_schema: Optional[str] = None,
    ):
        try:
            from databricks import sql
            from sqlalchemy.dialects import registry  # pyright: ignore
        except ImportError:
            raise missing_dependency_exception("chalkpy[databricks]")
        del sql
        # Route get_engine() through databricks+chalk:// (see local_engine_url), whose
        # dialect detects stale sessions; registration is by module path, so nothing is
        # imported until an engine is actually created.
        if "databricks.chalk" not in registry.impls:
            registry.register(
                "databricks.chalk", "chalk.sql._internal.integrations.databricks_dialect", "ChalkDatabricksDialect"
            )
        self.host = host or load_integration_variable(
            name=_DATABRICKS_HOST_NAME, integration_name=name, override=integration_variable_override
        )
        self.http_path = http_path or load_integration_variable(
            name=_DATABRICKS_HTTP_PATH_NAME, integration_name=name, override=integration_variable_override
        )
        self.access_token = access_token or load_integration_variable(
            name=_DATABRICKS_TOKEN_NAME, integration_name=name, override=integration_variable_override
        )
        self.db = db or load_integration_variable(
            name=_DATABRICKS_DATABASE_NAME, integration_name=name, override=integration_variable_override
        )
        self.port = (
            int(port)
            if port is not None
            else load_integration_variable(
                name=_DATABRICKS_PORT_NAME, integration_name=name, parser=int, override=integration_variable_override
            )
        )
        self.client_id = client_id or load_integration_variable(
            name=_DATABRICKS_CLIENT_ID_NAME, integration_name=name, override=integration_variable_override
        )
        self.client_secret = client_secret or load_integration_variable(
            name=_DATABRICKS_CLIENT_SECRET_NAME, integration_name=name, override=integration_variable_override
        )
        # Where temp-table filter pushdown stages its tables. When temp_schema is unset, staging
        # tables are created unqualified (the session's current catalog and its `default` schema).
        # temp_catalog defaults to `db` and lets staging live in a different catalog than the data.
        self.temp_catalog = temp_catalog or load_integration_variable(
            name=_DATABRICKS_TEMP_CATALOG_NAME, integration_name=name, override=integration_variable_override
        )
        self.temp_schema = temp_schema or load_integration_variable(
            name=_DATABRICKS_TEMP_SCHEMA_NAME, integration_name=name, override=integration_variable_override
        )
        self.executor = executor or DEFAULT_IO_EXECUTOR

        has_token = self.access_token is not None
        has_oauth = self.client_id is not None and self.client_secret is not None

        if has_token and has_oauth:
            chalk_logger.warning(
                "Both OAuth credentials and a personal access token were provided. Using OAuth authentication."
            )
            self.access_token = None

        self._credentials_provider = None
        if has_oauth:
            try:
                from databricks.sdk.core import Config, oauth_service_principal
            except ImportError:
                raise missing_dependency_exception("chalkpy[databricks]")

            def credentials_provider():
                config = Config(host=self.host, client_id=self.client_id, client_secret=self.client_secret)
                return oauth_service_principal(config)

            self._credentials_provider = credentials_provider

        if engine_args is None:
            engine_args = {}

        connect_args: dict[str, Any] = {
            "keepalives": 1,
            "keepalives_idle": 30,
            "keepalives_interval": 10,
            "keepalives_count": 5,
        }

        if self._credentials_provider:
            connect_args["credentials_provider"] = self._credentials_provider

        engine_args.setdefault("pool_size", 20)
        engine_args.setdefault("max_overflow", 60)
        engine_args.setdefault("connect_args", connect_args)
        # A Databricks SQL session can be closed server-side at any time (idle timeout,
        # warehouse restart) without the client noticing. Pre-ping each pooled connection
        # so ChalkDatabricksDialect.is_disconnect recycles dead sessions at checkout
        # instead of failing the query.
        engine_args.setdefault("pool_pre_ping", True)

        BaseSQLSource.__init__(
            self, name=name, engine_args=engine_args, async_engine_args={}, permission_tags=permission_tags
        )

    def supports_inefficient_fallback(self) -> bool:
        return False

    def get_sqlglot_dialect(self) -> str | None:
        return "databricks"

    def _get_client_auth(self) -> Dict[str, str | Callable | None]:
        if self._credentials_provider:
            return {"credentials_provider": self._credentials_provider}
        else:
            return {"access_token": self.access_token}

    def temp_table_namespace(self) -> tuple[str, ...]:
        """The ``(catalog, schema)`` (or ``(schema,)``) under which temp-table filter pushdown should
        create its staging tables, or ``()`` to create them unqualified in the session's current schema."""
        if not self.temp_schema:
            return ()
        catalog = self.temp_catalog or self.db
        return (catalog, self.temp_schema) if catalog else (self.temp_schema,)

    @contextlib.contextmanager
    def _create_temp_table(
        self,
        create_temp_table: Any,
        temp_table: Any,
        drop_temp_table: Any,
        connection: Connection,
        temp_value: pa.Table,
    ):
        """Create temporary table with data for temp table pushdown"""
        from sqlalchemy import text
        from sqlalchemy.schema import CreateColumn

        from chalk.sql._internal.sql_source import insert_size_limit

        if "TEMPORARY" in temp_table._prefixes:
            # Session tables require unqualified names and reject the dialect's USING DELTA.
            # Compile columns with the active dialect to preserve the input types and quoting.
            if temp_table.schema is not None:
                raise ValueError("Databricks session temporary tables require an unqualified name")
            dialect = connection.dialect
            name = dialect.identifier_preparer.format_table(temp_table)
            columns = ", ".join(str(CreateColumn(column).compile(dialect=dialect)) for column in temp_table.columns)
            create_temp_table = text(f"CREATE TEMPORARY TABLE {name} ({columns})")
            drop_temp_table = text(f"DROP TEMPORARY TABLE IF EXISTS {name}")

        chalk_logger.info(f"Creating temporary table {temp_table.fullname} in Databricks.")

        try:
            connection.execute(create_temp_table)
        except Exception as e:
            if "SCHEMA_NOT_FOUND" in str(e) and temp_table.schema is None:
                raise RuntimeError(
                    f"Databricks could not create the filter pushdown staging table {temp_table.name!r} because "
                    + "the session's current schema does not exist. Set DATABRICKS_TEMP_SCHEMA (and optionally "
                    + "DATABRICKS_TEMP_CATALOG) on the Databricks integration to a schema the integration's "
                    + "principal can create tables in."
                ) from e
            raise

        try:
            # Insert with multi-row INSERT ... VALUES statements (one round trip per batch)
            # rather than the base class's executemany-style insert: databricks-sql-connector
            # implements executemany() as one execute() round trip per row. pandas.to_sql is
            # not an option because pandas >= 2.2 requires sqlalchemy >= 2 for it.
            assert temp_value.num_columns <= insert_size_limit, "temp_value has too many columns to insert rowwise"
            batch_size = insert_size_limit // temp_value.num_columns
            for batch_start in range(0, len(temp_value), batch_size):
                batch = temp_value.slice(batch_start, batch_size).to_pylist()
                connection.execute(temp_table.insert().values(batch))
            yield
        finally:
            chalk_logger.info(f"Dropping temporary table {temp_table.fullname} in Databricks.")
            connection.execute(drop_temp_table)

    def _execute_query_efficient(
        self,
        finalized_query: FinalizedChalkQuery,
        columns_to_features: Callable[[Sequence[str]], Mapping[str, Feature]],
        connection: Optional[Connection],
        query_execution_parameters: QueryExecutionParameters,
    ) -> Iterable[pa.RecordBatch]:
        """Execute query using databricks-sql-python to fetch results as Arrow RecordBatches"""
        with safe_trace("databricks.execute_query_efficient"):
            # The sql connector v2.5.2 seems to only support pyformat paramstyle, according to the repo's test suite
            formatted_op, positional_params, named_params = self.compile_query(finalized_query, paramstyle="pyformat")
            if len(positional_params) != 0:
                raise ValueError("Databricks efficient query uses named parameters only")

            # Handle temp table pushdown using SQLAlchemy connection
            with (
                self.get_engine().connect() if connection is None else contextlib.nullcontext(connection)
            ) as sqlalchemy_cnx:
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

                    # Session tables are visible only on the connection that staged them. Borrow
                    # the DBAPI connection for Arrow reads, leaving its ownership with SQLAlchemy.
                    databricks_conn = cast("DatabricksConnection", sqlalchemy_cnx.connection.dbapi_connection)
                    with databricks_conn.cursor() as cursor:
                        chalk_logger.info(f"Executing query: {repr(formatted_op)}")

                        # Execute the query with named parameters
                        cursor.execute(formatted_op, parameters=named_params)

                        # Fetch results as Arrow tables in batches
                        batch_size = int(os.environ.get("CHALK_DATABRICKS_DOWNLOAD_BATCH_SIZE", "10000"))
                        while True:
                            try:
                                # Fetch a batch of results as Arrow table
                                arrow_table = cursor.fetchmany_arrow(size=batch_size)

                                if arrow_table is None or len(arrow_table) == 0:
                                    break

                                chalk_logger.info(f"Fetched Arrow table with {len(arrow_table)} rows")

                                # Convert to features mapping and postprocess
                                features = columns_to_features(arrow_table.schema.names)
                                record_batch = self._postprocess_table(features, arrow_table)

                                safe_incr("chalk.databricks.downloaded_bytes", arrow_table.nbytes or 0)
                                safe_incr("chalk.databricks.downloaded_rows", arrow_table.num_rows or 0)

                                yield record_batch

                            except Exception as e:
                                if "no more data" in str(e).lower() or "end of result set" in str(e).lower():
                                    break
                                raise

                        chalk_logger.info("Completed fetching all results from Databricks")

    def _postprocess_table(self, features: Mapping[str, Feature], tbl: pa.Table):
        """Post-process PyArrow table with type conversion and schema alignment"""
        columns: list[pa.Array] = []
        column_names: list[str] = []
        chalk_logger.info(
            f"Received a PyArrow table from Databricks with {len(tbl)} rows; {len(tbl.column_names)} columns; {tbl.nbytes=}; {tbl.schema=}"
        )

        for col_name, feature in features.items():
            try:
                column = tbl[col_name]
                expected_type = feature.converter.pyarrow_dtype
                actual_type = tbl.schema.field(col_name).type

                # Handle list/array types that may be returned as JSON strings
                if pa.types.is_list(expected_type) or pa.types.is_large_list(expected_type):
                    if pa.types.is_string(actual_type) or pa.types.is_large_string(actual_type):
                        series = pa_array_to_pl_series(tbl[col_name])
                        column = (
                            str_json_decode_compat(series, feature.converter.polars_dtype)
                            .to_arrow()
                            .cast(expected_type)
                        )

                # Cast to expected type if needed
                if actual_type != expected_type:
                    column = column.cast(options=pc.CastOptions(target_type=expected_type, allow_time_truncate=True))

                # Ensure single chunk
                if isinstance(column, pa.ChunkedArray):
                    column = column.combine_chunks()

                columns.append(column)
                column_names.append(feature.root_fqn)
            except Exception:
                chalk_logger.error(f"Failed to deserialize column '{col_name}' into '{feature}'", exc_info=True)
                raise

        return pa.RecordBatch.from_arrays(arrays=columns, names=column_names)

    def execute_query_efficient_raw(
        self,
        finalized_query: FinalizedChalkQuery,
        expected_output_schema: pa.Schema,
        connection: Optional[Connection],
        query_execution_parameters: QueryExecutionParameters,
    ) -> Iterable[pa.RecordBatch]:
        """Execute query efficiently for Databricks and return raw PyArrow RecordBatches."""
        import pyarrow.compute as pc

        with safe_trace("databricks.execute_query_efficient_raw"):
            try:
                from databricks import sql
            except ModuleNotFoundError:
                raise missing_dependency_exception("chalkpy[databricks]")

            # Use databricks-sql-python connection directly
            if connection is not None:
                # If SQLAlchemy connection provided, we can't use it directly with databricks-sql
                # so we'll use the regular SQLAlchemy path
                raise NotImplementedError("execute_query_efficient_raw with SQLAlchemy connection not supported")

            # Connect using databricks-sql-python for efficient Arrow fetching
            with sql.connect(
                server_hostname=self.host, http_path=self.http_path, catalog=self.db, **self._get_client_auth()
            ) as databricks_cnx:
                with databricks_cnx.cursor() as cursor:
                    formatted_op, positional_params, named_params = self.compile_query(finalized_query)
                    assert (
                        len(positional_params) == 0 or len(named_params) == 0
                    ), "Should not mix positional and named parameters"

                    # Handle temp tables if any
                    if finalized_query.temp_tables:
                        # Temp tables not supported in databricks-sql-python connection
                        raise NotImplementedError(
                            "Temporary tables not supported with databricks-sql-python connection"
                        )

                    # Execute the query
                    # Databricks cursor.execute expects Dict[str, str] for parameters
                    if named_params:
                        # Convert values to strings as databricks expects
                        params_dict = {k: str(v) for k, v in named_params.items()}
                        cursor.execute(formatted_op, parameters=params_dict)
                    elif positional_params:
                        # Databricks doesn't support positional params well, try without
                        cursor.execute(formatted_op)
                    else:
                        cursor.execute(formatted_op)

                    # Fetch all results as Arrow format
                    while True:
                        try:
                            arrow_table = cursor.fetchmany_arrow(size=10000)
                            if arrow_table is None or len(arrow_table) == 0:
                                break

                            # Map columns to expected schema
                            arrays: list[pa.Array] = []
                            for field in expected_output_schema:
                                if field.name in arrow_table.column_names:
                                    col = arrow_table.column(field.name)
                                    # Cast to expected type if needed
                                    if col.type != field.type:
                                        col = pc.cast(col, field.type)
                                    arrays.append(col)
                                else:
                                    # Column not found, create null array
                                    arrays.append(pa.nulls(len(arrow_table), field.type))

                            batch = pa.RecordBatch.from_arrays(arrays, schema=expected_output_schema)
                            yield batch

                        except Exception as e:
                            if "no more data" in str(e).lower() or "end of result set" in str(e).lower():
                                break
                            raise

    def local_engine_url(self) -> URL:
        from sqlalchemy.engine.url import URL

        query = {"http_path": self.http_path or ""}
        if self.db is not None:
            # The Databricks dialect reads catalog from the query, not URL.database.
            query["catalog"] = self.db

        return URL.create(
            drivername="databricks+chalk",
            username="token",
            password=self.access_token,
            host=self.host,
            port=self.port,
            query=query,
        )

    def _recreate_integration_variables(self) -> dict[str, str]:
        return {
            k: v
            for k, v in [
                create_integration_variable(_DATABRICKS_HOST_NAME, self.name, self.host),
                create_integration_variable(_DATABRICKS_HTTP_PATH_NAME, self.name, self.http_path),
                create_integration_variable(_DATABRICKS_TOKEN_NAME, self.name, self.access_token),
                create_integration_variable(_DATABRICKS_DATABASE_NAME, self.name, self.db),
                create_integration_variable(_DATABRICKS_PORT_NAME, self.name, self.port),
                create_integration_variable(_DATABRICKS_CLIENT_ID_NAME, self.name, self.client_id),
                create_integration_variable(_DATABRICKS_CLIENT_SECRET_NAME, self.name, self.client_secret),
                create_integration_variable(_DATABRICKS_TEMP_CATALOG_NAME, self.name, self.temp_catalog),
                create_integration_variable(_DATABRICKS_TEMP_SCHEMA_NAME, self.name, self.temp_schema),
            ]
            if v is not None
        }
