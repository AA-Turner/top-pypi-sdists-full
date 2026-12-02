from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_rival_releases_gaps import ListRivalReleasesGaps
from ...models.list_rival_releases_response_200 import ListRivalReleasesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    product: str | Unset = UNSET,
    gaps: ListRivalReleasesGaps | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["product"] = product

    json_gaps: str | Unset = UNSET
    if not isinstance(gaps, Unset):
        json_gaps = gaps.value

    params["gaps"] = json_gaps

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/rival-releases",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListRivalReleasesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListRivalReleasesResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListRivalReleasesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    product: str | Unset = UNSET,
    gaps: ListRivalReleasesGaps | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListRivalReleasesResponse200]:
    """Rival plugin releases, what changed and what we lack (staff).

     Every release the watch recorded, newest first: the version, its date, the changelog text, a summary
    and the NEW capabilities it added, each matched to one of our feature records (`feature_id`) or
    empty when we lack it. Requires staff + `ops.deploys.read`. `docs/989`.

    Args:
        product (str | Unset):
        gaps (ListRivalReleasesGaps | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListRivalReleasesResponse200]
    """

    kwargs = _get_kwargs(
        product=product,
        gaps=gaps,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    product: str | Unset = UNSET,
    gaps: ListRivalReleasesGaps | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListRivalReleasesResponse200 | None:
    """Rival plugin releases, what changed and what we lack (staff).

     Every release the watch recorded, newest first: the version, its date, the changelog text, a summary
    and the NEW capabilities it added, each matched to one of our feature records (`feature_id`) or
    empty when we lack it. Requires staff + `ops.deploys.read`. `docs/989`.

    Args:
        product (str | Unset):
        gaps (ListRivalReleasesGaps | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListRivalReleasesResponse200
    """

    return sync_detailed(
        client=client,
        product=product,
        gaps=gaps,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    product: str | Unset = UNSET,
    gaps: ListRivalReleasesGaps | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListRivalReleasesResponse200]:
    """Rival plugin releases, what changed and what we lack (staff).

     Every release the watch recorded, newest first: the version, its date, the changelog text, a summary
    and the NEW capabilities it added, each matched to one of our feature records (`feature_id`) or
    empty when we lack it. Requires staff + `ops.deploys.read`. `docs/989`.

    Args:
        product (str | Unset):
        gaps (ListRivalReleasesGaps | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListRivalReleasesResponse200]
    """

    kwargs = _get_kwargs(
        product=product,
        gaps=gaps,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    product: str | Unset = UNSET,
    gaps: ListRivalReleasesGaps | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListRivalReleasesResponse200 | None:
    """Rival plugin releases, what changed and what we lack (staff).

     Every release the watch recorded, newest first: the version, its date, the changelog text, a summary
    and the NEW capabilities it added, each matched to one of our feature records (`feature_id`) or
    empty when we lack it. Requires staff + `ops.deploys.read`. `docs/989`.

    Args:
        product (str | Unset):
        gaps (ListRivalReleasesGaps | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListRivalReleasesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            product=product,
            gaps=gaps,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
