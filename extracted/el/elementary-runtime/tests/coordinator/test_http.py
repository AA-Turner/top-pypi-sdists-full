from pydantic import SecretStr

from elementary_runtime.config.sections import CloudConfig
from elementary_runtime.coordinator.http import (
    HttpConfig,
    get_headers,
    get_url,
    parse_error_body,
)
from elementary_runtime.protocol.enums import ErrorCode
from elementary_runtime.protocol.http import Headers, Paths

from .factory import Factory


def test_from_cloud_config_copies_url_and_secret_token() -> None:
    cloud = CloudConfig.model_validate(
        {"token": Factory.TOKEN, "api_url": Factory.API_URL}
    )
    config = HttpConfig.from_cloud_config(cloud, Factory.INSTANCE_ID)
    assert config.api_url == Factory.API_URL
    assert isinstance(config.token, SecretStr)
    assert config.token.get_secret_value() == Factory.TOKEN
    assert config.instance_id == Factory.INSTANCE_ID
    assert Factory.TOKEN not in repr(config)


def test_get_headers_uses_secret_once_per_call() -> None:
    config = HttpConfig(
        api_url=Factory.API_URL,
        token=SecretStr(Factory.TOKEN),
        instance_id=Factory.INSTANCE_ID,
    )
    first = get_headers(config)
    second = get_headers(config)
    assert first[Headers.INSTANCE_ID] == Factory.INSTANCE_ID
    assert first["Authorization"] == f"Bearer {Factory.TOKEN}"
    assert first[Headers.REQUEST_ID] != second[Headers.REQUEST_ID]


def test_get_url_joins_base_and_path() -> None:
    config = HttpConfig(
        api_url=f"{Factory.API_URL}/",
        token=SecretStr(Factory.TOKEN),
        instance_id=Factory.INSTANCE_ID,
    )
    assert (
        get_url(config, Paths.STREAM_TASKS) == f"{Factory.API_URL}{Paths.STREAM_TASKS}"
    )


def test_parse_error_body_reads_envelope() -> None:
    error = parse_error_body(
        b'{"error":{"code":"rate_limited","message":"slow down",'
        b'"request_id":"request-id","retryable":true,"details":null}}'
    )
    assert error is not None
    assert error.code is ErrorCode.RATE_LIMITED
    assert error.retryable is True
    assert error.request_id == Factory.REQUEST_ID


def test_parse_error_body_returns_none_for_invalid_payloads() -> None:
    assert parse_error_body(b"not-json") is None
    assert parse_error_body(b"{}") is None
