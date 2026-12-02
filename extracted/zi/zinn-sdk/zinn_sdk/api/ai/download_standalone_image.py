from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    image_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ai/images/library/{image_id}/file".format(
            image_id=quote(str(image_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    image_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error]:
    """Download the image bytes.

     The image itself, as an attachment. Requires `sites.view`.

    ⛔⛔ **This is how the customer gets the thing they paid for.** A standalone image has no WordPress
    post to be written into, so without this endpoint it is a row in a table and a charge on a meter.

    ⭐ Streamed through the engine rather than handed out as a presigned link: a signature that expires
    while the screen is open is a broken thumbnail with no explanation.

    ⛔ `404` once the 90-day retention has taken the object, which is not an error on anybody's part.

    Args:
        image_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        image_id=image_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    image_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | None:
    """Download the image bytes.

     The image itself, as an attachment. Requires `sites.view`.

    ⛔⛔ **This is how the customer gets the thing they paid for.** A standalone image has no WordPress
    post to be written into, so without this endpoint it is a row in a table and a charge on a meter.

    ⭐ Streamed through the engine rather than handed out as a presigned link: a signature that expires
    while the screen is open is a broken thumbnail with no explanation.

    ⛔ `404` once the 90-day retention has taken the object, which is not an error on anybody's part.

    Args:
        image_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        image_id=image_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    image_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error]:
    """Download the image bytes.

     The image itself, as an attachment. Requires `sites.view`.

    ⛔⛔ **This is how the customer gets the thing they paid for.** A standalone image has no WordPress
    post to be written into, so without this endpoint it is a row in a table and a charge on a meter.

    ⭐ Streamed through the engine rather than handed out as a presigned link: a signature that expires
    while the screen is open is a broken thumbnail with no explanation.

    ⛔ `404` once the 90-day retention has taken the object, which is not an error on anybody's part.

    Args:
        image_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        image_id=image_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    image_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | None:
    """Download the image bytes.

     The image itself, as an attachment. Requires `sites.view`.

    ⛔⛔ **This is how the customer gets the thing they paid for.** A standalone image has no WordPress
    post to be written into, so without this endpoint it is a row in a table and a charge on a meter.

    ⭐ Streamed through the engine rather than handed out as a presigned link: a signature that expires
    while the screen is open is a broken thumbnail with no explanation.

    ⛔ `404` once the 90-day retention has taken the object, which is not an error on anybody's part.

    Args:
        image_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            image_id=image_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
