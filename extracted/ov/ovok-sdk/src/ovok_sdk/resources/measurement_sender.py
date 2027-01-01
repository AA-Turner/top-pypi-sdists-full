"""Sends observation bundles: one reading as a transaction, several as batches."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from math import inf
from typing import Any

from ovok_sdk.errors import (
    OvokConflictError,
    OvokError,
    OvokErrorDetails,
    error_for_status,
)
from ovok_sdk.http.request import RequestOptions

Bundle = dict[str, Any]
BundleEntry = dict[str, Any]
Execute = Callable[[Bundle], Bundle]
SendBatch = Callable[..., Bundle]
OnRequest = Callable[[], None]

MAX_CONDITIONAL_ENTRIES = 8
MAX_BUNDLE_BYTES = 900_000
PRECONDITION_FAILED = 412
MULTIPLE_MATCHES = "multiple-matches"
ACCOUNT_CHANGED = (
    "The signed-in account changed during the save; the rest was not sent."
)
OBSERVATION_LOCATION = re.compile(r"(?:^|/)(Observation/[^/]+)(?:/_history/[^/]+)?$")
EMPTY_BATCH = {"resourceType": "Bundle", "type": "batch", "entry": []}


def _ignore_request() -> None:
    return None


class _BundleError(Exception):
    def __init__(self, bundle: Bundle) -> None:
        self.bundle = bundle


class MeasurementSender:
    """Sends observation bundles for the account that owns them.

    Args:
        send_batch: Posts one `batch` or `transaction` Bundle with an `options` keyword and returns the response.
        current_owner_key: Returns the key of the account signed in now.
    """

    def __init__(
        self,
        send_batch: SendBatch,
        current_owner_key: Callable[[], str | None],
    ) -> None:
        self._send_batch = send_batch
        self._current_owner_key = current_owner_key

    def send_groups(
        self,
        groups: list[list[BundleEntry]],
        owner: str | None,
        *,
        options: RequestOptions | None = None,
        on_request: OnRequest = _ignore_request,
    ) -> Bundle:
        """Send readings: one as a transaction, several as batches, main Observations first.

        Args:
            groups: Each reading's entries, main Observation first.
            owner: Key of the account the readings belong to.
            options: Per-request options; `timeout` overrides the client's.
            on_request: Called before each HTTP request, to count it.

        Returns:
            The response Bundle.

        Raises:
            OvokError: The server refused an Observation, or the account changed.
        """
        if len(groups) == 1:
            bundle = {
                "resourceType": "Bundle",
                "type": "transaction",
                "entry": groups[0],
            }
            return self.send(bundle, owner, options=options, on_request=on_request)
        return self._send_readings(groups, owner, options, on_request)

    def send_packed(
        self, groups: list[list[BundleEntry]], owner: str | None, *, options: RequestOptions | None = None
    ) -> Bundle:
        """Send readings packed into as few requests as fit, one request after another.

        Args:
            groups: Each reading's entries, main Observation first.
            owner: Key of the account the readings belong to.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            One `batch-response` Bundle with every request's entries.

        Raises:
            OvokError: The server refused an Observation, or the account changed.
        """
        responses = [
            self.send_groups(request, owner, options=options)
            for request in pack_observation_groups(groups)
        ]
        return _batch_response(responses)

    def send(
        self,
        bundle: Bundle,
        owner: str | None,
        *,
        options: RequestOptions | None = None,
        on_request: OnRequest = _ignore_request,
    ) -> Bundle:
        """Send one Bundle, split when it is too large or has many conditional entries.

        A transaction the server refuses with 412, because its main Observation matched
        several saved copies, is sent again as batches.

        Args:
            bundle: The `transaction` or `batch` Bundle.
            owner: Key of the account that must stay signed in.
            options: Per-request options; `timeout` overrides the client's.
            on_request: Called before each HTTP request, to count it.

        Returns:
            The response Bundle.

        Raises:
            OvokError: The server refused an Observation, or the account changed.
        """
        try:
            return self._guarded(
                lambda execute: _execute_observation_bundle(bundle, execute), owner, options, on_request
            )
        except OvokError as error:
            is_transaction = bundle.get("type") == "transaction"
            if is_transaction and error.status == PRECONDITION_FAILED:
                return self._send_readings([bundle.get("entry", [])], owner, options, on_request)
            raise

    def _send_readings(
        self,
        groups: list[list[BundleEntry]],
        owner: str | None,
        options: RequestOptions | None,
        on_request: OnRequest,
    ) -> Bundle:
        return self._guarded(
            lambda execute: _execute_readings_batch(groups, execute), owner, options, on_request
        )

    def _guarded(
        self,
        run: Callable[[Execute], Bundle],
        owner: str | None,
        options: RequestOptions | None,
        on_request: OnRequest,
    ) -> Bundle:
        def execute(request: Bundle) -> Bundle:
            if owner != self._current_owner_key():
                raise OvokConflictError(OvokErrorDetails(ACCOUNT_CHANGED))
            on_request()
            return self._send_batch(request, options=options)

        try:
            return run(execute)
        except _BundleError as error:
            raise _save_error(error.bundle) from None


def pack_observation_groups(
    groups: list[list[BundleEntry]], max_entries: float = inf
) -> list[list[list[BundleEntry]]]:
    """Pack readings into as few requests as fit the size and entry limits.

    Each reading stays whole; a reading too big for one request is a request by itself.

    Args:
        groups: Each reading's entries.
        max_entries: Most entries per request.

    Returns:
        The requests, each a list of readings.
    """
    envelope = _json_size(EMPTY_BATCH)
    requests: list[list[list[BundleEntry]]] = []
    request: list[list[BundleEntry]] = []
    size = envelope
    entries = 0
    for group in groups:
        group_size = sum(_json_size(entry) + 1 for entry in group)
        too_big = size + group_size > MAX_BUNDLE_BYTES
        too_many = entries + len(group) > max_entries
        if request and (too_big or too_many):
            requests.append(request)
            request, size, entries = [], envelope, 0
        request.append(group)
        size += group_size
        entries += len(group)
    if request:
        requests.append(request)
    return requests


def _execute_readings_batch(
    groups: list[list[BundleEntry]], execute: Execute
) -> Bundle:
    mains_bundle = {**EMPTY_BATCH, "entry": [group[0] for group in groups if group]}
    mains = _execute_observation_bundle(mains_bundle, execute)
    members = []
    for index, group in enumerate(groups):
        placeholder = group[0].get("fullUrl") if group else None
        saved = created_observation_reference(mains, index)
        if placeholder and saved:
            members.extend(rewrite_references(group[1:], {placeholder: saved}))
    if not members:
        return mains
    rest = _execute_observation_bundle({**EMPTY_BATCH, "entry": members}, execute)
    return _batch_response([mains, rest])


def _execute_observation_bundle(bundle: Bundle, execute: Execute) -> Bundle:
    entries = bundle.get("entry", [])
    if bundle.get("type") == "transaction" and len(entries) > MAX_CONDITIONAL_ENTRIES:
        return _execute_root_first(bundle, execute)
    chunks = _split_bundle(bundle)
    if chunks:
        return _execute_chunks(bundle, chunks, execute)
    response = execute(bundle)
    response_entries = response.get("entry", [])
    if len(response_entries) != len(entries) or any(
        map(_is_failed_entry, response_entries)
    ):
        raise _BundleError(response)
    return response


def _is_failed_entry(entry: BundleEntry) -> bool:
    status = str(entry.get("response", {}).get("status", ""))
    issues = (entry.get("response", {}).get("outcome") or {}).get("issue", [])
    matched_copies = any(issue.get("code") == MULTIPLE_MATCHES for issue in issues)
    return status.startswith(("4", "5")) and not matched_copies


def created_observation_reference(bundle: Bundle, index: int) -> str | None:
    """Return where the server saved the Observation of a response entry.

    Args:
        bundle: The response Bundle.
        index: The entry's position.

    Returns:
        `Observation/<id>`, or None when the entry names no saved Observation.
    """
    entries = bundle.get("entry", [])
    entry = entries[index] if index < len(entries) else {}
    resource = entry.get("resource") or {}
    if resource.get("resourceType") == "Observation" and resource.get("id"):
        return f"Observation/{resource['id']}"
    location = str(entry.get("response", {}).get("location", "")).split("?", 1)[0]
    match = OBSERVATION_LOCATION.search(location)
    return match.group(1) if match else None


def rewrite_references(
    entries: list[BundleEntry], saved: dict[str, str]
) -> list[BundleEntry]:
    """Point the Observations' `hasMember` links at where their targets were saved.

    Args:
        entries: The entries to rewrite.
        saved: Saved reference by placeholder `fullUrl`.

    Returns:
        The rewritten entries.
    """
    return [_rewritten(entry, saved) for entry in entries] if saved else entries


def _save_error(bundle: Bundle) -> OvokError:
    refused = next(
        (
            entry.get("response", {}).get("status")
            for entry in bundle.get("entry", [])
            if _is_failed_entry(entry)
        ),
        None,
    )
    if refused:
        message = f"The server refused an observation of the reading: {refused}."
        status = int(str(refused).split(" ", 1)[0])
    else:
        message = "The server's response left out an observation of the reading."
        status = None
    return error_for_status(OvokErrorDetails(message, status=status))


def _execute_root_first(bundle: Bundle, execute: Execute) -> Bundle:
    entries = bundle["entry"]
    root = entries[0].get("fullUrl")
    first = _execute_observation_bundle({**bundle, "entry": entries[:1]}, execute)
    saved = created_observation_reference(first, 0) if root else None
    rest = rewrite_references(entries[1:], {root: saved} if saved else {})
    others = _execute_observation_bundle(
        {**bundle, "type": "batch", "entry": rest}, execute
    )
    return _batch_response([first, others])


def _execute_chunks(
    bundle: Bundle, chunks: list[list[BundleEntry]], execute: Execute
) -> Bundle:
    saved: dict[str, str] = {}
    responses = []
    for chunk in chunks:
        request = {**bundle, "entry": rewrite_references(chunk, saved)}
        response = _execute_observation_bundle(request, execute)
        for index, entry in enumerate(chunk):
            reference = created_observation_reference(response, index)
            if entry.get("fullUrl") and reference:
                saved[entry["fullUrl"]] = reference
        responses.append(response)
    return _batch_response(responses)


def _split_bundle(bundle: Bundle) -> list[list[BundleEntry]] | None:
    entries = bundle.get("entry", [])
    if len(entries) <= 1 or _json_size(bundle) <= MAX_BUNDLE_BYTES:
        return None
    chunks: list[list[BundleEntry]] = []
    current: list[BundleEntry] = []
    for entry in entries:
        candidate = [*current, entry]
        if current and _json_size({**bundle, "entry": candidate}) > MAX_BUNDLE_BYTES:
            chunks.append(current)
            current = [entry]
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


def _rewritten(entry: BundleEntry, saved: dict[str, str]) -> BundleEntry:
    resource = entry.get("resource")
    if (
        resource is None
        or resource.get("resourceType") != "Observation"
        or not resource.get("hasMember")
    ):
        return entry
    members = [
        {**member, "reference": saved[member.get("reference")]}
        if member.get("reference") in saved
        else member
        for member in resource["hasMember"]
    ]
    return {**entry, "resource": {**resource, "hasMember": members}}


def _batch_response(responses: list[Bundle]) -> Bundle:
    entries = [entry for response in responses for entry in response.get("entry", [])]
    return {"resourceType": "Bundle", "type": "batch-response", "entry": entries}


def _json_size(value: Any) -> int:
    serialized = json.dumps(value, separators=(",", ":"), ensure_ascii=False)
    return len(serialized.encode("utf-16-le", errors="surrogatepass")) // 2
