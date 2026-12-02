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
        "method": "post",
        "url": "/v1/ads/site-tags/{tag_id}/first-party/check".format(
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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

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
    """Ask Cloudflare whether the first-party route still serves this site.

     Gated on `ads.manage` (docs/1006 §105). Records `ok`, `failed` (`routeMissing`: the route was
    removed or repointed) or `needs_token`; a temporary Cloudflare failure keeps the previous status.
    The served script uses the first-party path only while `ok`.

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
    """Ask Cloudflare whether the first-party route still serves this site.

     Gated on `ads.manage` (docs/1006 §105). Records `ok`, `failed` (`routeMissing`: the route was
    removed or repointed) or `needs_token`; a temporary Cloudflare failure keeps the previous status.
    The served script uses the first-party path only while `ok`.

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
    """Ask Cloudflare whether the first-party route still serves this site.

     Gated on `ads.manage` (docs/1006 §105). Records `ok`, `failed` (`routeMissing`: the route was
    removed or repointed) or `needs_token`; a temporary Cloudflare failure keeps the previous status.
    The served script uses the first-party path only while `ok`.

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
    """Ask Cloudflare whether the first-party route still serves this site.

     Gated on `ads.manage` (docs/1006 §105). Records `ok`, `failed` (`routeMissing`: the route was
    removed or repointed) or `needs_token`; a temporary Cloudflare failure keeps the previous status.
    The served script uses the first-party path only while `ok`.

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
