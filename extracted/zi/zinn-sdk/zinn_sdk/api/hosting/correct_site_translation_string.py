from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.correct_site_translation_string_body import CorrectSiteTranslationStringBody
from ...models.error import Error
from ...models.site_translation_string import SiteTranslationString
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    translation_id: UUID,
    *,
    body: CorrectSiteTranslationStringBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/translation/strings/{translation_id}".format(
            site_id=quote(str(site_id), safe=""),
            translation_id=quote(str(translation_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteTranslationString | None:
    if response.status_code == 200:
        response_200 = SiteTranslationString.from_dict(response.json())

        return response_200

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteTranslationString]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    translation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CorrectSiteTranslationStringBody,
) -> Response[Error | SiteTranslationString]:
    """Replace one translation with the customer's own wording.

     The site serves the new wording on its next fetch. It is kept until the English source changes:
    later translation passes never write over it. No AI call is made. Requires
    `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        translation_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CorrectSiteTranslationStringBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTranslationString]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        translation_id=translation_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    translation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CorrectSiteTranslationStringBody,
) -> Error | SiteTranslationString | None:
    """Replace one translation with the customer's own wording.

     The site serves the new wording on its next fetch. It is kept until the English source changes:
    later translation passes never write over it. No AI call is made. Requires
    `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        translation_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CorrectSiteTranslationStringBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTranslationString
    """

    return sync_detailed(
        site_id=site_id,
        translation_id=translation_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    translation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CorrectSiteTranslationStringBody,
) -> Response[Error | SiteTranslationString]:
    """Replace one translation with the customer's own wording.

     The site serves the new wording on its next fetch. It is kept until the English source changes:
    later translation passes never write over it. No AI call is made. Requires
    `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        translation_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CorrectSiteTranslationStringBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTranslationString]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        translation_id=translation_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    translation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CorrectSiteTranslationStringBody,
) -> Error | SiteTranslationString | None:
    """Replace one translation with the customer's own wording.

     The site serves the new wording on its next fetch. It is kept until the English source changes:
    later translation passes never write over it. No AI call is made. Requires
    `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        translation_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CorrectSiteTranslationStringBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTranslationString
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            translation_id=translation_id,
            client=client,
            body=body,
        )
    ).parsed
