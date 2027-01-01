"""Measurement building, saving through the outbox, and latest-value reads."""

from __future__ import annotations

import warnings
from collections.abc import Callable
from typing import Any
from urllib.parse import urlsplit

from ovok_sdk.auth.user_session import UserSession
from ovok_sdk.clock import epoch_ms
from ovok_sdk.config import OvokSettings, _stay_unsubscribed
from ovok_sdk.errors import OvokErrorDetails, OvokValidationError
from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.http.url import QueryParams, path_segment, to_query_string
from ovok_sdk.outbox.drafts import OutboxDraft, drafts_for
from ovok_sdk.outbox.handovers import GUEST_OWNER_KEY, GUEST_SUBJECT, held_owner_key
from ovok_sdk.outbox.models import FlushReport
from ovok_sdk.outbox.resource import LegacyQueue, OutboxResource, OutboxSettings
from ovok_sdk.resources.fhir import FhirResource
from ovok_sdk.resources.measurement_builder import (
    MeasurementTypeKey,
    build_observations,
    codes_for_types,
)
from ovok_sdk.resources.measurement_entries import entries_for
from ovok_sdk.resources.measurement_sender import MeasurementSender

Resource = dict[str, Any]
BundleEntry = dict[str, Any]
Bundle = dict[str, Any]

NO_PROFILE = "No user is signed in; name the patient instead."
NO_ACCOUNT_TO_HOLD = "No user is signed in; readings are held per account."
NOTHING_TO_HOLD = "The reading has no observations to hold."
OFFLINE_QUEUE_DEPRECATED = "measurements.offline_queue is deprecated; use ovok.outbox."

LASTN_PATH = "fhir/Observation/$lastn"


def offline_measurement_storage_key(tenant_code: str, base_url: str) -> str:
    """Return the storage key of the old offline measurement queue for one tenant and API.

    The outbox moves a queue it finds under this key into its store once.

    Args:
        tenant_code: The tenant code.
        base_url: The API base URL; its origin and path are part of the key.

    Returns:
        The storage key.
    """
    parsed = urlsplit(base_url)
    path = parsed.path.rstrip("/")
    origin = _url_origin(parsed)
    return f"ovok:{tenant_code}:{origin}{path}:offline-measurements"


def _url_origin(parsed: Any) -> str:
    scheme = parsed.scheme.lower()
    host = parsed.hostname or ""
    if ":" in host:
        host = f"[{host}]"
    port = parsed.port
    default_port = 443 if scheme == "https" else 80 if scheme == "http" else None
    port_suffix = f":{port}" if port is not None and port != default_port else ""
    return f"{scheme}://{host.lower()}{port_suffix}"


class MeasurementsResource:
    """Builds, saves and reads measurements as FHIR Observations.

    Created by `Ovok`; access it as `ovok.measurements`. Saves go through the outbox
    (`ovok.outbox`), so a reading survives a dropped connection and is sent in the background.

    Examples:
        ```python
        result = ovok.measurements.save({
            "measurement": {
                "measurement_type_key": "blood-pressure",
                "systolic": 120,
                "diastolic": 80,
            },
        })
        ```
    """

    def __init__(
        self,
        http: HttpClient,
        fhir: FhirResource,
        session: UserSession | None,
        settings: OvokSettings,
    ) -> None:
        self._http = http
        self._session = session
        self._machine_client_id = (
            None
            if settings.machine_client is None
            else settings.machine_client.client_id
        )
        self._sender = MeasurementSender(fhir.batch, self._current_owner_key)
        self.outbox = OutboxResource(
            OutboxSettings(
                store=settings.outbox_store,
                transport=self._send_for_outbox,
                owner_key=self._current_owner_key,
                signed_in_profile=self._profile_reference,
                on_session_change=self._on_session_change,
                connectivity=settings.connectivity,
                lifecycle=settings.lifecycle,
                request_budget=settings.outbox_request_budget,
                now=epoch_ms,
                legacy_queue=LegacyQueue(
                    settings.storage,
                    offline_measurement_storage_key(settings.tenant_code, settings.base_url),
                ),
            )
        )
        self.offline_queue = OfflineMeasurementQueueApi(self.outbox)

    def build(self, params: Resource) -> list[Resource]:
        """Build the Observations for a reading without saving them.

        Args:
            params: As for `build_observations`, plus an optional `patient_id`. Without
                `patient_id` the subject is the signed-in user, or `Patient/guest` while a
                user client has nobody signed in.

        Returns:
            The Observations, main one first.

        Raises:
            OvokValidationError: No patient is named and no account can be the subject, or the
                reading is invalid.
        """
        patient_id = params.get("patient_id", params.get("patientId"))
        if patient_id:
            subject = f"Patient/{patient_id}"
        elif self._current_owner_key() == GUEST_OWNER_KEY:
            subject = GUEST_SUBJECT
        else:
            subject = self._profile_reference()
        return build_observations(params, subject)

    def save(self, params: Resource, options: Resource | None = None) -> Resource:
        """Build and save a reading.

        Args:
            params: The reading, as for `build`.
            options: As for `save_observations`.

        Returns:
            As for `save_observations`.
        """
        return self.save_observations(self.build(params), options)

    def save_observations(
        self, observations: list[Resource], options: Resource | None = None
    ) -> Resource:
        """Save one reading's Observations through the outbox, created once however often it is sent.

        Later Observations are linked to the first with `hasMember`, and the reading's group
        to every other. A series is written over by its identifier, and a recording of several
        segments goes up one segment at a time. A reading that cannot go now waits in the
        outbox; while a user client has nobody signed in, it waits for the guest until
        `outbox.adopt`. A transaction refused with 412, because the main Observation matched
        several saved copies, is sent again as batches.

        Args:
            observations: Observations to save, main one first.
            options: `replace` overwrites earlier readings with the same device-reading
                identifier; `identifier_systems` adds identifier systems that mark a reading;
                `request_options` is a `RequestOptions` for every request the save sends.

        Returns:
            `{"status": "saved", "response": bundle}` or `{"status": "queued", "queue_id": id}`.

        Raises:
            OvokError: The server refused the reading, which then waits in the outbox as
                rejected; without an account to queue for, any error of the save.
        """
        save_options = options or {}
        owner_key = self._current_owner_key()
        if not observations or owner_key is None:
            return self._save_directly(observations, save_options, owner_key)

        drafts = drafts_for(observations, save_options, owner_key, epoch_ms())
        report = self._send_through_outbox(owner_key, drafts, _request_options_of(options))
        queue_id = drafts[-1].id
        response = report.responses.get(queue_id)
        is_saved = response is not None and all(draft.id in report.responses for draft in drafts)
        if is_saved:
            return {"status": "saved", "response": response}
        return {"status": "queued", "queue_id": queue_id}

    def save_observation_groups(
        self, groups: list[list[Resource]], options: Resource | None = None
    ) -> Bundle:
        """Save many readings, each main Observation first, in as few requests as fit.

        Readings the server accepts are in the response; the rest wait in the outbox. A request
        holding one reading is a transaction. A request holding several is two batches, main
        Observations first: if it fails, some readings may be saved and others not, and saving
        them again is safe.

        Args:
            groups: One list of Observations per reading; empty lists are skipped.
            options: As for `save_observations`.

        Returns:
            A `batch-response` Bundle with the entries of every reading saved.

        Raises:
            OvokError: The server refused one of these readings.
        """
        readings = [group for group in groups if group]
        owner_key = self._current_owner_key()
        if owner_key is None:
            return self._send_packed_directly(readings, options)

        drafts = _group_drafts(readings, options, owner_key)
        report = self._send_through_outbox(owner_key, drafts, _request_options_of(options))
        responses = [report.responses[draft.id] for draft in drafts if draft.id in report.responses]
        unique = {id(response): response for response in responses}.values()
        entries = [entry for response in unique for entry in response.get("entry", [])]
        return {"resourceType": "Bundle", "type": "batch-response", "entry": entries}

    def enqueue_observation_groups(
        self, groups: list[list[Resource]], options: Resource | None = None
    ) -> list[str]:
        """Store many readings in the outbox and return their item IDs, without sending them.

        For a bulk import, such as a health-data backfill: the readings are stored once it
        returns, and the outbox sends them in the background about a second later. A reading
        the server refuses waits in the outbox as rejected. With no account to queue for,
        neither a user client nor a machine client, the readings are sent at once and no IDs
        are returned.

        Args:
            groups: One list of Observations per reading; empty lists are skipped.
            options: As for `save_observations`.

        Returns:
            The readings' item IDs, as `ovok.outbox.items()` lists them; empty when they were
            sent at once.

        Raises:
            OvokError: The server refused readings sent at once.
        """
        readings = [group for group in groups if group]
        owner_key = self._current_owner_key()
        if owner_key is None:
            self._send_packed_directly(readings, options)
            return []

        drafts = _group_drafts(readings, options, owner_key)
        self.outbox._enqueue(owner_key, drafts)
        return [draft.id for draft in drafts]

    def hold(self, params: Resource, options: Resource | None = None) -> Resource:
        """Build a reading and keep it on the device until `outbox.assign` names the patient.

        Args:
            params: The reading, as for `build_observations`; its subject is a placeholder.
            options: As for `save_observations`.

        Returns:
            `{"status": "queued", "queue_id": id}`.

        Raises:
            OvokValidationError: Nobody is signed in, or the reading has no value.
        """
        return self.hold_observations(build_observations(params, GUEST_SUBJECT), options)

    def hold_observations(
        self, observations: list[Resource], options: Resource | None = None
    ) -> Resource:
        """Keep one reading for the signed-in account until `outbox.assign` names the patient.

        The Observations should name `Patient/guest` as their subject, as `hold` builds them.
        A held reading is never sent before it is assigned.

        Args:
            observations: The reading's Observations, main one first.
            options: As for `save_observations`.

        Returns:
            `{"status": "queued", "queue_id": id}`.

        Raises:
            OvokValidationError: Nobody is signed in, or there are no Observations.
        """
        owner_key = self._current_owner_key()
        if owner_key is None or owner_key == GUEST_OWNER_KEY:
            raise OvokValidationError(OvokErrorDetails(NO_ACCOUNT_TO_HOLD))
        if not observations:
            raise OvokValidationError(OvokErrorDetails(NOTHING_TO_HOLD))
        held_owner = held_owner_key(owner_key)
        drafts = drafts_for(observations, options or {}, held_owner, epoch_ms())
        self.outbox._enqueue(held_owner, drafts)
        return {"status": "queued", "queue_id": drafts[-1].id}

    def latest(self, params: Resource, *, options: RequestOptions | None = None) -> Bundle:
        """Read the latest Observation per code with FHIR `$lastn`.

        Args:
            params: `me=True` for the signed-in user or `patient_id`; optional `codes`
                (comma-separated, see `codes_for`) and `date` (lower bound).
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A searchset Bundle.

        Raises:
            OvokValidationError: Neither a signed-in user nor `patient_id` is available.
        """
        if params.get("me"):
            session = None if self._session is None else self._session.current()
            if session is None:
                raise OvokValidationError(OvokErrorDetails("No user is signed in."))
            patient_id = session.profile.reference.split("/", 1)[-1]
        else:
            patient_id = params.get("patient_id", params.get("patientId"))
            if not patient_id:
                raise OvokValidationError(
                    OvokErrorDetails("patient_id is required when me is false.")
                )
        query: dict[str, Any] = {
            "max": 1,
            "code": params.get("codes"),
            "patient": f"Patient/{patient_id}",
        }
        if params.get("date"):
            query["date"] = f"ge{params['date']}"
        return self._http.get(f"{LASTN_PATH}{to_query_string(query)}", options=options)

    def lastn(self, patient_id: str, query: QueryParams, *, options: RequestOptions | None = None) -> Bundle:
        """Read a patient's last Observations per code with FHIR `$lastn`.

        Args:
            patient_id: The Patient's ID.
            query: `code` (comma-separated, see `codes_for`), optional `max` per code, and any
                other `$lastn` search parameter.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A searchset Bundle.
        """
        lastn_query = to_query_string({**query, "patient": f"Patient/{patient_id}"})
        return self._http.get(f"{LASTN_PATH}{lastn_query}", options=options)

    def last_for_patient(
        self, patient_id: str, query: QueryParams, *, options: RequestOptions | None = None
    ) -> Bundle:
        """Read a patient's last Observations through Ovok's patient route.

        Args:
            patient_id: The Patient's ID.
            query: Query parameters for the route.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The route's Bundle.
        """
        path = f"patient/{path_segment(patient_id)}/observation{to_query_string(query)}"
        return self._http.get(path, options=options)

    def codes_for(
        self,
        types: list[MeasurementTypeKey | str] | tuple[MeasurementTypeKey | str, ...],
    ) -> str:
        """Return the codes readings of the types are saved under, for a `code` search.

        Args:
            types: Measurement types; unknown ones are skipped.

        Returns:
            Comma-separated, de-duplicated codes, the reading group codes included.
        """
        return codes_for_types(types)

    def _current_owner_key(self) -> str | None:
        session = None if self._session is None else self._session.current()
        if session is not None:
            return f"user:{session.project.reference}|{session.profile.reference}"
        if self._session is not None:
            return GUEST_OWNER_KEY
        return None if self._machine_client_id is None else f"machine:{self._machine_client_id}"

    def _profile_reference(self) -> str:
        session = None if self._session is None else self._session.current()
        if session is None:
            raise OvokValidationError(OvokErrorDetails(NO_PROFILE))
        return session.profile.reference

    def _on_session_change(self, callback: Callable[[], None]) -> Callable[[], None]:
        if self._session is None:
            return _stay_unsubscribed
        return self._session.on_change(lambda _session: callback())

    def _send_for_outbox(
        self,
        groups: list[list[BundleEntry]],
        owner_key: str,
        options: RequestOptions | None,
        count_request: Callable[[], None],
    ) -> Bundle:
        return self._sender.send_groups(groups, owner_key, options=options, on_request=count_request)

    def _save_directly(self, observations: list[Resource], options: Resource, owner_key: str | None) -> Resource:
        bundle = {"resourceType": "Bundle", "type": "transaction", "entry": entries_for(observations, options)}
        response = self._sender.send(bundle, owner_key, options=_request_options_of(options))
        return {"status": "saved", "response": response}

    def _send_packed_directly(self, readings: list[list[Resource]], options: Resource | None) -> Bundle:
        entries = [entries_for(group, options or {}) for group in readings]
        return self._sender.send_packed(entries, None, options=_request_options_of(options))

    def _send_through_outbox(
        self, owner_key: str, drafts: list[OutboxDraft], options: RequestOptions | None
    ) -> FlushReport:
        self.outbox._enqueue(owner_key, drafts)
        report = self.outbox._flush_report(options)
        refusal = next((report.errors[draft.id] for draft in drafts if draft.id in report.errors), None)
        if refusal is not None:
            raise refusal
        return report


class OfflineMeasurementQueueApi:
    """The old offline queue's controls, answered by the outbox; access it as `ovok.measurements.offline_queue`.

    Deprecated: use `ovok.outbox`.

    Args:
        outbox: The outbox that holds the queue now.
    """

    def __init__(self, outbox: OutboxResource) -> None:
        self._outbox = outbox

    def flush(
        self,
        *,
        include_exhausted: bool = False,
        reset_exhausted: bool = False,
        options: RequestOptions | None = None,
    ) -> Resource:
        """Send the signed-in account's due readings now.

        Deprecated: use `ovok.outbox.flush`, and `ovok.outbox.resend` for refused readings.

        Args:
            include_exhausted: Resend refused readings first.
            reset_exhausted: Resend refused readings first.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            Counts (`attempted`, `saved`, `queued`, `exhausted`), the `responses` of the
            readings sent and the `failures` of those still waiting, by item ID.
        """
        warnings.warn(OFFLINE_QUEUE_DEPRECATED, DeprecationWarning, stacklevel=2)
        if include_exhausted or reset_exhausted:
            self._outbox.resend()
        report = self._outbox._flush_report(options)
        items = self._outbox.items()
        return {
            "attempted": report.attempted,
            "saved": report.sent,
            "queued": sum(1 for item in items if item.state == "pending"),
            "exhausted": sum(1 for item in items if item.state == "rejected"),
            "responses": report.responses,
            "failures": {item.id: item.last_failure for item in items if item.last_failure is not None},
        }


def _group_drafts(readings: list[list[Resource]], options: Resource | None, owner_key: str) -> list[OutboxDraft]:
    now = epoch_ms()
    return [draft for group in readings for draft in drafts_for(group, options or {}, owner_key, now)]


def _request_options_of(options: Resource | None) -> RequestOptions | None:
    return None if options is None else options.get("request_options")
