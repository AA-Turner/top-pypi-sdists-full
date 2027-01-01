"""Find secrets in an agent's files before they are written or committed.

Two kinds of secret are found, both without guessing:

- Stored values: the values of environment variables named as secrets, such
  as the license and the model provider key that Studio hands to the builder
  (see `rasa.utils.secret_masking`). They are found in any text file.
- Literal config secrets: a string at a secret key, such as `password` or
  `slack_token`, in `integrations.yml`, `endpoints.yml` or `credentials.yml`
  that is not a `${NAME}` reference to an environment variable.

A key typed into a Python file that Studio does not store, such as a weather
API key in `actions.py`, is not found.
"""

import re
from pathlib import PurePosixPath
from typing import Any, Iterator, List, Mapping, Optional, Tuple

from pydantic import BaseModel, ConfigDict
from ruamel.yaml import YAMLError

from rasa.shared.constants import SECRET_DATA_FORMAT_PATTERN
from rasa.shared.utils.yaml import read_yaml
from rasa.utils.secret_masking import find_secret_names

# Config files whose secret keys must hold a `${NAME}` reference.
CONFIG_FILE_NAMES = frozenset({"integrations.yml", "endpoints.yml", "credentials.yml"})

# Keys whose values are secrets anywhere in a config file: channel credentials,
# store and broker passwords, model provider keys.
SECRET_KEYS = frozenset(
    {
        "password",
        "token",
        "api_key",
        "client_secret",
        "secret",
        "auth_token",
        "access_token",
        "app_password",
        "slack_token",
        "slack_signing_secret",
        "page-access-token",
        "jwt_key",
        "sasl_password",
        "aws_secret_access_key",
        "aws_session_token",
    }
)

_PLACEHOLDER = "NAME"

# A `key: value` line, also as a list item or with a quoted key.
_KEY_VALUE_LINE = re.compile(r"^[\s-]*[\"']?(?P<key>[\w-]+)[\"']?\s*:\s+(?P<value>.*)$")
_INLINE_COMMENT = re.compile(r"\s+#.*$")


class SecretFinding(BaseModel):
    """A secret found in a file. It never holds the secret value itself."""

    model_config = ConfigDict(frozen=True)

    file_path: str
    # Where the secret sits in a config file, such as `channels.slack.slack_token`.
    key_path: Optional[str] = None
    # The environment variable that holds the value, when it is a stored one.
    secret_name: Optional[str] = None

    def message(self) -> str:
        """Describe where the secret is and how to replace it."""
        location = f" at `{self.key_path}`" if self.key_path else ""
        what = f"the value of {self.secret_name}" if self.secret_name else "a secret"
        return f"{self.file_path} holds {what}{location}. {self._fix()}"

    def _fix(self) -> str:
        name = self.secret_name or _PLACEHOLDER
        if PurePosixPath(self.file_path).suffix == ".py":
            return f'Read it with `os.environ["{name}"]` instead.'
        if self.secret_name:
            return f"Use `${{{name}}}` instead."
        return f"Use a `${{{name}}}` reference to an environment variable instead."


def scan_file(file_path: str, content: str) -> List[SecretFinding]:
    """Find the secrets in one file.

    Args:
        file_path: The file's path in the project, used to tell config files
            apart and to name the file in the findings.
        content: The file's text.

    Returns:
        One finding per secret key holding a literal value, then one per
        stored value found elsewhere in the file. In a config file that is not
        valid YAML, secret keys are found line by line.
    """
    key_findings = _scan_config_keys(file_path, content)
    named_at_keys = {finding.secret_name for finding in key_findings}
    stored_findings = [
        SecretFinding(file_path=file_path, secret_name=name)
        for name in find_secret_names(content)
        if name not in named_at_keys
    ]
    return key_findings + stored_findings


def scan_files(files: Mapping[str, str]) -> List[SecretFinding]:
    """Find the secrets in several files, given as contents by path."""
    return [
        finding
        for file_path, content in files.items()
        for finding in scan_file(file_path, content)
    ]


def _scan_config_keys(file_path: str, content: str) -> List[SecretFinding]:
    if PurePosixPath(file_path).name not in CONFIG_FILE_NAMES:
        return []
    try:
        # Not expanding env vars keeps `${NAME}` as written.
        data = read_yaml(content, expand_env_vars=False)
    except YAMLError:
        # Rasa cannot load a broken file, but Git still commits it.
        secret_values = _secret_values_by_line(content)
    else:
        secret_values = _secret_values(data, prefix="")
    return [
        SecretFinding(
            file_path=file_path,
            key_path=key_path,
            secret_name=next(iter(find_secret_names(value)), None),
        )
        for key_path, value in secret_values
        if _is_literal_secret(value)
    ]


def _secret_values(data: Any, prefix: str) -> Iterator[Tuple[str, str]]:
    if isinstance(data, Mapping):
        for key, value in data.items():
            key_path = f"{prefix}.{key}" if prefix else str(key)
            if key in SECRET_KEYS and isinstance(value, str):
                yield key_path, value
            else:
                # A mapping at a secret key, such as `{source: secrets_manager,
                # ...}`, is not a secret itself, but may hold one.
                yield from _secret_values(value, key_path)
    elif isinstance(data, list):
        for index, item in enumerate(data):
            yield from _secret_values(item, f"{prefix}[{index}]")


def _secret_values_by_line(content: str) -> Iterator[Tuple[str, str]]:
    """Find `key: value` lines at secret keys, for a file that is not valid YAML.

    The nesting is unknown, so the key alone is the key path.
    """
    for line in content.splitlines():
        match = _KEY_VALUE_LINE.match(line)
        if match and match["key"] in SECRET_KEYS:
            yield match["key"], _unquoted(_INLINE_COMMENT.sub("", match["value"]))


def _unquoted(value: str) -> str:
    stripped_value = value.strip()
    if len(stripped_value) >= 2 and stripped_value[0] == stripped_value[-1] in "'\"":
        return stripped_value[1:-1]
    return stripped_value


def _is_literal_secret(value: str) -> bool:
    stripped_value = value.strip()
    if not stripped_value:
        return False
    return re.fullmatch(SECRET_DATA_FORMAT_PATTERN, stripped_value) is None
