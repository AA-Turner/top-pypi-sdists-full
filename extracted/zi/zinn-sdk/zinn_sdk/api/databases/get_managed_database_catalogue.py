from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.managed_database_catalogue import ManagedDatabaseCatalogue
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["currency"] = currency

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/databases/catalogue",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ManagedDatabaseCatalogue | None:
    if response.status_code == 200:
        response_200 = ManagedDatabaseCatalogue.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ManagedDatabaseCatalogue]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ManagedDatabaseCatalogue]:
    """The managed-database sizes and engine versions on sale.

     What may be bought right now, per engine. Gated on `databases.view`. Each engine's versions are
    served from its own fence, so a major approaching end of life disappears from the picker with no
    frontend change — we stop selling one 180 days before upstream stops patching it, because a customer
    part-way through a term must never be stranded on an unpatched engine. MySQL 8.0 is the one
    exception and it says so: it is past upstream end of life, offered under a recorded carve-out on
    Percona's patched build, and flagged `past_upstream_eol` so a customer choosing it knows what they
    are choosing. Each size's `price_minor` + `currency` is what the basket will charge for one month,
    from the same source the cart prices from (the reseller's list for a reseller's client, else the
    catalogue price in `currency`), so the figure beside Buy is the charged figure. A currency with no
    price answers in USD, labelled USD; a client's cart stays in the buyer's currency and rates itself.
    A size priced in neither is left out.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedDatabaseCatalogue]
    """

    kwargs = _get_kwargs(
        currency=currency,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | ManagedDatabaseCatalogue | None:
    """The managed-database sizes and engine versions on sale.

     What may be bought right now, per engine. Gated on `databases.view`. Each engine's versions are
    served from its own fence, so a major approaching end of life disappears from the picker with no
    frontend change — we stop selling one 180 days before upstream stops patching it, because a customer
    part-way through a term must never be stranded on an unpatched engine. MySQL 8.0 is the one
    exception and it says so: it is past upstream end of life, offered under a recorded carve-out on
    Percona's patched build, and flagged `past_upstream_eol` so a customer choosing it knows what they
    are choosing. Each size's `price_minor` + `currency` is what the basket will charge for one month,
    from the same source the cart prices from (the reseller's list for a reseller's client, else the
    catalogue price in `currency`), so the figure beside Buy is the charged figure. A currency with no
    price answers in USD, labelled USD; a client's cart stays in the buyer's currency and rates itself.
    A size priced in neither is left out.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedDatabaseCatalogue
    """

    return sync_detailed(
        client=client,
        currency=currency,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ManagedDatabaseCatalogue]:
    """The managed-database sizes and engine versions on sale.

     What may be bought right now, per engine. Gated on `databases.view`. Each engine's versions are
    served from its own fence, so a major approaching end of life disappears from the picker with no
    frontend change — we stop selling one 180 days before upstream stops patching it, because a customer
    part-way through a term must never be stranded on an unpatched engine. MySQL 8.0 is the one
    exception and it says so: it is past upstream end of life, offered under a recorded carve-out on
    Percona's patched build, and flagged `past_upstream_eol` so a customer choosing it knows what they
    are choosing. Each size's `price_minor` + `currency` is what the basket will charge for one month,
    from the same source the cart prices from (the reseller's list for a reseller's client, else the
    catalogue price in `currency`), so the figure beside Buy is the charged figure. A currency with no
    price answers in USD, labelled USD; a client's cart stays in the buyer's currency and rates itself.
    A size priced in neither is left out.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedDatabaseCatalogue]
    """

    kwargs = _get_kwargs(
        currency=currency,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | ManagedDatabaseCatalogue | None:
    """The managed-database sizes and engine versions on sale.

     What may be bought right now, per engine. Gated on `databases.view`. Each engine's versions are
    served from its own fence, so a major approaching end of life disappears from the picker with no
    frontend change — we stop selling one 180 days before upstream stops patching it, because a customer
    part-way through a term must never be stranded on an unpatched engine. MySQL 8.0 is the one
    exception and it says so: it is past upstream end of life, offered under a recorded carve-out on
    Percona's patched build, and flagged `past_upstream_eol` so a customer choosing it knows what they
    are choosing. Each size's `price_minor` + `currency` is what the basket will charge for one month,
    from the same source the cart prices from (the reseller's list for a reseller's client, else the
    catalogue price in `currency`), so the figure beside Buy is the charged figure. A currency with no
    price answers in USD, labelled USD; a client's cart stays in the buyer's currency and rates itself.
    A size priced in neither is left out.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedDatabaseCatalogue
    """

    return (
        await asyncio_detailed(
            client=client,
            currency=currency,
            org_id=org_id,
        )
    ).parsed
