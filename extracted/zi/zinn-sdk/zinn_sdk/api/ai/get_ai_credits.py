from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_credit_overview import AiCreditOverview
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ai/credits",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiCreditOverview | Error | None:
    if response.status_code == 200:
        response_200 = AiCreditOverview.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AiCreditOverview | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AiCreditOverview | Error]:
    """Zinn® credit balance, whether to offer more, and the packs for sale.

     Everything the three credit surfaces need, in **one** request: the balance, whether this customer is
    genuinely short, and the packs they can buy.

    The AI page, the header chip and the upsell banner all read this endpoint rather than each deciding
    "is this customer low?" for itself. Two behaviours reading one fact is how a header comes to nag
    somebody the banner has decided is fine, so `state.is_low` is computed server-side and every surface
    renders it.

    `state.on_byo` is `true` only when a live customer key exists for **every** provider we route to, so
    credits genuinely cannot be spent. The banner must stay silent in that case: selling credit to
    somebody whose every call runs on their own key sells them something that will never be spent. It is
    **not** "this org has a key" — a customer holding one Anthropic key still pays us for Google, OpenAI
    and xAI.

    Amounts are USD **micros** (1 minor unit = 10,000 micros; 1 USD = 1,000,000), because one model call
    costs a fraction of a cent and rounding each one up to a penny over-bills by two orders of
    magnitude. `packs[].price_minor` is ordinary integer minor units, because that is what the customer
    is charged. Requires `sites.view` or `billing.view` (either opens it, so the billing role sees the
    balance it tops up; a member holding the two in different orgs reaches each with `?org_id=`).

    The AI credits an active plan includes (`inference_credits_monthly`, Zinn® AI Hosting) are granted
    before the balance is read, once per monthly slot of the subscription's period: one credit is 1,000
    micros (USD 0.001) of usage at the price charged, so 5,000 credits are USD 5. Only an `active`
    subscription of an org in good standing earns a grant. The grant appears in `history` as a `grant`
    row whose `note` is the token `plan_credit:<credits>`, which the dashboard renders as a translated
    sentence.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiCreditOverview | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AiCreditOverview | Error | None:
    """Zinn® credit balance, whether to offer more, and the packs for sale.

     Everything the three credit surfaces need, in **one** request: the balance, whether this customer is
    genuinely short, and the packs they can buy.

    The AI page, the header chip and the upsell banner all read this endpoint rather than each deciding
    "is this customer low?" for itself. Two behaviours reading one fact is how a header comes to nag
    somebody the banner has decided is fine, so `state.is_low` is computed server-side and every surface
    renders it.

    `state.on_byo` is `true` only when a live customer key exists for **every** provider we route to, so
    credits genuinely cannot be spent. The banner must stay silent in that case: selling credit to
    somebody whose every call runs on their own key sells them something that will never be spent. It is
    **not** "this org has a key" — a customer holding one Anthropic key still pays us for Google, OpenAI
    and xAI.

    Amounts are USD **micros** (1 minor unit = 10,000 micros; 1 USD = 1,000,000), because one model call
    costs a fraction of a cent and rounding each one up to a penny over-bills by two orders of
    magnitude. `packs[].price_minor` is ordinary integer minor units, because that is what the customer
    is charged. Requires `sites.view` or `billing.view` (either opens it, so the billing role sees the
    balance it tops up; a member holding the two in different orgs reaches each with `?org_id=`).

    The AI credits an active plan includes (`inference_credits_monthly`, Zinn® AI Hosting) are granted
    before the balance is read, once per monthly slot of the subscription's period: one credit is 1,000
    micros (USD 0.001) of usage at the price charged, so 5,000 credits are USD 5. Only an `active`
    subscription of an org in good standing earns a grant. The grant appears in `history` as a `grant`
    row whose `note` is the token `plan_credit:<credits>`, which the dashboard renders as a translated
    sentence.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiCreditOverview | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AiCreditOverview | Error]:
    """Zinn® credit balance, whether to offer more, and the packs for sale.

     Everything the three credit surfaces need, in **one** request: the balance, whether this customer is
    genuinely short, and the packs they can buy.

    The AI page, the header chip and the upsell banner all read this endpoint rather than each deciding
    "is this customer low?" for itself. Two behaviours reading one fact is how a header comes to nag
    somebody the banner has decided is fine, so `state.is_low` is computed server-side and every surface
    renders it.

    `state.on_byo` is `true` only when a live customer key exists for **every** provider we route to, so
    credits genuinely cannot be spent. The banner must stay silent in that case: selling credit to
    somebody whose every call runs on their own key sells them something that will never be spent. It is
    **not** "this org has a key" — a customer holding one Anthropic key still pays us for Google, OpenAI
    and xAI.

    Amounts are USD **micros** (1 minor unit = 10,000 micros; 1 USD = 1,000,000), because one model call
    costs a fraction of a cent and rounding each one up to a penny over-bills by two orders of
    magnitude. `packs[].price_minor` is ordinary integer minor units, because that is what the customer
    is charged. Requires `sites.view` or `billing.view` (either opens it, so the billing role sees the
    balance it tops up; a member holding the two in different orgs reaches each with `?org_id=`).

    The AI credits an active plan includes (`inference_credits_monthly`, Zinn® AI Hosting) are granted
    before the balance is read, once per monthly slot of the subscription's period: one credit is 1,000
    micros (USD 0.001) of usage at the price charged, so 5,000 credits are USD 5. Only an `active`
    subscription of an org in good standing earns a grant. The grant appears in `history` as a `grant`
    row whose `note` is the token `plan_credit:<credits>`, which the dashboard renders as a translated
    sentence.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiCreditOverview | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AiCreditOverview | Error | None:
    """Zinn® credit balance, whether to offer more, and the packs for sale.

     Everything the three credit surfaces need, in **one** request: the balance, whether this customer is
    genuinely short, and the packs they can buy.

    The AI page, the header chip and the upsell banner all read this endpoint rather than each deciding
    "is this customer low?" for itself. Two behaviours reading one fact is how a header comes to nag
    somebody the banner has decided is fine, so `state.is_low` is computed server-side and every surface
    renders it.

    `state.on_byo` is `true` only when a live customer key exists for **every** provider we route to, so
    credits genuinely cannot be spent. The banner must stay silent in that case: selling credit to
    somebody whose every call runs on their own key sells them something that will never be spent. It is
    **not** "this org has a key" — a customer holding one Anthropic key still pays us for Google, OpenAI
    and xAI.

    Amounts are USD **micros** (1 minor unit = 10,000 micros; 1 USD = 1,000,000), because one model call
    costs a fraction of a cent and rounding each one up to a penny over-bills by two orders of
    magnitude. `packs[].price_minor` is ordinary integer minor units, because that is what the customer
    is charged. Requires `sites.view` or `billing.view` (either opens it, so the billing role sees the
    balance it tops up; a member holding the two in different orgs reaches each with `?org_id=`).

    The AI credits an active plan includes (`inference_credits_monthly`, Zinn® AI Hosting) are granted
    before the balance is read, once per monthly slot of the subscription's period: one credit is 1,000
    micros (USD 0.001) of usage at the price charged, so 5,000 credits are USD 5. Only an `active`
    subscription of an org in good standing earns a grant. The grant appears in `history` as a `grant`
    row whose `note` is the token `plan_credit:<credits>`, which the dashboard renders as a translated
    sentence.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiCreditOverview | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
