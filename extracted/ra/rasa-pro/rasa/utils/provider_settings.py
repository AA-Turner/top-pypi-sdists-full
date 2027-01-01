"""Apply the model provider settings Studio holds to this process.

Studio sends the whole set at once: a fingerprint and a flat map of
environment variable names to values. The set replaces the previous one in
the process environment, so Copilot, trainings and preview agents started
afterwards (they inherit the environment) all see it. Values are kept in
memory only.

Names are refused unless they belong to a model provider. The same process
reads names such as `AWS_ACCESS_KEY_ID` or `AZURE_ACCOUNT_KEY` for model
storage and sign-in, and a response from Studio must not overwrite those.
"""

import dataclasses
import os
import re
import threading
from typing import Dict, FrozenSet, Mapping, Optional

import structlog
from pydantic import BaseModel, ConfigDict, Field

from rasa.shared.constants import (
    INSPECTOR_SAMPLE_RATE_ENV_VAR,
    INSPECTOR_SUPPORTED_SAMPLE_RATES,
)
from rasa.utils.secret_masking import (
    is_secret_env_var,
    register_secrets_from_environment,
)

structlogger = structlog.get_logger()

# Deliberately narrow: `AWS_` or `AZURE_` would also match the names model
# storage and sign-in read. A new provider is one more entry here.
ALLOWED_NAME_PREFIXES = (
    "OPENAI_",
    "ANTHROPIC_",
    "DEEPGRAM_",
    "LANGFUSE_",
    "AZURE_OPENAI_",
    "AZURE_API_",
    "BEDROCK_",
)
# The sample rate goes with the Deepgram settings: voice through the AI
# gateway works at one rate only, and the Inspector channel of a bot reads
# it when the bot starts.
ALLOWED_NAMES: FrozenSet[str] = frozenset(
    {"AWS_BEARER_TOKEN_BEDROCK", INSPECTOR_SAMPLE_RATE_ENV_VAR}
)
# For a name that passes a prefix but is known to mean something else to this
# process. None is known today.
DENIED_NAMES: FrozenSet[str] = frozenset()
# Secret whatever a set says, although the name does not end like a secret.
SECRET_NAMES: FrozenSet[str] = frozenset({"AWS_BEARER_TOKEN_BEDROCK"})

_VALID_NAME = re.compile(r"[A-Z][A-Z0-9_]*")


class ProviderSetting(BaseModel):
    """One provider setting: its value and whether logs must hide it."""

    # Keeps the value out of the error raised when a setting fails validation
    # as it is created. A value pasted with a trailing newline would
    # otherwise reach the provider with it.
    model_config = ConfigDict(
        frozen=True, hide_input_in_errors=True, str_strip_whitespace=True
    )

    value: str = Field(repr=False)
    is_secret: bool


@dataclasses.dataclass
class _State:
    fingerprint: Optional[str] = None
    generation: int = 0
    # Accepted-rule names the process started with, read on the first apply.
    initial_values: Optional[Dict[str, str]] = None
    applied_names: FrozenSet[str] = frozenset()
    # `SECRET_NAMES` and every name a set ever flagged as secret. Never
    # shrinks: a start value or an earlier value of such a name can still be
    # around.
    ever_secret_names: FrozenSet[str] = SECRET_NAMES


_state = _State()
_lock = threading.Lock()


def is_allowed_name(name: str) -> bool:
    """Tell whether Studio may set the environment variable `name`."""
    if name in DENIED_NAMES or not _VALID_NAME.fullmatch(name):
        return False
    if name in ALLOWED_NAMES:
        return True
    # A bare prefix, such as `OPENAI_`, names no setting.
    return name.startswith(ALLOWED_NAME_PREFIXES) and name not in ALLOWED_NAME_PREFIXES


def applied_fingerprint() -> Optional[str]:
    """Return the fingerprint of the set applied last, if any was."""
    return _state.fingerprint


def applied_generation() -> int:
    """Return how many sets were applied so far.

    Anything started from the process environment, such as a warm process,
    can note this number and later tell whether a newer set arrived.
    """
    return _state.generation


def apply_provider_settings(
    fingerprint: str, settings: Mapping[str, ProviderSetting]
) -> bool:
    """Replace the provider settings in the process environment.

    A value in `settings` wins over the environment. A name the previous set
    held and this one lacks, or holds with a blank value, goes back to the
    value the process started with, or is removed if it had none. Secret
    values are masked in logs, prompts and traces from this call on, and the
    values they replace stay masked until the next set is applied. A name
    counts as secret when it ends like one, is in `SECRET_NAMES`, or was
    flagged by this or any earlier set. The value such a name had when the
    process started is masked from then on.

    Args:
        fingerprint: Opaque identifier of the set, computed by Studio. The
            set applied last is not applied again.
        settings: The whole set by environment variable name. Names that
            `is_allowed_name` refuses, and values the process or a bot
            could not use, are skipped and logged without values.

    Returns:
        Whether the set was applied; False when `fingerprint` is the one
        applied last.
    """
    with _lock:
        if fingerprint == _state.fingerprint:
            return False

        # A blank value counts as the name being absent, so it cannot hide
        # the value the process started with. Stripped here as well: the
        # model strips less than `str.strip`, and not at all when a setting
        # was built without validation.
        provided = {
            name: setting for name, setting in settings.items() if setting.value.strip()
        }
        accepted = {
            name: setting
            for name, setting in provided.items()
            if is_allowed_name(name) and _is_usable_value(name, setting.value)
        }
        refused = set(provided) - set(accepted)
        if refused:
            # A malformed name can be anything, even a value in the wrong
            # place, so only well-formed ones are written out.
            well_formed = sorted(filter(_VALID_NAME.fullmatch, refused))
            structlogger.warning(
                "provider_settings.names_refused",
                names=well_formed,
                malformed_count=len(refused) - len(well_formed),
            )

        if _state.initial_values is None:
            _state.initial_values = {
                name: value
                for name, value in os.environ.items()
                if is_allowed_name(name)
            }

        secret_names = _state.ever_secret_names | frozenset(
            name for name, setting in accepted.items() if setting.is_secret
        )
        changing_names = _state.applied_names | set(accepted)
        kept_secrets = [
            (name, os.environ[name])
            for name in changing_names
            if name in os.environ
            and (is_secret_env_var(name) or name in _state.ever_secret_names)
        ]
        # A start value comes back when Studio drops the name, and work
        # started before the first set still runs with it.
        kept_secrets += [
            (name, value)
            for name, value in _state.initial_values.items()
            if is_secret_env_var(name) or name in secret_names
        ]

        # Masked before the environment holds them, so a thread that reads a
        # new value in between cannot log it in the clear.
        incoming_secrets = [
            (name, setting.value.strip())
            for name, setting in accepted.items()
            if is_secret_env_var(name) or name in secret_names
        ]
        register_secrets_from_environment(
            also_secret=secret_names, kept_secrets=kept_secrets + incoming_secrets
        )

        # No await from here on, and every value was checked to be storable,
        # so code on the event loop never sees half of a set.
        for name in _state.applied_names - set(accepted):
            if name in _state.initial_values:
                os.environ[name] = _state.initial_values[name]
            else:
                os.environ.pop(name, None)
        for name, setting in accepted.items():
            os.environ[name] = setting.value.strip()

        register_secrets_from_environment(
            also_secret=secret_names, kept_secrets=kept_secrets
        )

        _state.applied_names = frozenset(accepted)
        _state.ever_secret_names = secret_names
        _state.fingerprint = fingerprint
        _state.generation += 1
        structlogger.info(
            "provider_settings.applied",
            names=sorted(accepted),
            generation=_state.generation,
        )
        return True


_SUPPORTED_SAMPLE_RATE_VALUES = frozenset(
    str(sample_rate) for sample_rate in INSPECTOR_SUPPORTED_SAMPLE_RATES
)


def _is_usable_value(name: str, value: str) -> bool:
    """Tell whether `value` can be stored in the environment under `name`.

    A sample rate must also be one the Inspector channel supports: a bot
    raises on any other when it starts, so one bad value would stop every
    new deploy and every restart of a running bot.
    """
    try:
        os.fsencode(value)
    except UnicodeEncodeError:
        return False
    if "\x00" in value:
        return False
    if name == INSPECTOR_SAMPLE_RATE_ENV_VAR:
        return value.strip() in _SUPPORTED_SAMPLE_RATE_VALUES
    return True
