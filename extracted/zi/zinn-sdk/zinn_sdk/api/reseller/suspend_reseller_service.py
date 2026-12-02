from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_service import ResellerService
from ...models.reseller_service_hold import ResellerServiceHold
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: ResellerServiceHold | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/reseller/services/{site_id}/suspend".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerService | None:
    if response.status_code == 202:
        response_202 = ResellerService.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ResellerService]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerServiceHold | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerService]:
    """Put a client's site on a non-payment hold.

     Suspends a site you resell — the lever a billing panel pulls when your client has not paid you. The
    site stops serving and its content is retained; nothing is deleted. Requires `reseller.provision`.

    The hold is attributed to YOU, and that attribution is load-bearing: a site the malware ladder
    suspended cannot be released by `unsuspendResellerService`, and a site you suspended cannot be
    released from the abuse queue. Two different people hold two different keys to the same door, and
    neither may open the other's lock.

    Answers `202` at once (D50801): the site's server is changed by a durable workflow, not inside this
    request. The hold is recorded when the server confirms it; `serving_change` on the service shows the
    change until then (and a failure after it).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerServiceHold | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerService]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerServiceHold | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerService | None:
    """Put a client's site on a non-payment hold.

     Suspends a site you resell — the lever a billing panel pulls when your client has not paid you. The
    site stops serving and its content is retained; nothing is deleted. Requires `reseller.provision`.

    The hold is attributed to YOU, and that attribution is load-bearing: a site the malware ladder
    suspended cannot be released by `unsuspendResellerService`, and a site you suspended cannot be
    released from the abuse queue. Two different people hold two different keys to the same door, and
    neither may open the other's lock.

    Answers `202` at once (D50801): the site's server is changed by a durable workflow, not inside this
    request. The hold is recorded when the server confirms it; `serving_change` on the service shows the
    change until then (and a failure after it).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerServiceHold | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerService
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerServiceHold | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerService]:
    """Put a client's site on a non-payment hold.

     Suspends a site you resell — the lever a billing panel pulls when your client has not paid you. The
    site stops serving and its content is retained; nothing is deleted. Requires `reseller.provision`.

    The hold is attributed to YOU, and that attribution is load-bearing: a site the malware ladder
    suspended cannot be released by `unsuspendResellerService`, and a site you suspended cannot be
    released from the abuse queue. Two different people hold two different keys to the same door, and
    neither may open the other's lock.

    Answers `202` at once (D50801): the site's server is changed by a durable workflow, not inside this
    request. The hold is recorded when the server confirms it; `serving_change` on the service shows the
    change until then (and a failure after it).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerServiceHold | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerService]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerServiceHold | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerService | None:
    """Put a client's site on a non-payment hold.

     Suspends a site you resell — the lever a billing panel pulls when your client has not paid you. The
    site stops serving and its content is retained; nothing is deleted. Requires `reseller.provision`.

    The hold is attributed to YOU, and that attribution is load-bearing: a site the malware ladder
    suspended cannot be released by `unsuspendResellerService`, and a site you suspended cannot be
    released from the abuse queue. Two different people hold two different keys to the same door, and
    neither may open the other's lock.

    Answers `202` at once (D50801): the site's server is changed by a durable workflow, not inside this
    request. The hold is recorded when the server confirms it; `serving_change` on the service shows the
    change until then (and a failure after it).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerServiceHold | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerService
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
