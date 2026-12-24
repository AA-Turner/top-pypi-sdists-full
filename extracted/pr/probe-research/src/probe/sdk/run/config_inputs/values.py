"""What a config value is sent as: a catalog ref as `target`, a uri the server reads as `source`, an
unknown scheme as `other:<uri>` (after the credential check on the value as written), else nothing."""

from __future__ import annotations

import re
from dataclasses import dataclass

from ...catalog.uri_credentials import find_uri_credential
from ...catalog.refs import SourceRef
from ...catalog.vocab import SOURCE_KEY_PREFIXES, SOURCE_URI_SCHEMES
from .reasons import UnresolvedReason

#: `<kind>:<body>` with a word before the colon: a catalog ref the server resolves (dataset:, eval:, ...).
_REF_FORM = re.compile(r"^(?P<prefix>[A-Za-z][A-Za-z0-9_]*):(?P<body>\S.*)$")
#: `user@host:path`, an scp-style git remote.
_SCP_GIT = re.compile(r"^[A-Za-z0-9._-]+@[A-Za-z0-9.-]+:[^/]")
#: The `other:` key a scheme the server does not read is kept under.
OTHER_PREFIX = "other:"


@dataclass(frozen=True)
class UseTarget:
    """What one value is sent as (a ref string or a `SourceRef` by uri), or why it is not sent."""

    target: str | SourceRef | None = None
    reason: UnresolvedReason | None = None


def to_use_target(value: str, *, is_kept: bool = False) -> UseTarget:
    """The `/uses` target for one config value. A credential in the value as written refuses it here,
    so a token never leaves the machine, even inside an `other:` key; not when the run keeps its text (``is_kept``),
    where `record_use` takes it out for a server that cannot keep it."""
    raw = value.strip()
    if not raw:
        return UseTarget(reason=UnresolvedReason.BAD_VALUE)
    if not is_kept and find_uri_credential(raw) is not None:
        return UseTarget(reason=UnresolvedReason.CREDENTIAL)
    scheme, separator, _ = raw.partition("://")
    if separator:
        if scheme.lower() in SOURCE_URI_SCHEMES:
            return UseTarget(target=SourceRef(uri=raw))
        return UseTarget(target=SourceRef(uri=OTHER_PREFIX + raw))
    if raw.startswith("/") or _SCP_GIT.match(raw):
        return UseTarget(target=SourceRef(uri=raw))
    form = _REF_FORM.match(raw)
    if form is None:
        return UseTarget(reason=UnresolvedReason.BAD_VALUE)
    if form.group("prefix").lower() in SOURCE_KEY_PREFIXES:
        return UseTarget(target=SourceRef(uri=raw))
    return UseTarget(target=raw)
