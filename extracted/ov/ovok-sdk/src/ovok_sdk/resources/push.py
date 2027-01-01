"""Push devices and the project's push provider."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.http.url import path_segment

JsonObject = Mapping[str, Any]


class PushDevicesResource:
    """The devices the signed-in person receives push on; access it as `ovok.push.devices`.

    Args:
        http: The HTTP client scoped to the push routes.
    """

    PATH = "devices"

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def register(self, device: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Register a device token to the signed-in person; the same token again answers the same device.

        Args:
            device: The `token`, the `platform` (`ios`, `android` or `web`) and an optional `appId`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The device, never with its token.
        """
        return self._http.post(self.PATH, device, options=options)

    def list(self, *, options: RequestOptions | None = None) -> Any:
        """List the signed-in person's devices.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The devices, under `devices`.
        """
        return self._http.get(self.PATH, options=options)

    def unregister(self, device_id: str, *, options: RequestOptions | None = None) -> None:
        """Remove a device, which then gets no more push.

        Args:
            device_id: The device id.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.delete(f"{self.PATH}/{path_segment(device_id)}", options=options)


class PushProviderResource:
    """The provider the project's push goes through, for project admins; access it as `ovok.push.provider`.

    Args:
        http: The HTTP client scoped to the push routes.
    """

    PATH = "provider"

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def retrieve(self, *, options: RequestOptions | None = None) -> Any:
        """Read the push provider and its settings, never a secret.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The provider.
        """
        return self._http.get(self.PATH, options=options)

    def create(self, provider: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Set up the push provider; a relay's signing secret is answered this once.

        Args:
            provider: The `provider` name (`fcm`, `apns`, `expo` or `relay`) and its credentials.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The provider as set up.
        """
        return self._http.post(self.PATH, provider, options=options)

    def update(self, changes: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Change the push provider.

        Args:
            changes: The `provider` set up, and the fields to change.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The provider after the change.
        """
        return self._http.patch(self.PATH, changes, options=options)

    def remove(self, *, options: RequestOptions | None = None) -> None:
        """Remove the push provider; no push is sent until one is set up again.

        Args:
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.delete(self.PATH, options=options)


class PushResource:
    """Push devices and the project's push provider.

    Created by `Ovok`; access it as `ovok.push`.
    """

    def __init__(self, http: HttpClient) -> None:
        push = http.under("v1/push")
        self.devices = PushDevicesResource(push)
        self.provider = PushProviderResource(push)
