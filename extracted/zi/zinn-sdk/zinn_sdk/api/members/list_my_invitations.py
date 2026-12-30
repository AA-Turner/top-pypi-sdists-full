from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.invitation_page import InvitationPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/members/invitations/mine",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | InvitationPage | None:
    if response.status_code == 200:
        response_200 = InvitationPage.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | InvitationPage]:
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
) -> Response[Error | InvitationPage]:
    """List the caller's own pending invitations.

     The pending invitations addressed to the **caller's verified email**, across every organization. Any
    authenticated user may read their own invitations — no per-org permission is required (you are not
    yet a member of the inviting org). An API-key principal has no inbox and receives an empty list.
    With a sign-in from a reseller's panel, only open invitations from that panel's own organizations
    are listed, and a person who is not a member there yet needs a sign-in from the last 15 minutes
    (`403 STEP_UP_REQUIRED` otherwise).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InvitationPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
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
) -> Error | InvitationPage | None:
    """List the caller's own pending invitations.

     The pending invitations addressed to the **caller's verified email**, across every organization. Any
    authenticated user may read their own invitations — no per-org permission is required (you are not
    yet a member of the inviting org). An API-key principal has no inbox and receives an empty list.
    With a sign-in from a reseller's panel, only open invitations from that panel's own organizations
    are listed, and a person who is not a member there yet needs a sign-in from the last 15 minutes
    (`403 STEP_UP_REQUIRED` otherwise).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InvitationPage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | InvitationPage]:
    """List the caller's own pending invitations.

     The pending invitations addressed to the **caller's verified email**, across every organization. Any
    authenticated user may read their own invitations — no per-org permission is required (you are not
    yet a member of the inviting org). An API-key principal has no inbox and receives an empty list.
    With a sign-in from a reseller's panel, only open invitations from that panel's own organizations
    are listed, and a person who is not a member there yet needs a sign-in from the last 15 minutes
    (`403 STEP_UP_REQUIRED` otherwise).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InvitationPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | InvitationPage | None:
    """List the caller's own pending invitations.

     The pending invitations addressed to the **caller's verified email**, across every organization. Any
    authenticated user may read their own invitations — no per-org permission is required (you are not
    yet a member of the inviting org). An API-key principal has no inbox and receives an empty list.
    With a sign-in from a reseller's panel, only open invitations from that panel's own organizations
    are listed, and a person who is not a member there yet needs a sign-in from the last 15 minutes
    (`403 STEP_UP_REQUIRED` otherwise).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InvitationPage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
