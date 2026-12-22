"""The listings of the Sessions a local manager holds, and their stateless cursors."""

import base64
import binascii
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType

from pydantic import ValidationError

from ...runtime.agents.control_plane import SESSION_NOT_FOUND, SessionControlPlaneError
from .local_record import LocalSessionProcedureError, LocalSessionRecord
from .models.base import SessionModel
from .models.state import Session
from .procedures.session import (
    CatalogListParams,
    CatalogListResponse,
    DirectChildrenScope,
    RootsScope,
    SubagentSession,
    SubagentsListParams,
    SubagentsListResponse,
    TreeScope,
)

_EMPTY_ORDERS: Mapping[str, int] = MappingProxyType({})


@dataclass(frozen=True, slots=True)
class ListedSession:
    """Catalog metadata of an unloaded child Session ready for listing."""

    session_id: str
    root_session_id: str
    parent_session_id: str
    name: str
    config_name: str | None
    agent_path: str
    creation_order: int
    session: Session


class ListingContext(SessionModel):
    owner: str
    procedure: str
    scope: str
    order: str


class _ListingCursor(SessionModel):
    context: ListingContext
    after_session_id: str


def encode_listing_cursor(context: ListingContext, session_id: str) -> str:
    payload = _ListingCursor(context=context, after_session_id=session_id)
    return base64.urlsafe_b64encode(payload.model_dump_json().encode()).decode()


def decode_listing_cursor(cursor: str | None, context: ListingContext) -> str | None:
    if cursor is None:
        return None
    try:
        raw = base64.b64decode(cursor, altchars=b"-_", validate=True)
        payload = _ListingCursor.model_validate_json(raw)
    except (ValueError, binascii.Error, ValidationError) as error:
        raise LocalSessionProcedureError("Invalid Session listing cursor") from error
    if payload.context != context:
        raise LocalSessionProcedureError("Session listing cursor belongs to another listing")
    return payload.after_session_id


def require_record(
    records: Mapping[str, LocalSessionRecord], session_id: str
) -> LocalSessionRecord:
    record = records.get(session_id)
    if record is None:
        raise SessionControlPlaneError(SESSION_NOT_FOUND, f"Unknown local Session {session_id!r}")
    return record


def _require_creation_order(
    records: Mapping[str, LocalSessionRecord],
    unloaded_orders: Mapping[str, int],
    session_id: str,
) -> int:
    record = records.get(session_id)
    if record is not None:
        return record.creation_order
    order = unloaded_orders.get(session_id)
    if order is not None:
        return order
    raise SessionControlPlaneError(SESSION_NOT_FOUND, f"Unknown local Session {session_id!r}")


def list_subagents(
    records: Mapping[str, LocalSessionRecord],
    params: SubagentsListParams,
    owner: str,
    *,
    unloaded: Sequence[ListedSession] = (),
    unloaded_orders: Mapping[str, int] = _EMPTY_ORDERS,
) -> SubagentsListResponse:
    """Page the admitted children of one Session, newest first."""
    _require_creation_order(records, unloaded_orders, params.parent_session_id)
    context = ListingContext(
        owner=owner,
        procedure="app_server/subagents/list",
        scope=params.parent_session_id,
        order="creation_descending",
    )
    after_id = decode_listing_cursor(params.page.cursor, context)
    after = (
        _require_creation_order(records, unloaded_orders, after_id)
        if after_id is not None
        else None
    )
    entries: list[tuple[int, str, SubagentSession]] = [
        (
            record.creation_order,
            record.session_id,
            SubagentSession(
                session=record.state.session.model_copy(deep=True),
                name=record.name,
                config_name=record.config_name,
                agent_path=record.agent_path,
            ),
        )
        for record in records.values()
        if record.parent_session_id == params.parent_session_id
        and record.child_admitted
        and record.state is not None
        and record.name is not None
        and (after is None or record.creation_order < after)
    ]
    entries.extend(
        (
            child.creation_order,
            child.session_id,
            SubagentSession(
                session=child.session.model_copy(deep=True),
                name=child.name,
                config_name=child.config_name,
                agent_path=child.agent_path,
            ),
        )
        for child in unloaded
        if child.parent_session_id == params.parent_session_id
        and (after is None or child.creation_order < after)
    )
    entries.sort(key=lambda item: item[0], reverse=True)
    selected = entries[: params.page.limit]
    return SubagentsListResponse(
        items=[item[2] for item in selected],
        next_cursor=encode_listing_cursor(context, selected[-1][1])
        if len(entries) > params.page.limit
        else None,
    )


def list_catalog(
    records: Mapping[str, LocalSessionRecord],
    params: CatalogListParams,
    owner: str,
    *,
    unloaded: Sequence[ListedSession] = (),
    unloaded_orders: Mapping[str, int] = _EMPTY_ORDERS,
) -> CatalogListResponse:
    """Page the held Sessions of one catalog scope, newest created first."""
    scope = params.scope
    match scope:
        case DirectChildrenScope(parent_session_id=parent_id):
            _require_creation_order(records, unloaded_orders, parent_id)
        case TreeScope(root_session_id=root_id):
            if root_id in unloaded_orders or (
                require_record(records, root_id).parent_session_id is not None
            ):
                raise LocalSessionProcedureError("Tree scope requires a root Session")
    context = ListingContext(
        owner=owner,
        procedure="app_server/catalog/list",
        scope=f"{scope.model_dump_json()}:{params.include_archived}",
        order="creation_descending",
    )
    after_id = decode_listing_cursor(params.page.cursor, context)
    after = (
        _require_creation_order(records, unloaded_orders, after_id)
        if after_id is not None
        else None
    )
    entries: list[tuple[int, str, Session]] = [
        (record.creation_order, record.session_id, record.state.session)
        for record in records.values()
        if record.state is not None
        and is_listed(record)
        and (params.include_archived or record.state.session.archived_at is None)
        and (after is None or record.creation_order < after)
        and (
            (isinstance(scope, RootsScope) and record.parent_session_id is None)
            or (
                isinstance(scope, DirectChildrenScope)
                and record.parent_session_id == scope.parent_session_id
            )
            or (isinstance(scope, TreeScope) and record.root_session_id == scope.root_session_id)
        )
    ]
    if not isinstance(scope, RootsScope):
        entries.extend(
            (child.creation_order, child.session_id, child.session)
            for child in unloaded
            if (params.include_archived or child.session.archived_at is None)
            and (after is None or child.creation_order < after)
            and (
                (
                    isinstance(scope, DirectChildrenScope)
                    and child.parent_session_id == scope.parent_session_id
                )
                or (isinstance(scope, TreeScope) and child.root_session_id == scope.root_session_id)
            )
        )
    entries.sort(key=lambda item: item[0], reverse=True)
    selected = entries[: params.page.limit]
    return CatalogListResponse(
        items=[item[2].model_copy(deep=True) for item in selected],
        next_cursor=encode_listing_cursor(context, selected[-1][1])
        if len(entries) > params.page.limit
        else None,
    )


def listed_session_ids(
    records: Mapping[str, LocalSessionRecord],
    *,
    unloaded_orders: Mapping[str, int] = _EMPTY_ORDERS,
) -> list[str]:
    """The IDs of every Session the catalog lists, archived ones included, oldest first."""
    listed: list[tuple[int, str]] = [
        (record.creation_order, record.session_id)
        for record in records.values()
        if record.state is not None and is_listed(record)
    ]
    listed.extend((order, session_id) for session_id, order in unloaded_orders.items())
    listed.sort(key=lambda item: item[0])
    return [session_id for _order, session_id in listed]


def is_listed(record: LocalSessionRecord) -> bool:
    """Whether a catalog scope lists ``record``: a root always, a child once its first Turn was
    admitted."""
    return record.parent_session_id is None or record.child_admitted
