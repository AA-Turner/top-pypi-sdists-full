from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.local_rankings_overview import LocalRankingsOverview
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/local",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LocalRankingsOverview | None:
    if response.status_code == 200:
        response_200 = LocalRankingsOverview.from_dict(response.json())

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
) -> Response[Error | LocalRankingsOverview]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | LocalRankingsOverview]:
    """Local rankings — the allowances and every business followed.

     What the Local Rankings plan allows (businesses, towns per business, keyword rows and checks a
    month, and the fastest schedule a keyword may run at) with what is used, and a summary row per
    business. A `cap` of `null` means unlimited. Readable by any member.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LocalRankingsOverview]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> Error | LocalRankingsOverview | None:
    """Local rankings — the allowances and every business followed.

     What the Local Rankings plan allows (businesses, towns per business, keyword rows and checks a
    month, and the fastest schedule a keyword may run at) with what is used, and a summary row per
    business. A `cap` of `null` means unlimited. Readable by any member.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LocalRankingsOverview
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | LocalRankingsOverview]:
    """Local rankings — the allowances and every business followed.

     What the Local Rankings plan allows (businesses, towns per business, keyword rows and checks a
    month, and the fastest schedule a keyword may run at) with what is used, and a summary row per
    business. A `cap` of `null` means unlimited. Readable by any member.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LocalRankingsOverview]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> Error | LocalRankingsOverview | None:
    """Local rankings — the allowances and every business followed.

     What the Local Rankings plan allows (businesses, towns per business, keyword rows and checks a
    month, and the fastest schedule a keyword may run at) with what is used, and a summary row per
    business. A `cap` of `null` means unlimited. Readable by any member.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LocalRankingsOverview
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
