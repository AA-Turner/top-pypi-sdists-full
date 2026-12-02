from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.backlink_link_page import BacklinkLinkPage
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    target_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/targets/{target_id}/backlink-links".format(
            target_id=quote(str(target_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BacklinkLinkPage | Error | None:
    if response.status_code == 200:
        response_200 = BacklinkLinkPage.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BacklinkLinkPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[BacklinkLinkPage | Error]:
    """The individual inbound links for a watched domain.

     The per-link table behind the backlink counts: which page links to you, with what anchor text, how
    strong that page and its domain are, and whether the link is new, lost or broken. The aggregate
    profile answers *how many*; this answers *which*.

    Included with the backlink monitoring the plan already carries — there is no separate add-on to buy.
    `403` when the plan does not include backlink monitoring, and also when the account is not in good
    standing, because this endpoint spends money with the data provider at the moment it is called
    rather than reading a stored row.

    The page size is **not** a query parameter. It is derived in the adapter from the provider's
    measured price table, because it is a spend decision rather than a display preference: the provider
    charges a fixed fee per request plus a much smaller amount per row returned, so one large page costs
    barely more than one small page and paginating in small steps pays the fixed fee every time.

    `total` and `showing` are both returned and they are different facts. A response carrying only the
    list reads as complete however few rows it holds, so a caller that cannot say "showing 100 of
    40,000" would present a page as the whole profile.

    Every rank and score is nullable. `null` means the provider gave no reading; `0` means it measured
    one and it is zero. A missing reading rendered as `0` makes a whole column of links look worthless
    when they are merely unmeasured.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BacklinkLinkPage | Error]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
) -> BacklinkLinkPage | Error | None:
    """The individual inbound links for a watched domain.

     The per-link table behind the backlink counts: which page links to you, with what anchor text, how
    strong that page and its domain are, and whether the link is new, lost or broken. The aggregate
    profile answers *how many*; this answers *which*.

    Included with the backlink monitoring the plan already carries — there is no separate add-on to buy.
    `403` when the plan does not include backlink monitoring, and also when the account is not in good
    standing, because this endpoint spends money with the data provider at the moment it is called
    rather than reading a stored row.

    The page size is **not** a query parameter. It is derived in the adapter from the provider's
    measured price table, because it is a spend decision rather than a display preference: the provider
    charges a fixed fee per request plus a much smaller amount per row returned, so one large page costs
    barely more than one small page and paginating in small steps pays the fixed fee every time.

    `total` and `showing` are both returned and they are different facts. A response carrying only the
    list reads as complete however few rows it holds, so a caller that cannot say "showing 100 of
    40,000" would present a page as the whole profile.

    Every rank and score is nullable. `null` means the provider gave no reading; `0` means it measured
    one and it is zero. A missing reading rendered as `0` makes a whole column of links look worthless
    when they are merely unmeasured.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BacklinkLinkPage | Error
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[BacklinkLinkPage | Error]:
    """The individual inbound links for a watched domain.

     The per-link table behind the backlink counts: which page links to you, with what anchor text, how
    strong that page and its domain are, and whether the link is new, lost or broken. The aggregate
    profile answers *how many*; this answers *which*.

    Included with the backlink monitoring the plan already carries — there is no separate add-on to buy.
    `403` when the plan does not include backlink monitoring, and also when the account is not in good
    standing, because this endpoint spends money with the data provider at the moment it is called
    rather than reading a stored row.

    The page size is **not** a query parameter. It is derived in the adapter from the provider's
    measured price table, because it is a spend decision rather than a display preference: the provider
    charges a fixed fee per request plus a much smaller amount per row returned, so one large page costs
    barely more than one small page and paginating in small steps pays the fixed fee every time.

    `total` and `showing` are both returned and they are different facts. A response carrying only the
    list reads as complete however few rows it holds, so a caller that cannot say "showing 100 of
    40,000" would present a page as the whole profile.

    Every rank and score is nullable. `null` means the provider gave no reading; `0` means it measured
    one and it is zero. A missing reading rendered as `0` makes a whole column of links look worthless
    when they are merely unmeasured.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BacklinkLinkPage | Error]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
) -> BacklinkLinkPage | Error | None:
    """The individual inbound links for a watched domain.

     The per-link table behind the backlink counts: which page links to you, with what anchor text, how
    strong that page and its domain are, and whether the link is new, lost or broken. The aggregate
    profile answers *how many*; this answers *which*.

    Included with the backlink monitoring the plan already carries — there is no separate add-on to buy.
    `403` when the plan does not include backlink monitoring, and also when the account is not in good
    standing, because this endpoint spends money with the data provider at the moment it is called
    rather than reading a stored row.

    The page size is **not** a query parameter. It is derived in the adapter from the provider's
    measured price table, because it is a spend decision rather than a display preference: the provider
    charges a fixed fee per request plus a much smaller amount per row returned, so one large page costs
    barely more than one small page and paginating in small steps pays the fixed fee every time.

    `total` and `showing` are both returned and they are different facts. A response carrying only the
    list reads as complete however few rows it holds, so a caller that cannot say "showing 100 of
    40,000" would present a page as the whole profile.

    Every rank and score is nullable. `null` means the provider gave no reading; `0` means it measured
    one and it is zero. A missing reading rendered as `0` makes a whole column of links look worthless
    when they are merely unmeasured.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BacklinkLinkPage | Error
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
        )
    ).parsed
