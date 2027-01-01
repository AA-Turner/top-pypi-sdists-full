from importlib.metadata import metadata

import pytest
from pytest import MonkeyPatch

from elementary_runtime.config.connections import WarehouseType
from elementary_runtime.warehouses import (
    DatabricksClient,
    DatabricksConnectionParams,
    ElementaryComponent,
    EngineSettings,
    PostgresClient,
    PostgresConnectionParams,
    RedshiftClient,
    RedshiftConnectionParams,
    SnowflakeClient,
    SnowflakeConnectionParams,
    WarehouseClientFactory,
    WarehouseDriverNotInstalledError,
)
from elementary_runtime.warehouses.factory import _DRIVER_MODULES

from .factory import Factory


def test_create_snowflake_client() -> None:
    connection = Factory.connection(Factory.snowflake_connection(schema=Factory.SCHEMA))
    client = WarehouseClientFactory().create(connection)
    assert isinstance(client, SnowflakeClient)
    params = client._params
    assert isinstance(params, SnowflakeConnectionParams)
    assert params.account == Factory.ACCOUNT
    assert params.user == Factory.USER
    assert params.warehouse == Factory.WAREHOUSE
    assert params.database == Factory.DATABASE
    assert params.db_schema == Factory.SCHEMA
    assert params.role == Factory.ROLE
    assert params.password == Factory.PASSWORD
    assert Factory.PASSWORD not in repr(params)


def test_create_snowflake_key_pair_client() -> None:
    connection = Factory.connection(Factory.snowflake_key_pair_connection())
    client = WarehouseClientFactory().create(connection)
    params = client._params
    assert isinstance(params, SnowflakeConnectionParams)
    assert params.password is None
    assert params.private_key == Factory.PRIVATE_KEY
    assert params.private_key_passphrase == Factory.PASSPHRASE
    assert Factory.PRIVATE_KEY not in repr(params)
    assert Factory.PASSPHRASE not in repr(params)


def test_create_databricks_token_client() -> None:
    connection = Factory.connection(Factory.databricks_connection())
    client = WarehouseClientFactory().create(connection)
    assert isinstance(client, DatabricksClient)
    params = client._params
    assert isinstance(params, DatabricksConnectionParams)
    assert params.host == Factory.DATABRICKS_HOST
    assert params.http_path == Factory.HTTP_PATH
    assert params.catalog == Factory.DATABASE
    assert params.db_schema == Factory.SCHEMA
    assert params.auth_type == "token"
    assert params.token == Factory.DATABRICKS_TOKEN
    assert Factory.DATABRICKS_TOKEN not in repr(params)


def test_create_databricks_oauth_client() -> None:
    connection = Factory.connection(Factory.databricks_oauth_connection())
    client = WarehouseClientFactory().create(connection)
    params = client._params
    assert isinstance(params, DatabricksConnectionParams)
    assert params.auth_type == "oauth"
    assert params.token is None
    assert params.client_id == Factory.CLIENT_ID
    assert params.client_secret == Factory.CLIENT_SECRET
    assert Factory.CLIENT_SECRET not in repr(params)


def test_create_postgres_client() -> None:
    connection = Factory.connection(Factory.postgres_connection())
    client = WarehouseClientFactory().create(connection)
    assert isinstance(client, PostgresClient)
    params = client._params
    assert isinstance(params, PostgresConnectionParams)
    assert params.host == Factory.HOST
    assert params.user == Factory.USER
    assert params.dbname == Factory.DATABASE
    assert params.db_schema == Factory.SCHEMA
    assert params.sslmode == "require"
    assert params.password == Factory.PASSWORD
    assert Factory.PASSWORD not in repr(params)


def test_create_redshift_client() -> None:
    connection = Factory.connection(Factory.redshift_connection())
    client = WarehouseClientFactory().create(connection)
    assert isinstance(client, RedshiftClient)
    params = client._params
    assert isinstance(params, RedshiftConnectionParams)
    assert params.host == Factory.HOST
    assert params.dbname == Factory.DATABASE
    assert params.db_schema == Factory.SCHEMA
    assert params.port == 5439
    assert params.sslmode == "verify-ca"
    assert params.password == Factory.PASSWORD
    assert Factory.PASSWORD not in repr(params)


def test_factory_passes_component_and_engine_settings() -> None:
    settings = EngineSettings(pool_size=3)
    factory = WarehouseClientFactory(
        component=ElementaryComponent.CLOUD, engine_settings=settings
    )
    client = factory.create(Factory.connection(Factory.snowflake_connection()))
    assert isinstance(client, SnowflakeClient)
    assert client._component is ElementaryComponent.CLOUD
    assert client._engine_settings is settings


def test_missing_driver_extra_is_rejected(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setattr(
        "elementary_runtime.warehouses.factory.find_spec", lambda _name: None
    )
    with pytest.raises(WarehouseDriverNotInstalledError, match="snowflake") as exc_info:
        WarehouseClientFactory().create(
            Factory.connection(Factory.snowflake_connection())
        )
    assert exc_info.value.extra == "snowflake"
    assert exc_info.value.warehouse == "snowflake"


def test_driver_modules_match_package_extras() -> None:
    extras = set(metadata("elementary-runtime").get_all("Provides-Extra") or ())
    warehouse_types = {warehouse_type.value for warehouse_type in WarehouseType}
    assert warehouse_types <= extras
    assert set(WarehouseType) <= set(_DRIVER_MODULES)
