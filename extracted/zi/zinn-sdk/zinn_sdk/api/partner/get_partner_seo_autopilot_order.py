from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_seo_autopilot_order import PartnerSeoAutopilotOrder
from ...types import Response


def _get_kwargs(
    external_id: str,
    order_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner/customers/{external_id}/seo-autopilot-orders/{order_id}".format(
            external_id=quote(str(external_id), safe=""),
            order_id=quote(str(order_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerSeoAutopilotOrder | None:
    if response.status_code == 200:
        response_200 = PartnerSeoAutopilotOrder.from_dict(response.json())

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
) -> Response[Error | PartnerSeoAutopilotOrder]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerSeoAutopilotOrder]:
    """One SEO add-on order you placed for this customer, with its status and deliverables.

     `status` is `in_progress`, `delivered`, `on_hold` or `cancelled`, with a stable `status_reason`
    (`test_customer`, `cancelled_by_partner`, `fulfilment_failed`, or null). Another partner's order, or
    one for another of your customers, is `404`. Requires `partner.seo_autopilot`.

    Args:
        external_id (str):
        order_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSeoAutopilotOrder]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        order_id=order_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerSeoAutopilotOrder | None:
    """One SEO add-on order you placed for this customer, with its status and deliverables.

     `status` is `in_progress`, `delivered`, `on_hold` or `cancelled`, with a stable `status_reason`
    (`test_customer`, `cancelled_by_partner`, `fulfilment_failed`, or null). Another partner's order, or
    one for another of your customers, is `404`. Requires `partner.seo_autopilot`.

    Args:
        external_id (str):
        order_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSeoAutopilotOrder
    """

    return sync_detailed(
        external_id=external_id,
        order_id=order_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerSeoAutopilotOrder]:
    """One SEO add-on order you placed for this customer, with its status and deliverables.

     `status` is `in_progress`, `delivered`, `on_hold` or `cancelled`, with a stable `status_reason`
    (`test_customer`, `cancelled_by_partner`, `fulfilment_failed`, or null). Another partner's order, or
    one for another of your customers, is `404`. Requires `partner.seo_autopilot`.

    Args:
        external_id (str):
        order_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSeoAutopilotOrder]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        order_id=order_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerSeoAutopilotOrder | None:
    """One SEO add-on order you placed for this customer, with its status and deliverables.

     `status` is `in_progress`, `delivered`, `on_hold` or `cancelled`, with a stable `status_reason`
    (`test_customer`, `cancelled_by_partner`, `fulfilment_failed`, or null). Another partner's order, or
    one for another of your customers, is `404`. Requires `partner.seo_autopilot`.

    Args:
        external_id (str):
        order_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSeoAutopilotOrder
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            order_id=order_id,
            client=client,
        )
    ).parsed
