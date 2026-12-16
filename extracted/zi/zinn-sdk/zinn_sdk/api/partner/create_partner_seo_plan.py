from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_seo_plan import PartnerSeoPlan
from ...models.partner_seo_plan_create import PartnerSeoPlanCreate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    external_id: str,
    *,
    body: PartnerSeoPlanCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/seo-autopilot-plans".format(
            external_id=quote(str(external_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PartnerSeoPlan | None:
    if response.status_code == 200:
        response_200 = PartnerSeoPlan.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = PartnerSeoPlan.from_dict(response.json())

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
) -> Response[Error | PartnerSeoPlan]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSeoPlanCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | PartnerSeoPlan]:
    """Start a monthly SEO Autopilot plan you bill your customer for, period 1 on your statement.

     Period 1 starts today (UTC) and is settled on your account at the catalogue price, which is then
    LOCKED for plain renewals. `Idempotency-Key` is **required** (your subscription number): the same
    key and body returns the same plan with `200`; the same key with another body is `409
    idempotency_key_reused`. A TEST customer's plan is validated in full and bills nothing. Refusals
    (`422`) are the add-on order codes plus `plan_exists` (that brand host already has a live SEO
    Autopilot-family plan, held by any customer of any channel; who is never said) and `niche` (an adult
    or gambling brand needs the niche variant). Events `seo_plan.*` on `/v1/partner/events`. Requires
    `partner.seo_autopilot`.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerSeoPlanCreate): A monthly SEO Autopilot plan you bill your customer for (plan
            API).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSeoPlan]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSeoPlanCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | PartnerSeoPlan | None:
    """Start a monthly SEO Autopilot plan you bill your customer for, period 1 on your statement.

     Period 1 starts today (UTC) and is settled on your account at the catalogue price, which is then
    LOCKED for plain renewals. `Idempotency-Key` is **required** (your subscription number): the same
    key and body returns the same plan with `200`; the same key with another body is `409
    idempotency_key_reused`. A TEST customer's plan is validated in full and bills nothing. Refusals
    (`422`) are the add-on order codes plus `plan_exists` (that brand host already has a live SEO
    Autopilot-family plan, held by any customer of any channel; who is never said) and `niche` (an adult
    or gambling brand needs the niche variant). Events `seo_plan.*` on `/v1/partner/events`. Requires
    `partner.seo_autopilot`.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerSeoPlanCreate): A monthly SEO Autopilot plan you bill your customer for (plan
            API).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSeoPlan
    """

    return sync_detailed(
        external_id=external_id,
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSeoPlanCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | PartnerSeoPlan]:
    """Start a monthly SEO Autopilot plan you bill your customer for, period 1 on your statement.

     Period 1 starts today (UTC) and is settled on your account at the catalogue price, which is then
    LOCKED for plain renewals. `Idempotency-Key` is **required** (your subscription number): the same
    key and body returns the same plan with `200`; the same key with another body is `409
    idempotency_key_reused`. A TEST customer's plan is validated in full and bills nothing. Refusals
    (`422`) are the add-on order codes plus `plan_exists` (that brand host already has a live SEO
    Autopilot-family plan, held by any customer of any channel; who is never said) and `niche` (an adult
    or gambling brand needs the niche variant). Events `seo_plan.*` on `/v1/partner/events`. Requires
    `partner.seo_autopilot`.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerSeoPlanCreate): A monthly SEO Autopilot plan you bill your customer for (plan
            API).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSeoPlan]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSeoPlanCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | PartnerSeoPlan | None:
    """Start a monthly SEO Autopilot plan you bill your customer for, period 1 on your statement.

     Period 1 starts today (UTC) and is settled on your account at the catalogue price, which is then
    LOCKED for plain renewals. `Idempotency-Key` is **required** (your subscription number): the same
    key and body returns the same plan with `200`; the same key with another body is `409
    idempotency_key_reused`. A TEST customer's plan is validated in full and bills nothing. Refusals
    (`422`) are the add-on order codes plus `plan_exists` (that brand host already has a live SEO
    Autopilot-family plan, held by any customer of any channel; who is never said) and `niche` (an adult
    or gambling brand needs the niche variant). Events `seo_plan.*` on `/v1/partner/events`. Requires
    `partner.seo_autopilot`.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerSeoPlanCreate): A monthly SEO Autopilot plan you bill your customer for (plan
            API).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSeoPlan
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
