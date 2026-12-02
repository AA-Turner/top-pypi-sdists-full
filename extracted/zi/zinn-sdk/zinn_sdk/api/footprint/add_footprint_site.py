from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.footprint_site import FootprintSite
from ...models.footprint_site_create import FootprintSiteCreate
from ...types import Response


def _get_kwargs(
    *,
    body: FootprintSiteCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/footprint/sites",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | FootprintSite | None:
    if response.status_code == 201:
        response_201 = FootprintSite.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | FootprintSite]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: FootprintSiteCreate,
) -> Response[Error | FootprintSite]:
    """Include a site hosted elsewhere in footprint checks.

     Adds a domain that is not hosted with us. The domain is normalised to its bare host
    (`https://www.Example.com/x` becomes `example.com`). Refused with `422` — never silently dropped —
    when the external-site allowance is used up, when the domain is already included, or when it is
    hosted with us (and therefore already in every check).

    Args:
        body (FootprintSiteCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FootprintSite]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: FootprintSiteCreate,
) -> Error | FootprintSite | None:
    """Include a site hosted elsewhere in footprint checks.

     Adds a domain that is not hosted with us. The domain is normalised to its bare host
    (`https://www.Example.com/x` becomes `example.com`). Refused with `422` — never silently dropped —
    when the external-site allowance is used up, when the domain is already included, or when it is
    hosted with us (and therefore already in every check).

    Args:
        body (FootprintSiteCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FootprintSite
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: FootprintSiteCreate,
) -> Response[Error | FootprintSite]:
    """Include a site hosted elsewhere in footprint checks.

     Adds a domain that is not hosted with us. The domain is normalised to its bare host
    (`https://www.Example.com/x` becomes `example.com`). Refused with `422` — never silently dropped —
    when the external-site allowance is used up, when the domain is already included, or when it is
    hosted with us (and therefore already in every check).

    Args:
        body (FootprintSiteCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FootprintSite]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: FootprintSiteCreate,
) -> Error | FootprintSite | None:
    """Include a site hosted elsewhere in footprint checks.

     Adds a domain that is not hosted with us. The domain is normalised to its bare host
    (`https://www.Example.com/x` becomes `example.com`). Refused with `422` — never silently dropped —
    when the external-site allowance is used up, when the domain is already included, or when it is
    hosted with us (and therefore already in every check).

    Args:
        body (FootprintSiteCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FootprintSite
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
