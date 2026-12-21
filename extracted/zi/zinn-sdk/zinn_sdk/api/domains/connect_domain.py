from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connected_domain import ConnectedDomain
from ...models.domain_connect_request import DomainConnectRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: DomainConnectRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/connect",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectedDomain | Error | None:
    if response.status_code == 200:
        response_200 = ConnectedDomain.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = ConnectedDomain.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[ConnectedDomain | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DomainConnectRequest,
) -> Response[ConnectedDomain | Error]:
    """Host DNS for a domain the customer already owns.

     Creates the domain's zone at our DNS provider, branded with our vanity nameservers in the same
    operation, and returns the delegation to set at the customer's **own** registrar. This is the BYO
    path — we become the authoritative DNS, **not** the registrar — so it needs no registrar credential
    and is how "premium DNS included on every plan" is delivered.

    The domain must be a zone apex (a subdomain is a `422`) and must not already exist on another
    account (a `409` — worded so it never confirms another tenant holds it). A name already in the
    caller's own account answers `200` with the same body (idempotent). Requires `domains.dns.manage`,
    the same authority that governs the records this makes editable.

    DOMAINCLAIM: when another account holds the name with an **unproven** claim (never delegated, never
    served, no recorded proof) and the caller publishes its own TXT record `_zinn-verify.<fqdn>` (the
    value the `409` message gives), that claim yields and this connect proceeds; the other account is
    told with its own TXT record and is never named. A proven or registered holder never yields, and the
    `409` stands. `POST /v1/sites` applies the same rule.

    ⛔ There is deliberately **no `product_line` field**: it is derived server-side from the org's
    subscriptions, because it decides whether shared fleet A/AAAA records are hidden from this customer.
    Accepting it would let a Footprint-Free customer connect a domain as `mainstream` and read the fleet
    IPs.

    Args:
        body (DomainConnectRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectedDomain | Error]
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
    body: DomainConnectRequest,
) -> ConnectedDomain | Error | None:
    """Host DNS for a domain the customer already owns.

     Creates the domain's zone at our DNS provider, branded with our vanity nameservers in the same
    operation, and returns the delegation to set at the customer's **own** registrar. This is the BYO
    path — we become the authoritative DNS, **not** the registrar — so it needs no registrar credential
    and is how "premium DNS included on every plan" is delivered.

    The domain must be a zone apex (a subdomain is a `422`) and must not already exist on another
    account (a `409` — worded so it never confirms another tenant holds it). A name already in the
    caller's own account answers `200` with the same body (idempotent). Requires `domains.dns.manage`,
    the same authority that governs the records this makes editable.

    DOMAINCLAIM: when another account holds the name with an **unproven** claim (never delegated, never
    served, no recorded proof) and the caller publishes its own TXT record `_zinn-verify.<fqdn>` (the
    value the `409` message gives), that claim yields and this connect proceeds; the other account is
    told with its own TXT record and is never named. A proven or registered holder never yields, and the
    `409` stands. `POST /v1/sites` applies the same rule.

    ⛔ There is deliberately **no `product_line` field**: it is derived server-side from the org's
    subscriptions, because it decides whether shared fleet A/AAAA records are hidden from this customer.
    Accepting it would let a Footprint-Free customer connect a domain as `mainstream` and read the fleet
    IPs.

    Args:
        body (DomainConnectRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectedDomain | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DomainConnectRequest,
) -> Response[ConnectedDomain | Error]:
    """Host DNS for a domain the customer already owns.

     Creates the domain's zone at our DNS provider, branded with our vanity nameservers in the same
    operation, and returns the delegation to set at the customer's **own** registrar. This is the BYO
    path — we become the authoritative DNS, **not** the registrar — so it needs no registrar credential
    and is how "premium DNS included on every plan" is delivered.

    The domain must be a zone apex (a subdomain is a `422`) and must not already exist on another
    account (a `409` — worded so it never confirms another tenant holds it). A name already in the
    caller's own account answers `200` with the same body (idempotent). Requires `domains.dns.manage`,
    the same authority that governs the records this makes editable.

    DOMAINCLAIM: when another account holds the name with an **unproven** claim (never delegated, never
    served, no recorded proof) and the caller publishes its own TXT record `_zinn-verify.<fqdn>` (the
    value the `409` message gives), that claim yields and this connect proceeds; the other account is
    told with its own TXT record and is never named. A proven or registered holder never yields, and the
    `409` stands. `POST /v1/sites` applies the same rule.

    ⛔ There is deliberately **no `product_line` field**: it is derived server-side from the org's
    subscriptions, because it decides whether shared fleet A/AAAA records are hidden from this customer.
    Accepting it would let a Footprint-Free customer connect a domain as `mainstream` and read the fleet
    IPs.

    Args:
        body (DomainConnectRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectedDomain | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DomainConnectRequest,
) -> ConnectedDomain | Error | None:
    """Host DNS for a domain the customer already owns.

     Creates the domain's zone at our DNS provider, branded with our vanity nameservers in the same
    operation, and returns the delegation to set at the customer's **own** registrar. This is the BYO
    path — we become the authoritative DNS, **not** the registrar — so it needs no registrar credential
    and is how "premium DNS included on every plan" is delivered.

    The domain must be a zone apex (a subdomain is a `422`) and must not already exist on another
    account (a `409` — worded so it never confirms another tenant holds it). A name already in the
    caller's own account answers `200` with the same body (idempotent). Requires `domains.dns.manage`,
    the same authority that governs the records this makes editable.

    DOMAINCLAIM: when another account holds the name with an **unproven** claim (never delegated, never
    served, no recorded proof) and the caller publishes its own TXT record `_zinn-verify.<fqdn>` (the
    value the `409` message gives), that claim yields and this connect proceeds; the other account is
    told with its own TXT record and is never named. A proven or registered holder never yields, and the
    `409` stands. `POST /v1/sites` applies the same rule.

    ⛔ There is deliberately **no `product_line` field**: it is derived server-side from the org's
    subscriptions, because it decides whether shared fleet A/AAAA records are hidden from this customer.
    Accepting it would let a Footprint-Free customer connect a domain as `mainstream` and read the fleet
    IPs.

    Args:
        body (DomainConnectRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectedDomain | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
