from pathlib import Path

import pytest

from elementary_runtime.config import ConfigError, RuntimeConfig
from elementary_runtime.config.connections import SnowflakeConnectionConfig

from .factory import Factory


def test_token_and_token_file_cannot_both_be_set(tmp_path: Path) -> None:
    secret = tmp_path / "token"
    secret.write_text(Factory.TOKEN, encoding="utf-8")
    with pytest.raises(ConfigError, match="token and token_file"):
        RuntimeConfig.from_dict(
            Factory.runtime_config(
                cloud=Factory.cloud(token=Factory.TOKEN, token_file=str(secret))
            )
        )


def test_token_or_token_file_required() -> None:
    with pytest.raises(ConfigError):
        RuntimeConfig.from_dict(Factory.runtime_config(cloud={}))


def test_missing_secret_file() -> None:
    cloud = Factory.cloud()
    del cloud["token"]
    cloud["token_file"] = "/no/such/elementary-runtime-token"
    with pytest.raises(ConfigError, match="unable to read secret file"):
        RuntimeConfig.from_dict(Factory.runtime_config(cloud=cloud))


def test_file_secret_strips_surrounding_whitespace(tmp_path: Path) -> None:
    secret = tmp_path / "token"
    secret.write_text(f"  {Factory.TOKEN}\n", encoding="utf-8")
    cloud = Factory.cloud()
    del cloud["token"]
    cloud["token_file"] = str(secret)
    config = RuntimeConfig.from_dict(Factory.runtime_config(cloud=cloud))
    assert config.cloud.token.get_secret_value() == Factory.TOKEN


def test_password_file_is_resolved(tmp_path: Path) -> None:
    secret = tmp_path / "password"
    secret.write_text(f"{Factory.PASSWORD}\n", encoding="utf-8")
    connection = Factory.snowflake_connection()
    del connection["password"]
    connection["password_file"] = str(secret)
    config = RuntimeConfig.from_dict(Factory.runtime_config(connections=[connection]))
    snowflake = config.connections[0]
    assert isinstance(snowflake, SnowflakeConnectionConfig)
    assert snowflake.password is not None
    assert snowflake.password.get_secret_value() == Factory.PASSWORD


def test_private_key_file_is_resolved(tmp_path: Path) -> None:
    secret = tmp_path / "private_key"
    secret.write_text(f"{Factory.PRIVATE_KEY}\n", encoding="utf-8")
    connection = Factory.snowflake_key_pair_connection()
    del connection["private_key"]
    connection["private_key_file"] = str(secret)
    config = RuntimeConfig.from_dict(Factory.runtime_config(connections=[connection]))
    snowflake = config.connections[0]
    assert isinstance(snowflake, SnowflakeConnectionConfig)
    assert snowflake.private_key is not None
    assert snowflake.private_key.get_secret_value() == Factory.PRIVATE_KEY


def test_private_key_passphrase_file_is_resolved(tmp_path: Path) -> None:
    secret = tmp_path / "passphrase"
    secret.write_text(f"{Factory.PASSPHRASE}\n", encoding="utf-8")
    connection = Factory.snowflake_key_pair_connection()
    del connection["private_key_passphrase"]
    connection["private_key_passphrase_file"] = str(secret)
    config = RuntimeConfig.from_dict(Factory.runtime_config(connections=[connection]))
    snowflake = config.connections[0]
    assert isinstance(snowflake, SnowflakeConnectionConfig)
    assert snowflake.private_key_passphrase is not None
    assert snowflake.private_key_passphrase.get_secret_value() == Factory.PASSPHRASE


def test_non_secret_file_suffix_is_rejected() -> None:
    with pytest.raises(ConfigError):
        RuntimeConfig.from_dict(
            Factory.runtime_config(
                connections=[Factory.snowflake_connection(role_file="/tmp/role")]
            )
        )


def test_empty_secret_file_rejected(tmp_path: Path) -> None:
    secret = tmp_path / "token"
    secret.write_text("\n", encoding="utf-8")
    cloud = Factory.cloud()
    del cloud["token"]
    cloud["token_file"] = str(secret)
    with pytest.raises(ConfigError):
        RuntimeConfig.from_dict(Factory.runtime_config(cloud=cloud))
