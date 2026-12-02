from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.act_on_plugin_guard_hit_action import ActOnPluginGuardHitAction
from ...models.act_on_plugin_guard_hit_body import ActOnPluginGuardHitBody
from ...models.error import Error
from ...models.plugin_guard_hit import PluginGuardHit
from ...types import UNSET, Response, Unset


def _get_kwargs(
    hit_id: UUID,
    action: ActOnPluginGuardHitAction,
    *,
    body: ActOnPluginGuardHitBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/plugin-guard/hits/{hit_id}/{action}".format(
            hit_id=quote(str(hit_id), safe=""),
            action=quote(str(action), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PluginGuardHit | None:
    if response.status_code == 200:
        response_200 = PluginGuardHit.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PluginGuardHit]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    hit_id: UUID,
    action: ActOnPluginGuardHitAction,
    *,
    client: AuthenticatedClient | Client,
    body: ActOnPluginGuardHitBody | Unset = UNSET,
) -> Response[Error | PluginGuardHit]:
    """Put a quarantined finding back, dismiss a finding, quarantine a reported one now, or tell the owner
    a notice was our mistake (staff, audit-logged).

     `restore` moves a quarantined folder or file back to where it was (refused if something is already
    there); `quarantine` moves a reported finding out now; `dismiss` closes a finding as a false
    positive; `retract` (D43000) e-mails the owner of a DISMISSED finding they were already told about
    that it was our mistake and needs nothing from them - once per finding, and not withheld by the
    customer-notice switch. `409` when the finding is not in a state the action needs, or when the
    server REFUSED the move for a reason a retry cannot cure (an application folder, a folder bigger
    than any kit, a path through a link; the refusal says which). A staff `quarantine` of a CONFIRMED
    kit folder directly beside a WordPress root may move it (never wp-admin, wp-includes, wp-content,
    cgi-bin or .well-known); the automatic quarantine never does. `503` when the server did not answer
    (nothing changed; try again).

    Args:
        hit_id (UUID):
        action (ActOnPluginGuardHitAction):
        body (ActOnPluginGuardHitBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginGuardHit]
    """

    kwargs = _get_kwargs(
        hit_id=hit_id,
        action=action,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    hit_id: UUID,
    action: ActOnPluginGuardHitAction,
    *,
    client: AuthenticatedClient | Client,
    body: ActOnPluginGuardHitBody | Unset = UNSET,
) -> Error | PluginGuardHit | None:
    """Put a quarantined finding back, dismiss a finding, quarantine a reported one now, or tell the owner
    a notice was our mistake (staff, audit-logged).

     `restore` moves a quarantined folder or file back to where it was (refused if something is already
    there); `quarantine` moves a reported finding out now; `dismiss` closes a finding as a false
    positive; `retract` (D43000) e-mails the owner of a DISMISSED finding they were already told about
    that it was our mistake and needs nothing from them - once per finding, and not withheld by the
    customer-notice switch. `409` when the finding is not in a state the action needs, or when the
    server REFUSED the move for a reason a retry cannot cure (an application folder, a folder bigger
    than any kit, a path through a link; the refusal says which). A staff `quarantine` of a CONFIRMED
    kit folder directly beside a WordPress root may move it (never wp-admin, wp-includes, wp-content,
    cgi-bin or .well-known); the automatic quarantine never does. `503` when the server did not answer
    (nothing changed; try again).

    Args:
        hit_id (UUID):
        action (ActOnPluginGuardHitAction):
        body (ActOnPluginGuardHitBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginGuardHit
    """

    return sync_detailed(
        hit_id=hit_id,
        action=action,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    hit_id: UUID,
    action: ActOnPluginGuardHitAction,
    *,
    client: AuthenticatedClient | Client,
    body: ActOnPluginGuardHitBody | Unset = UNSET,
) -> Response[Error | PluginGuardHit]:
    """Put a quarantined finding back, dismiss a finding, quarantine a reported one now, or tell the owner
    a notice was our mistake (staff, audit-logged).

     `restore` moves a quarantined folder or file back to where it was (refused if something is already
    there); `quarantine` moves a reported finding out now; `dismiss` closes a finding as a false
    positive; `retract` (D43000) e-mails the owner of a DISMISSED finding they were already told about
    that it was our mistake and needs nothing from them - once per finding, and not withheld by the
    customer-notice switch. `409` when the finding is not in a state the action needs, or when the
    server REFUSED the move for a reason a retry cannot cure (an application folder, a folder bigger
    than any kit, a path through a link; the refusal says which). A staff `quarantine` of a CONFIRMED
    kit folder directly beside a WordPress root may move it (never wp-admin, wp-includes, wp-content,
    cgi-bin or .well-known); the automatic quarantine never does. `503` when the server did not answer
    (nothing changed; try again).

    Args:
        hit_id (UUID):
        action (ActOnPluginGuardHitAction):
        body (ActOnPluginGuardHitBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginGuardHit]
    """

    kwargs = _get_kwargs(
        hit_id=hit_id,
        action=action,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    hit_id: UUID,
    action: ActOnPluginGuardHitAction,
    *,
    client: AuthenticatedClient | Client,
    body: ActOnPluginGuardHitBody | Unset = UNSET,
) -> Error | PluginGuardHit | None:
    """Put a quarantined finding back, dismiss a finding, quarantine a reported one now, or tell the owner
    a notice was our mistake (staff, audit-logged).

     `restore` moves a quarantined folder or file back to where it was (refused if something is already
    there); `quarantine` moves a reported finding out now; `dismiss` closes a finding as a false
    positive; `retract` (D43000) e-mails the owner of a DISMISSED finding they were already told about
    that it was our mistake and needs nothing from them - once per finding, and not withheld by the
    customer-notice switch. `409` when the finding is not in a state the action needs, or when the
    server REFUSED the move for a reason a retry cannot cure (an application folder, a folder bigger
    than any kit, a path through a link; the refusal says which). A staff `quarantine` of a CONFIRMED
    kit folder directly beside a WordPress root may move it (never wp-admin, wp-includes, wp-content,
    cgi-bin or .well-known); the automatic quarantine never does. `503` when the server did not answer
    (nothing changed; try again).

    Args:
        hit_id (UUID):
        action (ActOnPluginGuardHitAction):
        body (ActOnPluginGuardHitBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginGuardHit
    """

    return (
        await asyncio_detailed(
            hit_id=hit_id,
            action=action,
            client=client,
            body=body,
        )
    ).parsed
