from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.privacy_request import PrivacyRequest
from ...types import Response


def _get_kwargs(
    org_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orgs/{org_id}/privacy/exports".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PrivacyRequest | None:
    if response.status_code == 200:
        response_200 = PrivacyRequest.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = PrivacyRequest.from_dict(response.json())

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
) -> Response[Error | PrivacyRequest]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PrivacyRequest]:
    """Ask for a machine-readable copy of all of this organization's data.

     Starts a durable workflow that writes a zip of JSON Lines — one file per kind of record, every org-
    scoped table, plus the org's members — read under the org's own RLS scope. Credentials and key
    material are written as `[redacted]`. The archive can be downloaded for 7 days and is then deleted.
    Needs a sign-in from the last five minutes (`403 STEP_UP_REQUIRED` otherwise). An export already
    building or ready from the last 24 hours is returned with **200** instead of starting another; a new
    one answers **202**. If the workflow cannot be started the request is refused with **503**, never
    left pending.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrivacyRequest]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PrivacyRequest | None:
    """Ask for a machine-readable copy of all of this organization's data.

     Starts a durable workflow that writes a zip of JSON Lines — one file per kind of record, every org-
    scoped table, plus the org's members — read under the org's own RLS scope. Credentials and key
    material are written as `[redacted]`. The archive can be downloaded for 7 days and is then deleted.
    Needs a sign-in from the last five minutes (`403 STEP_UP_REQUIRED` otherwise). An export already
    building or ready from the last 24 hours is returned with **200** instead of starting another; a new
    one answers **202**. If the workflow cannot be started the request is refused with **503**, never
    left pending.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrivacyRequest
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PrivacyRequest]:
    """Ask for a machine-readable copy of all of this organization's data.

     Starts a durable workflow that writes a zip of JSON Lines — one file per kind of record, every org-
    scoped table, plus the org's members — read under the org's own RLS scope. Credentials and key
    material are written as `[redacted]`. The archive can be downloaded for 7 days and is then deleted.
    Needs a sign-in from the last five minutes (`403 STEP_UP_REQUIRED` otherwise). An export already
    building or ready from the last 24 hours is returned with **200** instead of starting another; a new
    one answers **202**. If the workflow cannot be started the request is refused with **503**, never
    left pending.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrivacyRequest]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PrivacyRequest | None:
    """Ask for a machine-readable copy of all of this organization's data.

     Starts a durable workflow that writes a zip of JSON Lines — one file per kind of record, every org-
    scoped table, plus the org's members — read under the org's own RLS scope. Credentials and key
    material are written as `[redacted]`. The archive can be downloaded for 7 days and is then deleted.
    Needs a sign-in from the last five minutes (`403 STEP_UP_REQUIRED` otherwise). An export already
    building or ready from the last 24 hours is returned with **200** instead of starting another; a new
    one answers **202**. If the workflow cannot be started the request is refused with **503**, never
    left pending.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrivacyRequest
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
        )
    ).parsed
