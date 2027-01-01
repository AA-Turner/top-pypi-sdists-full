"""Masking of known secret values in log output and model requests.

`rasa.utils.secret_redaction` drops credentials from config by key name. Logs
need the opposite approach: a secret can end up inside any string (an error
message, a request dump, a library debug line), under any key or none at all.
So the values themselves are collected once from the environment and replaced
wherever they appear, no matter which logger or field carries them.

Which environment variables hold secrets is decided by name, not by a list:
every variable whose name ends in `_LICENSE`, `_KEY`, `_TOKEN`, `_SECRET` or
`_PASSWORD` counts, so a new provider key is masked without a code change.

Logs get `***`. Text sent to a model provider gets a reference by name, such
as `${OPENAI_API_KEY}`, so the model can still tell which secret is meant.
"""

import logging
import os
from typing import (
    Any,
    Callable,
    Collection,
    Dict,
    FrozenSet,
    List,
    Mapping,
    Optional,
    Tuple,
)

from structlog.typing import EventDict, WrappedLogger

# Kept apart from `secret_redaction.REDACTED_CONFIG_KEY_SUFFIXES`: that rule
# matches config keys, which need `_auth` and never `_license`, and widening
# either one should not silently widen the other.
# The order sets which name a value shared by several variables is referred to
# by: the license comes first, so in AI gateway mode, where the license also
# fills provider keys, it is still called `${RASA_LICENSE}`.
SECRET_ENV_VAR_SUFFIXES = ("_LICENSE", "_KEY", "_TOKEN", "_SECRET", "_PASSWORD")
# A public key is meant to be shared (Langfuse's goes into browser code), and
# the builder refuses any file write that holds a registered value.
NON_SECRET_ENV_VAR_SUFFIXES = ("_PUBLIC_KEY",)

MASKED_VALUE = "***"

# Shorter values are placeholders such as "None" or "test", and masking them
# would garble unrelated log text.
MIN_SECRET_LENGTH = 8

# A short value made of one kind of character only, such as `postgres`,
# `CHANGEME` or `12345678`, is a word, a default or a number that also shows up
# in ordinary text (`type: postgres`). Keys and licenses always mix kinds. A
# long one, such as a passphrase, is masked: text rarely repeats it by chance.
_CHARACTER_KINDS: Tuple[Callable[[str], bool], ...] = (
    str.islower,
    str.isupper,
    str.isdigit,
    lambda character: not character.isalnum(),
)
MIN_CHARACTER_KINDS = 2
SINGLE_KIND_MIN_SECRET_LENGTH = 16

# (value, name) pairs, longest value first.
_secrets: Tuple[Tuple[str, str], ...] = ()

# What the last caller of `register_secrets_from_environment` passed, kept so a
# later call without arguments, such as configuring logging again, keeps them.
_also_secret_names: FrozenSet[str] = frozenset()
_kept_secrets: Tuple[Tuple[str, str], ...] = ()


def is_secret_env_var(name: str) -> bool:
    """Tell whether an environment variable holds a secret, judged by its name.

    The name is compared upper-cased, so `foo_api_key` counts as well. Names
    ending in `_PUBLIC_KEY` do not count.
    """
    upper_name = name.upper()
    return upper_name.endswith(SECRET_ENV_VAR_SUFFIXES) and not upper_name.endswith(
        NON_SECRET_ENV_VAR_SUFFIXES
    )


def register_secrets_from_environment(
    also_secret: Optional[Collection[str]] = None,
    kept_secrets: Optional[Collection[Tuple[str, str]]] = None,
) -> None:
    """Read the secret values to mask from the environment.

    Every variable for which `is_secret_env_var` holds is registered. A value
    that is not a secret but sits under such a name, such as a key ID, is
    treated as one too: logs hide it, and the builder refuses a file write
    that holds it.

    Args:
        also_secret: Names of variables that hold a secret although their
            name does not say so. Kept for later calls that leave it out.
        kept_secrets: (name, value) pairs that are not in the environment
            now and still stay masked: work started with a value that just
            left can still log it, and a value the process started with can
            come back. A name can have several. Kept for later calls that
            leave it out.
    """
    global _also_secret_names, _kept_secrets
    if also_secret is not None:
        _also_secret_names = frozenset(also_secret)
    if kept_secrets is not None:
        _kept_secrets = tuple(kept_secrets)
    names = sorted(
        (
            name
            for name in os.environ
            if is_secret_env_var(name) or name in _also_secret_names
        ),
        key=_name_preference,
    )
    replace_secrets({name: os.environ[name] for name in names}, _kept_secrets)


def _looks_like_secret(value: str) -> bool:
    """Tell whether a value is distinct enough from ordinary text to mask.

    It needs `MIN_SECRET_LENGTH` characters and, when shorter than
    `SINGLE_KIND_MIN_SECRET_LENGTH`, at least `MIN_CHARACTER_KINDS` kinds of
    them (lowercase, uppercase, digits, other).
    """
    if len(value) < MIN_SECRET_LENGTH:
        return False
    if len(value) >= SINGLE_KIND_MIN_SECRET_LENGTH:
        return True
    kinds_present = sum(
        any(is_kind(character) for character in value) for is_kind in _CHARACTER_KINDS
    )
    return kinds_present >= MIN_CHARACTER_KINDS


def _name_preference(name: str) -> Tuple[int, str]:
    upper_name = name.upper()
    suffix_rank = next(
        (
            rank
            for rank, suffix in enumerate(SECRET_ENV_VAR_SUFFIXES)
            if upper_name.endswith(suffix)
        ),
        len(SECRET_ENV_VAR_SUFFIXES),
    )
    return suffix_rank, upper_name


def replace_secrets(
    secrets: Mapping[str, str],
    kept_secrets: Collection[Tuple[str, str]] = (),
) -> None:
    """Replace the whole set of secret values to mask.

    Previously set values are dropped, not extended.

    Args:
        secrets: Secret values by the name they are referred to with. Blank,
            too-short and short single-kind values (see `_looks_like_secret`) are
            ignored. When several names hold the same value, the first one is
            kept, so a license set under both of its names is always referred
            to by the same name.
        kept_secrets: (name, value) pairs for further values of some of
            those names, masked under the same name.
    """
    global _secrets
    names_by_value: Dict[str, str] = {}
    for name, value in (*secrets.items(), *kept_secrets):
        stripped_value = value.strip()
        if _looks_like_secret(stripped_value):
            names_by_value.setdefault(stripped_value, name)
    # Longest first, so a secret containing another one is replaced whole.
    _secrets = tuple(
        sorted(names_by_value.items(), key=lambda secret: len(secret[0]), reverse=True)
    )


def mask_secrets(text: str) -> str:
    """Replace every registered secret value in `text` with `***`."""
    for value, _name in _secrets:
        if value in text:
            text = text.replace(value, MASKED_VALUE)
    return text


def mask_secrets_in_data(value: Any) -> Any:
    """Replace secret values with `***` in a nested structure.

    Use this on a whole payload instead of a single string: a secret can sit in
    any string at any depth, so every one is checked.

    Args:
        value: A string, or a dict, list or tuple containing strings, nested to
            any depth. Dict keys are checked too. Numbers, `None` and other
            types are left as they are.

    Returns:
        A new structure of the same shape. The input is not modified.

    Example:
        With `sk-proj-abc123` registered as a secret,
        `{"content": "key sk-proj-abc123"}` becomes `{"content": "key ***"}`.
    """
    return _replace_in_data(value, mask_secrets)


def secrets_to_references(text: str) -> str:
    """Replace every registered secret value in `text` with `${NAME}`."""
    for value, name in _secrets:
        if value in text:
            text = text.replace(value, f"${{{name}}}")
    return text


def find_secret_names(text: str) -> List[str]:
    """Return the names of the registered secret values found in `text`.

    Example:
        With `OPENAI_API_KEY` registered as `sk-proj-abc123`,
        `"key sk-proj-abc123"` gives `["OPENAI_API_KEY"]`.
    """
    return [name for value, name in _secrets if value in text]


def secrets_to_references_in_data(value: Any) -> Any:
    """Replace secret values with `${NAME}` references in a nested structure.

    Use this on a whole request payload instead of a single string: a secret
    can sit in any string at any depth, so every one is checked.

    Args:
        value: A string, or a dict, list or tuple containing strings, nested to
            any depth. Dict keys are checked too. Numbers, `None` and other
            types are left as they are.

    Returns:
        A new structure of the same shape. The input is not modified.

    Example:
        With `OPENAI_API_KEY` registered as `sk-proj-abc123`,
        `{"content": "key sk-proj-abc123"}` becomes
        `{"content": "key ${OPENAI_API_KEY}"}`.
    """
    return _replace_in_data(value, secrets_to_references)


def _replace_in_data(value: Any, replace: Callable[[str], str]) -> Any:
    if isinstance(value, str):
        return replace(value)
    if isinstance(value, dict):
        return {
            _replace_in_data(key, replace): _replace_in_data(item, replace)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return type(value)(_replace_in_data(item, replace) for item in value)
    return value


def mask_secrets_processor(
    _logger: WrappedLogger, _method_name: str, event_dict: EventDict
) -> EventDict:
    """Structlog processor that masks secret values in the event dict.

    It runs before processors that send the event elsewhere (Sentry, the
    builder's recent-logs buffer), which never see the rendered line. Values
    that are neither strings nor containers are masked once rendered, when the
    log record is created.
    """
    if not _secrets:
        return event_dict
    return mask_secrets_in_data(event_dict)


def mask_log_record(record: logging.LogRecord) -> None:
    """Mask secret values in a record's message, traceback and stack in place."""
    if not _secrets:
        return
    try:
        message = record.getMessage()
    except Exception:
        # The handler reports malformed records itself, printing the raw
        # message and arguments, so mask those but keep them malformed.
        record.msg = mask_secrets_in_data(record.msg)
        record.args = mask_secrets_in_data(record.args)
    else:
        masked_message = mask_secrets(message)
        if masked_message != message:
            record.msg = masked_message
            record.args = None
    _mask_traceback(record)
    if record.stack_info:
        record.stack_info = mask_secrets(record.stack_info)


def _mask_traceback(record: logging.LogRecord) -> None:
    exception_text = record.exc_text
    if record.exc_info and not exception_text:
        exception_text = logging.Formatter().formatException(record.exc_info)
    if not exception_text:
        return
    masked_text = mask_secrets(exception_text)
    # Setting `exc_text` makes every formatter use it as is, so only do that
    # when there is something to mask and keep custom formatting otherwise.
    if masked_text != exception_text:
        record.exc_text = masked_text


def install_secret_masking_record_factory() -> None:
    """Make every log record mask secret values as it is created.

    Masking at creation reaches every logger and handler: rendered structlog
    output, library loggers, and loggers with their own handlers that do not
    propagate to the root, such as Sanic's, including handlers added later.
    Installing it again keeps the one already installed.
    """
    current_factory = logging.getLogRecordFactory()
    if getattr(current_factory, "masks_secrets", False):
        return

    def _masking_record_factory(*args: Any, **kwargs: Any) -> logging.LogRecord:
        record = current_factory(*args, **kwargs)
        mask_log_record(record)
        return record

    setattr(_masking_record_factory, "masks_secrets", True)
    logging.setLogRecordFactory(_masking_record_factory)
