from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_plugin_affiliates import ResellerPluginAffiliates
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
        "url": "/v1/reseller/plugin-affiliates",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerPluginAffiliates | None:
    if response.status_code == 200:
        response_200 = ResellerPluginAffiliates.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ResellerPluginAffiliates]:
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
) -> Response[Error | ResellerPluginAffiliates]:
    """The Pro-plugin affiliate programmes a reseller can earn commission from.

     Every active, visible Freemius affiliation programme across our Pro plugins, with the commission
    Freemius holds today (never a typed figure) and where to apply. Licences sold through these
    programmes are sold under the Zinn® brand; the reseller earns the commission (owner ruling
    2026-11-13, "A: affiliate link"). `complete` is false only when Freemius was asked and could not
    answer, so a short list is never read as "none". A product Freemius says has no programme is in
    `without_programme`; one that cannot be checked (no key pair, e.g. a bundle) is in `skipped` with
    its reason. Neither makes the list incomplete. Cached for an hour. 404 when the org has no reseller
    programme. Requires `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerPluginAffiliates]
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
) -> Error | ResellerPluginAffiliates | None:
    """The Pro-plugin affiliate programmes a reseller can earn commission from.

     Every active, visible Freemius affiliation programme across our Pro plugins, with the commission
    Freemius holds today (never a typed figure) and where to apply. Licences sold through these
    programmes are sold under the Zinn® brand; the reseller earns the commission (owner ruling
    2026-11-13, "A: affiliate link"). `complete` is false only when Freemius was asked and could not
    answer, so a short list is never read as "none". A product Freemius says has no programme is in
    `without_programme`; one that cannot be checked (no key pair, e.g. a bundle) is in `skipped` with
    its reason. Neither makes the list incomplete. Cached for an hour. 404 when the org has no reseller
    programme. Requires `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerPluginAffiliates
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerPluginAffiliates]:
    """The Pro-plugin affiliate programmes a reseller can earn commission from.

     Every active, visible Freemius affiliation programme across our Pro plugins, with the commission
    Freemius holds today (never a typed figure) and where to apply. Licences sold through these
    programmes are sold under the Zinn® brand; the reseller earns the commission (owner ruling
    2026-11-13, "A: affiliate link"). `complete` is false only when Freemius was asked and could not
    answer, so a short list is never read as "none". A product Freemius says has no programme is in
    `without_programme`; one that cannot be checked (no key pair, e.g. a bundle) is in `skipped` with
    its reason. Neither makes the list incomplete. Cached for an hour. 404 when the org has no reseller
    programme. Requires `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerPluginAffiliates]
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
) -> Error | ResellerPluginAffiliates | None:
    """The Pro-plugin affiliate programmes a reseller can earn commission from.

     Every active, visible Freemius affiliation programme across our Pro plugins, with the commission
    Freemius holds today (never a typed figure) and where to apply. Licences sold through these
    programmes are sold under the Zinn® brand; the reseller earns the commission (owner ruling
    2026-11-13, "A: affiliate link"). `complete` is false only when Freemius was asked and could not
    answer, so a short list is never read as "none". A product Freemius says has no programme is in
    `without_programme`; one that cannot be checked (no key pair, e.g. a bundle) is in `skipped` with
    its reason. Neither makes the list incomplete. Cached for an hour. 404 when the org has no reseller
    programme. Requires `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerPluginAffiliates
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
