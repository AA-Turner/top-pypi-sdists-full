import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_plugin_guard_hits_kind import ListPluginGuardHitsKind
from ...models.list_plugin_guard_hits_review import ListPluginGuardHitsReview
from ...models.list_plugin_guard_hits_state import ListPluginGuardHitsState
from ...models.plugin_guard_hit_page import PluginGuardHitPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: ListPluginGuardHitsState | Unset = UNSET,
    kind: ListPluginGuardHitsKind | Unset = UNSET,
    review: ListPluginGuardHitsReview | Unset = UNSET,
    cursor: datetime.datetime | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    json_review: str | Unset = UNSET
    if not isinstance(review, Unset):
        json_review = review.value

    params["review"] = json_review

    json_cursor: str | Unset = UNSET
    if not isinstance(cursor, Unset):
        json_cursor = cursor.isoformat()
    params["cursor"] = json_cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/plugin-guard/hits",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PluginGuardHitPage | None:
    if response.status_code == 200:
        response_200 = PluginGuardHitPage.from_dict(response.json())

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
) -> Response[Error | PluginGuardHitPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListPluginGuardHitsState | Unset = UNSET,
    kind: ListPluginGuardHitsKind | Unset = UNSET,
    review: ListPluginGuardHitsReview | Unset = UNSET,
    cursor: datetime.datetime | Unset = UNSET,
) -> Response[Error | PluginGuardHitPage]:
    """Every plugin-guard finding and refusal, newest first (staff).

     Keyset-paged, 100 per page: pass `page.next_cursor` back as `cursor`. Filters: `state`, `kind`
    (`blocklist`|`phishing`), `review=1` (customers asked us to check). Requires staff +
    `hosting.security.manage`.

    Args:
        state (ListPluginGuardHitsState | Unset):
        kind (ListPluginGuardHitsKind | Unset):
        review (ListPluginGuardHitsReview | Unset):
        cursor (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginGuardHitPage]
    """

    kwargs = _get_kwargs(
        state=state,
        kind=kind,
        review=review,
        cursor=cursor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: ListPluginGuardHitsState | Unset = UNSET,
    kind: ListPluginGuardHitsKind | Unset = UNSET,
    review: ListPluginGuardHitsReview | Unset = UNSET,
    cursor: datetime.datetime | Unset = UNSET,
) -> Error | PluginGuardHitPage | None:
    """Every plugin-guard finding and refusal, newest first (staff).

     Keyset-paged, 100 per page: pass `page.next_cursor` back as `cursor`. Filters: `state`, `kind`
    (`blocklist`|`phishing`), `review=1` (customers asked us to check). Requires staff +
    `hosting.security.manage`.

    Args:
        state (ListPluginGuardHitsState | Unset):
        kind (ListPluginGuardHitsKind | Unset):
        review (ListPluginGuardHitsReview | Unset):
        cursor (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginGuardHitPage
    """

    return sync_detailed(
        client=client,
        state=state,
        kind=kind,
        review=review,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListPluginGuardHitsState | Unset = UNSET,
    kind: ListPluginGuardHitsKind | Unset = UNSET,
    review: ListPluginGuardHitsReview | Unset = UNSET,
    cursor: datetime.datetime | Unset = UNSET,
) -> Response[Error | PluginGuardHitPage]:
    """Every plugin-guard finding and refusal, newest first (staff).

     Keyset-paged, 100 per page: pass `page.next_cursor` back as `cursor`. Filters: `state`, `kind`
    (`blocklist`|`phishing`), `review=1` (customers asked us to check). Requires staff +
    `hosting.security.manage`.

    Args:
        state (ListPluginGuardHitsState | Unset):
        kind (ListPluginGuardHitsKind | Unset):
        review (ListPluginGuardHitsReview | Unset):
        cursor (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginGuardHitPage]
    """

    kwargs = _get_kwargs(
        state=state,
        kind=kind,
        review=review,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: ListPluginGuardHitsState | Unset = UNSET,
    kind: ListPluginGuardHitsKind | Unset = UNSET,
    review: ListPluginGuardHitsReview | Unset = UNSET,
    cursor: datetime.datetime | Unset = UNSET,
) -> Error | PluginGuardHitPage | None:
    """Every plugin-guard finding and refusal, newest first (staff).

     Keyset-paged, 100 per page: pass `page.next_cursor` back as `cursor`. Filters: `state`, `kind`
    (`blocklist`|`phishing`), `review=1` (customers asked us to check). Requires staff +
    `hosting.security.manage`.

    Args:
        state (ListPluginGuardHitsState | Unset):
        kind (ListPluginGuardHitsKind | Unset):
        review (ListPluginGuardHitsReview | Unset):
        cursor (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginGuardHitPage
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
            kind=kind,
            review=review,
            cursor=cursor,
        )
    ).parsed
