"""The names the SDK gives programs their users never named.

A trace, an eval run or an optimization run takes its program from the id its config
declares, else the name its call declares, else a name this module generates for its
root module. The SDK resolves a generated name to a program id through the same route
as a declared one, ``PUT /api/v1/programs/by-name/{name}``, and says that it generated
the name, so the program does not count toward the plan's program limit.

Serve gives a generated name no meaning. It stores and resolves it like any other
program name, and never parses it. So the derivation belongs to the SDK alone, and
``generated_program_name`` is the only function that knows it. A later SDK may derive
names some other way, such as from where the program was constructed, without any
change to serve. Programs then fork once, because the new name names no program yet.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from . import identity


def validate_program_name(name: object) -> str:
    """Check the same syntax as serve without importing the API client."""
    if (
        not isinstance(name, str)
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", name)
        or name.lower().startswith("p_")
    ):
        raise ValueError(
            f"{name!r} is not a valid program name. A program name is a letter or digit followed by "
            "letters, digits, '.', '_' or '-', at most 64 characters, and does not start with p_."
        )
    return name


# A program name is at most 64 characters. The suffix takes 13 of them, "-" and twelve
# hex digits, and the class takes the rest.
_MAX_NAME_LENGTH = 64
_SUFFIX_DIGITS = 12
_MAX_CLASS_LENGTH = _MAX_NAME_LENGTH - 1 - _SUFFIX_DIGITS
# A class whose name leaves nothing a program name may hold.
_FALLBACK_CLASS = "Module"

_NOT_IN_A_NAME = re.compile(r"[^A-Za-z0-9._-]+")
_NAME_PUNCTUATION = "._-"
_RESERVED_PREFIX = "p_"


def generated_program_name(module: Any) -> str:
    """The name the SDK gives the program ``module`` runs as, when its user named none.

    The name is the module's class and twelve hex digits of its signature hash, such as
    ``ChainOfThought-17e1f4089a24``. Programs of one shape get one name in every process,
    so their traces land in one program, and programs of different shapes get different
    names. An optimizer's new instructions and demos keep the shape, so they keep the
    name. The name always fits the program-name syntax, whatever the class is called.

    The SDK sends the signature hash nowhere else, so naming the program is the only
    place that reflects the module for it.
    """
    signature_hash = identity.compute_program_hash(module) or 0
    suffix = f"{signature_hash & 0xFFFF_FFFF_FFFF_FFFF:016x}"[:_SUFFIX_DIGITS]
    return f"{_class_part(module.__class__.__name__)}-{suffix}"


def _class_part(class_name: str) -> str:
    """``class_name`` as the start of a program name: ASCII, no reserved prefix, short enough."""
    ascii_name = unicodedata.normalize("NFKD", class_name).encode("ascii", "ignore").decode("ascii")
    part = _NOT_IN_A_NAME.sub("_", ascii_name)
    # A name starts with a letter or digit and never with "p_", in any case.
    while True:
        part = part.lstrip(_NAME_PUNCTUATION)
        if not part.lower().startswith(_RESERVED_PREFIX):
            break
        part = part[len(_RESERVED_PREFIX) :]
    part = part[:_MAX_CLASS_LENGTH].rstrip(_NAME_PUNCTUATION)
    return part or _FALLBACK_CLASS


def resolve_generated_name(exporter: Any, name: str) -> str | None:
    """The program id for a generated name, resolved now on the caller's thread.

    For a run record that is sent synchronously and must carry its program id then, as
    an eval run's start and an optimization run's start are. The exporter keeps the
    answer for the process, so a name its traces already resolved costs no request.
    Returns None when the exporter resolves no names, as a worker's in-memory collector
    does, or when serve refused the name or could not be reached.
    """
    # Read with getattr because the member is optional: an exporter that resolves no
    # names has none.
    resolve = getattr(exporter, "resolve_program_name", None)
    if not callable(resolve):
        return None
    program_id = resolve(name, generated=True)
    return program_id if isinstance(program_id, str) else None
