from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.visibility_rank_history import VisibilityRankHistory
from ...types import UNSET, Response, Unset


def _get_kwargs(
    target_id: UUID,
    *,
    since: str | Unset = UNSET,
    before: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["since"] = since

    params["before"] = before

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/targets/{target_id}/rank-history".format(
            target_id=quote(str(target_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VisibilityRankHistory | None:
    if response.status_code == 200:
        response_200 = VisibilityRankHistory.from_dict(response.json())

        return response_200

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
) -> Response[Error | VisibilityRankHistory]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    since: str | Unset = UNSET,
    before: str | Unset = UNSET,
) -> Response[Error | VisibilityRankHistory]:
    """Every rank-tracking run over a period, as chart points.

     Every finished rank run for a watched domain, newest first, over any period (P5-053), reduced to
    what a chart or a CSV row needs: the run's counters and one position per tracked phrase. A failed or
    still-running run is not a point. A `null` position is a gap (not ranked, or paid for and not yet
    collected), never zero.

    Paged: when `next_before` is not null, pass it as `before` (with the same `since`) for the next
    page; a page is never a cap on the answer. This never calls a provider, so it is free to read.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        since (str | Unset):
        before (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityRankHistory]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        since=since,
        before=before,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    since: str | Unset = UNSET,
    before: str | Unset = UNSET,
) -> Error | VisibilityRankHistory | None:
    """Every rank-tracking run over a period, as chart points.

     Every finished rank run for a watched domain, newest first, over any period (P5-053), reduced to
    what a chart or a CSV row needs: the run's counters and one position per tracked phrase. A failed or
    still-running run is not a point. A `null` position is a gap (not ranked, or paid for and not yet
    collected), never zero.

    Paged: when `next_before` is not null, pass it as `before` (with the same `since`) for the next
    page; a page is never a cap on the answer. This never calls a provider, so it is free to read.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        since (str | Unset):
        before (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityRankHistory
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
        since=since,
        before=before,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    since: str | Unset = UNSET,
    before: str | Unset = UNSET,
) -> Response[Error | VisibilityRankHistory]:
    """Every rank-tracking run over a period, as chart points.

     Every finished rank run for a watched domain, newest first, over any period (P5-053), reduced to
    what a chart or a CSV row needs: the run's counters and one position per tracked phrase. A failed or
    still-running run is not a point. A `null` position is a gap (not ranked, or paid for and not yet
    collected), never zero.

    Paged: when `next_before` is not null, pass it as `before` (with the same `since`) for the next
    page; a page is never a cap on the answer. This never calls a provider, so it is free to read.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        since (str | Unset):
        before (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityRankHistory]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        since=since,
        before=before,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    since: str | Unset = UNSET,
    before: str | Unset = UNSET,
) -> Error | VisibilityRankHistory | None:
    """Every rank-tracking run over a period, as chart points.

     Every finished rank run for a watched domain, newest first, over any period (P5-053), reduced to
    what a chart or a CSV row needs: the run's counters and one position per tracked phrase. A failed or
    still-running run is not a point. A `null` position is a gap (not ranked, or paid for and not yet
    collected), never zero.

    Paged: when `next_before` is not null, pass it as `before` (with the same `since`) for the next
    page; a page is never a cap on the answer. This never calls a provider, so it is free to read.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        since (str | Unset):
        before (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityRankHistory
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
            since=since,
            before=before,
        )
    ).parsed
