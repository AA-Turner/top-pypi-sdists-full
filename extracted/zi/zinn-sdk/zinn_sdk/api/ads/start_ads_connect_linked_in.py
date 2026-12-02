from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.start_ads_connect_linked_in_body import StartAdsConnectLinkedInBody
from ...models.start_ads_connect_linked_in_response_200 import StartAdsConnectLinkedInResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: StartAdsConnectLinkedInBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connect/linkedin",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StartAdsConnectLinkedInResponse200 | None:
    if response.status_code == 200:
        response_200 = StartAdsConnectLinkedInResponse200.from_dict(response.json())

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
) -> Response[Error | StartAdsConnectLinkedInResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartAdsConnectLinkedInBody | Unset = UNSET,
) -> Response[Error | StartAdsConnectLinkedInResponse200]:
    """LinkedIn's authorize URL to connect LinkedIn ad accounts (za-41).

     Gated on `ads.manage`. The same flow as Google's and Meta's, over LinkedIn OAuth 2 (scopes `r_ads
    r_ads_reporting`): the browser goes to `authorize_url` (`www.linkedin.com/oauth/v2/authorization`)
    and LinkedIn returns it to `/v1/ads/connect/linkedin/callback`, which sends it on to the dashboard's
    account picker (`/ads?connect=pick&grant=<id>&platform=linkedin`). LinkedIn is READ-ONLY in Zinn®
    Ads for now: campaigns and spend are read, nothing is changed (a write is refused
    `readOnlyNetwork`). Every refusal on the LinkedIn path carries the network-neutral code
    (`netNotConfigured`, `netNoSuchGrant`, `netScopeNotGranted`, …) whose words name LinkedIn Ads
    through `{network}`, never Google.

    Args:
        body (StartAdsConnectLinkedInBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartAdsConnectLinkedInResponse200]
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
    body: StartAdsConnectLinkedInBody | Unset = UNSET,
) -> Error | StartAdsConnectLinkedInResponse200 | None:
    """LinkedIn's authorize URL to connect LinkedIn ad accounts (za-41).

     Gated on `ads.manage`. The same flow as Google's and Meta's, over LinkedIn OAuth 2 (scopes `r_ads
    r_ads_reporting`): the browser goes to `authorize_url` (`www.linkedin.com/oauth/v2/authorization`)
    and LinkedIn returns it to `/v1/ads/connect/linkedin/callback`, which sends it on to the dashboard's
    account picker (`/ads?connect=pick&grant=<id>&platform=linkedin`). LinkedIn is READ-ONLY in Zinn®
    Ads for now: campaigns and spend are read, nothing is changed (a write is refused
    `readOnlyNetwork`). Every refusal on the LinkedIn path carries the network-neutral code
    (`netNotConfigured`, `netNoSuchGrant`, `netScopeNotGranted`, …) whose words name LinkedIn Ads
    through `{network}`, never Google.

    Args:
        body (StartAdsConnectLinkedInBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartAdsConnectLinkedInResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartAdsConnectLinkedInBody | Unset = UNSET,
) -> Response[Error | StartAdsConnectLinkedInResponse200]:
    """LinkedIn's authorize URL to connect LinkedIn ad accounts (za-41).

     Gated on `ads.manage`. The same flow as Google's and Meta's, over LinkedIn OAuth 2 (scopes `r_ads
    r_ads_reporting`): the browser goes to `authorize_url` (`www.linkedin.com/oauth/v2/authorization`)
    and LinkedIn returns it to `/v1/ads/connect/linkedin/callback`, which sends it on to the dashboard's
    account picker (`/ads?connect=pick&grant=<id>&platform=linkedin`). LinkedIn is READ-ONLY in Zinn®
    Ads for now: campaigns and spend are read, nothing is changed (a write is refused
    `readOnlyNetwork`). Every refusal on the LinkedIn path carries the network-neutral code
    (`netNotConfigured`, `netNoSuchGrant`, `netScopeNotGranted`, …) whose words name LinkedIn Ads
    through `{network}`, never Google.

    Args:
        body (StartAdsConnectLinkedInBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartAdsConnectLinkedInResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StartAdsConnectLinkedInBody | Unset = UNSET,
) -> Error | StartAdsConnectLinkedInResponse200 | None:
    """LinkedIn's authorize URL to connect LinkedIn ad accounts (za-41).

     Gated on `ads.manage`. The same flow as Google's and Meta's, over LinkedIn OAuth 2 (scopes `r_ads
    r_ads_reporting`): the browser goes to `authorize_url` (`www.linkedin.com/oauth/v2/authorization`)
    and LinkedIn returns it to `/v1/ads/connect/linkedin/callback`, which sends it on to the dashboard's
    account picker (`/ads?connect=pick&grant=<id>&platform=linkedin`). LinkedIn is READ-ONLY in Zinn®
    Ads for now: campaigns and spend are read, nothing is changed (a write is refused
    `readOnlyNetwork`). Every refusal on the LinkedIn path carries the network-neutral code
    (`netNotConfigured`, `netNoSuchGrant`, `netScopeNotGranted`, …) whose words name LinkedIn Ads
    through `{network}`, never Google.

    Args:
        body (StartAdsConnectLinkedInBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartAdsConnectLinkedInResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
