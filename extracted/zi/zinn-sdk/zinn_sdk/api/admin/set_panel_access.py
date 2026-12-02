from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.panel_access import PanelAccess
from ...types import Response


def _get_kwargs(
    *,
    body: PanelAccess,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/infra/panel-access",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PanelAccess | None:
    if response.status_code == 200:
        response_200 = PanelAccess.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | PanelAccess]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PanelAccess,
) -> Response[Error | PanelAccess]:
    """Replace the ops-panel access policy (staff, audit-logged).

     Replaces the whole policy. At least one email or group must remain — an empty identity list is
    refused with a `422`, because it would either lock every operator out or silently degrade the door
    to IP-only. The policy is enforced immediately on every panel-link mint and is the desired state
    Cloudflare Access is reconciled to. Requires staff + `fleet.panel_access.manage`.

    Args:
        body (PanelAccess): Who may reach the server ops panels. Identity-first — at least one
            email or group must remain; the CIDR list is an optional extra network restriction on top.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PanelAccess]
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
    body: PanelAccess,
) -> Error | PanelAccess | None:
    """Replace the ops-panel access policy (staff, audit-logged).

     Replaces the whole policy. At least one email or group must remain — an empty identity list is
    refused with a `422`, because it would either lock every operator out or silently degrade the door
    to IP-only. The policy is enforced immediately on every panel-link mint and is the desired state
    Cloudflare Access is reconciled to. Requires staff + `fleet.panel_access.manage`.

    Args:
        body (PanelAccess): Who may reach the server ops panels. Identity-first — at least one
            email or group must remain; the CIDR list is an optional extra network restriction on top.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PanelAccess
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PanelAccess,
) -> Response[Error | PanelAccess]:
    """Replace the ops-panel access policy (staff, audit-logged).

     Replaces the whole policy. At least one email or group must remain — an empty identity list is
    refused with a `422`, because it would either lock every operator out or silently degrade the door
    to IP-only. The policy is enforced immediately on every panel-link mint and is the desired state
    Cloudflare Access is reconciled to. Requires staff + `fleet.panel_access.manage`.

    Args:
        body (PanelAccess): Who may reach the server ops panels. Identity-first — at least one
            email or group must remain; the CIDR list is an optional extra network restriction on top.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PanelAccess]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PanelAccess,
) -> Error | PanelAccess | None:
    """Replace the ops-panel access policy (staff, audit-logged).

     Replaces the whole policy. At least one email or group must remain — an empty identity list is
    refused with a `422`, because it would either lock every operator out or silently degrade the door
    to IP-only. The policy is enforced immediately on every panel-link mint and is the desired state
    Cloudflare Access is reconciled to. Requires staff + `fleet.panel_access.manage`.

    Args:
        body (PanelAccess): Who may reach the server ops panels. Identity-first — at least one
            email or group must remain; the CIDR list is an optional extra network restriction on top.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PanelAccess
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
