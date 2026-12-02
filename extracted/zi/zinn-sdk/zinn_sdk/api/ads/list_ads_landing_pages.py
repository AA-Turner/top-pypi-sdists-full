from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_landing_pages_response_200 import ListAdsLandingPagesResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/landing-pages".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsLandingPagesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsLandingPagesResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsLandingPagesResponse200]:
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
) -> Response[Error | ListAdsLandingPagesResponse200]:
    """Every ad final URL's last landing-page check (LPDIAG2, za-205/za-209).

     Gated on `ads.view`. The daily audit renders each enabled ad's final URL once on a phone (390x844)
    through our own Lighthouse runner and judges it (docs/1006 §41): the status and where it redirects,
    the page's language and main heading, whether the call to action is in the first screen
    (`cta_above_fold`, `null` when the page has no button we recognise), mobile LCP and CLS, the ad
    groups landing there, and the problems found — each one is also a finding (`GET .../findings`, `why`
    `lp_*`) carrying its concrete fix. `checked: false` means the page could not be read that day (never
    "ok"). Read from the state the audit stored — never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsLandingPagesResponse200]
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
) -> Error | ListAdsLandingPagesResponse200 | None:
    """Every ad final URL's last landing-page check (LPDIAG2, za-205/za-209).

     Gated on `ads.view`. The daily audit renders each enabled ad's final URL once on a phone (390x844)
    through our own Lighthouse runner and judges it (docs/1006 §41): the status and where it redirects,
    the page's language and main heading, whether the call to action is in the first screen
    (`cta_above_fold`, `null` when the page has no button we recognise), mobile LCP and CLS, the ad
    groups landing there, and the problems found — each one is also a finding (`GET .../findings`, `why`
    `lp_*`) carrying its concrete fix. `checked: false` means the page could not be read that day (never
    "ok"). Read from the state the audit stored — never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsLandingPagesResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsLandingPagesResponse200]:
    """Every ad final URL's last landing-page check (LPDIAG2, za-205/za-209).

     Gated on `ads.view`. The daily audit renders each enabled ad's final URL once on a phone (390x844)
    through our own Lighthouse runner and judges it (docs/1006 §41): the status and where it redirects,
    the page's language and main heading, whether the call to action is in the first screen
    (`cta_above_fold`, `null` when the page has no button we recognise), mobile LCP and CLS, the ad
    groups landing there, and the problems found — each one is also a finding (`GET .../findings`, `why`
    `lp_*`) carrying its concrete fix. `checked: false` means the page could not be read that day (never
    "ok"). Read from the state the audit stored — never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsLandingPagesResponse200]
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
) -> Error | ListAdsLandingPagesResponse200 | None:
    """Every ad final URL's last landing-page check (LPDIAG2, za-205/za-209).

     Gated on `ads.view`. The daily audit renders each enabled ad's final URL once on a phone (390x844)
    through our own Lighthouse runner and judges it (docs/1006 §41): the status and where it redirects,
    the page's language and main heading, whether the call to action is in the first screen
    (`cta_above_fold`, `null` when the page has no button we recognise), mobile LCP and CLS, the ad
    groups landing there, and the problems found — each one is also a finding (`GET .../findings`, `why`
    `lp_*`) carrying its concrete fix. `checked: false` means the page could not be read that day (never
    "ok"). Read from the state the audit stored — never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsLandingPagesResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
