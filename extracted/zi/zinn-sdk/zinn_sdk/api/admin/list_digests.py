from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_digests_kind import ListDigestsKind
from ...models.list_digests_response_200 import ListDigestsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    kind: ListDigestsKind | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/digests",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListDigestsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListDigestsResponse200.from_dict(response.json())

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
) -> Response[Error | ListDigestsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    kind: ListDigestsKind | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListDigestsResponse200]:
    """Operator digests - weekly dependency and daily platform health (staff).

     The digests that used to be two permanently-open GitHub issues (the weekly dependency digest and the
    daily platform health digest), newest first. Each is e-mailed to the owner by the workflow that
    computes it and recorded here so the history is readable in the admin console (owner decision D26,
    2026-10-06). Requires staff + `ops.deploys.read`. `body` is Markdown exactly as the workflow wrote
    it; clients render it escape-first, never as raw HTML.

    Args:
        kind (ListDigestsKind | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDigestsResponse200]
    """

    kwargs = _get_kwargs(
        kind=kind,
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
    kind: ListDigestsKind | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListDigestsResponse200 | None:
    """Operator digests - weekly dependency and daily platform health (staff).

     The digests that used to be two permanently-open GitHub issues (the weekly dependency digest and the
    daily platform health digest), newest first. Each is e-mailed to the owner by the workflow that
    computes it and recorded here so the history is readable in the admin console (owner decision D26,
    2026-10-06). Requires staff + `ops.deploys.read`. `body` is Markdown exactly as the workflow wrote
    it; clients render it escape-first, never as raw HTML.

    Args:
        kind (ListDigestsKind | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDigestsResponse200
    """

    return sync_detailed(
        client=client,
        kind=kind,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    kind: ListDigestsKind | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListDigestsResponse200]:
    """Operator digests - weekly dependency and daily platform health (staff).

     The digests that used to be two permanently-open GitHub issues (the weekly dependency digest and the
    daily platform health digest), newest first. Each is e-mailed to the owner by the workflow that
    computes it and recorded here so the history is readable in the admin console (owner decision D26,
    2026-10-06). Requires staff + `ops.deploys.read`. `body` is Markdown exactly as the workflow wrote
    it; clients render it escape-first, never as raw HTML.

    Args:
        kind (ListDigestsKind | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDigestsResponse200]
    """

    kwargs = _get_kwargs(
        kind=kind,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    kind: ListDigestsKind | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListDigestsResponse200 | None:
    """Operator digests - weekly dependency and daily platform health (staff).

     The digests that used to be two permanently-open GitHub issues (the weekly dependency digest and the
    daily platform health digest), newest first. Each is e-mailed to the owner by the workflow that
    computes it and recorded here so the history is readable in the admin console (owner decision D26,
    2026-10-06). Requires staff + `ops.deploys.read`. `body` is Markdown exactly as the workflow wrote
    it; clients render it escape-first, never as raw HTML.

    Args:
        kind (ListDigestsKind | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDigestsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            kind=kind,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
