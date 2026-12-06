from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.org_type import OrgType
from ...models.organization_page import OrganizationPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    type_: OrgType | Unset = UNSET,
    q: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_type_: str | Unset = UNSET
    if not isinstance(type_, Unset):
        json_type_ = type_.value

    params["type"] = json_type_

    params["q"] = q

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/orgs",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OrganizationPage | None:
    if response.status_code == 200:
        response_200 = OrganizationPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | OrganizationPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    type_: OrgType | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[Error | OrganizationPage]:
    """List organizations in scope.

     Lists the organizations the principal can access, walking the tenancy tree. Cursor-paginated. RLS
    guarantees no organization outside the principal's subtree is ever returned. A signed-in person who
    can read no organization — an invitee who has not accepted yet — receives an empty list, never a
    403.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        type_ (OrgType | Unset): Organization type in the tenancy tree.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrganizationPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        type_=type_,
        q=q,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    type_: OrgType | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Error | OrganizationPage | None:
    """List organizations in scope.

     Lists the organizations the principal can access, walking the tenancy tree. Cursor-paginated. RLS
    guarantees no organization outside the principal's subtree is ever returned. A signed-in person who
    can read no organization — an invitee who has not accepted yet — receives an empty list, never a
    403.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        type_ (OrgType | Unset): Organization type in the tenancy tree.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrganizationPage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        type_=type_,
        q=q,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    type_: OrgType | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[Error | OrganizationPage]:
    """List organizations in scope.

     Lists the organizations the principal can access, walking the tenancy tree. Cursor-paginated. RLS
    guarantees no organization outside the principal's subtree is ever returned. A signed-in person who
    can read no organization — an invitee who has not accepted yet — receives an empty list, never a
    403.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        type_ (OrgType | Unset): Organization type in the tenancy tree.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrganizationPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        type_=type_,
        q=q,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    type_: OrgType | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Error | OrganizationPage | None:
    """List organizations in scope.

     Lists the organizations the principal can access, walking the tenancy tree. Cursor-paginated. RLS
    guarantees no organization outside the principal's subtree is ever returned. A signed-in person who
    can read no organization — an invitee who has not accepted yet — receives an empty list, never a
    403.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        type_ (OrgType | Unset): Organization type in the tenancy tree.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrganizationPage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            type_=type_,
            q=q,
        )
    ).parsed
