"""Was a server refused for its certificate, rather than not reached?"""

from __future__ import annotations

import re
import ssl

#: OpenSSL's words, kept where only an error's text is (the Probe service relays a failed send as text).
_REFUSED_TEXT = re.compile(r"CERTIFICATE_VERIFY_FAILED|certificate verify failed", re.IGNORECASE)
_REASON = re.compile(r"certificate verify failed: (?P<reason>.+?)(?: \(_ssl\.c:\d+\))?[\])'\"]*$", re.IGNORECASE | re.MULTILINE)
_DEPTH = 8


def get_refused_reason(exc: BaseException | None) -> str | None:
    """Why the certificate was refused, in OpenSSL's words; None when `exc` (or what raised it) is anything else."""
    for _ in range(_DEPTH):
        if exc is None:
            return None
        if isinstance(exc, ssl.SSLCertVerificationError):
            return exc.verify_message or "certificate verify failed"
        if _REFUSED_TEXT.search(str(exc)):
            found = _REASON.search(str(exc))
            return found["reason"].strip() if found else "certificate verify failed"
        reason = getattr(exc, "reason", None)
        exc = reason if isinstance(reason, BaseException) else exc.__cause__ or exc.__context__
    return None
