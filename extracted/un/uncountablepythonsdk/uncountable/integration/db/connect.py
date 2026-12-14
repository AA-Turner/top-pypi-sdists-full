import os
from enum import StrEnum

from opentelemetry.trace import get_current_span
from sqlalchemy import URL, create_engine, make_url
from sqlalchemy.engine.base import Engine

from uncountable.integration.telemetry import Logger


class IntegrationDBService(StrEnum):
    CRON = "cron"
    RUNNER = "runner"


_DB_URI_ENV_VARS: dict[IntegrationDBService, str] = {
    IntegrationDBService.CRON: "UNC_CRON_DB_URI",
    IntegrationDBService.RUNNER: "UNC_RUNNER_DB_URI",
}

_DEPRECATED_DB_URI_ENV_VARS: dict[IntegrationDBService, str] = {
    IntegrationDBService.CRON: "UNC_CRON_SQLITE_URI",
    IntegrationDBService.RUNNER: "UNC_RUNNER_SQLITE_URI",
}

_DB_PASSWORD_FILE_ENV_VAR = "UNC_INTEGRATION_DB_PASSWORD_FILE"


def _resolve_db_uri(service: IntegrationDBService) -> str:
    logger = Logger(get_current_span())
    env_var = _DB_URI_ENV_VARS[service]
    uri = os.environ.get(env_var)
    if uri is not None:
        return uri

    deprecated_env_var = _DEPRECATED_DB_URI_ENV_VARS[service]
    deprecated_uri = os.environ.get(deprecated_env_var)
    if deprecated_uri is not None:
        logger.log_warning(
            f"{deprecated_env_var} is deprecated and will be removed; set {env_var} instead.",
        )
        return deprecated_uri

    raise KeyError(
        f"no database URI configured for the {service} service: set {env_var}"
    )


def _with_file_password(*, uri: str) -> URL:
    parsed_uri = make_url(uri)
    password_file = os.environ.get(_DB_PASSWORD_FILE_ENV_VAR)
    if password_file is None:
        return parsed_uri
    with open(password_file, encoding="utf-8") as file:
        password = file.read().rstrip("\n")
    return parsed_uri.set(password=password)


def create_db_engine(service: IntegrationDBService) -> Engine:
    return create_engine(_with_file_password(uri=_resolve_db_uri(service)))


def create_db_engine_from_uri(uri: str) -> Engine:
    return create_engine(uri)
