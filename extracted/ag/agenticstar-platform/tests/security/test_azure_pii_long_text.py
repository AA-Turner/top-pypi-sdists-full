"""長い文の PII を最後まで検査し、窓の境目で重なった検出が PII でない文字を消さないこと。"""
import json
import re

import httpx
import pytest

from agenticstar_platform.security import AzureSecurityClient, AzureSecurityConfig

pytestmark = pytest.mark.asyncio


def _client(handler):
    client = AzureSecurityClient(AzureSecurityConfig(
        content_safety_endpoint="https://cs.invalid", content_safety_api_key="k",
        language_endpoint="https://lang.invalid", language_api_key="k", pii_enabled=True))
    client._http_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return client


def _finder(sent, pattern):
    def handler(request):
        docs = json.loads(request.content)["analysisInput"]["documents"]
        sent.append(docs)
        return httpx.Response(200, json={"results": {"errors": [], "documents": [
            {"id": d["id"], "entities": [
                {"text": m.group(), "category": "Person", "offset": m.start(), "length": len(m.group()),
                 "confidenceScore": 0.99} for m in re.finditer(pattern, d["text"])]} for d in docs]}})
    return handler


@pytest.mark.parametrize("length", [100, 5_000, 42_952, 42_953, 200_000])
async def test_name_at_the_end_is_masked(length):
    sent = []
    text = "x" * (length - 6) + "Yamada"
    result = await _client(_finder(sent, "Yamada")).detect_pii(text)
    assert result.success
    assert result.masked_text == "x" * (length - 6) + "***"
    assert all(len(docs) <= 5 for docs in sent)
    assert all(len(d["text"]) <= 5_000 for docs in sent for d in docs)


@pytest.mark.parametrize("length, windows", [
    (4_744, 1), (4_745, 1), (5_000, 1), (5_001, 2), (42_696, 9), (42_697, 9), (42_952, 9), (42_953, 10),
])
async def test_inspected_text_is_not_sent_again(length, windows):
    sent = []
    await _client(_finder(sent, "Yamada")).detect_pii("x" * length)
    assert sum(len(docs) for docs in sent) == windows


async def test_entity_cut_at_the_window_edge_does_not_eat_the_following_text():
    # 1 つ目の窓は 5,000 字目で切れて "Yama" だけを、2 つ目の窓は "Yamada" 全部を拾う
    text = "x" * 4_996 + "Yamada" + "0123456789" + "x" * 300
    result = await _client(_finder([], "Yama(da)?")).detect_pii(text)
    assert result.masked_text == "x" * 4_996 + "***" + "0123456789" + "x" * 300


async def test_rate_limit_in_the_middle_fails_closed(monkeypatch):
    from agenticstar_platform.security import azure as az
    monkeypatch.setattr(az, "_AZURE_LANG_429_RETRIES", 0)
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(429) if len(calls) > 2 else _finder([], "Yamada")(request)

    result = await _client(handler).detect_pii("x" * 100_000 + "Yamada")
    assert (result.success, result.masked_text, result.error_code) == (False, "", "RATE_LIMITED")


async def test_rate_limit_keeps_texts_already_inspected(monkeypatch):
    from agenticstar_platform.security import azure as az
    monkeypatch.setattr(az, "_AZURE_LANG_429_RETRIES", 0)
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(429) if len(calls) > 1 else _finder([], "Yamada|Suzuki")(request)

    done, cut = await _client(handler).detect_pii_batch(["I am Yamada", "Suzuki" + "x" * 100_000])
    assert "Suzuki" not in str(done.raw_response)
    assert (done.success, done.masked_text) == (True, "I am ***")
    assert (cut.success, cut.masked_text, cut.error_code) == (False, "", "RATE_LIMITED")


async def test_connection_error_keeps_texts_already_inspected():
    calls = []

    def handler(request):
        calls.append(1)
        if len(calls) > 1:
            raise httpx.ReadTimeout("slow")
        return _finder([], "Yamada")(request)

    done, cut = await _client(handler).detect_pii_batch(["I am Yamada", "x" * 100_000])
    assert (done.success, done.masked_text) == (True, "I am ***")
    assert (cut.success, cut.masked_text, cut.error_code) == (False, "", "REQUEST_ERROR")


async def test_batch_results_do_not_carry_the_pii_of_other_texts():
    client = _client(_finder([], "Yamada|Suzuki"))
    results = await client.detect_pii_batch(["short", "I am Suzuki", "x" * 45_000 + "Yamada"])
    assert all(r.success for r in results)
    assert not any("Yamada" in str(r.raw_response) or "Suzuki" in str(r.raw_response) for r in results)
    assert "Suzuki" in str((await client.detect_pii("I am Suzuki")).raw_response)


async def test_document_without_entities_field_fails_closed():
    def handler(request):
        docs = json.loads(request.content)["analysisInput"]["documents"]
        return httpx.Response(200, json={"results": {"errors": [], "documents": [{"id": d["id"]} for d in docs]}})

    result = await _client(handler).detect_pii("I am Yamada")
    assert (result.success, result.masked_text, result.error_code) == (False, "", "API_ERROR")


async def test_phone_number_partly_found_by_the_provider_is_masked_to_the_end():
    result = await _client(_finder([], "090-1234(?=-)")).detect_pii("tel 090-1234-5678 end")
    assert result.masked_text == "tel *** end"


async def test_entity_without_a_position_fails_only_that_text():
    def handler(request):
        docs = json.loads(request.content)["analysisInput"]["documents"]
        entity = {"text": "Yamada", "category": "Person", "offset": 5, "confidenceScore": 0.99}
        return httpx.Response(200, json={"results": {"errors": [], "documents": [
            {"id": d["id"], "entities": [entity] if "Yamada" in d["text"] else []} for d in docs]}})

    bad, good = await _client(handler).detect_pii_batch(["I am Yamada", "hello"])
    assert (bad.success, bad.masked_text, bad.error_code) == (False, "", "API_ERROR")
    assert (good.success, good.masked_text) == (True, "hello")
    assert "Yamada" not in str(good.raw_response)


async def test_rate_limit_after_a_document_error_is_reported_as_a_rate_limit(monkeypatch):
    from agenticstar_platform.security import azure as az
    monkeypatch.setattr(az, "_AZURE_LANG_429_RETRIES", 0)
    calls = []

    def handler(request):
        docs = json.loads(request.content)["analysisInput"]["documents"]
        calls.append(docs)
        if len(calls) > 1:
            return httpx.Response(429, text="limited")
        return httpx.Response(200, json={"results": {
            "documents": [{"id": d["id"], "entities": []} for d in docs[1:]],
            "errors": [{"id": docs[0]["id"], "error": {"code": "InternalServerError"}}]}})

    result = await _client(handler).detect_pii("x" * 40_000)
    assert (result.success, result.masked_text, result.error_code) == (False, "", "RATE_LIMITED")
