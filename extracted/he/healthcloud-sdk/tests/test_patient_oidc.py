"""Hosted sign-in behavior with signed tokens and the SDK's real callback listener."""

import base64
import hashlib
import json
import threading
import time
from urllib.parse import parse_qs, urlsplit

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from healthcloud.clients.patient_oidc import PatientOIDC, PatientSignInError

ISSUER = "https://issuer.example.invalid/realms/healthcloud-dev"
PRIVATE = "SYNTHETIC_PRIVATE_OIDC_VALUE"


@pytest.fixture(scope="module")
def signer():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


class Peer:
    def __init__(self, signer):
        self.signer = signer
        self.calls = []
        self.query = None
        self.id_changes, self.access_changes, self.metadata_changes = {}, {}, {}
        self.token_error = False
        self.callback_mutation = None
        self.rejected_callback = None
        self.public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(signer.public_key()))
        self.public.update(kid="fixture", alg="RS256", use="sig")

    def http(self, request):
        self.calls.append(request)
        if request.url.path.endswith("/.well-known/openid-configuration"):
            return httpx.Response(
                200,
                json={
                    "issuer": ISSUER,
                    "authorization_endpoint": ISSUER + "/protocol/openid-connect/auth",
                    "token_endpoint": ISSUER + "/protocol/openid-connect/token",
                    "jwks_uri": ISSUER + "/protocol/openid-connect/certs",
                    "code_challenge_methods_supported": ["S256"],
                    "response_types_supported": ["code"],
                    "id_token_signing_alg_values_supported": ["RS256"],
                    "authorization_response_iss_parameter_supported": True,
                    **self.metadata_changes,
                },
            )
        if request.url.path.endswith("/certs"):
            return httpx.Response(200, json={"keys": [self.public]})
        assert request.method == "POST" and request.url.path.endswith("/token")
        values = parse_qs(request.content.decode())
        assert set(values) == {"grant_type", "client_id", "redirect_uri", "code", "code_verifier"}
        assert values["grant_type"] == ["authorization_code"] and values["client_id"] == ["patient-native"]
        assert values["code"] == ["synthetic-code"]
        assert values["redirect_uri"] == self.query["redirect_uri"]
        verifier = values["code_verifier"][0]
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        assert self.query["code_challenge"] == [challenge]
        if self.token_error:
            raise httpx.ReadTimeout(PRIVATE)
        now = int(time.time())
        common = {"iss": ISSUER, "iat": now, "exp": now + 300, "sub": "synthetic-subject"}
        access = jwt.encode(
            {
                **common,
                "aud": "patient",
                "azp": "patient-native",
                "typ": "Bearer",
                "organization": ["healthcheck"],
                **self.access_changes,
            },
            self.signer,
            algorithm="RS256",
            headers={"kid": "fixture"},
        )
        identity = jwt.encode(
            {
                **common,
                "aud": "patient-native",
                "azp": "patient-native",
                "nonce": self.query["nonce"][0],
                "at_hash": base64.urlsafe_b64encode(hashlib.sha256(access.encode()).digest()[:16]).decode().rstrip("="),
                **self.id_changes,
            },
            self.signer,
            algorithm="RS256",
            headers={"kid": "fixture"},
        )
        return httpx.Response(
            200,
            json={
                "access_token": access,
                "id_token": identity,
                "token_type": "Bearer",
                "expires_in": 300,
                "refresh_token": PRIVATE,
            },
        )

    def browser(self, url):
        parsed = urlsplit(url)
        assert parsed.scheme == "https" and parsed.hostname == "issuer.example.invalid"
        self.query = parse_qs(parsed.query)
        assert self.query["scope"] == ["openid profile email organization:healthcheck"]
        assert self.query["code_challenge_method"] == ["S256"]
        assert "code_verifier" not in self.query and "client_secret" not in self.query
        assert "offline_access" not in self.query["scope"][0]
        values = {"state": self.query["state"][0], "code": "synthetic-code", "iss": ISSUER}
        with httpx.Client(timeout=2, follow_redirects=False, trust_env=False) as browser:
            if self.callback_mutation is not None:
                bad = self.callback_mutation(values.copy())
                response = browser.get(self.query["redirect_uri"][0], params=bad)
                self.rejected_callback = response.status_code
                assert response.status_code == 400
                assert "synthetic-code" not in response.text
            response = browser.get(self.query["redirect_uri"][0], params=values)
            assert response.status_code == 200
            assert response.headers["cache-control"] == "no-store"
            assert "synthetic-code" not in response.text and values["state"] not in response.text
        return True


def run(peer, **kwargs):
    with httpx.Client(transport=httpx.MockTransport(peer.http)) as client:
        return PatientOIDC(ISSUER, "patient-native", "healthcheck", timeout=2).sign_in(
            open_browser=peer.browser,
            http_client=client,
            **kwargs,
        )


def test_code_s256_verified_token_and_private_result(signer, capsys):
    peer = Peer(signer)
    result = run(peer)
    assert (
        jwt.decode(result.get_secret_value(), signer.public_key(), algorithms=["RS256"], audience="patient")["sub"]
        == "synthetic-subject"
    )
    assert "synthetic-subject" not in repr(result) and PRIVATE not in repr(result)
    assert [r.method for r in peer.calls] == ["GET", "POST", "GET"]
    assert capsys.readouterr() == ("", "")


@pytest.mark.parametrize(
    "change",
    [
        {"nonce": PRIVATE},
        {"iss": "https://foreign.invalid/realms/healthcloud-dev"},
        {"aud": "other-client"},
        {"azp": "other-client"},
        {"sub": "other-subject"},
        {"exp": 1},
        {"at_hash": PRIVATE},
    ],
)
def test_reject_invalid_identity_authority(signer, change):
    peer = Peer(signer)
    peer.id_changes = change
    with pytest.raises(PatientSignInError) as error:
        run(peer)
    assert PRIVATE not in str(error.value)


@pytest.mark.parametrize(
    "change",
    [
        {"iss": "https://foreign.invalid/realms/healthcloud-dev"},
        {"aud": "provider"},
        {"azp": "other-client"},
        {"sub": "other-subject"},
        {"exp": 1},
        {"organization": []},
        {"organization": ["other"]},
        {"organization": ["healthcheck", "other"]},
        {"organization": {"healthcheck": {}}},
    ],
)
def test_reject_invalid_patient_authority(signer, change):
    peer = Peer(signer)
    peer.access_changes = change
    with pytest.raises(PatientSignInError):
        run(peer)


@pytest.mark.parametrize(
    "mutation",
    [
        lambda v: {**v, "state": "foreign-state"},
        lambda v: {**v, "state": [v["state"], v["state"]]},
        lambda v: {**v, "iss": "https://foreign.invalid/realms/healthcloud-dev"},
        lambda v: {k: x for k, x in v.items() if k != "iss"},
        lambda v: {**v, "access_token": PRIVATE},
    ],
)
def test_foreign_callback_cannot_consume_valid_flow(signer, mutation):
    peer = Peer(signer)
    peer.callback_mutation = mutation
    result = run(peer)
    assert result.get_secret_value() and peer.rejected_callback == 400
    assert sum(r.method == "POST" for r in peer.calls) == 1


@pytest.mark.parametrize(
    "change",
    [
        {"issuer": "https://foreign.invalid/realms/healthcloud-dev"},
        {"token_endpoint": "https://foreign.invalid/token"},
        {"authorization_endpoint": "https://foreign.invalid/auth"},
        {"jwks_uri": "https://foreign.invalid/keys"},
        {"code_challenge_methods_supported": ["plain"]},
    ],
)
def test_untrusted_discovery_refused_before_browser_or_exchange(signer, change):
    peer = Peer(signer)
    peer.metadata_changes = change
    with pytest.raises(PatientSignInError):
        run(peer)
    assert peer.query is None and len(peer.calls) == 1


def test_uncertain_exchange_is_not_replayed(signer):
    peer = Peer(signer)
    peer.token_error = True
    with pytest.raises(PatientSignInError) as error:
        run(peer)
    assert sum(r.method == "POST" for r in peer.calls) == 1
    assert PRIVATE not in str(error.value)


@pytest.mark.parametrize("mutation", ["unknown-kid", "duplicate-key", "oversized-modulus", "foreign-signature"])
def test_untrusted_signing_material_refuses_authority(signer, mutation):
    peer = Peer(signer)
    if mutation == "unknown-kid":
        peer.public["kid"] = "other"
    elif mutation == "oversized-modulus":
        peer.public["n"] = "a" * 2000
    elif mutation == "foreign-signature":
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        peer.public["n"] = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))["n"]
    original = peer.http

    def http(request):
        response = original(request)
        if mutation == "duplicate-key" and request.url.path.endswith("/certs"):
            return httpx.Response(200, json={"keys": [peer.public, peer.public]})
        return response

    with httpx.Client(transport=httpx.MockTransport(http)) as client, pytest.raises(PatientSignInError):
        PatientOIDC(ISSUER, "patient-native", "healthcheck", timeout=2).sign_in(
            open_browser=peer.browser,
            http_client=client,
        )


def test_cancel_before_io(signer):
    peer = Peer(signer)
    with pytest.raises(PatientSignInError):
        run(peer, cancelled=lambda: True)
    assert peer.calls == []


def test_browser_launch_cannot_hold_listener_past_deadline(signer):
    peer = Peer(signer)
    release = threading.Event()
    started = time.monotonic()
    try:
        with httpx.Client(transport=httpx.MockTransport(peer.http)) as client, pytest.raises(PatientSignInError):
            PatientOIDC(ISSUER, "patient-native", "healthcheck", timeout=1).sign_in(
                open_browser=lambda _: release.wait(5),
                http_client=client,
            )
        assert time.monotonic() - started < 3
        assert len(peer.calls) == 1
    finally:
        release.set()
