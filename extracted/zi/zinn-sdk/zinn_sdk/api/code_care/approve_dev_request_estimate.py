from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dev_request import DevRequest
from ...models.dev_request_approve import DevRequestApprove
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    request_id: UUID,
    *,
    body: DevRequestApprove,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/dev-requests/{request_id}/approve".format(
            request_id=quote(str(request_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DevRequest | Error | None:
    if response.status_code == 200:
        response_200 = DevRequest.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[DevRequest | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    request_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DevRequestApprove,
) -> Response[DevRequest | Error]:
    """Approve the estimate; work may start.

     Reserves the covered time from the allowance of the month it is approved in and commits to the extra
    money shown (billed on completion for the real time, never above the approved estimate).
    `terms_version` must be the current Development services & Code Care terms. Refusals:
    `not_estimated`, `terms_not_accepted`, `split_changed` (the allowance moved; re-read and approve
    again), `dev_invoice_unpaid`, `not_in_good_standing`. Requires `billing.payment.manage`.

    Args:
        request_id (UUID):
        body (DevRequestApprove):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DevRequest | Error]
    """

    kwargs = _get_kwargs(
        request_id=request_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    request_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DevRequestApprove,
) -> DevRequest | Error | None:
    """Approve the estimate; work may start.

     Reserves the covered time from the allowance of the month it is approved in and commits to the extra
    money shown (billed on completion for the real time, never above the approved estimate).
    `terms_version` must be the current Development services & Code Care terms. Refusals:
    `not_estimated`, `terms_not_accepted`, `split_changed` (the allowance moved; re-read and approve
    again), `dev_invoice_unpaid`, `not_in_good_standing`. Requires `billing.payment.manage`.

    Args:
        request_id (UUID):
        body (DevRequestApprove):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DevRequest | Error
    """

    return sync_detailed(
        request_id=request_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    request_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DevRequestApprove,
) -> Response[DevRequest | Error]:
    """Approve the estimate; work may start.

     Reserves the covered time from the allowance of the month it is approved in and commits to the extra
    money shown (billed on completion for the real time, never above the approved estimate).
    `terms_version` must be the current Development services & Code Care terms. Refusals:
    `not_estimated`, `terms_not_accepted`, `split_changed` (the allowance moved; re-read and approve
    again), `dev_invoice_unpaid`, `not_in_good_standing`. Requires `billing.payment.manage`.

    Args:
        request_id (UUID):
        body (DevRequestApprove):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DevRequest | Error]
    """

    kwargs = _get_kwargs(
        request_id=request_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    request_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DevRequestApprove,
) -> DevRequest | Error | None:
    """Approve the estimate; work may start.

     Reserves the covered time from the allowance of the month it is approved in and commits to the extra
    money shown (billed on completion for the real time, never above the approved estimate).
    `terms_version` must be the current Development services & Code Care terms. Refusals:
    `not_estimated`, `terms_not_accepted`, `split_changed` (the allowance moved; re-read and approve
    again), `dev_invoice_unpaid`, `not_in_good_standing`. Requires `billing.payment.manage`.

    Args:
        request_id (UUID):
        body (DevRequestApprove):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DevRequest | Error
    """

    return (
        await asyncio_detailed(
            request_id=request_id,
            client=client,
            body=body,
        )
    ).parsed
