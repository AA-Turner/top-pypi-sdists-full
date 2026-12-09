from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_guest_post_ai_draft_price_response_200 import GetGuestPostAiDraftPriceResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/guest-post-ai-draft-price",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetGuestPostAiDraftPriceResponse200 | None:
    if response.status_code == 200:
        response_200 = GetGuestPostAiDraftPriceResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetGuestPostAiDraftPriceResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetGuestPostAiDraftPriceResponse200]:
    """What one AI-written guest-post draft costs, measured (signed in).

     ANS-132 - the price shown on the order screen before the buyer picks "AI draft". It is measured from
    recent real writer calls priced with the meter's own table and margin, in integer minor units (US
    cents, rounded up). `price_minor` is null when nothing has been measured; the screen then shows no
    figure. `Cache-Control: private, no-store`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetGuestPostAiDraftPriceResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetGuestPostAiDraftPriceResponse200 | None:
    """What one AI-written guest-post draft costs, measured (signed in).

     ANS-132 - the price shown on the order screen before the buyer picks "AI draft". It is measured from
    recent real writer calls priced with the meter's own table and margin, in integer minor units (US
    cents, rounded up). `price_minor` is null when nothing has been measured; the screen then shows no
    figure. `Cache-Control: private, no-store`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetGuestPostAiDraftPriceResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetGuestPostAiDraftPriceResponse200]:
    """What one AI-written guest-post draft costs, measured (signed in).

     ANS-132 - the price shown on the order screen before the buyer picks "AI draft". It is measured from
    recent real writer calls priced with the meter's own table and margin, in integer minor units (US
    cents, rounded up). `price_minor` is null when nothing has been measured; the screen then shows no
    figure. `Cache-Control: private, no-store`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetGuestPostAiDraftPriceResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetGuestPostAiDraftPriceResponse200 | None:
    """What one AI-written guest-post draft costs, measured (signed in).

     ANS-132 - the price shown on the order screen before the buyer picks "AI draft". It is measured from
    recent real writer calls priced with the meter's own table and margin, in integer minor units (US
    cents, rounded up). `price_minor` is null when nothing has been measured; the screen then shows no
    figure. `Cache-Control: private, no-store`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetGuestPostAiDraftPriceResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
