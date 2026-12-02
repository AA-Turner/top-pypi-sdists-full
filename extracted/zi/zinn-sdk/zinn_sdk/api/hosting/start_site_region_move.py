from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_region_move import SiteRegionMove
from ...models.site_region_move_paid import SiteRegionMovePaid
from ...models.start_site_region_move_body import StartSiteRegionMoveBody
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: StartSiteRegionMoveBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/region-move".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteRegionMove | SiteRegionMovePaid | None:
    if response.status_code == 202:

        def _parse_response_202(data: object) -> SiteRegionMove | SiteRegionMovePaid:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_202_type_0 = SiteRegionMove.from_dict(data)

                return response_202_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_202_type_1 = SiteRegionMovePaid.from_dict(data)

            return response_202_type_1

        response_202 = _parse_response_202(response.json())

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
) -> Response[Error | SiteRegionMove | SiteRegionMovePaid]:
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
    body: StartSiteRegionMoveBody,
) -> Response[Error | SiteRegionMove | SiteRegionMovePaid]:
    """Move this site to another region (audited).

     Starts the site move (`docs/88`) to a server in `region`, chosen by the engine. The site keeps
    serving throughout; writes are held only for the short freeze before the cutover. Refused with a
    `422` naming the reason (`NOT_OFFERED`, `NO_REGION_CHOICE`, `NOT_ON_FLEET`, `DNS_ELSEWHERE`,
    `REGION_UNAVAILABLE`) or a `409` while a move is already open (`MOVE_IN_PROGRESS`). Requires
    `sites.create`. P4-037: the first move per site every 12 months is free; after it the `fee` on
    `getSiteRegionMove` is charged through the add-on order (tax, invoice) and needs
    `billing.payment.manage`; the move starts once it is paid (`SiteRegionMovePaid`).
    `PAYMENT_METHOD_REQUIRED` carries the payment step and holds the city for two hours;
    `NOT_IN_GOOD_STANDING`, `FEE_UNAVAILABLE` and `AWAITING_PAYMENT` refuse before any charge. A
    reseller's client is never charged: the move starts and the reseller is billed at wholesale.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSiteRegionMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteRegionMove | SiteRegionMovePaid]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StartSiteRegionMoveBody,
) -> Error | SiteRegionMove | SiteRegionMovePaid | None:
    """Move this site to another region (audited).

     Starts the site move (`docs/88`) to a server in `region`, chosen by the engine. The site keeps
    serving throughout; writes are held only for the short freeze before the cutover. Refused with a
    `422` naming the reason (`NOT_OFFERED`, `NO_REGION_CHOICE`, `NOT_ON_FLEET`, `DNS_ELSEWHERE`,
    `REGION_UNAVAILABLE`) or a `409` while a move is already open (`MOVE_IN_PROGRESS`). Requires
    `sites.create`. P4-037: the first move per site every 12 months is free; after it the `fee` on
    `getSiteRegionMove` is charged through the add-on order (tax, invoice) and needs
    `billing.payment.manage`; the move starts once it is paid (`SiteRegionMovePaid`).
    `PAYMENT_METHOD_REQUIRED` carries the payment step and holds the city for two hours;
    `NOT_IN_GOOD_STANDING`, `FEE_UNAVAILABLE` and `AWAITING_PAYMENT` refuse before any charge. A
    reseller's client is never charged: the move starts and the reseller is billed at wholesale.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSiteRegionMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteRegionMove | SiteRegionMovePaid
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StartSiteRegionMoveBody,
) -> Response[Error | SiteRegionMove | SiteRegionMovePaid]:
    """Move this site to another region (audited).

     Starts the site move (`docs/88`) to a server in `region`, chosen by the engine. The site keeps
    serving throughout; writes are held only for the short freeze before the cutover. Refused with a
    `422` naming the reason (`NOT_OFFERED`, `NO_REGION_CHOICE`, `NOT_ON_FLEET`, `DNS_ELSEWHERE`,
    `REGION_UNAVAILABLE`) or a `409` while a move is already open (`MOVE_IN_PROGRESS`). Requires
    `sites.create`. P4-037: the first move per site every 12 months is free; after it the `fee` on
    `getSiteRegionMove` is charged through the add-on order (tax, invoice) and needs
    `billing.payment.manage`; the move starts once it is paid (`SiteRegionMovePaid`).
    `PAYMENT_METHOD_REQUIRED` carries the payment step and holds the city for two hours;
    `NOT_IN_GOOD_STANDING`, `FEE_UNAVAILABLE` and `AWAITING_PAYMENT` refuse before any charge. A
    reseller's client is never charged: the move starts and the reseller is billed at wholesale.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSiteRegionMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteRegionMove | SiteRegionMovePaid]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StartSiteRegionMoveBody,
) -> Error | SiteRegionMove | SiteRegionMovePaid | None:
    """Move this site to another region (audited).

     Starts the site move (`docs/88`) to a server in `region`, chosen by the engine. The site keeps
    serving throughout; writes are held only for the short freeze before the cutover. Refused with a
    `422` naming the reason (`NOT_OFFERED`, `NO_REGION_CHOICE`, `NOT_ON_FLEET`, `DNS_ELSEWHERE`,
    `REGION_UNAVAILABLE`) or a `409` while a move is already open (`MOVE_IN_PROGRESS`). Requires
    `sites.create`. P4-037: the first move per site every 12 months is free; after it the `fee` on
    `getSiteRegionMove` is charged through the add-on order (tax, invoice) and needs
    `billing.payment.manage`; the move starts once it is paid (`SiteRegionMovePaid`).
    `PAYMENT_METHOD_REQUIRED` carries the payment step and holds the city for two hours;
    `NOT_IN_GOOD_STANDING`, `FEE_UNAVAILABLE` and `AWAITING_PAYMENT` refuse before any charge. A
    reseller's client is never charged: the move starts and the reseller is billed at wholesale.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSiteRegionMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteRegionMove | SiteRegionMovePaid
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
