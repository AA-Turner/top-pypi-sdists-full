from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.brand_mention_page import BrandMentionPage
from ...models.error import Error
from ...models.list_visibility_mentions_tone import ListVisibilityMentionsTone
from ...types import UNSET, Response, Unset


def _get_kwargs(
    target_id: UUID,
    *,
    phrase: str | Unset = UNSET,
    tone: ListVisibilityMentionsTone | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["phrase"] = phrase

    json_tone: str | Unset = UNSET
    if not isinstance(tone, Unset):
        json_tone = tone.value

    params["tone"] = json_tone

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/targets/{target_id}/mentions".format(
            target_id=quote(str(target_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BrandMentionPage | Error | None:
    if response.status_code == 200:
        response_200 = BrandMentionPage.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BrandMentionPage | Error]:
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
    phrase: str | Unset = UNSET,
    tone: ListVisibilityMentionsTone | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[BrandMentionPage | Error]:
    """The web pages that mention this domain's phrases, newest found first.

     Reads what the scheduled checks already found — it never calls the data provider, so paging through
    mentions costs nothing. `403` when brand mentions is not on the plan.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        phrase (str | Unset):
        tone (ListVisibilityMentionsTone | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandMentionPage | Error]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        phrase=phrase,
        tone=tone,
        limit=limit,
        offset=offset,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    phrase: str | Unset = UNSET,
    tone: ListVisibilityMentionsTone | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> BrandMentionPage | Error | None:
    """The web pages that mention this domain's phrases, newest found first.

     Reads what the scheduled checks already found — it never calls the data provider, so paging through
    mentions costs nothing. `403` when brand mentions is not on the plan.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        phrase (str | Unset):
        tone (ListVisibilityMentionsTone | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandMentionPage | Error
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
        phrase=phrase,
        tone=tone,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    phrase: str | Unset = UNSET,
    tone: ListVisibilityMentionsTone | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[BrandMentionPage | Error]:
    """The web pages that mention this domain's phrases, newest found first.

     Reads what the scheduled checks already found — it never calls the data provider, so paging through
    mentions costs nothing. `403` when brand mentions is not on the plan.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        phrase (str | Unset):
        tone (ListVisibilityMentionsTone | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandMentionPage | Error]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        phrase=phrase,
        tone=tone,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    phrase: str | Unset = UNSET,
    tone: ListVisibilityMentionsTone | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> BrandMentionPage | Error | None:
    """The web pages that mention this domain's phrases, newest found first.

     Reads what the scheduled checks already found — it never calls the data provider, so paging through
    mentions costs nothing. `403` when brand mentions is not on the plan.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        phrase (str | Unset):
        tone (ListVisibilityMentionsTone | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandMentionPage | Error
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
            phrase=phrase,
            tone=tone,
            limit=limit,
            offset=offset,
        )
    ).parsed
