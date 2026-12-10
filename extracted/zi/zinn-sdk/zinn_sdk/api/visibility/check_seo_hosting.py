from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_hosting_check import SeoHostingCheck
from ...types import UNSET, Response


def _get_kwargs(
    *,
    website: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["website"] = website

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-autopilot/hosting-check",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoHostingCheck | None:
    if response.status_code == 200:
        response_200 = SeoHostingCheck.from_dict(response.json())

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
) -> Response[Error | SeoHostingCheck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    website: str,
) -> Response[Error | SeoHostingCheck]:
    """Is this website's site, DNS and mail hosted with us?

     Asked whenever a website address is entered for AI Visibility / SEO Autopilot. Compares the org's
    own records (a site answering on the domain, our delegation observation, the org's mail service)
    with a live public NS and MX lookup. Each part is `true`, `false` or `null` (could not tell: a DNS
    timeout is never reported as "not hosted"). Hosted parts verify automatically; the rest become items
    on the customer's to-do checklist. Readable by any member; spends nothing.

    Args:
        website (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoHostingCheck]
    """

    kwargs = _get_kwargs(
        website=website,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    website: str,
) -> Error | SeoHostingCheck | None:
    """Is this website's site, DNS and mail hosted with us?

     Asked whenever a website address is entered for AI Visibility / SEO Autopilot. Compares the org's
    own records (a site answering on the domain, our delegation observation, the org's mail service)
    with a live public NS and MX lookup. Each part is `true`, `false` or `null` (could not tell: a DNS
    timeout is never reported as "not hosted"). Hosted parts verify automatically; the rest become items
    on the customer's to-do checklist. Readable by any member; spends nothing.

    Args:
        website (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoHostingCheck
    """

    return sync_detailed(
        client=client,
        website=website,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    website: str,
) -> Response[Error | SeoHostingCheck]:
    """Is this website's site, DNS and mail hosted with us?

     Asked whenever a website address is entered for AI Visibility / SEO Autopilot. Compares the org's
    own records (a site answering on the domain, our delegation observation, the org's mail service)
    with a live public NS and MX lookup. Each part is `true`, `false` or `null` (could not tell: a DNS
    timeout is never reported as "not hosted"). Hosted parts verify automatically; the rest become items
    on the customer's to-do checklist. Readable by any member; spends nothing.

    Args:
        website (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoHostingCheck]
    """

    kwargs = _get_kwargs(
        website=website,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    website: str,
) -> Error | SeoHostingCheck | None:
    """Is this website's site, DNS and mail hosted with us?

     Asked whenever a website address is entered for AI Visibility / SEO Autopilot. Compares the org's
    own records (a site answering on the domain, our delegation observation, the org's mail service)
    with a live public NS and MX lookup. Each part is `true`, `false` or `null` (could not tell: a DNS
    timeout is never reported as "not hosted"). Hosted parts verify automatically; the rest become items
    on the customer's to-do checklist. Readable by any member; spends nothing.

    Args:
        website (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoHostingCheck
    """

    return (
        await asyncio_detailed(
            client=client,
            website=website,
        )
    ).parsed
