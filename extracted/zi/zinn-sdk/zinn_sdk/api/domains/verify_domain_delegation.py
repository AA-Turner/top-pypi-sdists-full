from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delegation_verdict import DelegationVerdict
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/{domain_id}/registrar-guide/verify".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DelegationVerdict | Error | None:
    if response.status_code == 200:
        response_200 = DelegationVerdict.from_dict(response.json())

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
) -> Response[DelegationVerdict | Error]:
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
) -> Response[DelegationVerdict | Error]:
    """Check now whether this domain's nameserver change has taken effect.

     The **verify button** on the instruction card. Reads the live public DNS and the domain's registry
    record and answers in four states, so the customer can tell whether the steps they just followed
    worked.

    ⛔ **Four outcomes, where `GET /v1/domains/{domainId}/delegation` has three, and the fourth is the
    point.** That endpoint is a drift watch and answers `delegated` / `not_delegated` / `unknown` —
    correct for what it does. It is not sufficient here: a customer who pressed Save at their registrar
    thirty seconds ago is genuinely `not_delegated` to any resolver, because the registry has the change
    and nothing else does yet. Telling them "not yet" is true, useless, and reads as failure.
    `propagating` is that state told honestly — **the registry has the pair we asked for and public DNS
    has not caught up** — and it is a success message, not a warning.

    ⛔ `unknown` is not `not_delegated`. They send a customer to opposite actions, and a lookup that
    failed must never be rendered as "you have not done it".

    `expected` is resolved **per domain** from the zone's own nameservers where the DNS provider assigns
    them, so a footprint-free domain is compared against its own pair rather than a platform constant.
    `observed` is what it points at right now — public DNS where that answered, the registry's record
    otherwise.

    **Writes nothing.** The recorded reading, the drift ladder and the "your domain has left us" alarm
    belong to `GET`/`POST /v1/domains/{domainId}/delegation`; a customer pressing a button on an
    instruction card is asking a question, not supplying evidence. `POST` rather than `GET` only because
    it makes two live outbound lookups and must never be cached or prefetched.

    Requires `sites.view`, RLS-scoped. It changes nothing about the domain, and gating it behind a
    management permission would leave a read-only user looking at instructions they can never confirm
    they have followed.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DelegationVerdict | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DelegationVerdict | Error | None:
    """Check now whether this domain's nameserver change has taken effect.

     The **verify button** on the instruction card. Reads the live public DNS and the domain's registry
    record and answers in four states, so the customer can tell whether the steps they just followed
    worked.

    ⛔ **Four outcomes, where `GET /v1/domains/{domainId}/delegation` has three, and the fourth is the
    point.** That endpoint is a drift watch and answers `delegated` / `not_delegated` / `unknown` —
    correct for what it does. It is not sufficient here: a customer who pressed Save at their registrar
    thirty seconds ago is genuinely `not_delegated` to any resolver, because the registry has the change
    and nothing else does yet. Telling them "not yet" is true, useless, and reads as failure.
    `propagating` is that state told honestly — **the registry has the pair we asked for and public DNS
    has not caught up** — and it is a success message, not a warning.

    ⛔ `unknown` is not `not_delegated`. They send a customer to opposite actions, and a lookup that
    failed must never be rendered as "you have not done it".

    `expected` is resolved **per domain** from the zone's own nameservers where the DNS provider assigns
    them, so a footprint-free domain is compared against its own pair rather than a platform constant.
    `observed` is what it points at right now — public DNS where that answered, the registry's record
    otherwise.

    **Writes nothing.** The recorded reading, the drift ladder and the "your domain has left us" alarm
    belong to `GET`/`POST /v1/domains/{domainId}/delegation`; a customer pressing a button on an
    instruction card is asking a question, not supplying evidence. `POST` rather than `GET` only because
    it makes two live outbound lookups and must never be cached or prefetched.

    Requires `sites.view`, RLS-scoped. It changes nothing about the domain, and gating it behind a
    management permission would leave a read-only user looking at instructions they can never confirm
    they have followed.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DelegationVerdict | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DelegationVerdict | Error]:
    """Check now whether this domain's nameserver change has taken effect.

     The **verify button** on the instruction card. Reads the live public DNS and the domain's registry
    record and answers in four states, so the customer can tell whether the steps they just followed
    worked.

    ⛔ **Four outcomes, where `GET /v1/domains/{domainId}/delegation` has three, and the fourth is the
    point.** That endpoint is a drift watch and answers `delegated` / `not_delegated` / `unknown` —
    correct for what it does. It is not sufficient here: a customer who pressed Save at their registrar
    thirty seconds ago is genuinely `not_delegated` to any resolver, because the registry has the change
    and nothing else does yet. Telling them "not yet" is true, useless, and reads as failure.
    `propagating` is that state told honestly — **the registry has the pair we asked for and public DNS
    has not caught up** — and it is a success message, not a warning.

    ⛔ `unknown` is not `not_delegated`. They send a customer to opposite actions, and a lookup that
    failed must never be rendered as "you have not done it".

    `expected` is resolved **per domain** from the zone's own nameservers where the DNS provider assigns
    them, so a footprint-free domain is compared against its own pair rather than a platform constant.
    `observed` is what it points at right now — public DNS where that answered, the registry's record
    otherwise.

    **Writes nothing.** The recorded reading, the drift ladder and the "your domain has left us" alarm
    belong to `GET`/`POST /v1/domains/{domainId}/delegation`; a customer pressing a button on an
    instruction card is asking a question, not supplying evidence. `POST` rather than `GET` only because
    it makes two live outbound lookups and must never be cached or prefetched.

    Requires `sites.view`, RLS-scoped. It changes nothing about the domain, and gating it behind a
    management permission would leave a read-only user looking at instructions they can never confirm
    they have followed.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DelegationVerdict | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DelegationVerdict | Error | None:
    """Check now whether this domain's nameserver change has taken effect.

     The **verify button** on the instruction card. Reads the live public DNS and the domain's registry
    record and answers in four states, so the customer can tell whether the steps they just followed
    worked.

    ⛔ **Four outcomes, where `GET /v1/domains/{domainId}/delegation` has three, and the fourth is the
    point.** That endpoint is a drift watch and answers `delegated` / `not_delegated` / `unknown` —
    correct for what it does. It is not sufficient here: a customer who pressed Save at their registrar
    thirty seconds ago is genuinely `not_delegated` to any resolver, because the registry has the change
    and nothing else does yet. Telling them "not yet" is true, useless, and reads as failure.
    `propagating` is that state told honestly — **the registry has the pair we asked for and public DNS
    has not caught up** — and it is a success message, not a warning.

    ⛔ `unknown` is not `not_delegated`. They send a customer to opposite actions, and a lookup that
    failed must never be rendered as "you have not done it".

    `expected` is resolved **per domain** from the zone's own nameservers where the DNS provider assigns
    them, so a footprint-free domain is compared against its own pair rather than a platform constant.
    `observed` is what it points at right now — public DNS where that answered, the registry's record
    otherwise.

    **Writes nothing.** The recorded reading, the drift ladder and the "your domain has left us" alarm
    belong to `GET`/`POST /v1/domains/{domainId}/delegation`; a customer pressing a button on an
    instruction card is asking a question, not supplying evidence. `POST` rather than `GET` only because
    it makes two live outbound lookups and must never be cached or prefetched.

    Requires `sites.view`, RLS-scoped. It changes nothing about the domain, and gating it behind a
    management permission would leave a read-only user looking at instructions they can never confirm
    they have followed.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DelegationVerdict | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
