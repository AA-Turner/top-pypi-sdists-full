from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.brand_panel_hostname import BrandPanelHostname
from ...models.brand_panel_hostname_write import BrandPanelHostnameWrite
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: BrandPanelHostnameWrite,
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
        "url": "/v1/reseller/brand/panel-hostname",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BrandPanelHostname | Error | None:
    if response.status_code == 202:
        response_202 = BrandPanelHostname.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BrandPanelHostname | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BrandPanelHostnameWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[BrandPanelHostname | Error]:
    """Claim your own address for your clients' panel.

     Records a CLAIM on the hostname and returns the TXT record that proves you control it. Nothing
    reaches the edge and no certificate is requested yet (za-24). Requires `reseller.manage`.

    Your clients sign in at your address instead of ours — the address bar is what they look at on every
    single login, and it is the largest remaining piece of white-label.

    ⛔⛔ Publish the `TXT` record in `claim.records`, then call `/verify`: only a proven claim is
    registered at the edge, which then hands back the `CNAME` to publish. This is what stops another
    account taking over a hostname whose old CNAME still points at us. Claiming the same hostname again
    keeps its token; a claim never proven is forgotten after 30 days, and a proven one is attached by
    the hourly sweep even if you never press verify.

    A hostname inside a domain Zinn® operates is refused with `422`, and a hostname is already attached
    ⇒ `409`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BrandPanelHostnameWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandPanelHostname | Error]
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
    body: BrandPanelHostnameWrite,
    org_id: UUID | Unset = UNSET,
) -> BrandPanelHostname | Error | None:
    """Claim your own address for your clients' panel.

     Records a CLAIM on the hostname and returns the TXT record that proves you control it. Nothing
    reaches the edge and no certificate is requested yet (za-24). Requires `reseller.manage`.

    Your clients sign in at your address instead of ours — the address bar is what they look at on every
    single login, and it is the largest remaining piece of white-label.

    ⛔⛔ Publish the `TXT` record in `claim.records`, then call `/verify`: only a proven claim is
    registered at the edge, which then hands back the `CNAME` to publish. This is what stops another
    account taking over a hostname whose old CNAME still points at us. Claiming the same hostname again
    keeps its token; a claim never proven is forgotten after 30 days, and a proven one is attached by
    the hourly sweep even if you never press verify.

    A hostname inside a domain Zinn® operates is refused with `422`, and a hostname is already attached
    ⇒ `409`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BrandPanelHostnameWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandPanelHostname | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BrandPanelHostnameWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[BrandPanelHostname | Error]:
    """Claim your own address for your clients' panel.

     Records a CLAIM on the hostname and returns the TXT record that proves you control it. Nothing
    reaches the edge and no certificate is requested yet (za-24). Requires `reseller.manage`.

    Your clients sign in at your address instead of ours — the address bar is what they look at on every
    single login, and it is the largest remaining piece of white-label.

    ⛔⛔ Publish the `TXT` record in `claim.records`, then call `/verify`: only a proven claim is
    registered at the edge, which then hands back the `CNAME` to publish. This is what stops another
    account taking over a hostname whose old CNAME still points at us. Claiming the same hostname again
    keeps its token; a claim never proven is forgotten after 30 days, and a proven one is attached by
    the hourly sweep even if you never press verify.

    A hostname inside a domain Zinn® operates is refused with `422`, and a hostname is already attached
    ⇒ `409`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BrandPanelHostnameWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandPanelHostname | Error]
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
    body: BrandPanelHostnameWrite,
    org_id: UUID | Unset = UNSET,
) -> BrandPanelHostname | Error | None:
    """Claim your own address for your clients' panel.

     Records a CLAIM on the hostname and returns the TXT record that proves you control it. Nothing
    reaches the edge and no certificate is requested yet (za-24). Requires `reseller.manage`.

    Your clients sign in at your address instead of ours — the address bar is what they look at on every
    single login, and it is the largest remaining piece of white-label.

    ⛔⛔ Publish the `TXT` record in `claim.records`, then call `/verify`: only a proven claim is
    registered at the edge, which then hands back the `CNAME` to publish. This is what stops another
    account taking over a hostname whose old CNAME still points at us. Claiming the same hostname again
    keeps its token; a claim never proven is forgotten after 30 days, and a proven one is attached by
    the hourly sweep even if you never press verify.

    A hostname inside a domain Zinn® operates is refused with `422`, and a hostname is already attached
    ⇒ `409`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BrandPanelHostnameWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandPanelHostname | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
