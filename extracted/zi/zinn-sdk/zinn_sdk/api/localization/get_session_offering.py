from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.session_offering import SessionOffering
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/session/offering",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SessionOffering | None:
    if response.status_code == 200:
        response_200 = SessionOffering.from_dict(response.json())

        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SessionOffering]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SessionOffering]:
    """The currencies and languages this viewer may be shown.

     What a storefront, checkout or panel shell may offer the person looking at it, already resolved
    through their provider's policy. The viewer is identified two ways, in this order: **who they are**,
    when they are signed in; otherwise **where they are standing**, from the reseller panel hostname in
    the browser's `Origin`. So an anonymous visitor on a reseller's branded panel gets that reseller's
    offering, and everybody else — an anonymous visitor to Zinn®, an unrecognised origin, a hostname we
    no longer serve — gets the platform answer: every currency we can charge and every language we ship.
    Signing in always wins over the origin, because pricing follows the organisation the rest of the API
    scopes your reads by. `restricted` says a reseller stands between this viewer and Zinn®; read it
    rather than inferring one from list lengths, because a reseller who has narrowed nothing returns
    exactly the same lists as no reseller at all. `currency_switcher: false` means render no control,
    not a disabled one. Never cached.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SessionOffering]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SessionOffering | None:
    """The currencies and languages this viewer may be shown.

     What a storefront, checkout or panel shell may offer the person looking at it, already resolved
    through their provider's policy. The viewer is identified two ways, in this order: **who they are**,
    when they are signed in; otherwise **where they are standing**, from the reseller panel hostname in
    the browser's `Origin`. So an anonymous visitor on a reseller's branded panel gets that reseller's
    offering, and everybody else — an anonymous visitor to Zinn®, an unrecognised origin, a hostname we
    no longer serve — gets the platform answer: every currency we can charge and every language we ship.
    Signing in always wins over the origin, because pricing follows the organisation the rest of the API
    scopes your reads by. `restricted` says a reseller stands between this viewer and Zinn®; read it
    rather than inferring one from list lengths, because a reseller who has narrowed nothing returns
    exactly the same lists as no reseller at all. `currency_switcher: false` means render no control,
    not a disabled one. Never cached.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SessionOffering
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SessionOffering]:
    """The currencies and languages this viewer may be shown.

     What a storefront, checkout or panel shell may offer the person looking at it, already resolved
    through their provider's policy. The viewer is identified two ways, in this order: **who they are**,
    when they are signed in; otherwise **where they are standing**, from the reseller panel hostname in
    the browser's `Origin`. So an anonymous visitor on a reseller's branded panel gets that reseller's
    offering, and everybody else — an anonymous visitor to Zinn®, an unrecognised origin, a hostname we
    no longer serve — gets the platform answer: every currency we can charge and every language we ship.
    Signing in always wins over the origin, because pricing follows the organisation the rest of the API
    scopes your reads by. `restricted` says a reseller stands between this viewer and Zinn®; read it
    rather than inferring one from list lengths, because a reseller who has narrowed nothing returns
    exactly the same lists as no reseller at all. `currency_switcher: false` means render no control,
    not a disabled one. Never cached.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SessionOffering]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SessionOffering | None:
    """The currencies and languages this viewer may be shown.

     What a storefront, checkout or panel shell may offer the person looking at it, already resolved
    through their provider's policy. The viewer is identified two ways, in this order: **who they are**,
    when they are signed in; otherwise **where they are standing**, from the reseller panel hostname in
    the browser's `Origin`. So an anonymous visitor on a reseller's branded panel gets that reseller's
    offering, and everybody else — an anonymous visitor to Zinn®, an unrecognised origin, a hostname we
    no longer serve — gets the platform answer: every currency we can charge and every language we ship.
    Signing in always wins over the origin, because pricing follows the organisation the rest of the API
    scopes your reads by. `restricted` says a reseller stands between this viewer and Zinn®; read it
    rather than inferring one from list lengths, because a reseller who has narrowed nothing returns
    exactly the same lists as no reseller at all. `currency_switcher: false` means render no control,
    not a disabled one. Never cached.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SessionOffering
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
