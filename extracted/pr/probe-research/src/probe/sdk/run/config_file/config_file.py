"""`probe.init(config_file=...)`: a run's YAML, JSON or TOML config file, read once (at most 1 MiB), its values
the run's config under `config=`, its text kept on the run with secrets scrubbed. Plan run-config-inputs D4.

Reading never raises: a missing, oversized or unparseable file is `ConfigFile.error`, a launch-block error."""

from __future__ import annotations

import hashlib
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from probe.generated.units import BYTES_PER_MIB

from ...keep_secrets import get_keep_reason, scrub_unless_kept
from .formats import ConfigFormat, ConfigParseError, get_format, parse_config_text, write_config_text

#: Largest config file read: a config, not a dataset.
MAX_CONFIG_FILE_BYTES = BYTES_PER_MIB
#: A `key: value` / `key = value` line of YAML or TOML, so a scrubbed value keeps the line valid.
_ASSIGNMENT = re.compile(r"""^(?P<head>\s*(?:-\s+)?["']?[A-Za-z0-9_.-]+["']?\s*[:=]\s*)\S""")
#: What replaces a scrubbed YAML or TOML value.
REDACTED_VALUE = '"<redacted>"'


@dataclass
class ConfigFile:
    """One config file as read: its values (as written, and scrubbed), its text, or the error."""

    path: str
    form: ConfigFormat | None = None
    text: str = ""
    sha256: str | None = None
    values: dict[str, Any] = field(default_factory=dict)
    scrubbed_values: dict[str, Any] = field(default_factory=dict)
    error: str | None = None

    @property
    def name(self) -> str:
        return os.path.basename(self.path)


def load_config_file(path: Any) -> ConfigFile:
    """Read and parse ``path``. Never raises: what went wrong is in ``error``."""
    shown = os.fspath(path) if isinstance(path, (str, os.PathLike)) else str(path)
    found = ConfigFile(path=shown)
    try:
        found.form = get_format(os.path.splitext(shown)[1])
        size = os.path.getsize(shown)
        if size > MAX_CONFIG_FILE_BYTES:
            raise ConfigParseError(f"{size} bytes, over the {MAX_CONFIG_FILE_BYTES} byte limit for a config file")
        with open(shown, "rb") as handle:
            raw = handle.read(MAX_CONFIG_FILE_BYTES + 1)
        found.sha256 = hashlib.sha256(raw).hexdigest()
        found.text = raw.decode("utf-8")
        found.values = parse_config_text(found.text, found.form)
        found.scrubbed_values = scrub_values(found.values)
    except ConfigParseError as exc:
        found.error = f"config_file {found.name}: {exc}"
    except UnicodeDecodeError:
        found.error = f"config_file {found.name}: not UTF-8 text"
    except OSError as exc:
        found.error = f"config_file {found.name}: {exc.strerror or type(exc).__name__}"
    except Exception as exc:  # noqa: BLE001 -- never into the script
        found.error = f"config_file {found.name}: {type(exc).__name__}"
    if found.error is not None:
        found.values, found.scrubbed_values = {}, {}
    return found


def scrub_values(values: dict[str, Any]) -> dict[str, Any]:
    """The values with the SDK redaction applied (credential keys and credential-shaped strings), unless the run being
    opened keeps its text."""
    clean = scrub_unless_kept(values, "the config file")
    return clean if isinstance(clean, dict) else {}


def scrub_config_text(text: str, form: ConfigFormat | None) -> str:
    """The file's text with the SDK redaction applied. JSON is scrubbed as a document; YAML and TOML line
    by line, a scrubbed `key: value` line keeping its key, so the kept copy still parses."""
    from ...redaction import scrub_string

    if form is ConfigFormat.JSON:
        return scrub_string(text)
    lines = text.splitlines(keepends=True)
    out = []
    for line in lines:
        body = line.rstrip("\r\n")
        ending = line[len(body):]
        clean = scrub_string(body)
        if clean != body:
            assignment = _ASSIGNMENT.match(body)
            if assignment is not None:
                clean = assignment.group("head") + REDACTED_VALUE
        out.append(clean + ending)
    return "".join(out)


def keep_config_text(found: ConfigFile, *, run: object = None) -> str:
    """The text kept on the run: the file as it is when ``run`` keeps its text, else `scrub_config_text`, unless that
    copy still holds a value the value scrub hid (a multi-line private key, a list under a credential key: the line
    scrub cannot see either). Then the scrubbed values themselves, written in the file's format (its comments and layout lost)."""
    if get_keep_reason(run) is not None:
        return found.text
    text = scrub_config_text(found.text, found.form)
    try:
        kept = parse_config_text(text, found.form) if found.form is not None else None
    except ConfigParseError:
        kept = None
    if kept is not None and not _is_hidden_value_kept(found.values, found.scrubbed_values, kept):
        return text
    return write_config_text(found.scrubbed_values, found.form)


def _is_hidden_value_kept(raw: Any, clean: Any, kept: Any) -> bool:
    """Whether ``kept`` still holds, where the value scrub changed ``raw`` into ``clean``, the raw value."""
    if raw == clean:
        return False
    if isinstance(raw, Mapping) and isinstance(clean, Mapping) and isinstance(kept, Mapping):
        return any(_is_hidden_value_kept(value, clean.get(key), kept.get(key)) for key, value in raw.items())
    if isinstance(raw, list) and isinstance(clean, list) and isinstance(kept, list) and len(raw) == len(clean):
        return len(kept) != len(raw) or any(map(_is_hidden_value_kept, raw, clean, kept))
    return kept == raw


def merge_config(file_values: Mapping[str, Any], config: Mapping[str, Any] | None) -> dict[str, Any]:
    """The effective config: the file's values with ``config`` on top, key by key into nested mappings
    (a `config=` key wins, the file's other keys beside it stay)."""
    merged: dict[str, Any] = dict(file_values)
    for key, value in (config or {}).items():
        below = merged.get(key)
        if isinstance(below, Mapping) and isinstance(value, Mapping):
            merged[key] = merge_config(below, value)
        else:
            merged[key] = value
    return merged
