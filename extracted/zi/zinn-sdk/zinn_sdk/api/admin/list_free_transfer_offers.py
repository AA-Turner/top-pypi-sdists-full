from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.free_transfer_offer_list import FreeTransferOfferList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/domains/free-transfer-offers",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FreeTransferOfferList | None:
    if response.status_code == 200:
        response_200 = FreeTransferOfferList.from_dict(response.json())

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
) -> Response[Error | FreeTransferOfferList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | FreeTransferOfferList]:
    """The free transfer-in offer and its guards (staff).

     Every `free_transfer` promotion (the platform's automatic offer, and any reseller overlay), with the
    guards `domains.free_transfer` applies to it: the registrar-cost ceiling, the unpaid-account
    allowance, the verified-e-mail rule, the three carried-cost bounds, the partner door and the stay
    term. Requires `plans.view` through a staff org. Platform configuration, a handful of rows, so the
    list is returned whole.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FreeTransferOfferList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | FreeTransferOfferList | None:
    """The free transfer-in offer and its guards (staff).

     Every `free_transfer` promotion (the platform's automatic offer, and any reseller overlay), with the
    guards `domains.free_transfer` applies to it: the registrar-cost ceiling, the unpaid-account
    allowance, the verified-e-mail rule, the three carried-cost bounds, the partner door and the stay
    term. Requires `plans.view` through a staff org. Platform configuration, a handful of rows, so the
    list is returned whole.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FreeTransferOfferList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | FreeTransferOfferList]:
    """The free transfer-in offer and its guards (staff).

     Every `free_transfer` promotion (the platform's automatic offer, and any reseller overlay), with the
    guards `domains.free_transfer` applies to it: the registrar-cost ceiling, the unpaid-account
    allowance, the verified-e-mail rule, the three carried-cost bounds, the partner door and the stay
    term. Requires `plans.view` through a staff org. Platform configuration, a handful of rows, so the
    list is returned whole.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FreeTransferOfferList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | FreeTransferOfferList | None:
    """The free transfer-in offer and its guards (staff).

     Every `free_transfer` promotion (the platform's automatic offer, and any reseller overlay), with the
    guards `domains.free_transfer` applies to it: the registrar-cost ceiling, the unpaid-account
    allowance, the verified-e-mail rule, the three carried-cost bounds, the partner door and the stay
    term. Requires `plans.view` through a staff org. Platform configuration, a handful of rows, so the
    list is returned whole.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FreeTransferOfferList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
