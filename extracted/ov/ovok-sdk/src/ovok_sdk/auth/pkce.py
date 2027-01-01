"""PKCE (RFC 7636) verifier and challenge generation."""

from __future__ import annotations

import base64
import hashlib
import secrets
import string
from dataclasses import dataclass, field

VERIFIER_LENGTH = 128
UNRESERVED_CHARACTERS = string.ascii_letters + string.digits + "-._~"
ASCII = "ascii"
BASE64_PADDING = "="


@dataclass(frozen=True)
class PkcePair:
    """A PKCE code verifier and its S256 challenge.

    Attributes:
        code_verifier: Random secret; never shown in `repr`.
        code_challenge: Base64url SHA-256 of the verifier, without padding.
    """

    code_verifier: str = field(repr=False)
    code_challenge: str


def generate_pkce_pair() -> PkcePair:
    """Return a new random verifier of 128 unreserved characters and its challenge."""
    verifier = "".join(secrets.choice(UNRESERVED_CHARACTERS) for _ in range(VERIFIER_LENGTH))
    return PkcePair(verifier, code_challenge_for(verifier))


def code_challenge_for(verifier: str) -> str:
    """Return the S256 code challenge for `verifier`."""
    digest = hashlib.sha256(verifier.encode(ASCII)).digest()
    return base64.urlsafe_b64encode(digest).decode(ASCII).rstrip(BASE64_PADDING)
