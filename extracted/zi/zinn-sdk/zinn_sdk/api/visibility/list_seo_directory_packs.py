from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_seo_directory_packs_response_200 import ListSeoDirectoryPacksResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-autopilot/directory-packs",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListSeoDirectoryPacksResponse200 | None:
    if response.status_code == 200:
        response_200 = ListSeoDirectoryPacksResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListSeoDirectoryPacksResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListSeoDirectoryPacksResponse200]:
    """The org's Directory Submission Packs, one report per pack.

     Each paid pack with its business, state, 14-day due date, how many listings are proven, the Zinn®
    credit returned for any shortfall at close, and one row per directory: the date it was confirmed,
    the live listing link once it is up, and `proof_id`, the confirmation-page picture (GET `/v1/seo-
    autopilot/directory-packs/{pack_id}/proof/{proof_id}`). Readable by any member; spends nothing.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSeoDirectoryPacksResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListSeoDirectoryPacksResponse200 | None:
    """The org's Directory Submission Packs, one report per pack.

     Each paid pack with its business, state, 14-day due date, how many listings are proven, the Zinn®
    credit returned for any shortfall at close, and one row per directory: the date it was confirmed,
    the live listing link once it is up, and `proof_id`, the confirmation-page picture (GET `/v1/seo-
    autopilot/directory-packs/{pack_id}/proof/{proof_id}`). Readable by any member; spends nothing.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSeoDirectoryPacksResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListSeoDirectoryPacksResponse200]:
    """The org's Directory Submission Packs, one report per pack.

     Each paid pack with its business, state, 14-day due date, how many listings are proven, the Zinn®
    credit returned for any shortfall at close, and one row per directory: the date it was confirmed,
    the live listing link once it is up, and `proof_id`, the confirmation-page picture (GET `/v1/seo-
    autopilot/directory-packs/{pack_id}/proof/{proof_id}`). Readable by any member; spends nothing.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSeoDirectoryPacksResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListSeoDirectoryPacksResponse200 | None:
    """The org's Directory Submission Packs, one report per pack.

     Each paid pack with its business, state, 14-day due date, how many listings are proven, the Zinn®
    credit returned for any shortfall at close, and one row per directory: the date it was confirmed,
    the live listing link once it is up, and `proof_id`, the confirmation-page picture (GET `/v1/seo-
    autopilot/directory-packs/{pack_id}/proof/{proof_id}`). Readable by any member; spends nothing.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSeoDirectoryPacksResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
