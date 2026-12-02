from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_connection_update import SeoConnectionUpdate
from ...models.seo_site_connection import SeoSiteConnection
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: SeoConnectionUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/seo-connections/{connection_id}".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoSiteConnection | None:
    if response.status_code == 200:
        response_200 = SeoSiteConnection.from_dict(response.json())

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
) -> Response[Error | SeoSiteConnection]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SeoConnectionUpdate,
) -> Response[Error | SeoSiteConnection]:
    """Change what a connected site may do, and its monthly credit limit.

     Needs `billing.payment.manage` in the connection's organization; writes the audit event
    `seo_connection.updated`. `scopes` narrows (or widens back, never beyond) the four the connection
    was minted with and must keep `seo.read`: without `seo.spend` the site reads its results and spends
    nothing; without `seo.run` it changes nothing. A site calling an operation its scopes do not cover
    gets `403` with `error.code = "insufficient_scope"`.

    `monthly_spend_cap_micros` is the most Zinn® credit the site's tools may spend per calendar month
    (USD micros; `null` removes the limit). A run on demand that would pass it is refused `403` before
    anything is spent; a scheduled run waits for the 1st of next month.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SeoConnectionUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoSiteConnection]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SeoConnectionUpdate,
) -> Error | SeoSiteConnection | None:
    """Change what a connected site may do, and its monthly credit limit.

     Needs `billing.payment.manage` in the connection's organization; writes the audit event
    `seo_connection.updated`. `scopes` narrows (or widens back, never beyond) the four the connection
    was minted with and must keep `seo.read`: without `seo.spend` the site reads its results and spends
    nothing; without `seo.run` it changes nothing. A site calling an operation its scopes do not cover
    gets `403` with `error.code = "insufficient_scope"`.

    `monthly_spend_cap_micros` is the most Zinn® credit the site's tools may spend per calendar month
    (USD micros; `null` removes the limit). A run on demand that would pass it is refused `403` before
    anything is spent; a scheduled run waits for the 1st of next month.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SeoConnectionUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoSiteConnection
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SeoConnectionUpdate,
) -> Response[Error | SeoSiteConnection]:
    """Change what a connected site may do, and its monthly credit limit.

     Needs `billing.payment.manage` in the connection's organization; writes the audit event
    `seo_connection.updated`. `scopes` narrows (or widens back, never beyond) the four the connection
    was minted with and must keep `seo.read`: without `seo.spend` the site reads its results and spends
    nothing; without `seo.run` it changes nothing. A site calling an operation its scopes do not cover
    gets `403` with `error.code = "insufficient_scope"`.

    `monthly_spend_cap_micros` is the most Zinn® credit the site's tools may spend per calendar month
    (USD micros; `null` removes the limit). A run on demand that would pass it is refused `403` before
    anything is spent; a scheduled run waits for the 1st of next month.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SeoConnectionUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoSiteConnection]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SeoConnectionUpdate,
) -> Error | SeoSiteConnection | None:
    """Change what a connected site may do, and its monthly credit limit.

     Needs `billing.payment.manage` in the connection's organization; writes the audit event
    `seo_connection.updated`. `scopes` narrows (or widens back, never beyond) the four the connection
    was minted with and must keep `seo.read`: without `seo.spend` the site reads its results and spends
    nothing; without `seo.run` it changes nothing. A site calling an operation its scopes do not cover
    gets `403` with `error.code = "insufficient_scope"`.

    `monthly_spend_cap_micros` is the most Zinn® credit the site's tools may spend per calendar month
    (USD micros; `null` removes the limit). A run on demand that would pass it is refused `403` before
    anything is spent; a scheduled run waits for the 1st of next month.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SeoConnectionUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoSiteConnection
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
