from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.status_page import StatusPage
from ...types import Response


def _get_kwargs(
    page_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/uptime/status-pages/{page_id}/hostname/verify".format(
            page_id=quote(str(page_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | StatusPage | None:
    if response.status_code == 200:
        response_200 = StatusPage.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = StatusPage.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | StatusPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    page_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StatusPage]:
    """Prove the claimed own address, then register it at the edge.

     Reads the claim's TXT record (`_domain-verify.<address>`) from a public resolver and, when it
    carries the claim's token, registers the address at the edge (`201`, with the CNAME to publish in
    `hostname_records`). The record missing ⇒ `422` naming it; the resolver not answering ⇒ `503` and
    nothing changes; an account not in good standing ⇒ `403`. An address any status page or agency panel
    already holds ⇒ `409`, refused before the edge is asked and without saying whose. If the hourly
    sweep attached it a moment earlier, `200` with the attached address — it is never registered twice.

    Args:
        page_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusPage]
    """

    kwargs = _get_kwargs(
        page_id=page_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    page_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | StatusPage | None:
    """Prove the claimed own address, then register it at the edge.

     Reads the claim's TXT record (`_domain-verify.<address>`) from a public resolver and, when it
    carries the claim's token, registers the address at the edge (`201`, with the CNAME to publish in
    `hostname_records`). The record missing ⇒ `422` naming it; the resolver not answering ⇒ `503` and
    nothing changes; an account not in good standing ⇒ `403`. An address any status page or agency panel
    already holds ⇒ `409`, refused before the edge is asked and without saying whose. If the hourly
    sweep attached it a moment earlier, `200` with the attached address — it is never registered twice.

    Args:
        page_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusPage
    """

    return sync_detailed(
        page_id=page_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    page_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StatusPage]:
    """Prove the claimed own address, then register it at the edge.

     Reads the claim's TXT record (`_domain-verify.<address>`) from a public resolver and, when it
    carries the claim's token, registers the address at the edge (`201`, with the CNAME to publish in
    `hostname_records`). The record missing ⇒ `422` naming it; the resolver not answering ⇒ `503` and
    nothing changes; an account not in good standing ⇒ `403`. An address any status page or agency panel
    already holds ⇒ `409`, refused before the edge is asked and without saying whose. If the hourly
    sweep attached it a moment earlier, `200` with the attached address — it is never registered twice.

    Args:
        page_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusPage]
    """

    kwargs = _get_kwargs(
        page_id=page_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    page_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | StatusPage | None:
    """Prove the claimed own address, then register it at the edge.

     Reads the claim's TXT record (`_domain-verify.<address>`) from a public resolver and, when it
    carries the claim's token, registers the address at the edge (`201`, with the CNAME to publish in
    `hostname_records`). The record missing ⇒ `422` naming it; the resolver not answering ⇒ `503` and
    nothing changes; an account not in good standing ⇒ `403`. An address any status page or agency panel
    already holds ⇒ `409`, refused before the edge is asked and without saying whose. If the hourly
    sweep attached it a moment earlier, `200` with the attached address — it is never registered twice.

    Args:
        page_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusPage
    """

    return (
        await asyncio_detailed(
            page_id=page_id,
            client=client,
        )
    ).parsed
