"""Model API diagnostics and per-channel circuit transitions."""

import re

from . import cooldown

DELAYS = {"balance": (900, 1800, 3600), "limit": (30, 60, 120, 300),
          "transport": (60,), "auth": (0,)}
_STATUS = re.compile(r'(?:api_error_status"|http(?:/\d\.\d)?|status(?:_code)?|API error|error code)'
                     r'["\s:=]+(401|402|403|408|429|500|502|503|504|529)\b', re.I)


def classify(details):
    if not details or cooldown.infrastructure_error(details) or details.startswith((
        "AgentTimeoutError", "KubernetesTransportError", "DownloadVerifierDirError",
        "EnvironmentStartTimeoutError", "VerifierTimeoutError", "RewardFileNotFoundError",
    )):
        return None
    if cooldown.rate_limited(details):
        return "limit"
    match = _STATUS.search(details)
    if match:
        return {"402": "balance", "401": "auth", "403": "auth", "429": "limit"}.get(
            match[1], "transport")
    if re.search(r"insufficient[_ ]balance|balance exhausted", details, re.I):
        return "balance"
    if re.search(r"(?:API|responses|model|upstream).*?(?:connection reset|stream disconnected|"
                 r"connection refused|readtimeout|connecttimeout|connection timed out)", details, re.I):
        return "transport"


def failure(p, reason, now, details="", *, probe=False):
    # Concurrent requests from the same outage must not compound the backoff.
    if p.get("state") == "disabled" or (not probe and p.get("state") in ("cooldown", "probing")):
        return
    same = p.get("reason") == reason
    count = p.get("failures", 0) + 1 if same else 1
    if reason == "transport" and not probe and now - p.get("last_failure", 0) > 60:
        count = 1
    p.update(reason=reason, last_failure=now, failures=count)
    if reason == "transport" and count < 3 and not probe:
        return
    delays = DELAYS[reason]
    after = cooldown._AFTER.search(details)
    delay = int(after[1]) if after and reason == "limit" else delays[min(count - 1, len(delays)-1)]
    if reason == "limit" and "limit" in p:
        p["target"] = min(p["limit"], max(1, p["target"] * 3 // 4))
    p.update(state="disabled" if reason == "auth" else "cooldown",
             until=None if reason == "auth" else now + max(1, delay))


def recovered(p, now):
    p.update(state="healthy", until=None, stable_since=now, last_step=now, failures=0, reason=None)
    if "limit" in p:
        p["effective"] = min(8, p["target"])


def ramp(p, now):
    if p.get("state") != "healthy" or "limit" not in p:
        return
    if now - p.get("stable_since", now) >= 300:
        p["target"] = min(p["limit"], p["target"] + 4)
        p["stable_since"] = now
    if now - p.get("last_step", p.get("stable_since", now)) >= 60:
        p["effective"] = min(p["target"], max(1, min(p["effective"] * 2, p["effective"] + 16)))
        p["last_step"] = now
