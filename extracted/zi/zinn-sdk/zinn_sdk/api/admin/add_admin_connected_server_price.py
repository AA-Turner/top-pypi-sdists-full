from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.add_admin_connected_server_price_body import AddAdminConnectedServerPriceBody
from ...models.admin_connected_server_price import AdminConnectedServerPrice
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AddAdminConnectedServerPriceBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/compute/connected-server-prices",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminConnectedServerPrice | Error | None:
    if response.status_code == 201:
        response_201 = AdminConnectedServerPrice.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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
) -> Response[AdminConnectedServerPrice | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AddAdminConnectedServerPriceBody,
) -> Response[AdminConnectedServerPrice | Error]:
    """Add the next version of the connected-server fee in one currency.

     Requires `plans.edit`; audit-logged (`compute.connected_server.price_added`, with the previous
    figure). A price change is always a NEW version and the new row is live at once for the NEXT
    connected server; machines already connected keep their stamped version. Integer minor units, at
    least 1; a currency never priced before starts at version 1.

    Args:
        body (AddAdminConnectedServerPriceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminConnectedServerPrice | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AddAdminConnectedServerPriceBody,
) -> AdminConnectedServerPrice | Error | None:
    """Add the next version of the connected-server fee in one currency.

     Requires `plans.edit`; audit-logged (`compute.connected_server.price_added`, with the previous
    figure). A price change is always a NEW version and the new row is live at once for the NEXT
    connected server; machines already connected keep their stamped version. Integer minor units, at
    least 1; a currency never priced before starts at version 1.

    Args:
        body (AddAdminConnectedServerPriceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminConnectedServerPrice | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AddAdminConnectedServerPriceBody,
) -> Response[AdminConnectedServerPrice | Error]:
    """Add the next version of the connected-server fee in one currency.

     Requires `plans.edit`; audit-logged (`compute.connected_server.price_added`, with the previous
    figure). A price change is always a NEW version and the new row is live at once for the NEXT
    connected server; machines already connected keep their stamped version. Integer minor units, at
    least 1; a currency never priced before starts at version 1.

    Args:
        body (AddAdminConnectedServerPriceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminConnectedServerPrice | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AddAdminConnectedServerPriceBody,
) -> AdminConnectedServerPrice | Error | None:
    """Add the next version of the connected-server fee in one currency.

     Requires `plans.edit`; audit-logged (`compute.connected_server.price_added`, with the previous
    figure). A price change is always a NEW version and the new row is live at once for the NEXT
    connected server; machines already connected keep their stamped version. Integer minor units, at
    least 1; a currency never priced before starts at version 1.

    Args:
        body (AddAdminConnectedServerPriceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminConnectedServerPrice | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
