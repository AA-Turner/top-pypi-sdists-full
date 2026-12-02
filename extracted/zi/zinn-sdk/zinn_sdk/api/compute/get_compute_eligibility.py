from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_eligibility import ComputeEligibility
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/eligibility",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeEligibility | Error | None:
    if response.status_code == 200:
        response_200 = ComputeEligibility.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[ComputeEligibility | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[ComputeEligibility | Error]:
    """Whether this organisation may buy a machine on our own cloud.

     What stands between this organisation and a server on our own cloud (W43-50, owner ruling
    2026-09-11): a **verified email** on an owner and a **verified card** before the first server; an
    **ID check only when a fraud signal fires** (or staff ask for one); and **limits** on what a new
    account may run — servers, vCPUs and committed monthly spend.

    `blockers` lists what is missing in the order the customer can act on it and `may_order` is true
    exactly when it is empty. ⛔ The signals that raised an ID check are deliberately absent: telling an
    applicant which detector fired tells a fraudster which input to change. Reading this may record a
    newly fired signal. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeEligibility | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> ComputeEligibility | Error | None:
    """Whether this organisation may buy a machine on our own cloud.

     What stands between this organisation and a server on our own cloud (W43-50, owner ruling
    2026-09-11): a **verified email** on an owner and a **verified card** before the first server; an
    **ID check only when a fraud signal fires** (or staff ask for one); and **limits** on what a new
    account may run — servers, vCPUs and committed monthly spend.

    `blockers` lists what is missing in the order the customer can act on it and `may_order` is true
    exactly when it is empty. ⛔ The signals that raised an ID check are deliberately absent: telling an
    applicant which detector fired tells a fraudster which input to change. Reading this may record a
    newly fired signal. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeEligibility | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[ComputeEligibility | Error]:
    """Whether this organisation may buy a machine on our own cloud.

     What stands between this organisation and a server on our own cloud (W43-50, owner ruling
    2026-09-11): a **verified email** on an owner and a **verified card** before the first server; an
    **ID check only when a fraud signal fires** (or staff ask for one); and **limits** on what a new
    account may run — servers, vCPUs and committed monthly spend.

    `blockers` lists what is missing in the order the customer can act on it and `may_order` is true
    exactly when it is empty. ⛔ The signals that raised an ID check are deliberately absent: telling an
    applicant which detector fired tells a fraudster which input to change. Reading this may record a
    newly fired signal. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeEligibility | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> ComputeEligibility | Error | None:
    """Whether this organisation may buy a machine on our own cloud.

     What stands between this organisation and a server on our own cloud (W43-50, owner ruling
    2026-09-11): a **verified email** on an owner and a **verified card** before the first server; an
    **ID check only when a fraud signal fires** (or staff ask for one); and **limits** on what a new
    account may run — servers, vCPUs and committed monthly spend.

    `blockers` lists what is missing in the order the customer can act on it and `may_order` is true
    exactly when it is empty. ⛔ The signals that raised an ID check are deliberately absent: telling an
    applicant which detector fired tells a fraudster which input to change. Reading this may record a
    newly fired signal. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeEligibility | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
