from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_store_campaigns_plan_response_200 import GetStoreCampaignsPlanResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/store-connect/campaigns",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetStoreCampaignsPlanResponse200 | None:
    if response.status_code == 200:
        response_200 = GetStoreCampaignsPlanResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetStoreCampaignsPlanResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetStoreCampaignsPlanResponse200]:
    """The Zinn® Campaigns WordPress plugin reads whether its Pro add-on is unlocked.

     Store token only (`Authorization: Bearer zou_…`). The ENGINE decides Pro, never the plugin
    (docs/1052 §11.9b). `active` = the org is in good standing and holds a live, active, non-zero-priced
    plan on the Zinn® Campaigns line (any paid plan, no separate licence). `trial` = no paid plan, the
    org is active and fewer than 30 days have passed since the org first connected a store
    (disconnecting and reconnecting never restarts it). `lapsed` = anything else: the add-on keeps every
    setting and stops its Pro features until a paid plan is live again.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetStoreCampaignsPlanResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetStoreCampaignsPlanResponse200 | None:
    """The Zinn® Campaigns WordPress plugin reads whether its Pro add-on is unlocked.

     Store token only (`Authorization: Bearer zou_…`). The ENGINE decides Pro, never the plugin
    (docs/1052 §11.9b). `active` = the org is in good standing and holds a live, active, non-zero-priced
    plan on the Zinn® Campaigns line (any paid plan, no separate licence). `trial` = no paid plan, the
    org is active and fewer than 30 days have passed since the org first connected a store
    (disconnecting and reconnecting never restarts it). `lapsed` = anything else: the add-on keeps every
    setting and stops its Pro features until a paid plan is live again.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetStoreCampaignsPlanResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetStoreCampaignsPlanResponse200]:
    """The Zinn® Campaigns WordPress plugin reads whether its Pro add-on is unlocked.

     Store token only (`Authorization: Bearer zou_…`). The ENGINE decides Pro, never the plugin
    (docs/1052 §11.9b). `active` = the org is in good standing and holds a live, active, non-zero-priced
    plan on the Zinn® Campaigns line (any paid plan, no separate licence). `trial` = no paid plan, the
    org is active and fewer than 30 days have passed since the org first connected a store
    (disconnecting and reconnecting never restarts it). `lapsed` = anything else: the add-on keeps every
    setting and stops its Pro features until a paid plan is live again.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetStoreCampaignsPlanResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetStoreCampaignsPlanResponse200 | None:
    """The Zinn® Campaigns WordPress plugin reads whether its Pro add-on is unlocked.

     Store token only (`Authorization: Bearer zou_…`). The ENGINE decides Pro, never the plugin
    (docs/1052 §11.9b). `active` = the org is in good standing and holds a live, active, non-zero-priced
    plan on the Zinn® Campaigns line (any paid plan, no separate licence). `trial` = no paid plan, the
    org is active and fewer than 30 days have passed since the org first connected a store
    (disconnecting and reconnecting never restarts it). `lapsed` = anything else: the add-on keeps every
    setting and stops its Pro features until a paid plan is live again.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetStoreCampaignsPlanResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
