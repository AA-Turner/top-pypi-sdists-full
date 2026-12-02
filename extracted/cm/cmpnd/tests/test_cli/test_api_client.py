"""Tests for cmpnd.cli.api_client."""

from __future__ import annotations

import argparse
import json
import os
from unittest import mock

import httpx
import pytest

from cmpnd.cli.api_client import ApiClient, CliError, resolve_config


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
