from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.visibility_audit import VisibilityAudit
from ...types import Response


def _get_kwargs(
    audit_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/audits/{audit_id}".format(
            audit_id=quote(str(audit_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VisibilityAudit | None:
    if response.status_code == 200:
        response_200 = VisibilityAudit.from_dict(response.json())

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
) -> Response[Error | VisibilityAudit]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    audit_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[Error | VisibilityAudit]:
    """One audit, with every finding.

     The full result of one audit: its score, its product-specific summary and every individual check
    that was made — including the ones that **passed**, which are half the product. An audit that listed
    only faults would show a healthy site an empty screen, which reads as "the audit did not run".

    `score` is `null` when nothing could be measured. It is **not** zero. Zero means we asked and the
    answer engines do not mention this site; `null` means we could not ask.

    Args:
        audit_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityAudit]
    """

    kwargs = _get_kwargs(
        audit_id=audit_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    audit_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Error | VisibilityAudit | None:
    """One audit, with every finding.

     The full result of one audit: its score, its product-specific summary and every individual check
    that was made — including the ones that **passed**, which are half the product. An audit that listed
    only faults would show a healthy site an empty screen, which reads as "the audit did not run".

    `score` is `null` when nothing could be measured. It is **not** zero. Zero means we asked and the
    answer engines do not mention this site; `null` means we could not ask.

    Args:
        audit_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityAudit
    """

    return sync_detailed(
        audit_id=audit_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    audit_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[Error | VisibilityAudit]:
    """One audit, with every finding.

     The full result of one audit: its score, its product-specific summary and every individual check
    that was made — including the ones that **passed**, which are half the product. An audit that listed
    only faults would show a healthy site an empty screen, which reads as "the audit did not run".

    `score` is `null` when nothing could be measured. It is **not** zero. Zero means we asked and the
    answer engines do not mention this site; `null` means we could not ask.

    Args:
        audit_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityAudit]
    """

    kwargs = _get_kwargs(
        audit_id=audit_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    audit_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Error | VisibilityAudit | None:
    """One audit, with every finding.

     The full result of one audit: its score, its product-specific summary and every individual check
    that was made — including the ones that **passed**, which are half the product. An audit that listed
    only faults would show a healthy site an empty screen, which reads as "the audit did not run".

    `score` is `null` when nothing could be measured. It is **not** zero. Zero means we asked and the
    answer engines do not mention this site; `null` means we could not ask.

    Args:
        audit_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityAudit
    """

    return (
        await asyncio_detailed(
            audit_id=audit_id,
            client=client,
        )
    ).parsed
