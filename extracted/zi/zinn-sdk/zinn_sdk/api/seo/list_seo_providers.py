from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_provider_list import SeoProviderList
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
        "url": "/v1/seo/providers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoProviderList | None:
    if response.status_code == 200:
        response_200 = SeoProviderList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoProviderList]:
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
) -> Response[Error | SeoProviderList]:
    """Which SEO data providers this account can use, and on whose key.

     Every provider you can connect your own key for, whether you have connected one, and whether Zinn®'s
    own data is available to you as an alternative.

    Connecting your own key is free — the checks run against your subscription with that provider, on
    whatever schedule you choose. Where Zinn® holds an account of its own, the `platform_available` flag
    says whether your plan or add-on lets you draw on it.

    `connected` is measured, not merely recorded: a provider is listed as connected only when a working
    client can be built from the stored credential, so a key that has been revoked at the provider stops
    being reported as connected.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoProviderList]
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
) -> Error | SeoProviderList | None:
    """Which SEO data providers this account can use, and on whose key.

     Every provider you can connect your own key for, whether you have connected one, and whether Zinn®'s
    own data is available to you as an alternative.

    Connecting your own key is free — the checks run against your subscription with that provider, on
    whatever schedule you choose. Where Zinn® holds an account of its own, the `platform_available` flag
    says whether your plan or add-on lets you draw on it.

    `connected` is measured, not merely recorded: a provider is listed as connected only when a working
    client can be built from the stored credential, so a key that has been revoked at the provider stops
    being reported as connected.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoProviderList
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SeoProviderList]:
    """Which SEO data providers this account can use, and on whose key.

     Every provider you can connect your own key for, whether you have connected one, and whether Zinn®'s
    own data is available to you as an alternative.

    Connecting your own key is free — the checks run against your subscription with that provider, on
    whatever schedule you choose. Where Zinn® holds an account of its own, the `platform_available` flag
    says whether your plan or add-on lets you draw on it.

    `connected` is measured, not merely recorded: a provider is listed as connected only when a working
    client can be built from the stored credential, so a key that has been revoked at the provider stops
    being reported as connected.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoProviderList]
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
) -> Error | SeoProviderList | None:
    """Which SEO data providers this account can use, and on whose key.

     Every provider you can connect your own key for, whether you have connected one, and whether Zinn®'s
    own data is available to you as an alternative.

    Connecting your own key is free — the checks run against your subscription with that provider, on
    whatever schedule you choose. Where Zinn® holds an account of its own, the `platform_available` flag
    says whether your plan or add-on lets you draw on it.

    `connected` is measured, not merely recorded: a provider is listed as connected only when a working
    client can be built from the stored credential, so a key that has been revoked at the provider stops
    being reported as connected.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoProviderList
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
