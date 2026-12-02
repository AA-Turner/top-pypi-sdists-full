from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_maker_preview_envelope import SiteMakerPreviewEnvelope
from ...models.site_maker_preview_request import SiteMakerPreviewRequest
from ...types import Response


def _get_kwargs(
    site_build_id: UUID,
    *,
    body: SiteMakerPreviewRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ai/site-builds/{site_build_id}/preview".format(
            site_build_id=quote(str(site_build_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteMakerPreviewEnvelope | None:
    if response.status_code == 200:
        response_200 = SiteMakerPreviewEnvelope.from_dict(response.json())

        return response_200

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
) -> Response[Error | SiteMakerPreviewEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMakerPreviewRequest,
) -> Response[Error | SiteMakerPreviewEnvelope]:
    """What publishing this draft would do to that site. Changes nothing.

     Answers "what happens if the site is already there" before anything happens: which existing files
    are kept, which are added, which would be **overwritten**, and which generated files would be
    renamed to avoid a collision.

    This runs the same guard the publication itself runs, not a second description of it. A preview
    computed by different code is a promise the real path never made, and it would be wrong in exactly
    the cases that matter.

    The preview does **not** require the typed confirmation that a `replace` needs. A customer has to be
    able to see what would be destroyed before deciding to confirm it; demanding the confirmation in
    order to show the consequence is the wrong way round.

    Requires `hosting.deploy.manage`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMakerPreviewRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMakerPreviewEnvelope]
    """

    kwargs = _get_kwargs(
        site_build_id=site_build_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMakerPreviewRequest,
) -> Error | SiteMakerPreviewEnvelope | None:
    """What publishing this draft would do to that site. Changes nothing.

     Answers "what happens if the site is already there" before anything happens: which existing files
    are kept, which are added, which would be **overwritten**, and which generated files would be
    renamed to avoid a collision.

    This runs the same guard the publication itself runs, not a second description of it. A preview
    computed by different code is a promise the real path never made, and it would be wrong in exactly
    the cases that matter.

    The preview does **not** require the typed confirmation that a `replace` needs. A customer has to be
    able to see what would be destroyed before deciding to confirm it; demanding the confirmation in
    order to show the consequence is the wrong way round.

    Requires `hosting.deploy.manage`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMakerPreviewRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMakerPreviewEnvelope
    """

    return sync_detailed(
        site_build_id=site_build_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMakerPreviewRequest,
) -> Response[Error | SiteMakerPreviewEnvelope]:
    """What publishing this draft would do to that site. Changes nothing.

     Answers "what happens if the site is already there" before anything happens: which existing files
    are kept, which are added, which would be **overwritten**, and which generated files would be
    renamed to avoid a collision.

    This runs the same guard the publication itself runs, not a second description of it. A preview
    computed by different code is a promise the real path never made, and it would be wrong in exactly
    the cases that matter.

    The preview does **not** require the typed confirmation that a `replace` needs. A customer has to be
    able to see what would be destroyed before deciding to confirm it; demanding the confirmation in
    order to show the consequence is the wrong way round.

    Requires `hosting.deploy.manage`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMakerPreviewRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMakerPreviewEnvelope]
    """

    kwargs = _get_kwargs(
        site_build_id=site_build_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMakerPreviewRequest,
) -> Error | SiteMakerPreviewEnvelope | None:
    """What publishing this draft would do to that site. Changes nothing.

     Answers "what happens if the site is already there" before anything happens: which existing files
    are kept, which are added, which would be **overwritten**, and which generated files would be
    renamed to avoid a collision.

    This runs the same guard the publication itself runs, not a second description of it. A preview
    computed by different code is a promise the real path never made, and it would be wrong in exactly
    the cases that matter.

    The preview does **not** require the typed confirmation that a `replace` needs. A customer has to be
    able to see what would be destroyed before deciding to confirm it; demanding the confirmation in
    order to show the consequence is the wrong way round.

    Requires `hosting.deploy.manage`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMakerPreviewRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMakerPreviewEnvelope
    """

    return (
        await asyncio_detailed(
            site_build_id=site_build_id,
            client=client,
            body=body,
        )
    ).parsed
