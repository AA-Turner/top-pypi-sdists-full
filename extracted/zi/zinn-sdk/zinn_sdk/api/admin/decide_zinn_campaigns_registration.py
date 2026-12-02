from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.decide_zinn_campaigns_registration_body import DecideZinnCampaignsRegistrationBody
from ...models.error import Error
from ...models.zinn_campaigns_registration_admin import ZinnCampaignsRegistrationAdmin
from ...types import Response


def _get_kwargs(
    registration_id: UUID,
    *,
    body: DecideZinnCampaignsRegistrationBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/zinn-campaigns/registrations/{registration_id}/decision".format(
            registration_id=quote(str(registration_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ZinnCampaignsRegistrationAdmin | None:
    if response.status_code == 200:
        response_200 = ZinnCampaignsRegistrationAdmin.from_dict(response.json())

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
) -> Response[Error | ZinnCampaignsRegistrationAdmin]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    registration_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DecideZinnCampaignsRegistrationBody,
) -> Response[Error | ZinnCampaignsRegistrationAdmin]:
    """Record the carrier's answer to a customer's own-sender-name request (staff).

     For a `sender_<country>` registration in `pending` only (`docs/1052` §3.5d). `approve: true` opens
    that country for that organisation alone, sending as its own requested name (a Zinn® name is refused
    again here); `false` rejects it, keeping `reason` for the customer. Requires `abuse.manage`. Audited
    (`email_marketing.sms.sender_request.decide`).

    Args:
        registration_id (UUID):
        body (DecideZinnCampaignsRegistrationBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnCampaignsRegistrationAdmin]
    """

    kwargs = _get_kwargs(
        registration_id=registration_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    registration_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DecideZinnCampaignsRegistrationBody,
) -> Error | ZinnCampaignsRegistrationAdmin | None:
    """Record the carrier's answer to a customer's own-sender-name request (staff).

     For a `sender_<country>` registration in `pending` only (`docs/1052` §3.5d). `approve: true` opens
    that country for that organisation alone, sending as its own requested name (a Zinn® name is refused
    again here); `false` rejects it, keeping `reason` for the customer. Requires `abuse.manage`. Audited
    (`email_marketing.sms.sender_request.decide`).

    Args:
        registration_id (UUID):
        body (DecideZinnCampaignsRegistrationBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnCampaignsRegistrationAdmin
    """

    return sync_detailed(
        registration_id=registration_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    registration_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DecideZinnCampaignsRegistrationBody,
) -> Response[Error | ZinnCampaignsRegistrationAdmin]:
    """Record the carrier's answer to a customer's own-sender-name request (staff).

     For a `sender_<country>` registration in `pending` only (`docs/1052` §3.5d). `approve: true` opens
    that country for that organisation alone, sending as its own requested name (a Zinn® name is refused
    again here); `false` rejects it, keeping `reason` for the customer. Requires `abuse.manage`. Audited
    (`email_marketing.sms.sender_request.decide`).

    Args:
        registration_id (UUID):
        body (DecideZinnCampaignsRegistrationBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnCampaignsRegistrationAdmin]
    """

    kwargs = _get_kwargs(
        registration_id=registration_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    registration_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DecideZinnCampaignsRegistrationBody,
) -> Error | ZinnCampaignsRegistrationAdmin | None:
    """Record the carrier's answer to a customer's own-sender-name request (staff).

     For a `sender_<country>` registration in `pending` only (`docs/1052` §3.5d). `approve: true` opens
    that country for that organisation alone, sending as its own requested name (a Zinn® name is refused
    again here); `false` rejects it, keeping `reason` for the customer. Requires `abuse.manage`. Audited
    (`email_marketing.sms.sender_request.decide`).

    Args:
        registration_id (UUID):
        body (DecideZinnCampaignsRegistrationBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnCampaignsRegistrationAdmin
    """

    return (
        await asyncio_detailed(
            registration_id=registration_id,
            client=client,
            body=body,
        )
    ).parsed
