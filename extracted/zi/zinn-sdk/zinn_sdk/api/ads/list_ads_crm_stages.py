from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_crm_stages_response_200 import ListAdsCrmStagesResponse200
from ...models.list_ads_crm_stages_vendor import ListAdsCrmStagesVendor
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    vendor: ListAdsCrmStagesVendor,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/crm-sources/{vendor}/stages".format(
            connection_id=quote(str(connection_id), safe=""),
            vendor=quote(str(vendor), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsCrmStagesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsCrmStagesResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsCrmStagesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    vendor: ListAdsCrmStagesVendor,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsCrmStagesResponse200]:
    """The stages the connected CRM holds, to map to conversion actions (za-160).

     Gated on `ads.view`. One read of the customer's own CRM (lifecycle stages, deal stages, lead
    statuses, a sheet's stage column); an upload source answers an empty list. A vendor refusal answers
    422 with `failure`.

    Args:
        connection_id (UUID):
        vendor (ListAdsCrmStagesVendor):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsCrmStagesResponse200]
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
    vendor: ListAdsCrmStagesVendor,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAdsCrmStagesResponse200 | None:
    """The stages the connected CRM holds, to map to conversion actions (za-160).

     Gated on `ads.view`. One read of the customer's own CRM (lifecycle stages, deal stages, lead
    statuses, a sheet's stage column); an upload source answers an empty list. A vendor refusal answers
    422 with `failure`.

    Args:
        connection_id (UUID):
        vendor (ListAdsCrmStagesVendor):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsCrmStagesResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        vendor=vendor,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    vendor: ListAdsCrmStagesVendor,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsCrmStagesResponse200]:
    """The stages the connected CRM holds, to map to conversion actions (za-160).

     Gated on `ads.view`. One read of the customer's own CRM (lifecycle stages, deal stages, lead
    statuses, a sheet's stage column); an upload source answers an empty list. A vendor refusal answers
    422 with `failure`.

    Args:
        connection_id (UUID):
        vendor (ListAdsCrmStagesVendor):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsCrmStagesResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        vendor=vendor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    vendor: ListAdsCrmStagesVendor,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAdsCrmStagesResponse200 | None:
    """The stages the connected CRM holds, to map to conversion actions (za-160).

     Gated on `ads.view`. One read of the customer's own CRM (lifecycle stages, deal stages, lead
    statuses, a sheet's stage column); an upload source answers an empty list. A vendor refusal answers
    422 with `failure`.

    Args:
        connection_id (UUID):
        vendor (ListAdsCrmStagesVendor):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsCrmStagesResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            vendor=vendor,
            client=client,
        )
    ).parsed
