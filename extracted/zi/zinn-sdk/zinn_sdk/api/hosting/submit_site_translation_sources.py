from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_translation_refresh import SiteTranslationRefresh
from ...models.site_translation_source_submission import SiteTranslationSourceSubmission
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteTranslationSourceSubmission,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/translation/sources".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteTranslationRefresh | None:
    if response.status_code == 202:
        response_202 = SiteTranslationRefresh.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = SiteTranslationRefresh.from_dict(response.json())

        return response_402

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
) -> Response[Error | SiteTranslationRefresh]:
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
    body: SiteTranslationSourceSubmission,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteTranslationRefresh]:
    """The site tells us every translatable string it has.

     The push counterpart of `refreshSiteTranslation`, and it exists because a REST read of a WordPress
    post returns four fields — title, body, excerpt, slug — and a site is made of far more than that.
    Product attributes, variation names, category descriptions, menu labels, image alt text and every
    SEO field Yoast or Rank Math keeps in post meta are invisible to that read, and between them they
    are most of the words a visitor actually looks at. The Zinn® Translate plugin runs inside WordPress,
    enumerates all of it, and submits it here.

    **This is a point of spend**, so it asks entitlement, good standing (`CLAUDE.md` §2.46) and the tier
    allowance before registering anything, exactly as the pull path does and through the same helper. A
    `402` means the account is on hold, or the site holds more words than the tier covers.

    **The submission is the complete inventory, not a delta**, and that is load-bearing: anything the
    site does NOT send is retired (`CLAUDE.md` §2.52), so a deleted page stops being translated instead
    of being paid for for ever. Sending a partial list therefore deletes the translations of everything
    you left out. Registration is idempotent at the same content hash, so re-submitting an unchanged
    site costs nothing. Requires `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SiteTranslationSourceSubmission): A site's COMPLETE translatable inventory. Anything
            absent from it is retired, so a partial list deletes the translations of everything it
            leaves out.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTranslationRefresh]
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
    body: SiteTranslationSourceSubmission,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteTranslationRefresh | None:
    """The site tells us every translatable string it has.

     The push counterpart of `refreshSiteTranslation`, and it exists because a REST read of a WordPress
    post returns four fields — title, body, excerpt, slug — and a site is made of far more than that.
    Product attributes, variation names, category descriptions, menu labels, image alt text and every
    SEO field Yoast or Rank Math keeps in post meta are invisible to that read, and between them they
    are most of the words a visitor actually looks at. The Zinn® Translate plugin runs inside WordPress,
    enumerates all of it, and submits it here.

    **This is a point of spend**, so it asks entitlement, good standing (`CLAUDE.md` §2.46) and the tier
    allowance before registering anything, exactly as the pull path does and through the same helper. A
    `402` means the account is on hold, or the site holds more words than the tier covers.

    **The submission is the complete inventory, not a delta**, and that is load-bearing: anything the
    site does NOT send is retired (`CLAUDE.md` §2.52), so a deleted page stops being translated instead
    of being paid for for ever. Sending a partial list therefore deletes the translations of everything
    you left out. Registration is idempotent at the same content hash, so re-submitting an unchanged
    site costs nothing. Requires `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SiteTranslationSourceSubmission): A site's COMPLETE translatable inventory. Anything
            absent from it is retired, so a partial list deletes the translations of everything it
            leaves out.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTranslationRefresh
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
    body: SiteTranslationSourceSubmission,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteTranslationRefresh]:
    """The site tells us every translatable string it has.

     The push counterpart of `refreshSiteTranslation`, and it exists because a REST read of a WordPress
    post returns four fields — title, body, excerpt, slug — and a site is made of far more than that.
    Product attributes, variation names, category descriptions, menu labels, image alt text and every
    SEO field Yoast or Rank Math keeps in post meta are invisible to that read, and between them they
    are most of the words a visitor actually looks at. The Zinn® Translate plugin runs inside WordPress,
    enumerates all of it, and submits it here.

    **This is a point of spend**, so it asks entitlement, good standing (`CLAUDE.md` §2.46) and the tier
    allowance before registering anything, exactly as the pull path does and through the same helper. A
    `402` means the account is on hold, or the site holds more words than the tier covers.

    **The submission is the complete inventory, not a delta**, and that is load-bearing: anything the
    site does NOT send is retired (`CLAUDE.md` §2.52), so a deleted page stops being translated instead
    of being paid for for ever. Sending a partial list therefore deletes the translations of everything
    you left out. Registration is idempotent at the same content hash, so re-submitting an unchanged
    site costs nothing. Requires `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SiteTranslationSourceSubmission): A site's COMPLETE translatable inventory. Anything
            absent from it is retired, so a partial list deletes the translations of everything it
            leaves out.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTranslationRefresh]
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
    body: SiteTranslationSourceSubmission,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteTranslationRefresh | None:
    """The site tells us every translatable string it has.

     The push counterpart of `refreshSiteTranslation`, and it exists because a REST read of a WordPress
    post returns four fields — title, body, excerpt, slug — and a site is made of far more than that.
    Product attributes, variation names, category descriptions, menu labels, image alt text and every
    SEO field Yoast or Rank Math keeps in post meta are invisible to that read, and between them they
    are most of the words a visitor actually looks at. The Zinn® Translate plugin runs inside WordPress,
    enumerates all of it, and submits it here.

    **This is a point of spend**, so it asks entitlement, good standing (`CLAUDE.md` §2.46) and the tier
    allowance before registering anything, exactly as the pull path does and through the same helper. A
    `402` means the account is on hold, or the site holds more words than the tier covers.

    **The submission is the complete inventory, not a delta**, and that is load-bearing: anything the
    site does NOT send is retired (`CLAUDE.md` §2.52), so a deleted page stops being translated instead
    of being paid for for ever. Sending a partial list therefore deletes the translations of everything
    you left out. Registration is idempotent at the same content hash, so re-submitting an unchanged
    site costs nothing. Requires `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SiteTranslationSourceSubmission): A site's COMPLETE translatable inventory. Anything
            absent from it is retired, so a partial list deletes the translations of everything it
            leaves out.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTranslationRefresh
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
