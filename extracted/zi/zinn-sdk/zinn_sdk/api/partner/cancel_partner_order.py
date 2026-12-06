from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_order import PartnerOrder
from ...types import Response


def _get_kwargs(
    order_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/orders/{order_id}/cancel".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PartnerOrder | None:
    if response.status_code == 200:
        response_200 = PartnerOrder.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | PartnerOrder]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerOrder]:
    """Cancel an order of yours that has not been fulfilled.

     Stops an order you placed that has **not** been paid for and **not** been fulfilled — the stale rows
    left behind by verification and abandoned checkouts. Requires `partner.domains`.

    **It never moves money.** An order that has been paid is refused, not refunded: a refund is a
    separate, deliberate conversation. This is enforced by the order lifecycle itself, which has no
    transition from a paid state to a cancelled one, and not merely by this endpoint.

    **It is not a subscription control.** It cannot end a subscription, stop a renewal or tear down
    anything already provisioned. A verb that did both is how somebody eventually ends a paying
    customer's hosting while meaning to tidy a test order.

    **It is idempotent.** Cancelling an order that is already cancelled is a `200` carrying the current
    state, not a refusal, so a retry after a timeout is safe.

    **Refusals are machine-readable** under `error.details[].code` — `error.code` is the HTTP class and
    is not what you branch on:
    - `not_yours` — the order exists in a customer's org you can reach, but you did not
      place it (it is the customer's own, or another partner's). Alert your staff; it means
      a reference has been crossed somewhere on your side.
    - `already_paid` — money has moved. This is a refund conversation, not a cancellation.
      An order that is mid-fulfilment reports this too: the money is the harder half to
      undo.
    - `already_fulfilled` — at least one line has been delivered. A registered domain
      cannot be un-registered, so the whole call is refused rather than half-applied — an
      order whose state did not describe reality would fail your reconciliation for ever.
      When a *line* is the cause, that detail entry carries `field: "lines"` and names the
      domain in its own **`domain`** key. Branch on `domain`, never on the text of
      `message`: the sentence is translated and its wording is not part of this contract.

    An order whose customer account no longer exists here is a `409` carrying `details[].code =
    account_gone`: nothing is changed, and a retry gets the same answer.

    An order id that does not exist, or one you have no reach into at all, is a `404` carrying
    `details[].code = unknown_reference`. The two cases are deliberately indistinguishable: telling you
    that an id exists but is out of your reach would report on other tenants' data.

    Args:
        order_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerOrder]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerOrder | None:
    """Cancel an order of yours that has not been fulfilled.

     Stops an order you placed that has **not** been paid for and **not** been fulfilled — the stale rows
    left behind by verification and abandoned checkouts. Requires `partner.domains`.

    **It never moves money.** An order that has been paid is refused, not refunded: a refund is a
    separate, deliberate conversation. This is enforced by the order lifecycle itself, which has no
    transition from a paid state to a cancelled one, and not merely by this endpoint.

    **It is not a subscription control.** It cannot end a subscription, stop a renewal or tear down
    anything already provisioned. A verb that did both is how somebody eventually ends a paying
    customer's hosting while meaning to tidy a test order.

    **It is idempotent.** Cancelling an order that is already cancelled is a `200` carrying the current
    state, not a refusal, so a retry after a timeout is safe.

    **Refusals are machine-readable** under `error.details[].code` — `error.code` is the HTTP class and
    is not what you branch on:
    - `not_yours` — the order exists in a customer's org you can reach, but you did not
      place it (it is the customer's own, or another partner's). Alert your staff; it means
      a reference has been crossed somewhere on your side.
    - `already_paid` — money has moved. This is a refund conversation, not a cancellation.
      An order that is mid-fulfilment reports this too: the money is the harder half to
      undo.
    - `already_fulfilled` — at least one line has been delivered. A registered domain
      cannot be un-registered, so the whole call is refused rather than half-applied — an
      order whose state did not describe reality would fail your reconciliation for ever.
      When a *line* is the cause, that detail entry carries `field: "lines"` and names the
      domain in its own **`domain`** key. Branch on `domain`, never on the text of
      `message`: the sentence is translated and its wording is not part of this contract.

    An order whose customer account no longer exists here is a `409` carrying `details[].code =
    account_gone`: nothing is changed, and a retry gets the same answer.

    An order id that does not exist, or one you have no reach into at all, is a `404` carrying
    `details[].code = unknown_reference`. The two cases are deliberately indistinguishable: telling you
    that an id exists but is out of your reach would report on other tenants' data.

    Args:
        order_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerOrder
    """

    return sync_detailed(
        order_id=order_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerOrder]:
    """Cancel an order of yours that has not been fulfilled.

     Stops an order you placed that has **not** been paid for and **not** been fulfilled — the stale rows
    left behind by verification and abandoned checkouts. Requires `partner.domains`.

    **It never moves money.** An order that has been paid is refused, not refunded: a refund is a
    separate, deliberate conversation. This is enforced by the order lifecycle itself, which has no
    transition from a paid state to a cancelled one, and not merely by this endpoint.

    **It is not a subscription control.** It cannot end a subscription, stop a renewal or tear down
    anything already provisioned. A verb that did both is how somebody eventually ends a paying
    customer's hosting while meaning to tidy a test order.

    **It is idempotent.** Cancelling an order that is already cancelled is a `200` carrying the current
    state, not a refusal, so a retry after a timeout is safe.

    **Refusals are machine-readable** under `error.details[].code` — `error.code` is the HTTP class and
    is not what you branch on:
    - `not_yours` — the order exists in a customer's org you can reach, but you did not
      place it (it is the customer's own, or another partner's). Alert your staff; it means
      a reference has been crossed somewhere on your side.
    - `already_paid` — money has moved. This is a refund conversation, not a cancellation.
      An order that is mid-fulfilment reports this too: the money is the harder half to
      undo.
    - `already_fulfilled` — at least one line has been delivered. A registered domain
      cannot be un-registered, so the whole call is refused rather than half-applied — an
      order whose state did not describe reality would fail your reconciliation for ever.
      When a *line* is the cause, that detail entry carries `field: "lines"` and names the
      domain in its own **`domain`** key. Branch on `domain`, never on the text of
      `message`: the sentence is translated and its wording is not part of this contract.

    An order whose customer account no longer exists here is a `409` carrying `details[].code =
    account_gone`: nothing is changed, and a retry gets the same answer.

    An order id that does not exist, or one you have no reach into at all, is a `404` carrying
    `details[].code = unknown_reference`. The two cases are deliberately indistinguishable: telling you
    that an id exists but is out of your reach would report on other tenants' data.

    Args:
        order_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerOrder]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerOrder | None:
    """Cancel an order of yours that has not been fulfilled.

     Stops an order you placed that has **not** been paid for and **not** been fulfilled — the stale rows
    left behind by verification and abandoned checkouts. Requires `partner.domains`.

    **It never moves money.** An order that has been paid is refused, not refunded: a refund is a
    separate, deliberate conversation. This is enforced by the order lifecycle itself, which has no
    transition from a paid state to a cancelled one, and not merely by this endpoint.

    **It is not a subscription control.** It cannot end a subscription, stop a renewal or tear down
    anything already provisioned. A verb that did both is how somebody eventually ends a paying
    customer's hosting while meaning to tidy a test order.

    **It is idempotent.** Cancelling an order that is already cancelled is a `200` carrying the current
    state, not a refusal, so a retry after a timeout is safe.

    **Refusals are machine-readable** under `error.details[].code` — `error.code` is the HTTP class and
    is not what you branch on:
    - `not_yours` — the order exists in a customer's org you can reach, but you did not
      place it (it is the customer's own, or another partner's). Alert your staff; it means
      a reference has been crossed somewhere on your side.
    - `already_paid` — money has moved. This is a refund conversation, not a cancellation.
      An order that is mid-fulfilment reports this too: the money is the harder half to
      undo.
    - `already_fulfilled` — at least one line has been delivered. A registered domain
      cannot be un-registered, so the whole call is refused rather than half-applied — an
      order whose state did not describe reality would fail your reconciliation for ever.
      When a *line* is the cause, that detail entry carries `field: "lines"` and names the
      domain in its own **`domain`** key. Branch on `domain`, never on the text of
      `message`: the sentence is translated and its wording is not part of this contract.

    An order whose customer account no longer exists here is a `409` carrying `details[].code =
    account_gone`: nothing is changed, and a retry gets the same answer.

    An order id that does not exist, or one you have no reach into at all, is a `404` carrying
    `details[].code = unknown_reference`. The two cases are deliberately indistinguishable: telling you
    that an id exists but is out of your reach would report on other tenants' data.

    Args:
        order_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerOrder
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
        )
    ).parsed
