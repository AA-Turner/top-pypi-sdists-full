import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.guest_post_link_report import GuestPostLinkReport
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    page: int | Unset = 1,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_since: str | Unset = UNSET
    if not isinstance(since, Unset):
        json_since = since.isoformat()
    params["since"] = json_since

    json_until: str | Unset = UNSET
    if not isinstance(until, Unset):
        json_until = until.isoformat()
    params["until"] = json_until

    params["page"] = page

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/guest-post-link-report",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GuestPostLinkReport | None:
    if response.status_code == 200:
        response_200 = GuestPostLinkReport.from_dict(response.json())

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
) -> Response[Error | GuestPostLinkReport]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    page: int | Unset = 1,
) -> Response[Error | GuestPostLinkReport]:
    """The agency link report - every guest-post link this organisation bought.

     ANS-132 slice 4. Per paid guest-post order: the site (real domain, DR), price, order state, the page
    carrying the link, the page it points at and the last link check. `summary` totals EVERY matching
    order, `data` is one page. Requires `billing.payment.manage`. `Cache-Control: private, no-store`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        page (int | Unset):  Default: 1.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GuestPostLinkReport]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        page=page,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    page: int | Unset = 1,
) -> Error | GuestPostLinkReport | None:
    """The agency link report - every guest-post link this organisation bought.

     ANS-132 slice 4. Per paid guest-post order: the site (real domain, DR), price, order state, the page
    carrying the link, the page it points at and the last link check. `summary` totals EVERY matching
    order, `data` is one page. Requires `billing.payment.manage`. `Cache-Control: private, no-store`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        page (int | Unset):  Default: 1.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GuestPostLinkReport
    """

    return sync_detailed(
        client=client,
        since=since,
        until=until,
        page=page,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    page: int | Unset = 1,
) -> Response[Error | GuestPostLinkReport]:
    """The agency link report - every guest-post link this organisation bought.

     ANS-132 slice 4. Per paid guest-post order: the site (real domain, DR), price, order state, the page
    carrying the link, the page it points at and the last link check. `summary` totals EVERY matching
    order, `data` is one page. Requires `billing.payment.manage`. `Cache-Control: private, no-store`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        page (int | Unset):  Default: 1.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GuestPostLinkReport]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        page=page,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    page: int | Unset = 1,
) -> Error | GuestPostLinkReport | None:
    """The agency link report - every guest-post link this organisation bought.

     ANS-132 slice 4. Per paid guest-post order: the site (real domain, DR), price, order state, the page
    carrying the link, the page it points at and the last link check. `summary` totals EVERY matching
    order, `data` is one page. Requires `billing.payment.manage`. `Cache-Control: private, no-store`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        page (int | Unset):  Default: 1.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GuestPostLinkReport
    """

    return (
        await asyncio_detailed(
            client=client,
            since=since,
            until=until,
            page=page,
        )
    ).parsed
