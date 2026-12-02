from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_service_panel import SiteServicePanel
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/sites/{site_id}/services".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteServicePanel | None:
    if response.status_code == 200:
        response_200 = SiteServicePanel.from_dict(response.json())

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
) -> Response[Error | SiteServicePanel]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[Error | SiteServicePanel]:
    """What is serving this site right now, and whether any of it has crashed.

     **Staff only** (`sites.restart`). Read **live off the machine on every call**, never from a sample —
    a crash reported from a collector run at 03:00 is a screen telling an operator a service is healthy
    while a customer's site is down, which is the one failure this panel exists to prevent.

    Every service family is returned, including the ones that do not apply and the ones we could not
    read. An omitted service and a healthy service are indistinguishable to a reader, and the omitted
    one is the one that is broken — so a family this stack does not have answers `notApplicable`, and a
    family we could not establish answers `unknown`. Neither is ever `running`.

    `scope` says who else a restart touches and is the field a panel must confirm on: `site` affects
    only this site, `account` every site the same customer has in this bundle, and `host` **every site
    on the machine**. On our own CloudLinux fleet PHP is genuinely per-site and the database daemon is
    genuinely shared; a button that treated them alike would let an operator fixing one site drop every
    other site on the box.

    `refusal` is set when this service cannot be restarted, and it is the only thing a screen may
    disable the button on. A driver capability says what an adapter can express; it says nothing about
    whether *this* service on *this* box is restartable.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteServicePanel]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Error | SiteServicePanel | None:
    """What is serving this site right now, and whether any of it has crashed.

     **Staff only** (`sites.restart`). Read **live off the machine on every call**, never from a sample —
    a crash reported from a collector run at 03:00 is a screen telling an operator a service is healthy
    while a customer's site is down, which is the one failure this panel exists to prevent.

    Every service family is returned, including the ones that do not apply and the ones we could not
    read. An omitted service and a healthy service are indistinguishable to a reader, and the omitted
    one is the one that is broken — so a family this stack does not have answers `notApplicable`, and a
    family we could not establish answers `unknown`. Neither is ever `running`.

    `scope` says who else a restart touches and is the field a panel must confirm on: `site` affects
    only this site, `account` every site the same customer has in this bundle, and `host` **every site
    on the machine**. On our own CloudLinux fleet PHP is genuinely per-site and the database daemon is
    genuinely shared; a button that treated them alike would let an operator fixing one site drop every
    other site on the box.

    `refusal` is set when this service cannot be restarted, and it is the only thing a screen may
    disable the button on. A driver capability says what an adapter can express; it says nothing about
    whether *this* service on *this* box is restartable.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteServicePanel
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[Error | SiteServicePanel]:
    """What is serving this site right now, and whether any of it has crashed.

     **Staff only** (`sites.restart`). Read **live off the machine on every call**, never from a sample —
    a crash reported from a collector run at 03:00 is a screen telling an operator a service is healthy
    while a customer's site is down, which is the one failure this panel exists to prevent.

    Every service family is returned, including the ones that do not apply and the ones we could not
    read. An omitted service and a healthy service are indistinguishable to a reader, and the omitted
    one is the one that is broken — so a family this stack does not have answers `notApplicable`, and a
    family we could not establish answers `unknown`. Neither is ever `running`.

    `scope` says who else a restart touches and is the field a panel must confirm on: `site` affects
    only this site, `account` every site the same customer has in this bundle, and `host` **every site
    on the machine**. On our own CloudLinux fleet PHP is genuinely per-site and the database daemon is
    genuinely shared; a button that treated them alike would let an operator fixing one site drop every
    other site on the box.

    `refusal` is set when this service cannot be restarted, and it is the only thing a screen may
    disable the button on. A driver capability says what an adapter can express; it says nothing about
    whether *this* service on *this* box is restartable.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteServicePanel]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Error | SiteServicePanel | None:
    """What is serving this site right now, and whether any of it has crashed.

     **Staff only** (`sites.restart`). Read **live off the machine on every call**, never from a sample —
    a crash reported from a collector run at 03:00 is a screen telling an operator a service is healthy
    while a customer's site is down, which is the one failure this panel exists to prevent.

    Every service family is returned, including the ones that do not apply and the ones we could not
    read. An omitted service and a healthy service are indistinguishable to a reader, and the omitted
    one is the one that is broken — so a family this stack does not have answers `notApplicable`, and a
    family we could not establish answers `unknown`. Neither is ever `running`.

    `scope` says who else a restart touches and is the field a panel must confirm on: `site` affects
    only this site, `account` every site the same customer has in this bundle, and `host` **every site
    on the machine**. On our own CloudLinux fleet PHP is genuinely per-site and the database daemon is
    genuinely shared; a button that treated them alike would let an operator fixing one site drop every
    other site on the box.

    `refusal` is set when this service cannot be restarted, and it is the only thing a screen may
    disable the button on. A driver capability says what an adapter can express; it says nothing about
    whether *this* service on *this* box is restartable.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteServicePanel
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
