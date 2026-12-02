from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_public_house_tags_response_200 import GetPublicHouseTagsResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/house-tags",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> GetPublicHouseTagsResponse200 | None:
    if response.status_code == 200:
        response_200 = GetPublicHouseTagsResponse200.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[GetPublicHouseTagsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[GetPublicHouseTagsResponse200]:
    """The ad networks our own public sites load (public, cached).

     TRACK-ALWAYS (owner 2026-11-08): our own public sites load only the advertising tags of networks we
    use. `networks` lists every platform with an ACTIVE house ad connection (sorted); `tags` is the
    platform tracking hub's public tag id per hub network (`ga4`, `google_ads`, `microsoft_uet`,
    `meta_pixel`, `pinterest_tag`, …). A network in `networks` with no id in `tags` loads only where the
    site carries its own id. Every value is public by nature (page source). Answered from a one-minute
    cache; the public site reads it server-side every five minutes, never per page view.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetPublicHouseTagsResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> GetPublicHouseTagsResponse200 | None:
    """The ad networks our own public sites load (public, cached).

     TRACK-ALWAYS (owner 2026-11-08): our own public sites load only the advertising tags of networks we
    use. `networks` lists every platform with an ACTIVE house ad connection (sorted); `tags` is the
    platform tracking hub's public tag id per hub network (`ga4`, `google_ads`, `microsoft_uet`,
    `meta_pixel`, `pinterest_tag`, …). A network in `networks` with no id in `tags` loads only where the
    site carries its own id. Every value is public by nature (page source). Answered from a one-minute
    cache; the public site reads it server-side every five minutes, never per page view.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetPublicHouseTagsResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[GetPublicHouseTagsResponse200]:
    """The ad networks our own public sites load (public, cached).

     TRACK-ALWAYS (owner 2026-11-08): our own public sites load only the advertising tags of networks we
    use. `networks` lists every platform with an ACTIVE house ad connection (sorted); `tags` is the
    platform tracking hub's public tag id per hub network (`ga4`, `google_ads`, `microsoft_uet`,
    `meta_pixel`, `pinterest_tag`, …). A network in `networks` with no id in `tags` loads only where the
    site carries its own id. Every value is public by nature (page source). Answered from a one-minute
    cache; the public site reads it server-side every five minutes, never per page view.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetPublicHouseTagsResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> GetPublicHouseTagsResponse200 | None:
    """The ad networks our own public sites load (public, cached).

     TRACK-ALWAYS (owner 2026-11-08): our own public sites load only the advertising tags of networks we
    use. `networks` lists every platform with an ACTIVE house ad connection (sorted); `tags` is the
    platform tracking hub's public tag id per hub network (`ga4`, `google_ads`, `microsoft_uet`,
    `meta_pixel`, `pinterest_tag`, …). A network in `networks` with no id in `tags` loads only where the
    site carries its own id. Every value is public by nature (page source). Answered from a one-minute
    cache; the public site reads it server-side every five minutes, never per page view.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetPublicHouseTagsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
