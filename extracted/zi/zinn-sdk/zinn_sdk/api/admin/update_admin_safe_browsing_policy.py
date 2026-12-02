from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_safe_browsing_policy_envelope import AdminSafeBrowsingPolicyEnvelope
from ...models.admin_safe_browsing_policy_update import AdminSafeBrowsingPolicyUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdminSafeBrowsingPolicyUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/abuse-guard/safe-browsing-policy",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminSafeBrowsingPolicyEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminSafeBrowsingPolicyEnvelope.from_dict(response.json())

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
) -> Response[AdminSafeBrowsingPolicyEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminSafeBrowsingPolicyUpdate,
) -> Response[AdminSafeBrowsingPolicyEnvelope | Error]:
    """Change the Safe Browsing / Web Risk watch policy (staff, audit-logged).

     Requires `abuse.manage`. Send only the fields to change; the audit row records each changed field's
    before and after. `422` when nothing is sent or a value is out of bounds (the schedule fires every
    15 minutes, so the apex interval is at least 15).

    Args:
        body (AdminSafeBrowsingPolicyUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSafeBrowsingPolicyEnvelope | Error]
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
    body: AdminSafeBrowsingPolicyUpdate,
) -> AdminSafeBrowsingPolicyEnvelope | Error | None:
    """Change the Safe Browsing / Web Risk watch policy (staff, audit-logged).

     Requires `abuse.manage`. Send only the fields to change; the audit row records each changed field's
    before and after. `422` when nothing is sent or a value is out of bounds (the schedule fires every
    15 minutes, so the apex interval is at least 15).

    Args:
        body (AdminSafeBrowsingPolicyUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSafeBrowsingPolicyEnvelope | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminSafeBrowsingPolicyUpdate,
) -> Response[AdminSafeBrowsingPolicyEnvelope | Error]:
    """Change the Safe Browsing / Web Risk watch policy (staff, audit-logged).

     Requires `abuse.manage`. Send only the fields to change; the audit row records each changed field's
    before and after. `422` when nothing is sent or a value is out of bounds (the schedule fires every
    15 minutes, so the apex interval is at least 15).

    Args:
        body (AdminSafeBrowsingPolicyUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSafeBrowsingPolicyEnvelope | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminSafeBrowsingPolicyUpdate,
) -> AdminSafeBrowsingPolicyEnvelope | Error | None:
    """Change the Safe Browsing / Web Risk watch policy (staff, audit-logged).

     Requires `abuse.manage`. Send only the fields to change; the audit row records each changed field's
    before and after. `422` when nothing is sent or a value is out of bounds (the schedule fires every
    15 minutes, so the apex interval is at least 15).

    Args:
        body (AdminSafeBrowsingPolicyUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSafeBrowsingPolicyEnvelope | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
