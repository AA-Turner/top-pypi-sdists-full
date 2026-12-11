from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_calendar_page import SocialCalendarPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    from_: str,
    to: str,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["from"] = from_

    params["to"] = to

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/social/calendar",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialCalendarPage | None:
    if response.status_code == 200:
        response_200 = SocialCalendarPage.from_dict(response.json())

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
) -> Response[Error | SocialCalendarPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    from_: str,
    to: str,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SocialCalendarPage]:
    """Everything on the calendar between two instants, Zinn® Social and article syndication alike.

     Merges Zinn® Social variants with article syndication posts (`source: content_post`, read-only), so
    one calendar shows both. The window is at most 62 days.

    Args:
        from_ (str):
        to (str):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialCalendarPage]
    """

    kwargs = _get_kwargs(
        from_=from_,
        to=to,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    from_: str,
    to: str,
    org_id: UUID | Unset = UNSET,
) -> Error | SocialCalendarPage | None:
    """Everything on the calendar between two instants, Zinn® Social and article syndication alike.

     Merges Zinn® Social variants with article syndication posts (`source: content_post`, read-only), so
    one calendar shows both. The window is at most 62 days.

    Args:
        from_ (str):
        to (str):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialCalendarPage
    """

    return sync_detailed(
        client=client,
        from_=from_,
        to=to,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    from_: str,
    to: str,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SocialCalendarPage]:
    """Everything on the calendar between two instants, Zinn® Social and article syndication alike.

     Merges Zinn® Social variants with article syndication posts (`source: content_post`, read-only), so
    one calendar shows both. The window is at most 62 days.

    Args:
        from_ (str):
        to (str):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialCalendarPage]
    """

    kwargs = _get_kwargs(
        from_=from_,
        to=to,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    from_: str,
    to: str,
    org_id: UUID | Unset = UNSET,
) -> Error | SocialCalendarPage | None:
    """Everything on the calendar between two instants, Zinn® Social and article syndication alike.

     Merges Zinn® Social variants with article syndication posts (`source: content_post`, read-only), so
    one calendar shows both. The window is at most 62 days.

    Args:
        from_ (str):
        to (str):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialCalendarPage
    """

    return (
        await asyncio_detailed(
            client=client,
            from_=from_,
            to=to,
            org_id=org_id,
        )
    ).parsed
