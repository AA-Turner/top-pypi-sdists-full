"""The catalog pointer (a source uri, a homepage, a dataset version's uri) to send: without its credential, unless its
write keeps its text."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..keep_secrets import can_server_keep, get_keep_reason, note_hidden
from .uri_credentials import find_uri_credential, strip_credential

if TYPE_CHECKING:  # pragma: no cover
    from ..client.client import Client

#: The rule a shortened pointer is named by (the server's `KeepableRule.CREDENTIAL_URI`).
CREDENTIAL_URI_RULE = "credential-uri"


def drop_credential(uri: Any, field: str = "uri", *, client: "Client | None" = None, run: object = None) -> Any:
    """The pointer to send for `uri`: without its credential, which the notice then names, or as given when the write
    (or ``run``) keeps its text. A server that cannot keep text, or gives no answer, gets it without the credential too,
    and the notice says why."""
    if not isinstance(uri, str) or find_uri_credential(uri) is None:
        return uri
    place = f"the {field}"
    if get_keep_reason(run) is not None:
        can_keep = client is None or can_server_keep(client)
        if can_keep:
            return uri
        place += (", which this Probe server cannot keep yet" if can_keep is False
                  else ", as Probe did not say if it can keep it")
    note_hidden(place, run=run, rule=CREDENTIAL_URI_RULE, transport=getattr(client, "transport", None))
    return strip_credential(uri)
