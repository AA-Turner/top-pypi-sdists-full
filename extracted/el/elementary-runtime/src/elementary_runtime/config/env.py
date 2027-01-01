import os
from typing import Any

from expandvars import (
    ExpandvarsException,
    ParameterNullOrNotSet,
    UnboundVariable,
    expand,
)

from elementary_runtime.config.errors import (
    InvalidPlaceholderError,
    MissingEnvironmentVariableError,
)

# expandvars honors this as a process-wide escape hatch: when set, missing
# required variables are replaced with its value instead of raising. Strip it
# so a customer environment cannot silently weaken nounset.
_RECOVER_NULL = "EXPANDVARS_RECOVER_NULL"


def expand_env(value: Any, environ: dict[str, str] | None = None) -> Any:
    env = dict(os.environ if environ is None else environ)
    env.pop(_RECOVER_NULL, None)
    return _expand(value, env)


def _expand(value: Any, environ: dict[str, str]) -> Any:
    if isinstance(value, str):
        return _expand_string(value, environ)
    if isinstance(value, list):
        return [_expand(item, environ) for item in value]
    if isinstance(value, dict):
        return {key: _expand(item, environ) for key, item in value.items()}
    return value


def _exc_message(exc: BaseException) -> str:
    if exc.args and isinstance(exc.args[0], str):
        return exc.args[0]
    return str(exc)


def _placeholder_name(exc: BaseException) -> tuple[str, str | None]:
    name, sep, detail = _exc_message(exc).partition(": ")
    if not sep or detail in {"unbound variable", "parameter null or not set"}:
        return name, None
    return name, detail


def _expand_string(value: str, environ: dict[str, str]) -> str:
    try:
        expanded = expand(
            value,
            nounset=True,
            environ=environ,
            surrounded_vars_only=True,
        )
    except (UnboundVariable, ParameterNullOrNotSet) as exc:
        name, hint = _placeholder_name(exc)
        raise MissingEnvironmentVariableError(name, hint) from exc
    except ExpandvarsException as exc:
        raise InvalidPlaceholderError(value, _exc_message(exc)) from exc
    if not isinstance(expanded, str):
        raise InvalidPlaceholderError(value, "expansion must produce a string")
    return expanded
