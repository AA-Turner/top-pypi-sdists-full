from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_compute_server_images_response_200 import ListComputeServerImagesResponse200
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/images".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListComputeServerImagesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListComputeServerImagesResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListComputeServerImagesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListComputeServerImagesResponse200]:
    """What this machine may be rebuilt to.

     ⭐⭐ **Distinct from the catalogue's per-provider image list, and the duplication is the provider's
    rather than ours.** `GET /v1/compute/catalogue` answers *"what can I build in this data centre"* — a
    property of the location. This answers *"what may THIS machine become"*, which is not the same
    question at every provider: some return only the variants inside the machine's current pricing tier
    and refuse a Linux↔Windows switch, so two identical-looking machines in one zone can differ.

    ⛔ Falls back to the provider's list where a provider has no per-machine answer, so an empty result
    means *this machine cannot be rebuilt*, never *we did not ask*. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListComputeServerImagesResponse200]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListComputeServerImagesResponse200 | None:
    """What this machine may be rebuilt to.

     ⭐⭐ **Distinct from the catalogue's per-provider image list, and the duplication is the provider's
    rather than ours.** `GET /v1/compute/catalogue` answers *"what can I build in this data centre"* — a
    property of the location. This answers *"what may THIS machine become"*, which is not the same
    question at every provider: some return only the variants inside the machine's current pricing tier
    and refuse a Linux↔Windows switch, so two identical-looking machines in one zone can differ.

    ⛔ Falls back to the provider's list where a provider has no per-machine answer, so an empty result
    means *this machine cannot be rebuilt*, never *we did not ask*. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListComputeServerImagesResponse200
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListComputeServerImagesResponse200]:
    """What this machine may be rebuilt to.

     ⭐⭐ **Distinct from the catalogue's per-provider image list, and the duplication is the provider's
    rather than ours.** `GET /v1/compute/catalogue` answers *"what can I build in this data centre"* — a
    property of the location. This answers *"what may THIS machine become"*, which is not the same
    question at every provider: some return only the variants inside the machine's current pricing tier
    and refuse a Linux↔Windows switch, so two identical-looking machines in one zone can differ.

    ⛔ Falls back to the provider's list where a provider has no per-machine answer, so an empty result
    means *this machine cannot be rebuilt*, never *we did not ask*. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListComputeServerImagesResponse200]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListComputeServerImagesResponse200 | None:
    """What this machine may be rebuilt to.

     ⭐⭐ **Distinct from the catalogue's per-provider image list, and the duplication is the provider's
    rather than ours.** `GET /v1/compute/catalogue` answers *"what can I build in this data centre"* — a
    property of the location. This answers *"what may THIS machine become"*, which is not the same
    question at every provider: some return only the variants inside the machine's current pricing tier
    and refuse a Linux↔Windows switch, so two identical-looking machines in one zone can differ.

    ⛔ Falls back to the provider's list where a provider has no per-machine answer, so an empty result
    means *this machine cannot be rebuilt*, never *we did not ask*. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListComputeServerImagesResponse200
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
