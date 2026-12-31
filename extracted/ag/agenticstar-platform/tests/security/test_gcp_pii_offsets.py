"""Cloud DLP の検出の位置 (文字・バイト) を、日本語の文でも正しくマスクに使うこと。"""
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

dlp_v2 = pytest.importorskip("google.cloud.dlp_v2")

from agenticstar_platform.security.base import GCPSecurityConfig  # noqa: E402
from agenticstar_platform.security.gcp import GCPSecurityClient  # noqa: E402

pytestmark = pytest.mark.asyncio

_TEXT = "名前は Yamada です"


async def _detect(*locations, truncated=False):
    client = GCPSecurityClient.__new__(GCPSecurityClient)
    client._gcp_config = GCPSecurityConfig(project_id="p", enabled=True)
    client._dlp_client = MagicMock()
    client._dlp_client.inspect_content.return_value = SimpleNamespace(result=dlp_v2.InspectResult(
        findings=[{"info_type": {"name": "PERSON_NAME"}, "likelihood": 5, "location": location}
                  for location in locations],
        findings_truncated=truncated))
    result = await client.detect_pii(_TEXT)
    request = client._dlp_client.inspect_content.call_args.kwargs["request"]
    assert dlp_v2.InspectConfig(request["inspect_config"]).limits.max_findings_per_request == 3000
    return result


@pytest.mark.parametrize("location", [
    {"byte_range": {"start": 10, "end": 16}, "codepoint_range": {"start": 4, "end": 10}},
    {"byte_range": {"start": 10, "end": 16}},
    {"codepoint_range": {"start": 4, "end": 10}},
    {"byte_range": {"start": 10, "end": 16}, "codepoint_range": {"start": 4}},
    {"byte_range": {"start": 10, "end": 16}, "codepoint_range": {"start": 4, "end": 4}},
    {"byte_range": {"start": 10, "end": 16}, "codepoint_range": {"start": 40, "end": 46}},
])
async def test_japanese_text(location):
    result = await _detect(location)
    assert (result.success, result.masked_text) == (True, "名前は *** です"), result.error
    assert result.entities[0].text == "Yamada"


@pytest.mark.parametrize("location", [
    {}, {"byte_range": {"start": 10, "end": 99}}, {"byte_range": {"start": 0, "end": 2}}, {"byte_range": {"start": 1, "end": 6}},
])
async def test_finding_without_a_usable_position_fails_closed(location):
    result = await _detect(location)
    assert (result.success, result.masked_text) == (False, "")


async def test_truncated_findings_fail_closed():
    result = await _detect({"codepoint_range": {"start": 4, "end": 10}}, truncated=True)
    assert (result.success, result.masked_text, result.error_code) == (False, "", "API_ERROR")
    assert [e.text for e in result.entities] == ["Yamada"]  # check_security(fail_on_error=False) でも pii_detected で止まる


@pytest.mark.parametrize("truncated", [False, True])
async def test_the_usable_findings_are_returned_with_the_failure(truncated):
    result = await _detect({}, {"codepoint_range": {"start": 4, "end": 10}}, {}, truncated=truncated)
    assert (result.success, result.masked_text, [e.text for e in result.entities]) == (False, "", ["Yamada"])
