import atexit
import os
import pathlib
import typing as t
from contextlib import ExitStack
from copy import deepcopy
from importlib.resources import as_file, files

# `importlib.resources` is the new standard library module for
# reading resources from packages. However it's API is slightly
# different from the deprecated `pkg_resources` module. Therefore
# to migrate we need to use the below workaround.
# See migration guide for more details:
# https://importlib-resources.readthedocs.io/en/latest/migration.html
file_manager = ExitStack()
atexit.register(file_manager.close)


def get_resource_path(package: str, resource: str) -> pathlib.Path:
    resource_ref = files(package) / resource
    return file_manager.enter_context(as_file(resource_ref))


class Settings:
    """
    TODO ITER-1717: Move to pydantic-settings
    """

    def __init__(self, defaults: dict[str, t.Any]):
        """
        Initialize the settings with default values and then update them with
        environment variables, if available.
        """
        self._settings = deepcopy(defaults)
        self._load_env_vars()

    def _load_env_vars(self) -> None:
        """Update settings from environment variables."""
        for key in self._settings:
            env_value = os.getenv(key)
            if env_value is not None:
                # Convert path strings to pathlib.Path
                if "PATH" in key:
                    self._settings[key] = pathlib.Path(env_value)
                else:
                    self._settings[key] = type(self._settings[key])(env_value)

    def __getattr__(self, item: str) -> t.Any:
        """Get attributes directly from the settings dictionary."""
        try:
            return self._settings[item]
        except KeyError:
            raise AttributeError(f"Setting '{item}' not found")


# Defaults
defaults = {
    "ENV": "local",
    "RESOURCE_PATH": get_resource_path("taktile_auth", "assets/resources.yaml"),
    # A directory of role files, merged at load time; a single YAML file also works.
    "ROLE_PATH": get_resource_path("taktile_auth", "assets/roles"),
    "CACHE_SPEEDUP_TIME_MINUTES": 60,
    "CACHE_FALLBACK_TIME_MINUTES": 72 * 60,
    "CACHE_PUBLIC_KEY_SPEEDUP_TIME_MINUTES": 24 * 60,
    "CACHE_PUBLIC_KEY_FALLBACK_TIME_MINUTES": 10 * 24 * 60,
    "AUTH_SERVER_TIMEOUT_SECONDS": 4,
    # Floats: an env override is cast to the type of the default.
    "API_KEY_USE_REPORT_BUDGET_SECONDS": 0.5,
    "API_KEY_USE_REPORT_TIMEOUT_SECONDS": 2.0,
    # PEP-295 recursion accounting. Default ``warn`` is safe (no abort);
    # opting in / out of the mechanism itself is controlled by the
    # ``recursion_check_enabled`` flag on ``AuthClient``.
    "RECURSION_MODE": "warn",
    "RECURSION_WARN_WEIGHT": 700,
    "RECURSION_ABORT_WEIGHT": 1000,
    "RECURSION_TTL_SECONDS": 3600,
    # Percent of sessions logged at every hop, chosen by hashing the session prefix.
    "SESSION_SAMPLE_PERCENT": 1,
}

settings = Settings(defaults)
