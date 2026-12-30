from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.testing_offer import TestingOffer
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    site_id: UUID | Unset = UNSET,
    app_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_site_id: str | Unset = UNSET
    if not isinstance(site_id, Unset):
        json_site_id = str(site_id)
    params["site_id"] = json_site_id

    json_app_id: str | Unset = UNSET
    if not isinstance(app_id, Unset):
        json_app_id = str(app_id)
    params["app_id"] = json_app_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/testing/offer",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TestingOffer | None:
    if response.status_code == 200:
        response_200 = TestingOffer.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TestingOffer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    site_id: UUID | Unset = UNSET,
    app_id: UUID | Unset = UNSET,
) -> Response[Error | TestingOffer]:
    """Whether this site or app can be tested by people.

     Name a site or an app, or neither to learn whether the account sees the offer at all. While
    `visible` is false nothing may be shown and no reason is given. The price is read from Zinn Hub® and
    is null when it cannot be read; show no price then. Needs `sites.view`.

    Args:
        site_id (UUID | Unset):
        app_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TestingOffer]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        app_id=app_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    site_id: UUID | Unset = UNSET,
    app_id: UUID | Unset = UNSET,
) -> Error | TestingOffer | None:
    """Whether this site or app can be tested by people.

     Name a site or an app, or neither to learn whether the account sees the offer at all. While
    `visible` is false nothing may be shown and no reason is given. The price is read from Zinn Hub® and
    is null when it cannot be read; show no price then. Needs `sites.view`.

    Args:
        site_id (UUID | Unset):
        app_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TestingOffer
    """

    return sync_detailed(
        client=client,
        site_id=site_id,
        app_id=app_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    site_id: UUID | Unset = UNSET,
    app_id: UUID | Unset = UNSET,
) -> Response[Error | TestingOffer]:
    """Whether this site or app can be tested by people.

     Name a site or an app, or neither to learn whether the account sees the offer at all. While
    `visible` is false nothing may be shown and no reason is given. The price is read from Zinn Hub® and
    is null when it cannot be read; show no price then. Needs `sites.view`.

    Args:
        site_id (UUID | Unset):
        app_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TestingOffer]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        app_id=app_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    site_id: UUID | Unset = UNSET,
    app_id: UUID | Unset = UNSET,
) -> Error | TestingOffer | None:
    """Whether this site or app can be tested by people.

     Name a site or an app, or neither to learn whether the account sees the offer at all. While
    `visible` is false nothing may be shown and no reason is given. The price is read from Zinn Hub® and
    is null when it cannot be read; show no price then. Needs `sites.view`.

    Args:
        site_id (UUID | Unset):
        app_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TestingOffer
    """

    return (
        await asyncio_detailed(
            client=client,
            site_id=site_id,
            app_id=app_id,
        )
    ).parsed
