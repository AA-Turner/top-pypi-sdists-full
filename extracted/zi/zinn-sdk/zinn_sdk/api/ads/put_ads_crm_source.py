from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_crm_source_in import AdsCrmSourceIn
from ...models.error import Error
from ...models.put_ads_crm_source_response_200 import PutAdsCrmSourceResponse200
from ...models.put_ads_crm_source_vendor import PutAdsCrmSourceVendor
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    vendor: PutAdsCrmSourceVendor,
    *,
    body: AdsCrmSourceIn,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ads/connections/{connection_id}/crm-sources/{vendor}".format(
            connection_id=quote(str(connection_id), safe=""),
            vendor=quote(str(vendor), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PutAdsCrmSourceResponse200 | None:
    if response.status_code == 200:
        response_200 = PutAdsCrmSourceResponse200.from_dict(response.json())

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
) -> Response[Error | PutAdsCrmSourceResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    vendor: PutAdsCrmSourceVendor,
    *,
    client: AuthenticatedClient | Client,
    body: AdsCrmSourceIn,
) -> Response[Error | PutAdsCrmSourceResponse200]:
    """Connect or update one CRM / sheet / call-log source and its stage mapping (za-160).

     Gated on `ads.manage`; audit action `ads.crm_source_saved` (the credential is never in its
    metadata). A credential (`token` for HubSpot / Pipedrive, `client_id` + `client_secret` of the
    customer's own Salesforce connected app) is proven with one read, then kept in Vault only; omit it
    to change only the mapping. Each `stage_map` action and the `call_action` must be one of THIS
    account's conversion actions. A vendor refusal answers 422 with `failure` (CLAUDE.md §2.57) and
    nothing is stored. A pulled source starts a sync.

    Args:
        connection_id (UUID):
        vendor (PutAdsCrmSourceVendor):
        body (AdsCrmSourceIn):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PutAdsCrmSourceResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        vendor=vendor,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    vendor: PutAdsCrmSourceVendor,
    *,
    client: AuthenticatedClient | Client,
    body: AdsCrmSourceIn,
) -> Error | PutAdsCrmSourceResponse200 | None:
    """Connect or update one CRM / sheet / call-log source and its stage mapping (za-160).

     Gated on `ads.manage`; audit action `ads.crm_source_saved` (the credential is never in its
    metadata). A credential (`token` for HubSpot / Pipedrive, `client_id` + `client_secret` of the
    customer's own Salesforce connected app) is proven with one read, then kept in Vault only; omit it
    to change only the mapping. Each `stage_map` action and the `call_action` must be one of THIS
    account's conversion actions. A vendor refusal answers 422 with `failure` (CLAUDE.md §2.57) and
    nothing is stored. A pulled source starts a sync.

    Args:
        connection_id (UUID):
        vendor (PutAdsCrmSourceVendor):
        body (AdsCrmSourceIn):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PutAdsCrmSourceResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        vendor=vendor,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    vendor: PutAdsCrmSourceVendor,
    *,
    client: AuthenticatedClient | Client,
    body: AdsCrmSourceIn,
) -> Response[Error | PutAdsCrmSourceResponse200]:
    """Connect or update one CRM / sheet / call-log source and its stage mapping (za-160).

     Gated on `ads.manage`; audit action `ads.crm_source_saved` (the credential is never in its
    metadata). A credential (`token` for HubSpot / Pipedrive, `client_id` + `client_secret` of the
    customer's own Salesforce connected app) is proven with one read, then kept in Vault only; omit it
    to change only the mapping. Each `stage_map` action and the `call_action` must be one of THIS
    account's conversion actions. A vendor refusal answers 422 with `failure` (CLAUDE.md §2.57) and
    nothing is stored. A pulled source starts a sync.

    Args:
        connection_id (UUID):
        vendor (PutAdsCrmSourceVendor):
        body (AdsCrmSourceIn):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PutAdsCrmSourceResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        vendor=vendor,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    vendor: PutAdsCrmSourceVendor,
    *,
    client: AuthenticatedClient | Client,
    body: AdsCrmSourceIn,
) -> Error | PutAdsCrmSourceResponse200 | None:
    """Connect or update one CRM / sheet / call-log source and its stage mapping (za-160).

     Gated on `ads.manage`; audit action `ads.crm_source_saved` (the credential is never in its
    metadata). A credential (`token` for HubSpot / Pipedrive, `client_id` + `client_secret` of the
    customer's own Salesforce connected app) is proven with one read, then kept in Vault only; omit it
    to change only the mapping. Each `stage_map` action and the `call_action` must be one of THIS
    account's conversion actions. A vendor refusal answers 422 with `failure` (CLAUDE.md §2.57) and
    nothing is stored. A pulled source starts a sync.

    Args:
        connection_id (UUID):
        vendor (PutAdsCrmSourceVendor):
        body (AdsCrmSourceIn):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PutAdsCrmSourceResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            vendor=vendor,
            client=client,
            body=body,
        )
    ).parsed
