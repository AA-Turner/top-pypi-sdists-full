from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_quota_apply_to_existing_request import AdminQuotaApplyToExistingRequest
from ...models.admin_quota_apply_to_existing_result import AdminQuotaApplyToExistingResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdminQuotaApplyToExistingRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/quota-defaults/apply-to-existing",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminQuotaApplyToExistingResult | Error | None:
    if response.status_code == 200:
        response_200 = AdminQuotaApplyToExistingResult.from_dict(response.json())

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
) -> Response[AdminQuotaApplyToExistingResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminQuotaApplyToExistingRequest,
) -> Response[AdminQuotaApplyToExistingResult | Error]:
    """Push a line's current default onto the sites that already exist.

     The "update all" half of the owner's ruling, as an explicit action with an audit row.

    ⛔ Only sites still carrying the default are moved. A site whose allowance came from a **purchase**
    keeps what the customer paid for — resetting it would be a refund performed by a maintenance action.

    Args:
        body (AdminQuotaApplyToExistingRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminQuotaApplyToExistingResult | Error]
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
    body: AdminQuotaApplyToExistingRequest,
) -> AdminQuotaApplyToExistingResult | Error | None:
    """Push a line's current default onto the sites that already exist.

     The "update all" half of the owner's ruling, as an explicit action with an audit row.

    ⛔ Only sites still carrying the default are moved. A site whose allowance came from a **purchase**
    keeps what the customer paid for — resetting it would be a refund performed by a maintenance action.

    Args:
        body (AdminQuotaApplyToExistingRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminQuotaApplyToExistingResult | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminQuotaApplyToExistingRequest,
) -> Response[AdminQuotaApplyToExistingResult | Error]:
    """Push a line's current default onto the sites that already exist.

     The "update all" half of the owner's ruling, as an explicit action with an audit row.

    ⛔ Only sites still carrying the default are moved. A site whose allowance came from a **purchase**
    keeps what the customer paid for — resetting it would be a refund performed by a maintenance action.

    Args:
        body (AdminQuotaApplyToExistingRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminQuotaApplyToExistingResult | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminQuotaApplyToExistingRequest,
) -> AdminQuotaApplyToExistingResult | Error | None:
    """Push a line's current default onto the sites that already exist.

     The "update all" half of the owner's ruling, as an explicit action with an audit row.

    ⛔ Only sites still carrying the default are moved. A site whose allowance came from a **purchase**
    keeps what the customer paid for — resetting it would be a refund performed by a maintenance action.

    Args:
        body (AdminQuotaApplyToExistingRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminQuotaApplyToExistingResult | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
