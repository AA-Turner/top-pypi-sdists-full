"""Values a connection declares for checking what its provider sends to the workspace."""

import hashlib
import re
from collections.abc import Mapping, Set
from typing import Any

from pydantic import BaseModel, ConfigDict

from segmentstream_connections._oauth2 import Secret, SecretReference

_FIELD_KEY = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_MAXIMUM_VERIFICATION_VALUES = 8


class Uses(BaseModel):
    """A verification value that is another value of the same connection.

    Some providers sign what they send with a secret the connection already holds, such as an
    OAuth application's client secret or a Meta app secret: ``uses("client_secret")`` checks
    signatures against it instead of asking members to paste it twice. Only signature checks
    read it; a registration token is always a value of its own.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    field: str


def uses(field: str) -> Uses:
    """The verification value that is the connection's own `field`, such as ``client_secret``."""

    return Uses(field=field)


VerificationValue = SecretReference | Uses


def validate_verification(
    value: Mapping[str, VerificationValue],
) -> dict[str, VerificationValue]:
    """Checks names and kinds; which fields `uses` may name is the connection's check."""

    from segmentstream_connections._api_key import Value

    if len(value) > _MAXIMUM_VERIFICATION_VALUES:
        raise ValueError(
            f"a connection declares at most {_MAXIMUM_VERIFICATION_VALUES} verification values"
        )
    for name, reference in value.items():
        # The name is the field key as is: `webhook__secret` would become `webhook_secret`.
        if (
            _FIELD_KEY.fullmatch(name) is None
            or re.sub(r"[^a-z0-9]+", "_", name).strip("_") != name
        ):
            raise ValueError(
                f"verification value {name!r} is named in lowercase with underscores, "
                "such as webhook_signing_secret"
            )
        if isinstance(reference, Value):
            raise ValueError("a verification value must be a Secret(...), not a Value(...)")
    return dict(value)


def check_verification_fields(
    verification: Mapping[str, VerificationValue],
    fields: Set[str],
    usable: Set[str],
) -> None:
    """Verification values are named apart from the connection's other fields, and `uses`
    names one of the secrets `usable` lists."""

    clashes = sorted(set(verification) & set(fields))
    if clashes:
        raise ValueError(
            "verification values must be named apart from the connection's other values: "
            + ", ".join(clashes)
        )
    for name, reference in verification.items():
        if isinstance(reference, Uses) and reference.field not in usable:
            choices = ", ".join(sorted(usable)) or "none"
            raise ValueError(
                f"verification value {name!r} uses {reference.field!r}, which is not a secret "
                f"of this connection (secrets it may use: {choices})"
            )


def verification_manifest(
    key: str, verification: Mapping[str, VerificationValue]
) -> list[dict[str, Any]]:
    """The manifest's `verification` entries, an owned secret bound to each declared field."""

    identity = hashlib.sha256(key.strip().encode()).hexdigest()[:32]
    entries: list[dict[str, Any]] = []
    for field, reference in verification.items():
        if isinstance(reference, Uses):
            entries.append({"field": field, "uses": reference.field})
            continue
        secret = (
            SecretReference(
                type="owned_secret",
                name=f"connection-{identity}-{field.replace('_', '-')}",
                label=reference.label or field.replace("_", " ").capitalize(),
                description=reference.description,
            )
            if isinstance(reference, Secret)
            else reference
        )
        entries.append(
            {"field": field, "secret": secret.model_dump(mode="json", exclude_none=True)}
        )
    return entries
