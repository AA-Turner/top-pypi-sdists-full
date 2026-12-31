from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_portal_link import ClientPortalLink
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    client_id: UUID,
    link_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/client-reports/clients/{client_id}/portal-links/{link_id}/reactivate".format(
            client_id=quote(str(client_id), safe=""),
            link_id=quote(str(link_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ClientPortalLink | Error | None:
    if response.status_code == 200:
        response_200 = ClientPortalLink.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ClientPortalLink | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    client_id: UUID,
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ClientPortalLink | Error]:
    """Turn a client page link on again after it ended unused.

     For a link that ended because nobody opened it for 12 months (`ended_by` is `unused`). The address
    stays the same and another 12 months start now. A link that is live already is returned as it is. A
    revoked link, or one whose chosen end has passed, answers `404`: make a new one. Requires
    `sites.create`.

    Args:
        client_id (UUID):
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientPortalLink | Error]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
        link_id=link_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    client_id: UUID,
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ClientPortalLink | Error | None:
    """Turn a client page link on again after it ended unused.

     For a link that ended because nobody opened it for 12 months (`ended_by` is `unused`). The address
    stays the same and another 12 months start now. A link that is live already is returned as it is. A
    revoked link, or one whose chosen end has passed, answers `404`: make a new one. Requires
    `sites.create`.

    Args:
        client_id (UUID):
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientPortalLink | Error
    """

    return sync_detailed(
        client_id=client_id,
        link_id=link_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    client_id: UUID,
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ClientPortalLink | Error]:
    """Turn a client page link on again after it ended unused.

     For a link that ended because nobody opened it for 12 months (`ended_by` is `unused`). The address
    stays the same and another 12 months start now. A link that is live already is returned as it is. A
    revoked link, or one whose chosen end has passed, answers `404`: make a new one. Requires
    `sites.create`.

    Args:
        client_id (UUID):
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientPortalLink | Error]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
        link_id=link_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    client_id: UUID,
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ClientPortalLink | Error | None:
    """Turn a client page link on again after it ended unused.

     For a link that ended because nobody opened it for 12 months (`ended_by` is `unused`). The address
    stays the same and another 12 months start now. A link that is live already is returned as it is. A
    revoked link, or one whose chosen end has passed, answers `404`: make a new one. Requires
    `sites.create`.

    Args:
        client_id (UUID):
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientPortalLink | Error
    """

    return (
        await asyncio_detailed(
            client_id=client_id,
            link_id=link_id,
            client=client,
        )
    ).parsed
