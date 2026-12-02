from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_hosting_slots import PartnerHostingSlots
from ...types import Response


def _get_kwargs(
    external_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner/customers/{external_id}/hosting-slots".format(
            external_id=quote(str(external_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerHostingSlots | None:
    if response.status_code == 200:
        response_200 = PartnerHostingSlots.from_dict(response.json())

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
) -> Response[Error | PartnerHostingSlots]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerHostingSlots]:
    """How many sites each of your customer's hosting plans can still take.

     One row per product line the customer holds a site-hosting plan on. `max_sites`, `used_sites` and
    `free_sites` come from the SAME function that refuses a site create when a plan is full, so a row
    with `free_sites > 0` is one `createPartnerSiteMove` will accept. Every site that is not yet deleted
    counts as used — including one that failed to build and one being deleted. A customer on a free
    TRIAL has a row too (`kind: trial`): its `subscription_id` is the trial's id, which
    `createPartnerSiteMove` accepts as `subscription_id`. `replaceable_sites` lists the sites a move may
    import into instead of taking a free slot, each with `replaceable_reason`: `temporary_host` (still
    on a temporary address of ours) or `empty_starter` (the site the plan or trial was delivered with,
    on the customer's own domain, never imported into — the move re-checks that it is still empty and
    refuses with `replace_site_not_empty` if it is not). `available_sites` is `free_sites` plus the
    replaceable ones: the number to decide on whether a move can be offered. A plan that cannot take an
    imported site is listed with `importable: false` so you can say why. Requires `partner.domains`.

    Args:
        external_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerHostingSlots]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerHostingSlots | None:
    """How many sites each of your customer's hosting plans can still take.

     One row per product line the customer holds a site-hosting plan on. `max_sites`, `used_sites` and
    `free_sites` come from the SAME function that refuses a site create when a plan is full, so a row
    with `free_sites > 0` is one `createPartnerSiteMove` will accept. Every site that is not yet deleted
    counts as used — including one that failed to build and one being deleted. A customer on a free
    TRIAL has a row too (`kind: trial`): its `subscription_id` is the trial's id, which
    `createPartnerSiteMove` accepts as `subscription_id`. `replaceable_sites` lists the sites a move may
    import into instead of taking a free slot, each with `replaceable_reason`: `temporary_host` (still
    on a temporary address of ours) or `empty_starter` (the site the plan or trial was delivered with,
    on the customer's own domain, never imported into — the move re-checks that it is still empty and
    refuses with `replace_site_not_empty` if it is not). `available_sites` is `free_sites` plus the
    replaceable ones: the number to decide on whether a move can be offered. A plan that cannot take an
    imported site is listed with `importable: false` so you can say why. Requires `partner.domains`.

    Args:
        external_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerHostingSlots
    """

    return sync_detailed(
        external_id=external_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerHostingSlots]:
    """How many sites each of your customer's hosting plans can still take.

     One row per product line the customer holds a site-hosting plan on. `max_sites`, `used_sites` and
    `free_sites` come from the SAME function that refuses a site create when a plan is full, so a row
    with `free_sites > 0` is one `createPartnerSiteMove` will accept. Every site that is not yet deleted
    counts as used — including one that failed to build and one being deleted. A customer on a free
    TRIAL has a row too (`kind: trial`): its `subscription_id` is the trial's id, which
    `createPartnerSiteMove` accepts as `subscription_id`. `replaceable_sites` lists the sites a move may
    import into instead of taking a free slot, each with `replaceable_reason`: `temporary_host` (still
    on a temporary address of ours) or `empty_starter` (the site the plan or trial was delivered with,
    on the customer's own domain, never imported into — the move re-checks that it is still empty and
    refuses with `replace_site_not_empty` if it is not). `available_sites` is `free_sites` plus the
    replaceable ones: the number to decide on whether a move can be offered. A plan that cannot take an
    imported site is listed with `importable: false` so you can say why. Requires `partner.domains`.

    Args:
        external_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerHostingSlots]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerHostingSlots | None:
    """How many sites each of your customer's hosting plans can still take.

     One row per product line the customer holds a site-hosting plan on. `max_sites`, `used_sites` and
    `free_sites` come from the SAME function that refuses a site create when a plan is full, so a row
    with `free_sites > 0` is one `createPartnerSiteMove` will accept. Every site that is not yet deleted
    counts as used — including one that failed to build and one being deleted. A customer on a free
    TRIAL has a row too (`kind: trial`): its `subscription_id` is the trial's id, which
    `createPartnerSiteMove` accepts as `subscription_id`. `replaceable_sites` lists the sites a move may
    import into instead of taking a free slot, each with `replaceable_reason`: `temporary_host` (still
    on a temporary address of ours) or `empty_starter` (the site the plan or trial was delivered with,
    on the customer's own domain, never imported into — the move re-checks that it is still empty and
    refuses with `replace_site_not_empty` if it is not). `available_sites` is `free_sites` plus the
    replaceable ones: the number to decide on whether a move can be offered. A plan that cannot take an
    imported site is listed with `importable: false` so you can say why. Requires `partner.domains`.

    Args:
        external_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerHostingSlots
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            client=client,
        )
    ).parsed
