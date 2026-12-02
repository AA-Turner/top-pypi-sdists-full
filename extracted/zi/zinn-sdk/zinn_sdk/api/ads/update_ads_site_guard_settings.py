from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.update_ads_site_guard_settings_body import UpdateAdsSiteGuardSettingsBody
from ...models.update_ads_site_guard_settings_response_200 import UpdateAdsSiteGuardSettingsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: UpdateAdsSiteGuardSettingsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/ads/connections/{connection_id}/site-guard-settings".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateAdsSiteGuardSettingsResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateAdsSiteGuardSettingsResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UpdateAdsSiteGuardSettingsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsSiteGuardSettingsBody,
) -> Response[Error | UpdateAdsSiteGuardSettingsResponse200]:
    """Hosting-aware ads — the switch and thresholds (za-207).

     Gated on `ads.manage`; audit action `ads.site_guard_settings` (before/after). A partial update of
    the customer's own values; `reset: true` restores every recommended value. Every guard of the
    account is re-judged on Temporal against the site's state now. Refusal `siteGuardInvalid` (422)
    names the field outside its bounds (docs/1006 §64a).

    Args:
        connection_id (UUID):
        body (UpdateAdsSiteGuardSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdsSiteGuardSettingsResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsSiteGuardSettingsBody,
) -> Error | UpdateAdsSiteGuardSettingsResponse200 | None:
    """Hosting-aware ads — the switch and thresholds (za-207).

     Gated on `ads.manage`; audit action `ads.site_guard_settings` (before/after). A partial update of
    the customer's own values; `reset: true` restores every recommended value. Every guard of the
    account is re-judged on Temporal against the site's state now. Refusal `siteGuardInvalid` (422)
    names the field outside its bounds (docs/1006 §64a).

    Args:
        connection_id (UUID):
        body (UpdateAdsSiteGuardSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdsSiteGuardSettingsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsSiteGuardSettingsBody,
) -> Response[Error | UpdateAdsSiteGuardSettingsResponse200]:
    """Hosting-aware ads — the switch and thresholds (za-207).

     Gated on `ads.manage`; audit action `ads.site_guard_settings` (before/after). A partial update of
    the customer's own values; `reset: true` restores every recommended value. Every guard of the
    account is re-judged on Temporal against the site's state now. Refusal `siteGuardInvalid` (422)
    names the field outside its bounds (docs/1006 §64a).

    Args:
        connection_id (UUID):
        body (UpdateAdsSiteGuardSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdsSiteGuardSettingsResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsSiteGuardSettingsBody,
) -> Error | UpdateAdsSiteGuardSettingsResponse200 | None:
    """Hosting-aware ads — the switch and thresholds (za-207).

     Gated on `ads.manage`; audit action `ads.site_guard_settings` (before/after). A partial update of
    the customer's own values; `reset: true` restores every recommended value. Every guard of the
    account is re-judged on Temporal against the site's state now. Refusal `siteGuardInvalid` (422)
    names the field outside its bounds (docs/1006 §64a).

    Args:
        connection_id (UUID):
        body (UpdateAdsSiteGuardSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdsSiteGuardSettingsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
