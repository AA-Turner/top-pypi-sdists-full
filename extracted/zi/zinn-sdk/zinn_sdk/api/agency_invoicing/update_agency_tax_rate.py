from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_tax_rate import AgencyTaxRate
from ...models.agency_tax_rate_write import AgencyTaxRateWrite
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    rate_id: UUID,
    *,
    body: AgencyTaxRateWrite,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/agency-invoicing/tax-rates/{rate_id}".format(
            rate_id=quote(str(rate_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AgencyTaxRate | Error | None:
    if response.status_code == 200:
        response_200 = AgencyTaxRate.from_dict(response.json())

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
) -> Response[AgencyTaxRate | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    rate_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgencyTaxRateWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[AgencyTaxRate | Error]:
    """Change a tax rate.

     ⭐ Changing a rate does NOT restate any invoice that already carries it — the percentage and the name
    are copied onto each line when it is saved. That is what lets you move VAT from 20% to 17.5% next
    April without rewriting last month. Requires `agency.invoicing.manage`.

    Args:
        rate_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyTaxRateWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyTaxRate | Error]
    """

    kwargs = _get_kwargs(
        rate_id=rate_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    rate_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgencyTaxRateWrite,
    org_id: UUID | Unset = UNSET,
) -> AgencyTaxRate | Error | None:
    """Change a tax rate.

     ⭐ Changing a rate does NOT restate any invoice that already carries it — the percentage and the name
    are copied onto each line when it is saved. That is what lets you move VAT from 20% to 17.5% next
    April without rewriting last month. Requires `agency.invoicing.manage`.

    Args:
        rate_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyTaxRateWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyTaxRate | Error
    """

    return sync_detailed(
        rate_id=rate_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    rate_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgencyTaxRateWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[AgencyTaxRate | Error]:
    """Change a tax rate.

     ⭐ Changing a rate does NOT restate any invoice that already carries it — the percentage and the name
    are copied onto each line when it is saved. That is what lets you move VAT from 20% to 17.5% next
    April without rewriting last month. Requires `agency.invoicing.manage`.

    Args:
        rate_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyTaxRateWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyTaxRate | Error]
    """

    kwargs = _get_kwargs(
        rate_id=rate_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    rate_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgencyTaxRateWrite,
    org_id: UUID | Unset = UNSET,
) -> AgencyTaxRate | Error | None:
    """Change a tax rate.

     ⭐ Changing a rate does NOT restate any invoice that already carries it — the percentage and the name
    are copied onto each line when it is saved. That is what lets you move VAT from 20% to 17.5% next
    April without rewriting last month. Requires `agency.invoicing.manage`.

    Args:
        rate_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyTaxRateWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyTaxRate | Error
    """

    return (
        await asyncio_detailed(
            rate_id=rate_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
