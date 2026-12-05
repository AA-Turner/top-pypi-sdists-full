from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_provisioning_retry import SiteProvisioningRetry
from ...models.site_provisioning_retry_request import SiteProvisioningRetryRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteProvisioningRetryRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/retry-provisioning".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteProvisioningRetry | None:
    if response.status_code == 202:
        response_202 = SiteProvisioningRetry.from_dict(response.json())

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
) -> Response[Error | SiteProvisioningRetry]:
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
    body: SiteProvisioningRetryRequest | Unset = UNSET,
) -> Response[Error | SiteProvisioningRetry]:
    """Build a failed site again.

     Re-runs provisioning for a site whose build failed or never started. The transition `failed ->
    provisioning` has always been legal and the status enum's own comment says *"retry or delete"* —
    this is the door.

    **Idempotent, and pressing it twice is a success.** A site that is already `provisioning` answers
    `202` with `restarted: false` rather than a `409`: a customer pressing a button twice has not made
    an error. Three independent mechanisms make that safe — the workflow id is derived from the site id,
    the start policy is `ALLOW_DUPLICATE_FAILED_ONLY` so a completed provision can never be re-run, and
    the status transition locks and re-reads the row.

    **Another network, same click (R42).** When a DNS or CDN provider refused the domain
    (`Site.provider_refusal`), the body names the network to rebuild on; the site's provider placements
    are released so it is placed afresh on that vendor.

    ⛔ Nothing here calls Temporal (§2.9). The status change and a `site.created` event commit in one
    transaction and the existing consumer starts the workflow, so a Temporal outage cannot leave the row
    half-moved.

    A site that is `active`, `deleting` or `deleted` is a `422` — a retry re-runs the build, and those
    are past it. Requires `sites.view` and `hosting.deploy.manage`. A site that publishes DNS on the
    customer's own account (`use_own_dns`) runs the same own-DNS pre-flight a create runs before it
    rebuilds: a failing verdict is a `422` with `refusal.ownDns.*` naming the fix (for example the token
    permission it lacks), and the site does not move.

    **Row 45 (s1014).** A `provisioning` site past its measured p90 is STALLED: Retry terminates the old
    run and starts afresh (row-locked, so a double press starts one workflow; the second answers
    `refusal: in_flight`). A `failed` site is refused with `422` (`refusal.sites.retryCoolingDown`) for
    3 minutes after the failure, and (`refusal.sites.retryNotInGoodStanding`) when the account is not in
    good standing - exactly when `Site.install.retry.enabled` is `false`.

    **Choose the application (PROVFIX r2).** A PHP application site created with no application
    (`Site.install.application.required`) fails the same way on every build, so a retry without
    `application` is a `422` (`refusal.sites.retryNeedsApplication`) and the site does not move; with
    `application` it is written and the build restarts.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteProvisioningRetryRequest | Unset): Optional. Name another network to rebuild on
            (R42): validated exactly as `createSite` validates the same two fields. Only for a
            `failed` site; omitted, the build is retried on the same network.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteProvisioningRetry]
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
    body: SiteProvisioningRetryRequest | Unset = UNSET,
) -> Error | SiteProvisioningRetry | None:
    """Build a failed site again.

     Re-runs provisioning for a site whose build failed or never started. The transition `failed ->
    provisioning` has always been legal and the status enum's own comment says *"retry or delete"* —
    this is the door.

    **Idempotent, and pressing it twice is a success.** A site that is already `provisioning` answers
    `202` with `restarted: false` rather than a `409`: a customer pressing a button twice has not made
    an error. Three independent mechanisms make that safe — the workflow id is derived from the site id,
    the start policy is `ALLOW_DUPLICATE_FAILED_ONLY` so a completed provision can never be re-run, and
    the status transition locks and re-reads the row.

    **Another network, same click (R42).** When a DNS or CDN provider refused the domain
    (`Site.provider_refusal`), the body names the network to rebuild on; the site's provider placements
    are released so it is placed afresh on that vendor.

    ⛔ Nothing here calls Temporal (§2.9). The status change and a `site.created` event commit in one
    transaction and the existing consumer starts the workflow, so a Temporal outage cannot leave the row
    half-moved.

    A site that is `active`, `deleting` or `deleted` is a `422` — a retry re-runs the build, and those
    are past it. Requires `sites.view` and `hosting.deploy.manage`. A site that publishes DNS on the
    customer's own account (`use_own_dns`) runs the same own-DNS pre-flight a create runs before it
    rebuilds: a failing verdict is a `422` with `refusal.ownDns.*` naming the fix (for example the token
    permission it lacks), and the site does not move.

    **Row 45 (s1014).** A `provisioning` site past its measured p90 is STALLED: Retry terminates the old
    run and starts afresh (row-locked, so a double press starts one workflow; the second answers
    `refusal: in_flight`). A `failed` site is refused with `422` (`refusal.sites.retryCoolingDown`) for
    3 minutes after the failure, and (`refusal.sites.retryNotInGoodStanding`) when the account is not in
    good standing - exactly when `Site.install.retry.enabled` is `false`.

    **Choose the application (PROVFIX r2).** A PHP application site created with no application
    (`Site.install.application.required`) fails the same way on every build, so a retry without
    `application` is a `422` (`refusal.sites.retryNeedsApplication`) and the site does not move; with
    `application` it is written and the build restarts.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteProvisioningRetryRequest | Unset): Optional. Name another network to rebuild on
            (R42): validated exactly as `createSite` validates the same two fields. Only for a
            `failed` site; omitted, the build is retried on the same network.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteProvisioningRetry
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
    body: SiteProvisioningRetryRequest | Unset = UNSET,
) -> Response[Error | SiteProvisioningRetry]:
    """Build a failed site again.

     Re-runs provisioning for a site whose build failed or never started. The transition `failed ->
    provisioning` has always been legal and the status enum's own comment says *"retry or delete"* —
    this is the door.

    **Idempotent, and pressing it twice is a success.** A site that is already `provisioning` answers
    `202` with `restarted: false` rather than a `409`: a customer pressing a button twice has not made
    an error. Three independent mechanisms make that safe — the workflow id is derived from the site id,
    the start policy is `ALLOW_DUPLICATE_FAILED_ONLY` so a completed provision can never be re-run, and
    the status transition locks and re-reads the row.

    **Another network, same click (R42).** When a DNS or CDN provider refused the domain
    (`Site.provider_refusal`), the body names the network to rebuild on; the site's provider placements
    are released so it is placed afresh on that vendor.

    ⛔ Nothing here calls Temporal (§2.9). The status change and a `site.created` event commit in one
    transaction and the existing consumer starts the workflow, so a Temporal outage cannot leave the row
    half-moved.

    A site that is `active`, `deleting` or `deleted` is a `422` — a retry re-runs the build, and those
    are past it. Requires `sites.view` and `hosting.deploy.manage`. A site that publishes DNS on the
    customer's own account (`use_own_dns`) runs the same own-DNS pre-flight a create runs before it
    rebuilds: a failing verdict is a `422` with `refusal.ownDns.*` naming the fix (for example the token
    permission it lacks), and the site does not move.

    **Row 45 (s1014).** A `provisioning` site past its measured p90 is STALLED: Retry terminates the old
    run and starts afresh (row-locked, so a double press starts one workflow; the second answers
    `refusal: in_flight`). A `failed` site is refused with `422` (`refusal.sites.retryCoolingDown`) for
    3 minutes after the failure, and (`refusal.sites.retryNotInGoodStanding`) when the account is not in
    good standing - exactly when `Site.install.retry.enabled` is `false`.

    **Choose the application (PROVFIX r2).** A PHP application site created with no application
    (`Site.install.application.required`) fails the same way on every build, so a retry without
    `application` is a `422` (`refusal.sites.retryNeedsApplication`) and the site does not move; with
    `application` it is written and the build restarts.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteProvisioningRetryRequest | Unset): Optional. Name another network to rebuild on
            (R42): validated exactly as `createSite` validates the same two fields. Only for a
            `failed` site; omitted, the build is retried on the same network.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteProvisioningRetry]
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
    body: SiteProvisioningRetryRequest | Unset = UNSET,
) -> Error | SiteProvisioningRetry | None:
    """Build a failed site again.

     Re-runs provisioning for a site whose build failed or never started. The transition `failed ->
    provisioning` has always been legal and the status enum's own comment says *"retry or delete"* —
    this is the door.

    **Idempotent, and pressing it twice is a success.** A site that is already `provisioning` answers
    `202` with `restarted: false` rather than a `409`: a customer pressing a button twice has not made
    an error. Three independent mechanisms make that safe — the workflow id is derived from the site id,
    the start policy is `ALLOW_DUPLICATE_FAILED_ONLY` so a completed provision can never be re-run, and
    the status transition locks and re-reads the row.

    **Another network, same click (R42).** When a DNS or CDN provider refused the domain
    (`Site.provider_refusal`), the body names the network to rebuild on; the site's provider placements
    are released so it is placed afresh on that vendor.

    ⛔ Nothing here calls Temporal (§2.9). The status change and a `site.created` event commit in one
    transaction and the existing consumer starts the workflow, so a Temporal outage cannot leave the row
    half-moved.

    A site that is `active`, `deleting` or `deleted` is a `422` — a retry re-runs the build, and those
    are past it. Requires `sites.view` and `hosting.deploy.manage`. A site that publishes DNS on the
    customer's own account (`use_own_dns`) runs the same own-DNS pre-flight a create runs before it
    rebuilds: a failing verdict is a `422` with `refusal.ownDns.*` naming the fix (for example the token
    permission it lacks), and the site does not move.

    **Row 45 (s1014).** A `provisioning` site past its measured p90 is STALLED: Retry terminates the old
    run and starts afresh (row-locked, so a double press starts one workflow; the second answers
    `refusal: in_flight`). A `failed` site is refused with `422` (`refusal.sites.retryCoolingDown`) for
    3 minutes after the failure, and (`refusal.sites.retryNotInGoodStanding`) when the account is not in
    good standing - exactly when `Site.install.retry.enabled` is `false`.

    **Choose the application (PROVFIX r2).** A PHP application site created with no application
    (`Site.install.application.required`) fails the same way on every build, so a retry without
    `application` is a `422` (`refusal.sites.retryNeedsApplication`) and the site does not move; with
    `application` it is written and the build restarts.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteProvisioningRetryRequest | Unset): Optional. Name another network to rebuild on
            (R42): validated exactly as `createSite` validates the same two fields. Only for a
            `failed` site; omitted, the build is retried on the same network.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteProvisioningRetry
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
