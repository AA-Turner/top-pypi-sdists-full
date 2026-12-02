"""GCP: `instance/preempted` turns `TRUE` when a Spot or preemptible VM is being reclaimed. Long-polled from
the last answer's ETag, so the notice arrives the moment it changes (GCP's default lead time is 0 s)."""

from __future__ import annotations

import threading
import time
from urllib.parse import quote

from ..cloud_notice import CloudName, CloudNotice, PreemptNotice

_HEADERS = {"Metadata-Flavor": "Google"}
#: How long one long poll waits for a change; on timeout GCP answers the current value.
LONG_POLL_SECONDS = 15
#: How much longer than the long poll the request itself may take before it is given up.
LONG_POLL_SLACK_SECONDS = 5.0
#: A plain read's timeout (every read until an ETag is known).
REQUEST_SECONDS = 2.0
#: The least time between two polls, so a metadata server that answers at once with an error is not spun on.
MIN_POLL_SECONDS = 1.0


class GcpNotice(CloudNotice):
    name = CloudName.GCP

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        #: The last answer's ETag. Until one is known every read is plain: a long poll with no ETag waits
        #: for a change from whatever the value is when it arrives, and would miss a flip just before.
        self._etag: str | None = None

    def _build_url(self, should_wait: bool) -> str:
        url = f"{self._base_url}/computeMetadata/v1/instance/preempted"
        if not should_wait or not self._etag:
            return url
        return f"{url}?wait_for_change=true&timeout_sec={LONG_POLL_SECONDS}&last_etag={quote(self._etag, safe='')}"

    def is_available(self, timeout: float) -> bool:
        return self._read("GET", self._build_url(should_wait=False), _HEADERS, timeout) is not None

    def wait_for_notice(self, stop: threading.Event) -> PreemptNotice | None:
        should_wait = self._etag is not None
        started = time.monotonic()
        timeout = LONG_POLL_SECONDS + LONG_POLL_SLACK_SECONDS if should_wait else REQUEST_SECONDS
        answer = self._request("GET", self._build_url(should_wait), _HEADERS, timeout)
        value, headers = answer if answer is not None else ("", {})
        self._etag = headers.get("etag") or self._etag
        if value.strip().upper() == "TRUE":
            return self.make_notice(None)  # GCP gives no end time; the VM stops within 30 s
        stop.wait(max(0.0, MIN_POLL_SECONDS - (time.monotonic() - started)))
        return None
