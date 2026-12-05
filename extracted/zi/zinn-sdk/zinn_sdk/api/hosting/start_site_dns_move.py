from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_dns_move import SiteDnsMove
from ...models.site_dns_move_request import SiteDnsMoveRequest
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteDnsMoveRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/dns/move".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteDnsMove | None:
    if response.status_code == 202:
        response_202 = SiteDnsMove.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteDnsMove]:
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
    body: SiteDnsMoveRequest,
) -> Response[Error | SiteDnsMove]:
    """Move this site's DNS zone to another free DNS provider.

     Starts a **durable** move of the site's zone to `to_vendor` and answers `202` with the move to poll
    (`getSiteDnsMove`). The workflow builds the new zone, copies every record (apex NS/SOA excepted),
    switches the site's placement, sets the domain's nameservers where we hold it, waits until the new
    nameservers are observed answering, and only then removes the old zone. Any failure before the
    switch rolls back and the site keeps resolving where it was.

    ⛔ A paid provider (Route 53) is refused here (422): it is moved to by buying its add-on for this
    site (`purchaseExtra`, `site_id`), whose fulfilment starts this same workflow. Also refused: a site
    on its own DNS account, a site with no domain, the provider it is already on, a move already in
    progress, and a provider not offered to this site. Requires `domains.dns.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteDnsMoveRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDnsMove]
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
    body: SiteDnsMoveRequest,
) -> Error | SiteDnsMove | None:
    """Move this site's DNS zone to another free DNS provider.

     Starts a **durable** move of the site's zone to `to_vendor` and answers `202` with the move to poll
    (`getSiteDnsMove`). The workflow builds the new zone, copies every record (apex NS/SOA excepted),
    switches the site's placement, sets the domain's nameservers where we hold it, waits until the new
    nameservers are observed answering, and only then removes the old zone. Any failure before the
    switch rolls back and the site keeps resolving where it was.

    ⛔ A paid provider (Route 53) is refused here (422): it is moved to by buying its add-on for this
    site (`purchaseExtra`, `site_id`), whose fulfilment starts this same workflow. Also refused: a site
    on its own DNS account, a site with no domain, the provider it is already on, a move already in
    progress, and a provider not offered to this site. Requires `domains.dns.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteDnsMoveRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDnsMove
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
    body: SiteDnsMoveRequest,
) -> Response[Error | SiteDnsMove]:
    """Move this site's DNS zone to another free DNS provider.

     Starts a **durable** move of the site's zone to `to_vendor` and answers `202` with the move to poll
    (`getSiteDnsMove`). The workflow builds the new zone, copies every record (apex NS/SOA excepted),
    switches the site's placement, sets the domain's nameservers where we hold it, waits until the new
    nameservers are observed answering, and only then removes the old zone. Any failure before the
    switch rolls back and the site keeps resolving where it was.

    ⛔ A paid provider (Route 53) is refused here (422): it is moved to by buying its add-on for this
    site (`purchaseExtra`, `site_id`), whose fulfilment starts this same workflow. Also refused: a site
    on its own DNS account, a site with no domain, the provider it is already on, a move already in
    progress, and a provider not offered to this site. Requires `domains.dns.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteDnsMoveRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDnsMove]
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
    body: SiteDnsMoveRequest,
) -> Error | SiteDnsMove | None:
    """Move this site's DNS zone to another free DNS provider.

     Starts a **durable** move of the site's zone to `to_vendor` and answers `202` with the move to poll
    (`getSiteDnsMove`). The workflow builds the new zone, copies every record (apex NS/SOA excepted),
    switches the site's placement, sets the domain's nameservers where we hold it, waits until the new
    nameservers are observed answering, and only then removes the old zone. Any failure before the
    switch rolls back and the site keeps resolving where it was.

    ⛔ A paid provider (Route 53) is refused here (422): it is moved to by buying its add-on for this
    site (`purchaseExtra`, `site_id`), whose fulfilment starts this same workflow. Also refused: a site
    on its own DNS account, a site with no domain, the provider it is already on, a move already in
    progress, and a provider not offered to this site. Requires `domains.dns.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteDnsMoveRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDnsMove
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
