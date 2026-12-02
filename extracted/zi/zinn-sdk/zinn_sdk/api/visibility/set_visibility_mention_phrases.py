from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_visibility_mention_phrases_body import SetVisibilityMentionPhrasesBody
from ...models.visibility_target import VisibilityTarget
from ...types import Response


def _get_kwargs(
    target_id: UUID,
    *,
    body: SetVisibilityMentionPhrasesBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/visibility/targets/{target_id}/mention-phrases".format(
            target_id=quote(str(target_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VisibilityTarget | None:
    if response.status_code == 200:
        response_200 = VisibilityTarget.from_dict(response.json())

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
) -> Response[Error | VisibilityTarget]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SetVisibilityMentionPhrasesBody,
) -> Response[Error | VisibilityTarget]:
    """Set the phrases to listen for across the web, and how often.

     Replaces this domain's phrase list wholesale. Only the list is written — each phrase's schedule
    belongs to the checks, so fixing a typo or changing a frequency never resets a phrase to "due now"
    and never buys a check nobody asked for. A newly added phrase is checked on the next sweep.

    Refused with `422`, never truncated: more phrases than the plan allows (counted across all the
    organisation's domains), a schedule that plans more checks a month than the plan includes, a phrase
    already listened for on another domain (it would be the same answer bought twice), or a phrase
    shorter than three characters.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetVisibilityMentionPhrasesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityTarget]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SetVisibilityMentionPhrasesBody,
) -> Error | VisibilityTarget | None:
    """Set the phrases to listen for across the web, and how often.

     Replaces this domain's phrase list wholesale. Only the list is written — each phrase's schedule
    belongs to the checks, so fixing a typo or changing a frequency never resets a phrase to "due now"
    and never buys a check nobody asked for. A newly added phrase is checked on the next sweep.

    Refused with `422`, never truncated: more phrases than the plan allows (counted across all the
    organisation's domains), a schedule that plans more checks a month than the plan includes, a phrase
    already listened for on another domain (it would be the same answer bought twice), or a phrase
    shorter than three characters.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetVisibilityMentionPhrasesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityTarget
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SetVisibilityMentionPhrasesBody,
) -> Response[Error | VisibilityTarget]:
    """Set the phrases to listen for across the web, and how often.

     Replaces this domain's phrase list wholesale. Only the list is written — each phrase's schedule
    belongs to the checks, so fixing a typo or changing a frequency never resets a phrase to "due now"
    and never buys a check nobody asked for. A newly added phrase is checked on the next sweep.

    Refused with `422`, never truncated: more phrases than the plan allows (counted across all the
    organisation's domains), a schedule that plans more checks a month than the plan includes, a phrase
    already listened for on another domain (it would be the same answer bought twice), or a phrase
    shorter than three characters.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetVisibilityMentionPhrasesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityTarget]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SetVisibilityMentionPhrasesBody,
) -> Error | VisibilityTarget | None:
    """Set the phrases to listen for across the web, and how often.

     Replaces this domain's phrase list wholesale. Only the list is written — each phrase's schedule
    belongs to the checks, so fixing a typo or changing a frequency never resets a phrase to "due now"
    and never buys a check nobody asked for. A newly added phrase is checked on the next sweep.

    Refused with `422`, never truncated: more phrases than the plan allows (counted across all the
    organisation's domains), a schedule that plans more checks a month than the plan includes, a phrase
    already listened for on another domain (it would be the same answer bought twice), or a phrase
    shorter than three characters.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetVisibilityMentionPhrasesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityTarget
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
            body=body,
        )
    ).parsed
