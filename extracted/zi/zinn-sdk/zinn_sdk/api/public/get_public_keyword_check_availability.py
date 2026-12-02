from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_keyword_check_availability import PublicKeywordCheckAvailability
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/keyword-checks",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublicKeywordCheckAvailability | None:
    if response.status_code == 200:
        response_200 = PublicKeywordCheckAvailability.from_dict(response.json())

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
) -> Response[Error | PublicKeywordCheckAvailability]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PublicKeywordCheckAvailability]:
    """Whether the free keyword difficulty checker is switched on.

     **Anonymous.** The checker follows the SEO services sale switch, which is **off by default**. This
    read answers in both states, so the page can decide whether to show the form: while `enabled` is
    `false` the check below answers `404`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicKeywordCheckAvailability]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PublicKeywordCheckAvailability | None:
    """Whether the free keyword difficulty checker is switched on.

     **Anonymous.** The checker follows the SEO services sale switch, which is **off by default**. This
    read answers in both states, so the page can decide whether to show the form: while `enabled` is
    `false` the check below answers `404`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicKeywordCheckAvailability
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PublicKeywordCheckAvailability]:
    """Whether the free keyword difficulty checker is switched on.

     **Anonymous.** The checker follows the SEO services sale switch, which is **off by default**. This
    read answers in both states, so the page can decide whether to show the form: while `enabled` is
    `false` the check below answers `404`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicKeywordCheckAvailability]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PublicKeywordCheckAvailability | None:
    """Whether the free keyword difficulty checker is switched on.

     **Anonymous.** The checker follows the SEO services sale switch, which is **off by default**. This
    read answers in both states, so the page can decide whether to show the form: while `enabled` is
    `false` the check below answers `404`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicKeywordCheckAvailability
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
