from pathlib import Path

import pytest
from pytest import MonkeyPatch

from elementary_runtime.config import ConfigError, RuntimeConfig
from elementary_runtime.config.connections import SnowflakeConnectionConfig
from elementary_runtime.protocol.limits import MAX_ID_LENGTH

from .factory import Factory


def test_from_dict_rejects_unknown_fields() -> None:
    with pytest.raises(ConfigError):
        RuntimeConfig.from_dict(Factory.runtime_config(unknown="x"))


def test_from_dict_rejects_unknown_version() -> None:
    with pytest.raises(ConfigError):
        RuntimeConfig.from_dict(Factory.runtime_config(version=2))


def test_optional_instance_fields() -> None:
    config = RuntimeConfig.from_dict(
        Factory.runtime_config(
            instance={
                "id_prefix": Factory.ID_PREFIX,
                "display_name": Factory.DISPLAY_NAME,
            }
        )
    )
    assert config.instance.id_prefix == Factory.ID_PREFIX
    assert config.instance.display_name == Factory.DISPLAY_NAME


def test_overlong_warehouse_connection_id_rejected() -> None:
    with pytest.raises(ConfigError):
        RuntimeConfig.from_dict(
            Factory.runtime_config(
                connections=[
                    Factory.snowflake_connection(
                        warehouse_connection_id="x" * (MAX_ID_LENGTH + 1)
                    )
                ]
            )
        )


def test_invalid_id_prefix_rejected() -> None:
    with pytest.raises(ConfigError):
        RuntimeConfig.from_dict(
            Factory.runtime_config(instance={"id_prefix": "not a prefix"})
        )


def test_empty_connections_rejected() -> None:
    with pytest.raises(ConfigError):
        RuntimeConfig.from_dict(Factory.runtime_config(connections=[]))


def test_duplicate_connection_ids_rejected() -> None:
    with pytest.raises(ConfigError, match="duplicate warehouse_connection_id"):
        RuntimeConfig.from_dict(
            Factory.runtime_config(
                connections=[
                    Factory.snowflake_connection(),
                    Factory.snowflake_connection(password="other-password"),
                ]
            )
        )


def test_unknown_warehouse_type_rejected() -> None:
    with pytest.raises(ConfigError):
        RuntimeConfig.from_dict(
            Factory.runtime_config(
                connections=[Factory.snowflake_connection(type="not-a-warehouse")]
            )
        )


def test_from_yaml_end_to_end(tmp_path: Path) -> None:
    token_file = tmp_path / "token"
    token_file.write_text(f"{Factory.TOKEN}\n", encoding="utf-8")
    password_file = tmp_path / "password"
    password_file.write_text(Factory.PASSWORD, encoding="utf-8")
    config_path = tmp_path / "runtime.yaml"
    config_path.write_text(
        "\n".join(
            [
                "version: 1",
                "cloud:",
                f"  token_file: {token_file}",
                "connections:",
                f"  - warehouse_connection_id: {Factory.CONNECTION_ID}",
                "    type: snowflake",
                f"    account: {Factory.ACCOUNT}",
                f"    user: {Factory.USER}",
                f"    password_file: {password_file}",
                f"    role: {Factory.ROLE}",
                f"    warehouse: {Factory.WAREHOUSE}",
                f"    database: {Factory.DATABASE}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    config = RuntimeConfig.from_yaml(config_path)
    assert config.cloud.token.get_secret_value() == Factory.TOKEN
    connection = config.connections[0]
    assert isinstance(connection, SnowflakeConnectionConfig)
    assert connection.password is not None
    assert connection.password.get_secret_value() == Factory.PASSWORD


def test_from_yaml_expands_placeholders(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    monkeypatch.setenv("ELEMENTARY_RUNTIME_TOKEN", Factory.TOKEN)
    monkeypatch.setenv("SNOWFLAKE_PASSWORD", Factory.PASSWORD)
    config_path = tmp_path / "runtime.yaml"
    config_path.write_text(
        "\n".join(
            [
                "version: 1",
                "cloud:",
                "  token: ${ELEMENTARY_RUNTIME_TOKEN}",
                "connections:",
                f"  - warehouse_connection_id: {Factory.CONNECTION_ID}",
                "    type: snowflake",
                f"    account: {Factory.ACCOUNT}",
                f"    user: {Factory.USER}",
                f"    warehouse: {Factory.WAREHOUSE}",
                f"    database: {Factory.DATABASE}",
                "    password: ${SNOWFLAKE_PASSWORD}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    config = RuntimeConfig.from_yaml(config_path)
    assert config.cloud.token.get_secret_value() == Factory.TOKEN
    connection = config.connections[0]
    assert isinstance(connection, SnowflakeConnectionConfig)
    assert connection.password is not None
    assert connection.password.get_secret_value() == Factory.PASSWORD


def test_snowflake_private_key_auth() -> None:
    config = RuntimeConfig.from_dict(
        Factory.runtime_config(connections=[Factory.snowflake_key_pair_connection()])
    )
    connection = config.connections[0]
    assert isinstance(connection, SnowflakeConnectionConfig)
    assert connection.password is None
    assert connection.private_key is not None
    assert connection.private_key.get_secret_value() == Factory.PRIVATE_KEY
    assert connection.private_key_passphrase is not None
    assert connection.private_key_passphrase.get_secret_value() == Factory.PASSPHRASE


def test_snowflake_password_and_private_key_rejected() -> None:
    with pytest.raises(ConfigError, match="password and private_key"):
        RuntimeConfig.from_dict(
            Factory.runtime_config(
                connections=[
                    Factory.snowflake_connection(private_key=Factory.PRIVATE_KEY)
                ]
            )
        )


def test_snowflake_auth_required() -> None:
    connection = Factory.snowflake_connection()
    del connection["password"]
    with pytest.raises(ConfigError, match="password or private_key"):
        RuntimeConfig.from_dict(Factory.runtime_config(connections=[connection]))


def test_private_key_does_not_requires_passphrase() -> None:
    connection = Factory.snowflake_key_pair_connection()
    del connection["private_key_passphrase"]
    RuntimeConfig.from_dict(Factory.runtime_config(connections=[connection]))


def test_passphrase_requires_private_key() -> None:
    connection = Factory.snowflake_key_pair_connection()
    del connection["private_key"]
    connection["password"] = Factory.PASSWORD
    with pytest.raises(ConfigError, match="private_key_passphrase cannot be set"):
        RuntimeConfig.from_dict(Factory.runtime_config(connections=[connection]))


def test_passphrase_rejected_with_password() -> None:
    with pytest.raises(ConfigError, match="private_key_passphrase cannot be set"):
        RuntimeConfig.from_dict(
            Factory.runtime_config(
                connections=[
                    Factory.snowflake_connection(
                        private_key_passphrase=Factory.PASSPHRASE
                    )
                ]
            )
        )


def test_from_yaml_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="unable to read configuration file"):
        RuntimeConfig.from_yaml(tmp_path / "missing.yaml")


def test_from_yaml_rejects_non_mapping(tmp_path: Path) -> None:
    path = tmp_path / "runtime.yaml"
    path.write_text("- not-a-mapping\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="mapping"):
        RuntimeConfig.from_yaml(path)


def test_secrets_are_redacted() -> None:
    config = RuntimeConfig.from_dict(
        Factory.runtime_config(connections=[Factory.snowflake_key_pair_connection()])
    )
    rendered = repr(config)
    dumped = config.model_dump_json()
    assert Factory.TOKEN not in rendered
    assert Factory.PRIVATE_KEY not in rendered
    assert Factory.PASSPHRASE not in rendered
    assert Factory.TOKEN not in dumped
    assert Factory.PRIVATE_KEY not in dumped
    assert Factory.PASSPHRASE not in dumped

    password_config = RuntimeConfig.from_dict(Factory.runtime_config())
    assert Factory.PASSWORD not in repr(password_config)
    assert Factory.PASSWORD not in password_config.model_dump_json()
