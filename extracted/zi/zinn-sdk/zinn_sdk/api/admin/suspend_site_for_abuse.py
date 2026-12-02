from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.abuse_suspend_result import AbuseSuspendResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    report_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/abuse-reports/{report_id}/suspend".format(
            report_id=quote(str(report_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AbuseSuspendResult | Error | None:
    if response.status_code == 200:
        response_200 = AbuseSuspendResult.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = AbuseSuspendResult.from_dict(response.json())

        return response_202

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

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
) -> Response[AbuseSuspendResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    report_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AbuseSuspendResult | Error]:
    """Suspend the reported site (staff).

     Requires staff + `abuse.suspend` — its own key, deliberately not `abuse.manage`. Working the queue
    and taking a customer's live site off the internet are different levels of trust. The suspension
    goes through the site lifecycle, so `site.suspended` is emitted; content is retained.

    The site's server is changed by a durable workflow, never inside this request (D50801): a site that
    is serving answers `202` at once with the `operation` to poll (`getSiteServingOperation`). The
    report is marked suspended, and `abuse.site.suspended` written, when the server confirms. A server,
    or a site that is already suspended, answers `200` with `operation: null` — nothing reaches a box.

    A server report whose `reporter_category` carries `incident predates our assignment of this address`
    answers `422`: every incident time in the notice is before the server was given the address, so it
    is about the previous holder (docs/65).

    Args:
        report_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AbuseSuspendResult | Error]
    """

    kwargs = _get_kwargs(
        report_id=report_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    report_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AbuseSuspendResult | Error | None:
    """Suspend the reported site (staff).

     Requires staff + `abuse.suspend` — its own key, deliberately not `abuse.manage`. Working the queue
    and taking a customer's live site off the internet are different levels of trust. The suspension
    goes through the site lifecycle, so `site.suspended` is emitted; content is retained.

    The site's server is changed by a durable workflow, never inside this request (D50801): a site that
    is serving answers `202` at once with the `operation` to poll (`getSiteServingOperation`). The
    report is marked suspended, and `abuse.site.suspended` written, when the server confirms. A server,
    or a site that is already suspended, answers `200` with `operation: null` — nothing reaches a box.

    A server report whose `reporter_category` carries `incident predates our assignment of this address`
    answers `422`: every incident time in the notice is before the server was given the address, so it
    is about the previous holder (docs/65).

    Args:
        report_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AbuseSuspendResult | Error
    """

    return sync_detailed(
        report_id=report_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    report_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AbuseSuspendResult | Error]:
    """Suspend the reported site (staff).

     Requires staff + `abuse.suspend` — its own key, deliberately not `abuse.manage`. Working the queue
    and taking a customer's live site off the internet are different levels of trust. The suspension
    goes through the site lifecycle, so `site.suspended` is emitted; content is retained.

    The site's server is changed by a durable workflow, never inside this request (D50801): a site that
    is serving answers `202` at once with the `operation` to poll (`getSiteServingOperation`). The
    report is marked suspended, and `abuse.site.suspended` written, when the server confirms. A server,
    or a site that is already suspended, answers `200` with `operation: null` — nothing reaches a box.

    A server report whose `reporter_category` carries `incident predates our assignment of this address`
    answers `422`: every incident time in the notice is before the server was given the address, so it
    is about the previous holder (docs/65).

    Args:
        report_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AbuseSuspendResult | Error]
    """

    kwargs = _get_kwargs(
        report_id=report_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    report_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AbuseSuspendResult | Error | None:
    """Suspend the reported site (staff).

     Requires staff + `abuse.suspend` — its own key, deliberately not `abuse.manage`. Working the queue
    and taking a customer's live site off the internet are different levels of trust. The suspension
    goes through the site lifecycle, so `site.suspended` is emitted; content is retained.

    The site's server is changed by a durable workflow, never inside this request (D50801): a site that
    is serving answers `202` at once with the `operation` to poll (`getSiteServingOperation`). The
    report is marked suspended, and `abuse.site.suspended` written, when the server confirms. A server,
    or a site that is already suspended, answers `200` with `operation: null` — nothing reaches a box.

    A server report whose `reporter_category` carries `incident predates our assignment of this address`
    answers `422`: every incident time in the notice is before the server was given the address, so it
    is about the previous holder (docs/65).

    Args:
        report_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AbuseSuspendResult | Error
    """

    return (
        await asyncio_detailed(
            report_id=report_id,
            client=client,
        )
    ).parsed
