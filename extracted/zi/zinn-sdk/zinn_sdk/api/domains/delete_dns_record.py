from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    domain_id: UUID,
    record_id: str,
    *,
    confirm_mail_change: bool | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["confirm_mail_change"] = confirm_mail_change

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/domains/{domain_id}/dns/records/{record_id}".format(
            domain_id=quote(str(domain_id), safe=""),
            record_id=quote(str(record_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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

    if response.status_code == 502:
        response_502 = cast(Any, None)
        return response_502

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    record_id: str,
    *,
    client: AuthenticatedClient | Client,
    confirm_mail_change: bool | Unset = UNSET,
) -> Response[Any | Error]:
    """Delete a DNS record.

     Removes the record `recordId` from the domain's hosted zone. Requires `domains.dns.manage`. As for
    update, a record hidden from the caller's line 404s rather than confirming it exists.

    **Deleting an apex `MX` is refused** `409 MAIL_CHANGE_REFUSED` unless `confirm_mail_change=true`
    (issue #622). It fires on *any* apex MX deletion, not only the last one — "delete every MX one at a
    time" is the failure mode, and by the time the last one goes three deletions have already happened.
    The message says whether the domain would stop receiving mail entirely or merely fall back to a
    remaining host.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        record_id (str):
        confirm_mail_change (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        record_id=record_id,
        confirm_mail_change=confirm_mail_change,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    record_id: str,
    *,
    client: AuthenticatedClient | Client,
    confirm_mail_change: bool | Unset = UNSET,
) -> Any | Error | None:
    """Delete a DNS record.

     Removes the record `recordId` from the domain's hosted zone. Requires `domains.dns.manage`. As for
    update, a record hidden from the caller's line 404s rather than confirming it exists.

    **Deleting an apex `MX` is refused** `409 MAIL_CHANGE_REFUSED` unless `confirm_mail_change=true`
    (issue #622). It fires on *any* apex MX deletion, not only the last one — "delete every MX one at a
    time" is the failure mode, and by the time the last one goes three deletions have already happened.
    The message says whether the domain would stop receiving mail entirely or merely fall back to a
    remaining host.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        record_id (str):
        confirm_mail_change (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        record_id=record_id,
        client=client,
        confirm_mail_change=confirm_mail_change,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    record_id: str,
    *,
    client: AuthenticatedClient | Client,
    confirm_mail_change: bool | Unset = UNSET,
) -> Response[Any | Error]:
    """Delete a DNS record.

     Removes the record `recordId` from the domain's hosted zone. Requires `domains.dns.manage`. As for
    update, a record hidden from the caller's line 404s rather than confirming it exists.

    **Deleting an apex `MX` is refused** `409 MAIL_CHANGE_REFUSED` unless `confirm_mail_change=true`
    (issue #622). It fires on *any* apex MX deletion, not only the last one — "delete every MX one at a
    time" is the failure mode, and by the time the last one goes three deletions have already happened.
    The message says whether the domain would stop receiving mail entirely or merely fall back to a
    remaining host.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        record_id (str):
        confirm_mail_change (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        record_id=record_id,
        confirm_mail_change=confirm_mail_change,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    record_id: str,
    *,
    client: AuthenticatedClient | Client,
    confirm_mail_change: bool | Unset = UNSET,
) -> Any | Error | None:
    """Delete a DNS record.

     Removes the record `recordId` from the domain's hosted zone. Requires `domains.dns.manage`. As for
    update, a record hidden from the caller's line 404s rather than confirming it exists.

    **Deleting an apex `MX` is refused** `409 MAIL_CHANGE_REFUSED` unless `confirm_mail_change=true`
    (issue #622). It fires on *any* apex MX deletion, not only the last one — "delete every MX one at a
    time" is the failure mode, and by the time the last one goes three deletions have already happened.
    The message says whether the domain would stop receiving mail entirely or merely fall back to a
    remaining host.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        record_id (str):
        confirm_mail_change (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            record_id=record_id,
            client=client,
            confirm_mail_change=confirm_mail_change,
        )
    ).parsed
