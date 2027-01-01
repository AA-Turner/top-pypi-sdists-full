import asyncio
import json

import httpx
import pytest

from cosmosforge.core.environment import metto_proxy


_AsyncClient = httpx.AsyncClient


def _post(api_key, *, headers=None, json_body=None):
    async def send():
        transport = httpx.ASGITransport(app=metto_proxy._claude_app(api_key))
        async with _AsyncClient(transport=transport, base_url="http://testserver") as client:
            return await client.post("/v1/messages", headers=headers, json=json_body)

    return asyncio.run(send())


def _messages():
    return [
        {"role": "user", "content": "Read a file."},
        {"role": "system", "content": "You are helpful."},
        {"role": "assistant", "content": [
            {"type": "text", "text": "Reading now."},
            {"type": "tool_use", "id": "call_1", "name": "Read",
             "input": {"file_path": "/tmp/example"}},
        ]},
        {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "call_1", "content": "file contents"},
        ]},
    ]


def test_claude_proxy_retries_only_empty_assistant_error(monkeypatch):
    seen = []

    def upstream(request):
        seen.append(json.loads(request.content))
        assert request.headers["x-api-key"] == "secret"
        if len(seen) == 1:
            return httpx.Response(400, json={"error": {
                "message": "the message at position 3 with role 'assistant' must not be empty"}})
        return httpx.Response(200, json={"content": [{"type": "text", "text": "done"}]})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(metto_proxy.httpx, "AsyncClient",
                        lambda **kwargs: real_client(transport=httpx.MockTransport(upstream)))
    response = _post("secret", headers={"x-api-key": "secret"},
                     json_body={"model": "kimi-k3.1-pro", "messages": _messages()})
    assert response.status_code == 200
    assert len(seen) == 2
    assert seen[0]["messages"] == _messages()
    assert seen[1]["messages"][2]["content"][0]["text"].startswith("Reading now.\nTool call Read")
    assert "file contents" in seen[1]["messages"][3]["content"][0]["text"]


@pytest.mark.parametrize("protocol", ["messages", "responses"])
def test_bingxing_bridge_uses_native_endpoint_and_model(monkeypatch, protocol):
    base = "http://provider.test/v1"
    factory = metto_proxy._claude_app if protocol == "messages" else metto_proxy._app
    payload = {"model": "kimi-k3.1-pro", "stream": True}
    payload.update({"messages": _messages()} if protocol == "messages" else {"input": "Hello"})
    stream = b"event: done\ndata: {}\n\n"

    def upstream(request):
        assert str(request.url) == f"{base}/{protocol}"
        assert json.loads(request.content)["model"] == "Kimi-K3.1-Pro"
        if protocol == "messages":
            assert request.headers["x-api-key"] == "provider-key"
        else:
            assert request.headers["authorization"] == "Bearer provider-key"
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, content=stream)

    monkeypatch.setattr(metto_proxy.httpx, "AsyncClient", lambda **kwargs:
                        _AsyncClient(transport=httpx.MockTransport(upstream)))
    app = factory("provider-key", client_key="local-key", upstream_base=base,
                  upstream_model="Kimi-K3.1-Pro")

    async def send():
        async with _AsyncClient(transport=httpx.ASGITransport(app=app),
                                base_url="http://bridge.test") as client:
            return await client.post(f"/v1/{protocol}", json=payload,
                                     headers={"x-api-key": "local-key", "Authorization": "Bearer local-key"})

    response = asyncio.run(send())
    assert response.status_code == 200
    assert response.content == stream


def test_claude_proxy_preserves_other_errors_and_auth(monkeypatch):
    seen = []

    def upstream(request):
        seen.append(request)
        return httpx.Response(400, json={"error": {"message": "invalid model"}})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(metto_proxy.httpx, "AsyncClient",
                        lambda **kwargs: real_client(transport=httpx.MockTransport(upstream)))
    assert _post("secret", json_body={"messages": _messages()}).status_code == 401
    response = _post("secret", headers={"x-api-key": "secret"},
                     json_body={"messages": _messages()})
    assert response.status_code == 400
    assert len(seen) == 1


def test_claude_proxy_streams_success(monkeypatch):
    seen = []

    def upstream(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, headers={"content-type": "text/event-stream"},
                              content=b"event: message_start\ndata: {}\n\n")

    real_client = httpx.AsyncClient
    monkeypatch.setattr(metto_proxy.httpx, "AsyncClient",
                        lambda **kwargs: real_client(transport=httpx.MockTransport(upstream)))
    response = _post("secret", headers={"x-api-key": "secret"},
                     json_body={"messages": _messages(), "stream": True})
    assert response.status_code == 200
    assert response.content == b"event: message_start\ndata: {}\n\n"
    assert seen[0]["messages"] == _messages()


def test_claude_proxy_streams_retry(monkeypatch):
    seen = []

    def upstream(request):
        seen.append(json.loads(request.content))
        if len(seen) == 1:
            return httpx.Response(400, json={"error": {
                "message": "the message at position 3 with role 'assistant' must not be empty"}})
        return httpx.Response(200, headers={"content-type": "text/event-stream"},
                              content=b"event: message_start\ndata: {}\n\n")

    real_client = httpx.AsyncClient
    monkeypatch.setattr(metto_proxy.httpx, "AsyncClient",
                        lambda **kwargs: real_client(transport=httpx.MockTransport(upstream)))
    response = _post("secret", headers={"x-api-key": "secret"},
                     json_body={"messages": _messages(), "stream": True})
    assert response.status_code == 200
    assert response.content == b"event: message_start\ndata: {}\n\n"
    assert len(seen) == 2
    assert "file contents" in seen[1]["messages"][3]["content"][0]["text"]


@pytest.mark.parametrize('status', [408, 429, 500, 502, 503, 504, 529])
def test_transient_inference_recovers_without_changing_history(monkeypatch, status):
    seen, delays, responses = [], [], []
    async def sleep(delay):
        delays.append(delay)
    def upstream(request):
        seen.append(json.loads(request.content))
        response = httpx.Response(status if len(seen) < 3 else 200,
                                  content=b'event: message_stop\ndata: {}\n\n')
        responses.append(response)
        return response
    monkeypatch.setattr(metto_proxy.asyncio, 'sleep', sleep)
    monkeypatch.setattr(metto_proxy.httpx, 'AsyncClient', lambda **kw:
                        _AsyncClient(transport=httpx.MockTransport(upstream)))
    payload = {'model': 'kimi-k3.1-pro', 'messages': _messages(), 'stream': True}
    response = _post('secret', headers={'x-api-key': 'secret'}, json_body=payload)
    assert response.status_code == 200
    assert seen == [payload] * 3
    assert delays == [3, 3]
    assert all(r.is_closed for r in responses)


@pytest.mark.parametrize('status,calls', [(500, 7), (401, 1), (403, 1), (422, 1)])
def test_inference_budget_and_permanent_errors(monkeypatch, status, calls):
    seen = []
    async def sleep(delay):
        assert delay == 3
    def upstream(request):
        seen.append(request)
        return httpx.Response(status, json={'error': 'provider failure'})
    monkeypatch.setattr(metto_proxy.asyncio, 'sleep', sleep)
    monkeypatch.setattr(metto_proxy.httpx, 'AsyncClient', lambda **kw:
                        _AsyncClient(transport=httpx.MockTransport(upstream)))
    response = _post('secret', headers={'x-api-key': 'secret'}, json_body={'messages': _messages()})
    assert response.status_code == status
    assert response.json() == {'error': 'provider failure'}
    assert len(seen) == calls


def test_transport_retry_and_cancellation_close_client(monkeypatch):
    clients, seen = [], []
    async def sleep(delay):
        raise asyncio.CancelledError()
    def upstream(request):
        seen.append(request)
        raise httpx.ConnectError('connection reset', request=request)
    def client(**kw):
        result = _AsyncClient(transport=httpx.MockTransport(upstream))
        clients.append(result)
        return result
    monkeypatch.setattr(metto_proxy.asyncio, 'sleep', sleep)
    monkeypatch.setattr(metto_proxy.httpx, 'AsyncClient', client)
    with pytest.raises(asyncio.CancelledError):
        _post('secret', headers={'x-api-key': 'secret'}, json_body={'messages': _messages()})
    assert len(seen) == 1
    assert all(c.is_closed for c in clients)
