from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.panel_access_group_list import PanelAccessGroupList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/panel-access/groups",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PanelAccessGroupList | None:
    if response.status_code == 200:
        response_200 = PanelAccessGroupList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PanelAccessGroupList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PanelAccessGroupList]:
    """The identity-provider groups a panel-access policy may name (staff).

     The realm's groups, read live from Keycloak and flattened (sub-groups included), so
    `PanelAccess.allowed_groups` is a picker rather than free text. `path` (`/staff/billing-finance`) is
    the value to store — it is what the identity provider matches on and it survives a realm rebuild,
    unlike the opaque `id`.

    Read-only: creating groups and assigning members stays in the identity provider. An unconfigured or
    unreachable Keycloak is a `503`, never an empty list — `{data: []}` would be indistinguishable from
    a realm with no groups. Requires staff + `fleet.panel_access.manage`, the same authority that sets
    the policy.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PanelAccessGroupList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PanelAccessGroupList | None:
    """The identity-provider groups a panel-access policy may name (staff).

     The realm's groups, read live from Keycloak and flattened (sub-groups included), so
    `PanelAccess.allowed_groups` is a picker rather than free text. `path` (`/staff/billing-finance`) is
    the value to store — it is what the identity provider matches on and it survives a realm rebuild,
    unlike the opaque `id`.

    Read-only: creating groups and assigning members stays in the identity provider. An unconfigured or
    unreachable Keycloak is a `503`, never an empty list — `{data: []}` would be indistinguishable from
    a realm with no groups. Requires staff + `fleet.panel_access.manage`, the same authority that sets
    the policy.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PanelAccessGroupList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PanelAccessGroupList]:
    """The identity-provider groups a panel-access policy may name (staff).

     The realm's groups, read live from Keycloak and flattened (sub-groups included), so
    `PanelAccess.allowed_groups` is a picker rather than free text. `path` (`/staff/billing-finance`) is
    the value to store — it is what the identity provider matches on and it survives a realm rebuild,
    unlike the opaque `id`.

    Read-only: creating groups and assigning members stays in the identity provider. An unconfigured or
    unreachable Keycloak is a `503`, never an empty list — `{data: []}` would be indistinguishable from
    a realm with no groups. Requires staff + `fleet.panel_access.manage`, the same authority that sets
    the policy.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PanelAccessGroupList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PanelAccessGroupList | None:
    """The identity-provider groups a panel-access policy may name (staff).

     The realm's groups, read live from Keycloak and flattened (sub-groups included), so
    `PanelAccess.allowed_groups` is a picker rather than free text. `path` (`/staff/billing-finance`) is
    the value to store — it is what the identity provider matches on and it survives a realm rebuild,
    unlike the opaque `id`.

    Read-only: creating groups and assigning members stays in the identity provider. An unconfigured or
    unreachable Keycloak is a `503`, never an empty list — `{data: []}` would be indistinguishable from
    a realm with no groups. Requires staff + `fleet.panel_access.manage`, the same authority that sets
    the policy.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PanelAccessGroupList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
