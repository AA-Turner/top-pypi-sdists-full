from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.contact_marketplace_freelancer_body import ContactMarketplaceFreelancerBody
from ...models.contact_marketplace_freelancer_response_201 import ContactMarketplaceFreelancerResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    slug: str,
    *,
    body: ContactMarketplaceFreelancerBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/freelancers/{slug}/contact".format(
            slug=quote(str(slug), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContactMarketplaceFreelancerResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = ContactMarketplaceFreelancerResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContactMarketplaceFreelancerResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    body: ContactMarketplaceFreelancerBody,
) -> Response[ContactMarketplaceFreelancerResponse201 | Error]:
    """Hire directly — open a message thread with a freelancer.

     Creates a `direct` marketplace conversation between the caller's org and the freelancer's, with the
    first message in it. The marketplace contact policy applies. New business here has moved to Zinn
    Hub®: `422` with detail code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/freelancers/
    (or `CLOSED`, with no address, for a branded reseller's client).

    Args:
        slug (str):
        body (ContactMarketplaceFreelancerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContactMarketplaceFreelancerResponse201 | Error]
    """

    kwargs = _get_kwargs(
        slug=slug,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    body: ContactMarketplaceFreelancerBody,
) -> ContactMarketplaceFreelancerResponse201 | Error | None:
    """Hire directly — open a message thread with a freelancer.

     Creates a `direct` marketplace conversation between the caller's org and the freelancer's, with the
    first message in it. The marketplace contact policy applies. New business here has moved to Zinn
    Hub®: `422` with detail code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/freelancers/
    (or `CLOSED`, with no address, for a branded reseller's client).

    Args:
        slug (str):
        body (ContactMarketplaceFreelancerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContactMarketplaceFreelancerResponse201 | Error
    """

    return sync_detailed(
        slug=slug,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    body: ContactMarketplaceFreelancerBody,
) -> Response[ContactMarketplaceFreelancerResponse201 | Error]:
    """Hire directly — open a message thread with a freelancer.

     Creates a `direct` marketplace conversation between the caller's org and the freelancer's, with the
    first message in it. The marketplace contact policy applies. New business here has moved to Zinn
    Hub®: `422` with detail code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/freelancers/
    (or `CLOSED`, with no address, for a branded reseller's client).

    Args:
        slug (str):
        body (ContactMarketplaceFreelancerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContactMarketplaceFreelancerResponse201 | Error]
    """

    kwargs = _get_kwargs(
        slug=slug,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    body: ContactMarketplaceFreelancerBody,
) -> ContactMarketplaceFreelancerResponse201 | Error | None:
    """Hire directly — open a message thread with a freelancer.

     Creates a `direct` marketplace conversation between the caller's org and the freelancer's, with the
    first message in it. The marketplace contact policy applies. New business here has moved to Zinn
    Hub®: `422` with detail code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/freelancers/
    (or `CLOSED`, with no address, for a branded reseller's client).

    Args:
        slug (str):
        body (ContactMarketplaceFreelancerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContactMarketplaceFreelancerResponse201 | Error
    """

    return (
        await asyncio_detailed(
            slug=slug,
            client=client,
            body=body,
        )
    ).parsed
