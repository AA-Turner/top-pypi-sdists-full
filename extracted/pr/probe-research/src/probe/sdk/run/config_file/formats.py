"""Read a config file's text as YAML, JSON or TOML (by its suffix) into plain JSON values."""

from __future__ import annotations

import json
from typing import Any

from probe.foundation.compat.compat import StrEnum


class ConfigFormat(StrEnum):
    """A config file's format, from its suffix."""

    YAML = "yaml"
    JSON = "json"
    TOML = "toml"


#: Suffix -> format.
SUFFIX_FORMATS: dict[str, ConfigFormat] = {
    ".yaml": ConfigFormat.YAML,
    ".yml": ConfigFormat.YAML,
    ".json": ConfigFormat.JSON,
    ".toml": ConfigFormat.TOML,
}
#: What the kept copy is stored as.
CONTENT_TYPES: dict[ConfigFormat, str] = {
    ConfigFormat.YAML: "application/yaml",
    ConfigFormat.JSON: "application/json",
    ConfigFormat.TOML: "application/toml",
}


class ConfigParseError(ValueError):
    """The text is not a config of its format; the message says why in one line."""


def get_format(suffix: str) -> ConfigFormat:
    """The format a suffix names, or `ConfigParseError` naming the ones read."""
    found = SUFFIX_FORMATS.get(suffix.lower())
    if found is None:
        raise ConfigParseError(
            f"a config file is {', '.join(sorted(SUFFIX_FORMATS))}; {suffix or 'no suffix'} is not read"
        )
    return found


def parse_config_text(text: str, form: ConfigFormat) -> dict[str, Any]:
    """The file's values as plain JSON (dates as ISO strings). The top level must be a mapping."""
    try:
        if form is ConfigFormat.YAML:
            import yaml

            values = yaml.safe_load(text)
        elif form is ConfigFormat.JSON:
            values = json.loads(text)
        else:
            from probe.foundation.compat.compat import tomllib

            values = tomllib.loads(text)
    except Exception as exc:  # noqa: BLE001 -- every parser's error, said in one line
        first = str(exc).strip().splitlines()[0] if str(exc).strip() else type(exc).__name__
        raise ConfigParseError(f"not valid {form.value}: {first}") from None
    if values is None:
        values = {}
    if not isinstance(values, dict):
        raise ConfigParseError(f"the top level is a {type(values).__name__}, not a mapping of keys")
    return json.loads(json.dumps(values, default=str))


def write_config_text(values: dict[str, Any], form: ConfigFormat | None) -> str:
    """``values`` written as ``form`` (JSON when unknown): the kept copy when the file's own text cannot be."""
    if form is ConfigFormat.YAML:
        import yaml

        return yaml.safe_dump(values, sort_keys=False, default_flow_style=False, allow_unicode=True)
    if form is ConfigFormat.TOML:
        import tomlkit

        return tomlkit.dumps(values)
    return json.dumps(values, indent=2, ensure_ascii=False) + "\n"
