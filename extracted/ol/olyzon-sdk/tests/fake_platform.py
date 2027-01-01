"""A fake STS and service, as an httpx2 transport: they verify every proof as
shady-packages' `@olyzon-tv/dpop` does (signature, typ, alg, htm, htu, htq,
hbd, or none with `X-Olyzon-Body: unsigned` where a route accepts it, ath,
nonce), issue sessions bound to the proof's key, and record what they
received, so tests check the SDK against the protocol rather than against
itself. The TypeScript SDK's `test/fake-platform.ts`, which calls the package
itself; this one cannot (the package is TypeScript), so the repository's
`test/dpop-conformance.test.ts` verifies the Python core's proofs with it.
"""

from __future__ import annotations

import base64
import json
import time
import uuid
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx2
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import (
    decode_dss_signature,
    encode_dss_signature,
)

from olyzon._core.dpop import jwk_thumbprint, sha256

STS = "https://sts.us.stg.api.olyzon.ai"
NONCE = "nonce-1"
#: The routes that accept a body the proof leaves out (`X-Olyzon-Body: unsigned`),
#: as an operation with `x-olyzon-body: "unsigned"`: the fixture Pictures API's
#: (sdk/fixtures/openapi/pictures.json). Any other refuses it.
UNSIGNED_BODY_ROUTES = {("PUT", "/v1/profile/image"), ("PUT", "/v1/albums/alb_1/captions")}


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def decode_jwt(token: str) -> dict[str, Any]:
    claims: dict[str, Any] = json.loads(_b64decode(token.split(".")[1]))
    return claims


@dataclass
class VerifiedProof:
    claims: dict[str, Any]
    jkt: str


def verify_proof(request: httpx2.Request, access_token: str | None = None) -> VerifiedProof:
    """Verifies a proof against the request it came with, as `verifyProof` does."""
    proof = request.headers.get("DPoP")
    assert proof, "a DPoP header"
    header_part, claims_part, signature_part = proof.split(".")
    header = json.loads(_b64decode(header_part))
    assert header["typ"] == "dpop+jwt"
    assert header["alg"] == "ES256"
    jwk = header["jwk"]
    key = ec.EllipticCurvePublicNumbers(
        int.from_bytes(_b64decode(jwk["x"]), "big"),
        int.from_bytes(_b64decode(jwk["y"]), "big"),
        ec.SECP256R1(),
    ).public_key()
    signature = _b64decode(signature_part)
    der = encode_dss_signature(
        int.from_bytes(signature[:32], "big"), int.from_bytes(signature[32:], "big")
    )
    try:
        key.verify(der, f"{header_part}.{claims_part}".encode("ascii"), ec.ECDSA(hashes.SHA256()))
    except InvalidSignature as error:
        raise AssertionError("the proof's signature") from error
    claims: dict[str, Any] = json.loads(_b64decode(claims_part))
    url = urlsplit(str(request.url))
    assert claims["htm"] == request.method
    assert claims["htu"] == f"{url.scheme}://{url.netloc}{url.path}"
    assert claims["htq"] == sha256(url.query)
    coverage = request.headers.get("X-Olyzon-Body", "signed")
    assert coverage in ("signed", "unsigned")
    if coverage == "unsigned":
        # Never at the token endpoint: no session.
        assert access_token is not None, "an unsigned body needs a session"
        assert (request.method, url.path) in UNSIGNED_BODY_ROUTES, "the body must be signed here"
        assert "hbd" not in claims, "hbd must be absent with X-Olyzon-Body: unsigned"
    else:
        assert claims["hbd"] == sha256(request.content)
    assert isinstance(claims["jti"], str)
    assert len(claims["jti"]) >= 16
    assert abs(time.time() - claims["iat"]) < 60
    if access_token is None:
        assert "ath" not in claims
    else:
        assert claims["ath"] == sha256(access_token)
    return VerifiedProof(claims, jwk_thumbprint(jwk))


@dataclass
class Exchange:
    params: dict[str, str]
    proof: VerifiedProof


@dataclass
class Call:
    request: httpx2.Request
    proof: VerifiedProof
    session: dict[str, Any]


def _form(content: bytes) -> dict[str, str]:
    return {key: values[0] for key, values in parse_qs(content.decode("ascii")).items()}


@dataclass
class FakePlatform:
    """`POST /oauth/token` on the STS (a nonce first, then sessions for any
    Clerk credential or grant), `GET /v1/caller-identity` on any service (the
    session's claims), any `PUT` a 204 (the fixture Pictures API's raw bodies),
    and anything else a 404."""

    lifetime: int = 900
    #: Every exchange the STS answered with a session.
    exchanges: list[Exchange] = field(default_factory=list)
    #: Every request a service received, with its verified proof.
    calls: list[Call] = field(default_factory=list)
    _refusals: list[dict[str, str]] = field(default_factory=list)
    _key: ec.EllipticCurvePrivateKey = field(
        default_factory=lambda: ec.generate_private_key(ec.SECP256R1())
    )

    def refuse_next(self, error: str, description: str, **extra: str) -> None:
        """Makes the STS refuse the next exchange with this error (and `extra`
        members: `region`); each call refuses one more exchange."""
        self._refusals.append({"error": error, "error_description": description, **extra})

    @property
    def transport(self) -> httpx2.MockTransport:
        """For `Client(transport=…)` and `AsyncClient(transport=…)` alike."""
        return httpx2.MockTransport(self.handle)

    def _sign(self, claims: dict[str, Any]) -> str:
        header = _b64encode(json.dumps({"alg": "ES256", "typ": "at+jwt"}).encode())
        payload = _b64encode(json.dumps(claims).encode())
        der = self._key.sign(f"{header}.{payload}".encode("ascii"), ec.ECDSA(hashes.SHA256()))
        r, s = decode_dss_signature(der)
        return f"{header}.{payload}.{_b64encode(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}"

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        url = urlsplit(str(request.url))
        if f"{url.scheme}://{url.netloc}" == STS and url.path == "/oauth/token":
            return self._token(request)
        return self._service(request)

    def _token(self, request: httpx2.Request) -> httpx2.Response:
        proof = verify_proof(request)
        headers = {"DPoP-Nonce": NONCE}
        if proof.claims.get("nonce") != NONCE:
            return httpx2.Response(
                400,
                json={"error": "use_dpop_nonce", "error_description": "nonce required"},
                headers=headers,
            )
        if self._refusals:
            return httpx2.Response(400, json=self._refusals.pop(0), headers=headers)
        params = _form(request.content)
        # A session carries its credential's scopes: the STS takes no role.
        if "role" in params:
            return httpx2.Response(
                400,
                json={
                    "error": "invalid_request",
                    "error_description": "role is not a token parameter",
                },
                headers=headers,
            )
        self.exchanges.append(Exchange(params, proof))
        grant = params.get("subject_token_type") == "urn:olyzon:token-type:grant"
        now = int(time.time())
        claims: dict[str, Any] = {
            "iss": STS,
            "sub": "user_subject" if grant else "user_lea",
            "kind": "user",
            "org": "org_grant" if grant else params.get("org_id", "org_key"),
            "org_name": "Test org",
            # A machine has none: it acts only for its caller.
            **(
                {}
                if params.get("subject_token", "").startswith("mt_")
                else {"scopes": ["profile:read", "profile:write"]}
            ),
            "azp": "test",
            "cred": "grant" if grant else "api_key",
            "sid": str(uuid.uuid4()),
            "cnf": {"jkt": proof.jkt},
            "iat": now,
            "exp": now + self.lifetime,
        }
        if grant:
            claims["aud"] = f"https://{params['audience']}.us.stg.api.olyzon.ai"
        return httpx2.Response(
            200,
            json={
                "access_token": self._sign(claims),
                "token_type": "DPoP",
                "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
                "expires_in": self.lifetime,
            },
            headers={**headers, "Cache-Control": "no-store"},
        )

    def _service(self, request: httpx2.Request) -> httpx2.Response:
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        assert scheme == "DPoP"
        assert token
        proof = verify_proof(request, token)
        session = decode_jwt(token)
        assert session["cnf"]["jkt"] == proof.jkt, "the session's key signed the proof"
        self.calls.append(Call(request, proof, session))
        if urlsplit(str(request.url)).path == "/v1/caller-identity":
            identity = {
                key: session[key]
                for key in ("sub", "kind", "org", "org_name", "scopes", "azp", "cred", "sid", "exp")
                if key in session
            }
            return httpx2.Response(200, json=identity)
        if request.method == "PUT":
            return httpx2.Response(204)
        return httpx2.Response(
            404, json={"error": "not_found", "error_description": "no such route"}
        )
