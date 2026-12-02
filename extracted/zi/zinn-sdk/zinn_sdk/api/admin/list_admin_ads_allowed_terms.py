from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_allowed_term_list import AdsAllowedTermList
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ads/connections/{connection_id}/allowed-terms".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsAllowedTermList | Error | None:
    if response.status_code == 200:
        response_200 = AdsAllowedTermList.from_dict(response.json())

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
) -> Response[AdsAllowedTermList | Error]:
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
) -> Response[AdsAllowedTermList | Error]:
    """Competitor names allowed in one ad group each (za-237).

     Gated on `campaigns.view`. Staff, any connection, the house included. Every ad-copy gate refuses
    another company's name in ad text (`competitorInText`) unless the ad group carries an allowance for
    that name (docs/1006 §53); each allowance names ONE ad group and stays there. Read from the stored
    rows — never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAllowedTermList | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsAllowedTermList | Error | None:
    """Competitor names allowed in one ad group each (za-237).

     Gated on `campaigns.view`. Staff, any connection, the house included. Every ad-copy gate refuses
    another company's name in ad text (`competitorInText`) unless the ad group carries an allowance for
    that name (docs/1006 §53); each allowance names ONE ad group and stays there. Read from the stored
    rows — never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAllowedTermList | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsAllowedTermList | Error]:
    """Competitor names allowed in one ad group each (za-237).

     Gated on `campaigns.view`. Staff, any connection, the house included. Every ad-copy gate refuses
    another company's name in ad text (`competitorInText`) unless the ad group carries an allowance for
    that name (docs/1006 §53); each allowance names ONE ad group and stays there. Read from the stored
    rows — never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAllowedTermList | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsAllowedTermList | Error | None:
    """Competitor names allowed in one ad group each (za-237).

     Gated on `campaigns.view`. Staff, any connection, the house included. Every ad-copy gate refuses
    another company's name in ad text (`competitorInText`) unless the ad group carries an allowance for
    that name (docs/1006 §53); each allowance names ONE ad group and stays there. Read from the stored
    rows — never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAllowedTermList | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
