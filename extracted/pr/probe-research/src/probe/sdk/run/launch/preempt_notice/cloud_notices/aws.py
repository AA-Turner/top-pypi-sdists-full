"""AWS: `spot/instance-action` answers 404 until a Spot stop or terminate is scheduled, then
`{"action": ..., "time": ...}` about 2 minutes ahead. Read under an IMDSv2 token every 5 s, or with no token
(IMDSv1) where the token never arrives (a container behind a hop limit of 1)."""

from __future__ import annotations

import json
import threading
import time
from datetime import datetime

from probe.foundation.compat.compat import fromisoformat
from ..cloud_notice import DETECT_BUDGET_SECONDS, CloudName, CloudNotice, PreemptNotice, to_utc

POLL_SECONDS = 5.0
REQUEST_SECONDS = 2.0
#: The token's life as asked for, and how often a new one is fetched (a 401 reads as "no notice").
_TOKEN_TTL_SECONDS = 21600
_TOKEN_REFRESH_SECONDS = 3600.0
#: The token's wait at detection: a first try's whole budget. Later tries get more (1 s, 2 s, 3 s), so a
#: token that never comes (a container behind a hop limit of 1) leaves time for the IMDSv1 ask.
_TOKEN_DETECT_SECONDS = DETECT_BUDGET_SECONDS
#: Kept back from the detection budget, so the answer is in before the detection stops waiting.
_ANSWER_MARGIN_SECONDS = 0.1
#: The scheduled actions a Spot notice carries; any other 200 is not a notice.
SPOT_ACTIONS = frozenset({"terminate", "stop", "hibernate"})


class AwsNotice(CloudNotice):
    name = CloudName.AWS

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._token: str | None = None
        self._token_at = 0.0
        #: No token came, but the instance answered without one: read every path that way.
        self._is_v1 = False

    def _fetch_token(self, timeout: float) -> str | None:
        token = self._read("PUT", f"{self._base_url}/latest/api/token",
                           {"X-aws-ec2-metadata-token-ttl-seconds": str(_TOKEN_TTL_SECONDS)}, timeout)
        token = (token or "").strip()
        if token:
            self._token, self._token_at = token, time.monotonic()
        return token or None

    def is_available(self, timeout: float) -> bool:
        started = time.monotonic()
        if self._fetch_token(min(timeout, _TOKEN_DETECT_SECONDS)) is not None:
            return True
        left = timeout - (time.monotonic() - started) - _ANSWER_MARGIN_SECONDS
        if left <= 0:
            return False
        instance_id = (self._read("GET", f"{self._base_url}/latest/meta-data/instance-id", {}, left) or "").strip()
        self._is_v1 = instance_id.startswith("i-")
        return self._is_v1

    def wait_for_notice(self, stop: threading.Event) -> PreemptNotice | None:
        headers = {}
        if not self._is_v1:
            if self._token is None or time.monotonic() - self._token_at > _TOKEN_REFRESH_SECONDS:
                self._fetch_token(REQUEST_SECONDS)  # a failed refresh keeps the old token (6 h life)
            if self._token:
                headers = {"X-aws-ec2-metadata-token": self._token}
        answer = self._read("GET", f"{self._base_url}/latest/meta-data/spot/instance-action", headers,
                            REQUEST_SECONDS)
        action = _read_action(answer)  # 404 (nothing scheduled) reads as None
        if action is not None:
            return self.make_notice(_read_time(action))
        stop.wait(POLL_SECONDS)
        return None


def _read_action(answer: str | None) -> dict | None:
    """The scheduled action, or None for anything that is not one (empty, HTML, bad JSON, another action)."""
    try:
        document = json.loads(answer or "")
    except Exception:  # noqa: BLE001 -- any unreadable body is no notice
        return None
    if isinstance(document, dict) and isinstance(document.get("action"), str) and document["action"] in SPOT_ACTIONS:
        return document
    return None


def _read_time(action: dict) -> datetime | None:
    """The scheduled `time` (UTC, ISO 8601), or None when the answer has none."""
    try:
        return to_utc(fromisoformat(str(action["time"])))
    except Exception:  # noqa: BLE001 -- a notice without a readable time (or one past year 9999 in UTC) is still a notice
        return None
