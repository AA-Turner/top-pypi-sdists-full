from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_rival_response_201 import CreateRivalResponse201
from ...models.error import Error
from ...models.rival_write import RivalWrite
from ...types import Response


def _get_kwargs(
    *,
    body: RivalWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/rivals",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreateRivalResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = CreateRivalResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CreateRivalResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RivalWrite,
) -> Response[CreateRivalResponse201 | Error]:
    """Add a rival to the release watch (staff).

     A WordPress.org rival needs its plugin slug; a premium rival needs the https address of its
    changelog page (HTML, plain text or RSS). Requires staff + `wpplugins.publish`. Audit-logged as
    `rival.created`.

    Args:
        body (RivalWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateRivalResponse201 | Error]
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
    body: RivalWrite,
) -> CreateRivalResponse201 | Error | None:
    """Add a rival to the release watch (staff).

     A WordPress.org rival needs its plugin slug; a premium rival needs the https address of its
    changelog page (HTML, plain text or RSS). Requires staff + `wpplugins.publish`. Audit-logged as
    `rival.created`.

    Args:
        body (RivalWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateRivalResponse201 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RivalWrite,
) -> Response[CreateRivalResponse201 | Error]:
    """Add a rival to the release watch (staff).

     A WordPress.org rival needs its plugin slug; a premium rival needs the https address of its
    changelog page (HTML, plain text or RSS). Requires staff + `wpplugins.publish`. Audit-logged as
    `rival.created`.

    Args:
        body (RivalWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateRivalResponse201 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: RivalWrite,
) -> CreateRivalResponse201 | Error | None:
    """Add a rival to the release watch (staff).

     A WordPress.org rival needs its plugin slug; a premium rival needs the https address of its
    changelog page (HTML, plain text or RSS). Requires staff + `wpplugins.publish`. Audit-logged as
    `rival.created`.

    Args:
        body (RivalWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateRivalResponse201 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
