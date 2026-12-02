from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.boards_brand_logo import BoardsBrandLogo
from ...models.error import Error
from ...models.upload_boards_brand_logo_body import UploadBoardsBrandLogoBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: UploadBoardsBrandLogoBody,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/boards/brand/logo",
        "params": params,
    }

    _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BoardsBrandLogo | Error | None:
    if response.status_code == 201:
        response_201 = BoardsBrandLogo.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BoardsBrandLogo | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UploadBoardsBrandLogoBody,
    org_id: UUID | Unset = UNSET,
) -> Response[BoardsBrandLogo | Error]:
    """Upload the mark your shared boards show.

     The image shown beside your name on a board share link. Requires `agency.board.manage`.

    ⛔ **Save a NAME first.** The brand row carries a not-blank constraint on its name, so an upload
    before one exists is refused with 422 rather than inventing a placeholder — a placeholder here would
    be shown to your own clients.

    ⛔ Its own door rather than `POST /v1/branding/logo`, which demands `reseller.manage` and platform
    white-label — both correct for a reseller panel mark and both wrong here.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadBoardsBrandLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardsBrandLogo | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: UploadBoardsBrandLogoBody,
    org_id: UUID | Unset = UNSET,
) -> BoardsBrandLogo | Error | None:
    """Upload the mark your shared boards show.

     The image shown beside your name on a board share link. Requires `agency.board.manage`.

    ⛔ **Save a NAME first.** The brand row carries a not-blank constraint on its name, so an upload
    before one exists is refused with 422 rather than inventing a placeholder — a placeholder here would
    be shown to your own clients.

    ⛔ Its own door rather than `POST /v1/branding/logo`, which demands `reseller.manage` and platform
    white-label — both correct for a reseller panel mark and both wrong here.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadBoardsBrandLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardsBrandLogo | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UploadBoardsBrandLogoBody,
    org_id: UUID | Unset = UNSET,
) -> Response[BoardsBrandLogo | Error]:
    """Upload the mark your shared boards show.

     The image shown beside your name on a board share link. Requires `agency.board.manage`.

    ⛔ **Save a NAME first.** The brand row carries a not-blank constraint on its name, so an upload
    before one exists is refused with 422 rather than inventing a placeholder — a placeholder here would
    be shown to your own clients.

    ⛔ Its own door rather than `POST /v1/branding/logo`, which demands `reseller.manage` and platform
    white-label — both correct for a reseller panel mark and both wrong here.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadBoardsBrandLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardsBrandLogo | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: UploadBoardsBrandLogoBody,
    org_id: UUID | Unset = UNSET,
) -> BoardsBrandLogo | Error | None:
    """Upload the mark your shared boards show.

     The image shown beside your name on a board share link. Requires `agency.board.manage`.

    ⛔ **Save a NAME first.** The brand row carries a not-blank constraint on its name, so an upload
    before one exists is refused with 422 rather than inventing a placeholder — a placeholder here would
    be shown to your own clients.

    ⛔ Its own door rather than `POST /v1/branding/logo`, which demands `reseller.manage` and platform
    white-label — both correct for a reseller panel mark and both wrong here.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadBoardsBrandLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardsBrandLogo | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
