from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_panel_products_host_type import ListPanelProductsHostType
from ...models.list_panel_products_kind import ListPanelProductsKind
from ...models.list_panel_products_response_200 import ListPanelProductsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    currency: str | Unset = "USD",
    host_type: ListPanelProductsHostType | Unset = UNSET,
    kind: ListPanelProductsKind | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["currency"] = currency

    json_host_type: str | Unset = UNSET
    if not isinstance(host_type, Unset):
        json_host_type = host_type.value

    params["hostType"] = json_host_type

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/panels/products",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListPanelProductsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListPanelProductsResponse200.from_dict(response.json())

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
) -> Response[Error | ListPanelProductsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = "USD",
    host_type: ListPanelProductsHostType | Unset = UNSET,
    kind: ListPanelProductsKind | Unset = UNSET,
) -> Response[Error | ListPanelProductsResponse200]:
    """Control-panel editions and extensions a customer can buy.

     The Plesk catalogue — every edition (Web Admin, Web Pro, Web Host, WordPress, Business &
    Collaboration) and the extensions that attach to one — priced in the currency asked for.

    ⛔ **`hostType` is not cosmetic and the wrong value sells a key the panel refuses.** Plesk prices a
    VPS licence and a dedicated-server licence as different SKUs at different money (measured
    2026-08-29: `EUR 21.20` against `EUR 24.00` for Web Host). Filtering by `hostType` always also
    returns `any` products, because most extensions genuinely do not care which kind of machine they run
    on.

    ⛔ **A product with no price in the requested currency is omitted, never returned at zero.** It
    cannot be bought in that currency, and rendering it free is the one error a customer would happily
    accept. Requires `sites.view`.

    Args:
        currency (str | Unset):  Default: 'USD'.
        host_type (ListPanelProductsHostType | Unset):
        kind (ListPanelProductsKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListPanelProductsResponse200]
    """

    kwargs = _get_kwargs(
        currency=currency,
        host_type=host_type,
        kind=kind,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = "USD",
    host_type: ListPanelProductsHostType | Unset = UNSET,
    kind: ListPanelProductsKind | Unset = UNSET,
) -> Error | ListPanelProductsResponse200 | None:
    """Control-panel editions and extensions a customer can buy.

     The Plesk catalogue — every edition (Web Admin, Web Pro, Web Host, WordPress, Business &
    Collaboration) and the extensions that attach to one — priced in the currency asked for.

    ⛔ **`hostType` is not cosmetic and the wrong value sells a key the panel refuses.** Plesk prices a
    VPS licence and a dedicated-server licence as different SKUs at different money (measured
    2026-08-29: `EUR 21.20` against `EUR 24.00` for Web Host). Filtering by `hostType` always also
    returns `any` products, because most extensions genuinely do not care which kind of machine they run
    on.

    ⛔ **A product with no price in the requested currency is omitted, never returned at zero.** It
    cannot be bought in that currency, and rendering it free is the one error a customer would happily
    accept. Requires `sites.view`.

    Args:
        currency (str | Unset):  Default: 'USD'.
        host_type (ListPanelProductsHostType | Unset):
        kind (ListPanelProductsKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListPanelProductsResponse200
    """

    return sync_detailed(
        client=client,
        currency=currency,
        host_type=host_type,
        kind=kind,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = "USD",
    host_type: ListPanelProductsHostType | Unset = UNSET,
    kind: ListPanelProductsKind | Unset = UNSET,
) -> Response[Error | ListPanelProductsResponse200]:
    """Control-panel editions and extensions a customer can buy.

     The Plesk catalogue — every edition (Web Admin, Web Pro, Web Host, WordPress, Business &
    Collaboration) and the extensions that attach to one — priced in the currency asked for.

    ⛔ **`hostType` is not cosmetic and the wrong value sells a key the panel refuses.** Plesk prices a
    VPS licence and a dedicated-server licence as different SKUs at different money (measured
    2026-08-29: `EUR 21.20` against `EUR 24.00` for Web Host). Filtering by `hostType` always also
    returns `any` products, because most extensions genuinely do not care which kind of machine they run
    on.

    ⛔ **A product with no price in the requested currency is omitted, never returned at zero.** It
    cannot be bought in that currency, and rendering it free is the one error a customer would happily
    accept. Requires `sites.view`.

    Args:
        currency (str | Unset):  Default: 'USD'.
        host_type (ListPanelProductsHostType | Unset):
        kind (ListPanelProductsKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListPanelProductsResponse200]
    """

    kwargs = _get_kwargs(
        currency=currency,
        host_type=host_type,
        kind=kind,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = "USD",
    host_type: ListPanelProductsHostType | Unset = UNSET,
    kind: ListPanelProductsKind | Unset = UNSET,
) -> Error | ListPanelProductsResponse200 | None:
    """Control-panel editions and extensions a customer can buy.

     The Plesk catalogue — every edition (Web Admin, Web Pro, Web Host, WordPress, Business &
    Collaboration) and the extensions that attach to one — priced in the currency asked for.

    ⛔ **`hostType` is not cosmetic and the wrong value sells a key the panel refuses.** Plesk prices a
    VPS licence and a dedicated-server licence as different SKUs at different money (measured
    2026-08-29: `EUR 21.20` against `EUR 24.00` for Web Host). Filtering by `hostType` always also
    returns `any` products, because most extensions genuinely do not care which kind of machine they run
    on.

    ⛔ **A product with no price in the requested currency is omitted, never returned at zero.** It
    cannot be bought in that currency, and rendering it free is the one error a customer would happily
    accept. Requires `sites.view`.

    Args:
        currency (str | Unset):  Default: 'USD'.
        host_type (ListPanelProductsHostType | Unset):
        kind (ListPanelProductsKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListPanelProductsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            currency=currency,
            host_type=host_type,
            kind=kind,
        )
    ).parsed
