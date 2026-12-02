from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.zinn_campaigns_cold_pilots_set import ZinnCampaignsColdPilotsSet
from ...models.zinn_campaigns_cold_settings_envelope import ZinnCampaignsColdSettingsEnvelope
from ...types import Response


def _get_kwargs(
    *,
    body: ZinnCampaignsColdPilotsSet,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/zinn-campaigns/cold/settings",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ZinnCampaignsColdSettingsEnvelope | None:
    if response.status_code == 200:
        response_200 = ZinnCampaignsColdSettingsEnvelope.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ZinnCampaignsColdSettingsEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ZinnCampaignsColdPilotsSet,
) -> Response[Error | ZinnCampaignsColdSettingsEnvelope]:
    """Replace the Cold Outreach pilot list (staff).

     Replaces `pilot_org_ids` (at most 50 organisation ids; duplicates are dropped; every id must name an
    existing organisation, else `422 notAnOrgId`). Audited
    (`email_marketing.cold.settings.pilot_org_ids.set`, with `before` and `after`, under the signed-in
    staff member). `enabled` cannot be changed here: a body carrying it is refused (`422
    coldSettings.enabledNotHere`), even beside a valid `pilot_org_ids`, and nothing is written. Requires
    `billing.entitlement.manage`.

    Args:
        body (ZinnCampaignsColdPilotsSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnCampaignsColdSettingsEnvelope]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ZinnCampaignsColdPilotsSet,
) -> Error | ZinnCampaignsColdSettingsEnvelope | None:
    """Replace the Cold Outreach pilot list (staff).

     Replaces `pilot_org_ids` (at most 50 organisation ids; duplicates are dropped; every id must name an
    existing organisation, else `422 notAnOrgId`). Audited
    (`email_marketing.cold.settings.pilot_org_ids.set`, with `before` and `after`, under the signed-in
    staff member). `enabled` cannot be changed here: a body carrying it is refused (`422
    coldSettings.enabledNotHere`), even beside a valid `pilot_org_ids`, and nothing is written. Requires
    `billing.entitlement.manage`.

    Args:
        body (ZinnCampaignsColdPilotsSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnCampaignsColdSettingsEnvelope
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ZinnCampaignsColdPilotsSet,
) -> Response[Error | ZinnCampaignsColdSettingsEnvelope]:
    """Replace the Cold Outreach pilot list (staff).

     Replaces `pilot_org_ids` (at most 50 organisation ids; duplicates are dropped; every id must name an
    existing organisation, else `422 notAnOrgId`). Audited
    (`email_marketing.cold.settings.pilot_org_ids.set`, with `before` and `after`, under the signed-in
    staff member). `enabled` cannot be changed here: a body carrying it is refused (`422
    coldSettings.enabledNotHere`), even beside a valid `pilot_org_ids`, and nothing is written. Requires
    `billing.entitlement.manage`.

    Args:
        body (ZinnCampaignsColdPilotsSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnCampaignsColdSettingsEnvelope]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ZinnCampaignsColdPilotsSet,
) -> Error | ZinnCampaignsColdSettingsEnvelope | None:
    """Replace the Cold Outreach pilot list (staff).

     Replaces `pilot_org_ids` (at most 50 organisation ids; duplicates are dropped; every id must name an
    existing organisation, else `422 notAnOrgId`). Audited
    (`email_marketing.cold.settings.pilot_org_ids.set`, with `before` and `after`, under the signed-in
    staff member). `enabled` cannot be changed here: a body carrying it is refused (`422
    coldSettings.enabledNotHere`), even beside a valid `pilot_org_ids`, and nothing is written. Requires
    `billing.entitlement.manage`.

    Args:
        body (ZinnCampaignsColdPilotsSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnCampaignsColdSettingsEnvelope
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
