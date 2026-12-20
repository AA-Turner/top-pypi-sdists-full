from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    code: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["code"] = code

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/appsumo/redirect",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if response.status_code == 400:
        response_400 = response.text
        return response_400

    if response.status_code == 409:
        response_409 = response.text
        return response_409

    if response.status_code == 503:
        response_503 = response.text
        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    code: str | Unset = UNSET,
) -> Response[str]:
    """The AppSumo buyer's landing page, showing their plugin-pack licence key.

     AppSumo sends a buyer here with a one-time OAuth `code`. We exchange it for their AppSumo licence
    key, read its tier, make sure a Freemius lifetime licence is issued for it and render an HTML page
    with the product key and activation steps. Unauthenticated by design: the one-time code is the proof
    of purchase. `409` when the AppSumo licence is not active, `503` when AppSumo or the licence store
    cannot be reached. With no `code` it answers `200` with a page telling the buyer to reopen it from
    their AppSumo account: AppSumo's URL check GETs the bare URL and requires a 200. A spent code (a
    reload, the back button) is AppSumo's 400: a browser that already redeemed carries a signed,
    HttpOnly cookie naming its licence row and sees its licence page again (200); any other browser gets
    `400` with a page saying to reopen the link from AppSumo. The page links the free base plugins
    (Zinn® Cache, Zinn® Backups) that Cache Pro and Backups Pro require.

    Args:
        code (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[str]
    """

    kwargs = _get_kwargs(
        code=code,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    code: str | Unset = UNSET,
) -> str | None:
    """The AppSumo buyer's landing page, showing their plugin-pack licence key.

     AppSumo sends a buyer here with a one-time OAuth `code`. We exchange it for their AppSumo licence
    key, read its tier, make sure a Freemius lifetime licence is issued for it and render an HTML page
    with the product key and activation steps. Unauthenticated by design: the one-time code is the proof
    of purchase. `409` when the AppSumo licence is not active, `503` when AppSumo or the licence store
    cannot be reached. With no `code` it answers `200` with a page telling the buyer to reopen it from
    their AppSumo account: AppSumo's URL check GETs the bare URL and requires a 200. A spent code (a
    reload, the back button) is AppSumo's 400: a browser that already redeemed carries a signed,
    HttpOnly cookie naming its licence row and sees its licence page again (200); any other browser gets
    `400` with a page saying to reopen the link from AppSumo. The page links the free base plugins
    (Zinn® Cache, Zinn® Backups) that Cache Pro and Backups Pro require.

    Args:
        code (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        str
    """

    return sync_detailed(
        client=client,
        code=code,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    code: str | Unset = UNSET,
) -> Response[str]:
    """The AppSumo buyer's landing page, showing their plugin-pack licence key.

     AppSumo sends a buyer here with a one-time OAuth `code`. We exchange it for their AppSumo licence
    key, read its tier, make sure a Freemius lifetime licence is issued for it and render an HTML page
    with the product key and activation steps. Unauthenticated by design: the one-time code is the proof
    of purchase. `409` when the AppSumo licence is not active, `503` when AppSumo or the licence store
    cannot be reached. With no `code` it answers `200` with a page telling the buyer to reopen it from
    their AppSumo account: AppSumo's URL check GETs the bare URL and requires a 200. A spent code (a
    reload, the back button) is AppSumo's 400: a browser that already redeemed carries a signed,
    HttpOnly cookie naming its licence row and sees its licence page again (200); any other browser gets
    `400` with a page saying to reopen the link from AppSumo. The page links the free base plugins
    (Zinn® Cache, Zinn® Backups) that Cache Pro and Backups Pro require.

    Args:
        code (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[str]
    """

    kwargs = _get_kwargs(
        code=code,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    code: str | Unset = UNSET,
) -> str | None:
    """The AppSumo buyer's landing page, showing their plugin-pack licence key.

     AppSumo sends a buyer here with a one-time OAuth `code`. We exchange it for their AppSumo licence
    key, read its tier, make sure a Freemius lifetime licence is issued for it and render an HTML page
    with the product key and activation steps. Unauthenticated by design: the one-time code is the proof
    of purchase. `409` when the AppSumo licence is not active, `503` when AppSumo or the licence store
    cannot be reached. With no `code` it answers `200` with a page telling the buyer to reopen it from
    their AppSumo account: AppSumo's URL check GETs the bare URL and requires a 200. A spent code (a
    reload, the back button) is AppSumo's 400: a browser that already redeemed carries a signed,
    HttpOnly cookie naming its licence row and sees its licence page again (200); any other browser gets
    `400` with a page saying to reopen the link from AppSumo. The page links the free base plugins
    (Zinn® Cache, Zinn® Backups) that Cache Pro and Backups Pro require.

    Args:
        code (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        str
    """

    return (
        await asyncio_detailed(
            client=client,
            code=code,
        )
    ).parsed
