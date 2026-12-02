from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_exam_boost import SiteExamBoost
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/exam-boost".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteExamBoost | None:
    if response.status_code == 200:
        response_200 = SiteExamBoost.from_dict(response.json())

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
) -> Response[Error | SiteExamBoost]:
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
) -> Response[Error | SiteExamBoost]:
    """Read a Moodle site's Exam Boost offer, its booking and its history.

     Exam Boost (docs/1160 §8): seven days at double CPU, memory, I/O and entry processes, then the site
    goes back to its plan by itself. The first boost in any twelve months is free for the site; after
    that each costs the `moodle_exam_boost` price (USD 9.99) in the caller's currency. Returns whether
    it is offered for this site (a Moodle site on our own servers), the free allowance, the price, the
    plan limits and the doubled limits, the current or scheduled boost and the last five finished ones.
    Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteExamBoost]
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
) -> Error | SiteExamBoost | None:
    """Read a Moodle site's Exam Boost offer, its booking and its history.

     Exam Boost (docs/1160 §8): seven days at double CPU, memory, I/O and entry processes, then the site
    goes back to its plan by itself. The first boost in any twelve months is free for the site; after
    that each costs the `moodle_exam_boost` price (USD 9.99) in the caller's currency. Returns whether
    it is offered for this site (a Moodle site on our own servers), the free allowance, the price, the
    plan limits and the doubled limits, the current or scheduled boost and the last five finished ones.
    Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteExamBoost
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteExamBoost]:
    """Read a Moodle site's Exam Boost offer, its booking and its history.

     Exam Boost (docs/1160 §8): seven days at double CPU, memory, I/O and entry processes, then the site
    goes back to its plan by itself. The first boost in any twelve months is free for the site; after
    that each costs the `moodle_exam_boost` price (USD 9.99) in the caller's currency. Returns whether
    it is offered for this site (a Moodle site on our own servers), the free allowance, the price, the
    plan limits and the doubled limits, the current or scheduled boost and the last five finished ones.
    Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteExamBoost]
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
) -> Error | SiteExamBoost | None:
    """Read a Moodle site's Exam Boost offer, its booking and its history.

     Exam Boost (docs/1160 §8): seven days at double CPU, memory, I/O and entry processes, then the site
    goes back to its plan by itself. The first boost in any twelve months is free for the site; after
    that each costs the `moodle_exam_boost` price (USD 9.99) in the caller's currency. Returns whether
    it is offered for this site (a Moodle site on our own servers), the free allowance, the price, the
    plan limits and the doubled limits, the current or scheduled boost and the last five finished ones.
    Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteExamBoost
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
