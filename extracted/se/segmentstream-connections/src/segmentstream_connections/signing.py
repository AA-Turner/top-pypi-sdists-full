"""Values an API-key connection computes for each request, such as a signature.

A provider that signs each call, such as Binance Pay, differs from another in which bytes it
signs and how they are written, rarely in the cryptography. `Signing` declares, as data, the
headers and query parameters the backend computes for every request through the connection::

    from segmentstream_connections import ApiKeyConnection, Secret
    from segmentstream_connections.signing import (
        Body, Concat, Credential, Encode, Hmac, Nonce, Signing, Timestamp,
    )

    signed = Concat(Timestamp("milliseconds"), "\\n", Nonce(32), "\\n", Body(), "\\n")
    ApiKeyConnection(
        key="binance_pay",
        name="Binance Pay",
        provider="binance-pay",
        apis={"api": "https://bpay.binanceapi.com/"},
        headers={"BinancePay-Certificate-SN": Secret(label="API key")},
        signing=Signing(
            secrets={"secret_key": Secret(label="Secret key")},
            headers={
                "BinancePay-Timestamp": Timestamp("milliseconds"),
                "BinancePay-Nonce": Nonce(32),
                "BinancePay-Signature": Encode(
                    "HEX", Hmac("sha512", Credential("secret_key"), signed)
                ),
            },
        ),
    )

The backend evaluates the declaration over the request exactly as it is sent: the method, the
URL with every configured query value, and the body (empty for GET and HEAD). A request has one
instant, so every `Timestamp` agrees, and one `Nonce` per length and alphabet. A value that reads
a configured secret is masked in responses like the secret itself; workspace code never sees the
secrets or runs during signing.

A provider that signs the values of a request rather than its bytes combines `QueryValues` and
`Replace`. Alta's report.alta.ru, for one, takes the MD5 of the path after ``/api/v`` without
slashes, the query values and the MD5s of the API key and the secret::

    def md5(value: Expression) -> Encode:
        return Encode("hex", Hash("md5", value))

    ApiKeyConnection(
        key="alta_report",
        name="Alta report",
        provider="alta-report",
        apis={"api": "https://report.alta.ru/api/"},
        query={"apikey": Secret(label="API key")},
        signing=Signing(
            secrets={"secret": Secret(label="Secret")},
            query={
                "hash": md5(
                    Concat(
                        Replace(Replace(Path(), "/api/v", ""), "/", ""),
                        QueryValues(exclude=["apikey"]),
                        md5(Credential("apikey")),
                        md5(Credential("secret")),
                    )
                ),
            },
        ),
    )
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from segmentstream_connections._oauth2 import SecretReference

_MAXIMUM_PLACEMENTS = 8
_MAXIMUM_NODES = 64
_MAXIMUM_DEPTH = 8
_MAXIMUM_TEXT = 256
_NONCE_LENGTHS = range(8, 65)
_FIELD_KEY = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_MAXIMUM_OFFSET = 86_400
_MAXIMUM_JWT_ENTRIES = 16
_JWT_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,31}$")
_MAXIMUM_EXCLUDED = 16
_MAXIMUM_PARAMETER_NAME = 128

type Algorithm = Literal["md5", "sha1", "sha256", "sha512"]


class _Node:
    """One operation of an expression."""

    def manifest(self) -> object:
        raise NotImplementedError

    def children(self) -> tuple[Expression, ...]:
        return ()

    def gives_text(self) -> bool:
        return True


type Expression = str | _Node


def _check(value: object) -> None:
    if not isinstance(value, str | _Node):
        raise TypeError(
            "a signing expression is text or a signing operation, such as Body() or Hmac(...)"
        )


@dataclass(frozen=True)
class Body(_Node):
    """The request body exactly as sent, as bytes; empty for GET and HEAD."""

    def manifest(self) -> object:
        return {"op": "body"}

    def gives_text(self) -> bool:
        return False


@dataclass(frozen=True)
class Method(_Node):
    """The request method in uppercase, such as ``POST``."""

    def manifest(self) -> object:
        return {"op": "method"}


@dataclass(frozen=True)
class Host(_Node):
    """The host the request is sent to, with its port when not the default one."""

    def manifest(self) -> object:
        return {"op": "host"}


@dataclass(frozen=True)
class Path(_Node):
    """The URL path as sent, percent-encoded, such as ``/api/v3/order``."""

    def manifest(self) -> object:
        return {"op": "path"}


@dataclass(frozen=True)
class RequestTarget(_Node):
    """The encoded path and optional query before the signature's own query placements."""

    def manifest(self) -> object:
        return {"op": "request_target"}


@dataclass(frozen=True)
class Query(_Node):
    """The query string as sent, without ``?``, with every configured query value in it."""

    def manifest(self) -> object:
        return {"op": "query"}


@dataclass(frozen=True)
class QueryValues(_Node):
    """The query parameters' values as sent, percent-decoded and one after another without their
    names, in the order of the URL, leaving out the parameters ``exclude`` names, such as
    ``QueryValues(exclude=["apikey"])``. Configured query values are in the URL like any other."""

    exclude: Sequence[str] = ()

    def __post_init__(self) -> None:
        if isinstance(self.exclude, str):
            raise ValueError("QueryValues exclude is a list of parameter names, not one name")
        names = tuple(self.exclude)
        if len(names) > _MAXIMUM_EXCLUDED:
            raise ValueError(f"QueryValues excludes at most {_MAXIMUM_EXCLUDED} parameters")
        for name in names:
            if not isinstance(name, str) or not 0 < len(name) <= _MAXIMUM_PARAMETER_NAME:
                raise ValueError(
                    "QueryValues excludes parameters by name, each up to "
                    f"{_MAXIMUM_PARAMETER_NAME} characters"
                )
        object.__setattr__(self, "exclude", names)

    def manifest(self) -> object:
        return {"op": "query_values", **({"exclude": list(self.exclude)} if self.exclude else {})}


@dataclass(frozen=True)
class Timestamp(_Node):
    """The request's instant, in Unix units, ISO 8601 UTC text or HTTP-date (IMF-fixdate).

    ``offset`` moves it by whole seconds, such as a token's expiry: ``Timestamp(offset=120)``.
    """

    unit: Literal["seconds", "milliseconds", "iso8601", "http-date"] = "seconds"
    offset: int = 0

    def __post_init__(self) -> None:
        if self.unit not in ("seconds", "milliseconds", "iso8601", "http-date"):
            raise ValueError("Timestamp unit is seconds, milliseconds, iso8601 or http-date")
        if (
            isinstance(self.offset, bool)
            or not isinstance(self.offset, int)
            or abs(self.offset) > _MAXIMUM_OFFSET
        ):
            raise ValueError("Timestamp offset is a whole number of seconds within a day")

    def manifest(self) -> object:
        return {
            "op": "timestamp",
            "unit": self.unit,
            **({"offset": self.offset} if self.offset else {}),
        }


@dataclass(frozen=True)
class Nonce(_Node):
    """A random value of ``length`` characters, new for each request and the same within one."""

    length: int
    alphabet: Literal["alphanumeric", "hex", "digits"] = "alphanumeric"

    def __post_init__(self) -> None:
        if (
            isinstance(self.length, bool)
            or not isinstance(self.length, int)
            or self.length not in _NONCE_LENGTHS
        ):
            raise ValueError("Nonce length is a whole number from 8 to 64")
        if self.alphabet not in ("alphanumeric", "hex", "digits"):
            raise ValueError("Nonce alphabet is alphanumeric, hex or digits")

    def manifest(self) -> object:
        return {"op": "nonce", "length": self.length, "alphabet": self.alphabet}


@dataclass(frozen=True)
class Credential(_Node):
    """A configured value of the connection, by its header, query or path name, or the name of
    a `Signing` secret, such as ``Credential("secret_key")``. Sent as configured, without a
    header's scheme."""

    name: str

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("Credential names a declared header, query, path or signing value")

    @property
    def field(self) -> str:
        return re.sub(r"[^a-z0-9]+", "_", self.name.lower()).strip("_")

    def manifest(self) -> object:
        return {"op": "credential", "field": self.field}


class Concat(_Node):
    """The parts one after another; bytes when any part is bytes."""

    __slots__ = ("parts",)

    def __init__(self, *parts: Expression) -> None:
        if not parts:
            raise ValueError("Concat takes at least one part")
        for part in parts:
            _check(part)
        self.parts: tuple[Expression, ...] = parts

    def children(self) -> tuple[Expression, ...]:
        return self.parts

    def gives_text(self) -> bool:
        return all(_gives_text(part) for part in self.parts)

    def manifest(self) -> object:
        return {"op": "concat", "parts": [_manifest(part) for part in self.parts]}

    def __repr__(self) -> str:
        return f"Concat({', '.join(map(repr, self.parts))})"


@dataclass(frozen=True)
class Replace(_Node):
    """The text of ``value`` with every occurrence of the text ``old`` replaced by ``new``, such
    as ``Replace(Path(), "/", "")``. ``old`` and ``new`` are plain text, not patterns."""

    value: Expression
    old: str
    new: str

    def __post_init__(self) -> None:
        _check(self.value)
        if not _gives_text(self.value):
            raise ValueError("Replace takes text; wrap a digest or the body in Encode(...)")
        if not isinstance(self.old, str) or not 0 < len(self.old) <= _MAXIMUM_TEXT:
            raise ValueError(f"Replace replaces text of 1 to {_MAXIMUM_TEXT} characters")
        if not isinstance(self.new, str) or len(self.new) > _MAXIMUM_TEXT:
            raise ValueError(f"Replace replaces it with text of at most {_MAXIMUM_TEXT} characters")

    def children(self) -> tuple[Expression, ...]:
        return (self.value,)

    def manifest(self) -> object:
        return {"op": "replace", "value": _manifest(self.value), "old": self.old, "new": self.new}


@dataclass(frozen=True)
class Hash(_Node):
    """The digest of a value, as bytes; wrap it in `Encode` to send it."""

    algorithm: Algorithm
    value: Expression

    def __post_init__(self) -> None:
        _algorithm(self.algorithm)
        _check(self.value)

    def children(self) -> tuple[Expression, ...]:
        return (self.value,)

    def gives_text(self) -> bool:
        return False

    def manifest(self) -> object:
        return {"op": "hash", "algorithm": self.algorithm, "value": _manifest(self.value)}


@dataclass(frozen=True)
class Hmac(_Node):
    """The HMAC of a value with a key, as bytes; wrap it in `Encode` to send it."""

    algorithm: Algorithm
    key: Expression
    value: Expression

    def __post_init__(self) -> None:
        _algorithm(self.algorithm)
        _check(self.key)
        _check(self.value)

    def children(self) -> tuple[Expression, ...]:
        return (self.key, self.value)

    def gives_text(self) -> bool:
        return False

    def manifest(self) -> object:
        return {
            "op": "hmac",
            "algorithm": self.algorithm,
            "key": _manifest(self.key),
            "value": _manifest(self.value),
        }


@dataclass(frozen=True)
class Encode(_Node):
    """Bytes as text: ``hex``, uppercase ``HEX``, ``base64`` or ``base64url``."""

    encoding: Literal["hex", "HEX", "base64", "base64url"]
    value: Expression

    def __post_init__(self) -> None:
        if self.encoding not in ("hex", "HEX", "base64", "base64url"):
            raise ValueError("Encode encoding is hex, HEX, base64 or base64url")
        _check(self.value)

    def children(self) -> tuple[Expression, ...]:
        return (self.value,)

    def manifest(self) -> object:
        return {"op": "encode", "encoding": self.encoding, "value": _manifest(self.value)}


@dataclass(frozen=True)
class Decode(_Node):
    """The bytes ``hex`` or ``base64`` text stands for, such as a key issued in base64."""

    encoding: Literal["hex", "base64"]
    value: Expression

    def __post_init__(self) -> None:
        if self.encoding not in ("hex", "base64"):
            raise ValueError("Decode encoding is hex or base64")
        _check(self.value)

    def children(self) -> tuple[Expression, ...]:
        return (self.value,)

    def gives_text(self) -> bool:
        return False

    def manifest(self) -> object:
        return {"op": "decode", "encoding": self.encoding, "value": _manifest(self.value)}


@dataclass(frozen=True)
class Number:
    """A JWT header or claim written as a JSON number, such as ``Number(Timestamp(offset=120))``."""

    value: Expression

    def __post_init__(self) -> None:
        _check(self.value)
        if not _gives_text(self.value):
            raise ValueError("Number takes text, such as a Timestamp")


class Jwt(_Node):
    """A signed JSON Web Token, as text: ``ES256`` with a P-256 key or ``EdDSA`` with an Ed25519
    key, given as PEM (escaped newlines are accepted) or, for Ed25519, base64.

    ``header`` adds to ``{"alg": ..., "typ": "JWT"}``; ``claims`` is the payload. Each value is
    text, or a `Number`. Send it with ``Concat("Bearer ", Jwt(...))``.
    """

    __slots__ = ("algorithm", "claims", "header", "key")

    def __init__(
        self,
        algorithm: Literal["ES256", "EdDSA"],
        key: Expression,
        *,
        claims: Mapping[str, Expression | Number],
        header: Mapping[str, Expression | Number] | None = None,
    ) -> None:
        if algorithm not in ("ES256", "EdDSA"):
            raise ValueError("the JWT algorithm is ES256 or EdDSA")
        _check(key)
        if not _gives_text(key):
            raise ValueError("the JWT key is text, such as a Credential")
        if not claims:
            raise ValueError("a JWT has at least one claim")
        for entries, where in ((header or {}, "header"), (claims, "claims")):
            if len(entries) > _MAXIMUM_JWT_ENTRIES:
                raise ValueError(f"a JWT {where} has at most {_MAXIMUM_JWT_ENTRIES} entries")
            for name, value in entries.items():
                if _JWT_NAME.fullmatch(name) is None:
                    raise ValueError(f"JWT {where} name {name!r} is invalid")
                if where == "header" and name in ("alg", "typ"):
                    raise ValueError("the JWT header's alg and typ are set from the algorithm")
                inner = value.value if isinstance(value, Number) else value
                _check(inner)
                if not _gives_text(inner):
                    raise ValueError(f"JWT {where} {name!r} gives bytes; wrap it in Encode(...)")
        self.algorithm = algorithm
        self.key = key
        self.header: dict[str, Expression | Number] = dict(header or {})
        self.claims: dict[str, Expression | Number] = dict(claims)

    def children(self) -> tuple[Expression, ...]:
        return (
            self.key,
            *(
                value.value if isinstance(value, Number) else value
                for value in [*self.header.values(), *self.claims.values()]
            ),
        )

    def manifest(self) -> object:
        def entry(value: Expression | Number) -> object:
            return (
                {"op": "number", "value": _manifest(value.value)}
                if isinstance(value, Number)
                else _manifest(value)
            )

        return {
            "op": "jwt",
            "algorithm": self.algorithm,
            "key": _manifest(self.key),
            "header": {name: entry(value) for name, value in self.header.items()},
            "claims": {name: entry(value) for name, value in self.claims.items()},
        }

    def __repr__(self) -> str:
        return f"Jwt({self.algorithm!r}, ...)"


def _algorithm(value: object) -> None:
    if value not in ("md5", "sha1", "sha256", "sha512"):
        raise ValueError("the algorithm is md5, sha1, sha256 or sha512")


def _gives_text(expression: Expression) -> bool:
    return isinstance(expression, str) or expression.gives_text()


def _manifest(expression: Expression) -> object:
    return expression if isinstance(expression, str) else expression.manifest()


def _walk(expression: Expression, depth: int = 1) -> tuple[int, int, set[str]]:
    """Node count, depth and the fields an expression reads."""

    if isinstance(expression, str):
        if len(expression) > _MAXIMUM_TEXT:
            raise ValueError(f"signing text is at most {_MAXIMUM_TEXT} characters")
        return 1, depth, set()
    nodes, deepest = 1, depth
    fields = {expression.field} if isinstance(expression, Credential) else set()
    for child in expression.children():
        child_nodes, child_depth, child_fields = _walk(child, depth + 1)
        nodes += child_nodes
        deepest = max(deepest, child_depth)
        fields |= child_fields
    return nodes, deepest, fields


class Signing(BaseModel):
    """Headers and query parameters the backend computes for each request.

    `secrets` declares values only the signing reads, such as a secret key, configured after
    deployment like the connection's other values; name each in lowercase with underscores and
    read it with ``Credential(name)``. `headers` and `query` map each name the provider expects
    to an expression that gives text: wrap a digest in `Encode`. At most 8 placements, each of up
    to 64 operations nested at most 8 deep.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, arbitrary_types_allowed=True)

    secrets: Mapping[str, SecretReference] = Field(default_factory=dict)
    headers: Mapping[str, str | _Node] = Field(default_factory=dict)
    query: Mapping[str, str | _Node] = Field(default_factory=dict)

    @field_validator("secrets")
    @classmethod
    def validate_secrets(cls, value: Mapping[str, SecretReference]) -> dict[str, SecretReference]:
        from segmentstream_connections._api_key import Value

        for name, reference in value.items():
            # The name is the field key as is: `api__secret` would become `api_secret`.
            if (
                _FIELD_KEY.fullmatch(name) is None
                or re.sub(r"[^a-z0-9]+", "_", name).strip("_") != name
            ):
                raise ValueError(
                    f"signing secret {name!r} is named in lowercase with underscores, "
                    "such as secret_key"
                )
            if isinstance(reference, Value):
                raise ValueError("a signing secret must be a Secret(...), not a Value(...)")
        return dict(value)

    @model_validator(mode="after")
    def validate_placements(self) -> Signing:
        placements = [*self.headers.items(), *self.query.items()]
        if not placements:
            raise ValueError("Signing places at least one header or query parameter")
        if len(placements) > _MAXIMUM_PLACEMENTS:
            raise ValueError(f"Signing places at most {_MAXIMUM_PLACEMENTS} values")
        for name, expression in placements:
            _check(expression)
            nodes, depth, _ = _walk(expression)
            if nodes > _MAXIMUM_NODES or depth > _MAXIMUM_DEPTH:
                raise ValueError(
                    f"the signing of {name!r} has more than {_MAXIMUM_NODES} operations or "
                    f"is nested more than {_MAXIMUM_DEPTH} deep"
                )
            if not _gives_text(expression):
                raise ValueError(
                    f"the signing of {name!r} gives bytes; wrap a digest or the body in Encode(...)"
                )
        lowered = [name.lower() for name in self.headers]
        if len(set(lowered)) != len(lowered):
            raise ValueError("signing header names must be unique regardless of case")
        return self

    @property
    def fields(self) -> set[str]:
        """The configured values the placements read, by field key."""

        read: set[str] = set()
        for expression in [*self.headers.values(), *self.query.values()]:
            read |= _walk(expression)[2]
        return read

    def manifest(self) -> Mapping[str, object]:
        return {
            **(
                {"headers": {name: _manifest(value) for name, value in self.headers.items()}}
                if self.headers
                else {}
            ),
            **(
                {"query": {name: _manifest(value) for name, value in self.query.items()}}
                if self.query
                else {}
            ),
        }


__all__ = [
    "Body",
    "Concat",
    "Credential",
    "Decode",
    "Encode",
    "Expression",
    "Hash",
    "Hmac",
    "Host",
    "Jwt",
    "Method",
    "Nonce",
    "Number",
    "Path",
    "Query",
    "QueryValues",
    "Replace",
    "RequestTarget",
    "Signing",
    "Timestamp",
]
