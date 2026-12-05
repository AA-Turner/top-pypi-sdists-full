from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dns_preset_preview import DnsPresetPreview
from ...models.dns_preset_request import DnsPresetRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
    *,
    body: DnsPresetRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/{domain_id}/dns/presets/preview".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DnsPresetPreview | Error | None:
    if response.status_code == 200:
        response_200 = DnsPresetPreview.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DnsPresetPreview | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DnsPresetRequest,
) -> Response[DnsPresetPreview | Error]:
    """Preview a DNS preset or saved template against a domain's zone.

     P4-063. Plans a built-in preset (`preset` with its `params`, see `listDnsPresets`) or one of your
    saved templates (`template_id`) against the zone as it stands, without writing anything. Each row is
    `add`, `unchanged` (already present), `conflict` (a different A/AAAA/CNAME already answers at that
    name; apply skips it and never deletes anything) or `blocked` (the DNS provider cannot hold that
    type). `fingerprint` binds `applyDnsPreset` to exactly this plan. Requires `domains.dns.manage`,
    RLS-scoped. 422 `refusal.dns.presetUnknown` / `refusal.dns.presetParamInvalid` /
    `refusal.dns.templateRecordInvalid`; 404 for a domain or template outside your scope.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DnsPresetRequest): Exactly one of `preset` or `template_id`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsPresetPreview | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DnsPresetRequest,
) -> DnsPresetPreview | Error | None:
    """Preview a DNS preset or saved template against a domain's zone.

     P4-063. Plans a built-in preset (`preset` with its `params`, see `listDnsPresets`) or one of your
    saved templates (`template_id`) against the zone as it stands, without writing anything. Each row is
    `add`, `unchanged` (already present), `conflict` (a different A/AAAA/CNAME already answers at that
    name; apply skips it and never deletes anything) or `blocked` (the DNS provider cannot hold that
    type). `fingerprint` binds `applyDnsPreset` to exactly this plan. Requires `domains.dns.manage`,
    RLS-scoped. 422 `refusal.dns.presetUnknown` / `refusal.dns.presetParamInvalid` /
    `refusal.dns.templateRecordInvalid`; 404 for a domain or template outside your scope.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DnsPresetRequest): Exactly one of `preset` or `template_id`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsPresetPreview | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DnsPresetRequest,
) -> Response[DnsPresetPreview | Error]:
    """Preview a DNS preset or saved template against a domain's zone.

     P4-063. Plans a built-in preset (`preset` with its `params`, see `listDnsPresets`) or one of your
    saved templates (`template_id`) against the zone as it stands, without writing anything. Each row is
    `add`, `unchanged` (already present), `conflict` (a different A/AAAA/CNAME already answers at that
    name; apply skips it and never deletes anything) or `blocked` (the DNS provider cannot hold that
    type). `fingerprint` binds `applyDnsPreset` to exactly this plan. Requires `domains.dns.manage`,
    RLS-scoped. 422 `refusal.dns.presetUnknown` / `refusal.dns.presetParamInvalid` /
    `refusal.dns.templateRecordInvalid`; 404 for a domain or template outside your scope.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DnsPresetRequest): Exactly one of `preset` or `template_id`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsPresetPreview | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DnsPresetRequest,
) -> DnsPresetPreview | Error | None:
    """Preview a DNS preset or saved template against a domain's zone.

     P4-063. Plans a built-in preset (`preset` with its `params`, see `listDnsPresets`) or one of your
    saved templates (`template_id`) against the zone as it stands, without writing anything. Each row is
    `add`, `unchanged` (already present), `conflict` (a different A/AAAA/CNAME already answers at that
    name; apply skips it and never deletes anything) or `blocked` (the DNS provider cannot hold that
    type). `fingerprint` binds `applyDnsPreset` to exactly this plan. Requires `domains.dns.manage`,
    RLS-scoped. 422 `refusal.dns.presetUnknown` / `refusal.dns.presetParamInvalid` /
    `refusal.dns.templateRecordInvalid`; 404 for a domain or template outside your scope.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DnsPresetRequest): Exactly one of `preset` or `template_id`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsPresetPreview | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            body=body,
        )
    ).parsed
