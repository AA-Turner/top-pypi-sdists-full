from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dev_request import DevRequest
from ...models.dev_request_create import DevRequestCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: DevRequestCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/dev-requests",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DevRequest | Error | None:
    if response.status_code == 201:
        response_201 = DevRequest.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[DevRequest | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DevRequestCreate,
) -> Response[DevRequest | Error]:
    """Ask for a fix (a bug, an error, a plugin, theme or code change).

     Opens a fix request and its support ticket. Nothing is charged: the request is quoted first (an AI
    draft, sent automatically only when it is at most 30 minutes, fully covered by Code Care and bills
    nothing; otherwise staff approve or edit it) and work starts only after the customer approves.
    `access_consent` must be true (we may log in and change files). Refused while the account is not in
    good standing or a fix invoice is unpaid (`not_in_good_standing`, `dev_invoice_unpaid`). Requires
    `tickets.reply`.

    Args:
        body (DevRequestCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DevRequest | Error]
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
    body: DevRequestCreate,
) -> DevRequest | Error | None:
    """Ask for a fix (a bug, an error, a plugin, theme or code change).

     Opens a fix request and its support ticket. Nothing is charged: the request is quoted first (an AI
    draft, sent automatically only when it is at most 30 minutes, fully covered by Code Care and bills
    nothing; otherwise staff approve or edit it) and work starts only after the customer approves.
    `access_consent` must be true (we may log in and change files). Refused while the account is not in
    good standing or a fix invoice is unpaid (`not_in_good_standing`, `dev_invoice_unpaid`). Requires
    `tickets.reply`.

    Args:
        body (DevRequestCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DevRequest | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DevRequestCreate,
) -> Response[DevRequest | Error]:
    """Ask for a fix (a bug, an error, a plugin, theme or code change).

     Opens a fix request and its support ticket. Nothing is charged: the request is quoted first (an AI
    draft, sent automatically only when it is at most 30 minutes, fully covered by Code Care and bills
    nothing; otherwise staff approve or edit it) and work starts only after the customer approves.
    `access_consent` must be true (we may log in and change files). Refused while the account is not in
    good standing or a fix invoice is unpaid (`not_in_good_standing`, `dev_invoice_unpaid`). Requires
    `tickets.reply`.

    Args:
        body (DevRequestCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DevRequest | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DevRequestCreate,
) -> DevRequest | Error | None:
    """Ask for a fix (a bug, an error, a plugin, theme or code change).

     Opens a fix request and its support ticket. Nothing is charged: the request is quoted first (an AI
    draft, sent automatically only when it is at most 30 minutes, fully covered by Code Care and bills
    nothing; otherwise staff approve or edit it) and work starts only after the customer approves.
    `access_consent` must be true (we may log in and change files). Refused while the account is not in
    good standing or a fix invoice is unpaid (`not_in_good_standing`, `dev_invoice_unpaid`). Requires
    `tickets.reply`.

    Args:
        body (DevRequestCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DevRequest | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
