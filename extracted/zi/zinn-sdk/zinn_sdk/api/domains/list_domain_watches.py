from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_watch_page import DomainWatchPage
from ...models.error import Error
from ...models.list_domain_watches_source import ListDomainWatchesSource
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    source: ListDomainWatchesSource | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_source: str | Unset = UNSET
    if not isinstance(source, Unset):
        json_source = source.value

    params["source"] = json_source

    json_site_id: str | Unset = UNSET
    if not isinstance(site_id, Unset):
        json_site_id = str(site_id)
    params["site_id"] = json_site_id

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domain-watches",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DomainWatchPage | Error | None:
    if response.status_code == 200:
        response_200 = DomainWatchPage.from_dict(response.json())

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
) -> Response[DomainWatchPage | Error]:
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
    source: ListDomainWatchesSource | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[DomainWatchPage | Error]:
    """The domains this customer is watching — ours, theirs and third parties'.

     The domain monitor (⚖️ owner 2026-08-30). Every domain registered with us and every domain attached
    to hosting with us is on this list automatically; the customer may add any other name they like,
    mute one, or remove it.

    ⛔ **A removed watch is soft-removed and never returned here.** Auto-add runs on every provision, so
    a hard delete would let tomorrow's provision resurrect a domain the customer deliberately took off
    their list — for ever, with no way for them to make it stop.

    `last_checked_at` is when the registry last answered, and it is rendered beside every value on the
    row for a reason: these facts are a snapshot of the outside world and go stale silently (§2.36). A
    tick with no date on it is indistinguishable from a live one.

    `expires_at` and `days_until_expiry` are `null` when the registry did not say — which is a different
    fact from "it expires in a decade" and must not render as one.

    Args:
        org_id (UUID | Unset):
        source (ListDomainWatchesSource | Unset):
        site_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainWatchPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        source=source,
        site_id=site_id,
        limit=limit,
        offset=offset,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    source: ListDomainWatchesSource | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> DomainWatchPage | Error | None:
    """The domains this customer is watching — ours, theirs and third parties'.

     The domain monitor (⚖️ owner 2026-08-30). Every domain registered with us and every domain attached
    to hosting with us is on this list automatically; the customer may add any other name they like,
    mute one, or remove it.

    ⛔ **A removed watch is soft-removed and never returned here.** Auto-add runs on every provision, so
    a hard delete would let tomorrow's provision resurrect a domain the customer deliberately took off
    their list — for ever, with no way for them to make it stop.

    `last_checked_at` is when the registry last answered, and it is rendered beside every value on the
    row for a reason: these facts are a snapshot of the outside world and go stale silently (§2.36). A
    tick with no date on it is indistinguishable from a live one.

    `expires_at` and `days_until_expiry` are `null` when the registry did not say — which is a different
    fact from "it expires in a decade" and must not render as one.

    Args:
        org_id (UUID | Unset):
        source (ListDomainWatchesSource | Unset):
        site_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainWatchPage | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        source=source,
        site_id=site_id,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    source: ListDomainWatchesSource | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[DomainWatchPage | Error]:
    """The domains this customer is watching — ours, theirs and third parties'.

     The domain monitor (⚖️ owner 2026-08-30). Every domain registered with us and every domain attached
    to hosting with us is on this list automatically; the customer may add any other name they like,
    mute one, or remove it.

    ⛔ **A removed watch is soft-removed and never returned here.** Auto-add runs on every provision, so
    a hard delete would let tomorrow's provision resurrect a domain the customer deliberately took off
    their list — for ever, with no way for them to make it stop.

    `last_checked_at` is when the registry last answered, and it is rendered beside every value on the
    row for a reason: these facts are a snapshot of the outside world and go stale silently (§2.36). A
    tick with no date on it is indistinguishable from a live one.

    `expires_at` and `days_until_expiry` are `null` when the registry did not say — which is a different
    fact from "it expires in a decade" and must not render as one.

    Args:
        org_id (UUID | Unset):
        source (ListDomainWatchesSource | Unset):
        site_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainWatchPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        source=source,
        site_id=site_id,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    source: ListDomainWatchesSource | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> DomainWatchPage | Error | None:
    """The domains this customer is watching — ours, theirs and third parties'.

     The domain monitor (⚖️ owner 2026-08-30). Every domain registered with us and every domain attached
    to hosting with us is on this list automatically; the customer may add any other name they like,
    mute one, or remove it.

    ⛔ **A removed watch is soft-removed and never returned here.** Auto-add runs on every provision, so
    a hard delete would let tomorrow's provision resurrect a domain the customer deliberately took off
    their list — for ever, with no way for them to make it stop.

    `last_checked_at` is when the registry last answered, and it is rendered beside every value on the
    row for a reason: these facts are a snapshot of the outside world and go stale silently (§2.36). A
    tick with no date on it is indistinguishable from a live one.

    `expires_at` and `days_until_expiry` are `null` when the registry did not say — which is a different
    fact from "it expires in a decade" and must not render as one.

    Args:
        org_id (UUID | Unset):
        source (ListDomainWatchesSource | Unset):
        site_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainWatchPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            source=source,
            site_id=site_id,
            limit=limit,
            offset=offset,
        )
    ).parsed
