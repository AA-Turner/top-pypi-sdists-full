"""Read and write CLI profiles: ~/.anyscale/config.yaml, and one private token file per profile."""

import json
import os
import re
from typing import Any, Dict, Optional, Tuple

import yaml

from anyscale.authenticate import CREDENTIALS_FILE
from anyscale.errors import InvalidConfigError
from anyscale.utils.private_file_util import write_private_file


CONFIG_FILE = "~/.anyscale/config.yaml"
TOKENS_DIR = "~/.anyscale/tokens"

# A profile name is also a file name. Use lowercase only, because the file names of
# macOS and Windows ignore case.
_PROFILE_NAME = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
_PROFILE_NAME_RULE = (
    "1 to 64 lowercase letters, digits, '-' or '_', that start with a letter or a digit"
)
_PROFILE_FIELDS = ("environment", "org", "cloud", "project")


def _is_profile_name(name: Any) -> bool:
    return isinstance(name, str) and _PROFILE_NAME.fullmatch(name) is not None


def _check_profile_name(name: str) -> None:
    if not _is_profile_name(name):
        raise InvalidConfigError(f"Profile name {name!r} is not valid. Use {_PROFILE_NAME_RULE}.")


def _profile_problem(name: Any, profile: Any) -> Optional[str]:
    """Return what is wrong with one profile of config.yaml, or None when it is valid."""
    if not _is_profile_name(name):
        return f"profile name {name!r} is not valid. Use {_PROFILE_NAME_RULE}"
    if not isinstance(profile, dict):
        return f"profile {name!r} must be a mapping"
    if "environment" not in profile:
        return f"profile {name!r} has no 'environment'"
    for field in _PROFILE_FIELDS:
        if field in profile and not isinstance(profile[field], str):
            return f"'{field}' of profile {name!r} must be a string"
    return None


def _config_problem(config: Any) -> Optional[str]:
    """Return what is wrong with a parsed config.yaml, or None when it is valid."""
    if not isinstance(config, dict):
        return "the file must be a mapping"
    default_profile = config.get("default_profile")
    if default_profile is not None and not isinstance(default_profile, str):
        return "'default_profile' must be a string"
    profiles = config.get("profiles", {})
    if not isinstance(profiles, dict):
        return "'profiles' must be a mapping"
    problems = (_profile_problem(name, profile) for name, profile in profiles.items())
    return next((problem for problem in problems if problem), None)


def load_config() -> Dict[str, Any]:
    """Return the content of config.yaml, or an empty mapping when the file does not exist.

    Raise InvalidConfigError when the file is not valid.
    """
    path = os.path.expanduser(CONFIG_FILE)
    try:
        with open(path, encoding="utf-8") as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        return {}
    except (yaml.YAMLError, ValueError) as e:
        # ValueError covers a file that does not decode as text.
        raise InvalidConfigError(f"{path} is not valid YAML: {e}") from e
    if config is None:
        return {}
    problem = _config_problem(config)
    if problem:
        raise InvalidConfigError(f"{path} is not valid: {problem}.")
    return config


def save_profile(
    name: str, environment: str, *, org: Optional[str] = None, make_default: bool = False
) -> None:
    """Add the profile `name` to config.yaml, or update it.

    This call keeps the keys that it does not set. These include the keys of a later CLI
    version.
    """
    _check_profile_name(name)
    config = load_config()
    profiles = config.setdefault("profiles", {})
    # Change a copy, so that a YAML alias of this profile in the file does not change too.
    profile = profiles[name] = dict(profiles.get(name, {}))
    profile["environment"] = environment
    if org is not None:
        profile["org"] = org
    if make_default:
        config["default_profile"] = name
    write_private_file(os.path.expanduser(CONFIG_FILE), yaml.safe_dump(config, sort_keys=False))


def _token_path(name: str) -> str:
    _check_profile_name(name)
    return os.path.join(os.path.expanduser(TOKENS_DIR), f"{name}.json")


def write_token(name: str, token: str, host: str) -> None:
    """Save the token of the profile `name`, and the host that it is for."""
    write_private_file(_token_path(name), json.dumps({"cli_token": token, "host": host}))


def read_token(name: str) -> Optional[Tuple[str, str]]:
    """Return the token of the profile `name` and its host, or None when it has no token file."""
    path = _token_path(name)
    try:
        with open(path) as f:
            data = json.load(f)
    except FileNotFoundError:
        return None
    except ValueError as e:
        raise InvalidConfigError(f"{path} is not valid JSON: {e}") from e
    token = data.get("cli_token") if isinstance(data, dict) else None
    host = data.get("host") if isinstance(data, dict) else None
    if not isinstance(token, str) or not isinstance(host, str):
        raise InvalidConfigError(f"{path} must hold the strings 'cli_token' and 'host'.")
    return token, host


def import_legacy_credentials(name: str, environment: str, host: str) -> bool:
    """Copy the token of credentials.json into the profile `name`, and make it the default.

    The import runs only before the first profile, when config.yaml has no profile. It
    returns False and changes no file when there is nothing to import, and raises
    InvalidConfigError when config.yaml is not valid. credentials.json does not change,
    because the CLI reads it when no profile is selected.
    """
    _check_profile_name(name)
    if load_config().get("profiles"):
        return False
    try:
        with open(os.path.expanduser(CREDENTIALS_FILE)) as f:
            credentials = json.load(f)
    except (FileNotFoundError, ValueError):
        return False
    token = credentials.get("cli_token") if isinstance(credentials, dict) else None
    if not isinstance(token, str):
        return False
    # The token goes first. If the config write fails, no profile points at a missing token.
    write_token(name, token, host)
    save_profile(name, environment, make_default=True)
    return True
