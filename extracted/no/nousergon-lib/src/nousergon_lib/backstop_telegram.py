"""Forward a backstop alarm topic's messages to Telegram: an AWS Lambda handler.

The backstop is the alarm path that must still reach a person when the usual alert path is what broke. This
function subscribes directly to the backstop SNS topic and posts each message to Telegram over the Bot API. It shares
no code and no infrastructure but IAM with the usual alert path: it imports only the standard library and boto3
(which the Lambda runtime has), no other module of this package, no ``krepis`` and no ``flow-doctor``; it uses no
queue, no event bus, no dedup store and no dead-letter queue. Mail on the same topic is a separate, independent leg.

What it sends:

- a CloudWatch alarm notification only when the alarm starts (``NewStateValue`` ``ALARM``), one message per incident;
- a JSON body with a ``message`` text, cut to 4000 characters;
- nothing else. Other text is logged and skipped: its publisher has its own Telegram leg, so it would arrive twice.

A message Telegram does not accept raises after every record was tried, so it counts in the function's ``Errors``
metric and Lambda retries the event. Messages are plain text: no ``parse_mode``, so no character needs escaping.

Settings, all from the environment (no default names a deployment):

- ``BOT_TOKEN_PARAM``, ``CHAT_ID_PARAM``: names of the SSM parameters holding the bot token and the chat id, read at
  every invocation, so a rotated token needs no deploy. Missing or unreadable, the invocation fails.
- ``THREAD_ID_PARAM`` (optional): name of the parameter holding the forum topic id; unreadable means the chat's
  general topic.
- ``AUTO_FIX_LINE``, ``RESOLUTION_LINE`` (optional): lines appended to every alarm message, saying what is being fixed
  automatically and what will end the problem.
- ``AWS_REGION``: the region of the console link when the alarm does not name one.
"""

from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request
from collections.abc import Mapping
from typing import Protocol, TypedDict, cast

import boto3  # pyright: ignore[reportMissingTypeStubs]  # boto3 ships no stubs; the Lambda runtime has it

logger = logging.getLogger(__name__)
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))

TELEGRAM_API_BASE = "https://api.telegram.org/bot"
MAX_TEXT = 4000  # Telegram refuses a message over 4096 characters
MAX_REASON = 600


class _Trigger(TypedDict, total=False):
    MetricName: str
    Namespace: str
    Dimensions: list[dict[str, str]]


class _Message(TypedDict, total=False):
    """The fields this function reads: CloudWatch's alarm notification, or ``message``."""

    AlarmName: str
    AlarmArn: str
    OldStateValue: str
    NewStateValue: str
    NewStateReason: str
    Region: str
    Trigger: _Trigger
    message: str


class _Event(TypedDict, total=False):
    Records: list[dict[str, dict[str, str]]]


class _Ssm(Protocol):
    def get_parameter(self, *, Name: str, WithDecryption: bool) -> dict[str, dict[str, str]]: ...  # noqa: N803


def _region(env: Mapping[str, str]) -> str:
    return env.get("AWS_REGION", "us-east-1")


def _ssm_parameter(name: str, region: str) -> str:
    """A parameter's decrypted value. Raises on any error: without the token or the chat, nothing can be sent."""
    ssm = cast("_Ssm", boto3.client("ssm", region_name=region))  # pyright: ignore[reportUnknownMemberType]
    return ssm.get_parameter(Name=name, WithDecryption=True)["Parameter"]["Value"]


def _send_telegram(bot_token: str, chat_id: str, text: str, thread_id: str | None = None) -> dict[str, object] | None:
    """Post ``text`` as plain text. Telegram's answer, or ``None`` when it refused or could not be reached."""
    payload: dict[str, object] = {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
    if thread_id:
        payload["message_thread_id"] = int(thread_id)

    url = f"{TELEGRAM_API_BASE}{bot_token}/sendMessage"
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST")  # noqa: S310 - fixed https URL
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:  # noqa: S310 - fixed https URL
            answer = json.loads(resp.read().decode("utf-8"))
            return cast("dict[str, object]", answer) if isinstance(answer, dict) else None
    except urllib.error.HTTPError as exc:
        try:
            detail = exc.read().decode("utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            detail = str(exc)
        logger.warning("Telegram API HTTP %s: %s", exc.code, detail)
        return None
    except urllib.error.URLError as exc:
        logger.warning("Telegram API connection failed: %s", exc.reason)
        return None
    except (OSError, ValueError) as exc:
        logger.warning("Telegram send unexpected error: %s", exc)
        return None


def _format_alarm_message(sns_message: _Message, env: Mapping[str, str] = os.environ) -> str:
    """A compact, phone-readable text from a CloudWatch alarm notification."""
    alarm_name = sns_message.get("AlarmName", "unknown")
    # The notification's "Region" is a display name ("US East (N. Virginia)"); the ARN carries the code.
    arn_parts = str(sns_message.get("AlarmArn", "")).split(":")
    region = arn_parts[3] if len(arn_parts) > 3 and arn_parts[3] else _region(env)
    lines = [
        f"🔴 BACKSTOP: {alarm_name}",
        f"State: {sns_message.get('OldStateValue', '?')} → {sns_message.get('NewStateValue', '?')}",
    ]
    reason = sns_message.get("NewStateReason", "")
    if reason:
        if len(reason) > MAX_REASON:
            reason = reason[: MAX_REASON - 3] + "..."
        lines.append(f"Reason: {reason}")

    trigger = sns_message.get("Trigger", {})
    metric = trigger.get("MetricName", "")
    if metric:
        dims = " ".join(d["value"] for d in trigger.get("Dimensions", []) if d.get("value"))
        lines.append(f"Metric: {trigger.get('Namespace', '')} / {metric} {dims}")

    lines.append(
        f"AWS Console: https://{region}.console.aws.amazon.com/cloudwatch/home"
        f"?region={region}#alarmsV2:alarm/{alarm_name.replace(' ', '+')}"
    )
    for key in ("AUTO_FIX_LINE", "RESOLUTION_LINE"):
        if env.get(key):
            lines.append(env[key])
    return "\n".join(lines)[:MAX_TEXT]  # long dimension values must not push it past Telegram's limit


def _text(message: str, env: Mapping[str, str] = os.environ) -> str | None:
    """The text to send, or ``None`` for a message that is not for this channel."""
    try:
        body = json.loads(message)
    except ValueError:
        return None
    if not isinstance(body, dict):
        return None
    body = cast(_Message, body)
    if "AlarmName" in body:  # only the start of an alarm: one message per incident
        return _format_alarm_message(body, env) if body.get("NewStateValue") == "ALARM" else None
    text = body.get("message")
    return text[:MAX_TEXT] if isinstance(text, str) and text else None


def handler(event: _Event, context: object) -> dict[str, object]:
    """SNS-triggered handler. Returns per-record outcomes; raises when any message did not arrive."""
    env = os.environ
    region = _region(env)
    run_id = getattr(context, "aws_request_id", "-")
    records = event.get("Records")
    if records is None:  # a direct invoke: the event itself is the message
        records = [{"Sns": {"Message": json.dumps(event)}}]

    # Read at every invocation: no cached credentials.
    bot_token = _ssm_parameter(env["BOT_TOKEN_PARAM"], region)
    chat_id = _ssm_parameter(env["CHAT_ID_PARAM"], region)
    thread_id: str | None = None
    if env.get("THREAD_ID_PARAM"):
        try:
            thread_id = _ssm_parameter(env["THREAD_ID_PARAM"], region)
        except Exception:  # noqa: BLE001 - no thread: the chat's general topic
            logger.warning("backstop_telegram run=%s thread parameter unreadable; sending to the general topic", run_id)

    results: list[dict[str, object]] = []
    sent = failed = 0
    for record in records:
        sns_info = record.get("Sns", {})
        message_id = str(sns_info.get("MessageId", "?"))
        text = _text(str(sns_info.get("Message", "{}")), env)
        if text is None:
            logger.info("backstop_telegram run=%s message=%s skipped: not for this channel", run_id, message_id)
            results.append({"message_id": message_id, "status": "skipped"})
            continue
        resp = _send_telegram(bot_token, chat_id, text, thread_id)
        if resp and resp.get("ok"):
            sent += 1
            results.append({"message_id": message_id, "status": "sent", "ok": True})
        else:
            failed += 1
            err = (resp or {}).get("description", "send failed")
            logger.warning("backstop_telegram run=%s message=%s failed: %s", run_id, message_id, err)
            results.append({"message_id": message_id, "status": "failed", "error": err})

    logger.info("backstop_telegram run=%s sent=%d failed=%d total=%d", run_id, sent, failed, len(results))
    if failed:
        raise RuntimeError(f"Telegram refused {failed} of {len(results)} messages")
    return {"status": "ok", "sent": sent, "total": len(results), "results": results}
