from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_seo_plan import PartnerSeoPlan
from ...types import Response


def _get_kwargs(
    external_id: str,
    plan_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/seo-autopilot-plans/{plan_id}/test-expire".format(
            external_id=quote(str(external_id), safe=""),
            plan_id=quote(str(plan_id), safe=""),
        ),
    }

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
) -> Response[Error | PartnerSeoPlan]:
    """Test customers only - lapse a plan now so you can test resume.

     Sets `paid_through` to yesterday and lapses the plan. A real customer is `403 not_test_customer`.
    Requires `partner.seo_autopilot`.

    Args:
        external_id (str):
        plan_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSeoPlan]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        plan_id=plan_id,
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
) -> Error | PartnerSeoPlan | None:
    """Test customers only - lapse a plan now so you can test resume.

     Sets `paid_through` to yesterday and lapses the plan. A real customer is `403 not_test_customer`.
    Requires `partner.seo_autopilot`.

    Args:
        external_id (str):
        plan_id (UUID):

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
    ).parsed


async def asyncio_detailed(
    external_id: str,
    plan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerSeoPlan]:
    """Test customers only - lapse a plan now so you can test resume.

     Sets `paid_through` to yesterday and lapses the plan. A real customer is `403 not_test_customer`.
    Requires `partner.seo_autopilot`.

    Args:
        external_id (str):
        plan_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSeoPlan]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        plan_id=plan_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    plan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerSeoPlan | None:
    """Test customers only - lapse a plan now so you can test resume.

     Sets `paid_through` to yesterday and lapses the plan. A real customer is `403 not_test_customer`.
    Requires `partner.seo_autopilot`.

    Args:
        external_id (str):
        plan_id (UUID):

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
        )
    ).parsed
