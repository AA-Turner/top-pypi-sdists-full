from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.extra_tier_change_envelope import ExtraTierChangeEnvelope
from ...models.schedule_extra_tier_switch_body import ScheduleExtraTierSwitchBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    code: str,
    *,
    body: ScheduleExtraTierSwitchBody | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_site_id: str | Unset = UNSET
    if not isinstance(site_id, Unset):
        json_site_id = str(site_id)
    params["site_id"] = json_site_id

    json_mailbox_id: str | Unset = UNSET
    if not isinstance(mailbox_id, Unset):
        json_mailbox_id = str(mailbox_id)
    params["mailbox_id"] = json_mailbox_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/extras/{code}/tier-change".format(
            code=quote(str(code), safe=""),
        ),
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ExtraTierChangeEnvelope | None:
    if response.status_code == 200:
        response_200 = ExtraTierChangeEnvelope.from_dict(response.json())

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
) -> Response[Error | ExtraTierChangeEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: ScheduleExtraTierSwitchBody | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
) -> Response[Error | ExtraTierChangeEnvelope]:
    """Choose this smaller SEO tool tier for the next renewal.

     Q321 (V1 parity: *"lowering is chosen for the renewal and costs nothing now"*). Records that the
    tier of the same tool the organisation holds renews as this SMALLER tier. Nothing is charged and
    nothing changes today: the held tier keeps working until `renews_on`, when a purchase of this tier
    replaces it and its period price is billed in place of the old renewal — same day, term and
    currency, with the SEO bundle and yearly savings applied as for any renewal. Idempotent; choosing
    another smaller tier replaces the choice. `422 refusal.extras.tierSwitchIsUpgrade` when this tier is
    bigger (buy it instead), `refusal.extras.tierSwitchNothingHeld` when no other tier of the tool is
    held. Requires `billing.payment.manage`.

    Args:
        code (str):
        site_id (UUID | Unset):
        mailbox_id (UUID | Unset):
        body (ScheduleExtraTierSwitchBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExtraTierChangeEnvelope]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
        site_id=site_id,
        mailbox_id=mailbox_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: ScheduleExtraTierSwitchBody | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
) -> Error | ExtraTierChangeEnvelope | None:
    """Choose this smaller SEO tool tier for the next renewal.

     Q321 (V1 parity: *"lowering is chosen for the renewal and costs nothing now"*). Records that the
    tier of the same tool the organisation holds renews as this SMALLER tier. Nothing is charged and
    nothing changes today: the held tier keeps working until `renews_on`, when a purchase of this tier
    replaces it and its period price is billed in place of the old renewal — same day, term and
    currency, with the SEO bundle and yearly savings applied as for any renewal. Idempotent; choosing
    another smaller tier replaces the choice. `422 refusal.extras.tierSwitchIsUpgrade` when this tier is
    bigger (buy it instead), `refusal.extras.tierSwitchNothingHeld` when no other tier of the tool is
    held. Requires `billing.payment.manage`.

    Args:
        code (str):
        site_id (UUID | Unset):
        mailbox_id (UUID | Unset):
        body (ScheduleExtraTierSwitchBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExtraTierChangeEnvelope
    """

    return sync_detailed(
        code=code,
        client=client,
        body=body,
        site_id=site_id,
        mailbox_id=mailbox_id,
    ).parsed


async def asyncio_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: ScheduleExtraTierSwitchBody | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
) -> Response[Error | ExtraTierChangeEnvelope]:
    """Choose this smaller SEO tool tier for the next renewal.

     Q321 (V1 parity: *"lowering is chosen for the renewal and costs nothing now"*). Records that the
    tier of the same tool the organisation holds renews as this SMALLER tier. Nothing is charged and
    nothing changes today: the held tier keeps working until `renews_on`, when a purchase of this tier
    replaces it and its period price is billed in place of the old renewal — same day, term and
    currency, with the SEO bundle and yearly savings applied as for any renewal. Idempotent; choosing
    another smaller tier replaces the choice. `422 refusal.extras.tierSwitchIsUpgrade` when this tier is
    bigger (buy it instead), `refusal.extras.tierSwitchNothingHeld` when no other tier of the tool is
    held. Requires `billing.payment.manage`.

    Args:
        code (str):
        site_id (UUID | Unset):
        mailbox_id (UUID | Unset):
        body (ScheduleExtraTierSwitchBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExtraTierChangeEnvelope]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
        site_id=site_id,
        mailbox_id=mailbox_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: ScheduleExtraTierSwitchBody | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
) -> Error | ExtraTierChangeEnvelope | None:
    """Choose this smaller SEO tool tier for the next renewal.

     Q321 (V1 parity: *"lowering is chosen for the renewal and costs nothing now"*). Records that the
    tier of the same tool the organisation holds renews as this SMALLER tier. Nothing is charged and
    nothing changes today: the held tier keeps working until `renews_on`, when a purchase of this tier
    replaces it and its period price is billed in place of the old renewal — same day, term and
    currency, with the SEO bundle and yearly savings applied as for any renewal. Idempotent; choosing
    another smaller tier replaces the choice. `422 refusal.extras.tierSwitchIsUpgrade` when this tier is
    bigger (buy it instead), `refusal.extras.tierSwitchNothingHeld` when no other tier of the tool is
    held. Requires `billing.payment.manage`.

    Args:
        code (str):
        site_id (UUID | Unset):
        mailbox_id (UUID | Unset):
        body (ScheduleExtraTierSwitchBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExtraTierChangeEnvelope
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
            body=body,
            site_id=site_id,
            mailbox_id=mailbox_id,
        )
    ).parsed
