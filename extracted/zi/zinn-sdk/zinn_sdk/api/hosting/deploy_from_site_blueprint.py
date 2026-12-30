from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_blueprint_deploy_request import SiteBlueprintDeployRequest
from ...models.site_blueprint_deployment import SiteBlueprintDeployment
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteBlueprintDeployRequest,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/site-blueprint-deploy".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteBlueprintDeployment | None:
    if response.status_code == 202:
        response_202 = SiteBlueprintDeployment.from_dict(response.json())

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
) -> Response[Error | SiteBlueprintDeployment]:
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
    body: SiteBlueprintDeployRequest,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteBlueprintDeployment]:
    """Replace a site's content with a blueprint's.

     ⛔ **Destructive.** This overwrites the site's live database and files with the contents of the named
    blueprint, then rewrites the restored content's stored web addresses to this site's domain (a
    WordPress database names its own URLs, so without that step the new site would redirect its visitors
    to the old one).

    Its own path on the **site**, beside `backups/restore`, rather than a verb on the blueprint — the
    destruction happens here, so it is gated on `hosting.backup.manage` and cannot be reached by varying
    the body of anything gentler.

    ⛔ A blueprint captured from a different **stack** is refused with a `422` (`stack_mismatch`) —
    WordPress can only be deployed onto WordPress. So is one from a different **hosting platform**
    (`platform_mismatch`), whose archive our adapter cannot restore here. A blueprint belonging to a
    **different account** is refused with `org_mismatch`, even when your token can reach both:
    hierarchical tenancy means a reseller's key spans every client organisation, and a blueprint is that
    site's whole database — it never crosses between accounts. A blueprint that is still being captured
    is `blueprint_not_ready`. A deploy already in flight on this site is a `409`. ⛔ A blueprint of an
    app other than WordPress, WooCommerce, Moodle or a plain HTML or PHP site, deployed onto a site
    OTHER than the one it was captured from is refused with `app_copy_unavailable` (temporarily): those
    apps keep their database settings in a config file the archive carries, and the copy would land
    naming the source site's database. A redeploy onto the source site itself is unaffected.

    The refusal is a **machine code**, carried in `error.details[0].code`, so a client can render it in
    the customer's own language; `error.message` is the English equivalent for a caller with no
    catalogue. ⛔ Read the code from `details`, not from `error.code` — that is the generic
    `UNPROCESSABLE_ENTITY` for every 422 this API produces.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SiteBlueprintDeployRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBlueprintDeployment]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBlueprintDeployRequest,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteBlueprintDeployment | None:
    """Replace a site's content with a blueprint's.

     ⛔ **Destructive.** This overwrites the site's live database and files with the contents of the named
    blueprint, then rewrites the restored content's stored web addresses to this site's domain (a
    WordPress database names its own URLs, so without that step the new site would redirect its visitors
    to the old one).

    Its own path on the **site**, beside `backups/restore`, rather than a verb on the blueprint — the
    destruction happens here, so it is gated on `hosting.backup.manage` and cannot be reached by varying
    the body of anything gentler.

    ⛔ A blueprint captured from a different **stack** is refused with a `422` (`stack_mismatch`) —
    WordPress can only be deployed onto WordPress. So is one from a different **hosting platform**
    (`platform_mismatch`), whose archive our adapter cannot restore here. A blueprint belonging to a
    **different account** is refused with `org_mismatch`, even when your token can reach both:
    hierarchical tenancy means a reseller's key spans every client organisation, and a blueprint is that
    site's whole database — it never crosses between accounts. A blueprint that is still being captured
    is `blueprint_not_ready`. A deploy already in flight on this site is a `409`. ⛔ A blueprint of an
    app other than WordPress, WooCommerce, Moodle or a plain HTML or PHP site, deployed onto a site
    OTHER than the one it was captured from is refused with `app_copy_unavailable` (temporarily): those
    apps keep their database settings in a config file the archive carries, and the copy would land
    naming the source site's database. A redeploy onto the source site itself is unaffected.

    The refusal is a **machine code**, carried in `error.details[0].code`, so a client can render it in
    the customer's own language; `error.message` is the English equivalent for a caller with no
    catalogue. ⛔ Read the code from `details`, not from `error.code` — that is the generic
    `UNPROCESSABLE_ENTITY` for every 422 this API produces.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SiteBlueprintDeployRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBlueprintDeployment
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBlueprintDeployRequest,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteBlueprintDeployment]:
    """Replace a site's content with a blueprint's.

     ⛔ **Destructive.** This overwrites the site's live database and files with the contents of the named
    blueprint, then rewrites the restored content's stored web addresses to this site's domain (a
    WordPress database names its own URLs, so without that step the new site would redirect its visitors
    to the old one).

    Its own path on the **site**, beside `backups/restore`, rather than a verb on the blueprint — the
    destruction happens here, so it is gated on `hosting.backup.manage` and cannot be reached by varying
    the body of anything gentler.

    ⛔ A blueprint captured from a different **stack** is refused with a `422` (`stack_mismatch`) —
    WordPress can only be deployed onto WordPress. So is one from a different **hosting platform**
    (`platform_mismatch`), whose archive our adapter cannot restore here. A blueprint belonging to a
    **different account** is refused with `org_mismatch`, even when your token can reach both:
    hierarchical tenancy means a reseller's key spans every client organisation, and a blueprint is that
    site's whole database — it never crosses between accounts. A blueprint that is still being captured
    is `blueprint_not_ready`. A deploy already in flight on this site is a `409`. ⛔ A blueprint of an
    app other than WordPress, WooCommerce, Moodle or a plain HTML or PHP site, deployed onto a site
    OTHER than the one it was captured from is refused with `app_copy_unavailable` (temporarily): those
    apps keep their database settings in a config file the archive carries, and the copy would land
    naming the source site's database. A redeploy onto the source site itself is unaffected.

    The refusal is a **machine code**, carried in `error.details[0].code`, so a client can render it in
    the customer's own language; `error.message` is the English equivalent for a caller with no
    catalogue. ⛔ Read the code from `details`, not from `error.code` — that is the generic
    `UNPROCESSABLE_ENTITY` for every 422 this API produces.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SiteBlueprintDeployRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBlueprintDeployment]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBlueprintDeployRequest,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteBlueprintDeployment | None:
    """Replace a site's content with a blueprint's.

     ⛔ **Destructive.** This overwrites the site's live database and files with the contents of the named
    blueprint, then rewrites the restored content's stored web addresses to this site's domain (a
    WordPress database names its own URLs, so without that step the new site would redirect its visitors
    to the old one).

    Its own path on the **site**, beside `backups/restore`, rather than a verb on the blueprint — the
    destruction happens here, so it is gated on `hosting.backup.manage` and cannot be reached by varying
    the body of anything gentler.

    ⛔ A blueprint captured from a different **stack** is refused with a `422` (`stack_mismatch`) —
    WordPress can only be deployed onto WordPress. So is one from a different **hosting platform**
    (`platform_mismatch`), whose archive our adapter cannot restore here. A blueprint belonging to a
    **different account** is refused with `org_mismatch`, even when your token can reach both:
    hierarchical tenancy means a reseller's key spans every client organisation, and a blueprint is that
    site's whole database — it never crosses between accounts. A blueprint that is still being captured
    is `blueprint_not_ready`. A deploy already in flight on this site is a `409`. ⛔ A blueprint of an
    app other than WordPress, WooCommerce, Moodle or a plain HTML or PHP site, deployed onto a site
    OTHER than the one it was captured from is refused with `app_copy_unavailable` (temporarily): those
    apps keep their database settings in a config file the archive carries, and the copy would land
    naming the source site's database. A redeploy onto the source site itself is unaffected.

    The refusal is a **machine code**, carried in `error.details[0].code`, so a client can render it in
    the customer's own language; `error.message` is the English equivalent for a caller with no
    catalogue. ⛔ Read the code from `details`, not from `error.code` — that is the generic
    `UNPROCESSABLE_ENTITY` for every 422 this API produces.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SiteBlueprintDeployRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBlueprintDeployment
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
