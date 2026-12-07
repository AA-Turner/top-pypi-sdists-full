from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.serp_history_page import SerpHistoryPage
from ...types import UNSET, Response


def _get_kwargs(
    target_id: UUID,
    *,
    key: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["key"] = key

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/targets/{target_id}/serp-history".format(
            target_id=quote(str(target_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SerpHistoryPage | None:
    if response.status_code == 200:
        response_200 = SerpHistoryPage.from_dict(response.json())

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
) -> Response[Error | SerpHistoryPage]:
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
    key: str,
) -> Response[Error | SerpHistoryPage]:
    """A tracked keyword's search-result history — the newest read held, and the price of a new one.

     ANS-121. Google's stored first page for one tracked keyword, month by month, with where this domain
    sat on each, from the newest read already bought (`read` is null when none is held). Never calls the
    data provider and never charges. `held_this_month` true means opening it again this month is free.
    `404` when `key` is not one of the target's tracked keywords.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        key (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SerpHistoryPage]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        key=key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    key: str,
) -> Error | SerpHistoryPage | None:
    """A tracked keyword's search-result history — the newest read held, and the price of a new one.

     ANS-121. Google's stored first page for one tracked keyword, month by month, with where this domain
    sat on each, from the newest read already bought (`read` is null when none is held). Never calls the
    data provider and never charges. `held_this_month` true means opening it again this month is free.
    `404` when `key` is not one of the target's tracked keywords.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        key (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SerpHistoryPage
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
        key=key,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    key: str,
) -> Response[Error | SerpHistoryPage]:
    """A tracked keyword's search-result history — the newest read held, and the price of a new one.

     ANS-121. Google's stored first page for one tracked keyword, month by month, with where this domain
    sat on each, from the newest read already bought (`read` is null when none is held). Never calls the
    data provider and never charges. `held_this_month` true means opening it again this month is free.
    `404` when `key` is not one of the target's tracked keywords.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        key (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SerpHistoryPage]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        key=key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    key: str,
) -> Error | SerpHistoryPage | None:
    """A tracked keyword's search-result history — the newest read held, and the price of a new one.

     ANS-121. Google's stored first page for one tracked keyword, month by month, with where this domain
    sat on each, from the newest read already bought (`read` is null when none is held). Never calls the
    data provider and never charges. `held_this_month` true means opening it again this month is free.
    `404` when `key` is not one of the target's tracked keywords.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        key (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SerpHistoryPage
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
            key=key,
        )
    ).parsed
