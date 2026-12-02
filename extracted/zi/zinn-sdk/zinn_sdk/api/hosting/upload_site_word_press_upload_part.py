from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import File, Response


def _get_kwargs(
    site_id: UUID,
    upload_id: UUID,
    part_number: int,
    *,
    body: File,
    x_zinn_part_sha_256: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Zinn-Part-Sha256"] = str(x_zinn_part_sha_256)

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/wordpress/uploads/{upload_id}/parts/{part_number}".format(
            site_id=quote(str(site_id), safe=""),
            upload_id=quote(str(upload_id), safe=""),
            part_number=quote(str(part_number), safe=""),
        ),
    }

    _kwargs["content"] = body.payload
    headers["Content-Type"] = "application/octet-stream"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    upload_id: UUID,
    part_number: int,
    *,
    client: AuthenticatedClient | Client,
    body: File,
    x_zinn_part_sha_256: str,
) -> Response[Any | Error]:
    """Send one part of a resumable upload.

     The raw bytes of one part, as `application/octet-stream`. Every part is exactly `part_size` bytes
    except the last, which is the remainder; any other length is refused `422`. `X-Zinn-Part-Sha256`
    carries the part's SHA-256 (hex). A part whose bytes do not match it is refused `422` and not
    stored, so the client sends that part again. Sending a part twice is safe: it replaces itself. `409`
    once the upload has been completed or has expired.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        upload_id (UUID):
        part_number (int):
        x_zinn_part_sha_256 (str):
        body (File):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        upload_id=upload_id,
        part_number=part_number,
        body=body,
        x_zinn_part_sha_256=x_zinn_part_sha_256,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    upload_id: UUID,
    part_number: int,
    *,
    client: AuthenticatedClient | Client,
    body: File,
    x_zinn_part_sha_256: str,
) -> Any | Error | None:
    """Send one part of a resumable upload.

     The raw bytes of one part, as `application/octet-stream`. Every part is exactly `part_size` bytes
    except the last, which is the remainder; any other length is refused `422`. `X-Zinn-Part-Sha256`
    carries the part's SHA-256 (hex). A part whose bytes do not match it is refused `422` and not
    stored, so the client sends that part again. Sending a part twice is safe: it replaces itself. `409`
    once the upload has been completed or has expired.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        upload_id (UUID):
        part_number (int):
        x_zinn_part_sha_256 (str):
        body (File):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        site_id=site_id,
        upload_id=upload_id,
        part_number=part_number,
        client=client,
        body=body,
        x_zinn_part_sha_256=x_zinn_part_sha_256,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    upload_id: UUID,
    part_number: int,
    *,
    client: AuthenticatedClient | Client,
    body: File,
    x_zinn_part_sha_256: str,
) -> Response[Any | Error]:
    """Send one part of a resumable upload.

     The raw bytes of one part, as `application/octet-stream`. Every part is exactly `part_size` bytes
    except the last, which is the remainder; any other length is refused `422`. `X-Zinn-Part-Sha256`
    carries the part's SHA-256 (hex). A part whose bytes do not match it is refused `422` and not
    stored, so the client sends that part again. Sending a part twice is safe: it replaces itself. `409`
    once the upload has been completed or has expired.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        upload_id (UUID):
        part_number (int):
        x_zinn_part_sha_256 (str):
        body (File):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        upload_id=upload_id,
        part_number=part_number,
        body=body,
        x_zinn_part_sha_256=x_zinn_part_sha_256,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    upload_id: UUID,
    part_number: int,
    *,
    client: AuthenticatedClient | Client,
    body: File,
    x_zinn_part_sha_256: str,
) -> Any | Error | None:
    """Send one part of a resumable upload.

     The raw bytes of one part, as `application/octet-stream`. Every part is exactly `part_size` bytes
    except the last, which is the remainder; any other length is refused `422`. `X-Zinn-Part-Sha256`
    carries the part's SHA-256 (hex). A part whose bytes do not match it is refused `422` and not
    stored, so the client sends that part again. Sending a part twice is safe: it replaces itself. `409`
    once the upload has been completed or has expired.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        upload_id (UUID):
        part_number (int):
        x_zinn_part_sha_256 (str):
        body (File):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            upload_id=upload_id,
            part_number=part_number,
            client=client,
            body=body,
            x_zinn_part_sha_256=x_zinn_part_sha_256,
        )
    ).parsed
