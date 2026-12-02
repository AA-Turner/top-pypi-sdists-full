from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_blocked_order_domain_add import AdminBlockedOrderDomainAdd
from ...models.admin_blocked_order_domain_envelope import AdminBlockedOrderDomainEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdminBlockedOrderDomainAdd,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/blocked-order-domains",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminBlockedOrderDomainEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminBlockedOrderDomainEnvelope.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = AdminBlockedOrderDomainEnvelope.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[AdminBlockedOrderDomainEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminBlockedOrderDomainAdd,
) -> Response[AdminBlockedOrderDomainEnvelope | Error]:
    """Block a domain from every order (staff, audit-logged; idempotent).

     The domain is stored normalised (`https://www.Example.com/x` and `example[.]com` both become
    `example.com`). Adding an entry that exists switches it back on. Requires `abuse.manage`.

    Args:
        body (AdminBlockedOrderDomainAdd):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminBlockedOrderDomainEnvelope | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AdminBlockedOrderDomainAdd,
) -> AdminBlockedOrderDomainEnvelope | Error | None:
    """Block a domain from every order (staff, audit-logged; idempotent).

     The domain is stored normalised (`https://www.Example.com/x` and `example[.]com` both become
    `example.com`). Adding an entry that exists switches it back on. Requires `abuse.manage`.

    Args:
        body (AdminBlockedOrderDomainAdd):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminBlockedOrderDomainEnvelope | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminBlockedOrderDomainAdd,
) -> Response[AdminBlockedOrderDomainEnvelope | Error]:
    """Block a domain from every order (staff, audit-logged; idempotent).

     The domain is stored normalised (`https://www.Example.com/x` and `example[.]com` both become
    `example.com`). Adding an entry that exists switches it back on. Requires `abuse.manage`.

    Args:
        body (AdminBlockedOrderDomainAdd):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminBlockedOrderDomainEnvelope | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminBlockedOrderDomainAdd,
) -> AdminBlockedOrderDomainEnvelope | Error | None:
    """Block a domain from every order (staff, audit-logged; idempotent).

     The domain is stored normalised (`https://www.Example.com/x` and `example[.]com` both become
    `example.com`). Adding an entry that exists switches it back on. Requires `abuse.manage`.

    Args:
        body (AdminBlockedOrderDomainAdd):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminBlockedOrderDomainEnvelope | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
