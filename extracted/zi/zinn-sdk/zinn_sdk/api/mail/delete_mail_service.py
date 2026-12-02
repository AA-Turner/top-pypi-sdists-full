from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    mail_service_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/mail/services/{mail_service_id}".format(
            mail_service_id=quote(str(mail_service_id), safe=""),
        ),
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
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Remove a domain's email service.

     Moves the service to `deleting`; teardown then runs asynchronously. Idempotent — a service already
    removed returns `204`. Requires `mail.manage`. When we published the domain's mail DNS records,
    removing the service also removes them in the background: every record we recorded publishing,
    including a DKIM key an earlier setup wrote, but only while it still holds the value we published,
    only in the zone the domain is delegated to, and each removal confirmed at the domain's own
    nameservers. A foreign MX and any record someone changed are left alone, and an SPF record another
    sender was added to keeps everything except our own include.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Remove a domain's email service.

     Moves the service to `deleting`; teardown then runs asynchronously. Idempotent — a service already
    removed returns `204`. Requires `mail.manage`. When we published the domain's mail DNS records,
    removing the service also removes them in the background: every record we recorded publishing,
    including a DKIM key an earlier setup wrote, but only while it still holds the value we published,
    only in the zone the domain is delegated to, and each removal confirmed at the domain's own
    nameservers. A foreign MX and any record someone changed are left alone, and an SPF record another
    sender was added to keeps everything except our own include.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        mail_service_id=mail_service_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Remove a domain's email service.

     Moves the service to `deleting`; teardown then runs asynchronously. Idempotent — a service already
    removed returns `204`. Requires `mail.manage`. When we published the domain's mail DNS records,
    removing the service also removes them in the background: every record we recorded publishing,
    including a DKIM key an earlier setup wrote, but only while it still holds the value we published,
    only in the zone the domain is delegated to, and each removal confirmed at the domain's own
    nameservers. A foreign MX and any record someone changed are left alone, and an SPF record another
    sender was added to keeps everything except our own include.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Remove a domain's email service.

     Moves the service to `deleting`; teardown then runs asynchronously. Idempotent — a service already
    removed returns `204`. Requires `mail.manage`. When we published the domain's mail DNS records,
    removing the service also removes them in the background: every record we recorded publishing,
    including a DKIM key an earlier setup wrote, but only while it still holds the value we published,
    only in the zone the domain is delegated to, and each removal confirmed at the domain's own
    nameservers. A foreign MX and any record someone changed are left alone, and an SPF record another
    sender was added to keeps everything except our own include.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            mail_service_id=mail_service_id,
            client=client,
        )
    ).parsed
