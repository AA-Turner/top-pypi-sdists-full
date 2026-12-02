from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_pbs_library_image_response_200 import GetPbsLibraryImageResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    sha256: str,
    *,
    meta: str | Unset = UNSET,
    team: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["meta"] = meta

    json_team: str | Unset = UNSET
    if not isinstance(team, Unset):
        json_team = str(team)
    params["team"] = json_team

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/pbs-library/images/{sha256}".format(
            sha256=quote(str(sha256), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetPbsLibraryImageResponse200 | None:
    if response.status_code == 200:
        response_200 = GetPbsLibraryImageResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
) -> Response[Error | GetPbsLibraryImageResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    sha256: str,
    *,
    client: AuthenticatedClient,
    meta: str | Unset = UNSET,
    team: UUID | Unset = UNSET,
) -> Response[Error | GetPbsLibraryImageResponse200]:
    """Download one image (or, with `meta=1`, check that it is already stored).

    Args:
        sha256 (str):
        meta (str | Unset):
        team (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetPbsLibraryImageResponse200]
    """

    kwargs = _get_kwargs(
        sha256=sha256,
        meta=meta,
        team=team,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sha256: str,
    *,
    client: AuthenticatedClient,
    meta: str | Unset = UNSET,
    team: UUID | Unset = UNSET,
) -> Error | GetPbsLibraryImageResponse200 | None:
    """Download one image (or, with `meta=1`, check that it is already stored).

    Args:
        sha256 (str):
        meta (str | Unset):
        team (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetPbsLibraryImageResponse200
    """

    return sync_detailed(
        sha256=sha256,
        client=client,
        meta=meta,
        team=team,
    ).parsed


async def asyncio_detailed(
    sha256: str,
    *,
    client: AuthenticatedClient,
    meta: str | Unset = UNSET,
    team: UUID | Unset = UNSET,
) -> Response[Error | GetPbsLibraryImageResponse200]:
    """Download one image (or, with `meta=1`, check that it is already stored).

    Args:
        sha256 (str):
        meta (str | Unset):
        team (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetPbsLibraryImageResponse200]
    """

    kwargs = _get_kwargs(
        sha256=sha256,
        meta=meta,
        team=team,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sha256: str,
    *,
    client: AuthenticatedClient,
    meta: str | Unset = UNSET,
    team: UUID | Unset = UNSET,
) -> Error | GetPbsLibraryImageResponse200 | None:
    """Download one image (or, with `meta=1`, check that it is already stored).

    Args:
        sha256 (str):
        meta (str | Unset):
        team (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetPbsLibraryImageResponse200
    """

    return (
        await asyncio_detailed(
            sha256=sha256,
            client=client,
            meta=meta,
            team=team,
        )
    ).parsed
