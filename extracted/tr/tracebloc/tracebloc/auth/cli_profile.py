"""The working account the tracebloc CLI chose, read from its config file.

``tracebloc account use`` stores the account a person works in on the CLI's
per-stage profile in ``~/.tracebloc/config.json`` (schema version 2): the
backend account's id under ``account_id``. The SDK sends the same account, so a
notebook or script on that machine works where the CLI does, and, as the CLI
does, only while the profile's ``organisations_enabled`` is true. Anything this
module cannot read with certainty is "no choice", never an error: the person's
default account then applies. The file also holds the CLI's tokens; only
``version``, ``profiles`` and a profile's ``email``, ``organisations_enabled``
and ``account_id`` are ever looked at, and nothing read from the file is logged.
tests/auth/test_cli_profile_contract.py holds these names to the CLI's writer.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, cast

from tracebloc.config import TraceblocConfig

#: Overrides the CLI's config directory, as the CLI itself honours it.
CONFIG_DIR_ENV_VAR = "TRACEBLOC_CONFIG_DIR"
#: The one schema this reader knows; any other version is "no choice".
SCHEMA_VERSION = 2
#: The config's version and its per-stage profiles.
VERSION_FIELD = "version"
PROFILES_FIELD = "profiles"
#: Who the CLI is signed in as on a profile.
EMAIL_FIELD = "email"
#: The profile field ``tracebloc account use`` writes (backend#10017).
ACCOUNT_FIELD = "account_id"
#: The CLI's own gate: it sends its choice only while this is true.
ORGANISATIONS_FIELD = "organisations_enabled"


def account_id_or_none(value: Any) -> str | None:
    """``value`` as a backend account id (a positive decimal string), or ``None``."""
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value) if value > 0 else None
    if isinstance(value, str) and value.isascii() and value.isdigit() and value[0] != "0":
        return value
    return None


def _config_path() -> Path | None:
    override = os.environ.get(CONFIG_DIR_ENV_VAR)
    if override:
        return Path(override) / "config.json"
    try:
        return Path.home() / ".tracebloc" / "config.json"
    except (RuntimeError, KeyError):
        return None


def _same_email(first: str, second: str) -> bool:
    return first.strip().casefold() == second.strip().casefold()


def _object(value: Any) -> dict[str, Any] | None:
    """``value`` if it is a JSON object, else ``None``."""
    return cast("dict[str, Any]", value) if isinstance(value, dict) else None


def _profile_for(profiles: dict[str, Any], stage: str) -> dict[str, Any] | None:
    """The stage's profile: the exact key first, then a key that folds onto the
    stage in sorted order, as the CLI looks its profiles up."""
    for key in [stage, *sorted(profiles)]:
        profile = _object(profiles.get(key))
        if profile is not None and TraceblocConfig.fold_stage_name(key) == stage:
            return profile
    return None


def cli_account_choice(api_base_url: str, email: str | None) -> str | None:
    """The account id the CLI chose for the stage ``api_base_url`` serves.

    It applies only to the person the CLI is signed in as: ``email`` (who
    this SDK session logged in as) must match the profile's ``email``. As the
    CLI's ``WorkingAccount`` does, it applies only while the profile's
    ``organisations_enabled`` is true. A URL
    no stage serves, an unknown login, or a missing, unreadable or unknown
    config gives ``None``.
    """
    stage = TraceblocConfig.stage_for_api_url(api_base_url)
    path = _config_path()
    if stage is None or not email or path is None:
        return None
    try:
        config = _object(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError, RecursionError):
        return None
    if config is None:
        return None
    version: Any = config.get(VERSION_FIELD)
    profiles = _object(config.get(PROFILES_FIELD))
    if type(version) is not int or version != SCHEMA_VERSION or profiles is None:
        return None
    profile = _profile_for(profiles, stage)
    if profile is None:
        return None
    signed_in_as: Any = profile.get(EMAIL_FIELD)
    if not isinstance(signed_in_as, str) or not _same_email(signed_in_as, email):
        return None
    if profile.get(ORGANISATIONS_FIELD) is not True:
        return None
    return account_id_or_none(profile.get(ACCOUNT_FIELD))
