from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.publisher_application import PublisherApplication
from ...models.publisher_application_input import PublisherApplicationInput
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: PublisherApplicationInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orgs/{org_id}/publisher-applications".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublisherApplication | None:
    if response.status_code == 201:
        response_201 = PublisherApplication.from_dict(response.json())

        return response_201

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PublisherApplication]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PublisherApplicationInput,
) -> Response[Error | PublisherApplication]:
    """Apply to sell guest posts on a site.

     Adds a site with the price the publisher wants per post (integer minor units, USD, EUR or GBP),
    turnaround, dofollow, a contact address and how we pay them (`credit` = Zinn® credit, `paypal` with
    the PayPal address, or `bank` through Stripe; never crypto). `accept_terms` must be true. The site
    is not reviewed until its ownership is proven (`.../check`). 409 `DUPLICATE` when the site is
    already on the org's list, `LIMIT` at 50 applications. Requires `org.update`; audit-logged
    (`marketplace.publisher_application.created`, never the token). New business here has moved to Zinn
    Hub®: `422` with detail code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/sell/ (or
    `CLOSED`, with no address, for a branded reseller's client).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PublisherApplicationInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublisherApplication]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PublisherApplicationInput,
) -> Error | PublisherApplication | None:
    """Apply to sell guest posts on a site.

     Adds a site with the price the publisher wants per post (integer minor units, USD, EUR or GBP),
    turnaround, dofollow, a contact address and how we pay them (`credit` = Zinn® credit, `paypal` with
    the PayPal address, or `bank` through Stripe; never crypto). `accept_terms` must be true. The site
    is not reviewed until its ownership is proven (`.../check`). 409 `DUPLICATE` when the site is
    already on the org's list, `LIMIT` at 50 applications. Requires `org.update`; audit-logged
    (`marketplace.publisher_application.created`, never the token). New business here has moved to Zinn
    Hub®: `422` with detail code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/sell/ (or
    `CLOSED`, with no address, for a branded reseller's client).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PublisherApplicationInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublisherApplication
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PublisherApplicationInput,
) -> Response[Error | PublisherApplication]:
    """Apply to sell guest posts on a site.

     Adds a site with the price the publisher wants per post (integer minor units, USD, EUR or GBP),
    turnaround, dofollow, a contact address and how we pay them (`credit` = Zinn® credit, `paypal` with
    the PayPal address, or `bank` through Stripe; never crypto). `accept_terms` must be true. The site
    is not reviewed until its ownership is proven (`.../check`). 409 `DUPLICATE` when the site is
    already on the org's list, `LIMIT` at 50 applications. Requires `org.update`; audit-logged
    (`marketplace.publisher_application.created`, never the token). New business here has moved to Zinn
    Hub®: `422` with detail code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/sell/ (or
    `CLOSED`, with no address, for a branded reseller's client).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PublisherApplicationInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublisherApplication]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PublisherApplicationInput,
) -> Error | PublisherApplication | None:
    """Apply to sell guest posts on a site.

     Adds a site with the price the publisher wants per post (integer minor units, USD, EUR or GBP),
    turnaround, dofollow, a contact address and how we pay them (`credit` = Zinn® credit, `paypal` with
    the PayPal address, or `bank` through Stripe; never crypto). `accept_terms` must be true. The site
    is not reviewed until its ownership is proven (`.../check`). 409 `DUPLICATE` when the site is
    already on the org's list, `LIMIT` at 50 applications. Requires `org.update`; audit-logged
    (`marketplace.publisher_application.created`, never the token). New business here has moved to Zinn
    Hub®: `422` with detail code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/sell/ (or
    `CLOSED`, with no address, for a branded reseller's client).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PublisherApplicationInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublisherApplication
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
