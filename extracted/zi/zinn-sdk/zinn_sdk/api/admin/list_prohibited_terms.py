from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.prohibited_term_list import ProhibitedTermList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/prohibited-terms",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ProhibitedTermList | None:
    if response.status_code == 200:
        response_200 = ProhibitedTermList.from_dict(response.json())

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
) -> Response[Error | ProhibitedTermList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ProhibitedTermList]:
    """The prohibited-content policy and its allowlist (staff).

     docs/10 §0a. Terms and allowances are served together because they are one policy — a console that
    fetched them separately could show a term as blocking when an allowance has already excused it.

    ⛔ **Registration is unrestricted; listing is restricted.** A customer may register and host any
    domain they like. This list is consulted on the marketplace listing path and nowhere else.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProhibitedTermList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ProhibitedTermList | None:
    """The prohibited-content policy and its allowlist (staff).

     docs/10 §0a. Terms and allowances are served together because they are one policy — a console that
    fetched them separately could show a term as blocking when an allowance has already excused it.

    ⛔ **Registration is unrestricted; listing is restricted.** A customer may register and host any
    domain they like. This list is consulted on the marketplace listing path and nowhere else.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProhibitedTermList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ProhibitedTermList]:
    """The prohibited-content policy and its allowlist (staff).

     docs/10 §0a. Terms and allowances are served together because they are one policy — a console that
    fetched them separately could show a term as blocking when an allowance has already excused it.

    ⛔ **Registration is unrestricted; listing is restricted.** A customer may register and host any
    domain they like. This list is consulted on the marketplace listing path and nowhere else.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProhibitedTermList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ProhibitedTermList | None:
    """The prohibited-content policy and its allowlist (staff).

     docs/10 §0a. Terms and allowances are served together because they are one policy — a console that
    fetched them separately could show a term as blocking when an allowance has already excused it.

    ⛔ **Registration is unrestricted; listing is restricted.** A customer may register and host any
    domain they like. This list is consulted on the marketplace listing path and nowhere else.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProhibitedTermList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
