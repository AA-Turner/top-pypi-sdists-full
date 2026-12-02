from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delete_ads_site_tag_first_party_response_200 import DeleteAdsSiteTagFirstPartyResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    tag_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/ads/site-tags/{tag_id}/first-party".format(
            tag_id=quote(str(tag_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | DeleteAdsSiteTagFirstPartyResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DeleteAdsSiteTagFirstPartyResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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
) -> Response[Any | DeleteAdsSiteTagFirstPartyResponse200 | Error]:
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
) -> Response[Any | DeleteAdsSiteTagFirstPartyResponse200 | Error]:
    """Remove the first-party route, Worker and stored token.

     Gated on `ads.manage`; audit-logged (`ads.first_party_removed`). `removed_at_edge` is false when the
    stored token no longer works: our record and token are gone, and the customer deletes the `zinn-
    ads-…` Worker in their Cloudflare dashboard. A temporary Cloudflare failure changes nothing (503) so
    the call can be retried. 204 when there was nothing to remove.

    Args:
        tag_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | DeleteAdsSiteTagFirstPartyResponse200 | Error]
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
) -> Any | DeleteAdsSiteTagFirstPartyResponse200 | Error | None:
    """Remove the first-party route, Worker and stored token.

     Gated on `ads.manage`; audit-logged (`ads.first_party_removed`). `removed_at_edge` is false when the
    stored token no longer works: our record and token are gone, and the customer deletes the `zinn-
    ads-…` Worker in their Cloudflare dashboard. A temporary Cloudflare failure changes nothing (503) so
    the call can be retried. 204 when there was nothing to remove.

    Args:
        tag_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | DeleteAdsSiteTagFirstPartyResponse200 | Error
    """

    return sync_detailed(
        tag_id=tag_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | DeleteAdsSiteTagFirstPartyResponse200 | Error]:
    """Remove the first-party route, Worker and stored token.

     Gated on `ads.manage`; audit-logged (`ads.first_party_removed`). `removed_at_edge` is false when the
    stored token no longer works: our record and token are gone, and the customer deletes the `zinn-
    ads-…` Worker in their Cloudflare dashboard. A temporary Cloudflare failure changes nothing (503) so
    the call can be retried. 204 when there was nothing to remove.

    Args:
        tag_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | DeleteAdsSiteTagFirstPartyResponse200 | Error]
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
) -> Any | DeleteAdsSiteTagFirstPartyResponse200 | Error | None:
    """Remove the first-party route, Worker and stored token.

     Gated on `ads.manage`; audit-logged (`ads.first_party_removed`). `removed_at_edge` is false when the
    stored token no longer works: our record and token are gone, and the customer deletes the `zinn-
    ads-…` Worker in their Cloudflare dashboard. A temporary Cloudflare failure changes nothing (503) so
    the call can be retried. 204 when there was nothing to remove.

    Args:
        tag_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | DeleteAdsSiteTagFirstPartyResponse200 | Error
    """

    return (
        await asyncio_detailed(
            tag_id=tag_id,
            client=client,
        )
    ).parsed
