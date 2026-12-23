from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_ai_readiness_fix_plan import SiteAiReadinessFixPlan
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/ai-readiness/fix-plan".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteAiReadinessFixPlan | None:
    if response.status_code == 200:
        response_200 = SiteAiReadinessFixPlan.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteAiReadinessFixPlan]:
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
) -> Response[Error | SiteAiReadinessFixPlan]:
    """Turn the site's latest AI agent readiness report into fix tasks, a brief and a cost.

     Every failed finding of the latest run as a task (`free` = we write it now at no cost, `change` =
    Build with Zinn® changes the site, `cannot_fix` = outside the site), the brief the builder starts
    from (at most 2,000 characters, whole tasks only) and the worst-case cost of the paid changes with
    who pays (`paid_by`); billing is actual usage. Spends nothing. 409 with a refusal key when the site
    was never measured or the report is out of date. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteAiReadinessFixPlan]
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
) -> Error | SiteAiReadinessFixPlan | None:
    """Turn the site's latest AI agent readiness report into fix tasks, a brief and a cost.

     Every failed finding of the latest run as a task (`free` = we write it now at no cost, `change` =
    Build with Zinn® changes the site, `cannot_fix` = outside the site), the brief the builder starts
    from (at most 2,000 characters, whole tasks only) and the worst-case cost of the paid changes with
    who pays (`paid_by`); billing is actual usage. Spends nothing. 409 with a refusal key when the site
    was never measured or the report is out of date. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteAiReadinessFixPlan
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteAiReadinessFixPlan]:
    """Turn the site's latest AI agent readiness report into fix tasks, a brief and a cost.

     Every failed finding of the latest run as a task (`free` = we write it now at no cost, `change` =
    Build with Zinn® changes the site, `cannot_fix` = outside the site), the brief the builder starts
    from (at most 2,000 characters, whole tasks only) and the worst-case cost of the paid changes with
    who pays (`paid_by`); billing is actual usage. Spends nothing. 409 with a refusal key when the site
    was never measured or the report is out of date. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteAiReadinessFixPlan]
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
) -> Error | SiteAiReadinessFixPlan | None:
    """Turn the site's latest AI agent readiness report into fix tasks, a brief and a cost.

     Every failed finding of the latest run as a task (`free` = we write it now at no cost, `change` =
    Build with Zinn® changes the site, `cannot_fix` = outside the site), the brief the builder starts
    from (at most 2,000 characters, whole tasks only) and the worst-case cost of the paid changes with
    who pays (`paid_by`); billing is actual usage. Spends nothing. 409 with a refusal key when the site
    was never measured or the report is out of date. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteAiReadinessFixPlan
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
