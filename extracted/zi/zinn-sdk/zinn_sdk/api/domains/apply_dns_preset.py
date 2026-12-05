from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dns_preset_apply_result import DnsPresetApplyResult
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
        "url": "/v1/domains/{domain_id}/dns/presets/apply".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DnsPresetApplyResult | Error | None:
    if response.status_code == 200:
        response_200 = DnsPresetApplyResult.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[DnsPresetApplyResult | Error]:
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
) -> Response[DnsPresetApplyResult | Error]:
    """Apply a previewed DNS preset or saved template.

     P4-063. Re-plans the same request and, only when its fingerprint equals the one you send from
    `previewDnsPreset`, writes every `add` row through the same checks as `createDnsRecord` (CNAMEs
    last). Rows that are not `add` are skipped. Nothing is ever deleted. 409
    `refusal.dns.presetPlanChanged` when the zone changed since the preview (nothing written). Each row
    reports `applied`, `skipped` or `failed` with the refusal that stopped it. Requires
    `domains.dns.manage`, RLS-scoped.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DnsPresetRequest): Exactly one of `preset` or `template_id`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsPresetApplyResult | Error]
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
) -> DnsPresetApplyResult | Error | None:
    """Apply a previewed DNS preset or saved template.

     P4-063. Re-plans the same request and, only when its fingerprint equals the one you send from
    `previewDnsPreset`, writes every `add` row through the same checks as `createDnsRecord` (CNAMEs
    last). Rows that are not `add` are skipped. Nothing is ever deleted. 409
    `refusal.dns.presetPlanChanged` when the zone changed since the preview (nothing written). Each row
    reports `applied`, `skipped` or `failed` with the refusal that stopped it. Requires
    `domains.dns.manage`, RLS-scoped.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DnsPresetRequest): Exactly one of `preset` or `template_id`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsPresetApplyResult | Error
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
) -> Response[DnsPresetApplyResult | Error]:
    """Apply a previewed DNS preset or saved template.

     P4-063. Re-plans the same request and, only when its fingerprint equals the one you send from
    `previewDnsPreset`, writes every `add` row through the same checks as `createDnsRecord` (CNAMEs
    last). Rows that are not `add` are skipped. Nothing is ever deleted. 409
    `refusal.dns.presetPlanChanged` when the zone changed since the preview (nothing written). Each row
    reports `applied`, `skipped` or `failed` with the refusal that stopped it. Requires
    `domains.dns.manage`, RLS-scoped.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DnsPresetRequest): Exactly one of `preset` or `template_id`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsPresetApplyResult | Error]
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
) -> DnsPresetApplyResult | Error | None:
    """Apply a previewed DNS preset or saved template.

     P4-063. Re-plans the same request and, only when its fingerprint equals the one you send from
    `previewDnsPreset`, writes every `add` row through the same checks as `createDnsRecord` (CNAMEs
    last). Rows that are not `add` are skipped. Nothing is ever deleted. 409
    `refusal.dns.presetPlanChanged` when the zone changed since the preview (nothing written). Each row
    reports `applied`, `skipped` or `failed` with the refusal that stopped it. Requires
    `domains.dns.manage`, RLS-scoped.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DnsPresetRequest): Exactly one of `preset` or `template_id`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsPresetApplyResult | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            body=body,
        )
    ).parsed
