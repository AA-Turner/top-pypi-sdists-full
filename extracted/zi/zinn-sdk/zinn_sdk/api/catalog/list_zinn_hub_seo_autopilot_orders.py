from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.zinn_hub_seo_autopilot_order_page import ZinnHubSeoAutopilotOrderPage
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
        "url": "/v1/partner/zinnhub/seo-autopilot/orders",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ZinnHubSeoAutopilotOrderPage | None:
    if response.status_code == 200:
        response_200 = ZinnHubSeoAutopilotOrderPage.from_dict(response.json())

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
) -> Response[Error | ZinnHubSeoAutopilotOrderPage]:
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
) -> Response[Error | ZinnHubSeoAutopilotOrderPage]:
    """Change log of SEO Autopilot orders attributed to Zinn Hub®.

     The Zinn Hub® contract. Every paid SEO Autopilot purchase made through a Zinn Hub® link
    (`source=zinnhub`), ordered by when it last changed. A row whose status changes (a refund, a stopped
    renewal) comes again after the cursor, so a reader that stores `next_cursor` and asks again sees
    every change in order. Purchases not yet paid are absent. Statuses: `paid` (paid, being set up),
    `active` (running), `cancelled` (renewal stopped, or replaced), `refunded`. No customer data is
    returned.

    Authenticated by the shared key in `X-Partner-Key` (Vault `secret/zinnhub/seo-autopilot-orders-
    feed`, field `key`; `previous` is accepted while a rotation is open). With no key configured the
    answer is `404 not_configured`, never an empty list.

    Args:
        cursor (str | Unset):
        per_page (int | Unset):  Default: 100.
        x_partner_key (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnHubSeoAutopilotOrderPage]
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
) -> Error | ZinnHubSeoAutopilotOrderPage | None:
    """Change log of SEO Autopilot orders attributed to Zinn Hub®.

     The Zinn Hub® contract. Every paid SEO Autopilot purchase made through a Zinn Hub® link
    (`source=zinnhub`), ordered by when it last changed. A row whose status changes (a refund, a stopped
    renewal) comes again after the cursor, so a reader that stores `next_cursor` and asks again sees
    every change in order. Purchases not yet paid are absent. Statuses: `paid` (paid, being set up),
    `active` (running), `cancelled` (renewal stopped, or replaced), `refunded`. No customer data is
    returned.

    Authenticated by the shared key in `X-Partner-Key` (Vault `secret/zinnhub/seo-autopilot-orders-
    feed`, field `key`; `previous` is accepted while a rotation is open). With no key configured the
    answer is `404 not_configured`, never an empty list.

    Args:
        cursor (str | Unset):
        per_page (int | Unset):  Default: 100.
        x_partner_key (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnHubSeoAutopilotOrderPage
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
) -> Response[Error | ZinnHubSeoAutopilotOrderPage]:
    """Change log of SEO Autopilot orders attributed to Zinn Hub®.

     The Zinn Hub® contract. Every paid SEO Autopilot purchase made through a Zinn Hub® link
    (`source=zinnhub`), ordered by when it last changed. A row whose status changes (a refund, a stopped
    renewal) comes again after the cursor, so a reader that stores `next_cursor` and asks again sees
    every change in order. Purchases not yet paid are absent. Statuses: `paid` (paid, being set up),
    `active` (running), `cancelled` (renewal stopped, or replaced), `refunded`. No customer data is
    returned.

    Authenticated by the shared key in `X-Partner-Key` (Vault `secret/zinnhub/seo-autopilot-orders-
    feed`, field `key`; `previous` is accepted while a rotation is open). With no key configured the
    answer is `404 not_configured`, never an empty list.

    Args:
        cursor (str | Unset):
        per_page (int | Unset):  Default: 100.
        x_partner_key (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnHubSeoAutopilotOrderPage]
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
) -> Error | ZinnHubSeoAutopilotOrderPage | None:
    """Change log of SEO Autopilot orders attributed to Zinn Hub®.

     The Zinn Hub® contract. Every paid SEO Autopilot purchase made through a Zinn Hub® link
    (`source=zinnhub`), ordered by when it last changed. A row whose status changes (a refund, a stopped
    renewal) comes again after the cursor, so a reader that stores `next_cursor` and asks again sees
    every change in order. Purchases not yet paid are absent. Statuses: `paid` (paid, being set up),
    `active` (running), `cancelled` (renewal stopped, or replaced), `refunded`. No customer data is
    returned.

    Authenticated by the shared key in `X-Partner-Key` (Vault `secret/zinnhub/seo-autopilot-orders-
    feed`, field `key`; `previous` is accepted while a rotation is open). With no key configured the
    answer is `404 not_configured`, never an empty list.

    Args:
        cursor (str | Unset):
        per_page (int | Unset):  Default: 100.
        x_partner_key (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnHubSeoAutopilotOrderPage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            per_page=per_page,
            x_partner_key=x_partner_key,
        )
    ).parsed
