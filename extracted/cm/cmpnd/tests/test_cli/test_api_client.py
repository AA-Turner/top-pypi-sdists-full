"""Tests for cmpnd.cli.api_client."""

from __future__ import annotations

import argparse
import json
import os
from unittest import mock

import httpx
import pytest

from cmpnd.cli.api_client import ApiClient, CliError, resolve_config
from cmpnd_ingest import endpoints
from tests.conftest import REAL_DISCOVER


class TestResolveConfig:
    def test_reads_from_args(self):
        args = argparse.Namespace(api_key="arg-key", endpoint="http://arg-endpoint")
        api_key, endpoint = resolve_config(args)
        assert api_key == "arg-key"
        assert endpoint == "http://arg-endpoint"

    def test_falls_back_to_env_vars(self):
        args = argparse.Namespace(api_key=None, endpoint=None)
        with mock.patch.dict(os.environ, {"CMPND_API_KEY": "env-key", "CMPND_ENDPOINT": "http://env-endpoint"}):
            api_key, endpoint = resolve_config(args)
        assert api_key == "env-key"
        assert endpoint == "http://env-endpoint"

    def test_default_endpoint(self):
        args = argparse.Namespace(api_key="k", endpoint=None)
        with mock.patch.dict(os.environ, {}, clear=True):
            api_key, endpoint = resolve_config(args)
        assert endpoint == "https://platform.cmpnd.ai"

    def test_missing_api_key_raises(self, tmp_path):
        args = argparse.Namespace(api_key=None, endpoint=None)
        # CMPND_CONFIG_DIR points at an empty dir so the stored-credentials
        # fallback in resolve_config can't find anything.
        with mock.patch.dict(os.environ, {"CMPND_CONFIG_DIR": str(tmp_path)}, clear=True):
            with pytest.raises(CliError, match="cmpnd login"):
                resolve_config(args)

    def test_args_override_env(self):
        args = argparse.Namespace(api_key="arg-key", endpoint="http://arg")
        with mock.patch.dict(os.environ, {"CMPND_API_KEY": "env-key", "CMPND_ENDPOINT": "http://env"}):
            api_key, endpoint = resolve_config(args)
        assert api_key == "arg-key"
        assert endpoint == "http://arg"


class TestApiClient:
    def setup_method(self):
        self.client = ApiClient(api_key="test-key", endpoint="http://localhost:3000")

    def test_get_success(self):
        mock_response = httpx.Response(200, json={"programs": []})
        with mock.patch("httpx.Client") as mock_cls:
            mock_cls.return_value.__enter__ = mock.Mock(return_value=mock_cls.return_value)
            mock_cls.return_value.__exit__ = mock.Mock(return_value=False)
            mock_cls.return_value.get.return_value = mock_response
            result = self.client.get("/api/v1/programs/v2", params={"page": "1"})
        assert result == {"programs": []}
        mock_cls.return_value.get.assert_called_once_with(
            "http://localhost:3000/api/v1/programs/v2",
            params={"page": "1"},
        )

    def test_get_bytes_preserves_a_non_utf8_body(self):
        raw = b"\xffprogram = dspy.Predict('q -> a')"
        sent, response = self._over_the_wire(httpx.Response(200, content=raw))
        with response:
            result = self.client.get_bytes("/api/v1/deployments/d1/source", params={"path": "program.py"})
        assert result == raw
        assert dict(sent[0].url.params) == {"path": "program.py"}

    def test_post_success(self):
        mock_response = httpx.Response(200, json={"traces": []})
        with mock.patch("httpx.Client") as mock_cls:
            mock_cls.return_value.__enter__ = mock.Mock(return_value=mock_cls.return_value)
            mock_cls.return_value.__exit__ = mock.Mock(return_value=False)
            mock_cls.return_value.post.return_value = mock_response
            result = self.client.post("/api/v1/traces/search", json={"status": "ok"})
        assert result == {"traces": []}
        mock_cls.return_value.post.assert_called_once_with(
            "http://localhost:3000/api/v1/traces/search",
            json={"status": "ok"},
        )

    def test_patch_success(self):
        mock_response = httpx.Response(200, json={"id": "u_1", "is_admin": True})
        with mock.patch("httpx.Client") as mock_cls:
            mock_cls.return_value.__enter__ = mock.Mock(return_value=mock_cls.return_value)
            mock_cls.return_value.__exit__ = mock.Mock(return_value=False)
            mock_cls.return_value.patch.return_value = mock_response
            result = self.client.patch("/api/v1/admin/users/u_1", json={"is_admin": True})
        assert result == {"id": "u_1", "is_admin": True}
        mock_cls.return_value.patch.assert_called_once_with(
            "http://localhost:3000/api/v1/admin/users/u_1",
            json={"is_admin": True},
        )

    def test_put_success(self):
        mock_response = httpx.Response(200, json={"enabled": True})
        with mock.patch("httpx.Client") as mock_cls:
            mock_cls.return_value.__enter__ = mock.Mock(return_value=mock_cls.return_value)
            mock_cls.return_value.__exit__ = mock.Mock(return_value=False)
            mock_cls.return_value.put.return_value = mock_response
            result = self.client.put("/api/v1/admin/feature-flags/beta", json={"enabled": True})
        assert result == {"enabled": True}
        mock_cls.return_value.put.assert_called_once_with(
            "http://localhost:3000/api/v1/admin/feature-flags/beta",
            json={"enabled": True},
        )

    def test_post_204_returns_none(self):
        # Owner approve/reject + admin set-owner answer 204 No Content; an
        # empty body must not trip the JSON decode.
        mock_response = httpx.Response(204, request=httpx.Request("POST", "http://x"))
        with mock.patch("httpx.Client") as mock_cls:
            mock_cls.return_value.__enter__ = mock.Mock(return_value=mock_cls.return_value)
            mock_cls.return_value.__exit__ = mock.Mock(return_value=False)
            mock_cls.return_value.post.return_value = mock_response
            result = self.client.post("/api/v1/org/members/u_1/approve")
        assert result is None

    def test_delete_204_returns_none(self):
        # Invite revoke answers 204 No Content via DELETE.
        sent, response = self._over_the_wire(httpx.Response(204))
        with response:
            result = self.client.delete("/api/v1/org/members/invites/inv-9")
        assert result is None
        assert sent[0].url.path == "/api/v1/org/members/invites/inv-9"
        assert sent[0].content == b""

    def test_trace_delete_503_surfaces_refusal_without_success(self):
        from cmpnd.cli.commands.traces import handle_delete

        trace_id = "00000000-0000-4000-8000-000000000001"
        sent, response = self._over_the_wire(
            httpx.Response(503, json={"error": "trace deletion is temporarily unavailable"})
        )
        with response, pytest.raises(CliError, match="temporarily unavailable"):
            handle_delete(self.client, argparse.Namespace(id=trace_id))
        assert len(sent) == 1
        assert sent[0].method == "DELETE"
        assert sent[0].url.path == f"/api/v1/traces/{trace_id}"

    def test_delete_sends_its_body_over_the_wire(self):
        """A DELETE that identifies its target by a composite key must carry one.

        Driven through a real `httpx.Client` rather than a mock, because that is the
        whole content of the assertion: a mock accepts `delete(url, json=…)` happily
        and httpx's `delete` has no such parameter, so a test that mocks the client
        stays green while every revocation reaches serve with an empty body and the
        credential stays live.
        """
        body = {"kind": "mcp", "target": "https://mcp.exa.ai/mcp|exa-prod"}
        sent, response = self._over_the_wire(httpx.Response(200, json={"revoked": 1}))
        with response:
            result = self.client.delete("/api/v1/org/credentials", json=body)
        assert result == {"revoked": 1}
        assert json.loads(sent[0].content) == body

    def _over_the_wire(self, answer: httpx.Response):
        """A real client over a captured transport: `sent` collects the requests made."""
        sent: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return answer

        real = httpx.Client
        return sent, mock.patch(
            "httpx.Client",
            lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle)),
        )

    def test_each_call_goes_to_the_address_that_answers_its_route(self, monkeypatch):
        """On the hosted platform, deploy's program resolve and trace labels go to ingest, the rest to the API."""
        client = ApiClient(api_key="test-key", endpoint="https://platform.cmpnd.ai")
        sent, response = self._over_the_wire(httpx.Response(200, json={}))
        with response:
            client.put("/api/v1/programs/by-name/my-program", json={})
            client.patch("/api/v1/traces/t1/labels", json={})
            client.get("/api/v1/programs/by-name/my-program")
            client.get("/api/v1/datasets/check/abc")
            client.post("/api/v1/traces/search", json={})
        assert [str(r.url) for r in sent] == [
            "https://ingest.cmpnd.ai/api/v1/programs/by-name/my-program",
            "https://ingest.cmpnd.ai/api/v1/traces/t1/labels",
            "https://api.cmpnd.ai/api/v1/programs/by-name/my-program",
            "https://api.cmpnd.ai/api/v1/datasets/check/abc",
            "https://api.cmpnd.ai/api/v1/traces/search",
        ]
        assert client._endpoint == "https://platform.cmpnd.ai"

    _OLD = endpoints.Addresses(app="http://cmpnd.test", api="http://api.test", ingest="http://ingest.test")
    _NEW = endpoints.Addresses(app="http://cmpnd.test", api="http://api2.test", ingest="http://ingest2.test")

    def _platform(self, monkeypatch, *answers):
        """The platform at http://cmpnd.test, stating ``answers`` in turn when asked for its addresses."""
        asked = []

        def discover(app, api_key):
            asked.append(app)
            answer = answers[min(len(asked), len(answers)) - 1]
            if isinstance(answer, Exception):
                raise answer
            return answer

        monkeypatch.setattr(endpoints, "_discover", discover)
        return asked

    def _serving(self, handle):
        real = httpx.Client
        return mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle)))

    def test_a_self_hosted_platform_routes_by_the_addresses_it_states(self, monkeypatch):
        asked = self._platform(monkeypatch, self._OLD)
        sent = []

        def handle(request):
            sent.append(str(request.url))
            return httpx.Response(200, json={})

        client = ApiClient(api_key="test-key", endpoint="http://cmpnd.test")
        with self._serving(handle):
            client.put("/api/v1/programs/by-name/p", json={})
            client.get("/api/v1/programs")
        assert sent == ["http://ingest.test/api/v1/programs/by-name/p", "http://api.test/api/v1/programs"]
        assert asked == ["http://cmpnd.test"]

    def test_a_kept_address_that_does_not_connect_is_asked_again(self, monkeypatch):
        asked = self._platform(monkeypatch, self._OLD, self._NEW)
        sent = []

        def handle(request):
            sent.append(str(request.url))
            if request.url.host == "api.test":
                raise httpx.ConnectError("refused", request=request)
            return httpx.Response(200, json={"ok": True})

        with self._serving(handle):
            assert ApiClient(api_key="test-key", endpoint="http://cmpnd.test").get("/api/v1/programs") == {"ok": True}
        assert sent == ["http://api.test/api/v1/programs", "http://api2.test/api/v1/programs"]
        assert len(asked) == 2

    @pytest.mark.parametrize(
        "missing_route",
        [
            pytest.param(httpx.Response(404, text="404 page not found\n"), id="a load balancer's 404"),
            pytest.param(
                httpx.Response(404, json={"error": "no route", "error_code": "route_not_found"}), id="serve's 404"
            ),
        ],
    )
    def test_a_missing_route_asks_again_and_a_missing_record_does_not(self, monkeypatch, missing_route):
        asked = self._platform(monkeypatch, self._OLD, self._NEW)

        def handle(request):
            if request.url.host == "api.test":
                return missing_route
            return httpx.Response(404, json={"error": "deployment not found", "error_code": "deployment_not_found"})

        with self._serving(handle):
            with pytest.raises(CliError, match="deployment not found"):
                ApiClient(api_key="test-key", endpoint="http://cmpnd.test").get("/api/v1/deployments/d_1")
        # Asked once for the addresses and once again after the missing route, not after the missing record.
        assert len(asked) == 2

    def test_a_platform_that_does_not_connect_after_asking_again_names_the_address(self, monkeypatch):
        self._platform(monkeypatch, self._OLD)

        def refuse(request):
            raise httpx.ConnectError("refused", request=request)

        with self._serving(refuse):
            with pytest.raises(CliError, match=r"Could not connect to http://api\.test\. Check CMPND_ENDPOINT"):
                ApiClient(api_key="test-key", endpoint="http://cmpnd.test").get("/api/v1/programs")

    def test_a_server_older_than_the_route_gets_every_call_on_its_address(self, monkeypatch):
        """Over the real lookup: the old server 404s the addresses route, and the call goes to it."""
        monkeypatch.setattr(endpoints, "_discover", REAL_DISCOVER)
        seen: list[str] = []

        def old_server(request: httpx.Request) -> httpx.Response:
            seen.append(str(request.url))
            if request.url.path == endpoints.ADDRESSES_PATH:
                return httpx.Response(404, text="404 page not found\n")
            return httpx.Response(200, json={"programs": []})

        with self._serving(old_server):
            ApiClient(api_key="test-key", endpoint="http://cmpnd.test").get("/api/v1/programs")
        assert seen == ["http://cmpnd.test/api/v1/platform/addresses", "http://cmpnd.test/api/v1/programs"]

    def test_get_sets_auth_header(self):
        mock_response = httpx.Response(200, json={})
        with mock.patch("httpx.Client") as mock_cls:
            mock_cls.return_value.__enter__ = mock.Mock(return_value=mock_cls.return_value)
            mock_cls.return_value.__exit__ = mock.Mock(return_value=False)
            mock_cls.return_value.get.return_value = mock_response
            self.client.get("/test")
        call_kwargs = mock_cls.call_args[1]
        assert call_kwargs["headers"]["X-API-Key"] == "test-key"

    def test_401_raises_cli_error(self):
        mock_response = httpx.Response(401, json={"error": "unauthorized"}, request=httpx.Request("GET", "http://x"))
        with mock.patch("httpx.Client") as mock_cls:
            mock_cls.return_value.__enter__ = mock.Mock(return_value=mock_cls.return_value)
            mock_cls.return_value.__exit__ = mock.Mock(return_value=False)
            mock_cls.return_value.get.return_value = mock_response
            with pytest.raises(CliError, match="Invalid or missing API key"):
                self.client.get("/test")

    def test_404_raises_cli_error(self):
        mock_response = httpx.Response(404, json={"error": "not found"}, request=httpx.Request("GET", "http://x"))
        with mock.patch("httpx.Client") as mock_cls:
            mock_cls.return_value.__enter__ = mock.Mock(return_value=mock_cls.return_value)
            mock_cls.return_value.__exit__ = mock.Mock(return_value=False)
            mock_cls.return_value.get.return_value = mock_response
            with pytest.raises(CliError, match="not found"):
                self.client.get("/test")

    def test_500_raises_cli_error(self):
        mock_response = httpx.Response(500, text="Internal Server Error", request=httpx.Request("GET", "http://x"))
        with mock.patch("httpx.Client") as mock_cls:
            mock_cls.return_value.__enter__ = mock.Mock(return_value=mock_cls.return_value)
            mock_cls.return_value.__exit__ = mock.Mock(return_value=False)
            mock_cls.return_value.get.return_value = mock_response
            with pytest.raises(CliError) as exc_info:
                self.client.get("/test")
            assert exc_info.value.exit_code == 2

    def test_connection_error_raises_cli_error(self):
        with mock.patch("httpx.Client") as mock_cls:
            mock_cls.return_value.__enter__ = mock.Mock(return_value=mock_cls.return_value)
            mock_cls.return_value.__exit__ = mock.Mock(return_value=False)
            mock_cls.return_value.get.side_effect = httpx.ConnectError("Connection refused")
            with pytest.raises(CliError, match="Could not connect"):
                self.client.get("/test")

    def _answering(self, response):
        """Run a GET against a client whose one answer is `response`."""
        with mock.patch("httpx.Client") as mock_cls:
            mock_cls.return_value.__enter__ = mock.Mock(return_value=mock_cls.return_value)
            mock_cls.return_value.__exit__ = mock.Mock(return_value=False)
            mock_cls.return_value.get.return_value = response
            with pytest.raises(CliError) as exc_info:
                self.client.get("/test")
        return exc_info.value

    def test_404_carries_the_servers_own_message(self):
        # Every route 404s for a reason it already states. Flattening them into
        # one sentence makes a missing record and a mistyped URL read alike,
        # which is the distinction a user needs most.
        err = self._answering(
            httpx.Response(404, json={"error": "signature not found"}, request=httpx.Request("GET", "http://x"))
        )
        assert "signature not found" in str(err)
        assert err.status_code == 404
        # Non-zero, so a script can tell the failure from an empty answer.
        assert err.exit_code != 0

    def test_404_carries_a_nested_message(self):
        err = self._answering(
            httpx.Response(
                404, json={"error": {"message": "no such deployment"}}, request=httpx.Request("GET", "http://x")
            )
        )
        assert "no such deployment" in str(err)

    def test_404_with_no_body_still_says_something(self):
        err = self._answering(httpx.Response(404, text="", request=httpx.Request("GET", "http://x")))
        assert "not found" in str(err).lower()

    def test_a_4xx_carries_the_servers_sentence_not_its_json(self):
        # A 424 means the user's own dependency failed, and serve's sentence says
        # which and what to run next; a dict repr around it buries that.
        sentence = "Listing the tools at https://mcp.example.test/mcp failed: the name does not resolve."
        err = self._answering(httpx.Response(424, json={"error": sentence}, request=httpx.Request("GET", "http://x")))
        assert f"Request failed (424): {sentence}" in str(err)
        assert "{'error'" not in str(err)

    def test_a_5xx_hint_names_the_platform_not_the_users_server(self):
        # A 5xx is the platform's own failure. The hint must not read as the
        # user's tool server or model provider, which a 424 covers instead.
        err = self._answering(httpx.Response(502, text="bad gateway", request=httpx.Request("GET", "http://x")))
        assert "If you operate this server" not in str(err)
        assert "cmpnd" in str(err).split("\n", 1)[1]
