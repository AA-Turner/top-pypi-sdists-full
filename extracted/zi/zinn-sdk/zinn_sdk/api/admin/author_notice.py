from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_notice import AdminNotice
from ...models.admin_notice_create import AdminNoticeCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdminNoticeCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/notices",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdminNotice | Error | None:
    if response.status_code == 200:
        response_200 = AdminNotice.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = AdminNotice.from_dict(response.json())

        return response_201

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdminNotice | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminNoticeCreate,
) -> Response[AdminNotice | Error]:
    """Author or re-author a dashboard notice (staff).

     Upsert by `key`: re-posting the same key updates the notice and **replaces** its audience rather
    than creating a second one.

    The body is sanitised to a formatting allow-list on the way in — scripts, styles, event handlers,
    `javascript:` links, images and iframes are removed — because it is operator input rendered into a
    signed-in customer's page. The stored body is what is served, so every reader is safe without each
    having to remember.

    ⛔ `audience_kind` is **required and has no default**. A request that forgets to say who a notice is
    for is refused, rather than quietly reaching every customer.

    Args:
        body (AdminNoticeCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminNotice | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AdminNoticeCreate,
) -> AdminNotice | Error | None:
    """Author or re-author a dashboard notice (staff).

     Upsert by `key`: re-posting the same key updates the notice and **replaces** its audience rather
    than creating a second one.

    The body is sanitised to a formatting allow-list on the way in — scripts, styles, event handlers,
    `javascript:` links, images and iframes are removed — because it is operator input rendered into a
    signed-in customer's page. The stored body is what is served, so every reader is safe without each
    having to remember.

    ⛔ `audience_kind` is **required and has no default**. A request that forgets to say who a notice is
    for is refused, rather than quietly reaching every customer.

    Args:
        body (AdminNoticeCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminNotice | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminNoticeCreate,
) -> Response[AdminNotice | Error]:
    """Author or re-author a dashboard notice (staff).

     Upsert by `key`: re-posting the same key updates the notice and **replaces** its audience rather
    than creating a second one.

    The body is sanitised to a formatting allow-list on the way in — scripts, styles, event handlers,
    `javascript:` links, images and iframes are removed — because it is operator input rendered into a
    signed-in customer's page. The stored body is what is served, so every reader is safe without each
    having to remember.

    ⛔ `audience_kind` is **required and has no default**. A request that forgets to say who a notice is
    for is refused, rather than quietly reaching every customer.

    Args:
        body (AdminNoticeCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminNotice | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminNoticeCreate,
) -> AdminNotice | Error | None:
    """Author or re-author a dashboard notice (staff).

     Upsert by `key`: re-posting the same key updates the notice and **replaces** its audience rather
    than creating a second one.

    The body is sanitised to a formatting allow-list on the way in — scripts, styles, event handlers,
    `javascript:` links, images and iframes are removed — because it is operator input rendered into a
    signed-in customer's page. The stored body is what is served, so every reader is safe without each
    having to remember.

    ⛔ `audience_kind` is **required and has no default**. A request that forgets to say who a notice is
    for is refused, rather than quietly reaching every customer.

    Args:
        body (AdminNoticeCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminNotice | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
