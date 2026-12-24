from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.site_serving import SiteServing
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/serving".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | SiteServing | None:
    if response.status_code == 200:
        response_200 = SiteServing.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | SiteServing]:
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
    org_id: UUID | Unset = UNSET,
) -> Response[Any | SiteServing]:
    """Does this site answer at its own address yet?

     A new site turns active a few minutes before its address answers. The dashboard asks here and shows
    "Almost ready" in place of "Visit site" until `serving` is true. One probe of the site's address,
    cached for 10 seconds per site; a yes is remembered on the site, a no is never recorded as the site
    being down.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | SiteServing]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Any | SiteServing | None:
    """Does this site answer at its own address yet?

     A new site turns active a few minutes before its address answers. The dashboard asks here and shows
    "Almost ready" in place of "Visit site" until `serving` is true. One probe of the site's address,
    cached for 10 seconds per site; a yes is remembered on the site, a no is never recorded as the site
    being down.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | SiteServing
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Any | SiteServing]:
    """Does this site answer at its own address yet?

     A new site turns active a few minutes before its address answers. The dashboard asks here and shows
    "Almost ready" in place of "Visit site" until `serving` is true. One probe of the site's address,
    cached for 10 seconds per site; a yes is remembered on the site, a no is never recorded as the site
    being down.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | SiteServing]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Any | SiteServing | None:
    """Does this site answer at its own address yet?

     A new site turns active a few minutes before its address answers. The dashboard asks here and shows
    "Almost ready" in place of "Visit site" until `serving` is true. One probe of the site's address,
    cached for 10 seconds per site; a yes is remembered on the site, a no is never recorded as the site
    being down.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | SiteServing
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
