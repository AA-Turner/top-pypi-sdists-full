from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.start_seo_tools_trial_response_201 import StartSeoToolsTrialResponse201
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-tools/trial",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StartSeoToolsTrialResponse201 | None:
    if response.status_code == 201:
        response_201 = StartSeoToolsTrialResponse201.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StartSeoToolsTrialResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StartSeoToolsTrialResponse201]:
    """Start the SEO tools 7-day free trial.

     Grants the Starter plan of every SEO tool (rank tracking, keyword research, site audit, backlinks,
    domain overview, index checker, local rankings, brand mentions, client reports, footprint checker
    and domain alerts) free for 7 days, no card. Each stops granting at the end; nothing is charged, and
    the most one trial can cost us at the data vendor is capped. `404` when no tool is on sale; `409`
    when the organisation already had the trial or already has an SEO tool. Audit-logged.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartSeoToolsTrialResponse201]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | StartSeoToolsTrialResponse201 | None:
    """Start the SEO tools 7-day free trial.

     Grants the Starter plan of every SEO tool (rank tracking, keyword research, site audit, backlinks,
    domain overview, index checker, local rankings, brand mentions, client reports, footprint checker
    and domain alerts) free for 7 days, no card. Each stops granting at the end; nothing is charged, and
    the most one trial can cost us at the data vendor is capped. `404` when no tool is on sale; `409`
    when the organisation already had the trial or already has an SEO tool. Audit-logged.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartSeoToolsTrialResponse201
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StartSeoToolsTrialResponse201]:
    """Start the SEO tools 7-day free trial.

     Grants the Starter plan of every SEO tool (rank tracking, keyword research, site audit, backlinks,
    domain overview, index checker, local rankings, brand mentions, client reports, footprint checker
    and domain alerts) free for 7 days, no card. Each stops granting at the end; nothing is charged, and
    the most one trial can cost us at the data vendor is capped. `404` when no tool is on sale; `409`
    when the organisation already had the trial or already has an SEO tool. Audit-logged.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartSeoToolsTrialResponse201]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | StartSeoToolsTrialResponse201 | None:
    """Start the SEO tools 7-day free trial.

     Grants the Starter plan of every SEO tool (rank tracking, keyword research, site audit, backlinks,
    domain overview, index checker, local rankings, brand mentions, client reports, footprint checker
    and domain alerts) free for 7 days, no card. Each stops granting at the end; nothing is charged, and
    the most one trial can cost us at the data vendor is capped. `404` when no tool is on sale; `409`
    when the organisation already had the trial or already has an SEO tool. Audit-logged.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartSeoToolsTrialResponse201
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
