"""Read broker settings from config files and environment variables."""

import math
from typing import Any, Text, Union

from rasa.shared.exceptions import RasaException


def as_number(value: Any, name: Text) -> Union[int, float]:
    """Reads a configured number, accepting the strings env vars produce.

    A `${VAR}` placeholder is expanded while the file is read, so a value
    configured that way arrives here as a string. Rejecting it would make
    environment variables unusable for every setting below.

    Args:
        value: The configured value.
        name: The setting's name, for the error message.

    Returns:
        The value as a number.

    Raises:
        RasaException: If it is not a number or a string holding one.
    """
    # `bool` is an `int`, and `retries: true` is a mistake rather than `1`.
    if isinstance(value, bool):
        raise RasaException(f"`{name}` must be a number, but got {value!r}.")

    if isinstance(value, (int, float)):
        return value

    if isinstance(value, str):
        try:
            return float(value) if "." in value else int(value)
        except ValueError:
            pass

    raise RasaException(f"`{name}` must be a number, but got {value!r}.")


def positive_number(value: Any, name: Text) -> float:
    """Validates that a configured value is a finite number greater than zero."""
    number = as_number(value, name)
    if not math.isfinite(number) or number <= 0:
        raise RasaException(
            f"`{name}` must be a number greater than zero, but got {value!r}."
        )

    return float(number)


def positive_int(value: Any, name: Text) -> int:
    """Validates that a configured value is a whole number greater than zero."""
    number = as_number(value, name)
    if not isinstance(number, int) or number <= 0:
        raise RasaException(
            f"`{name}` must be a whole number greater than zero, but got {value!r}."
        )

    return number


def as_bool(value: Any, name: Text) -> bool:
    """Reads a configured flag, accepting the strings env vars produce.

    Strict about which strings: anything truthy would read `"false"` as true,
    which for a setting that holds events back is the dangerous direction.

    Args:
        value: The configured value.
        name: The setting's name, for the error message.

    Returns:
        The value as a boolean.

    Raises:
        RasaException: If it is neither a boolean nor `"true"` or `"false"`.
    """
    if isinstance(value, bool):
        return value

    if isinstance(value, str) and value.strip().lower() in ("true", "false"):
        return value.strip().lower() == "true"

    raise RasaException(f"`{name}` must be true or false, but got {value!r}.")
