from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_domain_alert_matches_response_200 import ListDomainAlertMatchesResponse200
from ...types import Response


def _get_kwargs(
    search_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domain-alerts/searches/{search_id}/matches".format(
            search_id=quote(str(search_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListDomainAlertMatchesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListDomainAlertMatchesResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListDomainAlertMatchesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    search_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListDomainAlertMatchesResponse200]:
    """The domains a saved search has announced, newest first.

     The last 50 domains this search announced (new or 10%+ cheaper), each with the aged domain as the
    list shows it, the price when we told the customer, and whether it is still on sale.

    Args:
        search_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDomainAlertMatchesResponse200]
    """

    kwargs = _get_kwargs(
        search_id=search_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    search_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListDomainAlertMatchesResponse200 | None:
    """The domains a saved search has announced, newest first.

     The last 50 domains this search announced (new or 10%+ cheaper), each with the aged domain as the
    list shows it, the price when we told the customer, and whether it is still on sale.

    Args:
        search_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDomainAlertMatchesResponse200
    """

    return sync_detailed(
        search_id=search_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    search_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListDomainAlertMatchesResponse200]:
    """The domains a saved search has announced, newest first.

     The last 50 domains this search announced (new or 10%+ cheaper), each with the aged domain as the
    list shows it, the price when we told the customer, and whether it is still on sale.

    Args:
        search_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDomainAlertMatchesResponse200]
    """

    kwargs = _get_kwargs(
        search_id=search_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    search_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListDomainAlertMatchesResponse200 | None:
    """The domains a saved search has announced, newest first.

     The last 50 domains this search announced (new or 10%+ cheaper), each with the aged domain as the
    list shows it, the price when we told the customer, and whether it is still on sale.

    Args:
        search_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDomainAlertMatchesResponse200
    """

    return (
        await asyncio_detailed(
            search_id=search_id,
            client=client,
        )
    ).parsed
