import pytest

from elementary_runtime.config import (
    ConfigError,
    DatabricksConnectionConfig,
    PostgresConnectionConfig,
    RedshiftConnectionConfig,
    RuntimeConfig,
    SnowflakeConnectionConfig,
    SslMode,
)
from elementary_runtime.config.connections import WarehouseConnection, WarehouseType

from .factory import Factory


def _parse(connection: dict[str, object]) -> WarehouseConnection:
    return RuntimeConfig.from_dict(
        Factory.runtime_config(connections=[connection])
    ).connections[0]


def test_snowflake_requires_database() -> None:
    connection = Factory.snowflake_connection()
    del connection["database"]
    with pytest.raises(ConfigError):
        RuntimeConfig.from_dict(Factory.runtime_config(connections=[connection]))


def test_snowflake_requires_warehouse() -> None:
    connection = Factory.snowflake_connection()
    del connection["warehouse"]
    with pytest.raises(ConfigError):
        RuntimeConfig.from_dict(Factory.runtime_config(connections=[connection]))


def test_schema_alias_is_accepted() -> None:
    connection = _parse(Factory.postgres_connection(schema=Factory.SCHEMA))
    assert isinstance(connection, PostgresConnectionConfig)
    assert connection.db_schema == Factory.SCHEMA


def test_db_schema_key_is_rejected() -> None:
    with pytest.raises(ConfigError):
        _parse(Factory.postgres_connection(db_schema=Factory.SCHEMA))


def test_databricks_token_auth() -> None:
    connection = _parse(Factory.databricks_connection(catalog=Factory.DATABASE))
    assert isinstance(connection, DatabricksConnectionConfig)
    assert connection.token is not None
    assert connection.token.get_secret_value() == Factory.DATABRICKS_TOKEN
    assert connection.client_id is None
    assert connection.client_secret is None


def test_databricks_oauth_auth() -> None:
    connection = _parse(Factory.databricks_oauth_connection())
    assert isinstance(connection, DatabricksConnectionConfig)
    assert connection.token is None
    assert connection.client_id == Factory.CLIENT_ID
    assert connection.client_secret is not None
    assert connection.client_secret.get_secret_value() == Factory.CLIENT_SECRET


def test_databricks_requires_auth() -> None:
    connection = Factory.databricks_connection()
    del connection["token"]
    with pytest.raises(ConfigError, match="token or client_id"):
        _parse(connection)


def test_databricks_token_and_oauth_rejected() -> None:
    with pytest.raises(ConfigError, match="token and client_id"):
        _parse(
            Factory.databricks_connection(
                client_id=Factory.CLIENT_ID, client_secret=Factory.CLIENT_SECRET
            )
        )


def test_databricks_client_id_requires_secret() -> None:
    connection = Factory.databricks_oauth_connection()
    del connection["client_secret"]
    with pytest.raises(ConfigError, match="client_secret is required"):
        _parse(connection)


def test_databricks_client_secret_requires_id() -> None:
    connection = Factory.databricks_oauth_connection()
    del connection["client_id"]
    with pytest.raises(ConfigError, match="client_id is required"):
        _parse(connection)


def test_postgres_defaults() -> None:
    connection = _parse(Factory.postgres_connection())
    assert isinstance(connection, PostgresConnectionConfig)
    assert connection.port == 5432
    assert connection.sslmode is None
    assert connection.db_schema is None


def test_redshift_defaults() -> None:
    connection = _parse(Factory.redshift_connection())
    assert isinstance(connection, RedshiftConnectionConfig)
    assert connection.port == 5439
    assert connection.sslmode is SslMode.VERIFY_CA


def test_invalid_sslmode_rejected() -> None:
    with pytest.raises(ConfigError):
        _parse(Factory.postgres_connection(sslmode="not-a-mode"))


def test_invalid_port_rejected() -> None:
    with pytest.raises(ConfigError):
        _parse(Factory.postgres_connection(port=0))


def test_unknown_connection_field_rejected() -> None:
    with pytest.raises(ConfigError):
        _parse(Factory.postgres_connection(unknown="x"))


def test_postgres_password_required() -> None:
    connection = Factory.postgres_connection()
    del connection["password"]
    with pytest.raises(ConfigError):
        _parse(connection)


def test_connection_secrets_are_redacted() -> None:
    configs = [
        Factory.snowflake_key_pair_connection(),
        Factory.databricks_oauth_connection(),
        Factory.postgres_connection(),
        Factory.redshift_connection(),
    ]
    secrets = (
        Factory.PASSWORD,
        Factory.PRIVATE_KEY,
        Factory.PASSPHRASE,
        Factory.DATABRICKS_TOKEN,
        Factory.CLIENT_SECRET,
    )
    for payload in configs:
        parsed = _parse(payload)
        rendered = repr(parsed)
        dumped = parsed.model_dump_json()
        for secret in secrets:
            assert secret not in rendered
            assert secret not in dumped


def test_every_warehouse_type_has_a_builder() -> None:
    assert set(WarehouseType) == {
        WarehouseType.SNOWFLAKE,
        WarehouseType.DATABRICKS,
        WarehouseType.POSTGRES,
        WarehouseType.REDSHIFT,
    }
    for warehouse_type in WarehouseType:
        connection = _parse(Factory.connection_for_type(warehouse_type))
        assert connection.type is warehouse_type


def test_snowflake_config_type() -> None:
    connection = _parse(Factory.snowflake_connection())
    assert isinstance(connection, SnowflakeConnectionConfig)
    assert connection.database == Factory.DATABASE
    assert connection.warehouse == Factory.WAREHOUSE
