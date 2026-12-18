from http import HTTPStatus
from io import BytesIO
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, File, Response


def _get_kwargs(
    public_key: str,
    attachment_id: UUID,
    *,
    t: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["t"] = t

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/chat/{public_key}/attachments/{attachment_id}".format(
            public_key=quote(str(public_key), safe=""),
            attachment_id=quote(str(attachment_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | File | None:
    if response.status_code == 200:
        response_200 = File(payload=BytesIO(response.content))

        return response_200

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | File]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    public_key: str,
    attachment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    t: str,
) -> Response[Error | File]:
    """The bytes of a clean chat file.

     **Anonymous**, authorised by the signed `t` token from the thread payload (bound to this file and
    widget, 24 h). Served only when the scan was clean, with `nosniff` and a sandbox CSP; pictures and
    PDFs inline, anything else as a download. Every refusal is the same 404.

    Args:
        public_key (str):
        attachment_id (UUID):
        t (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | File]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        attachment_id=attachment_id,
        t=t,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    public_key: str,
    attachment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    t: str,
) -> Error | File | None:
    """The bytes of a clean chat file.

     **Anonymous**, authorised by the signed `t` token from the thread payload (bound to this file and
    widget, 24 h). Served only when the scan was clean, with `nosniff` and a sandbox CSP; pictures and
    PDFs inline, anything else as a download. Every refusal is the same 404.

    Args:
        public_key (str):
        attachment_id (UUID):
        t (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | File
    """

    return sync_detailed(
        public_key=public_key,
        attachment_id=attachment_id,
        client=client,
        t=t,
    ).parsed


async def asyncio_detailed(
    public_key: str,
    attachment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    t: str,
) -> Response[Error | File]:
    """The bytes of a clean chat file.

     **Anonymous**, authorised by the signed `t` token from the thread payload (bound to this file and
    widget, 24 h). Served only when the scan was clean, with `nosniff` and a sandbox CSP; pictures and
    PDFs inline, anything else as a download. Every refusal is the same 404.

    Args:
        public_key (str):
        attachment_id (UUID):
        t (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | File]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        attachment_id=attachment_id,
        t=t,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    public_key: str,
    attachment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    t: str,
) -> Error | File | None:
    """The bytes of a clean chat file.

     **Anonymous**, authorised by the signed `t` token from the thread payload (bound to this file and
    widget, 24 h). Served only when the scan was clean, with `nosniff` and a sandbox CSP; pictures and
    PDFs inline, anything else as a download. Every refusal is the same 404.

    Args:
        public_key (str):
        attachment_id (UUID):
        t (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | File
    """

    return (
        await asyncio_detailed(
            public_key=public_key,
            attachment_id=attachment_id,
            client=client,
            t=t,
        )
    ).parsed
