from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.edit_social_video_body import EditSocialVideoBody
from ...models.error import Error
from ...models.social_video import SocialVideo
from ...types import Response


def _get_kwargs(
    video_id: UUID,
    *,
    body: EditSocialVideoBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/videos/{video_id}/edit".format(
            video_id=quote(str(video_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SocialVideo | None:
    if response.status_code == 202:
        response_202 = SocialVideo.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SocialVideo]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    video_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EditSocialVideoBody,
) -> Response[Error | SocialVideo]:
    """Save a timeline edit of a finished AI video as a new clip (no AI credits).

     Audit action `social.video.edit`. The timeline editor's save (row 15b): `scenes` is the new order
    (leave one out to delete it), each with its on-screen text and `seconds` (1.5 to 8, the trim);
    `source` is the index of the original scene the row came from, so its footage and highlighted word
    follow it (null for a split half or a new scene). Queues a NEW clip with the same shape, style, look
    and language and answers `202`; the original stays in the library. No AI call is made, so no credits
    are taken. `422` `NOT_EDITABLE` when the clip is not this workspace's or not finished, `NO_TITLE`,
    `NO_SCENES`, `TOO_MANY_SCENES` (more than 8), `BUSY` while three clips are being made, `PLAN_LIMIT`
    on a plan without AI video.

    Args:
        video_id (UUID):
        body (EditSocialVideoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialVideo]
    """

    kwargs = _get_kwargs(
        video_id=video_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    video_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EditSocialVideoBody,
) -> Error | SocialVideo | None:
    """Save a timeline edit of a finished AI video as a new clip (no AI credits).

     Audit action `social.video.edit`. The timeline editor's save (row 15b): `scenes` is the new order
    (leave one out to delete it), each with its on-screen text and `seconds` (1.5 to 8, the trim);
    `source` is the index of the original scene the row came from, so its footage and highlighted word
    follow it (null for a split half or a new scene). Queues a NEW clip with the same shape, style, look
    and language and answers `202`; the original stays in the library. No AI call is made, so no credits
    are taken. `422` `NOT_EDITABLE` when the clip is not this workspace's or not finished, `NO_TITLE`,
    `NO_SCENES`, `TOO_MANY_SCENES` (more than 8), `BUSY` while three clips are being made, `PLAN_LIMIT`
    on a plan without AI video.

    Args:
        video_id (UUID):
        body (EditSocialVideoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialVideo
    """

    return sync_detailed(
        video_id=video_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    video_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EditSocialVideoBody,
) -> Response[Error | SocialVideo]:
    """Save a timeline edit of a finished AI video as a new clip (no AI credits).

     Audit action `social.video.edit`. The timeline editor's save (row 15b): `scenes` is the new order
    (leave one out to delete it), each with its on-screen text and `seconds` (1.5 to 8, the trim);
    `source` is the index of the original scene the row came from, so its footage and highlighted word
    follow it (null for a split half or a new scene). Queues a NEW clip with the same shape, style, look
    and language and answers `202`; the original stays in the library. No AI call is made, so no credits
    are taken. `422` `NOT_EDITABLE` when the clip is not this workspace's or not finished, `NO_TITLE`,
    `NO_SCENES`, `TOO_MANY_SCENES` (more than 8), `BUSY` while three clips are being made, `PLAN_LIMIT`
    on a plan without AI video.

    Args:
        video_id (UUID):
        body (EditSocialVideoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialVideo]
    """

    kwargs = _get_kwargs(
        video_id=video_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    video_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EditSocialVideoBody,
) -> Error | SocialVideo | None:
    """Save a timeline edit of a finished AI video as a new clip (no AI credits).

     Audit action `social.video.edit`. The timeline editor's save (row 15b): `scenes` is the new order
    (leave one out to delete it), each with its on-screen text and `seconds` (1.5 to 8, the trim);
    `source` is the index of the original scene the row came from, so its footage and highlighted word
    follow it (null for a split half or a new scene). Queues a NEW clip with the same shape, style, look
    and language and answers `202`; the original stays in the library. No AI call is made, so no credits
    are taken. `422` `NOT_EDITABLE` when the clip is not this workspace's or not finished, `NO_TITLE`,
    `NO_SCENES`, `TOO_MANY_SCENES` (more than 8), `BUSY` while three clips are being made, `PLAN_LIMIT`
    on a plan without AI video.

    Args:
        video_id (UUID):
        body (EditSocialVideoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialVideo
    """

    return (
        await asyncio_detailed(
            video_id=video_id,
            client=client,
            body=body,
        )
    ).parsed
