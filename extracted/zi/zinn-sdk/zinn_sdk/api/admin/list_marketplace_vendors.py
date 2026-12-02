from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_vendor_list import MarketplaceVendorList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    q: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["q"] = q

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/vendors",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceVendorList | None:
    if response.status_code == 200:
        response_200 = MarketplaceVendorList.from_dict(response.json())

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
) -> Response[Error | MarketplaceVendorList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
) -> Response[Error | MarketplaceVendorList]:
    """The marketplace's selling entities (staff).

     docs/78 §3. A vendor is an **org that additionally sells** — not a role on a user and not a second
    account system — so a hosting customer becomes a vendor without a second login and a standalone
    vendor is an org with no hosting products.

    Exactly one row carries `is_first_party`: Zinn® itself. Its listings skip approval and its sales
    take no commission and create no payout (§6).

    Args:
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVendorList]
    """

    kwargs = _get_kwargs(
        q=q,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
) -> Error | MarketplaceVendorList | None:
    """The marketplace's selling entities (staff).

     docs/78 §3. A vendor is an **org that additionally sells** — not a role on a user and not a second
    account system — so a hosting customer becomes a vendor without a second login and a standalone
    vendor is an org with no hosting products.

    Exactly one row carries `is_first_party`: Zinn® itself. Its listings skip approval and its sales
    take no commission and create no payout (§6).

    Args:
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVendorList
    """

    return sync_detailed(
        client=client,
        q=q,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
) -> Response[Error | MarketplaceVendorList]:
    """The marketplace's selling entities (staff).

     docs/78 §3. A vendor is an **org that additionally sells** — not a role on a user and not a second
    account system — so a hosting customer becomes a vendor without a second login and a standalone
    vendor is an org with no hosting products.

    Exactly one row carries `is_first_party`: Zinn® itself. Its listings skip approval and its sales
    take no commission and create no payout (§6).

    Args:
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVendorList]
    """

    kwargs = _get_kwargs(
        q=q,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
) -> Error | MarketplaceVendorList | None:
    """The marketplace's selling entities (staff).

     docs/78 §3. A vendor is an **org that additionally sells** — not a role on a user and not a second
    account system — so a hosting customer becomes a vendor without a second login and a standalone
    vendor is an org with no hosting products.

    Exactly one row carries `is_first_party`: Zinn® itself. Its listings skip approval and its sales
    take no commission and create no payout (§6).

    Args:
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVendorList
    """

    return (
        await asyncio_detailed(
            client=client,
            q=q,
        )
    ).parsed
