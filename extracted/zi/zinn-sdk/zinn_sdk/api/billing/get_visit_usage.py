from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.visit_usage import VisitUsage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/usage/visits",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | VisitUsage | None:
    if response.status_code == 200:
        response_200 = VisitUsage.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | VisitUsage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | VisitUsage]:
    """Get the organisation's metered visits and any overage charge.

     Billable page views for the current billing period against the plan's `monthly_visits` allowance,
    plus the overage that has accrued. Requires `billing.view` rather than `sites.view`: this endpoint's
    distinguishing content is a **charge**, and a teammate granted site access to publish content should
    not thereby learn what the account is about to be invoiced.

    **Over the allowance, the site keeps serving** (owner ruling 2026-08-11). Nothing is throttled,
    suspended or refused for being popular. **Since P1-124 (owner answers A194 and A288, 2026-11-16) the
    excess is NOT billed in arrears**: it is measured (`overBy`, `overLimit`) and priced at nothing, so
    `overageBlocks` is `0` and `overageAmountMinor` / `overageCurrency` are `null`. A plan change is the
    remedy offered until a visits pack price is approved.

    **The first partial period is pro-rated.** Metering began on 2026-08-11 and nothing before it can be
    measured, so a period that started earlier has its allowance scaled to the part actually observed
    and `prorated` is `true` — otherwise a customer would be billed for a gap in our own
    instrumentation. `fullAllowance` carries the unscaled monthly figure so the UI can show both.

    `overageAmountMinor` and `overageCurrency` are `null` **together** when no overage rate is in force.
    That is a real state and it is not zero: "not yet priced" and "costs nothing" are different facts,
    and only one of them is safe to show a customer as a bill.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisitUsage]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | VisitUsage | None:
    """Get the organisation's metered visits and any overage charge.

     Billable page views for the current billing period against the plan's `monthly_visits` allowance,
    plus the overage that has accrued. Requires `billing.view` rather than `sites.view`: this endpoint's
    distinguishing content is a **charge**, and a teammate granted site access to publish content should
    not thereby learn what the account is about to be invoiced.

    **Over the allowance, the site keeps serving** (owner ruling 2026-08-11). Nothing is throttled,
    suspended or refused for being popular. **Since P1-124 (owner answers A194 and A288, 2026-11-16) the
    excess is NOT billed in arrears**: it is measured (`overBy`, `overLimit`) and priced at nothing, so
    `overageBlocks` is `0` and `overageAmountMinor` / `overageCurrency` are `null`. A plan change is the
    remedy offered until a visits pack price is approved.

    **The first partial period is pro-rated.** Metering began on 2026-08-11 and nothing before it can be
    measured, so a period that started earlier has its allowance scaled to the part actually observed
    and `prorated` is `true` — otherwise a customer would be billed for a gap in our own
    instrumentation. `fullAllowance` carries the unscaled monthly figure so the UI can show both.

    `overageAmountMinor` and `overageCurrency` are `null` **together** when no overage rate is in force.
    That is a real state and it is not zero: "not yet priced" and "costs nothing" are different facts,
    and only one of them is safe to show a customer as a bill.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisitUsage
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | VisitUsage]:
    """Get the organisation's metered visits and any overage charge.

     Billable page views for the current billing period against the plan's `monthly_visits` allowance,
    plus the overage that has accrued. Requires `billing.view` rather than `sites.view`: this endpoint's
    distinguishing content is a **charge**, and a teammate granted site access to publish content should
    not thereby learn what the account is about to be invoiced.

    **Over the allowance, the site keeps serving** (owner ruling 2026-08-11). Nothing is throttled,
    suspended or refused for being popular. **Since P1-124 (owner answers A194 and A288, 2026-11-16) the
    excess is NOT billed in arrears**: it is measured (`overBy`, `overLimit`) and priced at nothing, so
    `overageBlocks` is `0` and `overageAmountMinor` / `overageCurrency` are `null`. A plan change is the
    remedy offered until a visits pack price is approved.

    **The first partial period is pro-rated.** Metering began on 2026-08-11 and nothing before it can be
    measured, so a period that started earlier has its allowance scaled to the part actually observed
    and `prorated` is `true` — otherwise a customer would be billed for a gap in our own
    instrumentation. `fullAllowance` carries the unscaled monthly figure so the UI can show both.

    `overageAmountMinor` and `overageCurrency` are `null` **together** when no overage rate is in force.
    That is a real state and it is not zero: "not yet priced" and "costs nothing" are different facts,
    and only one of them is safe to show a customer as a bill.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisitUsage]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | VisitUsage | None:
    """Get the organisation's metered visits and any overage charge.

     Billable page views for the current billing period against the plan's `monthly_visits` allowance,
    plus the overage that has accrued. Requires `billing.view` rather than `sites.view`: this endpoint's
    distinguishing content is a **charge**, and a teammate granted site access to publish content should
    not thereby learn what the account is about to be invoiced.

    **Over the allowance, the site keeps serving** (owner ruling 2026-08-11). Nothing is throttled,
    suspended or refused for being popular. **Since P1-124 (owner answers A194 and A288, 2026-11-16) the
    excess is NOT billed in arrears**: it is measured (`overBy`, `overLimit`) and priced at nothing, so
    `overageBlocks` is `0` and `overageAmountMinor` / `overageCurrency` are `null`. A plan change is the
    remedy offered until a visits pack price is approved.

    **The first partial period is pro-rated.** Metering began on 2026-08-11 and nothing before it can be
    measured, so a period that started earlier has its allowance scaled to the part actually observed
    and `prorated` is `true` — otherwise a customer would be billed for a gap in our own
    instrumentation. `fullAllowance` carries the unscaled monthly figure so the UI can show both.

    `overageAmountMinor` and `overageCurrency` are `null` **together** when no overage rate is in force.
    That is a real state and it is not zero: "not yet priced" and "costs nothing" are different facts,
    and only one of them is safe to show a customer as a bill.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisitUsage
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
