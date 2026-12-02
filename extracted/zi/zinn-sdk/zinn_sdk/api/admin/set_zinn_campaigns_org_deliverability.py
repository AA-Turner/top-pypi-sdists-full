from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_deliverability_settings import EmailMarketingDeliverabilitySettings
from ...models.email_marketing_deliverability_staff_write import EmailMarketingDeliverabilityStaffWrite
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: EmailMarketingDeliverabilityStaffWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/zinn-campaigns/orgs/{org_id}/deliverability".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingDeliverabilitySettings | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingDeliverabilitySettings.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingDeliverabilitySettings | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingDeliverabilityStaffWrite,
) -> Response[EmailMarketingDeliverabilitySettings | Error]:
    """Set an organisation's threshold overrides and lock (staff).

     Requires `abuse.manage`. As the customer's PUT, plus `staff_locked`: while locked the customer
    cannot change them (the lever for a sender hurting the shared pool). Audited as
    `email_marketing.thresholds.staff_set`.

    Args:
        org_id (UUID):
        body (EmailMarketingDeliverabilityStaffWrite): As `EmailMarketingDeliverabilityWrite`,
            plus the staff lock.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingDeliverabilitySettings | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingDeliverabilityStaffWrite,
) -> EmailMarketingDeliverabilitySettings | Error | None:
    """Set an organisation's threshold overrides and lock (staff).

     Requires `abuse.manage`. As the customer's PUT, plus `staff_locked`: while locked the customer
    cannot change them (the lever for a sender hurting the shared pool). Audited as
    `email_marketing.thresholds.staff_set`.

    Args:
        org_id (UUID):
        body (EmailMarketingDeliverabilityStaffWrite): As `EmailMarketingDeliverabilityWrite`,
            plus the staff lock.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingDeliverabilitySettings | Error
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingDeliverabilityStaffWrite,
) -> Response[EmailMarketingDeliverabilitySettings | Error]:
    """Set an organisation's threshold overrides and lock (staff).

     Requires `abuse.manage`. As the customer's PUT, plus `staff_locked`: while locked the customer
    cannot change them (the lever for a sender hurting the shared pool). Audited as
    `email_marketing.thresholds.staff_set`.

    Args:
        org_id (UUID):
        body (EmailMarketingDeliverabilityStaffWrite): As `EmailMarketingDeliverabilityWrite`,
            plus the staff lock.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingDeliverabilitySettings | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingDeliverabilityStaffWrite,
) -> EmailMarketingDeliverabilitySettings | Error | None:
    """Set an organisation's threshold overrides and lock (staff).

     Requires `abuse.manage`. As the customer's PUT, plus `staff_locked`: while locked the customer
    cannot change them (the lever for a sender hurting the shared pool). Audited as
    `email_marketing.thresholds.staff_set`.

    Args:
        org_id (UUID):
        body (EmailMarketingDeliverabilityStaffWrite): As `EmailMarketingDeliverabilityWrite`,
            plus the staff lock.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingDeliverabilitySettings | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
