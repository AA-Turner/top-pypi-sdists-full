from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.time_entry_proof import TimeEntryProof
from ...models.time_entry_proof_create import TimeEntryProofCreate
from ...types import Response


def _get_kwargs(
    entry_id: UUID,
    *,
    body: TimeEntryProofCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/time/entries/{entry_id}/proofs".format(
            entry_id=quote(str(entry_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TimeEntryProof | None:
    if response.status_code == 201:
        response_201 = TimeEntryProof.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TimeEntryProof]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TimeEntryProofCreate,
) -> Response[Error | TimeEntryProof]:
    """Attach proof of work to a time entry.

     A LINK, never a file: an `https://` address to a recording (Loom, YouTube, Vimeo, an .mp4), a
    screenshot, a commit or pull request, or a document. `kind` is detected from the link when omitted.
    Your own entry with `agency.time.log`, anybody's with `agency.time.manage`. Allowed on an invoiced
    entry too: proof never changes the money. At most 20 per entry (422).

    Args:
        entry_id (UUID):
        body (TimeEntryProofCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeEntryProof]
    """

    kwargs = _get_kwargs(
        entry_id=entry_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TimeEntryProofCreate,
) -> Error | TimeEntryProof | None:
    """Attach proof of work to a time entry.

     A LINK, never a file: an `https://` address to a recording (Loom, YouTube, Vimeo, an .mp4), a
    screenshot, a commit or pull request, or a document. `kind` is detected from the link when omitted.
    Your own entry with `agency.time.log`, anybody's with `agency.time.manage`. Allowed on an invoiced
    entry too: proof never changes the money. At most 20 per entry (422).

    Args:
        entry_id (UUID):
        body (TimeEntryProofCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeEntryProof
    """

    return sync_detailed(
        entry_id=entry_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TimeEntryProofCreate,
) -> Response[Error | TimeEntryProof]:
    """Attach proof of work to a time entry.

     A LINK, never a file: an `https://` address to a recording (Loom, YouTube, Vimeo, an .mp4), a
    screenshot, a commit or pull request, or a document. `kind` is detected from the link when omitted.
    Your own entry with `agency.time.log`, anybody's with `agency.time.manage`. Allowed on an invoiced
    entry too: proof never changes the money. At most 20 per entry (422).

    Args:
        entry_id (UUID):
        body (TimeEntryProofCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeEntryProof]
    """

    kwargs = _get_kwargs(
        entry_id=entry_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TimeEntryProofCreate,
) -> Error | TimeEntryProof | None:
    """Attach proof of work to a time entry.

     A LINK, never a file: an `https://` address to a recording (Loom, YouTube, Vimeo, an .mp4), a
    screenshot, a commit or pull request, or a document. `kind` is detected from the link when omitted.
    Your own entry with `agency.time.log`, anybody's with `agency.time.manage`. Allowed on an invoiced
    entry too: proof never changes the money. At most 20 per entry (422).

    Args:
        entry_id (UUID):
        body (TimeEntryProofCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeEntryProof
    """

    return (
        await asyncio_detailed(
            entry_id=entry_id,
            client=client,
            body=body,
        )
    ).parsed
