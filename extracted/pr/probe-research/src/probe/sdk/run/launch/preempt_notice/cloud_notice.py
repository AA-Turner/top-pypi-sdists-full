"""A cloud's preemption notice: the interface each cloud implements (`cloud_notices/`), the notice it
reads, and `pick_cloud_notice`, which asks every cloud's metadata server once and keeps the one that
answers."""

from __future__ import annotations

import threading
import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone

from probe.foundation.compat.compat import StrEnum
from probe.sdk.hardware.join_keys.cloud import MAX_BODY_BYTES, METADATA_HOST, request_metadata_with_headers

#: Where every cloud's metadata server answers: link-local, no DNS, never through a proxy.
METADATA_URL = f"http://{METADATA_HOST}"
#: How long the clouds together get to answer whether this machine is theirs, on the first try (on the
#: watcher's thread); later tries get more.
DETECT_BUDGET_SECONDS = 1.0
#: The one request every cloud reader makes, detection and polling alike: (method, url, headers, timeout
#: seconds, max_bytes=...) -> (body, response headers lowercased), or None on any failure.
MetadataRequester = Callable[..., "tuple[str, dict[str, str]] | None"]


def to_utc(when: datetime) -> datetime:
    """``when`` in UTC: a naive time is taken as UTC, any other offset converted."""
    return when.replace(tzinfo=timezone.utc) if when.tzinfo is None else when.astimezone(timezone.utc)


class CloudName(StrEnum):
    """The notice's `source` on the wire (`POST /v1/runs/{run}/interruptions`)."""

    GCP = "gcp"
    AWS = "aws"
    AZURE = "azure"


@dataclass(frozen=True)
class PreemptNotice:
    """The cloud said this machine will be reclaimed. ``ends_by``: when, if the cloud said."""

    source: CloudName
    noticed_at: datetime
    ends_by: datetime | None = None

    def to_body(self) -> dict:
        """The notice's fields of the route's body (the caller adds session and epoch)."""
        return {
            "source": str(self.source),
            "noticed_at": self.noticed_at.isoformat(),
            "ends_by": self.ends_by.isoformat() if self.ends_by is not None else None,
        }


class CloudNotice(ABC):
    """One cloud's preemption notice, read from its metadata server."""

    name: CloudName

    def __init__(self, base_url: str = METADATA_URL, request: MetadataRequester = request_metadata_with_headers) -> None:
        self._base_url = base_url.rstrip("/")
        self._request = request

    def _read(self, method: str, url: str, headers: dict, timeout: float, max_bytes: int = MAX_BODY_BYTES) -> str | None:
        """The answer's body through this reader's requester, or None on any failure."""
        answer = self._request(method, url, headers, timeout, max_bytes=max_bytes)
        return answer[0] if answer is not None else None

    @abstractmethod
    def is_available(self, timeout: float) -> bool:
        """Whether this cloud's metadata server answers here."""

    @abstractmethod
    def wait_for_notice(self, stop: threading.Event) -> PreemptNotice | None:
        """One poll: the notice once the cloud gives one, else None after at most one wait between
        polls (cut short by ``stop``). Never raises."""

    def make_notice(self, ends_by: datetime | None) -> PreemptNotice:
        return PreemptNotice(self.name, datetime.now(timezone.utc), ends_by)


def pick_cloud_notice(
    base_url: str = METADATA_URL,
    request: MetadataRequester = request_metadata_with_headers,
    budget: float = DETECT_BUDGET_SECONDS,
) -> CloudNotice | None:
    """The cloud whose metadata server answered within ``budget`` seconds (all asked at once), else
    None: off any cloud, there is nothing to watch."""
    from .cloud_notices import CLOUD_NOTICES

    candidates = [kind(base_url, request) for kind in CLOUD_NOTICES]
    answered: set[int] = set()

    def ask(index: int) -> None:
        try:
            if candidates[index].is_available(budget):
                answered.add(index)
        except Exception:  # noqa: BLE001 -- a cloud that cannot answer is not this machine's
            pass

    threads = [threading.Thread(target=ask, args=(index,), name="probe-preempt-detect", daemon=True)
               for index in range(len(candidates))]
    deadline = time.monotonic() + budget
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(max(0.0, deadline - time.monotonic()))
    return next((candidates[index] for index in range(len(candidates)) if index in answered), None)
