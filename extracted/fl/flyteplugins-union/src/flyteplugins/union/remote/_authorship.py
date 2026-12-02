"""Who created and last updated a control-plane object.

The cluster service stamps ``Authorship`` (``created_by`` / ``updated_by``) on
clusters, cluster pools and queues from the caller of every mutating RPC.
Objects written before the server recorded authorship carry no ``authorship``
at all, and a server without identity enrichment returns only the opaque
subject, which is useless to a reader. Everything here therefore treats
authorship as optional and renders an identity only when it has a human-readable
form — never the bare subject.
"""

from __future__ import annotations

from flyteidl2.common.identity_pb2 import EnrichedIdentity


def format_identity(identity: EnrichedIdentity) -> str:
    """Render an ``EnrichedIdentity`` as one short human-readable string, or "".

    Users read as ``FIRST LAST EMAIL`` (whichever of name and email the server
    sent, handle when neither); applications read as their name tagged
    ``(app)``. An identity the server did not enrich (subject only) or did not
    set reads as "" — the opaque subject is never shown.
    """
    which = identity.WhichOneof("principal")
    if which == "user":
        spec = identity.user.spec
        parts = [part for part in (spec.first_name, spec.last_name, spec.email) if part]
        return " ".join(parts) or spec.user_handle
    if which == "application":
        name = identity.application.spec.name
        return f"{name} (app)" if name else ""
    return ""


class AuthorshipMixin:
    """``created_by`` / ``updated_by`` for a remote object whose ``pb2`` carries ``authorship``."""

    pb2: object

    @property
    def created_by(self) -> str:
        """Who created the object, or "" when the server did not say or sent only a subject."""
        return format_identity(self.pb2.authorship.created_by)  # type: ignore[attr-defined]

    @property
    def updated_by(self) -> str:
        """Who last changed the object (spec, state, deletion or undeletion), or "" as above."""
        return format_identity(self.pb2.authorship.updated_by)  # type: ignore[attr-defined]

    @property
    def has_authorship(self) -> bool:
        """True when at least one of ``created_by`` / ``updated_by`` renders as something readable."""
        return bool(self.created_by or self.updated_by)

    def authorship_rows(self) -> list[tuple[str, str]]:
        """Label / value rows for a detail view; empty when nothing renders."""
        if not self.has_authorship:
            return []
        return [("created by", self.created_by or "—"), ("updated by", self.updated_by or "—")]
