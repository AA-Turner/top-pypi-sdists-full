from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_panel_login_link_body import CreatePanelLoginLinkBody
from ...models.error import Error
from ...models.panel_login_link import PanelLoginLink
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    *,
    body: CreatePanelLoginLinkBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/panels/connections/{connection_id}/login-link".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PanelLoginLink | None:
    if response.status_code == 200:
        response_200 = PanelLoginLink.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PanelLoginLink]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreatePanelLoginLinkBody | Unset = UNSET,
) -> Response[Error | PanelLoginLink]:
    """One-click login — a one-time administrative session on the panel.

     ⚖️ The owner's ask of 2026-08-28, verbatim: *"one click login to the plesk panels"*.

    ⛔⛔ **The returned `url` is a LIVE CREDENTIAL.** It is an authenticated administrative session on the
    customer's panel. It is never logged, never persisted and never emailed — it is returned to one
    authenticated caller and belongs straight in their browser. Plesk's links are single-use and die on
    first redemption, which is a stronger guarantee than any expiry clock; `expiresAt` is therefore
    absent rather than guessed.

    ⛔ Gated on `sites.panel_access` — **not** `sites.view`. That key means *direct server-level access
    to a customer's hosting*: it is held by `owner`, `dev` and staff `ops`, and deliberately not by
    `support` or any read-only role. A read-only role must never be able to mint an administrative
    session.

    ⛔ Answers `422` when this connection has not proved it can create login links, and refuses BEFORE
    calling the panel. A button that reaches a panel which will refuse it fails on a third-party domain,
    where neither we nor the customer can see why.

    Every mint is written to the audit trail with the actor and the panel — never the URL.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreatePanelLoginLinkBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PanelLoginLink]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreatePanelLoginLinkBody | Unset = UNSET,
) -> Error | PanelLoginLink | None:
    """One-click login — a one-time administrative session on the panel.

     ⚖️ The owner's ask of 2026-08-28, verbatim: *"one click login to the plesk panels"*.

    ⛔⛔ **The returned `url` is a LIVE CREDENTIAL.** It is an authenticated administrative session on the
    customer's panel. It is never logged, never persisted and never emailed — it is returned to one
    authenticated caller and belongs straight in their browser. Plesk's links are single-use and die on
    first redemption, which is a stronger guarantee than any expiry clock; `expiresAt` is therefore
    absent rather than guessed.

    ⛔ Gated on `sites.panel_access` — **not** `sites.view`. That key means *direct server-level access
    to a customer's hosting*: it is held by `owner`, `dev` and staff `ops`, and deliberately not by
    `support` or any read-only role. A read-only role must never be able to mint an administrative
    session.

    ⛔ Answers `422` when this connection has not proved it can create login links, and refuses BEFORE
    calling the panel. A button that reaches a panel which will refuse it fails on a third-party domain,
    where neither we nor the customer can see why.

    Every mint is written to the audit trail with the actor and the panel — never the URL.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreatePanelLoginLinkBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PanelLoginLink
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreatePanelLoginLinkBody | Unset = UNSET,
) -> Response[Error | PanelLoginLink]:
    """One-click login — a one-time administrative session on the panel.

     ⚖️ The owner's ask of 2026-08-28, verbatim: *"one click login to the plesk panels"*.

    ⛔⛔ **The returned `url` is a LIVE CREDENTIAL.** It is an authenticated administrative session on the
    customer's panel. It is never logged, never persisted and never emailed — it is returned to one
    authenticated caller and belongs straight in their browser. Plesk's links are single-use and die on
    first redemption, which is a stronger guarantee than any expiry clock; `expiresAt` is therefore
    absent rather than guessed.

    ⛔ Gated on `sites.panel_access` — **not** `sites.view`. That key means *direct server-level access
    to a customer's hosting*: it is held by `owner`, `dev` and staff `ops`, and deliberately not by
    `support` or any read-only role. A read-only role must never be able to mint an administrative
    session.

    ⛔ Answers `422` when this connection has not proved it can create login links, and refuses BEFORE
    calling the panel. A button that reaches a panel which will refuse it fails on a third-party domain,
    where neither we nor the customer can see why.

    Every mint is written to the audit trail with the actor and the panel — never the URL.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreatePanelLoginLinkBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PanelLoginLink]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreatePanelLoginLinkBody | Unset = UNSET,
) -> Error | PanelLoginLink | None:
    """One-click login — a one-time administrative session on the panel.

     ⚖️ The owner's ask of 2026-08-28, verbatim: *"one click login to the plesk panels"*.

    ⛔⛔ **The returned `url` is a LIVE CREDENTIAL.** It is an authenticated administrative session on the
    customer's panel. It is never logged, never persisted and never emailed — it is returned to one
    authenticated caller and belongs straight in their browser. Plesk's links are single-use and die on
    first redemption, which is a stronger guarantee than any expiry clock; `expiresAt` is therefore
    absent rather than guessed.

    ⛔ Gated on `sites.panel_access` — **not** `sites.view`. That key means *direct server-level access
    to a customer's hosting*: it is held by `owner`, `dev` and staff `ops`, and deliberately not by
    `support` or any read-only role. A read-only role must never be able to mint an administrative
    session.

    ⛔ Answers `422` when this connection has not proved it can create login links, and refuses BEFORE
    calling the panel. A button that reaches a panel which will refuse it fails on a third-party domain,
    where neither we nor the customer can see why.

    Every mint is written to the audit trail with the actor and the panel — never the URL.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreatePanelLoginLinkBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PanelLoginLink
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
