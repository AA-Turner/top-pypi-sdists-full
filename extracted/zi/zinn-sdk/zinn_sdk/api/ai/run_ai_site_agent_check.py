from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_site_agent_check import AiSiteAgentCheck
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ai/site-agent/sites/{site_id}/check".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiSiteAgentCheck | Error | None:
    if response.status_code == 200:
        response_200 = AiSiteAgentCheck.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = AiSiteAgentCheck.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AiSiteAgentCheck | Error]:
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
) -> Response[AiSiteAgentCheck | Error]:
    """Read this site's server, diagnose it, and fix what the customer allows.

     Reads the site's live server — error log, PHP faults, slow queries, disk and memory — diagnoses what
    is wrong, and applies the fixes this customer has allowed to run unattended. Fixes they have asked
    to be asked about come back in `offered` with the finding that triggered them, so the screen can
    show the button.

    Log text is **redacted before it leaves the server**: visitor IP addresses, email addresses, tokens,
    keys and passwords are masked, and `logs.sources[].masked` reports how many runs of each kind were
    removed. On our own fleet the server-wide error log is filtered to this account on the host, so
    another tenant's lines are never transferred at all.

    A source that could not be read is returned with `state: unavailable` and a reason, **never
    omitted** — "we found nothing wrong" and "we could not look" are different answers and only one of
    them is reassuring. `incomplete` is true whenever any source is in that state.

    Counts against the monthly allowance. A `402` means the allowance is exhausted or the account is not
    in good standing; the body carries the allowance and a message. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiSiteAgentCheck | Error]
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
) -> AiSiteAgentCheck | Error | None:
    """Read this site's server, diagnose it, and fix what the customer allows.

     Reads the site's live server — error log, PHP faults, slow queries, disk and memory — diagnoses what
    is wrong, and applies the fixes this customer has allowed to run unattended. Fixes they have asked
    to be asked about come back in `offered` with the finding that triggered them, so the screen can
    show the button.

    Log text is **redacted before it leaves the server**: visitor IP addresses, email addresses, tokens,
    keys and passwords are masked, and `logs.sources[].masked` reports how many runs of each kind were
    removed. On our own fleet the server-wide error log is filtered to this account on the host, so
    another tenant's lines are never transferred at all.

    A source that could not be read is returned with `state: unavailable` and a reason, **never
    omitted** — "we found nothing wrong" and "we could not look" are different answers and only one of
    them is reassuring. `incomplete` is true whenever any source is in that state.

    Counts against the monthly allowance. A `402` means the allowance is exhausted or the account is not
    in good standing; the body carries the allowance and a message. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiSiteAgentCheck | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AiSiteAgentCheck | Error]:
    """Read this site's server, diagnose it, and fix what the customer allows.

     Reads the site's live server — error log, PHP faults, slow queries, disk and memory — diagnoses what
    is wrong, and applies the fixes this customer has allowed to run unattended. Fixes they have asked
    to be asked about come back in `offered` with the finding that triggered them, so the screen can
    show the button.

    Log text is **redacted before it leaves the server**: visitor IP addresses, email addresses, tokens,
    keys and passwords are masked, and `logs.sources[].masked` reports how many runs of each kind were
    removed. On our own fleet the server-wide error log is filtered to this account on the host, so
    another tenant's lines are never transferred at all.

    A source that could not be read is returned with `state: unavailable` and a reason, **never
    omitted** — "we found nothing wrong" and "we could not look" are different answers and only one of
    them is reassuring. `incomplete` is true whenever any source is in that state.

    Counts against the monthly allowance. A `402` means the allowance is exhausted or the account is not
    in good standing; the body carries the allowance and a message. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiSiteAgentCheck | Error]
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
) -> AiSiteAgentCheck | Error | None:
    """Read this site's server, diagnose it, and fix what the customer allows.

     Reads the site's live server — error log, PHP faults, slow queries, disk and memory — diagnoses what
    is wrong, and applies the fixes this customer has allowed to run unattended. Fixes they have asked
    to be asked about come back in `offered` with the finding that triggered them, so the screen can
    show the button.

    Log text is **redacted before it leaves the server**: visitor IP addresses, email addresses, tokens,
    keys and passwords are masked, and `logs.sources[].masked` reports how many runs of each kind were
    removed. On our own fleet the server-wide error log is filtered to this account on the host, so
    another tenant's lines are never transferred at all.

    A source that could not be read is returned with `state: unavailable` and a reason, **never
    omitted** — "we found nothing wrong" and "we could not look" are different answers and only one of
    them is reassuring. `incomplete` is true whenever any source is in that state.

    Counts against the monthly allowance. A `402` means the allowance is exhausted or the account is not
    in good standing; the body carries the allowance and a message. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiSiteAgentCheck | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
