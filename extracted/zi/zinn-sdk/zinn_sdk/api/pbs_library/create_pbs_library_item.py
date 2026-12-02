from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.pbs_library_item_created import PbsLibraryItemCreated
from ...models.pbs_library_item_input import PbsLibraryItemInput
from ...types import Response


def _get_kwargs(
    *,
    body: PbsLibraryItemInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/pbs-library/items",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PbsLibraryItemCreated | None:
    if response.status_code == 201:
        response_201 = PbsLibraryItemCreated.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 413:
        response_413 = Error.from_dict(response.json())

        return response_413

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PbsLibraryItemCreated]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: PbsLibraryItemInput,
) -> Response[Error | PbsLibraryItemCreated]:
    """Save a section, page or style.

     The content (block markup and styles, at most 2 MB) goes to object storage; images are uploaded
    first with `createPbsLibraryImage` and referenced by SHA-256. Refused with `409` `quota_exceeded` /
    `item_limit_reached` when the plan's ceiling would be passed (nothing is stored), `413`
    `item_too_large`, `403` `licence_inactive` (lapsed licence) or `read_only` (a read-only team
    member). Budget 600 writes/hour per session.

    Args:
        body (PbsLibraryItemInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PbsLibraryItemCreated]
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
    body: PbsLibraryItemInput,
) -> Error | PbsLibraryItemCreated | None:
    """Save a section, page or style.

     The content (block markup and styles, at most 2 MB) goes to object storage; images are uploaded
    first with `createPbsLibraryImage` and referenced by SHA-256. Refused with `409` `quota_exceeded` /
    `item_limit_reached` when the plan's ceiling would be passed (nothing is stored), `413`
    `item_too_large`, `403` `licence_inactive` (lapsed licence) or `read_only` (a read-only team
    member). Budget 600 writes/hour per session.

    Args:
        body (PbsLibraryItemInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PbsLibraryItemCreated
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: PbsLibraryItemInput,
) -> Response[Error | PbsLibraryItemCreated]:
    """Save a section, page or style.

     The content (block markup and styles, at most 2 MB) goes to object storage; images are uploaded
    first with `createPbsLibraryImage` and referenced by SHA-256. Refused with `409` `quota_exceeded` /
    `item_limit_reached` when the plan's ceiling would be passed (nothing is stored), `413`
    `item_too_large`, `403` `licence_inactive` (lapsed licence) or `read_only` (a read-only team
    member). Budget 600 writes/hour per session.

    Args:
        body (PbsLibraryItemInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PbsLibraryItemCreated]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: PbsLibraryItemInput,
) -> Error | PbsLibraryItemCreated | None:
    """Save a section, page or style.

     The content (block markup and styles, at most 2 MB) goes to object storage; images are uploaded
    first with `createPbsLibraryImage` and referenced by SHA-256. Refused with `409` `quota_exceeded` /
    `item_limit_reached` when the plan's ceiling would be passed (nothing is stored), `413`
    `item_too_large`, `403` `licence_inactive` (lapsed licence) or `read_only` (a read-only team
    member). Budget 600 writes/hour per session.

    Args:
        body (PbsLibraryItemInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PbsLibraryItemCreated
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
