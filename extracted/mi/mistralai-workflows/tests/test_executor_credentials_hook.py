import base64
import inspect
import json
import time
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from mistralai.workflows.core.auth import RunAs, StaticTokenProvider
from mistralai.workflows.core.config.config import config
from mistralai.workflows.exceptions import WorkflowError
from mistralai.workflows.hooks.executor_credentials_hook import (
    AsyncExecutorCredentialsHook,
    SyncExecutorCredentialsHook,
)
from mistralai.workflows.models.payload import WorkflowContext
from mistralai.workflows.worker_client.errors import SDKDefaultError
from mistralai.workflows.worker_client.models import ExecutorIdentityTokenResponse
from mistralai.workflows.worker_client.sdk import PrivateWorkerClient

_PATCH_RETRIEVE = "mistralai.workflows.hooks.executor_credentials_hook.retrieve_context"
_HOOK_IMPLS = [AsyncExecutorCredentialsHook, SyncExecutorCredentialsHook]


def _make_jwt(claims: dict[str, object]) -> str:
    header = base64.urlsafe_b64encode(json.dumps({"alg": "HS256"}).encode()).rstrip(b"=").decode()
    payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
    return f"{header}.{payload}.signature"


def _context_with_token(token: str, on_behalf_of: bool = True) -> WorkflowContext:
    return WorkflowContext(namespace="ns", execution_id="exec-1", execution_token=token, on_behalf_of=on_behalf_of)


def _patch_client(jwt: str, hook_cls: type):
    response = ExecutorIdentityTokenResponse(token=jwt)
    if hook_cls is AsyncExecutorCredentialsHook:
        return patch.object(
            PrivateWorkerClient, "executor_identity_token_async", new_callable=AsyncMock, return_value=response
        )
    return patch.object(PrivateWorkerClient, "executor_identity_token", return_value=response)


async def _maybe_await(result):
    if inspect.isawaitable(result):
        return await result
    return result


@pytest.mark.parametrize("hook_cls", _HOOK_IMPLS)
class TestExecutorCredentialsHook:
    @pytest.mark.asyncio
    async def test_sets_authorization_header(self, hook_cls):
        future_exp = time.time() + 120
        jwt = _make_jwt({"exp": future_exp})
        hook = hook_cls(server_url="http://localhost", token_provider=StaticTokenProvider("key"))

        request = httpx.Request("GET", "http://example.com")
        with _patch_client(jwt, hook_cls), patch(_PATCH_RETRIEVE, return_value=_context_with_token("tok-A")):
            await _maybe_await(hook(request))

        assert request.headers["Authorization"] == f"Bearer {jwt}"

    @pytest.mark.asyncio
    async def test_caches_jwt_across_calls(self, hook_cls):
        future_exp = time.time() + 120
        jwt = _make_jwt({"exp": future_exp})
        hook = hook_cls(server_url="http://localhost", token_provider=StaticTokenProvider("key"))

        with (
            _patch_client(jwt, hook_cls) as mock_method,
            patch(_PATCH_RETRIEVE, return_value=_context_with_token("tok-A")),
        ):
            await _maybe_await(hook(httpx.Request("GET", "http://example.com")))
            await _maybe_await(hook(httpx.Request("GET", "http://example.com")))

        assert mock_method.call_count == 1

    @pytest.mark.asyncio
    async def test_an_exchange_never_sends_a_cookie_an_earlier_exchange_set(self, hook_cls, monkeypatch):
        sent_cookies: list[str | None] = []

        def exchange(request: httpx.Request) -> httpx.Response:
            sent_cookies.append(request.headers.get("cookie"))
            return httpx.Response(
                200, json={"token": _make_jwt({"exp": time.time() + 120})}, headers={"set-cookie": "route=1; Path=/"}
            )

        monkeypatch.setattr(config.http, "transport_factory", lambda _client_cls: httpx.MockTransport(exchange))
        hook = hook_cls(server_url="http://workflows.test", token_provider=StaticTokenProvider("key"))

        for execution_token in ("tok-A", "tok-B"):
            with patch(_PATCH_RETRIEVE, return_value=_context_with_token(execution_token)):
                await _maybe_await(hook(httpx.Request("GET", "http://example.com")))

        assert sent_cookies == [None, None]

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "token",
        [
            pytest.param("opaque-token", id="no-segments"),
            pytest.param("not.a.jwt", id="undecodable-segments"),
            pytest.param(_make_jwt({"sub": "user"}), id="no-exp"),
        ],
    )
    async def test_non_jwt_token_raises_non_retryable(self, hook_cls, token):
        hook = hook_cls(server_url="http://localhost", token_provider=StaticTokenProvider("key"))
        request = httpx.Request("GET", "http://example.com")

        with _patch_client(token, hook_cls), patch(_PATCH_RETRIEVE, return_value=_context_with_token("tok-A")):
            with pytest.raises(WorkflowError, match="not a JWT with an 'exp' claim") as exc_info:
                await _maybe_await(hook(request))
            assert exc_info.value.non_retryable
        assert "Authorization" not in request.headers

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "status, detail, message",
        [
            pytest.param(403, "Workflow is not configured for on-behalf-of execution", "API error occurred", id="403"),
            pytest.param(
                400, "Execution is missing user_id or organization_id", "has no user identity", id="400-missing-user"
            ),
            pytest.param(400, "Bad request", "API error occurred", id="400-other"),
        ],
    )
    async def test_server_client_error_raises_non_retryable(self, hook_cls, status, detail, message):
        hook = hook_cls(server_url="http://localhost", token_provider=StaticTokenProvider("key"))
        request = httpx.Request("GET", "http://example.com")
        response = httpx.Response(status, json={"detail": detail})
        error = SDKDefaultError("API error occurred", response)

        method_name = (
            "executor_identity_token_async" if hook_cls is AsyncExecutorCredentialsHook else "executor_identity_token"
        )
        mock_kwargs = {"new_callable": AsyncMock} if hook_cls is AsyncExecutorCredentialsHook else {}
        with (
            patch.object(PrivateWorkerClient, method_name, side_effect=error, **mock_kwargs),
            patch(_PATCH_RETRIEVE, return_value=_context_with_token("tok-A")),
        ):
            with pytest.raises(WorkflowError, match=message) as exc_info:
                await _maybe_await(hook(request))
            assert exc_info.value.non_retryable

    @pytest.mark.asyncio
    @pytest.mark.parametrize("status", [301, 302, 307, 308])
    async def test_redirect_from_exchange_raises_non_retryable(self, hook_cls, status):
        hook = hook_cls(server_url="http://wrong.example.com", token_provider=StaticTokenProvider("key"))
        request = httpx.Request("GET", "http://example.com")
        exchange_request = httpx.Request("POST", "http://wrong.example.com/v1/executor-identity-token")
        response = httpx.Response(
            status,
            headers={"Location": "https://wrong.example.com/v1/executor-identity-token"},
            content="<html>301 Moved Permanently</html>",
            request=exchange_request,
        )
        error = SDKDefaultError("API error occurred", response)

        method_name = (
            "executor_identity_token_async" if hook_cls is AsyncExecutorCredentialsHook else "executor_identity_token"
        )
        mock_kwargs = {"new_callable": AsyncMock} if hook_cls is AsyncExecutorCredentialsHook else {}
        with (
            patch.object(PrivateWorkerClient, method_name, side_effect=error, **mock_kwargs),
            patch(_PATCH_RETRIEVE, return_value=_context_with_token("tok-A")),
        ):
            with pytest.raises(
                WorkflowError,
                match=rf"(?i)executor credentials exchange returned a redirect \({status}\) "
                r"to https://wrong\.example\.com/v1/executor-identity-token "
                r"for http://wrong\.example\.com; the exchange does not follow redirects, "
                r"check executor_credentials_server_url points at the https endpoint",
            ) as exc_info:
                await _maybe_await(hook(request))
            assert exc_info.value.non_retryable

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "body, message",
        [
            pytest.param(
                '{"message":"no Route matched with those values"}',
                r"(?i)executor credentials exchange returned 404.*"
                r"wrong\.example\.com.*check executor_credentials_server_url",
                id="wrong-route",
            ),
            pytest.param(
                '{"detail":"Execution token not found"}',
                r"(?i)executor credentials exchange returned 404.*wrong\.example\.com.*Execution token not found",
                id="unknown-token",
            ),
        ],
    )
    async def test_404_from_exchange_raises_non_retryable(self, hook_cls, body, message):
        hook = hook_cls(server_url="http://wrong.example.com", token_provider=StaticTokenProvider("key"))
        request = httpx.Request("GET", "http://example.com")
        exchange_request = httpx.Request("POST", "http://wrong.example.com/v1/executor-identity-token")
        response = httpx.Response(404, content=body, request=exchange_request)
        error = SDKDefaultError("API error occurred", response)

        method_name = (
            "executor_identity_token_async" if hook_cls is AsyncExecutorCredentialsHook else "executor_identity_token"
        )
        mock_kwargs = {"new_callable": AsyncMock} if hook_cls is AsyncExecutorCredentialsHook else {}
        with (
            patch.object(PrivateWorkerClient, method_name, side_effect=error, **mock_kwargs),
            patch(_PATCH_RETRIEVE, return_value=_context_with_token("tok-A")),
        ):
            with pytest.raises(WorkflowError, match=message) as exc_info:
                await _maybe_await(hook(request))
            assert exc_info.value.non_retryable


def _token_source(result: object = None, *, side_effect: object = None) -> AsyncMock:
    return AsyncMock(return_value=result, side_effect=side_effect)


def _fresh_jwt() -> str:
    return _make_jwt({"exp": time.time() + 120})


class TestAsyncExecutorCredentialsHookTokenSource:
    @pytest.mark.asyncio
    async def test_token_source_supplies_the_executor_jwt_instead_of_the_exchange(self):
        jwt = _fresh_jwt()
        source = _token_source(jwt)
        hook = AsyncExecutorCredentialsHook(
            server_url="http://localhost", token_provider=StaticTokenProvider("key"), token_source=source
        )
        request = httpx.Request("GET", "http://example.com")

        with (
            _patch_client(_fresh_jwt(), AsyncExecutorCredentialsHook) as exchange,
            patch(_PATCH_RETRIEVE, return_value=_context_with_token("tok-A")),
        ):
            await hook(request)

        assert request.headers["Authorization"] == f"Bearer {jwt}"
        source.assert_called_once_with("tok-A")
        exchange.assert_not_called()

    @pytest.mark.asyncio
    async def test_token_source_alone_authenticates_without_exchange_credentials(self):
        jwt = _fresh_jwt()
        hook = AsyncExecutorCredentialsHook(server_url="", headers={}, token_source=_token_source(jwt))
        request = httpx.Request("GET", "http://example.com")

        with patch(_PATCH_RETRIEVE, return_value=_context_with_token("tok-A")):
            await hook(request)

        assert request.headers["Authorization"] == f"Bearer {jwt}"

    @pytest.mark.asyncio
    async def test_token_source_jwt_is_cached_per_run(self):
        source = _token_source(_fresh_jwt())
        hook = AsyncExecutorCredentialsHook(
            server_url="http://localhost", token_provider=StaticTokenProvider("key"), token_source=source
        )

        for execution_token in ("tok-A", "tok-A", "tok-B"):
            with patch(_PATCH_RETRIEVE, return_value=_context_with_token(execution_token)):
                await hook(httpx.Request("GET", "http://example.com"))

        assert [call.args for call in source.call_args_list] == [("tok-A",), ("tok-B",)]

    @pytest.mark.asyncio
    async def test_token_source_jwt_is_refreshed_near_expiry(self):
        source = _token_source(_make_jwt({"exp": time.time() + 10}))
        hook = AsyncExecutorCredentialsHook(
            server_url="http://localhost", token_provider=StaticTokenProvider("key"), token_source=source
        )

        with patch(_PATCH_RETRIEVE, return_value=_context_with_token("tok-A")):
            await hook(httpx.Request("GET", "http://example.com"))
            await hook(httpx.Request("GET", "http://example.com"))

        assert source.call_count == 2

    @pytest.mark.asyncio
    async def test_deployment_requests_keep_the_worker_credential(self):
        source = _token_source(_fresh_jwt())
        hook = AsyncExecutorCredentialsHook(
            server_url="http://localhost",
            token_provider=StaticTokenProvider("worker-key"),
            run_as=RunAs.AUTO,
            token_source=source,
        )
        request = httpx.Request("GET", "http://example.com")

        with patch(_PATCH_RETRIEVE, return_value=_context_with_token("tok-A", on_behalf_of=False)):
            await hook(request)

        assert request.headers["Authorization"] == "Bearer worker-key"
        source.assert_not_called()

    @pytest.mark.asyncio
    async def test_executor_request_outside_an_on_behalf_of_run_never_calls_the_source(self):
        source = _token_source(_fresh_jwt())
        hook = AsyncExecutorCredentialsHook(
            server_url="http://localhost", token_provider=StaticTokenProvider("key"), token_source=source
        )
        request = httpx.Request("GET", "http://example.com")

        with patch(_PATCH_RETRIEVE, return_value=_context_with_token("tok-A", on_behalf_of=False)):
            with pytest.raises(WorkflowError, match="requires on_behalf_of=True") as exc_info:
                await hook(request)

        assert exc_info.value.non_retryable
        assert "Authorization" not in request.headers
        source.assert_not_called()

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "error",
        [
            pytest.param(RuntimeError("control plane unavailable"), id="retryable"),
            pytest.param(WorkflowError("refused", non_retryable=True), id="non-retryable"),
        ],
    )
    async def test_token_source_error_propagates_and_caches_nothing(self, error):
        source = _token_source(side_effect=[error, _fresh_jwt()])
        hook = AsyncExecutorCredentialsHook(
            server_url="http://localhost", token_provider=StaticTokenProvider("key"), token_source=source
        )
        failed_request = httpx.Request("GET", "http://example.com")

        with patch(_PATCH_RETRIEVE, return_value=_context_with_token("tok-A")):
            with pytest.raises(type(error)) as exc_info:
                await hook(failed_request)
            await hook(httpx.Request("GET", "http://example.com"))

        assert exc_info.value is error
        assert "Authorization" not in failed_request.headers
        assert source.call_count == 2

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "result",
        [
            pytest.param(None, id="none"),
            pytest.param(b"bytes.jwt.value", id="bytes"),
            pytest.param("opaque", id="not-a-jwt"),
            pytest.param(_make_jwt({"sub": "agent"}), id="no-exp"),
        ],
    )
    async def test_token_source_must_return_a_jwt(self, result):
        hook = AsyncExecutorCredentialsHook(
            server_url="http://localhost",
            token_provider=StaticTokenProvider("key"),
            token_source=_token_source(result),
        )
        request = httpx.Request("GET", "http://example.com")

        with patch(_PATCH_RETRIEVE, return_value=_context_with_token("tok-A")):
            with pytest.raises(WorkflowError, match="token_source returned .*not a JWT") as exc_info:
                await hook(request)

        assert exc_info.value.non_retryable
        assert "Authorization" not in request.headers
