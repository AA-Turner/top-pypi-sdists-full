from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.registrar_domain_action_request import RegistrarDomainActionRequest
from ...models.registrar_domain_action_result import RegistrarDomainActionResult
from ...types import Response


def _get_kwargs(
    registrar_domain_id: UUID,
    *,
    body: RegistrarDomainActionRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/registrar-domains/{registrar_domain_id}/actions".format(
            registrar_domain_id=quote(str(registrar_domain_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RegistrarDomainActionResult | None:
    if response.status_code == 200:
        response_200 = RegistrarDomainActionResult.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RegistrarDomainActionResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    registrar_domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RegistrarDomainActionRequest,
) -> Response[Error | RegistrarDomainActionResult]:
    """Change one setting of a linked domain at its registrar, on the customer's click.

     Sends one settings write through the customer's own linked registrar key: auto-renew on or off,
    privacy on or off, the transfer lock on or off, or reading the authorization (EPP) code. Only the
    actions in the row's `available_actions` are accepted, and `confirm` must be `true` — nothing is
    sent without it.

    ⛔ `auth_code` is returned in this response only (on `auth_code`, and on `unlock` where the
    registrar's API can read it) and is never stored: the audit row records that a code was revealed,
    never the code. `pending` is `true` when the registrar accepted the change asynchronously and will
    apply it through its own registry round trip. A registrar or key that refuses answers `422` with a
    `refusal.registrarDomain.write.*` key. Requires `connections.manage`.

    Args:
        registrar_domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RegistrarDomainActionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistrarDomainActionResult]
    """

    kwargs = _get_kwargs(
        registrar_domain_id=registrar_domain_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    registrar_domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RegistrarDomainActionRequest,
) -> Error | RegistrarDomainActionResult | None:
    """Change one setting of a linked domain at its registrar, on the customer's click.

     Sends one settings write through the customer's own linked registrar key: auto-renew on or off,
    privacy on or off, the transfer lock on or off, or reading the authorization (EPP) code. Only the
    actions in the row's `available_actions` are accepted, and `confirm` must be `true` — nothing is
    sent without it.

    ⛔ `auth_code` is returned in this response only (on `auth_code`, and on `unlock` where the
    registrar's API can read it) and is never stored: the audit row records that a code was revealed,
    never the code. `pending` is `true` when the registrar accepted the change asynchronously and will
    apply it through its own registry round trip. A registrar or key that refuses answers `422` with a
    `refusal.registrarDomain.write.*` key. Requires `connections.manage`.

    Args:
        registrar_domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RegistrarDomainActionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistrarDomainActionResult
    """

    return sync_detailed(
        registrar_domain_id=registrar_domain_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    registrar_domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RegistrarDomainActionRequest,
) -> Response[Error | RegistrarDomainActionResult]:
    """Change one setting of a linked domain at its registrar, on the customer's click.

     Sends one settings write through the customer's own linked registrar key: auto-renew on or off,
    privacy on or off, the transfer lock on or off, or reading the authorization (EPP) code. Only the
    actions in the row's `available_actions` are accepted, and `confirm` must be `true` — nothing is
    sent without it.

    ⛔ `auth_code` is returned in this response only (on `auth_code`, and on `unlock` where the
    registrar's API can read it) and is never stored: the audit row records that a code was revealed,
    never the code. `pending` is `true` when the registrar accepted the change asynchronously and will
    apply it through its own registry round trip. A registrar or key that refuses answers `422` with a
    `refusal.registrarDomain.write.*` key. Requires `connections.manage`.

    Args:
        registrar_domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RegistrarDomainActionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistrarDomainActionResult]
    """

    kwargs = _get_kwargs(
        registrar_domain_id=registrar_domain_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    registrar_domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RegistrarDomainActionRequest,
) -> Error | RegistrarDomainActionResult | None:
    """Change one setting of a linked domain at its registrar, on the customer's click.

     Sends one settings write through the customer's own linked registrar key: auto-renew on or off,
    privacy on or off, the transfer lock on or off, or reading the authorization (EPP) code. Only the
    actions in the row's `available_actions` are accepted, and `confirm` must be `true` — nothing is
    sent without it.

    ⛔ `auth_code` is returned in this response only (on `auth_code`, and on `unlock` where the
    registrar's API can read it) and is never stored: the audit row records that a code was revealed,
    never the code. `pending` is `true` when the registrar accepted the change asynchronously and will
    apply it through its own registry round trip. A registrar or key that refuses answers `422` with a
    `refusal.registrarDomain.write.*` key. Requires `connections.manage`.

    Args:
        registrar_domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RegistrarDomainActionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistrarDomainActionResult
    """

    return (
        await asyncio_detailed(
            registrar_domain_id=registrar_domain_id,
            client=client,
            body=body,
        )
    ).parsed
