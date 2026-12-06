import base64
import io
import json
import threading
import time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import keyring
import pytest
import requests

from agilicus import oauth_flow
from agilicus.keyring import KeyringEncrypter
from agilicus.keyring_storage import Storage
from agilicus.oauth_flow import LoginError, OAuth2Credential


def test_credential_json_roundtrip():
    credential = OAuth2Credential(
        access_token="at",
        refresh_token="rt",
        token_response={"id_token": "idt"},
        expires_at=4102444800.0,
        scopes=["openid", "email"],
        client_id="cid",
        auth_uri="https://issuer/auth",
        token_uri="https://issuer/token",
    )
    assert OAuth2Credential.from_json(credential.to_json()).to_dict() == (
        credential.to_dict()
    )


def test_legacy_oauth2client_json_is_readable():
    expiry = datetime.now(timezone.utc) + timedelta(hours=1)
    legacy = {
        "_module": "oauth2client.client",
        "_class": "OAuth2Credentials",
        "access_token": "at",
        "refresh_token": "rt",
        "token_expiry": expiry.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "token_response": {"id_token": "idt"},
        "scopes": ["openid"],
        "client_id": "cid",
        "client_secret": "",
    }
    credential = OAuth2Credential.from_json(json.dumps(legacy))
    assert credential.access_token == "at"
    assert credential.refresh_token == "rt"
    assert credential.id_token == "idt"
    assert not credential.access_token_expired


def test_expired_credential_without_expiry():
    assert OAuth2Credential(access_token="at").access_token_expired


def test_refresh_updates_credential(monkeypatch):
    def fake_refresh(self, url=None, refresh_token=None, **kwargs):
        return {
            "access_token": "new-at",
            "refresh_token": "new-rt",
            "expires_in": 1800,
            "id_token": "new-idt",
        }

    monkeypatch.setattr(oauth_flow.OAuth2Session, "refresh_token", fake_refresh)
    credential = OAuth2Credential(
        access_token="old-at",
        refresh_token="old-rt",
        token_response={"id_token": "old-idt"},
        expires_at=time.time() - 10,
        client_id="cid",
        token_uri="https://issuer/token",
    )
    assert credential.access_token_expired
    credential.refresh()
    assert credential.access_token == "new-at"
    assert credential.refresh_token == "new-rt"
    assert credential.token_response["id_token"] == "new-idt"
    assert credential.expires_at > time.time() + 1700


def test_refresh_without_refresh_token_is_an_error():
    with pytest.raises(LoginError):
        OAuth2Credential(access_token="at").refresh()


class _TokenHandler(BaseHTTPRequestHandler):
    bodies = []

    def do_GET(self):
        self.send_response(404)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode()
        _TokenHandler.bodies.append(body)
        payload = json.dumps(
            {
                "access_token": "at-123",
                "token_type": "Bearer",
                "refresh_token": "rt-123",
                "expires_in": 3600,
                "id_token": "dummy",
            }
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format, *args):
        pass


@pytest.fixture
def issuer():
    _TokenHandler.bodies = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _TokenHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield "http://127.0.0.1:{}".format(server.server_port)
    finally:
        server.shutdown()
        server.server_close()


def test_callback_redirect_uri_matches_the_registered_form():
    """The identity provider registers these exact URIs, trailing slash included.

    Dex compares the redirect URI exactly, and the builtin CLI clients register
    http://localhost:4200/ and http://localhost:4201/ only. A bare
    http://localhost:4200 is rejected with id-invalid-redirect-uri.
    """
    assert oauth_flow.CALLBACK_PORTS == (4200, 4201)
    assert oauth_flow.DEFAULT_REDIRECT_URI == "http://localhost:4200/"


def test_sign_in_with_loopback_callback(issuer):
    seen = {}

    def opener(url):
        query = parse_qs(urlparse(url).query)
        seen["code_challenge_method"] = query["code_challenge_method"][0]
        seen["redirect_uri"] = query["redirect_uri"][0]
        response = requests.get(
            query["redirect_uri"][0],
            params={"code": "the-code", "state": query["state"][0]},
            timeout=10,
        )
        seen["page"] = response.text
        return True

    out = io.StringIO()
    credential = oauth_flow.sign_in(
        issuer,
        "cid",
        ["openid"],
        local_webserver=True,
        out=out,
        browser_opener=opener,
    )

    assert seen["code_challenge_method"] == "S256"
    assert "Signed in" in seen["page"]
    assert credential.access_token == "at-123"
    assert credential.refresh_token == "rt-123"
    assert credential.id_token == "dummy"
    assert credential.expires_at > time.time() + 3000
    body = _TokenHandler.bodies[0]
    assert "grant_type=authorization_code" in body
    assert "code=the-code" in body
    assert "code_verifier=" in body
    assert seen["redirect_uri"] in {
        "http://localhost:{}/".format(port) for port in oauth_flow.CALLBACK_PORTS
    }
    assert "Opening your browser" in out.getvalue()


def test_sign_in_with_pasted_redirect(issuer):
    out = io.StringIO()
    seen = {}

    def prompt(message):
        url = next(
            line.strip()
            for line in out.getvalue().splitlines()
            if line.strip().startswith("http")
        )
        query = parse_qs(urlparse(url).query)
        seen["redirect_uri"] = query["redirect_uri"][0]
        return "{}?code=the-code&state={}".format(
            query["redirect_uri"][0], query["state"][0]
        )

    credential = oauth_flow.sign_in(
        issuer,
        "cid",
        ["openid"],
        local_webserver=False,
        out=out,
        prompt=prompt,
    )
    assert credential.access_token == "at-123"
    assert seen["redirect_uri"] == oauth_flow.DEFAULT_REDIRECT_URI
    assert "Open this URL in a browser" in out.getvalue()


def test_sign_in_rejects_state_mismatch(issuer):
    out = io.StringIO()

    def prompt(message):
        url = next(
            line.strip()
            for line in out.getvalue().splitlines()
            if line.strip().startswith("http")
        )
        redirect_uri = parse_qs(urlparse(url).query)["redirect_uri"][0]
        return "{}?code=the-code&state=not-the-state".format(redirect_uri)

    with pytest.raises(LoginError):
        oauth_flow.sign_in(
            issuer,
            "cid",
            ["openid"],
            local_webserver=False,
            out=out,
            prompt=prompt,
        )


def test_storage_reads_legacy_encrypted_file(tmp_path, monkeypatch):
    key = b"k" * 32
    encoded = base64.b64encode(key).decode()

    monkeypatch.setattr(keyring, "get_password", lambda *args: encoded)
    monkeypatch.setattr(keyring, "set_password", lambda *args: None)

    expiry = datetime.now(timezone.utc) + timedelta(hours=1)
    legacy = {
        "_module": "oauth2client.client",
        "_class": "OAuth2Credentials",
        "access_token": "at",
        "refresh_token": "rt",
        "token_expiry": expiry.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "token_response": {"id_token": "idt"},
        "scopes": ["openid"],
        "client_id": "cid",
    }
    path = tmp_path / "access"
    path.write_bytes(KeyringEncrypter().encrypt(json.dumps(legacy)))

    credential = Storage(str(path)).get()

    assert isinstance(credential, OAuth2Credential)
    assert credential.access_token == "at"
    assert credential.refresh_token == "rt"


def test_storage_roundtrips_token_store(tmp_path, monkeypatch):
    key = b"k" * 32
    encoded = base64.b64encode(key).decode()

    monkeypatch.setattr(keyring, "get_password", lambda *args: encoded)
    monkeypatch.setattr(keyring, "set_password", lambda *args: None)

    from agilicus.access import TokenStore

    path = tmp_path / "tokens"
    store = Storage(str(path))
    token_store = TokenStore(
        data={
            "_module": "agilicus.access",
            "_class": "TokenStore",
            "org-a": "token-a",
        }
    )
    token_store.set_store(store)
    store.put(token_store)

    loaded = store.get()

    assert isinstance(loaded, TokenStore)
    assert loaded.data["org-a"] == "token-a"
