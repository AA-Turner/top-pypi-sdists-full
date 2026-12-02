from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_hosting_order import PartnerHostingOrder
from ...types import Response


def _get_kwargs(
    external_id: str,
    trial_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/trials/{trial_id}/cancel".format(
            external_id=quote(str(external_id), safe=""),
            trial_id=quote(str(trial_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerHostingOrder | None:
    if response.status_code == 200:
        response_200 = PartnerHostingOrder.from_dict(response.json())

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
) -> Response[Error | PartnerHostingOrder]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    trial_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerHostingOrder]:
    """End a card-free trial you started, now.

     Ends a trial you started with `createPartnerHostingOrder` `trial: true` (the id is `trial.trial_id`
    on `getPartnerHostingOrder`). The trial goes `canceled` at once, its site stops serving and its
    deletion is scheduled, and nothing is billed before or after. The response is the trial ORDER: its
    `trial.status` reads `canceled`; the order's own `status` stays `completed`, because a settled $0
    order is a historical fact. Repeating the call is safe and returns the same body. Refusals,
    `details[0].code`: `not_owned` (a `404` — not a trial you started for this customer),
    `already_converted` (it became a paid plan: cancel the subscription instead), `already_ended` (past
    its cut-off; its site is already stopped). Open this on `hosting_orders.trial.cancel`. Requires
    `partner.domains`.

    Args:
        external_id (str):
        trial_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerHostingOrder]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        trial_id=trial_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    trial_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerHostingOrder | None:
    """End a card-free trial you started, now.

     Ends a trial you started with `createPartnerHostingOrder` `trial: true` (the id is `trial.trial_id`
    on `getPartnerHostingOrder`). The trial goes `canceled` at once, its site stops serving and its
    deletion is scheduled, and nothing is billed before or after. The response is the trial ORDER: its
    `trial.status` reads `canceled`; the order's own `status` stays `completed`, because a settled $0
    order is a historical fact. Repeating the call is safe and returns the same body. Refusals,
    `details[0].code`: `not_owned` (a `404` — not a trial you started for this customer),
    `already_converted` (it became a paid plan: cancel the subscription instead), `already_ended` (past
    its cut-off; its site is already stopped). Open this on `hosting_orders.trial.cancel`. Requires
    `partner.domains`.

    Args:
        external_id (str):
        trial_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerHostingOrder
    """

    return sync_detailed(
        external_id=external_id,
        trial_id=trial_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    trial_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerHostingOrder]:
    """End a card-free trial you started, now.

     Ends a trial you started with `createPartnerHostingOrder` `trial: true` (the id is `trial.trial_id`
    on `getPartnerHostingOrder`). The trial goes `canceled` at once, its site stops serving and its
    deletion is scheduled, and nothing is billed before or after. The response is the trial ORDER: its
    `trial.status` reads `canceled`; the order's own `status` stays `completed`, because a settled $0
    order is a historical fact. Repeating the call is safe and returns the same body. Refusals,
    `details[0].code`: `not_owned` (a `404` — not a trial you started for this customer),
    `already_converted` (it became a paid plan: cancel the subscription instead), `already_ended` (past
    its cut-off; its site is already stopped). Open this on `hosting_orders.trial.cancel`. Requires
    `partner.domains`.

    Args:
        external_id (str):
        trial_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerHostingOrder]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        trial_id=trial_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    trial_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerHostingOrder | None:
    """End a card-free trial you started, now.

     Ends a trial you started with `createPartnerHostingOrder` `trial: true` (the id is `trial.trial_id`
    on `getPartnerHostingOrder`). The trial goes `canceled` at once, its site stops serving and its
    deletion is scheduled, and nothing is billed before or after. The response is the trial ORDER: its
    `trial.status` reads `canceled`; the order's own `status` stays `completed`, because a settled $0
    order is a historical fact. Repeating the call is safe and returns the same body. Refusals,
    `details[0].code`: `not_owned` (a `404` — not a trial you started for this customer),
    `already_converted` (it became a paid plan: cancel the subscription instead), `already_ended` (past
    its cut-off; its site is already stopped). Open this on `hosting_orders.trial.cancel`. Requires
    `partner.domains`.

    Args:
        external_id (str):
        trial_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerHostingOrder
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            trial_id=trial_id,
            client=client,
        )
    ).parsed
