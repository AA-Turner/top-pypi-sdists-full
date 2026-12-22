"""Prepare Mistral connectors and run their interactive sign-in."""

import asyncio
import contextlib
import json
from collections.abc import Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, field, replace
from datetime import timedelta
from types import MappingProxyType
from typing import Literal, Protocol, cast, runtime_checkable
from uuid import UUID

from pydantic import Field, JsonValue, TypeAdapter, ValidationError

from ....core import protocol as core_protocol
from ...completion.connector_references import MountedConnector
from ...logging import get_logger
from ...model import RuntimeModel
from ...tools.models import (
    ToolExecutionResult,
    ToolExecutionSucceeded,
    build_tool_execution_failure,
)
from ..callbacks import (
    AcceptedCallback,
    CapabilityCallbackClosedError,
    CapabilityCallbackOpenRequest,
    CapabilityCallbackPort,
    CapabilityCallbackTimedOutError,
    SignInAnswer,
    SignInCallbackInvocation,
    SignInSource,
)
from ..identifiers import normalize_core_tool_identifier
from ..models import (
    CapabilityInvocationFailed,
    CapabilitySourceNotice,
    ConnectorAllowlistSelection,
    ConnectorAllSelection,
    ConnectorNoticeDetails,
    FailedMcpSourceSnapshot,
    FailedMistralConnectorSourceSnapshot,
    McpHostSourceConfiguration,
    McpSourceConfiguration,
    McpSourceSnapshot,
    McpToolCatalog,
    MistralConnectorCatalog,
    MistralConnectorConfiguration,
    MistralConnectorDescriptor,
    MistralConnectorSourceSnapshot,
    MistralConnectorSourceSnapshotResult,
    SessionMaterialization,
)
from .mcp import McpSourceListing, known_mcp_listings

type MistralConnectorHostListing = list[MistralConnectorDescriptor] | MistralConnectorCatalog

REQUEST_SIGN_IN_TOOL: core_protocol.RuntimeBuiltinToolName = "builtin.auth.request_sign_in"
"""The Core built-in that asks the user to sign in. Its callback is the ``auth`` kind."""
LIST_UNAUTHENTICATED_SOURCES_TOOL: core_protocol.RuntimeBuiltinToolName = (
    "builtin.auth.list_unauthenticated_sources"
)
"""The Core built-in that lists the sources the user has not signed in to."""
_JSON_VALUE_ADAPTER: TypeAdapter[JsonValue] = TypeAdapter(JsonValue)
MISTRAL_CONNECTORS_SOURCE_ID = "mistral_connectors"
logger = get_logger(__name__)


class MistralConnectorNotFoundError(LookupError):
    """An authored connector name matches no connector the Session user can see.

    A host raises it from ``list_connectors``. Preparation does not turn it into a notice,
    because no retry can fix a wrong name: the Session fails to start and names the connector.
    """

    def __init__(self, connector_name: str, *, close_matches: Sequence[str] = ()) -> None:
        self.connector_name = connector_name
        """The authored connector name."""
        self.close_matches = tuple(close_matches)
        """The names of visible connectors close to it, if any."""
        message = f"No Mistral connector is named {connector_name!r}."
        if self.close_matches:
            message += f" Did you mean {' or '.join(repr(name) for name in self.close_matches)}?"
        super().__init__(message)


type ConnectorAccess = Literal["tools", "credentials"]
"""What a connector gives once signed in: MCP tools, or credentials for the Session's commands."""
type ConnectorAccessOutcome = Literal["confirmed", "known_negative", "unverified"]
"""What the host found for one access of a connector reported as connected.

``confirmed``: the host verified it now. ``known_negative``: the host verified it is still signed
out. ``unverified``: the host could not check it, after its retries, because of an operational
failure such as a network error or a provider 429 or 5xx."""
_CONNECTOR_ACCESSES: tuple[ConnectorAccess, ...] = ("tools", "credentials")
_CONNECTOR_ACCESS_OUTCOMES: tuple[ConnectorAccessOutcome, ...] = (
    "confirmed",
    "known_negative",
    "unverified",
)


class MistralConnectorNotConnectedError(Exception):
    """Connectors reported as connected that the Session user still cannot use.

    A host raises it from ``apply_connected_connectors`` after checking the reported
    connectors itself. The authentication callback answer comes from the app, which can be
    wrong: the user closed the sign-in page, or the app answered before sign-in finished.
    Trusting it would tell the model the connector's tools are available when none mount.

    ``access_outcomes``, when the host gives it, says what it found for each access of each
    connector it checked: a connector whose MCP tools it confirmed but whose credentials are
    still signed out is in ``connector_ids`` with ``tools: confirmed``, so the tools it gave
    are not reported as missing. Without it, every access of ``connector_ids`` is signed out.
    """

    def __init__(
        self,
        connector_ids: Sequence[str],
        *,
        access_outcomes: Mapping[str, Mapping[ConnectorAccess, ConnectorAccessOutcome]]
        | Mapping[str, Mapping[str, str]]
        | None = None,
    ) -> None:
        self.connector_ids = tuple(connector_ids)
        self._access_outcomes = (
            None
            if access_outcomes is None
            else _validated_not_connected_outcomes(access_outcomes, set(self.connector_ids))
        )
        super().__init__(
            f"Connectors reported as connected are still not connected: {list(self.connector_ids)}"
        )

    @property
    def access_outcomes(
        self,
    ) -> Mapping[str, Mapping[ConnectorAccess, ConnectorAccessOutcome]] | None:
        return self._access_outcomes

    def access_outcomes_json(self) -> dict[str, dict[str, str]] | None:
        """The outcomes as plain JSON, for a carrier such as a Workflow activity error."""

        if self._access_outcomes is None:
            return None
        return {
            connector_id: {str(access): str(outcome) for access, outcome in outcomes.items()}
            for connector_id, outcomes in self._access_outcomes.items()
        }

    def confirmed_accesses(self, connector_id: str) -> tuple[ConnectorAccess, ...]:
        """The accesses of a connector in ``connector_ids`` that the host confirmed anyway."""

        if self._access_outcomes is None:
            return ()
        outcomes = self._access_outcomes.get(connector_id, {})
        return tuple(access for access, outcome in outcomes.items() if outcome == "confirmed")


class MistralConnectorVerificationUnavailableError(Exception):
    """A host could not verify some connectors reported as connected.

    ``connector_ids`` holds every reported id with an access the host did not confirm, and
    ``unavailable_connector_ids`` the ones among them with an ``unverified`` access.
    ``access_outcomes`` holds, for each id the host checked, what it found for each access, so a
    consumer keeps what the host confirmed apart from what it could not check.
    """

    def __init__(
        self,
        connector_ids: Sequence[str],
        unavailable_connector_ids: Sequence[str],
        *,
        access_outcomes: Mapping[str, Mapping[ConnectorAccess, ConnectorAccessOutcome]]
        | Mapping[str, Mapping[str, str]],
    ) -> None:
        if any(
            not isinstance(value, str) or not value
            for value in (*connector_ids, *unavailable_connector_ids, *access_outcomes)
        ):
            raise ValueError("Verification failures require nonempty connector IDs")

        self._connector_ids = tuple(dict.fromkeys(connector_ids))
        self._unavailable_connector_ids = tuple(dict.fromkeys(unavailable_connector_ids))

        if not self._unavailable_connector_ids or not set(self._unavailable_connector_ids) <= set(
            self._connector_ids
        ):
            raise ValueError(
                "Unavailable verification IDs must be a nonempty subset of unconfirmed IDs"
            )
        self._access_outcomes = _validated_access_outcomes(
            access_outcomes,
            unconfirmed=set(self._connector_ids),
            unavailable=set(self._unavailable_connector_ids),
        )
        message = (
            f"Could not verify connectors {_format_connector_ids(self._unavailable_connector_ids)}"
        )
        missing = [
            name for name in self._connector_ids if name not in self._unavailable_connector_ids
        ]

        if missing:
            message += f". Still not connected: {_format_connector_ids(missing)}"
        super().__init__(message)

    @property
    def connector_ids(self) -> tuple[str, ...]:
        return self._connector_ids

    @property
    def unavailable_connector_ids(self) -> tuple[str, ...]:
        return self._unavailable_connector_ids

    @property
    def access_outcomes(self) -> Mapping[str, Mapping[ConnectorAccess, ConnectorAccessOutcome]]:
        return self._access_outcomes

    def access_outcomes_json(self) -> dict[str, dict[str, str]]:
        """The outcomes as plain JSON, for a carrier such as a Workflow activity error."""

        return {
            connector_id: {str(access): str(outcome) for access, outcome in outcomes.items()}
            for connector_id, outcomes in self._access_outcomes.items()
        }


def _validated_access_outcomes(
    access_outcomes: Mapping[str, Mapping[ConnectorAccess, ConnectorAccessOutcome]]
    | Mapping[str, Mapping[str, str]],
    *,
    unconfirmed: set[str],
    unavailable: set[str],
) -> Mapping[str, Mapping[ConnectorAccess, ConnectorAccessOutcome]]:
    """Check the outcomes agree with the ids, so no consumer reads a contradiction."""

    validated: dict[str, Mapping[ConnectorAccess, ConnectorAccessOutcome]] = {}
    for connector_id, outcomes in access_outcomes.items():
        if not isinstance(outcomes, Mapping) or not outcomes:
            raise ValueError(f"Connector {connector_id!r} needs at least one access outcome")
        checked: dict[ConnectorAccess, ConnectorAccessOutcome] = {}
        for access in _CONNECTOR_ACCESSES:
            outcome = outcomes.get(access)
            if outcome is None:
                continue
            if outcome not in _CONNECTOR_ACCESS_OUTCOMES:
                raise ValueError(f"Unknown access outcome {outcome!r} for {connector_id!r}")
            checked[access] = cast(ConnectorAccessOutcome, outcome)
        if len(checked) != len(outcomes):
            raise ValueError(f"Unknown access for {connector_id!r}: {sorted(outcomes)}")
        if ("unverified" in checked.values()) != (connector_id in unavailable):
            raise ValueError(
                f"Connector {connector_id!r} is unavailable exactly when an access is unverified"
            )
        if (set(checked.values()) != {"confirmed"}) != (connector_id in unconfirmed):
            raise ValueError(
                f"Connector {connector_id!r} is unconfirmed exactly when an access is not confirmed"
            )
        validated[connector_id] = MappingProxyType(checked)
    if not unconfirmed <= validated.keys():
        missing = sorted(unconfirmed - validated.keys())
        raise ValueError(f"Unconfirmed connectors need access outcomes: {missing}")
    return MappingProxyType(validated)


def _validated_not_connected_outcomes(
    access_outcomes: Mapping[str, Mapping[ConnectorAccess, ConnectorAccessOutcome]]
    | Mapping[str, Mapping[str, str]],
    not_connected: set[str],
) -> Mapping[str, Mapping[ConnectorAccess, ConnectorAccessOutcome]]:
    """Check the outcomes of a not-connected error: each id signed out for at least one access.

    Another reported id may come with its confirmed accesses only, when the host could not
    check it whole, such as a credential confirmed beside an unreachable MCP interface. No
    access is ``unverified``: that is ``MistralConnectorVerificationUnavailableError``.
    """

    validated = _validated_access_outcomes(
        access_outcomes, unconfirmed=not_connected, unavailable=set()
    )
    for connector_id in not_connected:
        if "known_negative" not in validated.get(connector_id, {}).values():
            raise ValueError(f"Connector {connector_id!r} needs a signed-out access")
    return validated


def _validated_applied_outcomes(
    outcomes: Mapping[str, Mapping[str, str]] | None,
    connected: set[str],
) -> Mapping[str, Mapping[ConnectorAccess, ConnectorAccessOutcome]]:
    """Check what a host returned from a sign-in it applied: confirmed accesses of reported ids.

    A host that returns anything else is wrong; failing loudly beats reporting it.
    """

    if outcomes is None:
        return {}
    if not isinstance(outcomes, Mapping) or not outcomes.keys() <= connected:
        raise ValueError(f"Applied outcomes name connectors not reported: {outcomes!r}")
    # Every reported id must have confirmed accesses only, so none comes back empty.
    return _validated_access_outcomes(outcomes, unconfirmed=set(), unavailable=set())


class MistralConnectorHost(Protocol):
    """Resolve connector state and apply confirmed authentication results."""

    async def list_connectors(
        self,
        configuration: MistralConnectorConfiguration,
        *,
        without_tool_catalogs: AbstractSet[str] = frozenset(),
    ) -> MistralConnectorHostListing:
        """List the connectors ``configuration`` selects.

        ``without_tool_catalogs`` names the MCP sources whose tools the Runtime already mounted.
        A host that keeps a record of each listing, such as a durable history, leaves their
        ``tool_catalog`` out with ``omit_tool_catalogs``; a host that keeps none may ignore it.
        """
        ...

    async def apply_connected_connectors(
        self,
        connector_ids: list[str],
    ) -> Mapping[str, Mapping[str, str]] | None:
        """Apply connectors the authentication callback reported as connected.

        ``connector_ids`` holds every requested id the callback reported as connected,
        including an ``auth_only`` connector the host listed (apply its credentials for the
        Session's commands) and an already-authenticated one signed in to again (a reconnect:
        apply its new credentials).

        Returns None when the host confirmed every access of every id. An id with an access
        the host could not check, such as the tools behind an unreachable MCP interface beside
        a confirmed credential, is returned with its confirmed accesses only:
        ``{"git": {"credentials": "confirmed"}}``.

        Raises ``MistralConnectorNotConnectedError`` naming the reported connectors that
        still cannot be used, after applying the others. Operational HTTP verification
        failures raise ``MistralConnectorVerificationUnavailableError`` with every
        unconfirmed ID and the subset whose status could not be checked.
        """
        ...


class _SourceReference(RuntimeModel):
    type: Literal["connector"]
    id: str = Field(min_length=1)


class _RequestSignInArguments(RuntimeModel):
    sources: list[_SourceReference] = Field(min_length=1)


class _ListUnauthenticatedSourcesArguments(RuntimeModel):
    query: str | None = None


@dataclass(frozen=True, slots=True)
class PreparedMistralConnectors:
    sign_in: bool
    """Whether a connector waits for the user to sign in from the Session: Core offers
    ``request_sign_in``."""
    snapshots: list[MistralConnectorSourceSnapshotResult]
    notices: list[CapabilitySourceNotice]
    mcp_sources: list[McpSourceConfiguration]
    mcp_catalogs: dict[str, McpToolCatalog] = field(default_factory=dict)
    """The tools the connector listing already gave, by MCP source id: these sources are
    prepared from them, not listed again."""
    reconnect: bool = False
    """Whether the user could sign in again to a connector that is signed in, once its
    credentials stop working. Core offers ``request_sign_in`` for it only when the host can
    open a callback."""
    list_unauthenticated_sources: bool = False
    """Whether Core also offers ``list_unauthenticated_sources``: the Session takes all of the
    user's connectors, so no notice names each one not signed in."""


type _NotConnectedReason = Literal["timeout", "closed", "still_signed_out"]

_CONNECTED_TEXT: dict[tuple[str, ...], str] = {
    ("tools",): "their tools are now available",
    ("credentials",): "your commands can use their credentials",
    ("tools", "credentials"): (
        "their tools are now available, and your commands can use their credentials"
    ),
}
_NOT_CONNECTED_TEXT: dict[_NotConnectedReason, str] = {
    "timeout": "The sign-in timed out without an answer for",
    "closed": "The sign-in ended without an answer for",
    "still_signed_out": "Still not signed in:",
}


@dataclass(slots=True)
class _SignInSource:
    """What one connector id gives a sign-in handler.

    ``signable``: the descriptors the user can sign in to here. ``unverified``: an eligible
    credential whose status could not be checked when listed. ``blocked``: the descriptors the
    user cannot sign in to here. ``unconfirmed``: an access the user could sign in to is not
    confirmed, an unchecked credential or a failed MCP interface, so a sign-in connects.
    """

    signable: list[MistralConnectorDescriptor] = field(default_factory=list)
    unverified: MistralConnectorDescriptor | None = None
    blocked: list[MistralConnectorDescriptor] = field(default_factory=list)
    unconfirmed: bool = False


def _refused_source_ids(callback: AcceptedCallback) -> frozenset[str]:
    invocation = callback.request.invocation
    answer = callback.result.result

    if not isinstance(invocation, SignInCallbackInvocation) or not isinstance(answer, SignInAnswer):
        return frozenset()

    return frozenset(
        source.id
        for source in invocation.sources
        if source.id in answer.denied and source.id not in answer.connected
    )


@dataclass(frozen=True, slots=True)
class SignInExecution:
    result: ToolExecutionResult
    refresh: bool = False
    new_refusals: frozenset[str] = frozenset()


class ConnectorSignInHandler:
    """Run the sign-in built-ins for the connectors of one capability revision.

    ``request_sign_in`` opens the ``auth`` callback under the Action's id, so a restored
    Session waits on the callback it already opened. A source that looks signed in is asked
    again with ``mode: "reconnect"``: its credentials stopped working. It looks signed in only
    when every access of the id the user could sign in to here is confirmed signed in: an
    unchecked credential or a failed MCP interface beside it makes the request a ``connect``.

    One connector id can have two descriptors: one for its MCP tools, and one, ``auth_only``,
    for the credentials of a Git binding. The model signs in to the source once, and its
    ``access`` lists what both give.

    Each access is admitted on its own. A credential whose status could not be checked when
    the connectors were last listed (``unverified``) is never offered or claimed: the sign-in
    covers the id's other access, and the result lists it under ``unverified`` beside what
    did connect. A known source with no access to sign in to (``blocked``) is outside the
    sign-in's domain, as an unknown id: an ``invalid_arguments`` error that says why, without
    a sign-in.

    Every other answer, or the lack of one, is a normal structured result, an access the
    host could not check included: only invalid arguments are a tool error.
    """

    def __init__(
        self,
        *,
        host: MistralConnectorHost,
        connectors: list[MistralConnectorDescriptor],
        callback_port: CapabilityCallbackPort,
        callback_timeout: timedelta,
        lists_sources: bool = False,
        unverified: Sequence[MistralConnectorDescriptor] = (),
        blocked: Sequence[MistralConnectorDescriptor] = (),
        failed_mcp: Sequence[MistralConnectorDescriptor] = (),
    ) -> None:
        if callback_timeout.total_seconds() <= 0:
            raise ValueError("sign-in callback timeout must be positive")
        self._host = host
        # One entry per known id, gathered once; the signable ids first, in listing order.
        self._sources: dict[str, _SignInSource] = {}
        for connector in connectors:
            self._sources.setdefault(connector.id, _SignInSource()).signable.append(connector)
        for connector in unverified:
            source = self._sources.setdefault(connector.id, _SignInSource())
            source.unverified, source.unconfirmed = connector, True
        for connector in blocked:
            self._sources.setdefault(connector.id, _SignInSource()).blocked.append(connector)
        # A failed MCP interface is also in ``blocked``; it only changes the mode of an id the
        # user can sign in to.
        for connector in failed_mcp:
            if (source := self._sources.get(connector.id)) is not None:
                source.unconfirmed = True
        self._callback_port = callback_port
        self._callback_timeout_ms = int(callback_timeout.total_seconds() * 1000)
        self._lists_sources = lists_sources

    def list_unauthenticated_sources(self, arguments: dict[str, JsonValue]) -> ToolExecutionResult:
        try:
            query = (
                _ListUnauthenticatedSourcesArguments.model_validate(arguments).query or ""
            ).strip()
        except ValidationError:
            return _invalid_arguments(LIST_UNAUTHENTICATED_SOURCES_TOOL)
        connector_ids = [
            connector_id
            for connector_id, source in self._sources.items()
            if any(descriptor.status == "unauthenticated" for descriptor in source.signable)
            and (not query or query.lower() in self._name(connector_id).lower())
        ]
        return ToolExecutionSucceeded(
            output={
                "sources": [
                    {"type": "connector", "id": connector_id, "name": self._name(connector_id)}
                    for connector_id in connector_ids
                ]
            }
        )

    async def execute_sign_in(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
        *,
        saved_refusals: frozenset[str],
    ) -> SignInExecution:
        """The call's result, any refresh, and the new refusals from its accepted answer.

        Refresh after confirming a new access or failing to verify an access the user
        connected. The public tool result does not carry this flag.
        """

        try:
            arguments = _RequestSignInArguments.model_validate(action.call.arguments)
        except ValidationError:
            return SignInExecution(_invalid_arguments(REQUEST_SIGN_IN_TOOL))
        requested = list(dict.fromkeys(source.id for source in arguments.sources))
        unknown = [connector_id for connector_id in requested if connector_id not in self._sources]
        if unknown:
            where = (
                "list_unauthenticated_sources or a notice gives"
                if self._lists_sources
                else "a notice gives"
            )
            result = _tool_failure(
                "invalid_arguments",
                f"No source the user can sign in to has the id {_format_connector_ids(unknown)}. "
                f"Pass the type and id that {where}.",
            )
            return SignInExecution(result)
        sources = [self._sources[connector_id] for connector_id in requested]
        blocked = [
            connector_id
            for connector_id, source in zip(requested, sources, strict=True)
            if not source.signable and source.unverified is None
        ]
        if blocked:
            return SignInExecution(self._refusal(blocked, others=len(blocked) < len(requested)))
        unverified = [
            connector_id
            for connector_id, source in zip(requested, sources, strict=True)
            if source.unverified is not None
        ]
        listed = set(unverified)
        admitted = [
            connector_id
            for connector_id, source in zip(requested, sources, strict=True)
            if source.signable
        ]
        # No suspension from this lookup to the card's registration in open: a refusal
        # accepted meanwhile could not be seen.
        refused = self._refused_earlier(action, admitted, saved_refusals)
        admitted = [connector_id for connector_id in admitted if connector_id not in refused]
        if not admitted:
            # Nothing left to sign in to: no sign-in opens for an unverified credential, or
            # again for a source the user refused.
            return self._result(
                requested, not_connected={}, listed_unverified=listed, refused=refused
            )
        callback_id = action.action_id
        opened = await self._callback_port.open(
            CapabilityCallbackOpenRequest(
                callback_id=callback_id,
                invocation=SignInCallbackInvocation(
                    action_id=action.action_id,
                    turn_id=action.turn_id,
                    tool_call_id=action.call_id,
                    sources=[
                        SignInSource(
                            type="connector",
                            id=connector_id,
                            name=self._name(connector_id),
                            mode=(
                                "reconnect"
                                if not self._sources[connector_id].unconfirmed
                                and all(
                                    descriptor.status == "authenticated"
                                    for descriptor in self._sources[connector_id].signable
                                )
                                else "connect"
                            ),
                        )
                        for connector_id in admitted
                    ],
                ),
            ),
            timeout_ms=self._callback_timeout_ms,
        )
        try:
            response = await self._callback_port.wait_for_result(
                callback_id, deadline_unix_ms=opened.deadline_unix_ms
            )
        except CapabilityCallbackTimedOutError:
            return self._result(
                requested,
                not_connected=dict.fromkeys(admitted, "timeout"),
                listed_unverified=listed,
                refused=refused,
            )
        except CapabilityCallbackClosedError:
            return self._result(
                requested,
                not_connected=dict.fromkeys(admitted, "closed"),
                listed_unverified=listed,
                refused=refused,
            )
        answer = response.result
        if isinstance(answer, CapabilityInvocationFailed):
            return self._result(
                requested,
                not_connected=dict.fromkeys(admitted, "closed"),
                listed_unverified=listed,
                refused=refused,
                failure=answer.error.message,
            )
        if not isinstance(answer, SignInAnswer):
            return self._result(
                requested,
                not_connected=dict.fromkeys(admitted, "closed"),
                listed_unverified=listed,
                refused=refused,
                failure="the answer is not an AuthResult",
            )
        outcome = await self._apply(requested, admitted, unverified, answer, refused)
        return replace(
            outcome, new_refusals=_refused_source_ids(AcceptedCallback(opened, response))
        )

    async def abandon(self, action_id: str) -> None:
        """Close the sign-in a call opened, once Core no longer waits for it."""

        await self._callback_port.close(action_id)

    def _refused_earlier(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
        admitted: list[str],
        saved_refusals: frozenset[str],
    ) -> list[str]:
        """The admitted sources the user denied in an answered sign-in of this Turn.

        If the callback store still holds the original request, use its source list instead
        of applying later refusals.

        Live answers cover refusals not yet staged. The Runtime's saved refusals also
        cover a completed sign-in after its callback store is replaced.
        """

        opened = self._callback_port.get_request(action.action_id)
        if opened is not None and isinstance(opened.invocation, SignInCallbackInvocation):
            asked = {source.id for source in opened.invocation.sources}
            return [connector_id for connector_id in admitted if connector_id not in asked]
        denied = {
            connector_id
            for accepted in self._callback_port.accepted_results(action.turn_id)
            for connector_id in _refused_source_ids(accepted)
        }

        return [
            connector_id
            for connector_id in admitted
            if connector_id in denied or connector_id in saved_refusals
        ]

    async def _apply(
        self,
        requested: list[str],
        admitted: list[str],
        unverified: list[str],
        answer: SignInAnswer,
        refused: list[str],
    ) -> SignInExecution:
        connected = [connector_id for connector_id in admitted if connector_id in answer.connected]
        denied = [
            connector_id
            for connector_id in admitted
            if connector_id in answer.denied and connector_id not in connected
        ]
        not_connected: dict[str, _NotConnectedReason] = {
            connector_id: "still_signed_out"
            for connector_id in admitted
            if connector_id not in connected and connector_id not in denied
        }
        found: Mapping[str, Mapping[ConnectorAccess, ConnectorAccessOutcome]] = {}
        if connected:
            try:
                found = _validated_applied_outcomes(
                    await self._host.apply_connected_connectors(connected), set(connected)
                )
            except MistralConnectorNotConnectedError as error:
                # Without outcomes, every access of the ids it names is still signed out.
                found = error.access_outcomes or {
                    connector_id: dict.fromkeys(self._access(connector_id), "known_negative")
                    for connector_id in error.connector_ids
                    if (source := self._sources.get(connector_id)) is not None and source.signable
                }
            except MistralConnectorVerificationUnavailableError as error:
                found = error.access_outcomes
        # What the host found decides each id, over the accesses this call admitted: an access
        # it confirmed stays connected (a source whose tools work while its credentials are
        # signed out reports its tools), an access it checked as signed out is signed out, and
        # one it could not check, after its retries or by leaving it out of the id's row, is
        # unverified: reported apart and never claimed either way. An id the host left out
        # entirely kept every access, as a host that confirmed all returns None.
        facts: dict[str, Mapping[ConnectorAccess, ConnectorAccessOutcome]] = {}
        checked_now = False
        kept: list[str] = []
        for connector_id in connected:
            if connector_id not in found:
                kept.append(connector_id)
                continue
            outcomes: dict[ConnectorAccess, ConnectorAccessOutcome] = {
                access: found[connector_id].get(access, "unverified")
                for access in self._access(connector_id)
            }
            facts[connector_id] = outcomes
            failed = "unverified" in outcomes.values()
            if "confirmed" in outcomes.values():
                kept.append(connector_id)
            elif not failed and connector_id not in unverified:
                not_connected[connector_id] = "still_signed_out"
            # Otherwise signed out for an access while another could not be checked: no list
            # holds the source whole, unverified accounts for it.
            checked_now = checked_now or failed
        connected = kept
        return self._result(
            requested,
            connected=connected,
            facts=facts,
            denied=denied,
            not_connected=not_connected,
            listed_unverified=set(unverified),
            refused=refused,
            next_steps=answer.next_steps,
            refresh=bool(connected) or checked_now,
        )

    def _result(
        self,
        requested: list[str],
        *,
        connected: Sequence[str] = (),
        facts: Mapping[str, Mapping[ConnectorAccess, ConnectorAccessOutcome]] | None = None,
        denied: Sequence[str] = (),
        not_connected: dict[str, _NotConnectedReason],
        listed_unverified: AbstractSet[str] = frozenset(),
        refused: Sequence[str] = (),
        next_steps: str = "",
        failure: str = "",
        refresh: bool = False,
    ) -> SignInExecution:
        """The structured result, in request order, with its text built from it.

        ``facts`` holds what the host found for each admitted access of the ids it returned a
        row for: a connected id lists only its confirmed accesses, and an ``unverified`` access
        is one the host could not check. ``listed_unverified`` holds the ids whose credentials
        were already unchecked when the connectors were last listed. An id can be both
        connected and unverified: its tools connected, its credentials could not be checked.
        An id signed out for one access while another connected or could not be checked also
        gets every outcome under ``access_outcomes``, as no list says it.

        Every such outcome is a normal result. With ``unverified`` or ``access_outcomes``,
        its content adds the JSON of the whole result after the text, so the model reads them.
        """

        facts = facts or {}
        connected_set, denied_set = set(connected), {*denied, *refused}
        # Each id's outcome for every access it gives here, a credential unchecked when listed
        # included: the one place the outcomes are read, for the lists, the text and the JSON.
        rows: dict[str, dict[ConnectorAccess, ConnectorAccessOutcome]] = {}
        for connector_id in requested:
            row = dict(facts.get(connector_id, {}))
            if connector_id in listed_unverified:
                row.setdefault("credentials", "unverified")
            if row:
                rows[connector_id] = {
                    item: row[item] for item in _CONNECTOR_ACCESSES if item in row
                }
        unverified = {
            connector_id: [item for item, outcome in row.items() if outcome == "unverified"]
            for connector_id, row in rows.items()
            if "unverified" in row.values()
        }

        def access(connector_id: str) -> list[JsonValue]:
            if connector_id in facts:
                return [
                    item
                    for item in self._access(connector_id)
                    if facts[connector_id].get(item) == "confirmed"
                ]
            return [*self._access(connector_id)]

        # Kept only for an id a list cannot say: signed out for one access while another
        # connected or could not be checked.
        mixed = {
            connector_id: row
            for connector_id, row in rows.items()
            if "known_negative" in row.values() and set(row.values()) != {"known_negative"}
        }

        connected_sources: list[JsonValue] = []
        denied_sources: list[JsonValue] = []
        not_connected_sources: list[JsonValue] = []
        lines: list[str] = []
        for connector_id in requested:
            if connector_id in connected_set:
                connected_sources.append(
                    {"type": "connector", "id": connector_id, "access": access(connector_id)}
                )
            elif connector_id in denied_set:
                denied_sources.append({"type": "connector", "id": connector_id})
            elif connector_id in not_connected:
                not_connected_sources.append(
                    {"type": "connector", "id": connector_id, "reason": not_connected[connector_id]}
                )
        for accesses, text in _CONNECTED_TEXT.items():
            labels = [self._label(item) for item in connected if tuple(access(item)) == accesses]
            if labels:
                lines.append(f"Connected {_join(labels)}: {text}.")
        # Only credentials the host confirmed: a source whose credentials could not be checked
        # gets the "could not be checked" text instead.
        with_credentials = [
            self._label(item)
            for item in connected
            if "credentials" in access(item)
            and rows.get(item, {}).get("credentials") != "unverified"
        ]
        if with_credentials:
            lines.append(confirmed_credentials_guidance(_join(with_credentials)))
        for connector_id, outcomes in mixed.items():
            signed_out = [item for item, outcome in outcomes.items() if outcome == "known_negative"]
            lines.append(
                f"{self._label(connector_id)} is still not signed in for its "
                f"{' and '.join(signed_out)}."
            )
        if denied:
            lines.append(f"The user denied {_join([self._label(item) for item in denied])}.")
        if refused:
            lines.append(
                f"The user denied {_join([self._label(item) for item in refused])} earlier in "
                "this turn, so no sign-in opened for them again."
            )
        if denied_set:
            labels = _join([self._label(item) for item in requested if item in denied_set])
            lines.append(denied_sign_in_guidance(labels))
        for reason, text in _NOT_CONNECTED_TEXT.items():
            ids = [item for item in requested if not_connected.get(item) == reason]
            if not ids:
                continue
            detail = f": {failure}" if reason == "closed" and failure else ""
            lines.append(f"{text} {_join([self._label(item) for item in ids])}{detail}.")
        listed = [item for item in requested if item in unverified and item in listed_unverified]
        # What the host could not check after the sign-in: every unverified access, but the
        # credentials of an id that were unchecked already when listed.
        checked = {
            item: [
                access
                for access in unverified[item]
                if not (item in listed_unverified and access == "credentials")
            ]
            for item in requested
            if item in unverified
        }
        if listed:
            lines.append(
                f"The credential status of {_join([self._label(item) for item in listed])} "
                "could not be checked when the connectors were last listed, so the sign-in did "
                "not cover their credentials."
            )
        if any(checked.values()):
            lines.append(
                " ".join(
                    f"The {' and '.join(accesses)} of {self._label(item)} could not be "
                    "checked after the sign-in."
                    for item, accesses in checked.items()
                    if accesses
                )
            )
        if unverified:
            lines.append(
                "Their status is checked again at the start of a later turn, less often while "
                "the checks keep failing: call request_sign_in for them in a later turn, only "
                "if they are then still not signed in."
            )
        output: dict[str, JsonValue] = {
            "connected": connected_sources,
            "denied": denied_sources,
            "not_connected": not_connected_sources,
        }
        if unverified:
            output["unverified"] = [
                {
                    "type": "connector",
                    "id": connector_id,
                    "access": [*unverified[connector_id]],
                    "retry_after_turn": True,
                }
                for connector_id in requested
                if connector_id in unverified
            ]
        if mixed:
            output["access_outcomes"] = {
                connector_id: {**outcomes} for connector_id, outcomes in mixed.items()
            }
        if next_steps:
            lines.append(next_steps)
            output["next_steps"] = next_steps
        content: list[core_protocol.ContentBlock] = [
            core_protocol.TextContentBlock(text=" ".join(lines))
        ]
        if unverified or mixed:
            # The model reads the content, not the output: give it the structured facts too.
            content.append(core_protocol.TextContentBlock(text=json.dumps(output)))
        return SignInExecution(
            ToolExecutionSucceeded(
                output=_JSON_VALUE_ADAPTER.validate_python(output), content=content
            ),
            refresh=refresh,
        )

    def _refusal(self, connector_ids: Sequence[str], *, others: bool) -> ToolExecutionResult:
        """Refuse a sign-in to known sources that have no access the user can sign in to."""

        reasons = []
        for connector_id in connector_ids:
            descriptors = self._sources[connector_id].blocked
            failed = next((item for item in descriptors if item.mcp_failed), None)
            if failed is not None and failed.status == "unavailable":
                reasons.append(
                    f"{self._label(connector_id)} was temporarily unavailable when the "
                    f"connectors were last listed ({failed.unavailable_reason}); they are listed "
                    "again at the start of a later turn, less often while that keeps failing"
                )
            elif failed is not None:
                reasons.append(
                    f"{self._label(connector_id)} is unavailable: {failed.unsupported_reason}"
                )
            else:
                reasons.append(f"{self._label(connector_id)} cannot be signed in to from here")
        message = f"The user cannot sign in to these sources now: {'; '.join(reasons)}."
        if others:
            message += " Call request_sign_in again without them."
        # Outside the sign-in's domain, as an unknown id: invalid arguments, saying why.
        return _tool_failure("invalid_arguments", message)

    def _access(self, connector_id: str) -> list[ConnectorAccess]:
        """What the connector gives once connected: its MCP tools, credentials, or both."""

        descriptors = self._sources[connector_id].signable
        access: list[ConnectorAccess] = []
        if any(not descriptor.auth_only for descriptor in descriptors):
            access.append("tools")
        if any(descriptor.auth_only for descriptor in descriptors):
            access.append("credentials")
        return access

    def _name(self, connector_id: str) -> str:
        source = self._sources[connector_id]
        if source.signable or source.blocked:
            return (source.signable or source.blocked)[0].name
        assert source.unverified is not None  # Every known id has a descriptor.
        return source.unverified.name

    def _label(self, connector_id: str) -> str:
        return f"{self._name(connector_id)} ({connector_id})"


def _join(labels: Sequence[str]) -> str:
    return ", ".join(labels)


def denied_sign_in_guidance(labels: str) -> str:
    """What the model does once the user refused a sign-in: the refusal holds for this turn
    and these sources only, so connected sources, public access and other work go on."""

    return (
        f"Do not request a sign-in to {labels} again or look for other credentials for them in "
        "this turn. Tell the user what is still blocked, and continue with work that does not "
        "need it, including public access that works. If an attempt without this sign-in fails "
        "on the same protected resource, do not keep trying other routes to it."
    )


def confirmed_credentials_guidance(labels: str) -> str:
    """What the model does once credentials are confirmed: a sign-in cannot grant access the
    account lacks, so a repeated access error is reported, not worked around by rewiring the
    credentials the sandbox already applies. The result carries no operation, so the retry is
    conditional and at most once; a transient error is left out of the stopping rule."""

    return (
        f"For an operation blocked before this sign-in to {labels}, you may retry it once, only "
        "if it is safe to repeat. If the same access-denied or not-found error persists, stop "
        "troubleshooting authentication, credentials, credential helpers and proxies for that "
        "resource in this turn. Do not inspect, extract or re-wire existing credentials, seek "
        "substitutes, or keep trying routes to the same protected resource. Explain the actual "
        "error without claiming its cause is certain: resource permissions or existence may "
        "need checking. Give a clear answer for the blocked part and continue unrelated work "
        "and public access that works. This stopping rule does not apply to a transient network "
        "or rate-limit error."
    )


def build_sign_in_handler(
    snapshots: Sequence[MistralConnectorSourceSnapshotResult],
    host: MistralConnectorHost | None,
    *,
    callback_port: CapabilityCallbackPort | None,
    callback_timeout: timedelta,
    lists_sources: bool = False,
) -> ConnectorSignInHandler | None:
    """The sign-in handler of one capability revision, or None when it offers no sign-in.

    It takes the connectors not signed in, and those signed in, which a sign-in reconnects.
    It also knows the eligible credentials whose status could not be checked, and the other
    listed connectors, so a call naming one gets a truthful answer and opens no sign-in.
    """

    connectors: list[MistralConnectorDescriptor] = []
    unverified: list[MistralConnectorDescriptor] = []
    blocked: list[MistralConnectorDescriptor] = []
    failed_mcp: list[MistralConnectorDescriptor] = []
    for snapshot in snapshots:
        if not isinstance(snapshot, MistralConnectorSourceSnapshot):
            continue
        interactive = snapshot.configuration.authentication == "interactive"
        for connector in snapshot.connectors:
            if not interactive or not _can_sign_in(snapshot.configuration, connector):
                blocked.append(connector)
            elif connector.status in {"authenticated", "unauthenticated"}:
                connectors.append(connector)
            elif connector.auth_only and connector.status == "unavailable":
                unverified.append(connector)
            else:
                if connector.mcp_failed:
                    failed_mcp.append(connector)
                blocked.append(connector)
    if not connectors:
        return None
    if host is None:
        raise ValueError("connector sign-in requires a MistralConnectorHost")
    if callback_port is None:
        raise ValueError("connector sign-in requires a callback port")
    return ConnectorSignInHandler(
        host=host,
        connectors=connectors,
        callback_port=callback_port,
        callback_timeout=callback_timeout,
        lists_sources=lists_sources,
        unverified=unverified,
        blocked=blocked,
        failed_mcp=failed_mcp,
    )


class MistralConnectorsStillUnavailableError(Exception):
    """The connector catalog failed when last listed and was not listed again."""


@runtime_checkable
class CredentialsOnlyConnectorHost(Protocol):
    """A connector host that may list ``auth_only`` credentials without any MCP selection."""

    def offers_credentials_only_connectors(self) -> bool:
        """Whether this Session's host lists credentials the user may sign in to."""
        ...


type MistralConnectorListing = MistralConnectorHostListing | Exception
"""A connector listing already made: the descriptors, or the error the host raised."""


async def list_mistral_connectors(
    configuration: MistralConnectorConfiguration | None,
    host: MistralConnectorHost,
) -> MistralConnectorListing | None:
    """List what `prepare_mistral_connectors` lists, for a Host that lists ahead of it.

    Pass the result as its `known_listing`. None when there is nothing to list. A validation
    error or a missing connector raises, as it fails the Session; any other error is returned,
    and gives an unavailable catalog.
    """

    listing_configuration = connector_listing_configuration(configuration, host)
    if listing_configuration is None:
        return None
    return await _list_connectors(listing_configuration, host)


def connector_listing_configuration(
    configuration: MistralConnectorConfiguration | None,
    host: MistralConnectorHost | None,
) -> MistralConnectorConfiguration | None:
    """The configuration a Session lists its connectors with; None when it has none."""

    if configuration is not None:
        return configuration
    if isinstance(host, CredentialsOnlyConnectorHost) and host.offers_credentials_only_connectors():
        # No MCP connector is configured, but the host offers sign-in for credentials only:
        # select no MCP connector, so only its credentials-only descriptors are admitted.
        return MistralConnectorConfiguration(
            selection=ConnectorAllowlistSelection(connector_ids=[])
        )
    return None


async def _list_connectors(
    configuration: MistralConnectorConfiguration, host: MistralConnectorHost
) -> MistralConnectorListing:
    try:
        return await host.list_connectors(configuration)
    except asyncio.CancelledError:
        raise
    except Exception as error:
        if isinstance(error, ValidationError | MistralConnectorNotFoundError):
            raise
        _log_listing_failure("mistral_connectors_unavailable", error)
        return error


async def prepare_mistral_connectors(
    configuration: MistralConnectorConfiguration | None,
    host: MistralConnectorHost | None,
    *,
    known_listing: MistralConnectorListing | None = None,
) -> PreparedMistralConnectors:
    """Prepare the connectors' tools and notices, listing them unless `known_listing` is given."""

    listing_configuration = connector_listing_configuration(configuration, host)
    if listing_configuration is None:
        return PreparedMistralConnectors(sign_in=False, snapshots=[], notices=[], mcp_sources=[])
    configuration = listing_configuration
    if host is None:
        raise ValueError("Mistral connectors require a MistralConnectorHost")
    listed = (
        known_listing if known_listing is not None else await _list_connectors(configuration, host)
    )
    if isinstance(listed, Exception):
        return _unavailable_catalog(configuration)
    catalog = MistralConnectorCatalog.from_listing(listed)
    catalog_unavailable = catalog.mcp_catalog_status == "unavailable"
    selected = _select_connectors(configuration, catalog.connectors)
    mcp_sources: list[McpSourceConfiguration] = []
    # One notice per connector id: a connector with MCP tools and auth_only credentials has two
    # descriptors, and the model signs in to it once. A not-signed-in descriptor's notice wins,
    # since it is the one that tells the model how to sign in, except over a failed MCP
    # interface: its HTTP fallback adds authentication, not tools. A credential the user can
    # sign in to beside a failed MCP interface gets one notice that says both.
    notices: dict[str, CapabilitySourceNotice] = {
        notice.source_id: notice
        for notice in (_unavailable_catalog(configuration).notices if catalog_unavailable else [])
    }
    mcp_catalogs = _given_tool_catalogs(selected)
    failed_mcp = {connector.id: connector for connector in selected if connector.mcp_failed}
    unauthenticated: list[MistralConnectorDescriptor] = []
    for connector in selected:
        if connector.status == "authenticated":
            if connector.auth_only:
                # Its credentials serve the Session's commands; it has no MCP tools to mount.
                continue
            if connector.mcp_source is None:
                raise AssertionError("connector validation requires an authenticated MCP source")
            # Connector tools are programmatic; only the tools the configuration names change.
            mcp_sources.append(
                connector.mcp_source.model_copy(
                    update={
                        "model_access": "programmatic",
                        "tool_model_access": configuration.tool_model_access.get(connector.id, {}),
                    }
                )
            )
            continue
        if connector.status == "unauthenticated":
            if _can_sign_in(configuration, connector):
                unauthenticated.append(connector)
            if isinstance(configuration.selection, ConnectorAllSelection):
                # Every catalog connector the user has not connected is listed here: one
                # notice each would flood the model. With interactive sign-in, the model
                # still finds them with list_unauthenticated_sources.
                continue
        outage = failed_mcp.get(connector.id) if connector.auth_only else None
        if outage is not None:
            if connector.status != "unauthenticated" or not _can_sign_in(configuration, connector):
                # The MCP outage notice says what the model can act on.
                continue
            notice = _combined_notice(
                _connector_notice(outage, configuration),
                connector,
            )
            notices[notice.source_id] = notice
            continue
        notice = _connector_notice(connector, configuration)
        # A failed MCP twin never has status "unauthenticated", so it never replaces the
        # combined notice of an auth_only twin listed before it.
        if notice.source_id not in notices or connector.status == "unauthenticated":
            notices[notice.source_id] = notice
    interactive = configuration.authentication == "interactive"
    sign_in = interactive and bool(unauthenticated)
    return PreparedMistralConnectors(
        sign_in=sign_in,
        reconnect=interactive
        and any(
            connector.status == "authenticated" and _can_sign_in(configuration, connector)
            for connector in selected
        ),
        list_unauthenticated_sources=(
            sign_in and isinstance(configuration.selection, ConnectorAllSelection)
        ),
        snapshots=[
            MistralConnectorSourceSnapshot(
                configuration=configuration,
                connectors=[
                    connector.model_copy(update={"tool_catalog": None}) for connector in selected
                ],
                catalog_unavailable=catalog_unavailable,
            )
        ],
        notices=list(notices.values()),
        mcp_sources=mcp_sources,
        mcp_catalogs=mcp_catalogs,
    )


def saved_connector_listing(
    snapshot: MistralConnectorSourceSnapshotResult,
) -> MistralConnectorListing:
    """The listing `snapshot` saved, to prepare its connectors from without listing again."""

    if isinstance(snapshot, FailedMistralConnectorSourceSnapshot):
        return MistralConnectorsStillUnavailableError()
    return MistralConnectorCatalog(
        connectors=snapshot.connectors,
        mcp_catalog_status="unavailable" if snapshot.catalog_unavailable else "available",
    )


def connector_snapshot(
    materialization: SessionMaterialization,
) -> MistralConnectorSourceSnapshotResult | None:
    """The connector snapshot `materialization` saved; None when it lists no connectors."""

    for snapshot in materialization.source_snapshots:
        if isinstance(
            snapshot, MistralConnectorSourceSnapshot | FailedMistralConnectorSourceSnapshot
        ):
            return snapshot
    return None


def unchanged_connector_listings(
    previous: SessionMaterialization, configuration: MistralConnectorConfiguration | None
) -> tuple[MistralConnectorListing, dict[str, McpSourceListing]] | None:
    """The connector listing `previous` saved, and its connectors' MCP tools, when it listed
    with `configuration`: the agent's connectors and its plugins' declarations unchanged, in
    any order, as the selection reads them (`_select_connectors`)."""

    snapshot = connector_snapshot(previous)
    if (
        snapshot is None
        or configuration is None
        or _listing_inputs_key(snapshot.configuration) != _listing_inputs_key(configuration)
    ):
        return None
    source_ids = {
        connector.mcp_source.id
        for connector in (
            snapshot.connectors if isinstance(snapshot, MistralConnectorSourceSnapshot) else ()
        )
        if connector.mcp_source is not None
    }
    tools = known_mcp_listings(
        [
            saved
            for saved in previous.source_snapshots
            if isinstance(saved, McpSourceSnapshot | FailedMcpSourceSnapshot)
            and saved.source.id in source_ids
        ],
        {},
        previous.source_notices,
    )
    return saved_connector_listing(snapshot), tools


def _listing_inputs_key(configuration: MistralConnectorConfiguration) -> object:
    """What a connector listing depends on, with the ids its lists hold as sets."""

    selection = configuration.selection
    return (
        selection.type,
        frozenset(selection.connector_ids)
        if isinstance(selection, ConnectorAllowlistSelection)
        else None,
        tuple(sorted(configuration.credential_names.items())),
        configuration.authentication,
        configuration.execution_identity,
        frozenset(configuration.plugin_connectors),
        frozenset(
            (connector_id, frozenset(tools))
            for connector_id, tools in configuration.plugin_connector_tools.items()
        ),
        # The names, not the accesses: a fresh listing checks each name against the connector's
        # tools, and a name it lacks adds a notice that a saved listing would not.
        frozenset(
            (connector_id, frozenset(tools))
            for connector_id, tools in configuration.tool_model_access.items()
        ),
    )


def has_unavailable_connectors(snapshot: MistralConnectorSourceSnapshotResult) -> bool:
    """Whether a later listing may change this snapshot: the catalog or a connector failed."""

    if isinstance(snapshot, FailedMistralConnectorSourceSnapshot):
        return True
    return snapshot.catalog_unavailable or any(
        connector.status == "unavailable" for connector in snapshot.connectors
    )


async def list_connector_catalog(
    snapshot: MistralConnectorSourceSnapshotResult,
    host: MistralConnectorHost,
    *,
    mounted_source_ids: AbstractSet[str] = frozenset(),
) -> MistralConnectorCatalog | None:
    """List the connectors of `snapshot`'s configuration again, as the host answers; None when
    listing failed. A source in `mounted_source_ids` keeps its saved tools, so the host may
    leave its tool catalog out."""

    try:
        return MistralConnectorCatalog.from_listing(
            await host.list_connectors(
                snapshot.configuration, without_tool_catalogs=mounted_source_ids
            )
        )
    except asyncio.CancelledError:
        raise
    except Exception as error:  # noqa: BLE001 - a failed listing leaves the catalog as it is.
        log_connector_probe_failure(error)
        return None


def keep_mounted_connectors(
    snapshot: MistralConnectorSourceSnapshotResult, catalog: MistralConnectorCatalog
) -> MistralConnectorHostListing:
    """The listing to install from `catalog`, listed again for `snapshot`.

    A connector whose MCP interface `snapshot` mounted keeps its descriptor when `catalog`
    finds it unavailable, and when a catalog that failed to list leaves it out: that failure
    says nothing about its tools.
    """

    catalog_unavailable = catalog.mcp_catalog_status == "unavailable"
    listed = catalog.connectors
    if isinstance(snapshot, FailedMistralConnectorSourceSnapshot):
        return catalog if catalog_unavailable else listed
    # A credential takes its fresh status: an old "authenticated" would admit and claim
    # credentials no one could check, and stop the recovery that checks them again.
    installed = {
        (connector.id, connector.auth_only): connector
        for connector in snapshot.connectors
        if connector.status == "authenticated" and not connector.auth_only
    }
    merged = [
        installed[(connector.id, connector.auth_only)]
        if connector.status == "unavailable" and (connector.id, connector.auth_only) in installed
        else connector
        for connector in listed
    ]
    if not catalog_unavailable:
        # A successful catalog that leaves a connector out has removed it.
        return merged
    # A catalog that failed to list leaves out the connectors it would have discovered; that
    # absence says nothing about their tools, so the mounted ones stay.
    listed_keys = {(connector.id, connector.auth_only) for connector in listed}
    merged.extend(connector for key, connector in installed.items() if key not in listed_keys)
    return catalog.model_copy(update={"connectors": merged})


def given_tool_source_ids(
    snapshot: MistralConnectorSourceSnapshotResult, listing: MistralConnectorHostListing
) -> frozenset[str]:
    """The MCP sources of the connectors `snapshot`'s configuration selects whose tools
    `listing` carries: preparing from `listing` gives them those tools, whatever their own
    listing says."""

    return frozenset(
        _given_tool_catalogs(
            _select_connectors(
                snapshot.configuration, MistralConnectorCatalog.from_listing(listing).connectors
            )
        )
    )


def _given_tool_catalogs(
    connectors: list[MistralConnectorDescriptor],
) -> dict[str, McpToolCatalog]:
    return {
        connector.mcp_source.id: connector.tool_catalog
        for connector in connectors
        if connector.status == "authenticated"
        and not connector.auth_only
        and connector.mcp_source is not None
        and connector.tool_catalog is not None
    }


def unavailable_connector_ids(
    snapshot: MistralConnectorSourceSnapshotResult, catalog: MistralConnectorCatalog
) -> frozenset[str]:
    """The ids of the connectors `snapshot`'s configuration selects that `catalog` lists as
    unavailable."""

    return frozenset(
        connector.id
        for connector in _select_connectors(snapshot.configuration, catalog.connectors)
        if connector.status == "unavailable"
    )


async def list_recovered_connectors(
    snapshot: MistralConnectorSourceSnapshotResult,
    host: MistralConnectorHost | None,
    *,
    mounted_source_ids: AbstractSet[str] = frozenset(),
) -> MistralConnectorHostListing | None:
    """List the connectors again; the listing if it recovers a failure of `snapshot`, else None.

    The catalog recovers when it lists at all; a connector recovers when its status is no longer
    "unavailable". The caller bounds the wait: the host may retry rate limits for a while.
    """

    if host is None or not has_unavailable_connectors(snapshot):
        return None
    listed = await list_connector_catalog(snapshot, host, mounted_source_ids=mounted_source_ids)
    if listed is None:
        return None
    listing = keep_mounted_connectors(snapshot, listed)
    if isinstance(snapshot, FailedMistralConnectorSourceSnapshot):
        return listing
    catalog = MistralConnectorCatalog.from_listing(listing)
    statuses = {
        (connector.id, connector.auth_only): connector.status for connector in catalog.connectors
    }
    recovered = (
        snapshot.catalog_unavailable and catalog.mcp_catalog_status != "unavailable"
    ) or any(
        connector.status == "unavailable"
        and statuses.get((connector.id, connector.auth_only), "unavailable") != "unavailable"
        for connector in snapshot.connectors
    )
    return listing if recovered else None


def omit_tool_catalogs(
    listing: MistralConnectorHostListing, source_ids: AbstractSet[str]
) -> MistralConnectorHostListing:
    """Return `listing`, in the same shape, without the tool catalogs of the MCP sources
    `source_ids` names."""

    def omitted(connectors: list[MistralConnectorDescriptor]) -> list[MistralConnectorDescriptor]:
        return [
            connector.model_copy(update={"tool_catalog": None})
            if connector.mcp_source is not None and connector.mcp_source.id in source_ids
            else connector
            for connector in connectors
        ]

    if isinstance(listing, MistralConnectorCatalog):
        return listing.model_copy(update={"connectors": omitted(listing.connectors)})
    return omitted(listing)


def log_connector_probe_failure(error: Exception) -> None:
    """Log a probe of the connectors that failed or ran out of time."""
    _log_listing_failure("mistral_connectors_probe_failed", error)


def _log_listing_failure(event: str, error: Exception) -> None:
    # The notice tells the model and the public history only that the tools are unavailable
    # (ADR 0012 keeps internal errors out of it). The log is where the cause is diagnosed, and
    # the only signal an in-process caller gets. It names the error's type and status, never its
    # message: that can echo a URL, a path or a query.
    # A diagnostic line never changes the catalog or the probe's result.
    with contextlib.suppress(Exception):
        status_code = getattr(error, "status_code", None)
        logger.warning(
            event,
            source_id=MISTRAL_CONNECTORS_SOURCE_ID,
            error_type=type(error).__name__,
            status_code=status_code if isinstance(status_code, int) else None,
        )


def _unavailable_catalog(configuration: MistralConnectorConfiguration) -> PreparedMistralConnectors:
    return PreparedMistralConnectors(
        sign_in=False,
        snapshots=[
            FailedMistralConnectorSourceSnapshot(
                configuration=configuration,
                failure_code="connector_catalog_unavailable",
            )
        ],
        notices=[
            CapabilitySourceNotice(
                source_id=MISTRAL_CONNECTORS_SOURCE_ID,
                public_message="Mistral connector tools are temporarily unavailable.",
                context_message=(
                    "Mistral connector tools are temporarily unavailable. They may come back "
                    "later in this session."
                ),
            )
        ],
        mcp_sources=[],
    )


def _connector_notice(
    connector: MistralConnectorDescriptor,
    configuration: MistralConnectorConfiguration,
) -> CapabilitySourceNotice:
    """The notice for one connector whose tools cannot be used now."""

    name = repr(connector.name)
    if connector.status == "unsupported":
        reason = connector.unsupported_reason
        public_message = f"Connector {name} is unavailable: {reason}"
        # Named again rather than "its": a reason can end with another connector's name, such as a
        # suggested spelling, and the model then reads "its" as that one.
        context_message = (
            f"{public_message} The tools of connector {name} cannot be used in this session."
        )
    elif connector.status == "unavailable":
        reason = connector.unavailable_reason
        if connector.auth_only:
            public_message = (
                f"Credential status for connector {name} could not be checked: {reason}"
            )
            context_message = public_message
        else:
            public_message = f"Connector {name} is temporarily unavailable: {reason}"
            context_message = f"{public_message} Its tools may come back later in this session."
    elif connector.status == "unauthenticated":
        reason = None
        public_message = f"Connector {name} is not signed in."
        context_message = (
            f"Connector {name} is not signed in. Call request_sign_in with "
            f'{{"sources": [{{"type": "connector", "id": "{connector.id}"}}]}} '
            "to ask the user to sign in."
            if configuration.authentication == "interactive"
            and _can_sign_in(configuration, connector)
            else f"Connector {name} is not signed in, so its "
            f"{'credentials' if connector.auth_only else 'tools'} cannot be used in this session."
        )
    else:
        raise AssertionError(f"connector {connector.id!r} needs no notice")
    return CapabilitySourceNotice(
        source_id=f"{MISTRAL_CONNECTORS_SOURCE_ID}:{connector.id}",
        public_message=public_message,
        context_message=context_message,
        connector=ConnectorNoticeDetails(
            connector=connector.name, status=connector.status, reason=reason
        ),
    )


def _combined_notice(
    outage: CapabilitySourceNotice,
    credential: MistralConnectorDescriptor,
) -> CapabilitySourceNotice:
    """One notice for a failed MCP interface and the signed-out credential of the same id.

    It keeps the outage's status, so a client still sees the tools are not there, and adds
    what the model can do: sign in for the credentials.
    """

    sign_in = (
        f"Its credentials, {credential.name!r}, are not signed in. Call request_sign_in with "
        f'{{"sources": [{{"type": "connector", "id": "{credential.id}"}}]}} '
        "to ask the user to sign in for them."
    )
    return outage.model_copy(
        update={
            "public_message": f"{outage.public_message} Its credentials are not signed in.",
            "context_message": f"{outage.context_message} {sign_in}",
        }
    )


def _can_sign_in(
    configuration: MistralConnectorConfiguration,
    connector: MistralConnectorDescriptor,
) -> bool:
    """Whether ``request_sign_in`` may ask the user for this connector."""

    return not connector.auth_only or _signs_in_credentials(configuration, connector)


def _signs_in_credentials(
    configuration: MistralConnectorConfiguration,
    connector: MistralConnectorDescriptor,
) -> bool:
    """Whether the user may sign in for an ``auth_only`` connector's credentials.

    The host lists credentials only for connectors the Session may sign in to; the Runtime
    still requires the Session user's own credential: not a named credential and not the
    deployment identity.
    """

    return (
        connector.id not in configuration.credential_names
        and configuration.execution_identity == "auto"
    )


def _select_connectors(
    configuration: MistralConnectorConfiguration,
    connectors: list[MistralConnectorDescriptor],
) -> list[MistralConnectorDescriptor]:
    if isinstance(configuration.selection, ConnectorAllSelection):
        return connectors
    allowed = set(configuration.selection.connector_ids)
    # A credentials-only descriptor is the host's own eligibility answer, not an MCP selection,
    # and so is a connector the host matched to a plugin's declaration.
    by_plugin = bool(configuration.plugin_connectors)
    return [
        connector
        for connector in connectors
        if connector.auth_only
        or connector.id in allowed
        or (by_plugin and connector.declared_by_plugin)
    ]


def _invalid_arguments(tool: str) -> ToolExecutionResult:
    return _tool_failure("invalid_arguments", f"{tool} got arguments outside its input schema")


def _tool_failure(code: str, message: str) -> ToolExecutionResult:
    return build_tool_execution_failure(message, code=code)


def _format_connector_ids(connector_ids: Sequence[str]) -> str:
    return ", ".join(connector_ids)


def mounted_connectors(revision: SessionMaterialization) -> dict[UUID, MountedConnector]:
    """The Mistral connectors ``revision`` mounts, by connector ID.

    Only a connected connector carries an MCP source, so one the user has not connected is absent.
    """

    groups = {group.name: group for group in revision.core_capabilities.tool_groups}
    mounted: dict[UUID, MountedConnector] = {}
    for snapshot in revision.source_snapshots:
        if not isinstance(snapshot, MistralConnectorSourceSnapshot):
            continue
        for connector in snapshot.connectors:
            source = connector.mcp_source
            if not isinstance(source, McpHostSourceConfiguration) or source.integration is None:
                continue
            try:
                connector_id = UUID(source.integration.id)
            except ValueError:
                continue
            # Connector tools are programmatic only, so the model calls them through their group.
            group = groups.get(normalize_core_tool_identifier(source.namespace))
            mounted[connector_id] = MountedConnector(
                title=source.integration.display_name or source.integration.name,
                tool_group=group.name if group is not None and group.tools else None,
            )

    return mounted


__all__ = [
    "LIST_UNAUTHENTICATED_SOURCES_TOOL",
    "MISTRAL_CONNECTORS_SOURCE_ID",
    "REQUEST_SIGN_IN_TOOL",
    "ConnectorSignInHandler",
    "CredentialsOnlyConnectorHost",
    "MistralConnectorHost",
    "MistralConnectorCatalog",
    "MistralConnectorHostListing",
    "MistralConnectorListing",
    "MistralConnectorNotConnectedError",
    "MistralConnectorVerificationUnavailableError",
    "ConnectorAccess",
    "ConnectorAccessOutcome",
    "MistralConnectorNotFoundError",
    "MistralConnectorsStillUnavailableError",
    "PreparedMistralConnectors",
    "build_sign_in_handler",
    "confirmed_credentials_guidance",
    "denied_sign_in_guidance",
    "has_unavailable_connectors",
    "list_mistral_connectors",
    "list_recovered_connectors",
    "log_connector_probe_failure",
    "mounted_connectors",
    "omit_tool_catalogs",
    "prepare_mistral_connectors",
]
