from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_enforcement_request import SiteEnforcementRequest
from ...models.site_serving_operation import SiteServingOperation
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteEnforcementRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/sites/{site_id}/enforce".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteServingOperation | None:
    if response.status_code == 202:
        response_202 = SiteServingOperation.from_dict(response.json())

        return response_202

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
) -> Response[Error | SiteServingOperation]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteEnforcementRequest,
) -> Response[Error | SiteServingOperation]:
    """Put a site on a graduated enforcement rung (staff).

     The Abuse Desk's one-click override (docs/12 §7, #558). Moves the site to `restricted`, `suspended`
    or `quarantined` **now** and attributes it to the malware ladder, which is what makes a later
    `unsuspendSiteForMalware` legitimate. Requires staff + `hosting.security.manage`; audit-logged with
    the note.

    ⭐ This exists because `MALWARE_AUTO_SUSPEND` is **off by default** — the ratified #382 property,
    which #558 did not weaken — so nothing automatic will ever move a site to a rung. Without a human
    lever the graduated ladder would be unreachable.

    ⛔ `409` at once when the lifecycle refuses the transition. A site whose hosting adapter cannot
    perform the rung at all finishes the operation `failed` with `error_code: unsupported`. **Managed
    hosting cannot** — it exposes no shell, no wp-cli and no per-vhost PHP ini across all 323 of its
    endpoints, so `restricted` and `quarantined` are impossible there and the refusal is the honest
    answer. Recording the state anyway would tell the desk the problem is handled while the site kept
    every capability. `suspended` works on every adapter.

    Answers `202` with a `SiteServingOperation` at once (D50800): the change runs as a durable workflow
    that waits for the server to confirm it, so a busy server can never turn a change that worked into a
    failure on the request. `409` is still answered at once when the change is illegal now, or while a
    different change to the same site is still being applied.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteEnforcementRequest): Which enforcement rung to put the site on, plus the
            optional staff note (#558).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteServingOperation]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteEnforcementRequest,
) -> Error | SiteServingOperation | None:
    """Put a site on a graduated enforcement rung (staff).

     The Abuse Desk's one-click override (docs/12 §7, #558). Moves the site to `restricted`, `suspended`
    or `quarantined` **now** and attributes it to the malware ladder, which is what makes a later
    `unsuspendSiteForMalware` legitimate. Requires staff + `hosting.security.manage`; audit-logged with
    the note.

    ⭐ This exists because `MALWARE_AUTO_SUSPEND` is **off by default** — the ratified #382 property,
    which #558 did not weaken — so nothing automatic will ever move a site to a rung. Without a human
    lever the graduated ladder would be unreachable.

    ⛔ `409` at once when the lifecycle refuses the transition. A site whose hosting adapter cannot
    perform the rung at all finishes the operation `failed` with `error_code: unsupported`. **Managed
    hosting cannot** — it exposes no shell, no wp-cli and no per-vhost PHP ini across all 323 of its
    endpoints, so `restricted` and `quarantined` are impossible there and the refusal is the honest
    answer. Recording the state anyway would tell the desk the problem is handled while the site kept
    every capability. `suspended` works on every adapter.

    Answers `202` with a `SiteServingOperation` at once (D50800): the change runs as a durable workflow
    that waits for the server to confirm it, so a busy server can never turn a change that worked into a
    failure on the request. `409` is still answered at once when the change is illegal now, or while a
    different change to the same site is still being applied.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteEnforcementRequest): Which enforcement rung to put the site on, plus the
            optional staff note (#558).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteServingOperation
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteEnforcementRequest,
) -> Response[Error | SiteServingOperation]:
    """Put a site on a graduated enforcement rung (staff).

     The Abuse Desk's one-click override (docs/12 §7, #558). Moves the site to `restricted`, `suspended`
    or `quarantined` **now** and attributes it to the malware ladder, which is what makes a later
    `unsuspendSiteForMalware` legitimate. Requires staff + `hosting.security.manage`; audit-logged with
    the note.

    ⭐ This exists because `MALWARE_AUTO_SUSPEND` is **off by default** — the ratified #382 property,
    which #558 did not weaken — so nothing automatic will ever move a site to a rung. Without a human
    lever the graduated ladder would be unreachable.

    ⛔ `409` at once when the lifecycle refuses the transition. A site whose hosting adapter cannot
    perform the rung at all finishes the operation `failed` with `error_code: unsupported`. **Managed
    hosting cannot** — it exposes no shell, no wp-cli and no per-vhost PHP ini across all 323 of its
    endpoints, so `restricted` and `quarantined` are impossible there and the refusal is the honest
    answer. Recording the state anyway would tell the desk the problem is handled while the site kept
    every capability. `suspended` works on every adapter.

    Answers `202` with a `SiteServingOperation` at once (D50800): the change runs as a durable workflow
    that waits for the server to confirm it, so a busy server can never turn a change that worked into a
    failure on the request. `409` is still answered at once when the change is illegal now, or while a
    different change to the same site is still being applied.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteEnforcementRequest): Which enforcement rung to put the site on, plus the
            optional staff note (#558).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteServingOperation]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteEnforcementRequest,
) -> Error | SiteServingOperation | None:
    """Put a site on a graduated enforcement rung (staff).

     The Abuse Desk's one-click override (docs/12 §7, #558). Moves the site to `restricted`, `suspended`
    or `quarantined` **now** and attributes it to the malware ladder, which is what makes a later
    `unsuspendSiteForMalware` legitimate. Requires staff + `hosting.security.manage`; audit-logged with
    the note.

    ⭐ This exists because `MALWARE_AUTO_SUSPEND` is **off by default** — the ratified #382 property,
    which #558 did not weaken — so nothing automatic will ever move a site to a rung. Without a human
    lever the graduated ladder would be unreachable.

    ⛔ `409` at once when the lifecycle refuses the transition. A site whose hosting adapter cannot
    perform the rung at all finishes the operation `failed` with `error_code: unsupported`. **Managed
    hosting cannot** — it exposes no shell, no wp-cli and no per-vhost PHP ini across all 323 of its
    endpoints, so `restricted` and `quarantined` are impossible there and the refusal is the honest
    answer. Recording the state anyway would tell the desk the problem is handled while the site kept
    every capability. `suspended` works on every adapter.

    Answers `202` with a `SiteServingOperation` at once (D50800): the change runs as a durable workflow
    that waits for the server to confirm it, so a busy server can never turn a change that worked into a
    failure on the request. `409` is still answered at once when the change is illegal now, or while a
    different change to the same site is still being applied.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteEnforcementRequest): Which enforcement rung to put the site on, plus the
            optional staff note (#558).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteServingOperation
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
