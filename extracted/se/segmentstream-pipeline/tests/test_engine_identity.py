"""The platform's workload tokens on the deployed service, beside Vercel's cron secret."""

import json
import time
import uuid

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from jwt.algorithms import ECAlgorithm

from segmentstream.engine import identity
from segmentstream.engine.core import Graph
from segmentstream.engine.identity import (
    TOKEN_TYPE,
    KeySet,
    KeySetUnavailable,
    PlatformIdentity,
    PlatformTokenVerifier,
    TokenRefused,
)
from segmentstream.engine.ledger import MemoryLedger
from segmentstream.engine.runtime import Runtime
from segmentstream.engine.service import create_app

APPLICATION_ID = "6f1c1f43-1f7e-4c55-9a1e-0b5c2a3d4e5f"
WORKSPACE_ID = "2b0d7c4e-8a9f-4b1c-9d2e-3f4a5b6c7d8e"
ORGANIZATION_ID = "org_acme"
PLATFORM = "https://cloud.example.test"
ENVIRONMENT = {
    "SEGMENTSTREAM_URL": PLATFORM,
    "SEGMENTSTREAM_APPLICATION_ID": APPLICATION_ID,
    "SEGMENTSTREAM_WORKSPACE_ID": WORKSPACE_ID,
    "SEGMENTSTREAM_ORGANIZATION_ID": ORGANIZATION_ID,
}


class Keys:
    """Signing keys and the key set the platform would publish for them."""

    def __init__(self) -> None:
        self.private: dict[str, ec.EllipticCurvePrivateKey] = {}
        self.published: list[str] = []
        self.fetches = 0
        self.down = False
        self.add("k1")

    def add(self, kid: str, publish: bool = True) -> None:
        self.private[kid] = ec.generate_private_key(ec.SECP256R1())
        if publish:
            self.published.append(kid)

    def fetch(self, url: str) -> bytes:
        assert url == f"{PLATFORM}/api/v1/app-sessions/jwks"
        self.fetches += 1
        if self.down:
            raise OSError("connection refused")
        keys = []
        for kid in self.published:
            jwk = json.loads(ECAlgorithm.to_jwk(self.private[kid].public_key()))
            keys.append({**jwk, "kid": kid, "alg": "ES256", "use": "sig"})
        return json.dumps({"keys": keys}).encode()

    def token(self, kid: str = "k1", typ: str = TOKEN_TYPE, **overrides: object) -> str:
        now = int(time.time())
        claims: dict[str, object] = {
            "iss": PLATFORM,
            "aud": f"pipeline:{APPLICATION_ID}",
            "sub": f"platform:{WORKSPACE_ID}",
            "org": ORGANIZATION_ID,
            "wsp": WORKSPACE_ID,
            "iat": now,
            "exp": now + 120,
            "jti": str(uuid.uuid4()),
            "runId": str(uuid.uuid4()),
        }
        claims.update(overrides)
        claims = {key: value for key, value in claims.items() if value is not None}
        return jwt.encode(
            claims, self.private[kid], algorithm="ES256", headers={"kid": kid, "typ": typ}
        )


def verifier(keys: Keys, clock: list[float] | None = None) -> PlatformTokenVerifier:
    platform = PlatformIdentity.from_environment(ENVIRONMENT)
    assert platform is not None
    ticks = clock if clock is not None else [0.0]
    return PlatformTokenVerifier(
        platform, KeySet(platform.key_set_url, keys.fetch, lambda: ticks[0])
    )


def test_identity_comes_from_the_deployment_environment():
    platform = PlatformIdentity.from_environment(
        {**ENVIRONMENT, "SEGMENTSTREAM_URL": f"{PLATFORM}/"}
    )
    assert platform == PlatformIdentity(PLATFORM, APPLICATION_ID, WORKSPACE_ID, ORGANIZATION_ID)
    assert platform.audience == f"pipeline:{APPLICATION_ID}"
    assert platform.subject == f"platform:{WORKSPACE_ID}"
    for name, value in (
        ("SEGMENTSTREAM_URL", "http://cloud.example.test"),
        ("SEGMENTSTREAM_URL", "https://user:pw@cloud.example.test"),
        ("SEGMENTSTREAM_APPLICATION_ID", "not-a-uuid"),
        ("SEGMENTSTREAM_WORKSPACE_ID", ""),
        ("SEGMENTSTREAM_ORGANIZATION_ID", "org acme"),
    ):
        assert PlatformIdentity.from_environment({**ENVIRONMENT, name: value}) is None, name


def test_admits_the_token_platform_issues_for_this_service():
    keys = Keys()
    claims = verifier(keys).verify(keys.token())
    assert claims["sub"] == f"platform:{WORKSPACE_ID}"


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"aud": f"ontology:{APPLICATION_ID}"}, "the ontology's audience"),
        ({"aud": "pipeline:00000000-0000-4000-8000-000000000000"}, "another application"),
        ({"sub": f"pipeline-workers:{WORKSPACE_ID}"}, "pipeline workers, not the platform"),
        ({"sub": "platform:00000000-0000-4000-8000-000000000000"}, "another workspace"),
        ({"wsp": "00000000-0000-4000-8000-000000000000"}, "another workspace claim"),
        ({"org": "org_other"}, "another organization"),
        ({"iss": "https://elsewhere.example.test"}, "another issuer"),
        # Times are taken when the case runs: taken at collection, a slow suite reaches these cases
        # after the future times have passed and the tokens are valid again.
        (lambda now: {"exp": now - 60}, "expired"),
        (lambda now: {"nbf": now + 60}, "not yet valid"),
        (lambda now: {"iat": now + 60, "exp": now + 120}, "issued in the future"),
        (lambda now: {"exp": now + 3600}, "a lifetime longer than a call needs"),
        ({"jti": None}, "no token id"),
        ({"jti": " "}, "a blank token id"),
    ],
)
def test_refuses_tokens_that_do_not_name_this_service(change, reason: str):
    keys = Keys()
    if callable(change):
        change = change(int(time.time()))
    with pytest.raises(TokenRefused):
        verifier(keys).verify(keys.token(**change))
        pytest.fail(reason)


def test_refuses_other_token_types_and_foreign_signatures():
    keys = Keys()
    check = verifier(keys)
    with pytest.raises(TokenRefused):
        check.verify(keys.token(typ="JWT"))
    keys.add("rogue", publish=False)
    with pytest.raises(TokenRefused):
        check.verify(keys.token(kid="rogue"))
    with pytest.raises(TokenRefused):
        check.verify("not.a.token")
    forged = keys.token().rsplit(".", 1)[0] + "." + keys.token(kid="rogue").rsplit(".", 1)[1]
    with pytest.raises(TokenRefused):
        check.verify(forged)


def test_reads_the_key_set_again_for_a_rotated_key_but_not_on_every_unknown_kid():
    keys = Keys()
    clock = [0.0]
    check = verifier(keys, clock)
    check.verify(keys.token())
    assert keys.fetches == 1
    check.verify(keys.token())
    assert keys.fetches == 1, "the key set is cached"

    keys.add("k2")
    keys.add("unknown", publish=False)
    with pytest.raises(TokenRefused):
        check.verify(keys.token(kid="unknown"))
    clock[0] = 10.0
    with pytest.raises(TokenRefused):
        check.verify(keys.token(kid="k2"))
    assert keys.fetches == 1, "an unknown key id refreshes at most every 30 seconds"
    clock[0] = 31.0
    check.verify(keys.token(kid="k2"))
    assert keys.fetches == 2


def test_an_unreachable_key_set_is_unavailable_not_refused():
    keys = Keys()
    keys.down = True
    with pytest.raises(KeySetUnavailable):
        verifier(keys).verify(keys.token())


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def deployed(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VERCEL_ENV", "production")
    monkeypatch.setenv("CRON_SECRET", "cron-secret-value")
    keys = Keys()
    identity.configure(verifier(keys))
    yield keys
    identity.configure(None)


async def get(path: str, authorization: str | None) -> httpx.Response:
    rt = Runtime(MemoryLedger(), object(), Graph({}))  # type: ignore[arg-type]
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app(rt)), base_url="http://engine"
    ) as client:
        headers = {} if authorization is None else {"authorization": authorization}
        return await client.get(path, headers=headers)


@pytest.mark.anyio
async def test_the_deployed_service_admits_the_cron_secret_and_platform(deployed: Keys):
    assert (await get("/api/pipeline/runs", "Bearer cron-secret-value")).status_code == 200
    assert (await get("/api/pipeline/runs", f"Bearer {deployed.token()}")).status_code == 200
    assert (await get("/api/pipeline/runs", None)).status_code == 401
    assert (await get("/api/pipeline/runs", "Bearer wrong")).status_code == 401
    assert (await get("/api/pipeline/runs", f"Basic {deployed.token()}")).status_code == 401
    ontology = deployed.token(aud=f"ontology:{APPLICATION_ID}")
    assert (await get("/api/pipeline/runs", f"Bearer {ontology}")).status_code == 401
    deployed.down = True
    identity.configure(verifier(deployed))
    assert (await get("/api/pipeline/runs", f"Bearer {deployed.token()}")).status_code == 503


@pytest.mark.anyio
async def test_without_a_platform_identity_only_the_cron_secret_is_admitted(
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setenv("VERCEL_ENV", "production")
    monkeypatch.setenv("CRON_SECRET", "cron-secret-value")
    for name in ENVIRONMENT:
        monkeypatch.delenv(name, raising=False)
    identity.configure(None)
    keys = Keys()
    assert (await get("/api/pipeline/runs", "Bearer cron-secret-value")).status_code == 200
    assert (await get("/api/pipeline/runs", f"Bearer {keys.token()}")).status_code == 401


@pytest.mark.anyio
async def test_without_a_cron_secret_platform_is_still_admitted(
    monkeypatch: pytest.MonkeyPatch, deployed: Keys
):
    monkeypatch.delenv("CRON_SECRET")
    assert (await get("/api/pipeline/runs", "Bearer ")).status_code == 401
    assert (await get("/api/pipeline/runs", f"Bearer {deployed.token()}")).status_code == 200
