from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.listing_sync_write_result import ListingSyncWriteResult
from ...models.upsert_synced_listing_body import UpsertSyncedListingBody
from ...models.upsert_synced_listing_project import UpsertSyncedListingProject
from ...types import UNSET, Response


def _get_kwargs(
    ref: str,
    *,
    body: UpsertSyncedListingBody,
    project: UpsertSyncedListingProject,
    x_share_timestamp: str,
    x_share_signature: str,
    idempotency_key: UUID,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Share-Timestamp"] = str(x_share_timestamp)

    headers["X-Share-Signature"] = str(x_share_signature)

    headers["Idempotency-Key"] = str(idempotency_key)

    params: dict[str, Any] = {}

    json_project = project.value
    params["project"] = json_project

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/listing-sync/listings/{ref}".format(
            ref=quote(str(ref), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ListingSyncWriteResult | None:
    if response.status_code == 200:
        response_200 = ListingSyncWriteResult.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if response.status_code == 413:
        response_413 = cast(Any, None)
        return response_413

    if response.status_code == 422:
        response_422 = cast(Any, None)
        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ListingSyncWriteResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    ref: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpsertSyncedListingBody,
    project: UpsertSyncedListingProject,
    x_share_timestamp: str,
    x_share_signature: str,
    idempotency_key: UUID,
) -> Response[Any | ListingSyncWriteResult]:
    """The partner marketplace pushes one of its websites/businesses for sale to the V2 marketplace as a
    mirror.

     **Unauthenticated by design**, HMAC-signed server-to-server. Creates or updates the mirror of a
    partner listing. A version not newer than the stored one is not applied (`reason: stale`); a sold
    mirror never changes again (`reason: sold`); a listing hidden by our staff stays hidden; new or
    changed content always waits for staff review and is never auto-published. Buying always links out
    to the origin listing (`buy: link_out`). Seller contact details are refused (422 `pii_field`); HTML
    in text is stripped.

    Args:
        ref (str):
        project (UpsertSyncedListingProject):
        x_share_timestamp (str):
        x_share_signature (str):
        idempotency_key (UUID):
        body (UpsertSyncedListingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ListingSyncWriteResult]
    """

    kwargs = _get_kwargs(
        ref=ref,
        body=body,
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    ref: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpsertSyncedListingBody,
    project: UpsertSyncedListingProject,
    x_share_timestamp: str,
    x_share_signature: str,
    idempotency_key: UUID,
) -> Any | ListingSyncWriteResult | None:
    """The partner marketplace pushes one of its websites/businesses for sale to the V2 marketplace as a
    mirror.

     **Unauthenticated by design**, HMAC-signed server-to-server. Creates or updates the mirror of a
    partner listing. A version not newer than the stored one is not applied (`reason: stale`); a sold
    mirror never changes again (`reason: sold`); a listing hidden by our staff stays hidden; new or
    changed content always waits for staff review and is never auto-published. Buying always links out
    to the origin listing (`buy: link_out`). Seller contact details are refused (422 `pii_field`); HTML
    in text is stripped.

    Args:
        ref (str):
        project (UpsertSyncedListingProject):
        x_share_timestamp (str):
        x_share_signature (str):
        idempotency_key (UUID):
        body (UpsertSyncedListingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ListingSyncWriteResult
    """

    return sync_detailed(
        ref=ref,
        client=client,
        body=body,
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    ref: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpsertSyncedListingBody,
    project: UpsertSyncedListingProject,
    x_share_timestamp: str,
    x_share_signature: str,
    idempotency_key: UUID,
) -> Response[Any | ListingSyncWriteResult]:
    """The partner marketplace pushes one of its websites/businesses for sale to the V2 marketplace as a
    mirror.

     **Unauthenticated by design**, HMAC-signed server-to-server. Creates or updates the mirror of a
    partner listing. A version not newer than the stored one is not applied (`reason: stale`); a sold
    mirror never changes again (`reason: sold`); a listing hidden by our staff stays hidden; new or
    changed content always waits for staff review and is never auto-published. Buying always links out
    to the origin listing (`buy: link_out`). Seller contact details are refused (422 `pii_field`); HTML
    in text is stripped.

    Args:
        ref (str):
        project (UpsertSyncedListingProject):
        x_share_timestamp (str):
        x_share_signature (str):
        idempotency_key (UUID):
        body (UpsertSyncedListingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ListingSyncWriteResult]
    """

    kwargs = _get_kwargs(
        ref=ref,
        body=body,
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    ref: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpsertSyncedListingBody,
    project: UpsertSyncedListingProject,
    x_share_timestamp: str,
    x_share_signature: str,
    idempotency_key: UUID,
) -> Any | ListingSyncWriteResult | None:
    """The partner marketplace pushes one of its websites/businesses for sale to the V2 marketplace as a
    mirror.

     **Unauthenticated by design**, HMAC-signed server-to-server. Creates or updates the mirror of a
    partner listing. A version not newer than the stored one is not applied (`reason: stale`); a sold
    mirror never changes again (`reason: sold`); a listing hidden by our staff stays hidden; new or
    changed content always waits for staff review and is never auto-published. Buying always links out
    to the origin listing (`buy: link_out`). Seller contact details are refused (422 `pii_field`); HTML
    in text is stripped.

    Args:
        ref (str):
        project (UpsertSyncedListingProject):
        x_share_timestamp (str):
        x_share_signature (str):
        idempotency_key (UUID):
        body (UpsertSyncedListingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ListingSyncWriteResult
    """

    return (
        await asyncio_detailed(
            ref=ref,
            client=client,
            body=body,
            project=project,
            x_share_timestamp=x_share_timestamp,
            x_share_signature=x_share_signature,
            idempotency_key=idempotency_key,
        )
    ).parsed
