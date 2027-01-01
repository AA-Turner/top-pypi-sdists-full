from collections.abc import Mapping
from importlib.util import find_spec
from typing import assert_never

from pydantic import SecretStr

from elementary_runtime.config.connections import (
    DatabricksConnectionConfig,
    PostgresConnectionConfig,
    RedshiftConnectionConfig,
    SnowflakeConnectionConfig,
    WarehouseConnection,
    WarehouseType,
)
from elementary_runtime.warehouses.clients.base import WarehouseClient
from elementary_runtime.warehouses.clients.databricks import (
    DatabricksClient,
    DatabricksConnectionParams,
)
from elementary_runtime.warehouses.clients.postgres import (
    PostgresClient,
    PostgresConnectionParams,
)
from elementary_runtime.warehouses.clients.redshift import (
    RedshiftClient,
    RedshiftConnectionParams,
)
from elementary_runtime.warehouses.clients.snowflake import (
    SnowflakeClient,
    SnowflakeConnectionParams,
)
from elementary_runtime.warehouses.clients.sqlalchemy_client import EngineSettings
from elementary_runtime.warehouses.exceptions import WarehouseDriverNotInstalledError
from elementary_runtime.warehouses.types import ElementaryComponent

_DRIVER_MODULES: Mapping[WarehouseType, str] = {
    WarehouseType.SNOWFLAKE: "snowflake.sqlalchemy",
    WarehouseType.DATABRICKS: "databricks.sqlalchemy",
    WarehouseType.POSTGRES: "psycopg2",
    WarehouseType.REDSHIFT: "sqlalchemy_redshift",
}


def _unwrap_secret(value: SecretStr | None) -> str | None:
    if value is None:
        return None
    return value.get_secret_value()


class WarehouseClientFactory:
    def __init__(
        self,
        component: ElementaryComponent = ElementaryComponent.RUNTIME,
        engine_settings: EngineSettings | None = None,
    ) -> None:
        self._component = component
        self._engine_settings = engine_settings

    def create(self, connection: WarehouseConnection) -> WarehouseClient:
        self._require_driver(connection.type)
        if isinstance(connection, SnowflakeConnectionConfig):
            return self._create_snowflake_client(connection)
        if isinstance(connection, DatabricksConnectionConfig):
            return self._create_databricks_client(connection)
        if isinstance(connection, PostgresConnectionConfig):
            return self._create_postgres_client(connection)
        if isinstance(connection, RedshiftConnectionConfig):
            return self._create_redshift_client(connection)
        assert_never(connection)

    def _require_driver(self, warehouse_type: WarehouseType) -> None:
        module = _DRIVER_MODULES[warehouse_type]
        if find_spec(module) is None:
            raise WarehouseDriverNotInstalledError(
                warehouse_type.value, warehouse_type.value
            )

    def _create_snowflake_client(
        self, connection: SnowflakeConnectionConfig
    ) -> SnowflakeClient:
        return SnowflakeClient(
            SnowflakeConnectionParams(
                account=connection.account,
                user=connection.user,
                warehouse=connection.warehouse,
                database=connection.database,
                db_schema=connection.db_schema,
                role=connection.role,
                password=_unwrap_secret(connection.password),
                private_key=_unwrap_secret(connection.private_key),
                private_key_passphrase=_unwrap_secret(
                    connection.private_key_passphrase
                ),
            ),
            component=self._component,
            engine_settings=self._engine_settings,
        )

    def _create_databricks_client(
        self, connection: DatabricksConnectionConfig
    ) -> DatabricksClient:
        token = _unwrap_secret(connection.token)
        return DatabricksClient(
            DatabricksConnectionParams(
                host=connection.host,
                http_path=connection.http_path,
                catalog=connection.catalog,
                db_schema=connection.db_schema,
                auth_type="token" if token is not None else "oauth",
                token=token,
                client_id=connection.client_id,
                client_secret=_unwrap_secret(connection.client_secret),
            ),
            component=self._component,
            engine_settings=self._engine_settings,
        )

    def _create_postgres_client(
        self, connection: PostgresConnectionConfig
    ) -> PostgresClient:
        sslmode = None if connection.sslmode is None else connection.sslmode.value
        return PostgresClient(
            PostgresConnectionParams(
                host=connection.host,
                user=connection.user,
                dbname=connection.database,
                port=connection.port,
                password=_unwrap_secret(connection.password),
                db_schema=connection.db_schema,
                sslmode=sslmode,
            ),
            component=self._component,
            engine_settings=self._engine_settings,
        )

    def _create_redshift_client(
        self, connection: RedshiftConnectionConfig
    ) -> RedshiftClient:
        return RedshiftClient(
            RedshiftConnectionParams(
                host=connection.host,
                user=connection.user,
                dbname=connection.database,
                port=connection.port,
                password=_unwrap_secret(connection.password),
                db_schema=connection.db_schema,
                sslmode=connection.sslmode.value,
            ),
            component=self._component,
            engine_settings=self._engine_settings,
        )
