from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_build_images_confirm import SiteBuildImagesConfirm
from ...models.site_build_images_envelope import SiteBuildImagesEnvelope
from ...types import Response


def _get_kwargs(
    site_build_id: UUID,
    *,
    body: SiteBuildImagesConfirm,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ai/site-builds/{site_build_id}/images".format(
            site_build_id=quote(str(site_build_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteBuildImagesEnvelope | None:
    if response.status_code == 201:
        response_201 = SiteBuildImagesEnvelope.from_dict(response.json())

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
) -> Response[Error | SiteBuildImagesEnvelope]:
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
    body: SiteBuildImagesConfirm,
) -> Response[Error | SiteBuildImagesEnvelope]:
    """Draw the draft's images. Charges the content-images meter.

     Generates every image the markup asks for and stores it against the draft, so a publish carries the
    pictures as well as the markup.

    **Send back the total you were quoted.** If the price has moved since — the catalogue changed, a
    model was withdrawn, another tab generated some of the same images — this is refused with
    `price_moved` and nothing is charged. A confirm that charged a different number from the one on the
    screen is the one thing a money confirm must never do.

    Images already generated are skipped and not re-charged, so pressing the button twice costs nothing
    the second time.

    Two meters bill for a draft with images: the build's own generation, and this. Both are visible on
    the organization's AI usage screen.

    Requires `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBuildImagesConfirm):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBuildImagesEnvelope]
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
    body: SiteBuildImagesConfirm,
) -> Error | SiteBuildImagesEnvelope | None:
    """Draw the draft's images. Charges the content-images meter.

     Generates every image the markup asks for and stores it against the draft, so a publish carries the
    pictures as well as the markup.

    **Send back the total you were quoted.** If the price has moved since — the catalogue changed, a
    model was withdrawn, another tab generated some of the same images — this is refused with
    `price_moved` and nothing is charged. A confirm that charged a different number from the one on the
    screen is the one thing a money confirm must never do.

    Images already generated are skipped and not re-charged, so pressing the button twice costs nothing
    the second time.

    Two meters bill for a draft with images: the build's own generation, and this. Both are visible on
    the organization's AI usage screen.

    Requires `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBuildImagesConfirm):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBuildImagesEnvelope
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
    body: SiteBuildImagesConfirm,
) -> Response[Error | SiteBuildImagesEnvelope]:
    """Draw the draft's images. Charges the content-images meter.

     Generates every image the markup asks for and stores it against the draft, so a publish carries the
    pictures as well as the markup.

    **Send back the total you were quoted.** If the price has moved since — the catalogue changed, a
    model was withdrawn, another tab generated some of the same images — this is refused with
    `price_moved` and nothing is charged. A confirm that charged a different number from the one on the
    screen is the one thing a money confirm must never do.

    Images already generated are skipped and not re-charged, so pressing the button twice costs nothing
    the second time.

    Two meters bill for a draft with images: the build's own generation, and this. Both are visible on
    the organization's AI usage screen.

    Requires `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBuildImagesConfirm):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBuildImagesEnvelope]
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
    body: SiteBuildImagesConfirm,
) -> Error | SiteBuildImagesEnvelope | None:
    """Draw the draft's images. Charges the content-images meter.

     Generates every image the markup asks for and stores it against the draft, so a publish carries the
    pictures as well as the markup.

    **Send back the total you were quoted.** If the price has moved since — the catalogue changed, a
    model was withdrawn, another tab generated some of the same images — this is refused with
    `price_moved` and nothing is charged. A confirm that charged a different number from the one on the
    screen is the one thing a money confirm must never do.

    Images already generated are skipped and not re-charged, so pressing the button twice costs nothing
    the second time.

    Two meters bill for a draft with images: the build's own generation, and this. Both are visible on
    the organization's AI usage screen.

    Requires `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBuildImagesConfirm):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBuildImagesEnvelope
    """

    return (
        await asyncio_detailed(
            site_build_id=site_build_id,
            client=client,
            body=body,
        )
    ).parsed
