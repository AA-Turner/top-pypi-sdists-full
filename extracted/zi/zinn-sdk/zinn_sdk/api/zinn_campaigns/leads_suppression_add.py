from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.leads_suppression_add_body import LeadsSuppressionAddBody
from ...models.leads_suppression_add_response_200 import LeadsSuppressionAddResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: LeadsSuppressionAddBody,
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
        "method": "post",
        "url": "/v1/leads/suppression",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LeadsSuppressionAddResponse200 | None:
    if response.status_code == 200:
        response_200 = LeadsSuppressionAddResponse200.from_dict(response.json())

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
) -> Response[Error | LeadsSuppressionAddResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LeadsSuppressionAddBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | LeadsSuppressionAddResponse200]:
    """Add addresses or domains to this buyer's own do-not-contact list.

     Gated on `email_marketing.manage`. Each entry is an e-mail address or a domain (a URL is reduced to
    its domain). A listed address, or any address at a listed domain, is never offered or sold to this
    organisation again (stored or Live Find); other buyers are unaffected. Only a hash is stored, never
    what was sent. Adding an entry twice is a no-op. `400` `refusal.leads.suppressionInvalid` for an
    empty list or more than 5,000 entries.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LeadsSuppressionAddBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LeadsSuppressionAddResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: LeadsSuppressionAddBody,
    org_id: UUID | Unset = UNSET,
) -> Error | LeadsSuppressionAddResponse200 | None:
    """Add addresses or domains to this buyer's own do-not-contact list.

     Gated on `email_marketing.manage`. Each entry is an e-mail address or a domain (a URL is reduced to
    its domain). A listed address, or any address at a listed domain, is never offered or sold to this
    organisation again (stored or Live Find); other buyers are unaffected. Only a hash is stored, never
    what was sent. Adding an entry twice is a no-op. `400` `refusal.leads.suppressionInvalid` for an
    empty list or more than 5,000 entries.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LeadsSuppressionAddBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LeadsSuppressionAddResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LeadsSuppressionAddBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | LeadsSuppressionAddResponse200]:
    """Add addresses or domains to this buyer's own do-not-contact list.

     Gated on `email_marketing.manage`. Each entry is an e-mail address or a domain (a URL is reduced to
    its domain). A listed address, or any address at a listed domain, is never offered or sold to this
    organisation again (stored or Live Find); other buyers are unaffected. Only a hash is stored, never
    what was sent. Adding an entry twice is a no-op. `400` `refusal.leads.suppressionInvalid` for an
    empty list or more than 5,000 entries.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LeadsSuppressionAddBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LeadsSuppressionAddResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: LeadsSuppressionAddBody,
    org_id: UUID | Unset = UNSET,
) -> Error | LeadsSuppressionAddResponse200 | None:
    """Add addresses or domains to this buyer's own do-not-contact list.

     Gated on `email_marketing.manage`. Each entry is an e-mail address or a domain (a URL is reduced to
    its domain). A listed address, or any address at a listed domain, is never offered or sold to this
    organisation again (stored or Live Find); other buyers are unaffected. Only a hash is stored, never
    what was sent. Adding an entry twice is a no-op. `400` `refusal.leads.suppressionInvalid` for an
    empty list or more than 5,000 entries.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LeadsSuppressionAddBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LeadsSuppressionAddResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
