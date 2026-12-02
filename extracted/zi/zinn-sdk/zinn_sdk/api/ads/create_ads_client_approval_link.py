from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_client_approval_link import AdsClientApprovalLink
from ...models.create_ads_client_approval_link_body import CreateAdsClientApprovalLinkBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CreateAdsClientApprovalLinkBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/client-approval-links",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsClientApprovalLink | Error | None:
    if response.status_code == 201:
        response_201 = AdsClientApprovalLink.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[AdsClientApprovalLink | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsClientApprovalLinkBody,
) -> Response[AdsClientApprovalLink | Error]:
    """Make an approval link for a client org (za-104).

     Gated on `ads.manage` on `org_id` (the CLIENT org); another org answers `404`. `days` 1-30 (default
    14, else `badDays`); `label` is the agency's own note (plain text, else `badText`). The `201`
    carries `url` once — only the token's SHA-256 is stored. Audit action
    `ads.client_approval_link_created` on the client org.

    Args:
        body (CreateAdsClientApprovalLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsClientApprovalLink | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsClientApprovalLinkBody,
) -> AdsClientApprovalLink | Error | None:
    """Make an approval link for a client org (za-104).

     Gated on `ads.manage` on `org_id` (the CLIENT org); another org answers `404`. `days` 1-30 (default
    14, else `badDays`); `label` is the agency's own note (plain text, else `badText`). The `201`
    carries `url` once — only the token's SHA-256 is stored. Audit action
    `ads.client_approval_link_created` on the client org.

    Args:
        body (CreateAdsClientApprovalLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsClientApprovalLink | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsClientApprovalLinkBody,
) -> Response[AdsClientApprovalLink | Error]:
    """Make an approval link for a client org (za-104).

     Gated on `ads.manage` on `org_id` (the CLIENT org); another org answers `404`. `days` 1-30 (default
    14, else `badDays`); `label` is the agency's own note (plain text, else `badText`). The `201`
    carries `url` once — only the token's SHA-256 is stored. Audit action
    `ads.client_approval_link_created` on the client org.

    Args:
        body (CreateAdsClientApprovalLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsClientApprovalLink | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsClientApprovalLinkBody,
) -> AdsClientApprovalLink | Error | None:
    """Make an approval link for a client org (za-104).

     Gated on `ads.manage` on `org_id` (the CLIENT org); another org answers `404`. `days` 1-30 (default
    14, else `badDays`); `label` is the agency's own note (plain text, else `badText`). The `201`
    carries `url` once — only the token's SHA-256 is stored. Audit action
    `ads.client_approval_link_created` on the client org.

    Args:
        body (CreateAdsClientApprovalLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsClientApprovalLink | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
