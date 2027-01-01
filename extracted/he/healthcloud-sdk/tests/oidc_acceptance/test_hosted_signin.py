"""Real local Keycloak code/S256 and exact loopback contract acceptance."""

import secrets
from threading import Event
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest

from healthcloud.clients.patient_oidc import PatientOIDC


def test_sdk_hosted_code_s256_with_real_provider(owned_oidc):
    base, password = owned_oidc
    issuer = base + "/realms/healthcloud-dev"
    finished = Event()

    def browser(url):
        from playwright.sync_api import sync_playwright

        callback = parse_qs(urlsplit(url).query)["redirect_uri"][0]
        try:
            with (
                sync_playwright() as playwright,
                playwright.chromium.launch(
                    headless=True,
                    args=["--disable-background-networking"],
                    timeout=10000,
                ) as browser,
            ):
                page = browser.new_page()
                page.set_default_timeout(5000)
                page.route(
                    "**/*",
                    lambda route: (
                        route.continue_()
                        if (route.request.url.startswith(base + "/") or route.request.url.startswith(callback + "?"))
                        else route.abort()
                    ),
                )
                page.goto(url, wait_until="domcontentloaded")
                for _ in range(8):
                    parsed = urlsplit(page.url)
                    if f"{parsed.scheme}://{parsed.netloc}{parsed.path}" == callback:
                        assert page.locator("body").inner_text() == "Return to your terminal."
                        return True
                    if not page.url.startswith(issuer + "/"):
                        raise AssertionError("Fixture browser refused an unowned navigation")
                    form = page.locator("form[method=post]")
                    action = form.get_attribute("action")
                    if not action or not action.startswith(issuer + "/login-actions/"):
                        raise AssertionError("Fixture browser refused an unowned login form")
                    if form.locator("input[name=username]").is_visible():
                        form.locator("input[name=username]").fill("patient@example.com")
                    if form.locator("input[name=password]").is_visible():
                        form.locator("input[name=password]").fill(password)
                    form.locator("button[type=submit]").first.click()
                    page.wait_for_load_state("domcontentloaded")
            raise AssertionError("Fixture hosted login exceeded its bounded navigation steps")
        finally:
            finished.set()

    result = PatientOIDC(issuer, "patient-native", "healthcheck", timeout=30).sign_in(open_browser=browser)
    assert finished.wait(5), "Fixture browser did not close after hosted sign-in"
    assert str(result) == "**********"
    with httpx.Client(timeout=10, trust_env=False, follow_redirects=False) as client:
        response = client.get(
            issuer + "/protocol/openid-connect/userinfo",
            headers={
                "Authorization": "Bearer " + result.get_secret_value(),
            },
        )
    assert response.status_code == 200, "Real provider refused the SDK's verified access token"
    assert response.json()["email"] == "patient@example.com"


def authorization(base, callback, *, pkce=True):
    params = {
        "client_id": "patient-native",
        "redirect_uri": callback,
        "response_type": "code",
        "scope": "openid profile email organization:healthcheck",
        "prompt": "none",
        "state": secrets.token_urlsafe(32),
        "nonce": secrets.token_urlsafe(32),
    }
    if pkce:
        params.update(code_challenge="a" * 43, code_challenge_method="S256")
    with httpx.Client(timeout=10, trust_env=False, follow_redirects=False) as client:
        return client.get(base + "/realms/healthcloud-dev/protocol/openid-connect/auth", params=params)


@pytest.mark.parametrize("port", [19111, 19444])
def test_registered_loopback_path_accepts_ephemeral_ports(owned_oidc, port):
    base, _password = owned_oidc
    response = authorization(base, f"http://127.0.0.1:{port}/oauth/callback")
    assert response.status_code == 302, "Registered native loopback callback was refused"
    values = parse_qs(urlsplit(response.headers["location"]).query)
    assert values.get("error") == ["login_required"] and "code" not in values


@pytest.mark.parametrize(
    "callback",
    [
        "https://dev-healthcheck.health.cloud/auth/native/callback",
        "com.healthcheck.dev.auth://oauth",
    ],
)
def test_existing_native_callbacks_remain_admitted(owned_oidc, callback):
    base, _password = owned_oidc
    response = authorization(base, callback)
    assert response.status_code == 302, "Existing native callback was no longer admitted"
    values = parse_qs(urlsplit(response.headers["location"]).query)
    assert values.get("error") == ["login_required"] and "code" not in values


@pytest.mark.parametrize(
    "callback",
    [
        "http://127.0.0.1:19111/other",
        "http://localhost:19111/oauth/callback",
        "http://foreign.invalid:19111/oauth/callback",
    ],
)
def test_loopback_contract_rejects_other_hosts_and_paths(owned_oidc, callback):
    base, _password = owned_oidc
    response = authorization(base, callback)
    assert response.status_code == 400 and "location" not in response.headers


def test_public_client_refuses_missing_pkce(owned_oidc):
    base, _password = owned_oidc
    response = authorization(base, "http://127.0.0.1:19111/oauth/callback", pkce=False)
    assert response.status_code == 302
    values = parse_qs(urlsplit(response.headers["location"]).query)
    assert values.get("error") == ["invalid_request"] and "code" not in values
