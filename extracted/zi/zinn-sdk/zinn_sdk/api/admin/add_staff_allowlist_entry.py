from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.staff_allowlist_add import StaffAllowlistAdd
from ...models.staff_allowlist_entry import StaffAllowlistEntry
from ...types import Response


def _get_kwargs(
    *,
    body: StaffAllowlistAdd,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/access/allowlist",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StaffAllowlistEntry | None:
    if response.status_code == 201:
        response_201 = StaffAllowlistEntry.from_dict(response.json())

        return response_201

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StaffAllowlistEntry]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StaffAllowlistAdd,
) -> Response[Error | StaffAllowlistEntry]:
    """Admit an e-mail address to the staff estate (staff).

     Adds one address to the `Zinn® Staff` Access group. **Any domain** — the point of this endpoint is
    admitting people who do not have a `@zinndigital.com` mailbox, such as a contractor or an auditor.
    They may then sign in with either identity provider: the Cloudflare login or the one-time PIN.

    Idempotent: adding an address already present returns it and changes nothing. The address is lower-
    cased on write, so one mailbox is one entry however it was typed.

    Args:
        body (StaffAllowlistAdd):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffAllowlistEntry]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: StaffAllowlistAdd,
) -> Error | StaffAllowlistEntry | None:
    """Admit an e-mail address to the staff estate (staff).

     Adds one address to the `Zinn® Staff` Access group. **Any domain** — the point of this endpoint is
    admitting people who do not have a `@zinndigital.com` mailbox, such as a contractor or an auditor.
    They may then sign in with either identity provider: the Cloudflare login or the one-time PIN.

    Idempotent: adding an address already present returns it and changes nothing. The address is lower-
    cased on write, so one mailbox is one entry however it was typed.

    Args:
        body (StaffAllowlistAdd):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffAllowlistEntry
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StaffAllowlistAdd,
) -> Response[Error | StaffAllowlistEntry]:
    """Admit an e-mail address to the staff estate (staff).

     Adds one address to the `Zinn® Staff` Access group. **Any domain** — the point of this endpoint is
    admitting people who do not have a `@zinndigital.com` mailbox, such as a contractor or an auditor.
    They may then sign in with either identity provider: the Cloudflare login or the one-time PIN.

    Idempotent: adding an address already present returns it and changes nothing. The address is lower-
    cased on write, so one mailbox is one entry however it was typed.

    Args:
        body (StaffAllowlistAdd):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffAllowlistEntry]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StaffAllowlistAdd,
) -> Error | StaffAllowlistEntry | None:
    """Admit an e-mail address to the staff estate (staff).

     Adds one address to the `Zinn® Staff` Access group. **Any domain** — the point of this endpoint is
    admitting people who do not have a `@zinndigital.com` mailbox, such as a contractor or an auditor.
    They may then sign in with either identity provider: the Cloudflare login or the one-time PIN.

    Idempotent: adding an address already present returns it and changes nothing. The address is lower-
    cased on write, so one mailbox is one entry however it was typed.

    Args:
        body (StaffAllowlistAdd):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffAllowlistEntry
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
