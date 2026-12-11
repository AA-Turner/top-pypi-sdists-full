from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.zinn_hub_direct_publish_page import ZinnHubDirectPublishPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    per_page: int | Unset = 100,
    x_partner_key: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Partner-Key"] = str(x_partner_key)

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["per_page"] = per_page

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner/zinnhub/direct-publish-publishers",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ZinnHubDirectPublishPage | None:
    if response.status_code == 200:
        response_200 = ZinnHubDirectPublishPage.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ZinnHubDirectPublishPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    per_page: int | Unset = 100,
    x_partner_key: str,
) -> Response[Error | ZinnHubDirectPublishPage]:
    """Our vetted direct-publish guest-post publishers, for Zinn Hub® to list (contract direct-publish-
    feed/v1).

     Every publisher ever listed, ordered by `(updated_at, publisher_uid)`; a reader that stores
    `next_cursor` sees every change. `active` is true only while listed, so a delisted row comes again
    with `active=false`. `price` is the buyer price, always in USD (a quote in another currency is
    converted at our stored rate plus a 2% buffer, rounded up to a whole dollar; `amount_minor` is null
    when no rate is held); our cost is never sent. Authenticated by the same `X-Partner-Key` as
    `listZinnHubSeoAutopilotOrders`; with no key configured the answer is `404 not_configured`.

    Args:
        cursor (str | Unset):
        per_page (int | Unset):  Default: 100.
        x_partner_key (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnHubDirectPublishPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        per_page=per_page,
        x_partner_key=x_partner_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    per_page: int | Unset = 100,
    x_partner_key: str,
) -> Error | ZinnHubDirectPublishPage | None:
    """Our vetted direct-publish guest-post publishers, for Zinn Hub® to list (contract direct-publish-
    feed/v1).

     Every publisher ever listed, ordered by `(updated_at, publisher_uid)`; a reader that stores
    `next_cursor` sees every change. `active` is true only while listed, so a delisted row comes again
    with `active=false`. `price` is the buyer price, always in USD (a quote in another currency is
    converted at our stored rate plus a 2% buffer, rounded up to a whole dollar; `amount_minor` is null
    when no rate is held); our cost is never sent. Authenticated by the same `X-Partner-Key` as
    `listZinnHubSeoAutopilotOrders`; with no key configured the answer is `404 not_configured`.

    Args:
        cursor (str | Unset):
        per_page (int | Unset):  Default: 100.
        x_partner_key (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnHubDirectPublishPage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        per_page=per_page,
        x_partner_key=x_partner_key,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    per_page: int | Unset = 100,
    x_partner_key: str,
) -> Response[Error | ZinnHubDirectPublishPage]:
    """Our vetted direct-publish guest-post publishers, for Zinn Hub® to list (contract direct-publish-
    feed/v1).

     Every publisher ever listed, ordered by `(updated_at, publisher_uid)`; a reader that stores
    `next_cursor` sees every change. `active` is true only while listed, so a delisted row comes again
    with `active=false`. `price` is the buyer price, always in USD (a quote in another currency is
    converted at our stored rate plus a 2% buffer, rounded up to a whole dollar; `amount_minor` is null
    when no rate is held); our cost is never sent. Authenticated by the same `X-Partner-Key` as
    `listZinnHubSeoAutopilotOrders`; with no key configured the answer is `404 not_configured`.

    Args:
        cursor (str | Unset):
        per_page (int | Unset):  Default: 100.
        x_partner_key (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnHubDirectPublishPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        per_page=per_page,
        x_partner_key=x_partner_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    per_page: int | Unset = 100,
    x_partner_key: str,
) -> Error | ZinnHubDirectPublishPage | None:
    """Our vetted direct-publish guest-post publishers, for Zinn Hub® to list (contract direct-publish-
    feed/v1).

     Every publisher ever listed, ordered by `(updated_at, publisher_uid)`; a reader that stores
    `next_cursor` sees every change. `active` is true only while listed, so a delisted row comes again
    with `active=false`. `price` is the buyer price, always in USD (a quote in another currency is
    converted at our stored rate plus a 2% buffer, rounded up to a whole dollar; `amount_minor` is null
    when no rate is held); our cost is never sent. Authenticated by the same `X-Partner-Key` as
    `listZinnHubSeoAutopilotOrders`; with no key configured the answer is `404 not_configured`.

    Args:
        cursor (str | Unset):
        per_page (int | Unset):  Default: 100.
        x_partner_key (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnHubDirectPublishPage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            per_page=per_page,
            x_partner_key=x_partner_key,
        )
    ).parsed
