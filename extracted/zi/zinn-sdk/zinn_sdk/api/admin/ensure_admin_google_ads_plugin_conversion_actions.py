from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ensure_admin_google_ads_plugin_conversion_actions_response_200 import (
    EnsureAdminGoogleAdsPluginConversionActionsResponse200,
)
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/google-ads/plugin-conversion-actions",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EnsureAdminGoogleAdsPluginConversionActionsResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = EnsureAdminGoogleAdsPluginConversionActionsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EnsureAdminGoogleAdsPluginConversionActionsResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[EnsureAdminGoogleAdsPluginConversionActionsResponse200 | Error]:
    """Find or create the plugin-store feed's Google Ads conversion actions and save them.

     docs/1002 §5. In the connected account, finds each of `Zinn® plugin purchase` (PURCHASE, primary),
    `Zinn® plugin trial` (SIGNUP), `Zinn® plugin free install` (DEFAULT) and `Zinn® plugin renewal`
    (SUBSCRIBE_PAID) by NAME and creates the missing ones as offline click-upload actions, then writes
    their resource names onto the connection. The same press finds or creates `Zinn Digital® free plan`
    (SIGNUP) and sets it SECONDARY at an always-used value of 1 in the account currency (docs/1003
    §9.4c). Idempotent: pressing it twice creates nothing. Audited as
    `google_ads.plugin_conversion_actions`. Requires `campaigns.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnsureAdminGoogleAdsPluginConversionActionsResponse200 | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> EnsureAdminGoogleAdsPluginConversionActionsResponse200 | Error | None:
    """Find or create the plugin-store feed's Google Ads conversion actions and save them.

     docs/1002 §5. In the connected account, finds each of `Zinn® plugin purchase` (PURCHASE, primary),
    `Zinn® plugin trial` (SIGNUP), `Zinn® plugin free install` (DEFAULT) and `Zinn® plugin renewal`
    (SUBSCRIBE_PAID) by NAME and creates the missing ones as offline click-upload actions, then writes
    their resource names onto the connection. The same press finds or creates `Zinn Digital® free plan`
    (SIGNUP) and sets it SECONDARY at an always-used value of 1 in the account currency (docs/1003
    §9.4c). Idempotent: pressing it twice creates nothing. Audited as
    `google_ads.plugin_conversion_actions`. Requires `campaigns.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnsureAdminGoogleAdsPluginConversionActionsResponse200 | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[EnsureAdminGoogleAdsPluginConversionActionsResponse200 | Error]:
    """Find or create the plugin-store feed's Google Ads conversion actions and save them.

     docs/1002 §5. In the connected account, finds each of `Zinn® plugin purchase` (PURCHASE, primary),
    `Zinn® plugin trial` (SIGNUP), `Zinn® plugin free install` (DEFAULT) and `Zinn® plugin renewal`
    (SUBSCRIBE_PAID) by NAME and creates the missing ones as offline click-upload actions, then writes
    their resource names onto the connection. The same press finds or creates `Zinn Digital® free plan`
    (SIGNUP) and sets it SECONDARY at an always-used value of 1 in the account currency (docs/1003
    §9.4c). Idempotent: pressing it twice creates nothing. Audited as
    `google_ads.plugin_conversion_actions`. Requires `campaigns.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnsureAdminGoogleAdsPluginConversionActionsResponse200 | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> EnsureAdminGoogleAdsPluginConversionActionsResponse200 | Error | None:
    """Find or create the plugin-store feed's Google Ads conversion actions and save them.

     docs/1002 §5. In the connected account, finds each of `Zinn® plugin purchase` (PURCHASE, primary),
    `Zinn® plugin trial` (SIGNUP), `Zinn® plugin free install` (DEFAULT) and `Zinn® plugin renewal`
    (SUBSCRIBE_PAID) by NAME and creates the missing ones as offline click-upload actions, then writes
    their resource names onto the connection. The same press finds or creates `Zinn Digital® free plan`
    (SIGNUP) and sets it SECONDARY at an always-used value of 1 in the account currency (docs/1003
    §9.4c). Idempotent: pressing it twice creates nothing. Audited as
    `google_ads.plugin_conversion_actions`. Requires `campaigns.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnsureAdminGoogleAdsPluginConversionActionsResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
