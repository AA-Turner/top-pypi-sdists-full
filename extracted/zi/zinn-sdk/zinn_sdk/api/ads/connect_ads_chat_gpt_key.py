from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_ads_chat_gpt_key_body import ConnectAdsChatGptKeyBody
from ...models.connect_ads_chat_gpt_key_response_201 import ConnectAdsChatGptKeyResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ConnectAdsChatGptKeyBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connect/chatgpt",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectAdsChatGptKeyResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = ConnectAdsChatGptKeyResponse201.from_dict(response.json())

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
) -> Response[ConnectAdsChatGptKeyResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConnectAdsChatGptKeyBody,
) -> Response[ConnectAdsChatGptKeyResponse201 | Error]:
    """Connect ChatGPT Ads with an Advertiser API key (za-318).

     Gated on `ads.manage`. ChatGPT Ads (OpenAI) has no OAuth app open to us (OpenAI publishes no client
    registration for its `AdsOAuth` scheme; it is the API-partner path), so the customer pastes an
    Advertiser API key made at https://ads.openai.com/settings. One key reaches ONE ad account. The key
    is read against OpenAI's `GET /v1/ad_account` at once and kept in Vault as the grant (never in the
    database, never echoed); the answer is the grant id the ordinary account picker reads
    (`listAdsConnectChatGPTAccounts`). A value that cannot be a key is a `422` `netBadKey` before any
    call. A key OpenAI refuses still answers a grant whose picker carries the §2.57 `failure` (a
    rejected key links the keys page). Not gated on "Coming soon" (that gates the dashboard's offer).
    ChatGPT Ads writes (an ad group paused or resumed, a campaign's daily spend limit) are ON for a
    customer's own connection (owner 2026-11-09): an approved change goes through the approve-first
    queue, ceilings and Undo. The emergency switch `ZINN_ADS_CHATGPT_WRITES` set to anything but `on`
    (or unset) refuses every write `chatgptWritesOff`, and a house connection (the platform org or a
    staff org) is always refused the same way; nothing reaches OpenAI when refused.

    Args:
        body (ConnectAdsChatGptKeyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectAdsChatGptKeyResponse201 | Error]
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
    body: ConnectAdsChatGptKeyBody,
) -> ConnectAdsChatGptKeyResponse201 | Error | None:
    """Connect ChatGPT Ads with an Advertiser API key (za-318).

     Gated on `ads.manage`. ChatGPT Ads (OpenAI) has no OAuth app open to us (OpenAI publishes no client
    registration for its `AdsOAuth` scheme; it is the API-partner path), so the customer pastes an
    Advertiser API key made at https://ads.openai.com/settings. One key reaches ONE ad account. The key
    is read against OpenAI's `GET /v1/ad_account` at once and kept in Vault as the grant (never in the
    database, never echoed); the answer is the grant id the ordinary account picker reads
    (`listAdsConnectChatGPTAccounts`). A value that cannot be a key is a `422` `netBadKey` before any
    call. A key OpenAI refuses still answers a grant whose picker carries the §2.57 `failure` (a
    rejected key links the keys page). Not gated on "Coming soon" (that gates the dashboard's offer).
    ChatGPT Ads writes (an ad group paused or resumed, a campaign's daily spend limit) are ON for a
    customer's own connection (owner 2026-11-09): an approved change goes through the approve-first
    queue, ceilings and Undo. The emergency switch `ZINN_ADS_CHATGPT_WRITES` set to anything but `on`
    (or unset) refuses every write `chatgptWritesOff`, and a house connection (the platform org or a
    staff org) is always refused the same way; nothing reaches OpenAI when refused.

    Args:
        body (ConnectAdsChatGptKeyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectAdsChatGptKeyResponse201 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConnectAdsChatGptKeyBody,
) -> Response[ConnectAdsChatGptKeyResponse201 | Error]:
    """Connect ChatGPT Ads with an Advertiser API key (za-318).

     Gated on `ads.manage`. ChatGPT Ads (OpenAI) has no OAuth app open to us (OpenAI publishes no client
    registration for its `AdsOAuth` scheme; it is the API-partner path), so the customer pastes an
    Advertiser API key made at https://ads.openai.com/settings. One key reaches ONE ad account. The key
    is read against OpenAI's `GET /v1/ad_account` at once and kept in Vault as the grant (never in the
    database, never echoed); the answer is the grant id the ordinary account picker reads
    (`listAdsConnectChatGPTAccounts`). A value that cannot be a key is a `422` `netBadKey` before any
    call. A key OpenAI refuses still answers a grant whose picker carries the §2.57 `failure` (a
    rejected key links the keys page). Not gated on "Coming soon" (that gates the dashboard's offer).
    ChatGPT Ads writes (an ad group paused or resumed, a campaign's daily spend limit) are ON for a
    customer's own connection (owner 2026-11-09): an approved change goes through the approve-first
    queue, ceilings and Undo. The emergency switch `ZINN_ADS_CHATGPT_WRITES` set to anything but `on`
    (or unset) refuses every write `chatgptWritesOff`, and a house connection (the platform org or a
    staff org) is always refused the same way; nothing reaches OpenAI when refused.

    Args:
        body (ConnectAdsChatGptKeyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectAdsChatGptKeyResponse201 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ConnectAdsChatGptKeyBody,
) -> ConnectAdsChatGptKeyResponse201 | Error | None:
    """Connect ChatGPT Ads with an Advertiser API key (za-318).

     Gated on `ads.manage`. ChatGPT Ads (OpenAI) has no OAuth app open to us (OpenAI publishes no client
    registration for its `AdsOAuth` scheme; it is the API-partner path), so the customer pastes an
    Advertiser API key made at https://ads.openai.com/settings. One key reaches ONE ad account. The key
    is read against OpenAI's `GET /v1/ad_account` at once and kept in Vault as the grant (never in the
    database, never echoed); the answer is the grant id the ordinary account picker reads
    (`listAdsConnectChatGPTAccounts`). A value that cannot be a key is a `422` `netBadKey` before any
    call. A key OpenAI refuses still answers a grant whose picker carries the §2.57 `failure` (a
    rejected key links the keys page). Not gated on "Coming soon" (that gates the dashboard's offer).
    ChatGPT Ads writes (an ad group paused or resumed, a campaign's daily spend limit) are ON for a
    customer's own connection (owner 2026-11-09): an approved change goes through the approve-first
    queue, ceilings and Undo. The emergency switch `ZINN_ADS_CHATGPT_WRITES` set to anything but `on`
    (or unset) refuses every write `chatgptWritesOff`, and a house connection (the platform org or a
    staff org) is always refused the same way; nothing reaches OpenAI when refused.

    Args:
        body (ConnectAdsChatGptKeyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectAdsChatGptKeyResponse201 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
