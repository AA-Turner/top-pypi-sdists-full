from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_service_page import ResellerServicePage
from ...models.site_status import SiteStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    client_org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    q: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_client_org_id: str | Unset = UNSET
    if not isinstance(client_org_id, Unset):
        json_client_org_id = str(client_org_id)
    params["client_org_id"] = json_client_org_id

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["q"] = q

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/reseller/services",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerServicePage | None:
    if response.status_code == 200:
        response_200 = ResellerServicePage.from_dict(response.json())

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
) -> Response[Error | ResellerServicePage]:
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
    org_id: UUID | Unset = UNSET,
    client_org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[Error | ResellerServicePage]:
    """Everything you have provisioned for your clients.

     One row per site across your client subtree — the client organization it belongs to, its plan, its
    lifecycle status, its disk and bandwidth usage, and the price *you* charge for it. This is the
    endpoint a billing panel polls to keep its own records in step with ours, and it is the answer to
    "what have I actually sold". Cursor-paginated. Requires `reseller.view`.

    Sites in your OWN organization are excluded: this surface is about what you resell, and mixing your
    own estate into it would make a billing panel invoice you for your own sites.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        client_org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (SiteStatus | Unset): A site's lifecycle state (docs/04 §3). A newly created site
            is `pending` until the provisioning workflow picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs (docs/12 §6, #558)
            — states a site is put into because of a signal about it, rather than points in its own
            lifecycle. A `restricted` site **is still serving**: it has lost outbound mail, cron and
            every state-changing HTTP method (so writes, logins and checkout are refused), which is
            the rung a compromised site is put on while its owner cleans it. A `quarantined` site is
            offline **and** execution-disabled, with its files held as evidence — used for a confirmed
            compromise, and reached immediately for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: docs/12
            §6 reverses quarantine after "cleanup **and review**", and the next clean scan completes
            the promotion.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerServicePage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        client_org_id=client_org_id,
        status=status,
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
    org_id: UUID | Unset = UNSET,
    client_org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Error | ResellerServicePage | None:
    """Everything you have provisioned for your clients.

     One row per site across your client subtree — the client organization it belongs to, its plan, its
    lifecycle status, its disk and bandwidth usage, and the price *you* charge for it. This is the
    endpoint a billing panel polls to keep its own records in step with ours, and it is the answer to
    "what have I actually sold". Cursor-paginated. Requires `reseller.view`.

    Sites in your OWN organization are excluded: this surface is about what you resell, and mixing your
    own estate into it would make a billing panel invoice you for your own sites.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        client_org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (SiteStatus | Unset): A site's lifecycle state (docs/04 §3). A newly created site
            is `pending` until the provisioning workflow picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs (docs/12 §6, #558)
            — states a site is put into because of a signal about it, rather than points in its own
            lifecycle. A `restricted` site **is still serving**: it has lost outbound mail, cron and
            every state-changing HTTP method (so writes, logins and checkout are refused), which is
            the rung a compromised site is put on while its owner cleans it. A `quarantined` site is
            offline **and** execution-disabled, with its files held as evidence — used for a confirmed
            compromise, and reached immediately for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: docs/12
            §6 reverses quarantine after "cleanup **and review**", and the next clean scan completes
            the promotion.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerServicePage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        client_org_id=client_org_id,
        status=status,
        q=q,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    client_org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[Error | ResellerServicePage]:
    """Everything you have provisioned for your clients.

     One row per site across your client subtree — the client organization it belongs to, its plan, its
    lifecycle status, its disk and bandwidth usage, and the price *you* charge for it. This is the
    endpoint a billing panel polls to keep its own records in step with ours, and it is the answer to
    "what have I actually sold". Cursor-paginated. Requires `reseller.view`.

    Sites in your OWN organization are excluded: this surface is about what you resell, and mixing your
    own estate into it would make a billing panel invoice you for your own sites.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        client_org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (SiteStatus | Unset): A site's lifecycle state (docs/04 §3). A newly created site
            is `pending` until the provisioning workflow picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs (docs/12 §6, #558)
            — states a site is put into because of a signal about it, rather than points in its own
            lifecycle. A `restricted` site **is still serving**: it has lost outbound mail, cron and
            every state-changing HTTP method (so writes, logins and checkout are refused), which is
            the rung a compromised site is put on while its owner cleans it. A `quarantined` site is
            offline **and** execution-disabled, with its files held as evidence — used for a confirmed
            compromise, and reached immediately for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: docs/12
            §6 reverses quarantine after "cleanup **and review**", and the next clean scan completes
            the promotion.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerServicePage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        client_org_id=client_org_id,
        status=status,
        q=q,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    client_org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Error | ResellerServicePage | None:
    """Everything you have provisioned for your clients.

     One row per site across your client subtree — the client organization it belongs to, its plan, its
    lifecycle status, its disk and bandwidth usage, and the price *you* charge for it. This is the
    endpoint a billing panel polls to keep its own records in step with ours, and it is the answer to
    "what have I actually sold". Cursor-paginated. Requires `reseller.view`.

    Sites in your OWN organization are excluded: this surface is about what you resell, and mixing your
    own estate into it would make a billing panel invoice you for your own sites.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        client_org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (SiteStatus | Unset): A site's lifecycle state (docs/04 §3). A newly created site
            is `pending` until the provisioning workflow picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs (docs/12 §6, #558)
            — states a site is put into because of a signal about it, rather than points in its own
            lifecycle. A `restricted` site **is still serving**: it has lost outbound mail, cron and
            every state-changing HTTP method (so writes, logins and checkout are refused), which is
            the rung a compromised site is put on while its owner cleans it. A `quarantined` site is
            offline **and** execution-disabled, with its files held as evidence — used for a confirmed
            compromise, and reached immediately for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: docs/12
            §6 reverses quarantine after "cleanup **and review**", and the next clean scan completes
            the promotion.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerServicePage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            org_id=org_id,
            client_org_id=client_org_id,
            status=status,
            q=q,
        )
    ).parsed
