import asyncio, httpx2, json, pytest, sys, time
from fasttransport.core import AsyncHttpCli, AsyncTransport, HttpCli, ProtocolError, SyncTransport
from fasttransport.errors import APIError, api_error_from_event, ContextWindowExceededError, model_error, retry_model_call, retry_model_stream


def _flaky_handler():
    calls = 0
    def handler(req):
        nonlocal calls
        calls += 1
        if calls == 1: raise httpx2.ConnectTimeout("stalled", request=req)
        return httpx2.Response(200, json=dict(ok=True, calls=calls, url=str(req.url), body=req.content.decode()))
    return handler


def _sse_handler(req):
    if req.url.path == "/ok": return httpx2.Response(200, content=b'data: {"delta": "hi"}\n\ndata: [DONE]\n\n')
    if req.url.path == "/badjson": return httpx2.Response(200, content=b"data: {not json\n\n")
    return httpx2.Response(200, content=b"data: [1, 2]\n\n")


def test_sync_transport_retry_decoding_and_cli():
    flaky = _flaky_handler()
    st = SyncTransport(client=httpx2.AsyncClient(transport=httpx2.MockTransport(flaky)))
    assert st.request("GET", "https://example.com/")["calls"] == 2

    once = SyncTransport(client=httpx2.AsyncClient(transport=httpx2.MockTransport(_flaky_handler())), retries=0)
    with pytest.raises(httpx2.ConnectTimeout): once.request("GET", "https://example.com/")

    def multi(req):
        if req.url.path == "/empty": return httpx2.Response(204)
        if req.url.path == "/problem": return httpx2.Response(200, json={"a": 1}, headers={"content-type": "application/problem+json; charset=utf-8"})
        if req.url.path == "/text": return httpx2.Response(200, text="hi", headers={"content-type": "text/plain"})
        if req.url.path == "/bin": return httpx2.Response(200, content=b"\x00\x01", headers={"content-type": "application/octet-stream"})
        if req.url.path == "/err": return httpx2.Response(400, json={"error": {"message": "bad input", "type": "invalid_request_error"}})
        return httpx2.Response(200, json=dict(method=req.method, query=req.url.query.decode(), ct=req.headers.get("content-type", ""), body=req.content.decode()))

    cli = HttpCli("https://example.com", client=httpx2.AsyncClient(transport=httpx2.MockTransport(multi)), base_headers={"Content-Type": "application/json"})
    assert cli.get("items", page=2)["query"] == "page=2"
    assert json.loads(cli.post("items", title="hi")["body"]) == {"title": "hi"}
    assert cli.transport.request("GET", "https://example.com/items", headers={"content-type":"text/csv"})["ct"] == "text/csv"
    assert cli.transport.request("GET", "https://example.com/empty") is None
    assert cli.transport.request("GET", "https://example.com/problem") == {"a": 1}
    assert cli.transport.request("GET", "https://example.com/text") == "hi"
    assert cli.transport.request("GET", "https://example.com/bin") == b"\x00\x01"
    up = cli.transport.request("POST", "https://example.com/up", files={"f": ("a.txt", b"hello")})
    assert up["ct"].startswith("multipart/form-data;")
    s = SyncTransport(client=httpx2.AsyncClient(transport=httpx2.MockTransport(_sse_handler)))
    assert list(s.stream("POST", "https://example.com/ok")) == [{"delta": "hi"}]
    with pytest.raises(ProtocolError): list(s.stream("POST", "https://example.com/badjson"))
    with pytest.raises(ProtocolError): list(s.stream("POST", "https://example.com/arr"))
    with pytest.raises(TypeError): SyncTransport(client=httpx2.Client())
    with pytest.raises(TypeError): AsyncTransport(client=httpx2.Client())
    s.close()
    assert s.client.is_closed
    with pytest.raises(ValueError): st.request("GET", "unix:///tmp/t.sock")
    if sys.platform != "win32":
        t0 = time.monotonic()
        with pytest.raises(httpx2.ConnectError): SyncTransport(retries=2).request("GET", "unix:///tmp/fasttransport-missing-9999.sock")
        assert time.monotonic() - t0 < 0.4
    with pytest.raises(httpx2.HTTPStatusError, match="bad input") as ei: cli.get("err")
    ae = ei.value.api_error(provider="openai")
    assert ae.status_code == 400 and ae.message == "bad input" and not ae.retryable


def test_async_transport_retry_cli_and_sse():
    async def run():
        at = AsyncTransport(client=httpx2.AsyncClient(transport=httpx2.MockTransport(_flaky_handler())))
        assert (await at.request("GET", "https://example.com/"))["calls"] == 2
        acli = AsyncHttpCli("https://example.com", transport=at)
        assert (await acli.get("ping"))["ok"] is True

        s = AsyncTransport(client=httpx2.AsyncClient(transport=httpx2.MockTransport(_sse_handler)))
        assert [ev async for ev in s.stream("POST", "https://example.com/ok")] == [{"delta": "hi"}]
        with pytest.raises(ProtocolError): [ev async for ev in s.stream("POST", "https://example.com/badjson")]
        with pytest.raises(ProtocolError): [ev async for ev in s.stream("POST", "https://example.com/arr")]
    asyncio.run(run())


def test_errors_and_events():
    oai = httpx2.Response(401, json={"error": dict(message="Incorrect API key", type="invalid_request_error", code="invalid_api_key")})
    ant = httpx2.Response(429, json={"type": "error", "error": dict(type="rate_limit_error", message="Too many", code=429)})
    gem = httpx2.Response(400, json={"error": dict(code=400, message="API key not valid.", status="INVALID_ARGUMENT")})
    assert oai.error().code == "invalid_api_key"
    assert ant.error().type == "rate_limit_error"
    assert gem.error().code == "INVALID_ARGUMENT"

    req = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    ant_resp = httpx2.Response(429, json=ant.json(), headers={"request-id": "req_1"}, request=req)
    ae = httpx2.HTTPStatusError("429", request=req, response=ant_resp).api_error(provider="anthropic")
    assert ae.retryable and ae.request_id == "req_1" and ae.endpoint == "POST /v1/messages" and ae.response is ant_resp
    for hint, seconds in [('0', 0), ('2.5', 2.5), ('Tue, 14 Nov 2023 22:13:32 GMT', 12), ('-1', None), ('nan', None), ('inf', None), ('bad', None)]:
        ant_resp.headers['Retry-After'] = hint
        assert ae.retry_after(now=1700000000) == seconds

    ce = httpx2.ConnectError("refused", request=req).api_error(provider="openai")
    assert ce.retryable and ce.error_type == "ConnectError" and ce.endpoint == "POST /v1/messages"

    oai_evt = api_error_from_event({"code": "rate_limit_exceeded", "message": "Rate limit exceeded"}, provider="openai")
    ant_evt = api_error_from_event(ant.json(), provider="anthropic")
    gem_evt = api_error_from_event(gem.json(), provider="gemini")
    assert oai_evt.retryable and ant_evt.retryable and ae.code == ant_evt.code == 429 and gem_evt.code == gem.error().code
    assert not APIError("Bad credentials", status_code=401, error_type="authentication_error").retryable
    filled = APIError("boom").with_context(provider="openai", model="gpt-4o", endpoint="POST /v1")
    assert (filled.provider, filled.model, filled.endpoint) == ("openai", "gpt-4o", "POST /v1")


def test_error_classification_and_retry():
    e_oai = APIError("This model's maximum context length is 4097 tokens", status_code=400, code='context_length_exceeded')
    e_gem = APIError("The input token count (300000) exceeds the maximum number of tokens allowed (262144).", status_code=400)
    e_jev = APIError("Request exceeded max_tokens_exceeded limit", status_code=400, code='max_tokens_exceeded', response='raw-resp')
    e_str = APIError("Invalid 'user': string_above_max_length", status_code=400)
    for e in (e_oai, e_gem, e_jev): assert isinstance(model_error(e), ContextWindowExceededError)
    assert (type(model_error(e_str)), model_error(e_jev).response) == (APIError, 'raw-resp')

    async def _run():
        attempts = 0
        async def flaky():
            nonlocal attempts
            attempts += 1
            if attempts < 2: raise APIError('rate limited', status_code=429, retryable=True)
            return 'ok'
        assert await retry_model_call(flaky, retries=2, retry_delay=0) == 'ok'
        assert attempts == 2
        async def bad_req(): raise APIError('bad request', status_code=400, retryable=False)
        with pytest.raises(APIError, match='bad request'): await retry_model_call(bad_req, retries=2, retry_delay=0)
        with pytest.raises(ValueError, match='retries'): await retry_model_call(flaky, retries=-1)

        attempts = 0
        async def stream():
            yield await flaky()
            raise APIError('lost stream', status_code=503)
        results = retry_model_stream(stream, retry_delay=0)
        assert await anext(results)=='ok'
        with pytest.raises(APIError, match='lost stream'): await anext(results)
        assert attempts == 2
    asyncio.run(_run())
