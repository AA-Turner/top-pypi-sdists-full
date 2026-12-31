"""Azure: Scheduled Events lists a `Preempt` event about 30 s before a Spot VM is evicted, `NotBefore` its
time, `Resources` the VMs it evicts. Read every 5 s and NEVER acknowledged: an acknowledgement starts the
eviction early and hides the event from the machine's other handlers."""

from __future__ import annotations

import json
import threading
from datetime import datetime
from email.utils import parsedate_to_datetime

from probe.generated.units import BYTES_PER_KIB

from ..cloud_notice import CloudName, CloudNotice, PreemptNotice, to_utc

_HEADERS = {"Metadata": "true"}
POLL_SECONDS = 5.0
#: The first Scheduled Events call on a VM can take a while to answer (Azure enables the service then).
REQUEST_SECONDS = 15.0
#: Reading this VM's name.
NAME_REQUEST_SECONDS = 2.0
#: Scheduled Events lists every event of the availability set: more than a short metadata answer.
SCHEDULED_EVENTS_MAX_BYTES = 64 * BYTES_PER_KIB
PREEMPT = "Preempt"


class AzureNotice(CloudNotice):
    name = CloudName.AZURE

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        #: This VM's name, which a `Preempt` event for it lists; None until it could be read.
        self._vm_name: str | None = None

    def is_available(self, timeout: float) -> bool:
        url = f"{self._base_url}/metadata/instance/compute/vmId?api-version=2021-02-01&format=text"
        return bool((self._read("GET", url, _HEADERS, timeout) or "").strip())

    def _read_vm_name(self) -> str | None:
        url = f"{self._base_url}/metadata/instance/compute/name?api-version=2021-02-01&format=text"
        return (self._read("GET", url, _HEADERS, NAME_REQUEST_SECONDS) or "").strip() or None

    def wait_for_notice(self, stop: threading.Event) -> PreemptNotice | None:
        if self._vm_name is None:
            self._vm_name = self._read_vm_name()  # asked again on every poll until it answers
        url = f"{self._base_url}/metadata/scheduledevents?api-version=2020-07-01"
        answer = self._read("GET", url, _HEADERS, REQUEST_SECONDS, max_bytes=SCHEDULED_EVENTS_MAX_BYTES)
        event = find_preempt(answer, self._vm_name)
        if event is not None:
            return self.make_notice(_read_not_before(event))
        stop.wait(POLL_SECONDS)
        return None


def find_preempt(answer: str | None, vm_name: str | None) -> dict | None:
    """The `Preempt` event for ``vm_name``, else None (always None while the name is unknown: a neighbour's
    eviction must never be taken for this VM's). Never raises."""
    if vm_name is None:
        return None
    try:
        document = json.loads(answer or "")
    except Exception:  # noqa: BLE001 -- any unreadable body is no notice
        return None
    events = document.get("Events") if isinstance(document, dict) else None
    if not isinstance(events, list):
        return None
    for event in events:
        if isinstance(event, dict) and event.get("EventType") == PREEMPT and _covers_vm(event, vm_name):
            return event
    return None


def _covers_vm(event: dict, vm_name: str) -> bool:
    """Whether the event evicts this VM: a neighbour's eviction in the same set is not this one's."""
    resources = event.get("Resources")
    if not isinstance(resources, list):
        return False
    return any(isinstance(resource, str) and resource.lower() == vm_name.lower() for resource in resources)


def _read_not_before(event: dict) -> datetime | None:
    """`NotBefore` (RFC 1123, e.g. `Mon, 19 Sep 2016 18:29:47 GMT`) in UTC, or None when empty or unreadable."""
    try:
        return to_utc(parsedate_to_datetime(str(event.get("NotBefore") or "")))
    except (TypeError, ValueError, IndexError, OverflowError):  # past year 9999 in UTC: still a notice
        return None
