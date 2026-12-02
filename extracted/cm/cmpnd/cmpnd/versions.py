"""Program addresses: a program's name, and the version a tag or a ``d_`` id names.

A version of a program is one of its deployments, named by its ``d_`` id. A tag is a
name serve keeps for one of a program's versions, and one tag per program is its
default, the version the bare name runs. An address names a version through the
program's name:

- ``trend-spotter`` is the version the program's default tag points at.
- ``trend-spotter:canary`` is the version the tag ``canary`` points at.
- ``trend-spotter@d_0123456789Ab`` is that exact version, which must belong to the
  program.

The parser splits at the first ``:`` or ``@``, so neither may appear in a name or a
tag. An address always starts with a name, because only a named program deploys.
``python-sdk/docs/versions.md`` is the guide.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

from . import _http, programs

_VERSION_ID = re.compile(r"d_[A-Za-z0-9]{1,64}")
# A deployment id or a prefix of one: the d_ id form, or a legacy UUID's hex and dashes.
_DEPLOYMENT_REFERENCE = re.compile(r"d_[A-Za-z0-9]*|[0-9a-fA-F-]+")


class VersionsUnsupported(_http.ApiError):
    """The server predates program versions, so it has no tag routes."""

    def __init__(self, endpoint: str = "") -> None:
        where = f" at {endpoint}" if endpoint else ""
        super().__init__(
            f"The server{where} does not support program versions yet. "
            "Run a deployment by its d_ id, or upgrade the server."
        )


@dataclass(frozen=True)
class ProgramAddress:
    """A program's name, and optionally the tag or the ``d_`` id that names one of its versions.

    Build one with :meth:`parse`. Passing it where a client method takes a deployment
    runs, downloads or optimizes the version it names.
    """

    name: str
    tag: str | None = None
    version: str | None = None

    @classmethod
    def parse(cls, text: str) -> ProgramAddress:
        """Parse ``name``, ``name:tag`` or ``name@d_…``. Raises ``ValueError`` for anything else."""
        cut = min((i for i in (text.find(":"), text.find("@")) if i >= 0), default=-1)
        if cut < 0:
            return cls(name=programs.validate_program_name(text))
        name, separator, rest = text[:cut], text[cut], text[cut + 1 :]
        try:
            programs.validate_program_name(name)
        except ValueError as exc:
            raise ValueError(f"{text!r} does not start with a program name: {exc}") from None
        if separator == "@":
            if not _VERSION_ID.fullmatch(rest):
                raise ValueError(f"{text!r}: after '@' comes a version's d_ id, such as {name}@d_0123456789Ab")
            return cls(name=name, version=rest)
        if not rest or ":" in rest or "@" in rest:
            raise ValueError(f"{text!r}: after ':' comes one tag name, such as {name}:canary")
        try:
            programs.validate_program_name(rest)
        except ValueError:
            raise ValueError(f"{rest!r} is not a valid tag name. A tag name follows the program name syntax.") from None
        return cls(name=name, tag=rest)

    def __str__(self) -> str:
        if self.version is not None:
            return f"{self.name}@{self.version}"
        if self.tag is not None:
            return f"{self.name}:{self.tag}"
        return self.name


def is_deployment_id(text: str) -> bool:
    """True for a whole ``d_`` deployment id, the only string the SDK sends as one."""
    return bool(_VERSION_ID.fullmatch(text))


def is_deployment_reference(text: str) -> bool:
    """True for a ``d_`` id, a legacy deployment UUID, or a prefix of either.

    The CLI reads any other target as a program address. A program whose name looks
    like a deployment id is reached as ``name:tag``.
    """
    return bool(_DEPLOYMENT_REFERENCE.fullmatch(text))


def parse_target(text: str) -> str | ProgramAddress:
    """A CLI target: a deployment id or prefix as given, or else a program address."""
    if is_deployment_reference(text):
        return text
    return ProgramAddress.parse(text)


def refuse_version_in_program_slot(value: str, flag: str = "PROGRAM") -> str:
    """Return ``value`` when it names a program, and refuse an address that names a version.

    A slot that takes a program, such as ``cmpnd programs show`` or ``--program``, takes
    its name or its ``p_`` id. A version is a deployment, which the version commands take.
    """
    if ":" in value or "@" in value:
        name = re.split(r"[:@]", value, maxsplit=1)[0] or "NAME"
        raise ValueError(
            f"{flag} takes a program, not a version, so {value!r} cannot go there. "
            f"Use {name!r}. List its versions with `cmpnd deployments list --program {name}`, "
            f"and run one with `cmpnd run {value} '{{...}}'`."
        )
    return value


def _unsupported_on(exc: _http.ApiError) -> bool:
    """True when a tag route's refusal means the server has no such route.

    A serve that predates versions answers ``404`` with no error code, or ``405`` where
    its ``GET /api/v1/programs/`` subtree pattern matches the path. Every refusal the tag
    routes send for a real reason carries an error code or a program the caller named.
    """
    return exc.status_code == 405 or (exc.status_code == 404 and getattr(exc, "error_code", None) is None)


def program_id(client: _http.ApiClient, name: str) -> str:
    """The ``p_`` id of the caller's program whose current name is ``name``."""
    found = client.get(f"/api/v1/programs/by-name/{quote(name, safe='')}")
    return str(found["program_id"])


def tags(client: _http.ApiClient, program: str) -> list[dict[str, Any]]:
    """The tags of the program with ``p_`` id ``program``, each with its version and default flag."""
    try:
        answer = client.get(f"/api/v1/programs/{program}/tags")
    except _http.ApiError as exc:
        if _unsupported_on(exc):
            raise VersionsUnsupported(getattr(client, "_endpoint", "")) from exc
        raise
    return list(answer.get("tags") or [])


def default_tag(client: _http.ApiClient, program: str, name: str) -> dict[str, Any]:
    """The program's default tag, or an error naming the command that sets one."""
    for tag in tags(client, program):
        if tag.get("is_default"):
            return tag
    remedy = _http.Remedy(
        steps=(_http.RemedyStep(kind="command", command=f"cmpnd programs tag {name} main <d_…> --create"),),
    )
    raise _http.ApiError(
        f"Program {name} has no default tag, so its bare name names no version. "
        f"Point one at a version with `{remedy.steps[0]}`, or run a tag as `cmpnd run {name}:TAG`.",
        error_code="no_default_tag",
        remedy=remedy,
    )


def resolve_version(client: _http.ApiClient, address: ProgramAddress) -> str:
    """The ``d_`` id the address names, read now.

    A run resolves its tag on the server instead (:func:`run_path`); download and
    optimize act on the version this returns.
    """
    program = program_id(client, address.name)
    if address.version is not None:
        deployment = client.get(f"/api/v1/deployments/{address.version}")
        if deployment.get("program_id") != program:
            raise _http.ApiError(
                f"{address.version} is not a version of {address.name}. "
                f"`cmpnd deployments list --program {address.name}` lists its versions."
            )
        return address.version
    if address.tag is None:
        return str(default_tag(client, program, address.name)["deployment_id"])
    wanted = address.tag.lower()
    for tag in tags(client, program):
        if str(tag.get("name", "")).lower() == wanted:
            return str(tag["deployment_id"])
    remedy = _http.Remedy(
        steps=(
            _http.RemedyStep(kind="command", command=f"cmpnd programs tags {address.name}"),
            _http.RemedyStep(kind="command", command=f"cmpnd programs tag {address.name} {address.tag} <d_…> --create"),
        ),
    )
    raise _http.ApiError(
        f"Program {address.name} has no tag {address.tag}. `{remedy.steps[0]}` lists its tags.",
        status_code=404,
        error_code="unknown_tag",
        remedy=remedy,
    )


def run_path(client: _http.ApiClient, address: ProgramAddress) -> str:
    """The route that runs the version the address names.

    A tag, or a bare name's default tag, resolves on the server when the run is
    accepted, so the run records the version the tag held then and a key that may
    only execute can run it. An exact version runs through its own route once it is
    checked to belong to the program, which reads the program and the deployment.
    """
    name = quote(address.name, safe="")
    if address.version is not None:
        return f"/api/v1/deployments/{resolve_version(client, address)}/runs"
    if address.tag is None:
        return f"/api/v1/programs/by-name/{name}/runs"
    return f"/api/v1/programs/by-name/{name}/tags/{quote(address.tag, safe='')}/runs"
