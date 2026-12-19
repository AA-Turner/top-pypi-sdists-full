from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_site_slow_requests_response_200 import ListSiteSlowRequestsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    limit: int | Unset = 20,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/performance/slow-requests".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListSiteSlowRequestsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListSiteSlowRequestsResponse200.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListSiteSlowRequestsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 20,
) -> Response[Error | ListSiteSlowRequestsResponse200]:
    """List the slowest traced requests for a site.

     Real requests this site served, slowest first, measured on the machine by CloudLinux X-Ray. Each row
    carries how long the request took, how much of that time the account spent **stopped at its resource
    ceiling**, and why the request could not be served from the page cache.

    ⭐ `throttled_ms` is reported separately from `duration_ms` on purpose: it is the number that turns
    *"the site is slow"* into *"the plan is too small"*, and folding it into the total hides the one
    thing the customer can act on.

    ⛔ **An empty list is a `200`.** Tracing is enrolled when the box converges and fills over hours, so
    "nothing traced yet" is an ordinary state on a healthy machine, not a failure.

    ⛔ **A `409` means this hosting cannot trace**: a site with no machine of ours. It is decided before
    any call to the machine and never clears by retrying.

    ⭐ A site on a customer's own panel server (no CloudLinux, so no X-Ray) is answered from the server's
    timed access log instead: the newest 5000 lines, slowest first, `task_id`
    `acce5510000000000000000000000000`. Those rows have no cost breakdown (`costs` is empty) and no
    throttling figures.

    Requires `sites.view`. No visitor IP addresses appear in the response — the field does not exist at
    any layer beneath this one.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        limit (int | Unset):  Default: 20.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSiteSlowRequestsResponse200]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 20,
) -> Error | ListSiteSlowRequestsResponse200 | None:
    """List the slowest traced requests for a site.

     Real requests this site served, slowest first, measured on the machine by CloudLinux X-Ray. Each row
    carries how long the request took, how much of that time the account spent **stopped at its resource
    ceiling**, and why the request could not be served from the page cache.

    ⭐ `throttled_ms` is reported separately from `duration_ms` on purpose: it is the number that turns
    *"the site is slow"* into *"the plan is too small"*, and folding it into the total hides the one
    thing the customer can act on.

    ⛔ **An empty list is a `200`.** Tracing is enrolled when the box converges and fills over hours, so
    "nothing traced yet" is an ordinary state on a healthy machine, not a failure.

    ⛔ **A `409` means this hosting cannot trace**: a site with no machine of ours. It is decided before
    any call to the machine and never clears by retrying.

    ⭐ A site on a customer's own panel server (no CloudLinux, so no X-Ray) is answered from the server's
    timed access log instead: the newest 5000 lines, slowest first, `task_id`
    `acce5510000000000000000000000000`. Those rows have no cost breakdown (`costs` is empty) and no
    throttling figures.

    Requires `sites.view`. No visitor IP addresses appear in the response — the field does not exist at
    any layer beneath this one.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        limit (int | Unset):  Default: 20.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSiteSlowRequestsResponse200
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 20,
) -> Response[Error | ListSiteSlowRequestsResponse200]:
    """List the slowest traced requests for a site.

     Real requests this site served, slowest first, measured on the machine by CloudLinux X-Ray. Each row
    carries how long the request took, how much of that time the account spent **stopped at its resource
    ceiling**, and why the request could not be served from the page cache.

    ⭐ `throttled_ms` is reported separately from `duration_ms` on purpose: it is the number that turns
    *"the site is slow"* into *"the plan is too small"*, and folding it into the total hides the one
    thing the customer can act on.

    ⛔ **An empty list is a `200`.** Tracing is enrolled when the box converges and fills over hours, so
    "nothing traced yet" is an ordinary state on a healthy machine, not a failure.

    ⛔ **A `409` means this hosting cannot trace**: a site with no machine of ours. It is decided before
    any call to the machine and never clears by retrying.

    ⭐ A site on a customer's own panel server (no CloudLinux, so no X-Ray) is answered from the server's
    timed access log instead: the newest 5000 lines, slowest first, `task_id`
    `acce5510000000000000000000000000`. Those rows have no cost breakdown (`costs` is empty) and no
    throttling figures.

    Requires `sites.view`. No visitor IP addresses appear in the response — the field does not exist at
    any layer beneath this one.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        limit (int | Unset):  Default: 20.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSiteSlowRequestsResponse200]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 20,
) -> Error | ListSiteSlowRequestsResponse200 | None:
    """List the slowest traced requests for a site.

     Real requests this site served, slowest first, measured on the machine by CloudLinux X-Ray. Each row
    carries how long the request took, how much of that time the account spent **stopped at its resource
    ceiling**, and why the request could not be served from the page cache.

    ⭐ `throttled_ms` is reported separately from `duration_ms` on purpose: it is the number that turns
    *"the site is slow"* into *"the plan is too small"*, and folding it into the total hides the one
    thing the customer can act on.

    ⛔ **An empty list is a `200`.** Tracing is enrolled when the box converges and fills over hours, so
    "nothing traced yet" is an ordinary state on a healthy machine, not a failure.

    ⛔ **A `409` means this hosting cannot trace**: a site with no machine of ours. It is decided before
    any call to the machine and never clears by retrying.

    ⭐ A site on a customer's own panel server (no CloudLinux, so no X-Ray) is answered from the server's
    timed access log instead: the newest 5000 lines, slowest first, `task_id`
    `acce5510000000000000000000000000`. Those rows have no cost breakdown (`costs` is empty) and no
    throttling figures.

    Requires `sites.view`. No visitor IP addresses appear in the response — the field does not exist at
    any layer beneath this one.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        limit (int | Unset):  Default: 20.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSiteSlowRequestsResponse200
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            limit=limit,
        )
    ).parsed
