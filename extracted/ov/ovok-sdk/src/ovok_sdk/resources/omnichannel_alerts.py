"""Omni-channel alerts: the rule that decides who hears of each Signals alert event, and its preview."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions

JsonObject = Mapping[str, Any]


class NotificationsRulesResource:
    """The project's alert notifications rule; access it as `ovok.omnichannel_alerts.rules`.

    Args:
        http: The HTTP client scoped to the omni-channel alerts routes.
    """

    PATH = "rules"

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def retrieve(self, *, options: RequestOptions | None = None) -> Any:
        """Read the rule.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The rule under `notifications`, None when the project has none.
        """
        return self._http.get(self.PATH, options=options)

    def update(self, rule: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Set the rule; Ovok checks the channels and recipients it names.

        Args:
            rule: The rule, with its JSON Logic under `logic`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The rule as Ovok now runs it.
        """
        return self._http.put(self.PATH, rule, options=options)

    def remove(self, *, options: RequestOptions | None = None) -> None:
        """Remove the rule, so nobody is told of a new alert.

        Args:
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.delete(self.PATH, options=options)


class OmnichannelAlertsResource:
    """Ovok runs the project's rule on each Signals alert event and tells the people it names.

    For project admins. Created by `Ovok`; access it as `ovok.omnichannel_alerts`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http.under("v1/omnichannel-alerts")
        self.rules = NotificationsRulesResource(self._http)

    def preview(self, preview: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Preview who the rule tells of a sample alert event; nothing is sent.

        Args:
            preview: The `patientId`, an optional `event` (`alert.triggered` when omitted), an optional sample
                `alert` and an optional `notifications` rule to try.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The `notify` entries the rule answers, each with the people it reaches.
        """
        return self._http.post("preview", preview, options=options)
