from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_seo_plan import PartnerSeoPlan
from ...models.partner_seo_plan_change import PartnerSeoPlanChange
from ...types import Response


def _get_kwargs(
    external_id: str,
    plan_id: UUID,
    *,
    body: PartnerSeoPlanChange,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/seo-autopilot-plans/{plan_id}/change".format(
            external_id=quote(str(external_id), safe=""),
            plan_id=quote(str(plan_id), safe=""),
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
    plan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSeoPlanChange,
) -> Response[Error | PartnerSeoPlan]:
    """Schedule an upgrade or downgrade; the next renew bills the new plan.

     Nothing is billed now. The next renew must name the new `plan_code` and bills it at its catalogue
    price. Naming the current plan clears a scheduled change. Requires `partner.seo_autopilot`.

    Args:
        external_id (str):
        plan_id (UUID):
        body (PartnerSeoPlanChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSeoPlan]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        plan_id=plan_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    plan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSeoPlanChange,
) -> Error | PartnerSeoPlan | None:
    """Schedule an upgrade or downgrade; the next renew bills the new plan.

     Nothing is billed now. The next renew must name the new `plan_code` and bills it at its catalogue
    price. Naming the current plan clears a scheduled change. Requires `partner.seo_autopilot`.

    Args:
        external_id (str):
        plan_id (UUID):
        body (PartnerSeoPlanChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSeoPlan
    """

    return sync_detailed(
        external_id=external_id,
        plan_id=plan_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    plan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSeoPlanChange,
) -> Response[Error | PartnerSeoPlan]:
    """Schedule an upgrade or downgrade; the next renew bills the new plan.

     Nothing is billed now. The next renew must name the new `plan_code` and bills it at its catalogue
    price. Naming the current plan clears a scheduled change. Requires `partner.seo_autopilot`.

    Args:
        external_id (str):
        plan_id (UUID):
        body (PartnerSeoPlanChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSeoPlan]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        plan_id=plan_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    plan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSeoPlanChange,
) -> Error | PartnerSeoPlan | None:
    """Schedule an upgrade or downgrade; the next renew bills the new plan.

     Nothing is billed now. The next renew must name the new `plan_code` and bills it at its catalogue
    price. Naming the current plan clears a scheduled change. Requires `partner.seo_autopilot`.

    Args:
        external_id (str):
        plan_id (UUID):
        body (PartnerSeoPlanChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSeoPlan
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            plan_id=plan_id,
            client=client,
            body=body,
        )
    ).parsed
