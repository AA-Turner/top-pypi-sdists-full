from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_group import SiteGroup
from ...models.site_group_create import SiteGroupCreate
from ...types import Response


def _get_kwargs(
    *,
    body: SiteGroupCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/site-groups",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteGroup | None:
    if response.status_code == 201:
        response_201 = SiteGroup.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteGroup]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteGroupCreate,
) -> Response[Error | SiteGroup]:
    """Create a site group.

     Gated on `sites.groups.manage` in addition to `sites.view`. Refused with 422 when the organisation's
    plan does not sell `site_groups`, when the name is blank or already taken (case-insensitively, per
    organisation), or when the organisation already holds the maximum number of groups.

    Args:
        body (SiteGroupCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteGroup]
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
    body: SiteGroupCreate,
) -> Error | SiteGroup | None:
    """Create a site group.

     Gated on `sites.groups.manage` in addition to `sites.view`. Refused with 422 when the organisation's
    plan does not sell `site_groups`, when the name is blank or already taken (case-insensitively, per
    organisation), or when the organisation already holds the maximum number of groups.

    Args:
        body (SiteGroupCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteGroup
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteGroupCreate,
) -> Response[Error | SiteGroup]:
    """Create a site group.

     Gated on `sites.groups.manage` in addition to `sites.view`. Refused with 422 when the organisation's
    plan does not sell `site_groups`, when the name is blank or already taken (case-insensitively, per
    organisation), or when the organisation already holds the maximum number of groups.

    Args:
        body (SiteGroupCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteGroup]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SiteGroupCreate,
) -> Error | SiteGroup | None:
    """Create a site group.

     Gated on `sites.groups.manage` in addition to `sites.view`. Refused with 422 when the organisation's
    plan does not sell `site_groups`, when the name is blank or already taken (case-insensitively, per
    organisation), or when the organisation already holds the maximum number of groups.

    Args:
        body (SiteGroupCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteGroup
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
