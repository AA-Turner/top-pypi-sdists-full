from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_canva_design_page import SocialCanvaDesignPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    query: str | Unset = UNSET,
    continuation: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["query"] = query

    params["continuation"] = continuation

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/social/canva/designs",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialCanvaDesignPage | None:
    if response.status_code == 200:
        response_200 = SocialCanvaDesignPage.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SocialCanvaDesignPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    query: str | Unset = UNSET,
    continuation: str | Unset = UNSET,
) -> Response[Error | SocialCanvaDesignPage]:
    """The connected Canva account's designs, most recently edited first.

     Read live from Canva, 24 per page; pass `continuation` from the previous page for the
    next. Not connected is a 422 (`NOTCONNECTED`); Canva not answering is a 503.
    Needs `syndication:view`.

    Args:
        org_id (UUID | Unset):
        query (str | Unset):
        continuation (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialCanvaDesignPage]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        query=query,
        continuation=continuation,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    query: str | Unset = UNSET,
    continuation: str | Unset = UNSET,
) -> Error | SocialCanvaDesignPage | None:
    """The connected Canva account's designs, most recently edited first.

     Read live from Canva, 24 per page; pass `continuation` from the previous page for the
    next. Not connected is a 422 (`NOTCONNECTED`); Canva not answering is a 503.
    Needs `syndication:view`.

    Args:
        org_id (UUID | Unset):
        query (str | Unset):
        continuation (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialCanvaDesignPage
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        query=query,
        continuation=continuation,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    query: str | Unset = UNSET,
    continuation: str | Unset = UNSET,
) -> Response[Error | SocialCanvaDesignPage]:
    """The connected Canva account's designs, most recently edited first.

     Read live from Canva, 24 per page; pass `continuation` from the previous page for the
    next. Not connected is a 422 (`NOTCONNECTED`); Canva not answering is a 503.
    Needs `syndication:view`.

    Args:
        org_id (UUID | Unset):
        query (str | Unset):
        continuation (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialCanvaDesignPage]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        query=query,
        continuation=continuation,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    query: str | Unset = UNSET,
    continuation: str | Unset = UNSET,
) -> Error | SocialCanvaDesignPage | None:
    """The connected Canva account's designs, most recently edited first.

     Read live from Canva, 24 per page; pass `continuation` from the previous page for the
    next. Not connected is a 422 (`NOTCONNECTED`); Canva not answering is a 503.
    Needs `syndication:view`.

    Args:
        org_id (UUID | Unset):
        query (str | Unset):
        continuation (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialCanvaDesignPage
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            query=query,
            continuation=continuation,
        )
    ).parsed
