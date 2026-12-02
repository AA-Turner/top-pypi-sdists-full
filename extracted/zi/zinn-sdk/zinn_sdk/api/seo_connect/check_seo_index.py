from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_index_check import SeoIndexCheck
from ...models.seo_index_check_input import SeoIndexCheckInput
from ...types import Response


def _get_kwargs(
    *,
    body: SeoIndexCheckInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/index-checks",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoIndexCheck | None:
    if response.status_code == 202:
        response_202 = SeoIndexCheck.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoIndexCheck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoIndexCheckInput,
) -> Response[Error | SeoIndexCheck]:
    """Check whether pages of the site are in Google's index. Spends credits.

     Up to 1,000 addresses on the connected site per call (more is more calls), duplicates checked once.
    Needs the `seo.spend` scope. The price of every page is debited up front (`index_check` in
    `getSeoAccount`) and the check runs in the background: read the outcome with `getSeoIndexCheck`. A
    page Google's index could not be asked about is `indexed: null` — unknown, never "not indexed" — and
    is refunded, so the site pays only for answers.

    Refused before anything is spent: an address on another host (`422`), no or too many addresses
    (`422`), not enough credit, the site's monthly limit or an account not in good standing (`403`).

    Args:
        body (SeoIndexCheckInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoIndexCheck]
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
    client: AuthenticatedClient,
    body: SeoIndexCheckInput,
) -> Error | SeoIndexCheck | None:
    """Check whether pages of the site are in Google's index. Spends credits.

     Up to 1,000 addresses on the connected site per call (more is more calls), duplicates checked once.
    Needs the `seo.spend` scope. The price of every page is debited up front (`index_check` in
    `getSeoAccount`) and the check runs in the background: read the outcome with `getSeoIndexCheck`. A
    page Google's index could not be asked about is `indexed: null` — unknown, never "not indexed" — and
    is refunded, so the site pays only for answers.

    Refused before anything is spent: an address on another host (`422`), no or too many addresses
    (`422`), not enough credit, the site's monthly limit or an account not in good standing (`403`).

    Args:
        body (SeoIndexCheckInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoIndexCheck
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoIndexCheckInput,
) -> Response[Error | SeoIndexCheck]:
    """Check whether pages of the site are in Google's index. Spends credits.

     Up to 1,000 addresses on the connected site per call (more is more calls), duplicates checked once.
    Needs the `seo.spend` scope. The price of every page is debited up front (`index_check` in
    `getSeoAccount`) and the check runs in the background: read the outcome with `getSeoIndexCheck`. A
    page Google's index could not be asked about is `indexed: null` — unknown, never "not indexed" — and
    is refunded, so the site pays only for answers.

    Refused before anything is spent: an address on another host (`422`), no or too many addresses
    (`422`), not enough credit, the site's monthly limit or an account not in good standing (`403`).

    Args:
        body (SeoIndexCheckInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoIndexCheck]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: SeoIndexCheckInput,
) -> Error | SeoIndexCheck | None:
    """Check whether pages of the site are in Google's index. Spends credits.

     Up to 1,000 addresses on the connected site per call (more is more calls), duplicates checked once.
    Needs the `seo.spend` scope. The price of every page is debited up front (`index_check` in
    `getSeoAccount`) and the check runs in the background: read the outcome with `getSeoIndexCheck`. A
    page Google's index could not be asked about is `indexed: null` — unknown, never "not indexed" — and
    is refunded, so the site pays only for answers.

    Refused before anything is spent: an address on another host (`422`), no or too many addresses
    (`422`), not enough credit, the site's monthly limit or an account not in good standing (`403`).

    Args:
        body (SeoIndexCheckInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoIndexCheck
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
