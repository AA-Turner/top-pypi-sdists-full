from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.hosting_code_answer import HostingCodeAnswer
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/hosting-code",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | HostingCodeAnswer | None:
    if response.status_code == 200:
        response_200 = HostingCodeAnswer.from_dict(response.json())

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
) -> Response[Error | HostingCodeAnswer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | HostingCodeAnswer]:
    """Your personal plugin-licence hosting code — 50% off the first year, if you hold one.

     Everyone who holds a paid licence for one of our WordPress plugins (Page Builder Sandwich, Tranzly,
    Zinn® SEO and the other Zinn® Pro plugins) gets ONE personal code for 50% off the first year of the
    Start or Grow WordPress hosting plan, billed yearly. Renewals are at the normal price. This returns
    the code held by the e-mail address of your account's owner, admin or billing member, or `offer:
    null`.

    The code works only for an account signed in with that same address, once, on a new yearly Start or
    Grow plan, and never together with any other discount on the same line. Requires `billing.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HostingCodeAnswer]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | HostingCodeAnswer | None:
    """Your personal plugin-licence hosting code — 50% off the first year, if you hold one.

     Everyone who holds a paid licence for one of our WordPress plugins (Page Builder Sandwich, Tranzly,
    Zinn® SEO and the other Zinn® Pro plugins) gets ONE personal code for 50% off the first year of the
    Start or Grow WordPress hosting plan, billed yearly. Renewals are at the normal price. This returns
    the code held by the e-mail address of your account's owner, admin or billing member, or `offer:
    null`.

    The code works only for an account signed in with that same address, once, on a new yearly Start or
    Grow plan, and never together with any other discount on the same line. Requires `billing.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HostingCodeAnswer
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | HostingCodeAnswer]:
    """Your personal plugin-licence hosting code — 50% off the first year, if you hold one.

     Everyone who holds a paid licence for one of our WordPress plugins (Page Builder Sandwich, Tranzly,
    Zinn® SEO and the other Zinn® Pro plugins) gets ONE personal code for 50% off the first year of the
    Start or Grow WordPress hosting plan, billed yearly. Renewals are at the normal price. This returns
    the code held by the e-mail address of your account's owner, admin or billing member, or `offer:
    null`.

    The code works only for an account signed in with that same address, once, on a new yearly Start or
    Grow plan, and never together with any other discount on the same line. Requires `billing.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HostingCodeAnswer]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | HostingCodeAnswer | None:
    """Your personal plugin-licence hosting code — 50% off the first year, if you hold one.

     Everyone who holds a paid licence for one of our WordPress plugins (Page Builder Sandwich, Tranzly,
    Zinn® SEO and the other Zinn® Pro plugins) gets ONE personal code for 50% off the first year of the
    Start or Grow WordPress hosting plan, billed yearly. Renewals are at the normal price. This returns
    the code held by the e-mail address of your account's owner, admin or billing member, or `offer:
    null`.

    The code works only for an account signed in with that same address, once, on a new yearly Start or
    Grow plan, and never together with any other discount on the same line. Requires `billing.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HostingCodeAnswer
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
