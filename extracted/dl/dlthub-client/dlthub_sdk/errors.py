"""Public exception tree.

Every failed call to the runtime raises a `DlthubError`, so one `except` catches
them all. An invalid argument raises `ValueError` before the SDK sends a request,
and `with` on an async client raises `TypeError`.
"""

from __future__ import annotations

# Python internals
from collections.abc import Mapping
from dataclasses import dataclass

# Other libraries
from packaging.version import InvalidVersion, Version

# Current package
from dlthub_sdk._glue.enums import EntityKind, TriggerStatus
from dlthub_sdk.version import PKG_NAME, __version__

#: Response header that carries the lowest client version that the runtime supports.
MIN_CLIENT_VERSION_HEADER = "x-dlthub-min-client-version"


@dataclass(frozen=True)
class FieldError:
    """One reason that the runtime gave for a rejected request."""

    key: str | None
    """The field at fault, when the runtime named one."""
    message: str
    """What is wrong with it."""


@dataclass(frozen=True)
class ClientUpdate:
    """The runtime requires a newer ``dlthub-client`` than the installed one."""

    installed: str
    """The installed version."""
    minimum: str
    """The lowest version that the runtime supports."""

    @classmethod
    def from_headers(cls, headers: Mapping[str, str]) -> ClientUpdate | None:
        """Read the minimum client version of the runtime from one response.

        Args:
            headers: The response headers, looked up case-insensitively.

        Returns:
            The update, or ``None`` when the installed version is not older than
            the advertised minimum, or the response advertised none.
        """
        wanted = next(
            (v for k, v in headers.items() if k.lower() == MIN_CLIENT_VERSION_HEADER),
            None,
        )
        if wanted is None:
            return None
        try:
            if Version(__version__) >= Version(wanted):
                return None
        except InvalidVersion:
            return None
        return cls(installed=__version__, minimum=wanted)

    def __str__(self) -> str:
        return (
            f"Note: {PKG_NAME} {self.installed} is older than the runtime's supported "
            f"minimum ({self.minimum}). This can cause the error. Upgrade it "
            f"(`uv sync --upgrade-package {PKG_NAME}` or `pip install --upgrade "
            f"{PKG_NAME}`). Then restart, or deploy again to the dltHub Runtime."
        )


class DlthubError(Exception):
    """Base for every error that the SDK raises.

    Args:
        message: Human-readable description.
        code: Stable error code of the runtime, when the response carried one.
            Unlike ``message``, it does not change between releases.
        status: HTTP status that the server returned, when known.
        fields: Per-field reasons, when the runtime reported any.
        client_update: Set when the failing response advertised a minimum
            client version newer than the installed one. This is a likely cause
            of the failure.
        trigger_status: What became of a request to run a job, when the runtime
            declined to start the job run. ``code`` groups several of them, so
            this says which one.
    """

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        status: int | None = None,
        fields: tuple[FieldError, ...] = (),
        client_update: ClientUpdate | None = None,
        trigger_status: TriggerStatus | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status = status
        self.fields = fields
        self.client_update = client_update
        self.trigger_status = trigger_status

    def __str__(self) -> str:
        if self.code:
            head = f"{self.message} [{self.code}]"
        elif self.status is not None:
            head = f"{self.message} (HTTP {self.status})"
        else:
            head = self.message
        if self.client_update:
            head = f"{head} {self.client_update}"
        return head + "".join(
            f"\n  {f.key}: {f.message}" if f.key else f"\n  {f.message}"
            for f in self.fields
        )

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(message={self.message!r}, "
            f"code={self.code!r}, status={self.status!r})"
        )


class NotAuthenticated(DlthubError):
    """The credential is missing, malformed, or rejected."""


class DataplaneTokenRejected(NotAuthenticated):
    """The data plane rejected the short-lived token that the runtime issued for it.

    The runtime accepted the credential of the caller, which got that token, so a
    renewed or new credential does not help. For regular calls, the SDK already
    got a new token and retried once. The SDK does not retry an upload.
    """


class NotAuthorized(DlthubError):
    """The caller is authenticated but lacks the access that the call needs.

    `message` says what is missing.
    """


class NotFound(DlthubError):
    """The addressed resource does not exist.

    Args:
        kind: The kind of entity that the call looked for.
        ref: The ID or name that the call did not find, or ``None`` when the call
            addressed no particular one.
        code: Stable error code of the runtime, when the response carried one.
        status: HTTP status that the server returned, when known.
        fields: Per-field reasons, when the runtime reported any.
        client_update: As for :class:`DlthubError`.
    """

    def __init__(
        self,
        kind: EntityKind,
        ref: str | None = None,
        *,
        code: str | None = None,
        status: int | None = None,
        fields: tuple[FieldError, ...] = (),
        client_update: ClientUpdate | None = None,
    ) -> None:
        super().__init__(
            f"{kind} {ref!r} not found" if ref is not None else f"no {kind} found",
            code=code,
            status=status,
            fields=fields,
            client_update=client_update,
        )
        self.kind = kind
        self.ref = ref


class Conflict(DlthubError):
    """The current state does not allow the call, for example an archived workspace.

    `code` names the reason when the runtime gave one (`workspace_archived`,
    `upstream_not_fresh`, ...), and `message` describes it. The set of reasons
    grows with the runtime, so `code` is more specific than this class.
    """


class ApiError(DlthubError):
    """The runtime rejected the request or returned an unusable response."""


class BadRequest(ApiError):
    """The runtime rejected the request itself. The same request fails again.

    `message` says why. `code` names the reason when the runtime gave one, and
    `fields` carries the per-field reasons when the runtime named any. The SDK
    also raises it before it sends a request, when an argument cannot form one,
    for example an ID that is not a UUID. `status` is then `None`.
    """


class ServerError(ApiError):
    """The server failed to handle the request. A retry can succeed."""


class InvalidResponse(ApiError):
    """A response did not parse, or broke an invariant that the SDK depends on."""


class TransportError(DlthubError):
    """The request did not produce a response.

    This error cannot tell if the request reached the runtime. As a result, the
    outcome of a mutation is unknown.
    """


class TransportTimeout(TransportError, TimeoutError):
    """An upload or log stream exceeded its time limit.

    Other requests have no client-side timeout.
    """


class ConnectionFailed(TransportError, ConnectionError):
    """The SDK did not reach the runtime."""


class WaitTimeout(DlthubError, TimeoutError):
    """The awaited state did not settle before the deadline. Nothing failed."""


class ScopeMissing(DlthubError, ValueError):
    """The call needs an organization or workspace that the caller did not give.

    An example is `runtime.workspaces.list()` with no `organization_id`, at
    connect time or as an argument.
    """


class UnboundEntity(DlthubError, AttributeError):
    """The object was constructed directly, so it cannot call the runtime.

    Only an object that the SDK returns can call the runtime. The class is also an
    `AttributeError`, so `hasattr` keeps working.
    """
