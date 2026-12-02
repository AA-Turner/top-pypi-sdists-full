from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_originality_quote import SeoOriginalityQuote
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    units: int | Unset = 10,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["units"] = units

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-connection/originality/quote",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoOriginalityQuote | None:
    if response.status_code == 200:
        response_200 = SeoOriginalityQuote.from_dict(response.json())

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
) -> Response[Error | SeoOriginalityQuote]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    units: int | Unset = 10,
) -> Response[Error | SeoOriginalityQuote]:
    """What an originality check of this many sentences would cost. Free.

     The price of one sentence (the unit `originality_phrase`, read from its price row) times the
    sentences asked for, before anything is spent (stage X1C, zs-722).

    Args:
        units (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoOriginalityQuote]
    """

    kwargs = _get_kwargs(
        units=units,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    units: int | Unset = 10,
) -> Error | SeoOriginalityQuote | None:
    """What an originality check of this many sentences would cost. Free.

     The price of one sentence (the unit `originality_phrase`, read from its price row) times the
    sentences asked for, before anything is spent (stage X1C, zs-722).

    Args:
        units (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoOriginalityQuote
    """

    return sync_detailed(
        client=client,
        units=units,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    units: int | Unset = 10,
) -> Response[Error | SeoOriginalityQuote]:
    """What an originality check of this many sentences would cost. Free.

     The price of one sentence (the unit `originality_phrase`, read from its price row) times the
    sentences asked for, before anything is spent (stage X1C, zs-722).

    Args:
        units (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoOriginalityQuote]
    """

    kwargs = _get_kwargs(
        units=units,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    units: int | Unset = 10,
) -> Error | SeoOriginalityQuote | None:
    """What an originality check of this many sentences would cost. Free.

     The price of one sentence (the unit `originality_phrase`, read from its price row) times the
    sentences asked for, before anything is spent (stage X1C, zs-722).

    Args:
        units (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoOriginalityQuote
    """

    return (
        await asyncio_detailed(
            client=client,
            units=units,
        )
    ).parsed
