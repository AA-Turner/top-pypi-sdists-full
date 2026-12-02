from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_cdn_suspension import AdminCdnSuspension
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    suspension_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/cdn/suspensions/{suspension_id}/retry".format(
            suspension_id=quote(str(suspension_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminCdnSuspension | Error | None:
    if response.status_code == 200:
        response_200 = AdminCdnSuspension.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminCdnSuspension | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    suspension_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminCdnSuspension | Error]:
    """Put a failed or not-eligible episode back in the automatic-move queue (staff, audited).

     The next `zinn-cdn-zone-health` pass decides again (eligibility, grace, target). Only an OPEN
    episode whose move `failed` or was `not_eligible`; anything else is `409`
    (`refusal.edge.cdnSuspensionNotRetryable`). Audited as `site.cdn.suspension_retry` on the customer's
    org. Requires staff + `hosting.cdn.manage`.

    Args:
        suspension_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCdnSuspension | Error]
    """

    kwargs = _get_kwargs(
        suspension_id=suspension_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    suspension_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminCdnSuspension | Error | None:
    """Put a failed or not-eligible episode back in the automatic-move queue (staff, audited).

     The next `zinn-cdn-zone-health` pass decides again (eligibility, grace, target). Only an OPEN
    episode whose move `failed` or was `not_eligible`; anything else is `409`
    (`refusal.edge.cdnSuspensionNotRetryable`). Audited as `site.cdn.suspension_retry` on the customer's
    org. Requires staff + `hosting.cdn.manage`.

    Args:
        suspension_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCdnSuspension | Error
    """

    return sync_detailed(
        suspension_id=suspension_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    suspension_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminCdnSuspension | Error]:
    """Put a failed or not-eligible episode back in the automatic-move queue (staff, audited).

     The next `zinn-cdn-zone-health` pass decides again (eligibility, grace, target). Only an OPEN
    episode whose move `failed` or was `not_eligible`; anything else is `409`
    (`refusal.edge.cdnSuspensionNotRetryable`). Audited as `site.cdn.suspension_retry` on the customer's
    org. Requires staff + `hosting.cdn.manage`.

    Args:
        suspension_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCdnSuspension | Error]
    """

    kwargs = _get_kwargs(
        suspension_id=suspension_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    suspension_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminCdnSuspension | Error | None:
    """Put a failed or not-eligible episode back in the automatic-move queue (staff, audited).

     The next `zinn-cdn-zone-health` pass decides again (eligibility, grace, target). Only an OPEN
    episode whose move `failed` or was `not_eligible`; anything else is `409`
    (`refusal.edge.cdnSuspensionNotRetryable`). Audited as `site.cdn.suspension_retry` on the customer's
    org. Requires staff + `hosting.cdn.manage`.

    Args:
        suspension_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCdnSuspension | Error
    """

    return (
        await asyncio_detailed(
            suspension_id=suspension_id,
            client=client,
        )
    ).parsed
