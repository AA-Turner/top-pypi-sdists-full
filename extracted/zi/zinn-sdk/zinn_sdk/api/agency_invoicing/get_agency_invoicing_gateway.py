from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_invoicing_gateway_status import AgencyInvoicingGatewayStatus
from ...models.error import Error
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
        "url": "/v1/agency-invoicing/gateway",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyInvoicingGatewayStatus | Error | None:
    if response.status_code == 200:
        response_200 = AgencyInvoicingGatewayStatus.from_dict(response.json())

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
) -> Response[AgencyInvoicingGatewayStatus | Error]:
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
) -> Response[AgencyInvoicingGatewayStatus | Error]:
    """Can you collect online, and through which of your own accounts?

     ⭐ The answer to a silent failure. An agency with no connected gateway gets a payment portal that
    refuses every payment — correctly, because the money would otherwise settle somewhere it does not
    belong — and nothing else on the platform says so. ⛔ `established: false` means we could not look,
    which is NOT the same as "you have none": the second is actionable and the first is ours to fix.
    Requires `agency.invoicing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyInvoicingGatewayStatus | Error]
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
) -> AgencyInvoicingGatewayStatus | Error | None:
    """Can you collect online, and through which of your own accounts?

     ⭐ The answer to a silent failure. An agency with no connected gateway gets a payment portal that
    refuses every payment — correctly, because the money would otherwise settle somewhere it does not
    belong — and nothing else on the platform says so. ⛔ `established: false` means we could not look,
    which is NOT the same as "you have none": the second is actionable and the first is ours to fix.
    Requires `agency.invoicing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyInvoicingGatewayStatus | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AgencyInvoicingGatewayStatus | Error]:
    """Can you collect online, and through which of your own accounts?

     ⭐ The answer to a silent failure. An agency with no connected gateway gets a payment portal that
    refuses every payment — correctly, because the money would otherwise settle somewhere it does not
    belong — and nothing else on the platform says so. ⛔ `established: false` means we could not look,
    which is NOT the same as "you have none": the second is actionable and the first is ours to fix.
    Requires `agency.invoicing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyInvoicingGatewayStatus | Error]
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
) -> AgencyInvoicingGatewayStatus | Error | None:
    """Can you collect online, and through which of your own accounts?

     ⭐ The answer to a silent failure. An agency with no connected gateway gets a payment portal that
    refuses every payment — correctly, because the money would otherwise settle somewhere it does not
    belong — and nothing else on the platform says so. ⛔ `established: false` means we could not look,
    which is NOT the same as "you have none": the second is actionable and the first is ours to fix.
    Requires `agency.invoicing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyInvoicingGatewayStatus | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
