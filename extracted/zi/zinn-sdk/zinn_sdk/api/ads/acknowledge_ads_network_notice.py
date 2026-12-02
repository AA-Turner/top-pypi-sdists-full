from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.acknowledge_ads_network_notice_response_200 import AcknowledgeAdsNetworkNoticeResponse200
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    match_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/network-notices/{match_id}/acknowledge".format(
            match_id=quote(str(match_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AcknowledgeAdsNetworkNoticeResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = AcknowledgeAdsNetworkNoticeResponse200.from_dict(response.json())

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
) -> Response[AcknowledgeAdsNetworkNoticeResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    match_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AcknowledgeAdsNetworkNoticeResponse200 | Error]:
    """Mark a network notice as seen; it never shows, mails or re-proposes again.

     Gated on `ads.manage`; idempotent; audit action `ads.network_notice.acknowledge`. Another
    organisation's id answers `422 noSuchNotice`.

    Args:
        match_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AcknowledgeAdsNetworkNoticeResponse200 | Error]
    """

    kwargs = _get_kwargs(
        match_id=match_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    match_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AcknowledgeAdsNetworkNoticeResponse200 | Error | None:
    """Mark a network notice as seen; it never shows, mails or re-proposes again.

     Gated on `ads.manage`; idempotent; audit action `ads.network_notice.acknowledge`. Another
    organisation's id answers `422 noSuchNotice`.

    Args:
        match_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AcknowledgeAdsNetworkNoticeResponse200 | Error
    """

    return sync_detailed(
        match_id=match_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    match_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AcknowledgeAdsNetworkNoticeResponse200 | Error]:
    """Mark a network notice as seen; it never shows, mails or re-proposes again.

     Gated on `ads.manage`; idempotent; audit action `ads.network_notice.acknowledge`. Another
    organisation's id answers `422 noSuchNotice`.

    Args:
        match_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AcknowledgeAdsNetworkNoticeResponse200 | Error]
    """

    kwargs = _get_kwargs(
        match_id=match_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    match_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AcknowledgeAdsNetworkNoticeResponse200 | Error | None:
    """Mark a network notice as seen; it never shows, mails or re-proposes again.

     Gated on `ads.manage`; idempotent; audit action `ads.network_notice.acknowledge`. Another
    organisation's id answers `422 noSuchNotice`.

    Args:
        match_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AcknowledgeAdsNetworkNoticeResponse200 | Error
    """

    return (
        await asyncio_detailed(
            match_id=match_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
