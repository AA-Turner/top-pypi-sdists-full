from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_site_tag import AdsSiteTag
from ...models.ads_site_tag_create import AdsSiteTagCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdsSiteTagCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/site-tags",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsSiteTag | Error | None:
    if response.status_code == 201:
        response_201 = AdsSiteTag.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsSiteTag | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdsSiteTagCreate,
) -> Response[AdsSiteTag | Error]:
    """Add a site and mint its public tag key.

     Gated on `ads.manage`; audit-logged (`ads.site_tag_created`). `site_host` may be pasted as a URL (it
    is reduced to the host). The `public_key` is in the customer's page source and is NOT a secret: it
    only selects public tag ids. A second tag for the same host in the organisation is a `409`
    (`refusal.adsconnect.siteTag.duplicateHost`); a value in the wrong format is a `422`
    (`refusal.adsconnect.siteTag.*`).

    Args:
        body (AdsSiteTagCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSiteTag | Error]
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
    body: AdsSiteTagCreate,
) -> AdsSiteTag | Error | None:
    """Add a site and mint its public tag key.

     Gated on `ads.manage`; audit-logged (`ads.site_tag_created`). `site_host` may be pasted as a URL (it
    is reduced to the host). The `public_key` is in the customer's page source and is NOT a secret: it
    only selects public tag ids. A second tag for the same host in the organisation is a `409`
    (`refusal.adsconnect.siteTag.duplicateHost`); a value in the wrong format is a `422`
    (`refusal.adsconnect.siteTag.*`).

    Args:
        body (AdsSiteTagCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSiteTag | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdsSiteTagCreate,
) -> Response[AdsSiteTag | Error]:
    """Add a site and mint its public tag key.

     Gated on `ads.manage`; audit-logged (`ads.site_tag_created`). `site_host` may be pasted as a URL (it
    is reduced to the host). The `public_key` is in the customer's page source and is NOT a secret: it
    only selects public tag ids. A second tag for the same host in the organisation is a `409`
    (`refusal.adsconnect.siteTag.duplicateHost`); a value in the wrong format is a `422`
    (`refusal.adsconnect.siteTag.*`).

    Args:
        body (AdsSiteTagCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSiteTag | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdsSiteTagCreate,
) -> AdsSiteTag | Error | None:
    """Add a site and mint its public tag key.

     Gated on `ads.manage`; audit-logged (`ads.site_tag_created`). `site_host` may be pasted as a URL (it
    is reduced to the host). The `public_key` is in the customer's page source and is NOT a secret: it
    only selects public tag ids. A second tag for the same host in the organisation is a `409`
    (`refusal.adsconnect.siteTag.duplicateHost`); a value in the wrong format is a `422`
    (`refusal.adsconnect.siteTag.*`).

    Args:
        body (AdsSiteTagCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSiteTag | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
