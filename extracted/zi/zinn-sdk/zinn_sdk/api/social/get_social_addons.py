from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_addons import SocialAddons
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/social/add-ons",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SocialAddons | None:
    if response.status_code == 200:
        response_200 = SocialAddons.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SocialAddons]:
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
    currency: str | Unset = UNSET,
) -> Response[Error | SocialAddons]:
    """The Zinn® Social add-ons an org holds and may buy, with its limits.

     Limits for channels, users and client workspaces (plan base, added by live add-ons, total, in use;
    `-1` is unlimited), the three add-ons on sale (+10 channels, +1 user, +5 client workspaces, each
    monthly and stackable) priced in `currency`, and the add-ons the org holds. Add-ons add to a paid
    plan the org holds itself; client workspaces add to Agency only. Buy one with `POST
    /v1/extras/{code}/purchase`.

    Args:
        org_id (UUID | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialAddons]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Error | SocialAddons | None:
    """The Zinn® Social add-ons an org holds and may buy, with its limits.

     Limits for channels, users and client workspaces (plan base, added by live add-ons, total, in use;
    `-1` is unlimited), the three add-ons on sale (+10 channels, +1 user, +5 client workspaces, each
    monthly and stackable) priced in `currency`, and the add-ons the org holds. Add-ons add to a paid
    plan the org holds itself; client workspaces add to Agency only. Buy one with `POST
    /v1/extras/{code}/purchase`.

    Args:
        org_id (UUID | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialAddons
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[Error | SocialAddons]:
    """The Zinn® Social add-ons an org holds and may buy, with its limits.

     Limits for channels, users and client workspaces (plan base, added by live add-ons, total, in use;
    `-1` is unlimited), the three add-ons on sale (+10 channels, +1 user, +5 client workspaces, each
    monthly and stackable) priced in `currency`, and the add-ons the org holds. Add-ons add to a paid
    plan the org holds itself; client workspaces add to Agency only. Buy one with `POST
    /v1/extras/{code}/purchase`.

    Args:
        org_id (UUID | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialAddons]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Error | SocialAddons | None:
    """The Zinn® Social add-ons an org holds and may buy, with its limits.

     Limits for channels, users and client workspaces (plan base, added by live add-ons, total, in use;
    `-1` is unlimited), the three add-ons on sale (+10 channels, +1 user, +5 client workspaces, each
    monthly and stackable) priced in `currency`, and the add-ons the org holds. Add-ons add to a paid
    plan the org holds itself; client workspaces add to Agency only. Buy one with `POST
    /v1/extras/{code}/purchase`.

    Args:
        org_id (UUID | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialAddons
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            currency=currency,
        )
    ).parsed
