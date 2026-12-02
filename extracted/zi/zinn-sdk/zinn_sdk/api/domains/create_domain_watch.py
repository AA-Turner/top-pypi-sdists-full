from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_watch import DomainWatch
from ...models.domain_watch_create import DomainWatchCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: DomainWatchCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domain-watches",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DomainWatch | Error | None:
    if response.status_code == 201:
        response_201 = DomainWatch.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[DomainWatch | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DomainWatchCreate,
) -> Response[DomainWatch | Error]:
    """Watch a domain — any domain, including one registered elsewhere.

     Adds `fqdn` to the caller's watchlist with `source: manual`.

    ⭐ Idempotent by `(org, fqdn)`: watching a domain that is already watched returns the existing row
    rather than erroring, because the customer's intent — *"I want this watched"* — is already satisfied
    and a 409 would be a worse answer to it.

    ⭐ Re-adding a domain the customer previously **removed** un-removes it. That is the one thing that
    clears `removed_at`, and it must be a deliberate act by the customer rather than a side effect of a
    provision.

    ⛔ **Which org (D51530).** The org named by body `org_id`, else by the `X-Zinn-Org` header, else the
    caller's one org. A named org outside the caller's scope is refused (`404` for body `org_id`, `403`
    for the header); a caller in several orgs who names none gets `422` rather than a guess.

    Args:
        body (DomainWatchCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainWatch | Error]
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
    body: DomainWatchCreate,
) -> DomainWatch | Error | None:
    """Watch a domain — any domain, including one registered elsewhere.

     Adds `fqdn` to the caller's watchlist with `source: manual`.

    ⭐ Idempotent by `(org, fqdn)`: watching a domain that is already watched returns the existing row
    rather than erroring, because the customer's intent — *"I want this watched"* — is already satisfied
    and a 409 would be a worse answer to it.

    ⭐ Re-adding a domain the customer previously **removed** un-removes it. That is the one thing that
    clears `removed_at`, and it must be a deliberate act by the customer rather than a side effect of a
    provision.

    ⛔ **Which org (D51530).** The org named by body `org_id`, else by the `X-Zinn-Org` header, else the
    caller's one org. A named org outside the caller's scope is refused (`404` for body `org_id`, `403`
    for the header); a caller in several orgs who names none gets `422` rather than a guess.

    Args:
        body (DomainWatchCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainWatch | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DomainWatchCreate,
) -> Response[DomainWatch | Error]:
    """Watch a domain — any domain, including one registered elsewhere.

     Adds `fqdn` to the caller's watchlist with `source: manual`.

    ⭐ Idempotent by `(org, fqdn)`: watching a domain that is already watched returns the existing row
    rather than erroring, because the customer's intent — *"I want this watched"* — is already satisfied
    and a 409 would be a worse answer to it.

    ⭐ Re-adding a domain the customer previously **removed** un-removes it. That is the one thing that
    clears `removed_at`, and it must be a deliberate act by the customer rather than a side effect of a
    provision.

    ⛔ **Which org (D51530).** The org named by body `org_id`, else by the `X-Zinn-Org` header, else the
    caller's one org. A named org outside the caller's scope is refused (`404` for body `org_id`, `403`
    for the header); a caller in several orgs who names none gets `422` rather than a guess.

    Args:
        body (DomainWatchCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainWatch | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DomainWatchCreate,
) -> DomainWatch | Error | None:
    """Watch a domain — any domain, including one registered elsewhere.

     Adds `fqdn` to the caller's watchlist with `source: manual`.

    ⭐ Idempotent by `(org, fqdn)`: watching a domain that is already watched returns the existing row
    rather than erroring, because the customer's intent — *"I want this watched"* — is already satisfied
    and a 409 would be a worse answer to it.

    ⭐ Re-adding a domain the customer previously **removed** un-removes it. That is the one thing that
    clears `removed_at`, and it must be a deliberate act by the customer rather than a side effect of a
    provision.

    ⛔ **Which org (D51530).** The org named by body `org_id`, else by the `X-Zinn-Org` header, else the
    caller's one org. A named org outside the caller's scope is refused (`404` for body `org_id`, `403`
    for the header); a caller in several orgs who names none gets `422` rather than a guess.

    Args:
        body (DomainWatchCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainWatch | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
