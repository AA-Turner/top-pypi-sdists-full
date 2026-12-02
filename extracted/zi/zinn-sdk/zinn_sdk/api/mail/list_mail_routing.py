from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_routing_list import MailRoutingList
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
        "url": "/v1/mail/routing",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MailRoutingList | None:
    if response.status_code == 200:
        response_200 = MailRoutingList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MailRoutingList]:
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
) -> Response[Error | MailRoutingList]:
    """How every domain in this organization has its mail routed.

     One row per domain: which mechanism serves its mail, where its catch-all delivers, and whether the
    world agrees yet. Requires `mail.view`.

    ⛔ **A different question from `/v1/mail/services`, and the reason this endpoint had to exist.** A
    forwarding domain — the whole Footprint-Free line — deliberately has **no mail service**: it gets an
    alias that receives rather than a mailbox that stores, so it appears in no service list at any
    depth. Before this route, that customer could not see that their site forwards, could not see where
    to, and could not change it.

    `mechanism` is **derived, never chosen**: it is a function of the customer's own mail connection,
    the plan's mailbox allowance, and the domain's live DNS delegation — and a zone on Cloudflare is
    routed through Cloudflare Email Routing automatically, because it is free there and keeps the
    traffic off our relay. `mechanism_label` is the sentence explaining that choice, and it is the same
    one the operator log carries.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailRoutingList]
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
) -> Error | MailRoutingList | None:
    """How every domain in this organization has its mail routed.

     One row per domain: which mechanism serves its mail, where its catch-all delivers, and whether the
    world agrees yet. Requires `mail.view`.

    ⛔ **A different question from `/v1/mail/services`, and the reason this endpoint had to exist.** A
    forwarding domain — the whole Footprint-Free line — deliberately has **no mail service**: it gets an
    alias that receives rather than a mailbox that stores, so it appears in no service list at any
    depth. Before this route, that customer could not see that their site forwards, could not see where
    to, and could not change it.

    `mechanism` is **derived, never chosen**: it is a function of the customer's own mail connection,
    the plan's mailbox allowance, and the domain's live DNS delegation — and a zone on Cloudflare is
    routed through Cloudflare Email Routing automatically, because it is free there and keeps the
    traffic off our relay. `mechanism_label` is the sentence explaining that choice, and it is the same
    one the operator log carries.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailRoutingList
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | MailRoutingList]:
    """How every domain in this organization has its mail routed.

     One row per domain: which mechanism serves its mail, where its catch-all delivers, and whether the
    world agrees yet. Requires `mail.view`.

    ⛔ **A different question from `/v1/mail/services`, and the reason this endpoint had to exist.** A
    forwarding domain — the whole Footprint-Free line — deliberately has **no mail service**: it gets an
    alias that receives rather than a mailbox that stores, so it appears in no service list at any
    depth. Before this route, that customer could not see that their site forwards, could not see where
    to, and could not change it.

    `mechanism` is **derived, never chosen**: it is a function of the customer's own mail connection,
    the plan's mailbox allowance, and the domain's live DNS delegation — and a zone on Cloudflare is
    routed through Cloudflare Email Routing automatically, because it is free there and keeps the
    traffic off our relay. `mechanism_label` is the sentence explaining that choice, and it is the same
    one the operator log carries.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailRoutingList]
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
) -> Error | MailRoutingList | None:
    """How every domain in this organization has its mail routed.

     One row per domain: which mechanism serves its mail, where its catch-all delivers, and whether the
    world agrees yet. Requires `mail.view`.

    ⛔ **A different question from `/v1/mail/services`, and the reason this endpoint had to exist.** A
    forwarding domain — the whole Footprint-Free line — deliberately has **no mail service**: it gets an
    alias that receives rather than a mailbox that stores, so it appears in no service list at any
    depth. Before this route, that customer could not see that their site forwards, could not see where
    to, and could not change it.

    `mechanism` is **derived, never chosen**: it is a function of the customer's own mail connection,
    the plan's mailbox allowance, and the domain's live DNS delegation — and a zone on Cloudflare is
    routed through Cloudflare Email Routing automatically, because it is free there and keeps the
    traffic off our relay. `mechanism_label` is the sentence explaining that choice, and it is the same
    one the operator log carries.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailRoutingList
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
