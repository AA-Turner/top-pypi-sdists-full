from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mark_seo_autopilot_mention_posted_body import MarkSeoAutopilotMentionPostedBody
from ...models.seo_autopilot_mention_posted import SeoAutopilotMentionPosted
from ...types import Response


def _get_kwargs(
    mention_id: UUID,
    *,
    body: MarkSeoAutopilotMentionPostedBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-autopilot/mentions/{mention_id}/posted".format(
            mention_id=quote(str(mention_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoAutopilotMentionPosted | None:
    if response.status_code == 200:
        response_200 = SeoAutopilotMentionPosted.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoAutopilotMentionPosted]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    mention_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarkSeoAutopilotMentionPostedBody,
) -> Response[Error | SeoAutopilotMentionPosted]:
    """The customer posted the drafted answer; record its public URL and check it.

     Records the public URL of the posted answer and checks at once that it shows the brand or its page
    (`verified`); otherwise the sweep keeps checking it. A Quora answer cannot be fetched (Quora walls
    every server), so it is checked by finding its exact URL in Google's index, daily for 30 days
    (`detail` `awaiting_index_check`, then `not_indexed_yet` until it is indexed). `422` with code
    `invalid_url`, `not_queued` or `own_site`; `404` for another organisation's row. Audit-logged.

    Args:
        mention_id (UUID):
        body (MarkSeoAutopilotMentionPostedBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotMentionPosted]
    """

    kwargs = _get_kwargs(
        mention_id=mention_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    mention_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarkSeoAutopilotMentionPostedBody,
) -> Error | SeoAutopilotMentionPosted | None:
    """The customer posted the drafted answer; record its public URL and check it.

     Records the public URL of the posted answer and checks at once that it shows the brand or its page
    (`verified`); otherwise the sweep keeps checking it. A Quora answer cannot be fetched (Quora walls
    every server), so it is checked by finding its exact URL in Google's index, daily for 30 days
    (`detail` `awaiting_index_check`, then `not_indexed_yet` until it is indexed). `422` with code
    `invalid_url`, `not_queued` or `own_site`; `404` for another organisation's row. Audit-logged.

    Args:
        mention_id (UUID):
        body (MarkSeoAutopilotMentionPostedBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotMentionPosted
    """

    return sync_detailed(
        mention_id=mention_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    mention_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarkSeoAutopilotMentionPostedBody,
) -> Response[Error | SeoAutopilotMentionPosted]:
    """The customer posted the drafted answer; record its public URL and check it.

     Records the public URL of the posted answer and checks at once that it shows the brand or its page
    (`verified`); otherwise the sweep keeps checking it. A Quora answer cannot be fetched (Quora walls
    every server), so it is checked by finding its exact URL in Google's index, daily for 30 days
    (`detail` `awaiting_index_check`, then `not_indexed_yet` until it is indexed). `422` with code
    `invalid_url`, `not_queued` or `own_site`; `404` for another organisation's row. Audit-logged.

    Args:
        mention_id (UUID):
        body (MarkSeoAutopilotMentionPostedBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotMentionPosted]
    """

    kwargs = _get_kwargs(
        mention_id=mention_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mention_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarkSeoAutopilotMentionPostedBody,
) -> Error | SeoAutopilotMentionPosted | None:
    """The customer posted the drafted answer; record its public URL and check it.

     Records the public URL of the posted answer and checks at once that it shows the brand or its page
    (`verified`); otherwise the sweep keeps checking it. A Quora answer cannot be fetched (Quora walls
    every server), so it is checked by finding its exact URL in Google's index, daily for 30 days
    (`detail` `awaiting_index_check`, then `not_indexed_yet` until it is indexed). `422` with code
    `invalid_url`, `not_queued` or `own_site`; `404` for another organisation's row. Audit-logged.

    Args:
        mention_id (UUID):
        body (MarkSeoAutopilotMentionPostedBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotMentionPosted
    """

    return (
        await asyncio_detailed(
            mention_id=mention_id,
            client=client,
            body=body,
        )
    ).parsed
