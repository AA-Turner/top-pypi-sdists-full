"""OIDC sign-in helper: PKCE, callback checks, device grant, refresh, sign-out; no password sign-in."""

from __future__ import annotations

import base64
import hashlib
import json
import threading
import urllib.request
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx
import pytest
import respx

from healthcloud.oidc import (
    CLI_CLIENT_ID,
    OidcError,
    OidcSignIn,
    oidc_issuer,
    token_organizations,
)

ISSUER = "https://auth.example.test/realms/test"
OIDC = ISSUER + "/protocol/openid-connect"
METADATA = {
    "issuer": ISSUER,
    "authorization_endpoint": OIDC + "/auth",
    "token_endpoint": OIDC + "/token",
    "end_session_endpoint": OIDC + "/logout",
    "revocation_endpoint": OIDC + "/revoke",
    "device_authorization_endpoint": OIDC + "/auth/device",
}


def jwt(claims: dict) -> str:
    def part(value: dict) -> str:
        return base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")

    return f"{part({'alg': 'none'})}.{part(claims)}.sig"


def tokens(**extra) -> dict:
    return {
        "access_token": jwt({"organization": ["acme"]}),
        "token_type": "Bearer",
        "expires_in": 300,
        "refresh_token": "refresh-1",
        "refresh_expires_in": 1800,
        **extra,
    }


@pytest.fixture
def oidc():
    with respx.mock(assert_all_called=False) as mock:
        mock.get(ISSUER + "/.well-known/openid-configuration").mock(return_value=httpx.Response(200, json=METADATA))
        with OidcSignIn(ISSUER, CLI_CLIENT_ID) as client:
            yield client, mock


def test_dev_issuer_is_known_and_other_environments_need_one():
    assert oidc_issuer("dev") == "https://dev-auth.health.cloud/realms/healthcloud-dev"
    with pytest.raises(OidcError, match="pass the issuer"):
        oidc_issuer("prod")


def test_discovery_must_match_the_issuer():
    with respx.mock:
        respx.get(ISSUER + "/.well-known/openid-configuration").mock(
            return_value=httpx.Response(200, json={**METADATA, "issuer": "https://evil.example/realms/test"})
        )
        with pytest.raises(OidcError, match="does not match"):
            OidcSignIn(ISSUER, CLI_CLIENT_ID).metadata()


def test_authorization_request_uses_s256_pkce_and_the_organization_scope(oidc):
    client, _ = oidc
    request = client.authorization_request("http://127.0.0.1:5555/oauth/callback", organization="acme")
    query = {key: values[0] for key, values in parse_qs(urlsplit(request.url).query).items()}
    expected = base64.urlsafe_b64encode(hashlib.sha256(request.code_verifier.encode()).digest()).decode().rstrip("=")
    assert request.url.startswith(METADATA["authorization_endpoint"] + "?")
    assert query["code_challenge"] == expected and query["code_challenge_method"] == "S256"
    assert query["scope"] == "openid profile email organization:acme"
    assert query["client_id"] == CLI_CLIENT_ID and query["response_type"] == "code"
    assert query["state"] == request.state and query["nonce"] == request.nonce
    assert "code_verifier" not in query and request.code_verifier not in repr(request)


def test_exchange_code_checks_state_issuer_and_nonce(oidc):
    client, mock = oidc
    request = client.authorization_request("http://127.0.0.1:5555/oauth/callback")
    route = mock.post(METADATA["token_endpoint"]).mock(
        return_value=httpx.Response(200, json=tokens(id_token=jwt({"nonce": request.nonce})))
    )
    with pytest.raises(OidcError, match="state"):
        client.exchange_code(request, "http://127.0.0.1:5555/oauth/callback?code=c&state=other")
    with pytest.raises(OidcError, match="state"):
        client.exchange_code(request, "http://127.0.0.1:5555/oauth/callback?code=c&state=%C3%A9")
    with pytest.raises(OidcError, match="issuer"):
        client.exchange_code(request, f"http://x/cb?code=c&state={request.state}&iss=https://evil.example")
    with pytest.raises(OidcError, match="access_denied"):
        client.exchange_code(request, "http://x/cb?error=access_denied&state=" + request.state)
    assert not route.calls
    result = client.exchange_code(request, f"http://x/cb?{urlencode({'code': 'c', 'state': request.state})}")
    form = parse_qs(route.calls.last.request.content.decode())
    assert form["grant_type"] == ["authorization_code"] and form["code_verifier"] == [request.code_verifier]
    assert result.organizations == ["acme"] and result.refresh_token == "refresh-1"
    assert "refresh-1" not in repr(result)

    route.mock(return_value=httpx.Response(200, json=tokens(id_token=jwt({"nonce": "other"}))))
    with pytest.raises(OidcError, match="nonce"):
        client.exchange_code(request, code="c", state=request.state)
    route.mock(return_value=httpx.Response(200, json=tokens(id_token=jwt({"nonce": "\u00e9"}))))
    with pytest.raises(OidcError, match="nonce"):
        client.exchange_code(request, code="c", state=request.state)


def test_browser_sign_in_receives_the_code_on_a_loopback_port(oidc):
    client, mock = oidc
    mock.route(host="127.0.0.1").pass_through()
    seen = {}

    def browser(url):
        query = {key: values[0] for key, values in parse_qs(urlsplit(url).query).items()}
        seen.update(query)

        def callback():
            target = query["redirect_uri"] + "?" + urlencode({"code": "abc", "state": query["state"], "iss": ISSUER})
            with urllib.request.urlopen(target, timeout=5) as response:  # noqa: S310 - loopback test listener
                seen["status"] = response.status

        threading.Thread(target=callback, daemon=True).start()
        return True

    route = mock.post(METADATA["token_endpoint"]).mock(return_value=httpx.Response(200, json=tokens()))
    result = client.sign_in_with_browser(organization="*", open_browser=browser, timeout=10)
    assert result.organizations == ["acme"]
    assert seen["status"] == 200
    assert seen["redirect_uri"].startswith("http://127.0.0.1:") and seen["redirect_uri"].endswith("/oauth/callback")
    assert seen["scope"].endswith("organization:*")
    assert parse_qs(route.calls.last.request.content.decode())["code"] == ["abc"]


def test_device_grant_polls_through_pending_and_slow_down(oidc):
    client, mock = oidc
    mock.post(METADATA["device_authorization_endpoint"]).mock(
        return_value=httpx.Response(
            200,
            json={
                "device_code": "dev-code",
                "user_code": "ABCD-EFGH",
                "verification_uri": ISSUER + "/device",
                "verification_uri_complete": ISSUER + "/device?user_code=ABCD-EFGH",
                "expires_in": 600,
                "interval": 5,
            },
        )
    )
    device = client.start_device_authorization(organization="acme")
    assert device.user_code == "ABCD-EFGH" and "dev-code" not in repr(device)
    mock.post(METADATA["token_endpoint"]).mock(
        side_effect=[
            httpx.Response(400, json={"error": "authorization_pending"}),
            httpx.Response(400, json={"error": "slow_down"}),
            httpx.Response(200, json=tokens()),
        ]
    )
    sleeps = []
    result = client.poll_device_token(device, sleep=sleeps.append, clock=lambda: 0.0)
    assert sleeps == [5, 5, 10] and result.organizations == ["acme"]


def test_device_grant_stops_on_denial(oidc):
    client, mock = oidc
    mock.post(METADATA["device_authorization_endpoint"]).mock(
        return_value=httpx.Response(
            200,
            json={"device_code": "d", "user_code": "U", "verification_uri": ISSUER + "/device", "expires_in": 60},
        )
    )
    mock.post(METADATA["token_endpoint"]).mock(return_value=httpx.Response(400, json={"error": "access_denied"}))
    with pytest.raises(OidcError) as caught:
        client.poll_device_token(client.start_device_authorization(), sleep=lambda _s: None, clock=lambda: 0.0)
    assert caught.value.error == "access_denied"


def test_refresh_sign_out_and_client_credentials(oidc):
    client, mock = oidc
    token = mock.post(METADATA["token_endpoint"]).mock(return_value=httpx.Response(200, json=tokens()))
    client.refresh("refresh-0", scope="openid organization:acme")
    assert parse_qs(token.calls.last.request.content.decode()) == {
        "grant_type": ["refresh_token"],
        "client_id": [CLI_CLIENT_ID],
        "refresh_token": ["refresh-0"],
        "scope": ["openid organization:acme"],
    }
    client.client_credentials("s3cret")
    assert parse_qs(token.calls.last.request.content.decode())["grant_type"] == ["client_credentials"]

    logout = mock.post(METADATA["end_session_endpoint"]).mock(return_value=httpx.Response(204))
    client.sign_out("refresh-1")
    assert parse_qs(logout.calls.last.request.content.decode()) == {
        "client_id": [CLI_CLIENT_ID],
        "refresh_token": ["refresh-1"],
    }
    url = client.end_session_url(post_logout_redirect_uri="https://app.example/")
    assert url.startswith(METADATA["end_session_endpoint"] + "?") and "client_id=healthcloud-cli" in url

    token.mock(return_value=httpx.Response(400, json={"error": "invalid_grant", "error_description": "secret"}))
    with pytest.raises(OidcError) as caught:
        client.refresh("refresh-0")
    assert caught.value.error == "invalid_grant" and "secret" not in str(caught.value)


def test_no_password_grant_is_offered():
    assert not hasattr(OidcSignIn, "password") and not hasattr(OidcSignIn, "login")


def test_token_organizations_accepts_list_and_object_claims():
    assert token_organizations(jwt({"organization": ["a", "b"]})) == ["a", "b"]
    assert token_organizations(jwt({"organization": {"a": {}, "b": {}}})) == ["a", "b"]
    assert token_organizations(jwt({})) == []


def test_the_tenantadmin_copy_is_identical():
    here = Path(__file__).resolve().parents[1] / "healthcloud" / "oidc.py"
    copy = Path(__file__).resolve().parents[2] / "pip-tenantadmin" / "healthcloud_tenantadmin" / "oidc.py"
    if not copy.exists():
        pytest.skip("tenantadmin package not beside this one")
    assert here.read_bytes() == copy.read_bytes()


_REMOVED_SIGN_IN_METHODS = {
    "patient": ("register", "login", "verify_email"),
    "person": ("register", "login", "verify_email", "reset_password", "confirm_password"),
    "provider": (
        "register",
        "login",
        "refresh_token",
        "resend_email_verification",
        "logout",
        "verify_email",
        "reset_password",
        "confirm_password",
    ),
    "fieldagent": (
        "register",
        "login",
        "refresh_token",
        "reset_password",
        "confirm_password",
        "verify_email",
        "verify_sms",
    ),
}


def test_password_sign_in_methods_are_gone():
    """Sign-up and sign-in are hosted OIDC; the SDK has no password or /auth/* methods."""
    from healthcloud import HCSDK

    with HCSDK(environment="dev", tenant_id="acme") as sdk:
        assert not hasattr(sdk, "auth")
        for client_name, methods in _REMOVED_SIGN_IN_METHODS.items():
            client = getattr(sdk, client_name)
            for method in methods:
                assert not hasattr(client, method), f"{client_name}.{method} still exists"


@pytest.mark.parametrize("url", ["https://auth.example:bad/token", "https://[::1/token", 3, None])
def test_malformed_endpoint_urls_are_rejected_not_raised(url):
    from healthcloud.oidc import _https_or_loopback

    assert _https_or_loopback(url) is False


def test_device_poll_stops_when_cancelled_during_the_wait(oidc):
    client, mock = oidc
    mock.post(METADATA["device_authorization_endpoint"]).mock(
        return_value=httpx.Response(
            200,
            json={"device_code": "d", "user_code": "U", "verification_uri": ISSUER + "/device", "expires_in": 60},
        )
    )
    token = mock.post(METADATA["token_endpoint"]).mock(return_value=httpx.Response(200, json=tokens()))
    state = {"cancel": False}
    with pytest.raises(OidcError, match="cancelled"):
        client.poll_device_token(
            client.start_device_authorization(),
            sleep=lambda _s: state.update(cancel=True),
            clock=lambda: 0.0,
            cancelled=lambda: state["cancel"],
        )
    assert not token.calls


def test_loopback_bind_failure_is_a_sign_in_error(oidc, monkeypatch):
    import http.server

    client, _mock = oidc

    def refuse(*_args, **_kwargs):
        raise OSError("no ports")

    monkeypatch.setattr(http.server.HTTPServer, "__init__", refuse)
    with pytest.raises(OidcError, match="loopback port"):
        client.sign_in_with_browser(open_browser=lambda _url: True, timeout=1)
