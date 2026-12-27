from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.aged_domain_detail import AgedDomainDetail
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    domain_id: UUID,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/aged-domains/{domain_id}".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgedDomainDetail | Error | None:
    if response.status_code == 200:
        response_200 = AgedDomainDetail.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgedDomainDetail | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[AgedDomainDetail | Error]:
    """One aged domain — every figure we hold, its live check, similar domains (signed in).

     Everything V1's `/domains/domain/<pk>` shows — DR/DA/TF/CF/RD, monthly traffic, indexed / Wikipedia
    / Google News, language, categories, description, possible use, history from (`date_added_on`) —
    plus the last LIVE availability answer (`live`), the price in the organisation's billing currency as
    an approximation (`price_local`, plain conversion; a euro or pound basket is charged this same
    conversion, any other US dollars), a Wayback Machine link and up to six similar domains on sale
    (same first category, nearest DR). A sold domain still answers, with `available: false`, so an old
    link says so and offers others. `enquire_only` is true when the source marks it or its price is
    above the shop settings' self-serve ceiling. FIXQUEUE r98: `description` (the supplier's English) is
    served in the reader's language — `locale` when supported, else the account's — translated on the
    first view of a domain on sale and cached by content hash; a slow or failed translation answers the
    English.

    Args:
        domain_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgedDomainDetail | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> AgedDomainDetail | Error | None:
    """One aged domain — every figure we hold, its live check, similar domains (signed in).

     Everything V1's `/domains/domain/<pk>` shows — DR/DA/TF/CF/RD, monthly traffic, indexed / Wikipedia
    / Google News, language, categories, description, possible use, history from (`date_added_on`) —
    plus the last LIVE availability answer (`live`), the price in the organisation's billing currency as
    an approximation (`price_local`, plain conversion; a euro or pound basket is charged this same
    conversion, any other US dollars), a Wayback Machine link and up to six similar domains on sale
    (same first category, nearest DR). A sold domain still answers, with `available: false`, so an old
    link says so and offers others. `enquire_only` is true when the source marks it or its price is
    above the shop settings' self-serve ceiling. FIXQUEUE r98: `description` (the supplier's English) is
    served in the reader's language — `locale` when supported, else the account's — translated on the
    first view of a domain on sale and cached by content hash; a slow or failed translation answers the
    English.

    Args:
        domain_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgedDomainDetail | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[AgedDomainDetail | Error]:
    """One aged domain — every figure we hold, its live check, similar domains (signed in).

     Everything V1's `/domains/domain/<pk>` shows — DR/DA/TF/CF/RD, monthly traffic, indexed / Wikipedia
    / Google News, language, categories, description, possible use, history from (`date_added_on`) —
    plus the last LIVE availability answer (`live`), the price in the organisation's billing currency as
    an approximation (`price_local`, plain conversion; a euro or pound basket is charged this same
    conversion, any other US dollars), a Wayback Machine link and up to six similar domains on sale
    (same first category, nearest DR). A sold domain still answers, with `available: false`, so an old
    link says so and offers others. `enquire_only` is true when the source marks it or its price is
    above the shop settings' self-serve ceiling. FIXQUEUE r98: `description` (the supplier's English) is
    served in the reader's language — `locale` when supported, else the account's — translated on the
    first view of a domain on sale and cached by content hash; a slow or failed translation answers the
    English.

    Args:
        domain_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgedDomainDetail | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> AgedDomainDetail | Error | None:
    """One aged domain — every figure we hold, its live check, similar domains (signed in).

     Everything V1's `/domains/domain/<pk>` shows — DR/DA/TF/CF/RD, monthly traffic, indexed / Wikipedia
    / Google News, language, categories, description, possible use, history from (`date_added_on`) —
    plus the last LIVE availability answer (`live`), the price in the organisation's billing currency as
    an approximation (`price_local`, plain conversion; a euro or pound basket is charged this same
    conversion, any other US dollars), a Wayback Machine link and up to six similar domains on sale
    (same first category, nearest DR). A sold domain still answers, with `available: false`, so an old
    link says so and offers others. `enquire_only` is true when the source marks it or its price is
    above the shop settings' self-serve ceiling. FIXQUEUE r98: `description` (the supplier's English) is
    served in the reader's language — `locale` when supported, else the account's — translated on the
    first view of a domain on sale and cached by content hash; a slow or failed translation answers the
    English.

    Args:
        domain_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgedDomainDetail | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            locale=locale,
        )
    ).parsed
