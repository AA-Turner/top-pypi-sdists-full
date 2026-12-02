from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.own_dns_preflight import OwnDnsPreflight
from ...models.preflight_own_dns_body import PreflightOwnDnsBody
from ...types import Response


def _get_kwargs(
    *,
    body: PreflightOwnDnsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/own-dns-preflight",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OwnDnsPreflight | None:
    if response.status_code == 200:
        response_200 = OwnDnsPreflight.from_dict(response.json())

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
) -> Response[Error | OwnDnsPreflight]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PreflightOwnDnsBody,
) -> Response[Error | OwnDnsPreflight]:
    """Check, read-only, whether a domain's DNS can be published on your own DNS account.

     The create wizard's check for *publish DNS on my own Cloudflare/DNS account*, run before anything is
    provisioned. Three reads, nothing written to the account: the organization has an active DNS
    connection; its key lists the zone the domain lives in and its last permission report shows record
    edit passing; and the domain's public nameservers are the ones that account assigned. `ok` is the
    only passing verdict; every other `code` names the fix in `message`. The organization is the body
    `org_id` or the `X-Zinn-Org` header. Requires `sites.create`.

    Args:
        body (PreflightOwnDnsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OwnDnsPreflight]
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
    body: PreflightOwnDnsBody,
) -> Error | OwnDnsPreflight | None:
    """Check, read-only, whether a domain's DNS can be published on your own DNS account.

     The create wizard's check for *publish DNS on my own Cloudflare/DNS account*, run before anything is
    provisioned. Three reads, nothing written to the account: the organization has an active DNS
    connection; its key lists the zone the domain lives in and its last permission report shows record
    edit passing; and the domain's public nameservers are the ones that account assigned. `ok` is the
    only passing verdict; every other `code` names the fix in `message`. The organization is the body
    `org_id` or the `X-Zinn-Org` header. Requires `sites.create`.

    Args:
        body (PreflightOwnDnsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OwnDnsPreflight
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PreflightOwnDnsBody,
) -> Response[Error | OwnDnsPreflight]:
    """Check, read-only, whether a domain's DNS can be published on your own DNS account.

     The create wizard's check for *publish DNS on my own Cloudflare/DNS account*, run before anything is
    provisioned. Three reads, nothing written to the account: the organization has an active DNS
    connection; its key lists the zone the domain lives in and its last permission report shows record
    edit passing; and the domain's public nameservers are the ones that account assigned. `ok` is the
    only passing verdict; every other `code` names the fix in `message`. The organization is the body
    `org_id` or the `X-Zinn-Org` header. Requires `sites.create`.

    Args:
        body (PreflightOwnDnsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OwnDnsPreflight]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PreflightOwnDnsBody,
) -> Error | OwnDnsPreflight | None:
    """Check, read-only, whether a domain's DNS can be published on your own DNS account.

     The create wizard's check for *publish DNS on my own Cloudflare/DNS account*, run before anything is
    provisioned. Three reads, nothing written to the account: the organization has an active DNS
    connection; its key lists the zone the domain lives in and its last permission report shows record
    edit passing; and the domain's public nameservers are the ones that account assigned. `ok` is the
    only passing verdict; every other `code` names the fix in `message`. The organization is the body
    `org_id` or the `X-Zinn-Org` header. Requires `sites.create`.

    Args:
        body (PreflightOwnDnsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OwnDnsPreflight
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
