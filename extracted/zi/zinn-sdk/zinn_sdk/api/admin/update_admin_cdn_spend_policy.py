from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_cdn_spend_policy_envelope import AdminCdnSpendPolicyEnvelope
from ...models.admin_cdn_spend_policy_update import AdminCdnSpendPolicyUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdminCdnSpendPolicyUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/cdn-spend/policy",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminCdnSpendPolicyEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminCdnSpendPolicyEnvelope.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminCdnSpendPolicyEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminCdnSpendPolicyUpdate,
) -> Response[AdminCdnSpendPolicyEnvelope | Error]:
    """Switch the CDN cost cap between observe and enforce, or change the default cap (staff, audit-
    logged).

     Requires `billing.entitlement.manage`. Send only the fields to change; the audit row
    (`cdn_spend.policy`) records each field's before and after. `422` when nothing is sent.

    Args:
        body (AdminCdnSpendPolicyUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCdnSpendPolicyEnvelope | Error]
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
    body: AdminCdnSpendPolicyUpdate,
) -> AdminCdnSpendPolicyEnvelope | Error | None:
    """Switch the CDN cost cap between observe and enforce, or change the default cap (staff, audit-
    logged).

     Requires `billing.entitlement.manage`. Send only the fields to change; the audit row
    (`cdn_spend.policy`) records each field's before and after. `422` when nothing is sent.

    Args:
        body (AdminCdnSpendPolicyUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCdnSpendPolicyEnvelope | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminCdnSpendPolicyUpdate,
) -> Response[AdminCdnSpendPolicyEnvelope | Error]:
    """Switch the CDN cost cap between observe and enforce, or change the default cap (staff, audit-
    logged).

     Requires `billing.entitlement.manage`. Send only the fields to change; the audit row
    (`cdn_spend.policy`) records each field's before and after. `422` when nothing is sent.

    Args:
        body (AdminCdnSpendPolicyUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCdnSpendPolicyEnvelope | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminCdnSpendPolicyUpdate,
) -> AdminCdnSpendPolicyEnvelope | Error | None:
    """Switch the CDN cost cap between observe and enforce, or change the default cap (staff, audit-
    logged).

     Requires `billing.entitlement.manage`. Send only the fields to change; the audit row
    (`cdn_spend.policy`) records each field's before and after. `422` when nothing is sent.

    Args:
        body (AdminCdnSpendPolicyUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCdnSpendPolicyEnvelope | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
