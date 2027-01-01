"""LiveKit video calls: appointments, access and email notices."""

from __future__ import annotations

from typing import Any

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.http.url import QueryParams, path_segment, to_query_string

Resource = dict[str, Any]


class VideoCallAppointmentsResource:
    """Video-call appointments; access it as `ovok.video_calls.appointments`.

    Args:
        http: The HTTP client scoped to the LiveKit routes.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, params: QueryParams | None = None, *, options: RequestOptions | None = None) -> list[Resource]:
        """List video-call appointments.

        Args:
            params: Optional query parameters passed to the API.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The appointments.
        """
        return self._http.get(f"appointment{to_query_string(params or {})}", options=options)

    def create(self, body: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Create a video-call appointment.

        Args:
            body: The appointment as the API takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The created appointment.
        """
        return self._http.post("appointment", body, options=options)

    def update(self, appointment_id: str, body: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Replace a video-call appointment.

        Args:
            appointment_id: The appointment ID.
            body: The new appointment.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated appointment.
        """
        return self._http.put(f"appointment/{path_segment(appointment_id)}", body, options=options)


class VideoCallAccessResource:
    """Access to a video call's room; access it as `ovok.video_calls.access`.

    Args:
        http: The HTTP client scoped to the LiveKit routes.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def permission(self, appointment_id: str, *, options: RequestOptions | None = None) -> Resource:
        """Check whether the signed-in user may join an appointment's call.

        Args:
            appointment_id: The appointment ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The access permission.
        """
        return self._http.get(f"access-permission/{path_segment(appointment_id)}", options=options)

    def create_guest(self, appointment_id: str, body: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Create guest access to an appointment's call.

        Args:
            appointment_id: The appointment ID.
            body: The guest as the API takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The guest access, including its token.
        """
        return self._http.post(f"guest-access/{path_segment(appointment_id)}", body, options=options)

    def create_user(self, appointment_id: str, *, options: RequestOptions | None = None) -> Resource:
        """Create access for the signed-in user to an appointment's call.

        Args:
            appointment_id: The appointment ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The user access, including its token.
        """
        return self._http.post(f"user-access/{path_segment(appointment_id)}", options=options)


class VideoCallEmailsResource:
    """Video-call email notices; access it as `ovok.video_calls.emails`.

    Args:
        http: The HTTP client scoped to the LiveKit routes.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def invite(self, body: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Email an invitation to a call.

        Args:
            body: The invitation as the API takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response.
        """
        return self._http.post("mail/invite", body, options=options)

    def update(self, body: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Email a notice that a call changed.

        Args:
            body: The notice as the API takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response.
        """
        return self._http.post("mail/update", body, options=options)

    def cancel(self, body: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Email a notice that a call was cancelled.

        Args:
            body: The notice as the API takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response.
        """
        return self._http.post("mail/cancel", body, options=options)


class VideoCallsResource:
    """LiveKit video calls: appointments, room access and email notices.

    Created by `Ovok`; access it as `ovok.video_calls`.
    """

    def __init__(self, http: HttpClient) -> None:
        livekit = http.under("video-call/livekit")
        self._http = http
        self.appointments = VideoCallAppointmentsResource(livekit)
        self.access = VideoCallAccessResource(livekit)
        self.emails = VideoCallEmailsResource(livekit)

    def notify_active(self, appointment_id: str, *, options: RequestOptions | None = None) -> Resource:
        """Notify the participants that an appointment's call is active.

        Args:
            appointment_id: The appointment ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response.
        """
        path = f"video-call/livekit/notification/active-call/{path_segment(appointment_id)}"
        return self._http.post(path, options=options)
