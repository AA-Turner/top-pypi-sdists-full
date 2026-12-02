from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_plan_detail import AdminPlanDetail
from ...models.admin_plan_update_request import AdminPlanUpdateRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    code: str,
    *,
    body: AdminPlanUpdateRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/plans/{code}".format(
            code=quote(str(code), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPlanDetail | Error | None:
    if response.status_code == 200:
        response_200 = AdminPlanDetail.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminPlanDetail | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPlanUpdateRequest,
) -> Response[AdminPlanDetail | Error]:
    """Rename, hide or reorder a plan (staff, audit-logged).

     Changes a plan's mutable metadata only. What the plan *allows* lives on an immutable version, so it
    is changed with `revisePlan` instead. Audit-logged with the before and after. Requires staff +
    `plans.edit`.

    Args:
        code (str):
        body (AdminPlanUpdateRequest): A plan's mutable metadata. Deliberately NOT the
            entitlements: those live on an immutable version, so changing them is `revisePlan` rather
            than another field here. At least one of `name`/`is_active`/`sort_order`/`recommended` is
            required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPlanDetail | Error]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPlanUpdateRequest,
) -> AdminPlanDetail | Error | None:
    """Rename, hide or reorder a plan (staff, audit-logged).

     Changes a plan's mutable metadata only. What the plan *allows* lives on an immutable version, so it
    is changed with `revisePlan` instead. Audit-logged with the before and after. Requires staff +
    `plans.edit`.

    Args:
        code (str):
        body (AdminPlanUpdateRequest): A plan's mutable metadata. Deliberately NOT the
            entitlements: those live on an immutable version, so changing them is `revisePlan` rather
            than another field here. At least one of `name`/`is_active`/`sort_order`/`recommended` is
            required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPlanDetail | Error
    """

    return sync_detailed(
        code=code,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPlanUpdateRequest,
) -> Response[AdminPlanDetail | Error]:
    """Rename, hide or reorder a plan (staff, audit-logged).

     Changes a plan's mutable metadata only. What the plan *allows* lives on an immutable version, so it
    is changed with `revisePlan` instead. Audit-logged with the before and after. Requires staff +
    `plans.edit`.

    Args:
        code (str):
        body (AdminPlanUpdateRequest): A plan's mutable metadata. Deliberately NOT the
            entitlements: those live on an immutable version, so changing them is `revisePlan` rather
            than another field here. At least one of `name`/`is_active`/`sort_order`/`recommended` is
            required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPlanDetail | Error]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPlanUpdateRequest,
) -> AdminPlanDetail | Error | None:
    """Rename, hide or reorder a plan (staff, audit-logged).

     Changes a plan's mutable metadata only. What the plan *allows* lives on an immutable version, so it
    is changed with `revisePlan` instead. Audit-logged with the before and after. Requires staff +
    `plans.edit`.

    Args:
        code (str):
        body (AdminPlanUpdateRequest): A plan's mutable metadata. Deliberately NOT the
            entitlements: those live on an immutable version, so changing them is `revisePlan` rather
            than another field here. At least one of `name`/`is_active`/`sort_order`/`recommended` is
            required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPlanDetail | Error
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
            body=body,
        )
    ).parsed
