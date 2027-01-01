"""The `ovok.slim` namespace: Ovok's compact care-facility API for patients, devices and alerts."""

from __future__ import annotations

from collections.abc import Mapping
from concurrent.futures import Future
from functools import partial
from threading import Lock
from typing import Any

from ovok_sdk.auth.user_session import UserSession
from ovok_sdk.errors import OvokErrorDetails, OvokValidationError
from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import HttpRequest, RequestOptions
from ovok_sdk.http.url import QueryParams, path_segment, to_query_string, to_search_query
from ovok_sdk.paging import Page, numbered_pages, numbered_route_pages

JsonObject = Mapping[str, Any]

SLIM_PATH = "v1/slim"
SLIM_V2_PATH = "v2/slim"
NOTIFICATIONS_PATH = f"{SLIM_PATH}/notifications"
RECENT_NOTIFICATIONS_PATH = f"{NOTIFICATIONS_PATH}/recent"
THRESHOLD_V2_PATH = f"{SLIM_V2_PATH}/threshold"
PROJECT_PATH = f"{SLIM_PATH}/project"


class LiveReads:
    """Shares identical reads while they are in flight.

    Args:
        http: The client the reads go through.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http
        self._in_flight: dict[str, Future[Any]] = {}
        self._lock = Lock()

    def clear(self) -> None:
        """Forget the reads in flight, so the next read sends a new request."""
        with self._lock:
            self._in_flight.clear()

    def get(self, path: str, *, options: RequestOptions | None = None) -> Any:
        """Read a path, joining an identical read already in flight unless `options` sets a timeout.

        Args:
            path: The path to read, including its query.
            options: Per-request options; a read with its own timeout is sent on its own.

        Returns:
            The response body.
        """
        if options and options.timeout:
            return self._http.get(path, options=options)
        with self._lock:
            future = self._in_flight.get(path)
            owns_request = future is None
            if future is None:
                future = Future()
                self._in_flight[path] = future

        if not owns_request:
            return future.result()

        try:
            result = self._http.get(path)
            future.set_result(result)
            return result
        except BaseException as error:
            future.set_exception(error)
            raise
        finally:
            with self._lock:
                if self._in_flight.get(path) is future:
                    del self._in_flight[path]


class SlimPatientsResource:
    """Slim patients.

    Access it as `ovok.slim.patients`; thresholds are under `ovok.slim.patients.thresholds`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http
        self.thresholds = SlimPatientThresholdsResource(http)

    def list(self, params: QueryParams | None = None, *, options: RequestOptions | None = None) -> Page[Any]:
        """List patients.

        Args:
            params: Query parameters, such as `page` and `count`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A `Page` of items; `page` in `params` is the first page loaded (0-based).
        """
        return numbered_route_pages(partial(self._http.get, options=options), f"{SLIM_PATH}/patient", params or {})

    def retrieve(self, patient_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read one patient.

        Args:
            patient_id: The patient's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The patient.
        """
        return self._http.get(_item_path(f"{SLIM_PATH}/patient", patient_id), options=options)

    def create(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Create a patient.

        Args:
            body: The patient as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The created patient.
        """
        return self._http.post(f"{SLIM_PATH}/patient", body, options=options)

    def update(self, patient_id: str, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Replace a patient.

        Args:
            patient_id: The patient's ID.
            body: The patient as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated patient.
        """
        return self._http.put(_item_path(f"{SLIM_PATH}/patient", patient_id), body, options=options)

    def delete(self, patient_id: str, *, options: RequestOptions | None = None) -> None:
        """Delete a patient.

        Args:
            patient_id: The patient's ID.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.delete(_item_path(f"{SLIM_PATH}/patient", patient_id), options=options)

    def everything(self, patient_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read everything recorded for a patient (`$everything`).

        Args:
            patient_id: The patient's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The patient's records as the API returns them.
        """
        patient_path = _item_path(f"{SLIM_PATH}/patient", patient_id)
        return self._http.get(f"{patient_path}/$everything", options=options)

    def current_vitals(self, patient_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read a patient's current vital signs.

        Args:
            patient_id: The patient's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The current vitals as the API returns them.
        """
        patient_path = _item_path(f"{SLIM_PATH}/patient", patient_id)
        return self._http.get(f"{patient_path}/current-vitals", options=options)


class SlimPatientThresholdsResource:
    """A patient's alert thresholds.

    Access it as `ovok.slim.patients.thresholds`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def retrieve(self, patient_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read a patient's thresholds.

        Args:
            patient_id: The patient's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The thresholds.
        """
        return self._http.get(_item_path(f"{THRESHOLD_V2_PATH}/patient", patient_id), options=options)

    def update(self, patient_id: str, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Replace a patient's thresholds; the write is never retried.

        Args:
            patient_id: The patient's ID.
            body: The thresholds as the route takes them.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated thresholds.
        """
        request = _request("PUT", _item_path(f"{THRESHOLD_V2_PATH}/patient", patient_id), body, idempotent=False)
        return self._http.send(request, options=options)


class SlimDevicesResource:
    """Slim devices, their live state and telemetry.

    Access it as `ovok.slim.devices`. Identical concurrent live and telemetry reads share
    one request; signing in or out drops reads in flight.
    """

    MIN_LIVE_COUNT = 1
    MAX_LIVE_COUNT = 100

    def __init__(self, http: HttpClient, session: UserSession | None = None) -> None:
        self._http = http
        self._live_reads = LiveReads(http)
        if session is not None:
            session.on_change(lambda _session: self._live_reads.clear())

    def list(self, params: QueryParams | None = None, *, options: RequestOptions | None = None) -> Page[Any]:
        """List devices.

        Args:
            params: Query parameters, such as `page` and `count`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A `Page` of items; `page` in `params` is the first page loaded (0-based).
        """
        return numbered_route_pages(partial(self._http.get, options=options), f"{SLIM_PATH}/device", params or {})

    def retrieve(self, device_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read one device.

        Args:
            device_id: The device's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The device.
        """
        return self._http.get(_item_path(f"{SLIM_PATH}/device", device_id), options=options)

    def create(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Create a device.

        Args:
            body: The device as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The created device.
        """
        return self._http.post(f"{SLIM_PATH}/device", body, options=options)

    def update(self, device_id: str, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Replace a device.

        Args:
            device_id: The device's ID.
            body: The device as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated device.
        """
        return self._http.put(_item_path(f"{SLIM_PATH}/device", device_id), body, options=options)

    def delete(self, device_id: str, *, options: RequestOptions | None = None) -> None:
        """Delete a device.

        Args:
            device_id: The device's ID.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.delete(_item_path(f"{SLIM_PATH}/device", device_id), options=options)

    def assign_to_project(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Assign devices to a project.

        Args:
            body: The assignment as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response.
        """
        return self._http.put(f"{SLIM_PATH}/device/assign/project", body, options=options)

    def live(self, params: QueryParams | None = None, *, options: RequestOptions | None = None) -> Page[Any]:
        """List devices with their live state.

        Args:
            params: Query parameters; `count` must be an integer from 1 to 100.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A `Page` of live device rows.

        Raises:
            OvokValidationError: `count` is out of range.
        """
        query = params or {}
        self._require_live_count(query)
        return numbered_route_pages(
            partial(self._live_reads.get, options=options),
            f"{SLIM_PATH}/device/live",
            query,
        )

    def live_telemetry(self, params: QueryParams | None = None, *, options: RequestOptions | None = None) -> Any:
        """Read live telemetry for a page of devices, keyed by device.

        Args:
            params: Query parameters; `count` must be an integer from 1 to 100.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The telemetry as the API returns it.

        Raises:
            OvokValidationError: `count` is out of range.
        """
        query = params or {}
        self._require_live_count(query)
        return self._live_reads.get(f"{SLIM_PATH}/device/live/telemetry{to_query_string(query)}", options=options)

    def telemetry(self, device_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read one device's telemetry.

        Args:
            device_id: The device's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The telemetry as the API returns it.
        """
        return self._live_reads.get(_item_path(f"{SLIM_PATH}/telemetry", device_id), options=options)

    def effective_observation_ids(self, device_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read the observation IDs behind a device's effective values.

        Args:
            device_id: The device's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The observation IDs as the API returns them.
        """
        telemetry_path = _item_path(f"{SLIM_PATH}/telemetry", device_id)
        return self._http.get(f"{telemetry_path}/effectiveIds", options=options)

    def effective_observation_ids_by_device(self, *, options: RequestOptions | None = None) -> Any:
        """Read the effective observation IDs of every device.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The observation IDs keyed by device.
        """
        return self._http.get(f"{SLIM_PATH}/telemetry/effectiveIds", options=options)

    def last_observation_ids(self, device_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read the IDs of a device's last observations.

        Args:
            device_id: The device's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The observation IDs as the API returns them.
        """
        telemetry_path = _item_path(f"{SLIM_PATH}/telemetry", device_id)
        return self._http.get(f"{telemetry_path}/lastIds", options=options)

    def last_observation_ids_by_device(self, *, options: RequestOptions | None = None) -> Any:
        """Read the last observation IDs of every device.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The observation IDs keyed by device.
        """
        return self._http.get(f"{SLIM_PATH}/telemetry/lastIds", options=options)

    def _require_live_count(self, params: Mapping[str, Any]) -> None:
        count = params.get("count")
        if count is None:
            return
        if type(count) is int and self.MIN_LIVE_COUNT <= count <= self.MAX_LIVE_COUNT:
            return
        raise OvokValidationError(
            OvokErrorDetails(
                f"count must be an integer from {self.MIN_LIVE_COUNT} to {self.MAX_LIVE_COUNT}."
            )
        )


class SlimNotificationsResource:
    """Alert notifications.

    Access it as `ovok.slim.notifications`; notes are under `.notes`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http
        self.notes = SlimNotificationNotesResource(http)

    def list(self, params: QueryParams | None = None, *, options: RequestOptions | None = None) -> Any:
        """List notifications.

        Args:
            params: Query parameters the route takes.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The notifications as the API returns them.
        """
        return self._http.get(f"{NOTIFICATIONS_PATH}{to_query_string(params or {})}", options=options)

    def recent(self, params: QueryParams | None = None, *, options: RequestOptions | None = None) -> Any:
        """List recent notifications.

        Args:
            params: Query parameters the route takes.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The notifications as the API returns them.
        """
        return self._http.get(f"{RECENT_NOTIFICATIONS_PATH}{to_query_string(params or {})}", options=options)


class SlimNotificationNotesResource:
    """Notes on notifications.

    Access it as `ovok.slim.notifications.notes`.
    """

    TARGET_SEGMENTS = {
        "oob": "oob",
        "alarm": "alarms",
        "medical": "medical",
        "alert": "raw-alerts",
    }

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, kind: str, target_id: str, *, options: RequestOptions | None = None) -> Any:
        """List the notes on a notification.

        Args:
            kind: The notification kind: "oob", "alarm", "medical" or "alert".
            target_id: The notification's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The notes as the API returns them.

        Raises:
            KeyError: `kind` is not one of the four kinds.
        """
        segment = self.TARGET_SEGMENTS[kind]
        target = path_segment(target_id)
        return self._http.get(f"{NOTIFICATIONS_PATH}/{segment}/{target}/notes", options=options)

    def create(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Create a note.

        Args:
            body: The note as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The created note.
        """
        return self._http.post(f"{NOTIFICATIONS_PATH}/notes", body, options=options)

    def update(self, note_id: str, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Replace a note.

        Args:
            note_id: The note's ID.
            body: The note as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated note.
        """
        return self._http.put(_item_path(f"{NOTIFICATIONS_PATH}/notes", note_id), body, options=options)

    def patch(self, note_id: str, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Update part of a note.

        Args:
            note_id: The note's ID.
            body: The fields to change.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated note.
        """
        return self._http.patch(_item_path(f"{NOTIFICATIONS_PATH}/notes", note_id), body, options=options)

    def delete(self, note_id: str, *, options: RequestOptions | None = None) -> None:
        """Delete a note.

        Args:
            note_id: The note's ID.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.delete(_item_path(f"{NOTIFICATIONS_PATH}/notes", note_id), options=options)


class SlimThresholdsResource:
    """The project's alert thresholds.

    Access it as `ovok.slim.thresholds`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def retrieve(self, *, options: RequestOptions | None = None) -> Any:
        """Read the project's thresholds.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The thresholds.
        """
        return self._http.get(THRESHOLD_V2_PATH, options=options)

    def update(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Replace the project's thresholds; the write is never retried.

        Args:
            body: The thresholds as the route takes them.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated thresholds.
        """
        return self._http.send(_request("PUT", THRESHOLD_V2_PATH, body, idempotent=False), options=options)


class SlimTrendsResource:
    """Vital-sign trends.

    Access it as `ovok.slim.trends`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def graphs(self, params: QueryParams, *, options: RequestOptions | None = None) -> Any:
        """Read trend graphs.

        Args:
            params: `patientId`, `startDate`, `endDate` and one or more `graphType`, such as
                `heartRate` or `sleepEpisodes`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The graph data.
        """
        return self._http.get(f"{SLIM_PATH}/trends/graphs{to_query_string(params)}", options=options)


class SlimSleepResource:
    """Sleep statistics.

    Access it as `ovok.slim.sleep`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def statistics(self, params: QueryParams, *, options: RequestOptions | None = None) -> Any:
        """Read sleep statistics.

        Args:
            params: Query parameters the route takes.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The statistics.
        """
        return self._http.get(f"{SLIM_PATH}/sleep/statistics{to_query_string(params)}", options=options)


class SlimLocationsResource:
    """Locations, such as rooms and beds.

    Access it as `ovok.slim.locations`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, params: QueryParams | None = None, *, options: RequestOptions | None = None) -> Page[Any]:
        """List locations.

        Args:
            params: Query parameters, such as `page` and `count`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A `Page` of items; `page` in `params` is the first page loaded (0-based).
        """
        return numbered_route_pages(partial(self._http.get, options=options), f"{SLIM_PATH}/location", params or {})

    def retrieve(self, location_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read one location.

        Args:
            location_id: The location's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The location.
        """
        return self._http.get(_item_path(f"{SLIM_PATH}/location", location_id), options=options)

    def create(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Create a location.

        Args:
            body: The location as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The created location.
        """
        return self._http.post(f"{SLIM_PATH}/location", body, options=options)

    def update(self, location_id: str, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Replace a location.

        Args:
            location_id: The location's ID.
            body: The location as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated location.
        """
        return self._http.put(_item_path(f"{SLIM_PATH}/location", location_id), body, options=options)

    def delete(self, location_id: str, *, options: RequestOptions | None = None) -> None:
        """Delete a location.

        Args:
            location_id: The location's ID.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.delete(_item_path(f"{SLIM_PATH}/location", location_id), options=options)


class SlimZonesResource:
    """Zones that group locations.

    Access it as `ovok.slim.zones`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, params: QueryParams | None = None, *, options: RequestOptions | None = None) -> Page[Any]:
        """List zones.

        Args:
            params: Query parameters, such as `page` and `count`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A `Page` of items; `page` in `params` is the first page loaded (0-based).
        """
        return numbered_route_pages(partial(self._http.get, options=options), f"{SLIM_PATH}/zones", params or {})

    def retrieve(self, zone_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read one zone.

        Args:
            zone_id: The zone's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The zone.
        """
        return self._http.get(_item_path(f"{SLIM_PATH}/zones", zone_id), options=options)

    def device_counts(self, params: QueryParams | None = None, *, options: RequestOptions | None = None) -> Any:
        """Count devices per zone.

        Args:
            params: Query parameters the route takes.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The counts.
        """
        return self._http.get(f"{SLIM_PATH}/zones/device-counts{to_query_string(params or {})}", options=options)


class SlimExportsResource:
    """Exports.

    Access it as `ovok.slim.exports`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def patient_pdf(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Export a patient report as PDF.

        Args:
            body: The export request as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response.
        """
        return self._http.post(f"{SLIM_PATH}/export/pdf", body, options=options)


class SlimChangeHistoryResource:
    """The change history of Slim resources.

    Access it as `ovok.slim.change_history`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, params: QueryParams | None = None, *, options: RequestOptions | None = None) -> Page[Any]:
        """List changes.

        Args:
            params: Query parameters; `types` is sent as `types[]`, and `page` is the first page (0-based).
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A `Page` of changes.
        """
        query = params or {}
        first_page = query.get("page")
        return numbered_pages(
            lambda page: self._http.get(
                f"{SLIM_PATH}/change-history{_change_history_query({**query, 'page': page})}", options=options
            ),
            first_page if type(first_page) is int else 0,
        )


class SlimProjectsResource:
    """Projects and their users.

    Access it as `ovok.slim.projects`; child projects are under `.children`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http
        self.children = SlimChildProjectsResource(http)

    def retrieve(self, project_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read one project.

        Args:
            project_id: The project's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The project.
        """
        return self._http.get(_item_path(PROJECT_PATH, project_id), options=options)

    def update(self, project_id: str, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Replace a project.

        Args:
            project_id: The project's ID.
            body: The project as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated project.
        """
        return self._http.put(_item_path(PROJECT_PATH, project_id), body, options=options)

    def users(
        self,
        project_id: str,
        params: QueryParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Page[Any]:
        """List a project's users.

        Args:
            project_id: The project's ID.
            params: Query parameters, such as `page` and `count`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A `Page` of users.
        """
        path = f"{_item_path(PROJECT_PATH, project_id)}/users"
        return numbered_route_pages(partial(self._http.get, options=options), path, params or {})

    def current_users(self, params: QueryParams | None = None, *, options: RequestOptions | None = None) -> Page[Any]:
        """List the current project's users.

        Args:
            params: Query parameters, such as `page` and `count`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A `Page` of users.
        """
        return numbered_route_pages(partial(self._http.get, options=options), f"{PROJECT_PATH}/users", params or {})

    def device_counts(self, project_id: str, *, options: RequestOptions | None = None) -> Any:
        """Count a project's devices.

        Args:
            project_id: The project's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The counts.
        """
        return self._http.get(f"{_item_path(PROJECT_PATH, project_id)}/device-counts", options=options)

    def patient_counts(self, project_id: str, *, options: RequestOptions | None = None) -> Any:
        """Count a project's patients.

        Args:
            project_id: The project's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The counts.
        """
        return self._http.get(f"{_item_path(PROJECT_PATH, project_id)}/patient-counts", options=options)


class SlimChildProjectsResource:
    """Child projects of the current project.

    Access it as `ovok.slim.projects.children`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, *, options: RequestOptions | None = None) -> Any:
        """List child projects.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The child projects.
        """
        return self._http.get(f"{SLIM_V2_PATH}/project/child", options=options)

    def create(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Create a child project.

        Args:
            body: The project as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The created project.
        """
        return self._http.post(f"{PROJECT_PATH}/child", body, options=options)

    def delete(self, sub_project_id: str, *, options: RequestOptions | None = None) -> Any:
        """Delete a child project.

        Args:
            sub_project_id: The child project's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response.
        """
        return self._http.delete(_item_path(f"{PROJECT_PATH}/child", sub_project_id), options=options)


class SlimPoliciesResource:
    """Access policies.

    Access it as `ovok.slim.policies`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, params: QueryParams | None = None, *, options: RequestOptions | None = None) -> Any:
        """List access policies.

        Args:
            params: Query parameters the route takes.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The policies.
        """
        return self._http.get(f"{SLIM_PATH}/policy{to_query_string(params or {})}", options=options)

    def retrieve(self, policy_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read one policy.

        Args:
            policy_id: The policy's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The policy.
        """
        return self._http.get(_item_path(f"{SLIM_PATH}/policy", policy_id), options=options)

    def create(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Create a policy.

        Args:
            body: The policy as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The created policy.
        """
        return self._http.post(f"{SLIM_PATH}/policy", body, options=options)

    def update(self, policy_id: str, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Replace a policy.

        Args:
            policy_id: The policy's ID.
            body: The policy as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated policy.
        """
        return self._http.put(_item_path(f"{SLIM_PATH}/policy", policy_id), body, options=options)

    def delete(self, policy_id: str, *, options: RequestOptions | None = None) -> None:
        """Delete a policy.

        Args:
            policy_id: The policy's ID.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.delete(_item_path(f"{SLIM_PATH}/policy", policy_id), options=options)


class SlimOrganizationsResource:
    """Organizations.

    Access it as `ovok.slim.organizations`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def retrieve(self, organization_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read one organization.

        Args:
            organization_id: The organization's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The organization.
        """
        return self._http.get(_item_path(f"{SLIM_PATH}/organization", organization_id), options=options)

    def create(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Create a organization.

        Args:
            body: The organization as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The created organization.
        """
        return self._http.post(f"{SLIM_PATH}/organization", body, options=options)

    def update(self, organization_id: str, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Replace a organization.

        Args:
            organization_id: The organization's ID.
            body: The organization as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated organization.
        """
        return self._http.put(_item_path(f"{SLIM_PATH}/organization", organization_id), body, options=options)

    def delete(self, organization_id: str, *, options: RequestOptions | None = None) -> None:
        """Delete a organization.

        Args:
            organization_id: The organization's ID.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.delete(_item_path(f"{SLIM_PATH}/organization", organization_id), options=options)


class SlimPractitionersResource:
    """Practitioner invitations.

    Access it as `ovok.slim.practitioners`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def invite(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Invite a practitioner.

        Args:
            body: The invitation as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response.
        """
        return self._http.post(f"{SLIM_PATH}/invite/practitioner", body, options=options)


class SlimUsersResource:
    """Project users.

    Access it as `ovok.slim.users`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def delete(self, profile_type: str, profile_id: str, *, options: RequestOptions | None = None) -> Any:
        """Delete a user by profile.

        Args:
            profile_type: The profile type, such as "Practitioner".
            profile_id: The profile's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response.
        """
        profile = path_segment(profile_type)
        identifier = path_segment(profile_id)
        return self._http.delete(f"{SLIM_PATH}/user/{profile}/{identifier}", options=options)


class SlimResource:
    """Ovok's compact care-facility API: patients, devices, alerts, thresholds and projects.

    Created by `Ovok`; access it as `ovok.slim`.

    Examples:
        >>> page = ovok.slim.patients.list({"count": 20})
        >>> for patient in page.auto_paging_iter():
        ...     print(patient["id"])
    """

    def __init__(self, http: HttpClient, session: UserSession | None = None) -> None:
        self.patients = SlimPatientsResource(http)
        self.devices = SlimDevicesResource(http, session)
        self.notifications = SlimNotificationsResource(http)
        self.thresholds = SlimThresholdsResource(http)
        self.trends = SlimTrendsResource(http)
        self.sleep = SlimSleepResource(http)
        self.locations = SlimLocationsResource(http)
        self.zones = SlimZonesResource(http)
        self.exports = SlimExportsResource(http)
        self.change_history = SlimChangeHistoryResource(http)
        self.projects = SlimProjectsResource(http)
        self.policies = SlimPoliciesResource(http)
        self.organizations = SlimOrganizationsResource(http)
        self.practitioners = SlimPractitionersResource(http)
        self.users = SlimUsersResource(http)
        self._http = http

    def health(self, *, options: RequestOptions | None = None) -> Any:
        """Read the Slim API health response.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The health body.
        """
        return self._http.get(f"{SLIM_PATH}/health", options=options)


def _item_path(base: str, identifier: str) -> str:
    return f"{base}/{path_segment(identifier)}"


def _change_history_query(params: Mapping[str, Any]) -> str:
    query = {**params, "types[]": params.get("types")}
    query.pop("types", None)
    return to_search_query(query)


def _request(method: str, path: str, body: Any, *, idempotent: bool) -> HttpRequest:
    return HttpRequest(method, path, body, idempotent=idempotent)
