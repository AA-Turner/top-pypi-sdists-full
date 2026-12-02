from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delete_ads_crm_source_vendor import DeleteAdsCrmSourceVendor
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    vendor: DeleteAdsCrmSourceVendor,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/ads/connections/{connection_id}/crm-sources/{vendor}".format(
            connection_id=quote(str(connection_id), safe=""),
            vendor=quote(str(vendor), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    vendor: DeleteAdsCrmSourceVendor,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Remove one CRM / sheet / call-log source (za-160).

     Gated on `ads.manage`; audit action `ads.crm_source_removed`. Forgets the credential in Vault and
    stops the sync; outcomes already made stay (the network may already hold them).

    Args:
        connection_id (UUID):
        vendor (DeleteAdsCrmSourceVendor):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        vendor=vendor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    vendor: DeleteAdsCrmSourceVendor,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Remove one CRM / sheet / call-log source (za-160).

     Gated on `ads.manage`; audit action `ads.crm_source_removed`. Forgets the credential in Vault and
    stops the sync; outcomes already made stay (the network may already hold them).

    Args:
        connection_id (UUID):
        vendor (DeleteAdsCrmSourceVendor):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        vendor=vendor,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    vendor: DeleteAdsCrmSourceVendor,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Remove one CRM / sheet / call-log source (za-160).

     Gated on `ads.manage`; audit action `ads.crm_source_removed`. Forgets the credential in Vault and
    stops the sync; outcomes already made stay (the network may already hold them).

    Args:
        connection_id (UUID):
        vendor (DeleteAdsCrmSourceVendor):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        vendor=vendor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    vendor: DeleteAdsCrmSourceVendor,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Remove one CRM / sheet / call-log source (za-160).

     Gated on `ads.manage`; audit action `ads.crm_source_removed`. Forgets the credential in Vault and
    stops the sync; outcomes already made stay (the network may already hold them).

    Args:
        connection_id (UUID):
        vendor (DeleteAdsCrmSourceVendor):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            vendor=vendor,
            client=client,
        )
    ).parsed
