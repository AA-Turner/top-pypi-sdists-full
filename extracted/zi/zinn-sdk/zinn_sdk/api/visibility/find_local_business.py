from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.find_local_business_response_200 import FindLocalBusinessResponse200
from ...models.local_find_request import LocalFindRequest
from ...types import Response


def _get_kwargs(
    target_id: UUID,
    *,
    body: LocalFindRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/visibility/targets/{target_id}/local/find".format(
            target_id=quote(str(target_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FindLocalBusinessResponse200 | None:
    if response.status_code == 200:
        response_200 = FindLocalBusinessResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
) -> Response[Error | FindLocalBusinessResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: LocalFindRequest,
) -> Response[Error | FindLocalBusinessResponse200]:
    """Search the map for the business, so the customer can pick theirs.

     One live map search from the chosen town. It is metered as ONE check of the month's allowance (as V1
    meters it) and refused with `422` when none is left. A search that finds no listing answers `200`
    with an empty list and uses NO check. Pick a result and save it with `PUT
    /v1/visibility/targets/{targetId}/local`.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LocalFindRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FindLocalBusinessResponse200]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: LocalFindRequest,
) -> Error | FindLocalBusinessResponse200 | None:
    """Search the map for the business, so the customer can pick theirs.

     One live map search from the chosen town. It is metered as ONE check of the month's allowance (as V1
    meters it) and refused with `422` when none is left. A search that finds no listing answers `200`
    with an empty list and uses NO check. Pick a result and save it with `PUT
    /v1/visibility/targets/{targetId}/local`.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LocalFindRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FindLocalBusinessResponse200
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: LocalFindRequest,
) -> Response[Error | FindLocalBusinessResponse200]:
    """Search the map for the business, so the customer can pick theirs.

     One live map search from the chosen town. It is metered as ONE check of the month's allowance (as V1
    meters it) and refused with `422` when none is left. A search that finds no listing answers `200`
    with an empty list and uses NO check. Pick a result and save it with `PUT
    /v1/visibility/targets/{targetId}/local`.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LocalFindRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FindLocalBusinessResponse200]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: LocalFindRequest,
) -> Error | FindLocalBusinessResponse200 | None:
    """Search the map for the business, so the customer can pick theirs.

     One live map search from the chosen town. It is metered as ONE check of the month's allowance (as V1
    meters it) and refused with `422` when none is left. A search that finds no listing answers `200`
    with an empty list and uses NO check. Pick a result and save it with `PUT
    /v1/visibility/targets/{targetId}/local`.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LocalFindRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FindLocalBusinessResponse200
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
            body=body,
        )
    ).parsed
