from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_cold_texts_not_sent import EmailMarketingColdTextsNotSent
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    sequence_id: UUID,
    *,
    after: UUID | Unset = UNSET,
    limit: int | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_after: str | Unset = UNSET
    if not isinstance(after, Unset):
        json_after = str(after)
    params["after"] = json_after

    params["limit"] = limit

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/email-marketing/cold/sequences/{sequence_id}/texts".format(
            sequence_id=quote(str(sequence_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingColdTextsNotSent | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingColdTextsNotSent.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingColdTextsNotSent | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    sequence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    after: UUID | Unset = UNSET,
    limit: int | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdTextsNotSent | Error]:
    """List the text messages of a sequence that were not sent.

     Who, which step and why. `state` `unknown`: the send was interrupted and nobody can confirm it; it
    is never sent again, and its credit is given back if the text was lost.

    Args:
        sequence_id (UUID):
        after (UUID | Unset):
        limit (int | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdTextsNotSent | Error]
    """

    kwargs = _get_kwargs(
        sequence_id=sequence_id,
        after=after,
        limit=limit,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sequence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    after: UUID | Unset = UNSET,
    limit: int | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdTextsNotSent | Error | None:
    """List the text messages of a sequence that were not sent.

     Who, which step and why. `state` `unknown`: the send was interrupted and nobody can confirm it; it
    is never sent again, and its credit is given back if the text was lost.

    Args:
        sequence_id (UUID):
        after (UUID | Unset):
        limit (int | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdTextsNotSent | Error
    """

    return sync_detailed(
        sequence_id=sequence_id,
        client=client,
        after=after,
        limit=limit,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    sequence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    after: UUID | Unset = UNSET,
    limit: int | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdTextsNotSent | Error]:
    """List the text messages of a sequence that were not sent.

     Who, which step and why. `state` `unknown`: the send was interrupted and nobody can confirm it; it
    is never sent again, and its credit is given back if the text was lost.

    Args:
        sequence_id (UUID):
        after (UUID | Unset):
        limit (int | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdTextsNotSent | Error]
    """

    kwargs = _get_kwargs(
        sequence_id=sequence_id,
        after=after,
        limit=limit,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sequence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    after: UUID | Unset = UNSET,
    limit: int | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdTextsNotSent | Error | None:
    """List the text messages of a sequence that were not sent.

     Who, which step and why. `state` `unknown`: the send was interrupted and nobody can confirm it; it
    is never sent again, and its credit is given back if the text was lost.

    Args:
        sequence_id (UUID):
        after (UUID | Unset):
        limit (int | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdTextsNotSent | Error
    """

    return (
        await asyncio_detailed(
            sequence_id=sequence_id,
            client=client,
            after=after,
            limit=limit,
            org_id=org_id,
        )
    ).parsed
