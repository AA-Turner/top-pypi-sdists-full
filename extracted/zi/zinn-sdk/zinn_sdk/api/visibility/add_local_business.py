from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.local_business_request import LocalBusinessRequest
from ...models.local_rankings import LocalRankings
from ...types import Response


def _get_kwargs(
    *,
    body: LocalBusinessRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/visibility/local/businesses",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | LocalRankings | None:
    if response.status_code == 201:
        response_201 = LocalRankings.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | LocalRankings]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LocalBusinessRequest,
) -> Response[Error | LocalRankings]:
    """Follow a business on the map, by its website's domain.

     Creates the watched target for the business's website (or adds local rankings to a target already
    watching that domain). Refused with `422` once the plan's business allowance is used. A business is
    its OWN allowance: it never spends one of the competitor domains the visibility plan gives. Pick the
    business on the map next, with `POST /v1/visibility/targets/{targetId}/local/find`.

    Args:
        body (LocalBusinessRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LocalRankings]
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
    client: AuthenticatedClient | Client,
    body: LocalBusinessRequest,
) -> Error | LocalRankings | None:
    """Follow a business on the map, by its website's domain.

     Creates the watched target for the business's website (or adds local rankings to a target already
    watching that domain). Refused with `422` once the plan's business allowance is used. A business is
    its OWN allowance: it never spends one of the competitor domains the visibility plan gives. Pick the
    business on the map next, with `POST /v1/visibility/targets/{targetId}/local/find`.

    Args:
        body (LocalBusinessRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LocalRankings
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LocalBusinessRequest,
) -> Response[Error | LocalRankings]:
    """Follow a business on the map, by its website's domain.

     Creates the watched target for the business's website (or adds local rankings to a target already
    watching that domain). Refused with `422` once the plan's business allowance is used. A business is
    its OWN allowance: it never spends one of the competitor domains the visibility plan gives. Pick the
    business on the map next, with `POST /v1/visibility/targets/{targetId}/local/find`.

    Args:
        body (LocalBusinessRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LocalRankings]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: LocalBusinessRequest,
) -> Error | LocalRankings | None:
    """Follow a business on the map, by its website's domain.

     Creates the watched target for the business's website (or adds local rankings to a target already
    watching that domain). Refused with `422` once the plan's business allowance is used. A business is
    its OWN allowance: it never spends one of the competitor domains the visibility plan gives. Pick the
    business on the map next, with `POST /v1/visibility/targets/{targetId}/local/find`.

    Args:
        body (LocalBusinessRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LocalRankings
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
