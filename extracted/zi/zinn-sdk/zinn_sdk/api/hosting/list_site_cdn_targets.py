from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_site_cdn_targets_response_200 import ListSiteCdnTargetsResponse200
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cdn/targets".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListSiteCdnTargetsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListSiteCdnTargetsResponse200.from_dict(response.json())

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
) -> Response[Error | ListSiteCdnTargetsResponse200]:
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
) -> Response[Error | ListSiteCdnTargetsResponse200]:
    """Where this site's CDN could be served from.

     Every destination this site's CDN could move to: Zinn®'s own pool, **one row per CDN account you
    have connected**, and passthrough (an edge you run yourself).

    ⛔⛔ **This operation exists because a customer could not see their own accounts at all.** A connected
    CDN account is a provider-account row scoped to your organisation, and until this endpoint the only
    route that read that table was a staff one — so a customer who connected two Cloudflare accounts
    could see neither, and the (now deprecated) `switchSiteCdn`'s body was a boolean that cannot name
    one of two. The account you connect on the Connections page is listed too, as one `own` row.

    ⛔ **An unusable target is LISTED, with its reason, never hidden.** *"My account is not in the list"*
    and *"my account is in the list and says the token was revoked"* send you to two different places,
    and only the second is true. `reason` is a machine key so the client renders the sentence in your
    language.

    ⭐ `changes_nameservers` is the field to render before the customer clicks. A zone-owning CDN assigns
    nameservers **per account**, so a move between two accounts on the *same vendor* still changes the
    delegation your registrar must point at.

    Advisory and read-only: a target listed as available may still fail at swap time because a
    credential was revoked in between, and the swap says so. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSiteCdnTargetsResponse200]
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
    client: AuthenticatedClient | Client,
) -> Error | ListSiteCdnTargetsResponse200 | None:
    """Where this site's CDN could be served from.

     Every destination this site's CDN could move to: Zinn®'s own pool, **one row per CDN account you
    have connected**, and passthrough (an edge you run yourself).

    ⛔⛔ **This operation exists because a customer could not see their own accounts at all.** A connected
    CDN account is a provider-account row scoped to your organisation, and until this endpoint the only
    route that read that table was a staff one — so a customer who connected two Cloudflare accounts
    could see neither, and the (now deprecated) `switchSiteCdn`'s body was a boolean that cannot name
    one of two. The account you connect on the Connections page is listed too, as one `own` row.

    ⛔ **An unusable target is LISTED, with its reason, never hidden.** *"My account is not in the list"*
    and *"my account is in the list and says the token was revoked"* send you to two different places,
    and only the second is true. `reason` is a machine key so the client renders the sentence in your
    language.

    ⭐ `changes_nameservers` is the field to render before the customer clicks. A zone-owning CDN assigns
    nameservers **per account**, so a move between two accounts on the *same vendor* still changes the
    delegation your registrar must point at.

    Advisory and read-only: a target listed as available may still fail at swap time because a
    credential was revoked in between, and the swap says so. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSiteCdnTargetsResponse200
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListSiteCdnTargetsResponse200]:
    """Where this site's CDN could be served from.

     Every destination this site's CDN could move to: Zinn®'s own pool, **one row per CDN account you
    have connected**, and passthrough (an edge you run yourself).

    ⛔⛔ **This operation exists because a customer could not see their own accounts at all.** A connected
    CDN account is a provider-account row scoped to your organisation, and until this endpoint the only
    route that read that table was a staff one — so a customer who connected two Cloudflare accounts
    could see neither, and the (now deprecated) `switchSiteCdn`'s body was a boolean that cannot name
    one of two. The account you connect on the Connections page is listed too, as one `own` row.

    ⛔ **An unusable target is LISTED, with its reason, never hidden.** *"My account is not in the list"*
    and *"my account is in the list and says the token was revoked"* send you to two different places,
    and only the second is true. `reason` is a machine key so the client renders the sentence in your
    language.

    ⭐ `changes_nameservers` is the field to render before the customer clicks. A zone-owning CDN assigns
    nameservers **per account**, so a move between two accounts on the *same vendor* still changes the
    delegation your registrar must point at.

    Advisory and read-only: a target listed as available may still fail at swap time because a
    credential was revoked in between, and the swap says so. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSiteCdnTargetsResponse200]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListSiteCdnTargetsResponse200 | None:
    """Where this site's CDN could be served from.

     Every destination this site's CDN could move to: Zinn®'s own pool, **one row per CDN account you
    have connected**, and passthrough (an edge you run yourself).

    ⛔⛔ **This operation exists because a customer could not see their own accounts at all.** A connected
    CDN account is a provider-account row scoped to your organisation, and until this endpoint the only
    route that read that table was a staff one — so a customer who connected two Cloudflare accounts
    could see neither, and the (now deprecated) `switchSiteCdn`'s body was a boolean that cannot name
    one of two. The account you connect on the Connections page is listed too, as one `own` row.

    ⛔ **An unusable target is LISTED, with its reason, never hidden.** *"My account is not in the list"*
    and *"my account is in the list and says the token was revoked"* send you to two different places,
    and only the second is true. `reason` is a machine key so the client renders the sentence in your
    language.

    ⭐ `changes_nameservers` is the field to render before the customer clicks. A zone-owning CDN assigns
    nameservers **per account**, so a move between two accounts on the *same vendor* still changes the
    delegation your registrar must point at.

    Advisory and read-only: a target listed as available may still fail at swap time because a
    credential was revoked in between, and the swap says so. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSiteCdnTargetsResponse200
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
