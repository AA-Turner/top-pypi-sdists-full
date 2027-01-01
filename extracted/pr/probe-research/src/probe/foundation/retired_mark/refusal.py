"""Was a request stopped by this computer's own switch, and what to say then."""

from __future__ import annotations

from .retired_mark import get_retired_notice


def get_retired_refusal(error: BaseException) -> str | None:
    """The line to show when this computer's own switch stopped a request (Probe off here, or its login refused for
    good), not the network or the service; None for any other ``error``. Never raises."""
    from ..service_api import start
    from ..service_api.handoff import ServiceUnavailable
    from ..service_api.service_api import ServiceError
    from ..service_api.vocabularies import RefusedReason

    try:
        if isinstance(error, ServiceError):
            data = error.data if isinstance(error.data, dict) else {}
            # Signed in again, its service only restarts: an outage of seconds, in the service's own words.
            is_retired = data.get("reason") == RefusedReason.RETIRED and not data.get("is_restarting")
        else:
            is_retired = (isinstance(error, ServiceUnavailable) and error.outcome == start.Ensured.UNAVAILABLE
                          and start.is_retired())
        return get_retired_notice() if is_retired else None
    except Exception:  # noqa: BLE001 -- the error's own words then
        return None
