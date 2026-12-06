from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.offer_list import OfferList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/offers",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | OfferList | None:
    if response.status_code == 200:
        response_200 = OfferList.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | OfferList]:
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
    locale: str | Unset = UNSET,
) -> Response[Error | OfferList]:
    """The upsells this customer has earned, best first.

     ⚖️ Owner, 2026-08-28: *"on the app overview screen should we not upsell some things"*, and — on how
    they are chosen — *"we shuld have 3 there and they should roate ... we should be able to devide in
    admin which ones to incluide and which not with siple on off swithc"*.

    Every **active** offer whose audience reaches this customer and whose signal is true for them,
    ordered by the rank an operator set, with copy already translated into the reader's own language.

    ⛔ **Every earned offer is returned, not the first `slots` of them.** The rotation that shows a
    different few on each visit is the client's, and it can only rotate over what it is given —
    truncating here would leave the dashboard cycling the same three cards for ever while appearing to
    work. The list is bounded by the size of a catalogue staff maintain by hand: tens, never thousands.

    ⛔ A reseller's own client is served an **empty list**, whatever the catalogue says. Selling Zinn®
    products at Zinn® prices inside a reseller's white-labelled dashboard, to the reseller's customer,
    undercuts the reseller who is paying us (owner ruling, same day). An account that is not in good
    standing is likewise never sold to (§2.46).

    ⛔ An offer whose link names a site the reader does not have is **dropped**, not rendered with a
    broken destination. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OfferList]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | OfferList | None:
    """The upsells this customer has earned, best first.

     ⚖️ Owner, 2026-08-28: *"on the app overview screen should we not upsell some things"*, and — on how
    they are chosen — *"we shuld have 3 there and they should roate ... we should be able to devide in
    admin which ones to incluide and which not with siple on off swithc"*.

    Every **active** offer whose audience reaches this customer and whose signal is true for them,
    ordered by the rank an operator set, with copy already translated into the reader's own language.

    ⛔ **Every earned offer is returned, not the first `slots` of them.** The rotation that shows a
    different few on each visit is the client's, and it can only rotate over what it is given —
    truncating here would leave the dashboard cycling the same three cards for ever while appearing to
    work. The list is bounded by the size of a catalogue staff maintain by hand: tens, never thousands.

    ⛔ A reseller's own client is served an **empty list**, whatever the catalogue says. Selling Zinn®
    products at Zinn® prices inside a reseller's white-labelled dashboard, to the reseller's customer,
    undercuts the reseller who is paying us (owner ruling, same day). An account that is not in good
    standing is likewise never sold to (§2.46).

    ⛔ An offer whose link names a site the reader does not have is **dropped**, not rendered with a
    broken destination. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OfferList
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | OfferList]:
    """The upsells this customer has earned, best first.

     ⚖️ Owner, 2026-08-28: *"on the app overview screen should we not upsell some things"*, and — on how
    they are chosen — *"we shuld have 3 there and they should roate ... we should be able to devide in
    admin which ones to incluide and which not with siple on off swithc"*.

    Every **active** offer whose audience reaches this customer and whose signal is true for them,
    ordered by the rank an operator set, with copy already translated into the reader's own language.

    ⛔ **Every earned offer is returned, not the first `slots` of them.** The rotation that shows a
    different few on each visit is the client's, and it can only rotate over what it is given —
    truncating here would leave the dashboard cycling the same three cards for ever while appearing to
    work. The list is bounded by the size of a catalogue staff maintain by hand: tens, never thousands.

    ⛔ A reseller's own client is served an **empty list**, whatever the catalogue says. Selling Zinn®
    products at Zinn® prices inside a reseller's white-labelled dashboard, to the reseller's customer,
    undercuts the reseller who is paying us (owner ruling, same day). An account that is not in good
    standing is likewise never sold to (§2.46).

    ⛔ An offer whose link names a site the reader does not have is **dropped**, not rendered with a
    broken destination. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OfferList]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | OfferList | None:
    """The upsells this customer has earned, best first.

     ⚖️ Owner, 2026-08-28: *"on the app overview screen should we not upsell some things"*, and — on how
    they are chosen — *"we shuld have 3 there and they should roate ... we should be able to devide in
    admin which ones to incluide and which not with siple on off swithc"*.

    Every **active** offer whose audience reaches this customer and whose signal is true for them,
    ordered by the rank an operator set, with copy already translated into the reader's own language.

    ⛔ **Every earned offer is returned, not the first `slots` of them.** The rotation that shows a
    different few on each visit is the client's, and it can only rotate over what it is given —
    truncating here would leave the dashboard cycling the same three cards for ever while appearing to
    work. The list is bounded by the size of a catalogue staff maintain by hand: tens, never thousands.

    ⛔ A reseller's own client is served an **empty list**, whatever the catalogue says. Selling Zinn®
    products at Zinn® prices inside a reseller's white-labelled dashboard, to the reseller's customer,
    undercuts the reseller who is paying us (owner ruling, same day). An account that is not in good
    standing is likewise never sold to (§2.46).

    ⛔ An offer whose link names a site the reader does not have is **dropped**, not rendered with a
    broken destination. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OfferList
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            locale=locale,
        )
    ).parsed
