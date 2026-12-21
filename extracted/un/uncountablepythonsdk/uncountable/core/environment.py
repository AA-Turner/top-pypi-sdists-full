import functools
import os
from importlib.metadata import PackageNotFoundError, version

from uncountable.types import integration_server_t

_DEFAULT_MAX_JOB_ATTEMPTS = 2
_DEFAULT_QUEUE_RUNNER_STARTUP_TIMEOUT_SECS = 60


@functools.cache
def get_version() -> str:
    try:
        version_str = version("UncountablePythonSDK")
    except PackageNotFoundError:
        version_str = "unknown"
    return version_str


def get_server_env() -> str | None:
    return os.environ.get("UNC_SERVER_ENV")


def get_http_server_port() -> int:
    return int(os.environ.get("UNC_WEBHOOK_SERVER_PORT", "5001"))


def get_local_admin_server_port() -> int:
    return int(os.environ.get("UNC_ADMIN_SERVER_PORT", "50051"))


def get_queue_runner_startup_timeout_secs() -> int:
    return int(
        os.environ.get(
            "UNC_QUEUE_RUNNER_STARTUP_TIMEOUT_SECS",
            str(_DEFAULT_QUEUE_RUNNER_STARTUP_TIMEOUT_SECS),
        )
    )


def get_otel_enabled() -> bool:
    return os.environ.get("UNC_OTEL_ENABLED") == "true"


def get_profiles_module() -> str:
    profiles_module = os.environ.get("UNC_PROFILES_MODULE")
    if profiles_module is None:
        raise RuntimeError(
            "UNC_PROFILES_MODULE is not set. Set it to the Python package that"
            " holds one profile package for each ProfileMetadata.name"
        )
    return profiles_module


def get_integration_envs() -> list[integration_server_t.IntegrationEnvironment]:
    return [
        integration_server_t.IntegrationEnvironment(env)
        for env in os.environ.get("UNC_INTEGRATION_ENVS", "prod").split(",")
    ]


def get_max_job_workers() -> int:
    return int(os.environ.get("UNC_MAX_JOB_WORKERS", "5"))


def get_job_shutdown_drain_secs() -> int | None:
    drain_secs = os.environ.get("UNC_JOB_SHUTDOWN_DRAIN_SECS")
    if drain_secs is None:
        return None
    return int(drain_secs)


def get_dedicated_job_subqueues() -> frozenset[str]:
    subqueue_names = os.environ.get("UNC_DEDICATED_JOB_SUBQUEUES", "")
    return frozenset(name for name in subqueue_names.split(",") if name != "")


def get_max_job_attempts() -> int:
    return int(os.environ.get("UNC_MAX_JOB_ATTEMPTS", str(_DEFAULT_MAX_JOB_ATTEMPTS)))


def get_log_level() -> str:
    return os.environ.get("UNC_LOG_LEVEL", "DEBUG").upper()
