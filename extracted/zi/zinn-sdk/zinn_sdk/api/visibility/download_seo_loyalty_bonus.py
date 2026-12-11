from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    pack_id: UUID,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-autopilot/loyalty-bonus/{pack_id}/download".format(
            pack_id=quote(str(pack_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    pack_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error]:
    """Download a Loyalty bonus pack as a zip.

     `README.txt`, `listing-details.txt` (the brand's name, address, phone, category, descriptions and
    image guidance) and one file per directory under `directories/` with the sign-up link, short steps
    and why the listing is useful. Every sentence is in `locale` (English for a label not yet
    translated). The first download is recorded.

    Args:
        pack_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        pack_id=pack_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pack_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | None:
    """Download a Loyalty bonus pack as a zip.

     `README.txt`, `listing-details.txt` (the brand's name, address, phone, category, descriptions and
    image guidance) and one file per directory under `directories/` with the sign-up link, short steps
    and why the listing is useful. Every sentence is in `locale` (English for a label not yet
    translated). The first download is recorded.

    Args:
        pack_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        pack_id=pack_id,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    pack_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error]:
    """Download a Loyalty bonus pack as a zip.

     `README.txt`, `listing-details.txt` (the brand's name, address, phone, category, descriptions and
    image guidance) and one file per directory under `directories/` with the sign-up link, short steps
    and why the listing is useful. Every sentence is in `locale` (English for a label not yet
    translated). The first download is recorded.

    Args:
        pack_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        pack_id=pack_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pack_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | None:
    """Download a Loyalty bonus pack as a zip.

     `README.txt`, `listing-details.txt` (the brand's name, address, phone, category, descriptions and
    image guidance) and one file per directory under `directories/` with the sign-up link, short steps
    and why the listing is useful. Every sentence is in `locale` (English for a label not yet
    translated). The first download is recorded.

    Args:
        pack_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            pack_id=pack_id,
            client=client,
            locale=locale,
        )
    ).parsed
