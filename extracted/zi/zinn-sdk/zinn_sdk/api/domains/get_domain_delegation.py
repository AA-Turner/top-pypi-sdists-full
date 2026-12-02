from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delegation import Delegation
from ...models.error import Error
from ...models.get_domain_delegation_not_hosted import GetDomainDelegationNotHosted
from ...types import UNSET, Response, Unset


def _get_kwargs(
    domain_id: UUID,
    *,
    not_hosted: GetDomainDelegationNotHosted | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_not_hosted: str | Unset = UNSET
    if not isinstance(not_hosted, Unset):
        json_not_hosted = not_hosted.value

    params["not_hosted"] = json_not_hosted

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/delegation".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Delegation | Error | None:
    if response.status_code == 200:
        response_200 = Delegation.from_dict(response.json())

        return response_200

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
) -> Response[Any | Delegation | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    not_hosted: GetDomainDelegationNotHosted | Unset = UNSET,
) -> Response[Any | Delegation | Error]:
    """Whether a domain's delegation actually points at us.

     The honest answer to "is my domain live yet?". `expected` is the delegation we ask the customer to
    set, `nameservers` is where the domain **actually** delegates right now, and `detected` says whether
    those agree.

    ⛔ `detected` is resolved from a **public recursive resolver**, not from the DNS vendor. Bunny's own
    `NameserversDetected` flag was measured returning `true` for a domain that is not registered at all,
    so a surface keyed off it tells a customer their domain is served before they have touched their
    registrar (docs/72 D243).

    A lookup that FAILED is a `503`, never `detected: false`: "not live yet" and "we could not check"
    lead a customer to opposite actions. A domain whose authoritative DNS we do not host is a `404`.
    Requires `sites.view`, RLS-scoped.

    The answer is **recorded**, not recomputed per request, so this read is cheap enough to poll — a
    background backoff poller keeps it fresh (see `POST`). A live lookup that fails on a domain last
    seen delegated leaves the recorded state alone, so the `503` now means *we have never established
    this domain's delegation* rather than *this one lookup failed*.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        not_hosted (GetDomainDelegationNotHosted | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Delegation | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        not_hosted=not_hosted,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    not_hosted: GetDomainDelegationNotHosted | Unset = UNSET,
) -> Any | Delegation | Error | None:
    """Whether a domain's delegation actually points at us.

     The honest answer to "is my domain live yet?". `expected` is the delegation we ask the customer to
    set, `nameservers` is where the domain **actually** delegates right now, and `detected` says whether
    those agree.

    ⛔ `detected` is resolved from a **public recursive resolver**, not from the DNS vendor. Bunny's own
    `NameserversDetected` flag was measured returning `true` for a domain that is not registered at all,
    so a surface keyed off it tells a customer their domain is served before they have touched their
    registrar (docs/72 D243).

    A lookup that FAILED is a `503`, never `detected: false`: "not live yet" and "we could not check"
    lead a customer to opposite actions. A domain whose authoritative DNS we do not host is a `404`.
    Requires `sites.view`, RLS-scoped.

    The answer is **recorded**, not recomputed per request, so this read is cheap enough to poll — a
    background backoff poller keeps it fresh (see `POST`). A live lookup that fails on a domain last
    seen delegated leaves the recorded state alone, so the `503` now means *we have never established
    this domain's delegation* rather than *this one lookup failed*.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        not_hosted (GetDomainDelegationNotHosted | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Delegation | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        not_hosted=not_hosted,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    not_hosted: GetDomainDelegationNotHosted | Unset = UNSET,
) -> Response[Any | Delegation | Error]:
    """Whether a domain's delegation actually points at us.

     The honest answer to "is my domain live yet?". `expected` is the delegation we ask the customer to
    set, `nameservers` is where the domain **actually** delegates right now, and `detected` says whether
    those agree.

    ⛔ `detected` is resolved from a **public recursive resolver**, not from the DNS vendor. Bunny's own
    `NameserversDetected` flag was measured returning `true` for a domain that is not registered at all,
    so a surface keyed off it tells a customer their domain is served before they have touched their
    registrar (docs/72 D243).

    A lookup that FAILED is a `503`, never `detected: false`: "not live yet" and "we could not check"
    lead a customer to opposite actions. A domain whose authoritative DNS we do not host is a `404`.
    Requires `sites.view`, RLS-scoped.

    The answer is **recorded**, not recomputed per request, so this read is cheap enough to poll — a
    background backoff poller keeps it fresh (see `POST`). A live lookup that fails on a domain last
    seen delegated leaves the recorded state alone, so the `503` now means *we have never established
    this domain's delegation* rather than *this one lookup failed*.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        not_hosted (GetDomainDelegationNotHosted | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Delegation | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        not_hosted=not_hosted,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    not_hosted: GetDomainDelegationNotHosted | Unset = UNSET,
) -> Any | Delegation | Error | None:
    """Whether a domain's delegation actually points at us.

     The honest answer to "is my domain live yet?". `expected` is the delegation we ask the customer to
    set, `nameservers` is where the domain **actually** delegates right now, and `detected` says whether
    those agree.

    ⛔ `detected` is resolved from a **public recursive resolver**, not from the DNS vendor. Bunny's own
    `NameserversDetected` flag was measured returning `true` for a domain that is not registered at all,
    so a surface keyed off it tells a customer their domain is served before they have touched their
    registrar (docs/72 D243).

    A lookup that FAILED is a `503`, never `detected: false`: "not live yet" and "we could not check"
    lead a customer to opposite actions. A domain whose authoritative DNS we do not host is a `404`.
    Requires `sites.view`, RLS-scoped.

    The answer is **recorded**, not recomputed per request, so this read is cheap enough to poll — a
    background backoff poller keeps it fresh (see `POST`). A live lookup that fails on a domain last
    seen delegated leaves the recorded state alone, so the `503` now means *we have never established
    this domain's delegation* rather than *this one lookup failed*.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        not_hosted (GetDomainDelegationNotHosted | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Delegation | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            not_hosted=not_hosted,
        )
    ).parsed
