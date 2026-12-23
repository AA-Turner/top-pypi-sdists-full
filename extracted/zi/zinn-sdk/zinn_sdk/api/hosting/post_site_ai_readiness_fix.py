from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_ai_readiness_fix import SiteAiReadinessFix
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/ai-readiness/fix".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteAiReadinessFix | None:
    if response.status_code == 201:
        response_201 = SiteAiReadinessFix.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | SiteAiReadinessFix]:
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
) -> Response[Error | SiteAiReadinessFix]:
    """Apply the free AI agent readiness fixes, measure again and compare.

     Writes the free fixes (`/llms.txt` and `/llms-full.txt` built from the site's own pages; no model,
    no credit), re-runs the checker, and returns what was written, the score and each finding before and
    after, and the new fix plan. Paid changes are never made here: they go to Build with Zinn® with the
    plan's brief. 409 with a refusal key when the site was never measured or the report is out of date.
    Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteAiReadinessFix]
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
) -> Error | SiteAiReadinessFix | None:
    """Apply the free AI agent readiness fixes, measure again and compare.

     Writes the free fixes (`/llms.txt` and `/llms-full.txt` built from the site's own pages; no model,
    no credit), re-runs the checker, and returns what was written, the score and each finding before and
    after, and the new fix plan. Paid changes are never made here: they go to Build with Zinn® with the
    plan's brief. 409 with a refusal key when the site was never measured or the report is out of date.
    Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteAiReadinessFix
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteAiReadinessFix]:
    """Apply the free AI agent readiness fixes, measure again and compare.

     Writes the free fixes (`/llms.txt` and `/llms-full.txt` built from the site's own pages; no model,
    no credit), re-runs the checker, and returns what was written, the score and each finding before and
    after, and the new fix plan. Paid changes are never made here: they go to Build with Zinn® with the
    plan's brief. 409 with a refusal key when the site was never measured or the report is out of date.
    Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteAiReadinessFix]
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
) -> Error | SiteAiReadinessFix | None:
    """Apply the free AI agent readiness fixes, measure again and compare.

     Writes the free fixes (`/llms.txt` and `/llms-full.txt` built from the site's own pages; no model,
    no credit), re-runs the checker, and returns what was written, the score and each finding before and
    after, and the new fix plan. Paid changes are never made here: they go to Build with Zinn® with the
    plan's brief. 409 with a refusal key when the site was never measured or the report is out of date.
    Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteAiReadinessFix
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
