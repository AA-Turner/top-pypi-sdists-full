from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.read_batch_response_200 import ReadBatchResponse200
from ...types import UNSET, Response


def _get_kwargs(
    *,
    u: list[str],
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_u = u

    params["u"] = json_u

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/read-batch",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReadBatchResponse200 | None:
    if response.status_code == 200:
        response_200 = ReadBatchResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | ReadBatchResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    u: list[str],
) -> Response[Error | ReadBatchResponse200]:
    """Several of the dashboard shell's own reads in one round-trip.

     Takes up to 12 shell GET reads (each `u` is a path plus query, e.g. `/v1/orgs?limit=50`) and answers
    all of them at once. Each entry is exactly the call the client would have made, as the same caller:
    the real view runs with this request's credentials, organization, language and currency, so its own
    authentication, permissions, throttles and tenant scope apply and nothing is cached or shared. Only
    a fixed list of shell read paths is accepted; any other path refuses the whole batch with 422, and
    the client then sends each call on its own. An entry's own 401/403/404/5xx comes back as that
    entry's status (P1-055).

    Args:
        u (list[str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReadBatchResponse200]
    """

    kwargs = _get_kwargs(
        u=u,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    u: list[str],
) -> Error | ReadBatchResponse200 | None:
    """Several of the dashboard shell's own reads in one round-trip.

     Takes up to 12 shell GET reads (each `u` is a path plus query, e.g. `/v1/orgs?limit=50`) and answers
    all of them at once. Each entry is exactly the call the client would have made, as the same caller:
    the real view runs with this request's credentials, organization, language and currency, so its own
    authentication, permissions, throttles and tenant scope apply and nothing is cached or shared. Only
    a fixed list of shell read paths is accepted; any other path refuses the whole batch with 422, and
    the client then sends each call on its own. An entry's own 401/403/404/5xx comes back as that
    entry's status (P1-055).

    Args:
        u (list[str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReadBatchResponse200
    """

    return sync_detailed(
        client=client,
        u=u,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    u: list[str],
) -> Response[Error | ReadBatchResponse200]:
    """Several of the dashboard shell's own reads in one round-trip.

     Takes up to 12 shell GET reads (each `u` is a path plus query, e.g. `/v1/orgs?limit=50`) and answers
    all of them at once. Each entry is exactly the call the client would have made, as the same caller:
    the real view runs with this request's credentials, organization, language and currency, so its own
    authentication, permissions, throttles and tenant scope apply and nothing is cached or shared. Only
    a fixed list of shell read paths is accepted; any other path refuses the whole batch with 422, and
    the client then sends each call on its own. An entry's own 401/403/404/5xx comes back as that
    entry's status (P1-055).

    Args:
        u (list[str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReadBatchResponse200]
    """

    kwargs = _get_kwargs(
        u=u,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    u: list[str],
) -> Error | ReadBatchResponse200 | None:
    """Several of the dashboard shell's own reads in one round-trip.

     Takes up to 12 shell GET reads (each `u` is a path plus query, e.g. `/v1/orgs?limit=50`) and answers
    all of them at once. Each entry is exactly the call the client would have made, as the same caller:
    the real view runs with this request's credentials, organization, language and currency, so its own
    authentication, permissions, throttles and tenant scope apply and nothing is cached or shared. Only
    a fixed list of shell read paths is accepted; any other path refuses the whole batch with 422, and
    the client then sends each call on its own. An entry's own 401/403/404/5xx comes back as that
    entry's status (P1-055).

    Args:
        u (list[str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReadBatchResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            u=u,
        )
    ).parsed
