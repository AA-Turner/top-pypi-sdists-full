from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.send_client_report_reply_to_code_response_202 import SendClientReportReplyToCodeResponse202
from ...types import Response


def _get_kwargs(
    brand_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/client-reports/brands/{brand_id}/reply-to/code".format(
            brand_id=quote(str(brand_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SendClientReportReplyToCodeResponse202 | None:
    if response.status_code == 202:
        response_202 = SendClientReportReplyToCodeResponse202.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SendClientReportReplyToCodeResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SendClientReportReplyToCodeResponse202]:
    """E-mail a confirmation code to the look's reply-to address.

     ⛔ Pro and Agency only (`own_sender`). Replies to a report reach the reply-to address only once it is
    confirmed, so a report can never tell a client to reply to an address nobody proved they read.
    Requires `sites.create`.

    Args:
        brand_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SendClientReportReplyToCodeResponse202]
    """

    kwargs = _get_kwargs(
        brand_id=brand_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SendClientReportReplyToCodeResponse202 | None:
    """E-mail a confirmation code to the look's reply-to address.

     ⛔ Pro and Agency only (`own_sender`). Replies to a report reach the reply-to address only once it is
    confirmed, so a report can never tell a client to reply to an address nobody proved they read.
    Requires `sites.create`.

    Args:
        brand_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SendClientReportReplyToCodeResponse202
    """

    return sync_detailed(
        brand_id=brand_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SendClientReportReplyToCodeResponse202]:
    """E-mail a confirmation code to the look's reply-to address.

     ⛔ Pro and Agency only (`own_sender`). Replies to a report reach the reply-to address only once it is
    confirmed, so a report can never tell a client to reply to an address nobody proved they read.
    Requires `sites.create`.

    Args:
        brand_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SendClientReportReplyToCodeResponse202]
    """

    kwargs = _get_kwargs(
        brand_id=brand_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SendClientReportReplyToCodeResponse202 | None:
    """E-mail a confirmation code to the look's reply-to address.

     ⛔ Pro and Agency only (`own_sender`). Replies to a report reach the reply-to address only once it is
    confirmed, so a report can never tell a client to reply to an address nobody proved they read.
    Requires `sites.create`.

    Args:
        brand_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SendClientReportReplyToCodeResponse202
    """

    return (
        await asyncio_detailed(
            brand_id=brand_id,
            client=client,
        )
    ).parsed
