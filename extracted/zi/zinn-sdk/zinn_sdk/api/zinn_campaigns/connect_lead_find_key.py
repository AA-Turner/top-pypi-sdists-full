from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_lead_find_key_vendor import ConnectLeadFindKeyVendor
from ...models.email_marketing_lead_account_connect import EmailMarketingLeadAccountConnect
from ...models.error import Error
from ...models.lead_find_keys_status import LeadFindKeysStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    vendor: ConnectLeadFindKeyVendor,
    *,
    body: EmailMarketingLeadAccountConnect,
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
        "method": "put",
        "url": "/v1/leads/find-keys/{vendor}".format(
            vendor=quote(str(vendor), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LeadFindKeysStatus | None:
    if response.status_code == 200:
        response_200 = LeadFindKeysStatus.from_dict(response.json())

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

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())

        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | LeadFindKeysStatus]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    vendor: ConnectLeadFindKeyVendor,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingLeadAccountConnect,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | LeadFindKeysStatus]:
    """Connect the organisation's own LeadMagic or Icypeas key for Live Find.

     Gated on `email_marketing.manage`. The key is checked with the vendor's free credits call on the
    customer's own key, goes to the secret store and is never returned or logged; only its last four
    characters are kept. A vendor refusal answers `400` (`credential_problem`) or `502` with
    `error.failure` (`VendorFailure`). `404` for an unknown vendor.

    Args:
        vendor (ConnectLeadFindKeyVendor):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingLeadAccountConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LeadFindKeysStatus]
    """

    kwargs = _get_kwargs(
        vendor=vendor,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    vendor: ConnectLeadFindKeyVendor,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingLeadAccountConnect,
    org_id: UUID | Unset = UNSET,
) -> Error | LeadFindKeysStatus | None:
    """Connect the organisation's own LeadMagic or Icypeas key for Live Find.

     Gated on `email_marketing.manage`. The key is checked with the vendor's free credits call on the
    customer's own key, goes to the secret store and is never returned or logged; only its last four
    characters are kept. A vendor refusal answers `400` (`credential_problem`) or `502` with
    `error.failure` (`VendorFailure`). `404` for an unknown vendor.

    Args:
        vendor (ConnectLeadFindKeyVendor):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingLeadAccountConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LeadFindKeysStatus
    """

    return sync_detailed(
        vendor=vendor,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    vendor: ConnectLeadFindKeyVendor,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingLeadAccountConnect,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | LeadFindKeysStatus]:
    """Connect the organisation's own LeadMagic or Icypeas key for Live Find.

     Gated on `email_marketing.manage`. The key is checked with the vendor's free credits call on the
    customer's own key, goes to the secret store and is never returned or logged; only its last four
    characters are kept. A vendor refusal answers `400` (`credential_problem`) or `502` with
    `error.failure` (`VendorFailure`). `404` for an unknown vendor.

    Args:
        vendor (ConnectLeadFindKeyVendor):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingLeadAccountConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LeadFindKeysStatus]
    """

    kwargs = _get_kwargs(
        vendor=vendor,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    vendor: ConnectLeadFindKeyVendor,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingLeadAccountConnect,
    org_id: UUID | Unset = UNSET,
) -> Error | LeadFindKeysStatus | None:
    """Connect the organisation's own LeadMagic or Icypeas key for Live Find.

     Gated on `email_marketing.manage`. The key is checked with the vendor's free credits call on the
    customer's own key, goes to the secret store and is never returned or logged; only its last four
    characters are kept. A vendor refusal answers `400` (`credential_problem`) or `502` with
    `error.failure` (`VendorFailure`). `404` for an unknown vendor.

    Args:
        vendor (ConnectLeadFindKeyVendor):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingLeadAccountConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LeadFindKeysStatus
    """

    return (
        await asyncio_detailed(
            vendor=vendor,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
