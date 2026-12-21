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
        "url": "/v1/appsumo/boards/redirect",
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
    """The Zinn® Boards AppSumo buyer's landing page, with a link to claim the plan.

     AppSumo sends a buyer here with a one-time OAuth `code`. We exchange it for their AppSumo licence
    key and tier and render an HTML page, in the browser's language, naming the tier with a button to
    the dashboard claim route carrying a signed claim token (valid 30 days). Unauthenticated by design:
    the one-time code is the proof of purchase. With no `code` it answers `200` with a page telling the
    buyer to reopen it from AppSumo (AppSumo's URL check needs a 200); a spent code is `400`; a key
    AppSumo reports inactive is `409`; AppSumo unreachable is `503`.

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
    """The Zinn® Boards AppSumo buyer's landing page, with a link to claim the plan.

     AppSumo sends a buyer here with a one-time OAuth `code`. We exchange it for their AppSumo licence
    key and tier and render an HTML page, in the browser's language, naming the tier with a button to
    the dashboard claim route carrying a signed claim token (valid 30 days). Unauthenticated by design:
    the one-time code is the proof of purchase. With no `code` it answers `200` with a page telling the
    buyer to reopen it from AppSumo (AppSumo's URL check needs a 200); a spent code is `400`; a key
    AppSumo reports inactive is `409`; AppSumo unreachable is `503`.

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
    """The Zinn® Boards AppSumo buyer's landing page, with a link to claim the plan.

     AppSumo sends a buyer here with a one-time OAuth `code`. We exchange it for their AppSumo licence
    key and tier and render an HTML page, in the browser's language, naming the tier with a button to
    the dashboard claim route carrying a signed claim token (valid 30 days). Unauthenticated by design:
    the one-time code is the proof of purchase. With no `code` it answers `200` with a page telling the
    buyer to reopen it from AppSumo (AppSumo's URL check needs a 200); a spent code is `400`; a key
    AppSumo reports inactive is `409`; AppSumo unreachable is `503`.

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
    """The Zinn® Boards AppSumo buyer's landing page, with a link to claim the plan.

     AppSumo sends a buyer here with a one-time OAuth `code`. We exchange it for their AppSumo licence
    key and tier and render an HTML page, in the browser's language, naming the tier with a button to
    the dashboard claim route carrying a signed claim token (valid 30 days). Unauthenticated by design:
    the one-time code is the proof of purchase. With no `code` it answers `200` with a page telling the
    buyer to reopen it from AppSumo (AppSumo's URL check needs a 200); a spent code is `400`; a key
    AppSumo reports inactive is `409`; AppSumo unreachable is `503`.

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
