from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.account_search_result import AccountSearchResult
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    q: str,
    org_id: UUID | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_org, Unset):
        headers["X-Zinn-Org"] = str(x_zinn_org)

    params: dict[str, Any] = {}

    params["q"] = q

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/search",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AccountSearchResult | Error | None:
    if response.status_code == 200:
        response_200 = AccountSearchResult.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[AccountSearchResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str,
    org_id: UUID | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[AccountSearchResult | Error]:
    """Find the caller's own sites, servers, domains, tickets and invoices by name.

     The dashboard command menu's search (P2-048). Returns at most five of each kind the caller may view
    (sites, servers and domains need `sites.view`, tickets `tickets.view`, invoices `billing.view`); a
    kind the caller cannot view is not searched. Fenced like each kind's own list and narrowed to the
    selected org, so another tenant's row matches nothing. Deleted sites are excluded. A query shorter
    than two characters returns no items.

    Args:
        q (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AccountSearchResult | Error]
    """

    kwargs = _get_kwargs(
        q=q,
        org_id=org_id,
        x_zinn_org=x_zinn_org,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    q: str,
    org_id: UUID | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> AccountSearchResult | Error | None:
    """Find the caller's own sites, servers, domains, tickets and invoices by name.

     The dashboard command menu's search (P2-048). Returns at most five of each kind the caller may view
    (sites, servers and domains need `sites.view`, tickets `tickets.view`, invoices `billing.view`); a
    kind the caller cannot view is not searched. Fenced like each kind's own list and narrowed to the
    selected org, so another tenant's row matches nothing. Deleted sites are excluded. A query shorter
    than two characters returns no items.

    Args:
        q (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AccountSearchResult | Error
    """

    return sync_detailed(
        client=client,
        q=q,
        org_id=org_id,
        x_zinn_org=x_zinn_org,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str,
    org_id: UUID | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[AccountSearchResult | Error]:
    """Find the caller's own sites, servers, domains, tickets and invoices by name.

     The dashboard command menu's search (P2-048). Returns at most five of each kind the caller may view
    (sites, servers and domains need `sites.view`, tickets `tickets.view`, invoices `billing.view`); a
    kind the caller cannot view is not searched. Fenced like each kind's own list and narrowed to the
    selected org, so another tenant's row matches nothing. Deleted sites are excluded. A query shorter
    than two characters returns no items.

    Args:
        q (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AccountSearchResult | Error]
    """

    kwargs = _get_kwargs(
        q=q,
        org_id=org_id,
        x_zinn_org=x_zinn_org,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    q: str,
    org_id: UUID | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> AccountSearchResult | Error | None:
    """Find the caller's own sites, servers, domains, tickets and invoices by name.

     The dashboard command menu's search (P2-048). Returns at most five of each kind the caller may view
    (sites, servers and domains need `sites.view`, tickets `tickets.view`, invoices `billing.view`); a
    kind the caller cannot view is not searched. Fenced like each kind's own list and narrowed to the
    selected org, so another tenant's row matches nothing. Deleted sites are excluded. A query shorter
    than two characters returns no items.

    Args:
        q (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AccountSearchResult | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            q=q,
            org_id=org_id,
            x_zinn_org=x_zinn_org,
        )
    ).parsed
