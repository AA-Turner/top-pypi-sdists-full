"""The one rule for when a refusal is about the credential (`sdk/settings/key_refusal.py` acts on it).

A 401 is always the credential. A 403 is the credential only when its message says so (team or membership gone,
revoked, expired); a missing SCOPE or role, or one workspace's lock, is an ordinary refusal and the key still works.
Stdlib only and here, not in the SDK: `probe.analytics` asks it too, and sits below the SDK.
"""

from __future__ import annotations

import re

#: The server's 403s that are about the credential, not the request
#: (`app/auth/dependencies.py`, `app/auth/onboarding.py`, the upload guard).
_CREDENTIAL_403 = re.compile(
    r"no active team|active team is required|not a member|team no longer exists|revoked|expired",
    re.IGNORECASE,
)


def is_credential_refused(status: int | None, message: str | None) -> bool:
    """Did Probe refuse the credential itself (not one request's scope)?"""
    if status == 401:
        return True
    return status == 403 and bool(_CREDENTIAL_403.search(message or ""))
