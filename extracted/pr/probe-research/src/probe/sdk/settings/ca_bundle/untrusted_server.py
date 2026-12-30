"""What to tell a person whose own server's certificate this computer refused, and what fixes it."""

from __future__ import annotations

import re

from probe.foundation.machine_slot import is_our_address
from probe.foundation.tls.tls import is_replaced
from probe.foundation.tls.untrusted import get_refused_reason

#: OpenSSL's words for "no CA this computer trusts signed it": a root or a leaf it never heard of, or a chain cut short.
_UNKNOWN_CA = re.compile(r"self.signed certificate|unable to get (?:local )?issuer|unable to verify the first", re.I)


def describe_untrusted(server: str | None, exc: BaseException | None) -> str | None:
    """Two sentences: the server did answer, and the command that makes its certificate trusted. None for any other
    failure, and for our own servers (a public CA signed those: nothing here is theirs to save)."""
    from ..hosted import remove_url_login  # it reads the settings, which save the CA

    reason = None if not server or is_our_address(server) else get_refused_reason(exc)
    shown = remove_url_login(server) if reason else None
    if not shown:
        return None
    said = f"your Probe server at {shown} answered, but this computer does not trust its certificate ({reason})"
    if not _UNKNOWN_CA.search(reason):
        return f"{said}. That certificate needs fixing on the server: no setting on this computer changes it."
    if (variable := is_replaced()) is not None:
        return (f"{said}. {variable} is set here and replaces every other CA, one saved with Probe too: add your "
                "company's CA to what it names, or unset it.")
    return (f"{said}. If your company's own CA signed it, save that CA here: "
            f"`probe login --endpoint-only --base-url {shown} --ca-bundle <its .pem file>`.")
