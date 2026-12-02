from http import HTTPStatus
from io import BytesIO
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import File, Response


def _get_kwargs(
    quote_id: UUID,
    attachment_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/quotes/{quote_id}/attachments/{attachment_id}".format(
            quote_id=quote(str(quote_id), safe=""),
            attachment_id=quote(str(attachment_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | File | None:
    if response.status_code == 200:
        response_200 = File(payload=BytesIO(response.content))

        return response_200

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | File]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    quote_id: UUID,
    attachment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | File]:
    """The brief, the spec, or the screenshot of the error.

     Staff only, `quotes.manage`. Streams the file an enquirer attached.

    ⛔⛔ The gate is the malware scan and nothing else: `pending`, `infected` and `error` all refuse,
    **including to staff** — who are exactly the people this protects. These bytes came from a stranger
    on the public internet and the person opening them has production access. There is deliberately no
    "download anyway".

    ⛔ Nested under the quote so the lookup is scoped through it: a guessed attachment id resolves to
    nothing. `409` names WHICH scan state refused, because *"wait a minute"* and *"this is malware, tell
    security"* are different instructions.

    Args:
        quote_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        attachment_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | File]
    """

    kwargs = _get_kwargs(
        quote_id=quote_id,
        attachment_id=attachment_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    quote_id: UUID,
    attachment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | File | None:
    """The brief, the spec, or the screenshot of the error.

     Staff only, `quotes.manage`. Streams the file an enquirer attached.

    ⛔⛔ The gate is the malware scan and nothing else: `pending`, `infected` and `error` all refuse,
    **including to staff** — who are exactly the people this protects. These bytes came from a stranger
    on the public internet and the person opening them has production access. There is deliberately no
    "download anyway".

    ⛔ Nested under the quote so the lookup is scoped through it: a guessed attachment id resolves to
    nothing. `409` names WHICH scan state refused, because *"wait a minute"* and *"this is malware, tell
    security"* are different instructions.

    Args:
        quote_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        attachment_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | File
    """

    return sync_detailed(
        quote_id=quote_id,
        attachment_id=attachment_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    quote_id: UUID,
    attachment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | File]:
    """The brief, the spec, or the screenshot of the error.

     Staff only, `quotes.manage`. Streams the file an enquirer attached.

    ⛔⛔ The gate is the malware scan and nothing else: `pending`, `infected` and `error` all refuse,
    **including to staff** — who are exactly the people this protects. These bytes came from a stranger
    on the public internet and the person opening them has production access. There is deliberately no
    "download anyway".

    ⛔ Nested under the quote so the lookup is scoped through it: a guessed attachment id resolves to
    nothing. `409` names WHICH scan state refused, because *"wait a minute"* and *"this is malware, tell
    security"* are different instructions.

    Args:
        quote_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        attachment_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | File]
    """

    kwargs = _get_kwargs(
        quote_id=quote_id,
        attachment_id=attachment_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    quote_id: UUID,
    attachment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | File | None:
    """The brief, the spec, or the screenshot of the error.

     Staff only, `quotes.manage`. Streams the file an enquirer attached.

    ⛔⛔ The gate is the malware scan and nothing else: `pending`, `infected` and `error` all refuse,
    **including to staff** — who are exactly the people this protects. These bytes came from a stranger
    on the public internet and the person opening them has production access. There is deliberately no
    "download anyway".

    ⛔ Nested under the quote so the lookup is scoped through it: a guessed attachment id resolves to
    nothing. `409` names WHICH scan state refused, because *"wait a minute"* and *"this is malware, tell
    security"* are different instructions.

    Args:
        quote_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        attachment_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | File
    """

    return (
        await asyncio_detailed(
            quote_id=quote_id,
            attachment_id=attachment_id,
            client=client,
        )
    ).parsed
