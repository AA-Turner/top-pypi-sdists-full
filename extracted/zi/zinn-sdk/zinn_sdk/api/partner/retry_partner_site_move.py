from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_site_move import PartnerSiteMove
from ...models.partner_site_move_retry import PartnerSiteMoveRetry
from ...types import UNSET, Response, Unset


def _get_kwargs(
    external_id: str,
    move_id: UUID,
    *,
    body: PartnerSiteMoveRetry | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/site-moves/{move_id}/retry".format(
            external_id=quote(str(external_id), safe=""),
            move_id=quote(str(move_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerSiteMove | None:
    if response.status_code == 202:
        response_202 = PartnerSiteMove.from_dict(response.json())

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
) -> Response[Error | PartnerSiteMove]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteMoveRetry | Unset = UNSET,
) -> Response[Error | PartnerSiteMove]:
    """Re-run a failed move from where it failed.

     Accepted only when the move says `retryable: true` — it failed after its site was built
    (`archive_unreachable`, `archive_checksum_mismatch`, `import_failed`, `preview_not_serving`,
    `health_check_failed`, and `replace_site_not_empty` on a retry whose earlier attempt already issued
    the preview), so the slot is already spent. Send a new `archive_url` + `archive_sha256` when the old
    link may have expired. Anything else is `422 move_not_retryable`: start a new move. Same move id, a
    new attempt. Requires `partner.domains`.

    Args:
        external_id (str):
        move_id (UUID):
        body (PartnerSiteMoveRetry | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSiteMove]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        move_id=move_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteMoveRetry | Unset = UNSET,
) -> Error | PartnerSiteMove | None:
    """Re-run a failed move from where it failed.

     Accepted only when the move says `retryable: true` — it failed after its site was built
    (`archive_unreachable`, `archive_checksum_mismatch`, `import_failed`, `preview_not_serving`,
    `health_check_failed`, and `replace_site_not_empty` on a retry whose earlier attempt already issued
    the preview), so the slot is already spent. Send a new `archive_url` + `archive_sha256` when the old
    link may have expired. Anything else is `422 move_not_retryable`: start a new move. Same move id, a
    new attempt. Requires `partner.domains`.

    Args:
        external_id (str):
        move_id (UUID):
        body (PartnerSiteMoveRetry | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSiteMove
    """

    return sync_detailed(
        external_id=external_id,
        move_id=move_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteMoveRetry | Unset = UNSET,
) -> Response[Error | PartnerSiteMove]:
    """Re-run a failed move from where it failed.

     Accepted only when the move says `retryable: true` — it failed after its site was built
    (`archive_unreachable`, `archive_checksum_mismatch`, `import_failed`, `preview_not_serving`,
    `health_check_failed`, and `replace_site_not_empty` on a retry whose earlier attempt already issued
    the preview), so the slot is already spent. Send a new `archive_url` + `archive_sha256` when the old
    link may have expired. Anything else is `422 move_not_retryable`: start a new move. Same move id, a
    new attempt. Requires `partner.domains`.

    Args:
        external_id (str):
        move_id (UUID):
        body (PartnerSiteMoveRetry | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSiteMove]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        move_id=move_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteMoveRetry | Unset = UNSET,
) -> Error | PartnerSiteMove | None:
    """Re-run a failed move from where it failed.

     Accepted only when the move says `retryable: true` — it failed after its site was built
    (`archive_unreachable`, `archive_checksum_mismatch`, `import_failed`, `preview_not_serving`,
    `health_check_failed`, and `replace_site_not_empty` on a retry whose earlier attempt already issued
    the preview), so the slot is already spent. Send a new `archive_url` + `archive_sha256` when the old
    link may have expired. Anything else is `422 move_not_retryable`: start a new move. Same move id, a
    new attempt. Requires `partner.domains`.

    Args:
        external_id (str):
        move_id (UUID):
        body (PartnerSiteMoveRetry | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSiteMove
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            move_id=move_id,
            client=client,
            body=body,
        )
    ).parsed
