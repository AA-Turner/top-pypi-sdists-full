from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_marketplace_data_room_documents_for_review_response_200 import (
    ListMarketplaceDataRoomDocumentsForReviewResponse200,
)
from ...models.list_marketplace_data_room_documents_for_review_state import (
    ListMarketplaceDataRoomDocumentsForReviewState,
)
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: ListMarketplaceDataRoomDocumentsForReviewState | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/data-room/documents",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListMarketplaceDataRoomDocumentsForReviewResponse200 | None:
    if response.status_code == 200:
        response_200 = ListMarketplaceDataRoomDocumentsForReviewResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListMarketplaceDataRoomDocumentsForReviewResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListMarketplaceDataRoomDocumentsForReviewState | Unset = UNSET,
) -> Response[Error | ListMarketplaceDataRoomDocumentsForReviewResponse200]:
    """Data-room documents by review state (staff).

     s1014 L69 (docs/1068 §7, Q11). marketplace.view or marketplace.manage. `state` defaults to
    `pending`, oldest first.

    Args:
        state (ListMarketplaceDataRoomDocumentsForReviewState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListMarketplaceDataRoomDocumentsForReviewResponse200]
    """

    kwargs = _get_kwargs(
        state=state,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: ListMarketplaceDataRoomDocumentsForReviewState | Unset = UNSET,
) -> Error | ListMarketplaceDataRoomDocumentsForReviewResponse200 | None:
    """Data-room documents by review state (staff).

     s1014 L69 (docs/1068 §7, Q11). marketplace.view or marketplace.manage. `state` defaults to
    `pending`, oldest first.

    Args:
        state (ListMarketplaceDataRoomDocumentsForReviewState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListMarketplaceDataRoomDocumentsForReviewResponse200
    """

    return sync_detailed(
        client=client,
        state=state,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListMarketplaceDataRoomDocumentsForReviewState | Unset = UNSET,
) -> Response[Error | ListMarketplaceDataRoomDocumentsForReviewResponse200]:
    """Data-room documents by review state (staff).

     s1014 L69 (docs/1068 §7, Q11). marketplace.view or marketplace.manage. `state` defaults to
    `pending`, oldest first.

    Args:
        state (ListMarketplaceDataRoomDocumentsForReviewState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListMarketplaceDataRoomDocumentsForReviewResponse200]
    """

    kwargs = _get_kwargs(
        state=state,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: ListMarketplaceDataRoomDocumentsForReviewState | Unset = UNSET,
) -> Error | ListMarketplaceDataRoomDocumentsForReviewResponse200 | None:
    """Data-room documents by review state (staff).

     s1014 L69 (docs/1068 §7, Q11). marketplace.view or marketplace.manage. `state` defaults to
    `pending`, oldest first.

    Args:
        state (ListMarketplaceDataRoomDocumentsForReviewState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListMarketplaceDataRoomDocumentsForReviewResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
        )
    ).parsed
