from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_client_approval_link import AdsClientApprovalLink
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    link_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/client-approval-links/{link_id}/revoke".format(
            link_id=quote(str(link_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsClientApprovalLink | Error | None:
    if response.status_code == 200:
        response_200 = AdsClientApprovalLink.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[AdsClientApprovalLink | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsClientApprovalLink | Error]:
    """Stop a client approval link working, now (za-104).

     Gated on `ads.manage` on the link's client org (else `404`). Twice is once. Audit action
    `ads.client_approval_link_revoked`.

    Args:
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsClientApprovalLink | Error]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsClientApprovalLink | Error | None:
    """Stop a client approval link working, now (za-104).

     Gated on `ads.manage` on the link's client org (else `404`). Twice is once. Audit action
    `ads.client_approval_link_revoked`.

    Args:
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsClientApprovalLink | Error
    """

    return sync_detailed(
        link_id=link_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsClientApprovalLink | Error]:
    """Stop a client approval link working, now (za-104).

     Gated on `ads.manage` on the link's client org (else `404`). Twice is once. Audit action
    `ads.client_approval_link_revoked`.

    Args:
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsClientApprovalLink | Error]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsClientApprovalLink | Error | None:
    """Stop a client approval link working, now (za-104).

     Gated on `ads.manage` on the link's client org (else `404`). Twice is once. Audit action
    `ads.client_approval_link_revoked`.

    Args:
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsClientApprovalLink | Error
    """

    return (
        await asyncio_detailed(
            link_id=link_id,
            client=client,
        )
    ).parsed
