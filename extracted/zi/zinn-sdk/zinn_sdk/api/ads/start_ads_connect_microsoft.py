from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.start_ads_connect_microsoft_body import StartAdsConnectMicrosoftBody
from ...models.start_ads_connect_microsoft_response_200 import StartAdsConnectMicrosoftResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: StartAdsConnectMicrosoftBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connect/microsoft",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StartAdsConnectMicrosoftResponse200 | None:
    if response.status_code == 200:
        response_200 = StartAdsConnectMicrosoftResponse200.from_dict(response.json())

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
) -> Response[Error | StartAdsConnectMicrosoftResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartAdsConnectMicrosoftBody | Unset = UNSET,
) -> Response[Error | StartAdsConnectMicrosoftResponse200]:
    """Microsoft's consent URL to connect Microsoft Advertising accounts (za-39).

     Gated on `ads.manage`. The same flow as Google's: the browser goes to `authorize_url` (the Microsoft
    identity platform, scope `https://ads.microsoft.com/msads.manage offline_access`); Microsoft returns
    it to `/v1/ads/connect/microsoft/callback`, which sends it on to the dashboard's account picker
    (`/ads?connect=pick&grant=<id>&platform=microsoft`). `msNotConfigured` until the Zinn® Ads Entra
    app's client is in Vault. Every refusal on the Microsoft path carries the Microsoft code
    (`msNoSuchGrant`, `msRefused`, …) whose words name Microsoft Advertising, never Google (MSFT1b).

    Args:
        body (StartAdsConnectMicrosoftBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartAdsConnectMicrosoftResponse200]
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
    body: StartAdsConnectMicrosoftBody | Unset = UNSET,
) -> Error | StartAdsConnectMicrosoftResponse200 | None:
    """Microsoft's consent URL to connect Microsoft Advertising accounts (za-39).

     Gated on `ads.manage`. The same flow as Google's: the browser goes to `authorize_url` (the Microsoft
    identity platform, scope `https://ads.microsoft.com/msads.manage offline_access`); Microsoft returns
    it to `/v1/ads/connect/microsoft/callback`, which sends it on to the dashboard's account picker
    (`/ads?connect=pick&grant=<id>&platform=microsoft`). `msNotConfigured` until the Zinn® Ads Entra
    app's client is in Vault. Every refusal on the Microsoft path carries the Microsoft code
    (`msNoSuchGrant`, `msRefused`, …) whose words name Microsoft Advertising, never Google (MSFT1b).

    Args:
        body (StartAdsConnectMicrosoftBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartAdsConnectMicrosoftResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartAdsConnectMicrosoftBody | Unset = UNSET,
) -> Response[Error | StartAdsConnectMicrosoftResponse200]:
    """Microsoft's consent URL to connect Microsoft Advertising accounts (za-39).

     Gated on `ads.manage`. The same flow as Google's: the browser goes to `authorize_url` (the Microsoft
    identity platform, scope `https://ads.microsoft.com/msads.manage offline_access`); Microsoft returns
    it to `/v1/ads/connect/microsoft/callback`, which sends it on to the dashboard's account picker
    (`/ads?connect=pick&grant=<id>&platform=microsoft`). `msNotConfigured` until the Zinn® Ads Entra
    app's client is in Vault. Every refusal on the Microsoft path carries the Microsoft code
    (`msNoSuchGrant`, `msRefused`, …) whose words name Microsoft Advertising, never Google (MSFT1b).

    Args:
        body (StartAdsConnectMicrosoftBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartAdsConnectMicrosoftResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StartAdsConnectMicrosoftBody | Unset = UNSET,
) -> Error | StartAdsConnectMicrosoftResponse200 | None:
    """Microsoft's consent URL to connect Microsoft Advertising accounts (za-39).

     Gated on `ads.manage`. The same flow as Google's: the browser goes to `authorize_url` (the Microsoft
    identity platform, scope `https://ads.microsoft.com/msads.manage offline_access`); Microsoft returns
    it to `/v1/ads/connect/microsoft/callback`, which sends it on to the dashboard's account picker
    (`/ads?connect=pick&grant=<id>&platform=microsoft`). `msNotConfigured` until the Zinn® Ads Entra
    app's client is in Vault. Every refusal on the Microsoft path carries the Microsoft code
    (`msNoSuchGrant`, `msRefused`, …) whose words name Microsoft Advertising, never Google (MSFT1b).

    Args:
        body (StartAdsConnectMicrosoftBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartAdsConnectMicrosoftResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
