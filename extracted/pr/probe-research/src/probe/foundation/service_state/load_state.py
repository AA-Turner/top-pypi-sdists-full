"""The service's state as a `probe` command tells it: `get_service_state` on this process's own paths, never raising."""

from __future__ import annotations

from .service_state import ServiceState, get_service_state, load_silent_since


def load_service_state(failure: BaseException, *, has_greeted: bool = False) -> ServiceState:
    """The state behind a failed ask; `has_greeted`: its hello was answered (one that then closed the connection is on
    its way out: its files say why). Reads the status line's silence, never writes it: a command that is answered
    would have to end it too."""
    from ..service_api import paths
    from ..service_api.service_api import ServiceError
    from ..service_api.wire import ErrorCode

    if isinstance(failure, ServiceError):
        return ServiceState.BUSY if failure.code == ErrorCode.BUSY else ServiceState.UNKNOWN
    try:
        return get_service_state(paths, failure, has_greeted=has_greeted and isinstance(failure, TimeoutError),
                                 silent_since=load_silent_since(paths))
    except Exception:  # noqa: BLE001 -- the caller is already reporting a failure
        return ServiceState.UNKNOWN
