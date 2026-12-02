from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_campaign_offering import AdsCampaignOffering
from ...models.error import Error
from ...models.set_ads_campaign_offering_body import SetAdsCampaignOfferingBody
from ...types import Response


def _get_kwargs(
    *,
    body: SetAdsCampaignOfferingBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/campaign-offerings",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsCampaignOffering | Error | None:
    if response.status_code == 200:
        response_200 = AdsCampaignOffering.from_dict(response.json())

        return response_200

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
) -> Response[AdsCampaignOffering | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsCampaignOfferingBody,
) -> Response[AdsCampaignOffering | Error]:
    """Set (or clear, with no offering) which offering one campaign advertises.

     Gated on `ads.manage`; audit action `ads.campaign_offering_set`. Recorded as set by a person.

    Args:
        body (SetAdsCampaignOfferingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCampaignOffering | Error]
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
    body: SetAdsCampaignOfferingBody,
) -> AdsCampaignOffering | Error | None:
    """Set (or clear, with no offering) which offering one campaign advertises.

     Gated on `ads.manage`; audit action `ads.campaign_offering_set`. Recorded as set by a person.

    Args:
        body (SetAdsCampaignOfferingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCampaignOffering | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsCampaignOfferingBody,
) -> Response[AdsCampaignOffering | Error]:
    """Set (or clear, with no offering) which offering one campaign advertises.

     Gated on `ads.manage`; audit action `ads.campaign_offering_set`. Recorded as set by a person.

    Args:
        body (SetAdsCampaignOfferingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCampaignOffering | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsCampaignOfferingBody,
) -> AdsCampaignOffering | Error | None:
    """Set (or clear, with no offering) which offering one campaign advertises.

     Gated on `ads.manage`; audit action `ads.campaign_offering_set`. Recorded as set by a person.

    Args:
        body (SetAdsCampaignOfferingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCampaignOffering | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
