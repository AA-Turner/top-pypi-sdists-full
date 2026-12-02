from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_network_notice_write import AdsNetworkNoticeWrite
from ...models.error import Error
from ...models.update_admin_ads_network_notice_response_200 import UpdateAdminAdsNetworkNoticeResponse200
from ...types import Response


def _get_kwargs(
    notice_id: UUID,
    *,
    body: AdsNetworkNoticeWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/ads/network-notices/{notice_id}".format(
            notice_id=quote(str(notice_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateAdminAdsNetworkNoticeResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateAdminAdsNetworkNoticeResponse200.from_dict(response.json())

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
) -> Response[Error | UpdateAdminAdsNetworkNoticeResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    notice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsNetworkNoticeWrite,
) -> Response[Error | UpdateAdminAdsNetworkNoticeResponse200]:
    """Edit or switch off an ad-network change notice (staff).

     `campaigns.manage`; audit action `ads.network_notice.update` with before/after values.

    Args:
        notice_id (UUID):
        body (AdsNetworkNoticeWrite): All fields required on create (except `active`); any subset
            on edit.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdminAdsNetworkNoticeResponse200]
    """

    kwargs = _get_kwargs(
        notice_id=notice_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    notice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsNetworkNoticeWrite,
) -> Error | UpdateAdminAdsNetworkNoticeResponse200 | None:
    """Edit or switch off an ad-network change notice (staff).

     `campaigns.manage`; audit action `ads.network_notice.update` with before/after values.

    Args:
        notice_id (UUID):
        body (AdsNetworkNoticeWrite): All fields required on create (except `active`); any subset
            on edit.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdminAdsNetworkNoticeResponse200
    """

    return sync_detailed(
        notice_id=notice_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    notice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsNetworkNoticeWrite,
) -> Response[Error | UpdateAdminAdsNetworkNoticeResponse200]:
    """Edit or switch off an ad-network change notice (staff).

     `campaigns.manage`; audit action `ads.network_notice.update` with before/after values.

    Args:
        notice_id (UUID):
        body (AdsNetworkNoticeWrite): All fields required on create (except `active`); any subset
            on edit.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdminAdsNetworkNoticeResponse200]
    """

    kwargs = _get_kwargs(
        notice_id=notice_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    notice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsNetworkNoticeWrite,
) -> Error | UpdateAdminAdsNetworkNoticeResponse200 | None:
    """Edit or switch off an ad-network change notice (staff).

     `campaigns.manage`; audit action `ads.network_notice.update` with before/after values.

    Args:
        notice_id (UUID):
        body (AdsNetworkNoticeWrite): All fields required on create (except `active`); any subset
            on edit.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdminAdsNetworkNoticeResponse200
    """

    return (
        await asyncio_detailed(
            notice_id=notice_id,
            client=client,
            body=body,
        )
    ).parsed
