"""`Client` and `AsyncClient` against a fake STS and service that verify every
proof: the generated STS API (from specs/stg), its sessions, its errors, and
the helpers services call with (`on_behalf_of`, `with_grant`, `in_org`). The
TypeScript SDK's `test/client.test.ts`, plus what is Python's own (async,
threads)."""

from __future__ import annotations

import socket
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import anyio
import httpx2
import pytest

from olyzon import (
    AsyncClient,
    Client,
    ConfigurationError,
    ForwardedCredentials,
    GrantReference,
    ServiceError,
    StsError,
    sts,
)
from olyzon._core.dpop import sha256

from .fake_platform import NONCE, STS, FakePlatform

TOKEN_EXCHANGE = "urn:ietf:params:oauth:grant-type:token-exchange"
MACHINE: dict[str, Any] = {
    "org_id": None,
    "api_key": None,
    "m2m_token": "mt_service",
}


def client(platform: FakePlatform, **options: Any) -> Client:
    settings: dict[str, Any] = {
        "api_key": "ak_test",
        "org_id": "org_agency",
        "environment": "stg",
        "region": "us",
        "from_environment": False,
        **options,
    }
    return Client(transport=platform.transport, **settings)


def async_client(platform: FakePlatform, **options: Any) -> AsyncClient:
    settings: dict[str, Any] = {
        "api_key": "ak_test",
        "org_id": "org_agency",
        "environment": "stg",
        "region": "us",
        "from_environment": False,
        **options,
    }
    return AsyncClient(transport=platform.transport, **settings)


def caller_credentials() -> ForwardedCredentials:
    """A caller's session and proof, as a service receives them."""
    platform = FakePlatform()
    client(platform, org_id="org_caller").sts.get_caller_identity()
    return ForwardedCredentials.from_headers(platform.calls[0].request.headers)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def test_calls_the_sts_of_its_environment_and_region() -> None:
    olyzon = client(FakePlatform())
    assert olyzon.config.origins["sts"] == STS
    assert olyzon.config.environment == "stg"
    assert olyzon.config.credential == "api_key"
    assert "ak_test" not in repr(olyzon.config)


def test_exchanges_once_learning_the_nonce_and_signs_every_call_with_the_session() -> None:
    platform = FakePlatform()
    olyzon = client(platform)
    me = olyzon.sts.get_caller_identity()
    olyzon.sts.get_caller_identity()

    assert len(platform.exchanges) == 1, "the session is reused"
    params = platform.exchanges[0].params
    assert params["grant_type"] == TOKEN_EXCHANGE
    assert params["subject_token"] == "ak_test"
    assert params["subject_token_type"] == "urn:olyzon:token-type:clerk"
    assert params["org_id"] == "org_agency"
    assert len(platform.calls) == 2
    assert isinstance(me, sts.CallerIdentity)
    assert me.org == "org_agency"
    # Each call has a proof of its own.
    assert platform.calls[0].proof.claims["jti"] != platform.calls[1].proof.claims["jti"]


def test_renews_a_session_about_to_expire() -> None:
    platform = FakePlatform(lifetime=30)
    olyzon = client(platform)
    olyzon.sts.get_caller_identity()
    olyzon.sts.get_caller_identity()
    assert len(platform.exchanges) == 2, "30 s left is under the 60 s margin"


def test_an_error_answer_is_a_service_error() -> None:
    olyzon = client(FakePlatform())
    with pytest.raises(ServiceError) as raised:
        olyzon.sts.revoke_grant("grant_1")
    error = raised.value
    assert (error.service, error.status, error.code) == ("sts", 404, "not_found")
    assert str(error) == "no such route"
    assert error.body == {"error": "not_found", "error_description": "no such route"}


def test_a_refused_exchange_is_an_sts_error_and_is_not_cached() -> None:
    platform = FakePlatform()
    olyzon = client(platform)
    platform.refuse_next("invalid_grant", "the API key is revoked")
    with pytest.raises(StsError) as raised:
        olyzon.sts.get_caller_identity()
    assert (raised.value.code, str(raised.value), raised.value.status) == (
        "invalid_grant",
        "the API key is revoked",
        400,
    )
    olyzon.sts.get_caller_identity()
    assert len(platform.exchanges) == 1


def test_exchange_token_is_called_without_a_session_with_a_proof_carrying_the_nonce() -> None:
    platform = FakePlatform()
    olyzon = client(platform)
    answer = olyzon.sts.exchange_token(
        body=sts.TokenExchangeForm(
            grant_type=TOKEN_EXCHANGE,
            subject_token="ak_other",
            subject_token_type="urn:olyzon:token-type:clerk",
            org_id="org_other",
        )
    )
    assert answer.token_type == sts.TokenResponseTokenType.DPOP
    assert platform.calls == [], "no session was used"
    assert platform.exchanges[0].params["org_id"] == "org_other"
    assert platform.exchanges[0].proof.claims["nonce"] == NONCE


def test_on_behalf_of_forwards_the_callers_credentials_covered_by_the_proof() -> None:
    caller = caller_credentials()
    platform = FakePlatform()
    service = client(platform, **MACHINE)
    service.on_behalf_of(caller).sts.get_caller_identity()

    assert platform.exchanges[0].params["org_id"] == "org_caller"
    assert "role" not in platform.exchanges[0].params
    call = platform.calls[0]
    assert call.request.headers["X-Olyzon-User-Session"] == caller.token
    assert call.request.headers["X-Olyzon-User-Proof"] == caller.proof
    assert call.proof.claims["obo"] == sha256(f"{caller.token}.{caller.proof}")


def test_with_grant_exchanges_the_grant_with_the_clients_session_in_its_org() -> None:
    platform = FakePlatform()
    service = client(platform, **MACHINE)
    me = service.with_grant(GrantReference(id="grant_1", org="org_grant")).sts.get_caller_identity()

    actor, grant = platform.exchanges
    assert actor.params["org_id"] == "org_grant"
    assert grant.params["subject_token"] == "grant_1"
    assert grant.params["subject_token_type"] == "urn:olyzon:token-type:grant"
    assert grant.params["audience"] == "sts"
    assert grant.params["actor_token"]
    assert me.sub == "user_subject"


def test_a_client_with_a_grant_calls_its_apis_as_the_grants_subject() -> None:
    platform = FakePlatform()
    job = client(platform, **{**MACHINE, "org_id": "org_grant", "grant_id": "grt_1"})
    assert job.config.grant_id == "grt_1"
    me = job.sts.get_caller_identity()

    actor, grant = platform.exchanges
    assert actor.params["org_id"] == "org_grant"
    assert grant.params["subject_token"] == "grt_1"
    assert grant.params["audience"] == "sts"
    assert me.sub == "user_subject"
    # Its own session is the actor's, in the grant's org: the one exchanged.
    assert job.session().token == grant.params["actor_token"]


@pytest.mark.anyio
async def test_an_async_client_with_a_grant_calls_its_apis_as_the_grants_subject() -> None:
    platform = FakePlatform()
    async with async_client(
        platform, **{**MACHINE, "org_id": "org_grant", "grant_id": "grt_1"}
    ) as job:
        me = await job.sts.get_caller_identity()
    assert platform.exchanges[1].params["subject_token"] == "grt_1"
    assert me.sub == "user_subject"


def test_a_machine_without_an_org_calls_only_for_others_and_in_org_gives_it_one() -> None:
    platform = FakePlatform()
    machine = client(platform, **MACHINE)
    with pytest.raises(ConfigurationError, match=r"needs an org \(OLYZON_ORG_ID\)"):
        machine.sts.get_caller_identity()
    machine.in_org("org_relay").sts.get_caller_identity()
    assert platform.exchanges[0].params["org_id"] == "org_relay"


def test_threads_share_one_exchange() -> None:
    platform = FakePlatform()
    olyzon = client(platform)
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda _: olyzon.sts.get_caller_identity(), range(16)))
    assert len(platform.exchanges) == 1
    assert len(platform.calls) == 16


def test_session_gives_the_claims_name_and_email_included() -> None:
    platform = FakePlatform()
    session = client(platform).session()
    assert session.claims["org"] == "org_agency"
    assert "token" not in repr(session)


def test_forwarded_credentials_come_from_the_request_headers() -> None:
    credentials = ForwardedCredentials.from_headers({"authorization": "DPoP tok", "DPoP": "prf"})
    assert (credentials.token, credentials.proof) == ("tok", "prf")
    with pytest.raises(ValueError, match="no DPoP session and proof"):
        ForwardedCredentials.from_headers({"Authorization": "Bearer tok"})


@pytest.mark.anyio
async def test_async_exchanges_once_for_concurrent_calls() -> None:
    platform = FakePlatform()
    async with async_client(platform) as olyzon:
        results: list[sts.CallerIdentity] = []

        async def call() -> None:
            results.append(await olyzon.sts.get_caller_identity())

        async with anyio.create_task_group() as group:
            for _ in range(8):
                group.start_soon(call)
    assert len(platform.exchanges) == 1
    assert [me.org for me in results] == ["org_agency"] * 8


@pytest.mark.anyio
async def test_async_errors_grants_and_a_coroutine_credential() -> None:
    platform = FakePlatform()

    async def token() -> str:
        return "ak_async"

    async with async_client(platform, api_key=None, get_clerk_token=token, org_id=None) as olyzon:
        with pytest.raises(ServiceError):
            await olyzon.sts.revoke_grant("grant_1")
        assert platform.exchanges[0].params["subject_token"] == "ak_async"
        me = await olyzon.with_grant(
            GrantReference(id="grant_1", org="org_grant")
        ).sts.get_caller_identity()
        assert me.sub == "user_subject"
        assert (await olyzon.session()).claims["scopes"] == ["profile:read", "profile:write"]


def test_a_coroutine_credential_needs_async_client() -> None:
    async def token() -> str:
        return "ak_async"

    olyzon = client(FakePlatform(), api_key=None, get_clerk_token=token, org_id=None)
    with pytest.raises(TypeError, match="use AsyncClient"):
        olyzon.sts.get_caller_identity()


class Rotating:
    """An M2M token source: `mt_old` until asked to refresh, then `refreshed`
    (`mt_new`: a rotated token). `reads` records each call's `refresh`."""

    def __init__(self, refreshed: str = "mt_new") -> None:
        self.reads: list[bool] = []
        self.current = "mt_old"
        self.refreshed = refreshed

    def __call__(self, *, refresh: bool) -> str:
        self.reads.append(refresh)
        if refresh:
            self.current = self.refreshed
        return self.current


def machine(platform: FakePlatform, source: Any) -> Client:
    return client(platform, api_key=None, m2m_token=source)


def test_an_m2m_token_function_is_refreshed_once_when_the_sts_refuses_it() -> None:
    platform = FakePlatform()
    source = Rotating()
    olyzon = machine(platform, source)
    platform.refuse_next("invalid_grant", "the M2M token is invalid")
    olyzon.sts.get_caller_identity()
    olyzon.sts.get_caller_identity()
    assert source.reads == [False, True], "one refresh, then cached"
    assert len(platform.exchanges) == 1
    assert platform.exchanges[0].params["subject_token"] == "mt_new"
    assert len(platform.calls) == 2


def test_a_second_refusal_is_raised_one_retry_only() -> None:
    platform = FakePlatform()
    source = Rotating()
    olyzon = machine(platform, source)
    platform.refuse_next("invalid_grant", "the M2M token is invalid")
    platform.refuse_next("invalid_grant", "the M2M token is revoked")
    with pytest.raises(StsError) as raised:
        olyzon.sts.get_caller_identity()
    assert (raised.value.code, raised.value.message) == (
        "invalid_grant",
        "the M2M token is revoked",
    )
    assert source.reads == [False, True]


def test_the_same_token_after_refresh_is_not_exchanged_again() -> None:
    platform = FakePlatform()
    source = Rotating(refreshed="mt_old")
    olyzon = machine(platform, source)
    platform.refuse_next("invalid_grant", "the M2M token is invalid")
    # Had it retried, the second exchange would have succeeded.
    with pytest.raises(StsError, match="the M2M token is invalid"):
        olyzon.sts.get_caller_identity()
    assert source.reads == [False, True]
    assert platform.exchanges == []


def test_no_refresh_for_any_other_refusal() -> None:
    platform = FakePlatform()
    source = Rotating()
    olyzon = machine(platform, source)
    platform.refuse_next("invalid_target", "this STS serves another region", region="eu-west-3")
    with pytest.raises(StsError) as raised:
        olyzon.sts.get_caller_identity()
    assert raised.value.code == "invalid_target"
    # The region whose STS serves the org, as the STS names it.
    assert raised.value.region == "eu-west-3"
    assert source.reads == [False]


def test_an_m2m_token_string_is_never_exchanged_again() -> None:
    platform = FakePlatform()
    olyzon = machine(platform, "mt_week")
    platform.refuse_next("invalid_grant", "the M2M token is invalid")
    # Had it retried, the second exchange would have succeeded.
    with pytest.raises(StsError):
        olyzon.sts.get_caller_identity()
    olyzon.sts.get_caller_identity()
    assert platform.exchanges[0].params["subject_token"] == "mt_week"


def test_an_m2m_token_function_must_give_mt_tokens_at_every_call() -> None:
    tokens = iter(["mt_ok", "sk_secret"])
    olyzon = machine(FakePlatform(), lambda *, refresh: next(tokens))
    olyzon.sts.get_caller_identity()
    olyzon.user.clear()
    with pytest.raises(ConfigurationError, match=r"^m2m_token gave no M2M token \(mt_…\)"):
        olyzon.sts.get_caller_identity()
    with pytest.raises(ConfigurationError, match=r"is not an M2M token \(mt_…\)"):
        machine(FakePlatform(), "sk_secret")


@pytest.mark.anyio
async def test_async_an_m2m_coroutine_function_is_refreshed_once() -> None:
    platform = FakePlatform()
    reads: list[bool] = []

    async def token(*, refresh: bool) -> str:
        reads.append(refresh)
        return "mt_new" if refresh else "mt_old"

    platform.refuse_next("invalid_grant", "the M2M token is invalid")
    async with async_client(platform, api_key=None, m2m_token=token) as olyzon:
        await olyzon.sts.get_caller_identity()
    assert reads == [False, True]
    assert platform.exchanges[0].params["subject_token"] == "mt_new"


@pytest.mark.anyio
async def test_async_client_takes_a_plain_m2m_token_function_too() -> None:
    platform = FakePlatform()
    source = Rotating()
    platform.refuse_next("invalid_grant", "the M2M token is invalid")
    async with async_client(platform, api_key=None, m2m_token=source) as olyzon:
        await olyzon.sts.get_caller_identity()
    assert source.reads == [False, True]


@pytest.mark.anyio
async def test_async_an_m2m_coroutine_function_must_give_mt_tokens() -> None:
    async def token(*, refresh: bool) -> str:
        return "sk_secret"

    async with async_client(FakePlatform(), api_key=None, m2m_token=token) as olyzon:
        with pytest.raises(ConfigurationError, match="gave no M2M token"):
            await olyzon.sts.get_caller_identity()


def test_an_m2m_coroutine_function_needs_async_client() -> None:
    async def token(*, refresh: bool) -> str:
        return "mt_async"

    olyzon = machine(FakePlatform(), token)
    with pytest.raises(TypeError, match="use AsyncClient"):
        olyzon.sts.get_caller_identity()


def test_the_session_carries_its_credentials_scopes_the_exchange_no_role() -> None:
    platform = FakePlatform()
    me = client(platform).sts.get_caller_identity()
    assert "role" not in platform.exchanges[0].params
    assert me.to_dict()["scopes"] == ["profile:read", "profile:write"]


GRANT = GrantReference(id="grt_1", org="org_grant")
HANDED: dict[str, Any] = {"api_key": None, "org_id": None}


def test_a_process_calls_with_the_sessions_handed_exchanging_nothing() -> None:
    platform = FakePlatform()
    service = client(platform, **MACHINE)
    sessions = service.hand_sessions(GRANT, ["sts", "template"])
    # The service's own session, then the grant's, one per service.
    assert [it.params.get("audience") for it in platform.exchanges] == [None, "sts", "template"]
    own = service.in_org("org_grant").sts.get_caller_identity()
    exchanged = len(platform.exchanges)
    job = client(platform, **HANDED, sessions=sessions)
    assert job.sts.get_caller_identity().sub == "user_subject"
    assert len(platform.exchanges) == exchanged
    assert (job.org_id, job.config.grant_id) == ("org_grant", "grt_1")
    # On a key of its own, with nothing of the service's.
    assert platform.calls[-1].proof.jkt != platform.calls[0].proof.jkt
    assert own.sub == "user_lea"
    actor = platform.exchanges[1].params["actor_token"]
    assert "mt_service" not in sessions
    assert actor not in sessions
    assert "eyJ" not in repr(job.user.__dict__["_handed"])


def test_handed_sessions_only_call_their_services_as_the_grants_subject() -> None:
    platform = FakePlatform()
    sessions = client(platform, **MACHINE).hand_sessions(GRANT, ["template"])
    job = client(platform, **HANDED, sessions=sessions)
    with pytest.raises(ConfigurationError, match=r"handed for sts, only for: template$"):
        job.sts.get_caller_identity()
    other = GrantReference(id="grt_2", org="org_grant")
    for refused in (job.session, job.with_grant(other).sts.get_caller_identity):
        with pytest.raises(ConfigurationError, match="only calls as its grant's subject"):
            refused()
    with pytest.raises(ConfigurationError, match="needs the credential of the grant's actor"):
        job.hand_sessions(GRANT, ["sts"])
    assert platform.calls == []


def test_a_process_with_handed_sessions_calls_through_its_environments_proxy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sessions = client(FakePlatform(), **MACHINE).hand_sessions(GRANT, ["template"])
    asked: list[bytes] = []
    with socket.create_server(("127.0.0.1", 0)) as proxy:

        def refuse() -> None:
            for _ in range(2):
                connection, _address = proxy.accept()
                with connection:
                    asked.append(connection.recv(4096).split(b"\r\n")[0])
                    connection.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n")

        monkeypatch.setenv("HTTPS_PROXY", f"http://127.0.0.1:{proxy.getsockname()[1]}")
        monkeypatch.delenv("NO_PROXY", raising=False)
        monkeypatch.delenv("no_proxy", raising=False)
        options: dict[str, Any] = {"sessions": sessions, "environment": "stg", "region": "us"}

        async def call() -> None:
            async with AsyncClient(**options) as job:
                await job.template.list_items()

        with ThreadPoolExecutor() as pool:
            served = pool.submit(refuse)
            with pytest.raises(httpx2.ProxyError):
                Client(**options).template.list_items()
            with pytest.raises(httpx2.ProxyError):
                anyio.run(call)
            served.result(timeout=5)
    assert asked == [b"CONNECT template.us.stg.api.olyzon.ai:443 HTTP/1.1"] * 2


def test_a_handed_session_is_used_to_its_end_then_refused_before_any_call() -> None:
    # Shorter than the 60 s a client renews its own sessions before.
    short = FakePlatform(lifetime=30)
    sessions = client(short, **MACHINE).hand_sessions(GRANT, ["sts"])
    client(short, **HANDED, sessions=sessions).sts.get_caller_identity()
    ended = FakePlatform(lifetime=0)
    sessions = client(ended, **MACHINE).hand_sessions(GRANT, ["sts"])
    with pytest.raises(StsError, match="expired, and can't be renewed"):
        client(ended, **HANDED, sessions=sessions).sts.get_caller_identity()
    assert ended.calls == []


@pytest.mark.parametrize("text", ["s3cret", '{"key":"s3cret"}', "null", '{"sessions":[]}'])
def test_anything_else_is_refused_without_keeping_it(text: str) -> None:
    with pytest.raises(ConfigurationError) as raised:
        client(FakePlatform(), **HANDED, sessions=text)
    assert str(raised.value) == "sessions is not what client.hand_sessions() gave"
    # A parser's error would hold it.
    assert raised.value.__context__ is None


@pytest.mark.anyio
async def test_async_hands_sessions_and_calls_with_them() -> None:
    platform = FakePlatform()
    async with async_client(platform, **MACHINE) as service:
        sessions = await service.hand_sessions(GRANT, ["sts"])
        # The connections are the service's still, open.
        await service.in_org("org_1").sts.get_caller_identity()
    async with async_client(platform, **HANDED, sessions=sessions) as job:
        assert (await job.sts.get_caller_identity()).sub == "user_subject"
