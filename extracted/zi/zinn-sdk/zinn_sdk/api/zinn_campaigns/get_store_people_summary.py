from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.store_people_summary import StorePeopleSummary
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/store-connect/people/summary",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StorePeopleSummary | None:
    if response.status_code == 200:
        response_200 = StorePeopleSummary.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StorePeopleSummary]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StorePeopleSummary]:
    """The store plugin reads how many people it has synced per source, for its daily reconcile.

     Store token only (docs/1297 §9.5 rule 1). Per source (`wp_user`, `woo_customer`, …): the number of
    people this store has synced and the XOR of each one's 64-bit id hash (the first 8 bytes of
    `sha256("<source>:<external_id>")`, as 16 hex digits). The plugin compares both with its own and re-
    queues any gap; its health panel shows `synced N of M`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StorePeopleSummary]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | StorePeopleSummary | None:
    """The store plugin reads how many people it has synced per source, for its daily reconcile.

     Store token only (docs/1297 §9.5 rule 1). Per source (`wp_user`, `woo_customer`, …): the number of
    people this store has synced and the XOR of each one's 64-bit id hash (the first 8 bytes of
    `sha256("<source>:<external_id>")`, as 16 hex digits). The plugin compares both with its own and re-
    queues any gap; its health panel shows `synced N of M`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StorePeopleSummary
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StorePeopleSummary]:
    """The store plugin reads how many people it has synced per source, for its daily reconcile.

     Store token only (docs/1297 §9.5 rule 1). Per source (`wp_user`, `woo_customer`, …): the number of
    people this store has synced and the XOR of each one's 64-bit id hash (the first 8 bytes of
    `sha256("<source>:<external_id>")`, as 16 hex digits). The plugin compares both with its own and re-
    queues any gap; its health panel shows `synced N of M`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StorePeopleSummary]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | StorePeopleSummary | None:
    """The store plugin reads how many people it has synced per source, for its daily reconcile.

     Store token only (docs/1297 §9.5 rule 1). Per source (`wp_user`, `woo_customer`, …): the number of
    people this store has synced and the XOR of each one's 64-bit id hash (the first 8 bytes of
    `sha256("<source>:<external_id>")`, as 16 hex digits). The plugin compares both with its own and re-
    queues any gap; its health panel shows `synced N of M`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StorePeopleSummary
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
