from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_translation import SiteTranslation
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/translation/tryout".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteTranslation | None:
    if response.status_code == 201:
        response_201 = SiteTranslation.from_dict(response.json())

        return response_201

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteTranslation]:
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
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteTranslation]:
    """Start the account's free 2,000-word Site Translation try-out on this site.

     Owner answer A229: one free try-out per account, 2,000 words translated into every language. It
    switches translation on exactly as a purchase does, at the `site_translation_tryout` tier, and the
    next read translates the pages that fit in 2,000 words, in the site's own order. A paid tier bought
    later replaces it.

    One per account AND one per person (A236): the multi-account guard is asked on its own line, so a
    second account of the same person is refused. Also refused for a site already on a plan and for an
    account not in good standing. Charges nothing. Requires `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTranslation]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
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
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteTranslation | None:
    """Start the account's free 2,000-word Site Translation try-out on this site.

     Owner answer A229: one free try-out per account, 2,000 words translated into every language. It
    switches translation on exactly as a purchase does, at the `site_translation_tryout` tier, and the
    next read translates the pages that fit in 2,000 words, in the site's own order. A paid tier bought
    later replaces it.

    One per account AND one per person (A236): the multi-account guard is asked on its own line, so a
    second account of the same person is refused. Also refused for a site already on a plan and for an
    account not in good standing. Charges nothing. Requires `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTranslation
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteTranslation]:
    """Start the account's free 2,000-word Site Translation try-out on this site.

     Owner answer A229: one free try-out per account, 2,000 words translated into every language. It
    switches translation on exactly as a purchase does, at the `site_translation_tryout` tier, and the
    next read translates the pages that fit in 2,000 words, in the site's own order. A paid tier bought
    later replaces it.

    One per account AND one per person (A236): the multi-account guard is asked on its own line, so a
    second account of the same person is refused. Also refused for a site already on a plan and for an
    account not in good standing. Charges nothing. Requires `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTranslation]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteTranslation | None:
    """Start the account's free 2,000-word Site Translation try-out on this site.

     Owner answer A229: one free try-out per account, 2,000 words translated into every language. It
    switches translation on exactly as a purchase does, at the `site_translation_tryout` tier, and the
    next read translates the pages that fit in 2,000 words, in the site's own order. A paid tier bought
    later replaces it.

    One per account AND one per person (A236): the multi-account guard is asked on its own line, so a
    second account of the same person is refused. Also refused for a site already on a plan and for an
    account not in good standing. Charges nothing. Requires `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTranslation
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            idempotency_key=idempotency_key,
        )
    ).parsed
