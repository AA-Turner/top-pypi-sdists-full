"""Failures of the backstop Telegram forwarder that would reach production. No live SSM or Telegram: boto3's client
and urllib are stubbed."""

from __future__ import annotations

import ast
import io
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

import pytest

from nousergon_lib import backstop_telegram as bt

MOD = "nousergon_lib.backstop_telegram"
ENV = {"AWS_REGION": "us-east-1", "BOT_TOKEN_PARAM": "/ex/token", "CHAT_ID_PARAM": "/ex/chat"}
ALARM = {
    "AlarmName": "test-alarm",
    "OldStateValue": "OK",
    "NewStateValue": "ALARM",
    "NewStateReason": "Threshold Crossed",
    "Region": "US East (N. Virginia)",  # CloudWatch sends the display name here
    "AlarmArn": "arn:aws:cloudwatch:us-east-1:acct:alarm:test-alarm",
    "Trigger": {"MetricName": "Errors", "Namespace": "AWS/Lambda", "Dimensions": [{"value": "my-function"}]},
}


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    for key in ("THREAD_ID_PARAM", "AUTO_FIX_LINE", "RESOLUTION_LINE"):
        monkeypatch.delenv(key, raising=False)
    for key, value in ENV.items():
        monkeypatch.setenv(key, value)
    return ENV


def telegram_ok(mock_urlopen: MagicMock, body: bytes = b'{"ok": true}') -> None:
    mock_urlopen.return_value.__enter__.return_value.read.return_value = body


def sent_payload(mock_urlopen: MagicMock) -> dict[str, object]:
    return json.loads(mock_urlopen.call_args[0][0].data)


def sns(message: object) -> dict[str, object]:
    body = message if isinstance(message, str) else json.dumps(message)
    return {"Records": [{"Sns": {"MessageId": "m-1", "Message": body}}]}


def _console_link(text: str) -> str:
    """The URL on the alarm text's console line."""
    (line,) = [line for line in text.splitlines() if line.startswith("AWS Console: ")]
    return line.removeprefix("AWS Console: ")


def test_alarm_text_names_alarm_state_metric_and_console_link() -> None:
    text = bt._format_alarm_message({**ALARM, "AlarmArn": "arn:aws:cloudwatch:us-east-2:acct:alarm:test-alarm"}, {})
    for part in ("BACKSTOP", "test-alarm", "OK → ALARM", "AWS/Lambda / Errors my-function", "cloudwatch"):
        assert part in text
    assert _console_link(text).startswith("https://us-east-2.console.aws.amazon.com/cloudwatch/home?region=us-east-2#")


def test_console_link_falls_back_to_the_function_region_without_an_arn() -> None:
    alarm = {k: v for k, v in ALARM.items() if k != "AlarmArn"}
    link = _console_link(bt._format_alarm_message(alarm, {"AWS_REGION": "eu-west-1"}))
    assert link.startswith("https://eu-west-1.console.aws.amazon.com/")


def test_long_dimension_values_cannot_push_an_alarm_past_telegrams_limit() -> None:
    dims = [{"value": "d" * 3000} for _ in range(3)]
    alarm = {**ALARM, "Trigger": {"MetricName": "Errors", "Namespace": "AWS/Lambda", "Dimensions": dims}}
    assert len(bt._format_alarm_message(alarm, {})) <= bt.MAX_TEXT


@pytest.mark.parametrize("value", [{"a": 1}, ["a"], 7, True])
def test_a_message_that_is_not_text_is_skipped(value: object) -> None:
    assert bt._text(json.dumps({"message": value}), {}) is None


def test_long_reason_is_cut_well_under_telegrams_limit() -> None:
    assert len(bt._format_alarm_message({**ALARM, "NewStateReason": "x" * 2000, "Trigger": {}}, {})) <= 1200


def test_minimal_alarm_without_trigger_formats() -> None:
    text = bt._format_alarm_message({"AlarmName": "minimal", "NewStateValue": "ALARM"}, {})
    assert "minimal" in text and "Metric:" not in text


def test_auto_fix_and_resolution_lines_come_from_the_environment() -> None:
    """The lines name deployment facts, so the code holds none of them."""
    assert "Auto-fix" not in bt._format_alarm_message(ALARM, {})
    text = bt._format_alarm_message(ALARM, {"AUTO_FIX_LINE": "Auto-fix: x", "RESOLUTION_LINE": "Resolution: y"})
    assert text.endswith("Auto-fix: x\nResolution: y")


@patch(f"{MOD}.urllib.request.urlopen")
def test_send_returns_telegrams_answer(mock_urlopen: MagicMock) -> None:
    telegram_ok(mock_urlopen, b'{"ok": true, "result": {"message_id": 42}}')
    assert bt._send_telegram("t", "123", "hello") == {"ok": True, "result": {"message_id": 42}}
    assert "message_thread_id" not in sent_payload(mock_urlopen)


@patch(f"{MOD}.urllib.request.urlopen")
def test_send_sets_the_thread_as_a_number(mock_urlopen: MagicMock) -> None:
    telegram_ok(mock_urlopen)
    bt._send_telegram("t", "123", "hello", thread_id="456")
    assert sent_payload(mock_urlopen)["message_thread_id"] == 456


@pytest.mark.parametrize(
    "error",
    [
        HTTPError("https://example.invalid", 403, "Forbidden", {}, io.BytesIO(b'{"ok":false}')),  # type: ignore[arg-type]
        URLError("connection refused"),
    ],
)
def test_send_returns_none_when_telegram_refuses_or_is_unreachable(error: Exception) -> None:
    with patch(f"{MOD}.urllib.request.urlopen", side_effect=error):
        assert bt._send_telegram("t", "123", "hello") is None


@patch(f"{MOD}.boto3.client")
def test_parameter_is_read_decrypted_and_errors_raise(mock_boto: MagicMock) -> None:
    mock_boto.return_value.get_parameter.return_value = {"Parameter": {"Value": "v"}}
    assert bt._ssm_parameter("/p", "us-east-1") == "v"
    mock_boto.return_value.get_parameter.assert_called_once_with(Name="/p", WithDecryption=True)
    mock_boto.return_value.get_parameter.side_effect = Exception("API error")
    with pytest.raises(Exception, match="API error"):
        bt._ssm_parameter("/p", "us-east-1")


@patch(f"{MOD}.urllib.request.urlopen")
@patch(f"{MOD}.boto3.client")
def test_handler_sends_an_alarm_reading_the_named_parameters(
    mock_boto: MagicMock, mock_urlopen: MagicMock, env: dict[str, str]
) -> None:
    mock_boto.return_value.get_parameter.return_value = {"Parameter": {"Value": "12345"}}
    telegram_ok(mock_urlopen)
    result = bt.handler(sns(ALARM), None)
    assert result["status"] == "ok" and result["sent"] == 1
    names = [c.kwargs["Name"] for c in mock_boto.return_value.get_parameter.call_args_list]
    assert names == ["/ex/token", "/ex/chat"]


@patch(f"{MOD}.boto3.client")
def test_handler_without_parameter_names_fails(
    mock_boto: MagicMock, env: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """No default parameter name: an unset one fails the invocation instead of reading another deployment's."""
    monkeypatch.delenv("BOT_TOKEN_PARAM")
    with pytest.raises(KeyError, match="BOT_TOKEN_PARAM"):
        bt.handler(sns(ALARM), None)
    mock_boto.assert_not_called()


@patch(f"{MOD}.urllib.request.urlopen")
@patch(f"{MOD}.boto3.client")
def test_unreadable_thread_sends_to_the_general_topic(
    mock_boto: MagicMock, mock_urlopen: MagicMock, env: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("THREAD_ID_PARAM", "/ex/thread")
    values = {"/ex/token": "t", "/ex/chat": "1"}

    def get_parameter(Name: str, WithDecryption: bool) -> dict[str, dict[str, str]]:  # noqa: N803
        if Name not in values:
            raise RuntimeError("ParameterNotFound")
        return {"Parameter": {"Value": values[Name]}}

    mock_boto.return_value.get_parameter.side_effect = get_parameter
    telegram_ok(mock_urlopen)
    assert bt.handler(sns({"message": "x"}), None)["sent"] == 1
    assert "message_thread_id" not in sent_payload(mock_urlopen)


@patch(f"{MOD}.urllib.request.urlopen")
@patch(f"{MOD}.boto3.client")
def test_messages_are_sent_as_plain_text(mock_boto: MagicMock, mock_urlopen: MagicMock, env: dict[str, str]) -> None:
    """Telegram refused all 83 alarms from August to December 2026, because parse_mode was set and "-" was not escaped."""
    mock_boto.return_value.get_parameter.return_value = {"Parameter": {"Value": "12345"}}
    telegram_ok(mock_urlopen)
    text = "AWS account 1: ConsoleLogin (a-b.c)"
    assert bt.handler(sns({"message": text}), None)["sent"] == 1
    payload = sent_payload(mock_urlopen)
    assert payload["text"] == text and "parse_mode" not in payload


@patch(f"{MOD}.urllib.request.urlopen")
@patch(f"{MOD}.boto3.client")
def test_job_pages_and_alarms_that_end_are_skipped(
    mock_boto: MagicMock, mock_urlopen: MagicMock, env: dict[str, str]
) -> None:
    """Job pages reach Telegram from the job itself; here they would come twice."""
    mock_boto.return_value.get_parameter.return_value = {"Parameter": {"Value": "12345"}}
    for message in (
        json.dumps({"AlarmName": "a", "NewStateValue": "OK"}),
        "[page] a job failed",
        "[1]",
        '{"other": 1}',
    ):
        assert bt.handler(sns(message), None)["results"][0]["status"] == "skipped"
    mock_urlopen.assert_not_called()


@patch(f"{MOD}.boto3.client")
def test_empty_records_send_nothing(mock_boto: MagicMock, env: dict[str, str]) -> None:
    mock_boto.return_value.get_parameter.return_value = {"Parameter": {"Value": "1"}}
    assert bt.handler({"Records": []}, None) == {"status": "ok", "sent": 0, "total": 0, "results": []}


@patch(f"{MOD}.boto3.client")
def test_unreadable_token_fails_the_invocation(mock_boto: MagicMock, env: dict[str, str]) -> None:
    mock_boto.return_value.get_parameter.side_effect = Exception("SSM unavailable")
    with pytest.raises(Exception, match="SSM unavailable"):
        bt.handler(sns({}), None)


@patch(f"{MOD}._send_telegram", return_value=None)
@patch(f"{MOD}.boto3.client")
def test_a_message_that_did_not_arrive_is_an_error(
    mock_boto: MagicMock, mock_send: MagicMock, env: dict[str, str]
) -> None:
    """The handler returned "ok" with 0 sent, so nobody saw it for four months."""
    mock_boto.return_value.get_parameter.return_value = {"Parameter": {"Value": "1"}}
    with pytest.raises(RuntimeError, match="refused 1 of 1"):
        bt.handler(sns({"message": "x"}), None)


def test_handler_imports_only_the_standard_library_and_boto3() -> None:
    """The backstop shares no code with the alert path it backs up, and its zip holds nothing but this package."""
    tree = ast.parse(Path(bt.__file__).read_text())
    roots = {
        alias.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names
    }
    roots |= {node.module.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module}
    assert roots - set(sys.stdlib_module_names) == {"boto3"}
