from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    email: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/admin/access/allowlist/{email}".format(
            email=quote(str(email), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    email: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Stop admitting an e-mail address (staff).

     Removes one address from the `Zinn® Staff` Access group. Returns `422` if the address is not on the
    list, or if it is **protected** — `office@zinndigital.com` and the `zinndigital.com` domain rule
    cannot be removed here. Removing the domain rule would evict every member of staff in one write, and
    removing the owner's address would lock the platform's owner out of the console needed to undo it.

    Args:
        email (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        email=email,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    email: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Stop admitting an e-mail address (staff).

     Removes one address from the `Zinn® Staff` Access group. Returns `422` if the address is not on the
    list, or if it is **protected** — `office@zinndigital.com` and the `zinndigital.com` domain rule
    cannot be removed here. Removing the domain rule would evict every member of staff in one write, and
    removing the owner's address would lock the platform's owner out of the console needed to undo it.

    Args:
        email (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        email=email,
        client=client,
    ).parsed


async def asyncio_detailed(
    email: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Stop admitting an e-mail address (staff).

     Removes one address from the `Zinn® Staff` Access group. Returns `422` if the address is not on the
    list, or if it is **protected** — `office@zinndigital.com` and the `zinndigital.com` domain rule
    cannot be removed here. Removing the domain rule would evict every member of staff in one write, and
    removing the owner's address would lock the platform's owner out of the console needed to undo it.

    Args:
        email (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        email=email,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    email: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Stop admitting an e-mail address (staff).

     Removes one address from the `Zinn® Staff` Access group. Returns `422` if the address is not on the
    list, or if it is **protected** — `office@zinndigital.com` and the `zinndigital.com` domain rule
    cannot be removed here. Removing the domain rule would evict every member of staff in one write, and
    removing the owner's address would lock the platform's owner out of the console needed to undo it.

    Args:
        email (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            email=email,
            client=client,
        )
    ).parsed
