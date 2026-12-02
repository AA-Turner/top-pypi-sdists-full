from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_rivals_response_200 import ListRivalsResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/rivals",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListRivalsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListRivalsResponse200.from_dict(response.json())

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
) -> Response[Error | ListRivalsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListRivalsResponse200]:
    """The rival plugins the release watch follows, for each of our plugins (staff).

     Every watched rival, active and paused, with what its last check found: `ok`, `not_found`, `closed`
    (on WordPress.org), `failing` (with the reason) or `never` (added since the last daily pass). A
    rival whose source cannot be read is listed as failing, never left out. `products` names our
    products a rival can be attached to. Requires staff + `ops.deploys.read`. `docs/989`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListRivalsResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListRivalsResponse200 | None:
    """The rival plugins the release watch follows, for each of our plugins (staff).

     Every watched rival, active and paused, with what its last check found: `ok`, `not_found`, `closed`
    (on WordPress.org), `failing` (with the reason) or `never` (added since the last daily pass). A
    rival whose source cannot be read is listed as failing, never left out. `products` names our
    products a rival can be attached to. Requires staff + `ops.deploys.read`. `docs/989`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListRivalsResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListRivalsResponse200]:
    """The rival plugins the release watch follows, for each of our plugins (staff).

     Every watched rival, active and paused, with what its last check found: `ok`, `not_found`, `closed`
    (on WordPress.org), `failing` (with the reason) or `never` (added since the last daily pass). A
    rival whose source cannot be read is listed as failing, never left out. `products` names our
    products a rival can be attached to. Requires staff + `ops.deploys.read`. `docs/989`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListRivalsResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListRivalsResponse200 | None:
    """The rival plugins the release watch follows, for each of our plugins (staff).

     Every watched rival, active and paused, with what its last check found: `ok`, `not_found`, `closed`
    (on WordPress.org), `failing` (with the reason) or `never` (added since the last daily pass). A
    rival whose source cannot be read is listed as failing, never left out. `products` names our
    products a rival can be attached to. Requires staff + `ops.deploys.read`. `docs/989`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListRivalsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
