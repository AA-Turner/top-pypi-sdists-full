from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_site_tag_first_party import AdsSiteTagFirstParty
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    tag_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/site-tags/{tag_id}/first-party".format(
            tag_id=quote(str(tag_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsSiteTagFirstParty | Error | None:
    if response.status_code == 200:
        response_200 = AdsSiteTagFirstParty.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsSiteTagFirstParty | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsSiteTagFirstParty | Error]:
    """First-party tracking for this site on the customer's own Cloudflare (za-123).

     Gated on `ads.view` (docs/1006 §105). `status` is `off` until a token is connected, then `ok`,
    `needs_token` (the customer must fix the token or zone) or `failed` (`last_error`). `snippet` is the
    first-party install: the universal script from `/ztag/{public_key}.js` on the site's own host. Never
    returns the token: `token_hint` is its last four characters.

    Args:
        tag_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSiteTagFirstParty | Error]
    """

    kwargs = _get_kwargs(
        tag_id=tag_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsSiteTagFirstParty | Error | None:
    """First-party tracking for this site on the customer's own Cloudflare (za-123).

     Gated on `ads.view` (docs/1006 §105). `status` is `off` until a token is connected, then `ok`,
    `needs_token` (the customer must fix the token or zone) or `failed` (`last_error`). `snippet` is the
    first-party install: the universal script from `/ztag/{public_key}.js` on the site's own host. Never
    returns the token: `token_hint` is its last four characters.

    Args:
        tag_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSiteTagFirstParty | Error
    """

    return sync_detailed(
        tag_id=tag_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsSiteTagFirstParty | Error]:
    """First-party tracking for this site on the customer's own Cloudflare (za-123).

     Gated on `ads.view` (docs/1006 §105). `status` is `off` until a token is connected, then `ok`,
    `needs_token` (the customer must fix the token or zone) or `failed` (`last_error`). `snippet` is the
    first-party install: the universal script from `/ztag/{public_key}.js` on the site's own host. Never
    returns the token: `token_hint` is its last four characters.

    Args:
        tag_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSiteTagFirstParty | Error]
    """

    kwargs = _get_kwargs(
        tag_id=tag_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsSiteTagFirstParty | Error | None:
    """First-party tracking for this site on the customer's own Cloudflare (za-123).

     Gated on `ads.view` (docs/1006 §105). `status` is `off` until a token is connected, then `ok`,
    `needs_token` (the customer must fix the token or zone) or `failed` (`last_error`). `snippet` is the
    first-party install: the universal script from `/ztag/{public_key}.js` on the site's own host. Never
    returns the token: `token_hint` is its last four characters.

    Args:
        tag_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSiteTagFirstParty | Error
    """

    return (
        await asyncio_detailed(
            tag_id=tag_id,
            client=client,
        )
    ).parsed
