from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.refresh_ads_imported_account_response_202 import RefreshAdsImportedAccountResponse202
from ...models.refresh_ads_imported_account_response_503 import RefreshAdsImportedAccountResponse503
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/imported/refresh".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RefreshAdsImportedAccountResponse202 | RefreshAdsImportedAccountResponse503 | None:
    if response.status_code == 202:
        response_202 = RefreshAdsImportedAccountResponse202.from_dict(response.json())

        return response_202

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
        response_503 = RefreshAdsImportedAccountResponse503.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RefreshAdsImportedAccountResponse202 | RefreshAdsImportedAccountResponse503]:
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
) -> Response[Error | RefreshAdsImportedAccountResponse202 | RefreshAdsImportedAccountResponse503]:
    """Read the connected Google Ads account's structure again now (za-262).

     Gated on `ads.manage`. Starts one read on Temporal (one per connection per minute) and answers 202;
    503 when the workflow could not be started. A disconnected connection is a `422`
    `refusal.adsconnect.disconnected`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RefreshAdsImportedAccountResponse202 | RefreshAdsImportedAccountResponse503]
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
) -> Error | RefreshAdsImportedAccountResponse202 | RefreshAdsImportedAccountResponse503 | None:
    """Read the connected Google Ads account's structure again now (za-262).

     Gated on `ads.manage`. Starts one read on Temporal (one per connection per minute) and answers 202;
    503 when the workflow could not be started. A disconnected connection is a `422`
    `refusal.adsconnect.disconnected`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RefreshAdsImportedAccountResponse202 | RefreshAdsImportedAccountResponse503
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RefreshAdsImportedAccountResponse202 | RefreshAdsImportedAccountResponse503]:
    """Read the connected Google Ads account's structure again now (za-262).

     Gated on `ads.manage`. Starts one read on Temporal (one per connection per minute) and answers 202;
    503 when the workflow could not be started. A disconnected connection is a `422`
    `refusal.adsconnect.disconnected`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RefreshAdsImportedAccountResponse202 | RefreshAdsImportedAccountResponse503]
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
) -> Error | RefreshAdsImportedAccountResponse202 | RefreshAdsImportedAccountResponse503 | None:
    """Read the connected Google Ads account's structure again now (za-262).

     Gated on `ads.manage`. Starts one read on Temporal (one per connection per minute) and answers 202;
    503 when the workflow could not be started. A disconnected connection is a `422`
    `refusal.adsconnect.disconnected`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RefreshAdsImportedAccountResponse202 | RefreshAdsImportedAccountResponse503
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
