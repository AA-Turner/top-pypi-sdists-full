"""DPoP proofs (RFC 9449) with Olyzon's claims, the client side of shady-sts's
`@olyzon-tv/dpop` (shady-packages), which verifies them: keep the two in step (and in step with
the TypeScript SDK's `core/dpop.ts`).

Besides RFC 9449's claims, a proof covers the request's query (`htq`) and, by
default, its body (`hbd`): the base64url SHA-256 of the raw query string and of
the exact body bytes, so a proof copied from one request is useless with any
other query or body. A request to an operation that accepts it
(`x-olyzon-body: "unsigned"`: a large file) may leave its body out, saying so
with `X-Olyzon-Body: unsigned` and a proof without `hbd` (`UNSIGNED`): the
service then verifies the caller before reading the body. A service calling
another one for its caller forwards the caller's session and proof, and its
own proof covers them (`obo`).
"""

from __future__ import annotations

import base64
import enum
import hashlib
import json
import os
import time
import uuid
from typing import Any
from urllib.parse import urlsplit

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature


class Unsigned(enum.Enum):
    """A body the proof leaves out: `UNSIGNED`."""

    UNSIGNED = "unsigned"


#: The proof does not cover the body (no `hbd`), and the request must carry
#: `X-Olyzon-Body: unsigned` (`BODY_HEADER`).
UNSIGNED = Unsigned.UNSIGNED


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def sha256(data: bytes | str) -> str:
    """base64url(SHA-256(data)), a string hashed as UTF-8."""
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return b64url(hashlib.sha256(raw).digest())


def htu(url: str) -> str:
    """Scheme, host and path: no query, no fragment (`@olyzon-tv/dpop`'s htu)."""
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}{parts.path or '/'}"


def forwarded_hash(session: str, proof: str) -> str:
    """What a forwarding service's proof says of the credentials it forwards (`obo`)."""
    return sha256(f"{session}.{proof}")


def jwk_thumbprint(jwk: dict[str, str]) -> str:
    """RFC 7638's thumbprint of an EC public key: its required members, sorted, compact."""
    canonical = json.dumps({k: jwk[k] for k in ("crv", "kty", "x", "y")}, separators=(",", ":"))
    return sha256(canonical)


def _coordinate(value: int) -> bytes:
    return value.to_bytes(32, "big")


#: P-256's order, n.
_ORDER = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551


class DpopKey:
    """An ES256 key pair held in memory, one per client: its private key never
    leaves the process, but for one made to be handed (`seed`, `handed_sessions.py`).

    Its private scalar comes from 40 bytes the kernel draws (`os.urandom`), as FIPS 186-5
    (A.2.1) derives it: d = (c mod (n - 1)) + 1, the 64 bits more than n's leaving no bias
    that matters. Not from `ec.generate_private_key`: on AgentCore Runtime V2, every session
    starts from one memory snapshot of the agent, and the OpenSSL that `cryptography`
    bundles repeats what it draws in each one."""

    def __init__(self, seed: bytes | None = None) -> None:
        c = int.from_bytes(os.urandom(40) if seed is None else seed, "big")
        self._private = ec.derive_private_key(c % (_ORDER - 1) + 1, ec.SECP256R1())
        numbers = self._private.public_key().public_numbers()
        #: The public key, as every proof's header carries it.
        self.public_jwk = {
            "kty": "EC",
            "crv": "P-256",
            "x": b64url(_coordinate(numbers.x)),
            "y": b64url(_coordinate(numbers.y)),
        }
        #: RFC 7638 thumbprint of `public_jwk`: a session's `cnf.jkt`.
        self.jkt = jwk_thumbprint(self.public_jwk)

    def _sign(self, header: dict[str, Any], claims: dict[str, Any]) -> str:
        signing_input = ".".join(
            b64url(json.dumps(part, separators=(",", ":")).encode("utf-8"))
            for part in (header, claims)
        )
        der = self._private.sign(signing_input.encode("ascii"), ec.ECDSA(hashes.SHA256()))
        r, s = decode_dss_signature(der)
        return f"{signing_input}.{b64url(_coordinate(r) + _coordinate(s))}"

    def proof(
        self,
        method: str,
        url: str,
        body: bytes | Unsigned = b"",
        *,
        access_token: str | None = None,
        nonce: str | None = None,
        obo: str | None = None,
    ) -> str:
        """A signed proof for one request: its method, URL (and raw query) and body
        bytes, or not its body (`UNSIGNED`).

        - `access_token`: the session the proof accompanies (`ath`); none at the token endpoint.
        - `nonce`: the server's nonce (`DPoP-Nonce`), where one is required.
        - `obo`: the `forwarded_hash` of the forwarded credentials the request carries.
        """
        claims: dict[str, Any] = {
            # uuid4 reads os.urandom: the kernel's bytes, which no snapshot repeats.
            "jti": str(uuid.uuid4()),
            "htm": method.upper(),
            "htu": htu(url),
            "iat": int(time.time()),
            "htq": sha256(urlsplit(url).query),
        }
        if not isinstance(body, Unsigned):
            claims["hbd"] = sha256(body)
        if access_token is not None:
            claims["ath"] = sha256(access_token)
        if nonce is not None:
            claims["nonce"] = nonce
        if obo is not None:
            claims["obo"] = obo
        header = {"typ": "dpop+jwt", "alg": "ES256", "jwk": self.public_jwk}
        return self._sign(header, claims)
