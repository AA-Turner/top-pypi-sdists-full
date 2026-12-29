from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_addons import ContainerAddons
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/addons".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerAddons | Error | None:
    if response.status_code == 200:
        response_200 = ContainerAddons.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerAddons | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContainerAddons | Error]:
    """The add-ons an app can use.

     Gated on `sites.view`. One row per product on sale now, with its lowest monthly price in the
    organisation's currency; a product that is not on sale is left out. Uptime is for paid apps only
    (`needs_paid_plan` on the free plan, whose apps sleep when nobody visits them) and has no price of
    its own: it uses one of the account's included monitors. No vendor or cluster call.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerAddons | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ContainerAddons | Error | None:
    """The add-ons an app can use.

     Gated on `sites.view`. One row per product on sale now, with its lowest monthly price in the
    organisation's currency; a product that is not on sale is left out. Uptime is for paid apps only
    (`needs_paid_plan` on the free plan, whose apps sleep when nobody visits them) and has no price of
    its own: it uses one of the account's included monitors. No vendor or cluster call.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerAddons | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContainerAddons | Error]:
    """The add-ons an app can use.

     Gated on `sites.view`. One row per product on sale now, with its lowest monthly price in the
    organisation's currency; a product that is not on sale is left out. Uptime is for paid apps only
    (`needs_paid_plan` on the free plan, whose apps sleep when nobody visits them) and has no price of
    its own: it uses one of the account's included monitors. No vendor or cluster call.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerAddons | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ContainerAddons | Error | None:
    """The add-ons an app can use.

     Gated on `sites.view`. One row per product on sale now, with its lowest monthly price in the
    organisation's currency; a product that is not on sale is left out. Uptime is for paid apps only
    (`needs_paid_plan` on the free plan, whose apps sleep when nobody visits them) and has no price of
    its own: it uses one of the account's included monitors. No vendor or cluster call.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerAddons | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
        )
    ).parsed
