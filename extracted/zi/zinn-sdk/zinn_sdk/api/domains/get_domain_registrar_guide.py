from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.registrar_guide import RegistrarGuide
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/registrar-guide".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | RegistrarGuide | None:
    if response.status_code == 200:
        response_200 = RegistrarGuide.from_dict(response.json())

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
) -> Response[Error | RegistrarGuide]:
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
) -> Response[Error | RegistrarGuide]:
    """Where and how to change this domain's nameservers.

     *"Where do I actually go to change my nameservers?"* — the question a customer asks after being
    handed two hostnames. This answers it **without asking them which registrar they use**: the public
    registry already publishes the sponsoring registrar and its IANA id, so the answer is read from the
    same RDAP record the WHOIS card renders.

    `slug` is the instruction set to render — `godaddy`, `namecheap`, `porkbun`, `cloudflare`,
    `squarespace` or `generic`. ⛔ It is a **slug and never step text**: a client renders its own
    localized steps from it, because English instructions returned from an API cannot be translated for
    58 locales.

    ⭐ `generic` is a real answer, not a failure. There are roughly 2,500 accredited registrars and "set
    these two nameservers wherever you bought the domain" is correct at every one of them.

    `self_serve` says whether we can make the change **for** the customer with an API key they supply,
    and it is derived from which delegation adapters exist rather than stated per registrar. `locked`
    says the domain **cannot** be delegated elsewhere at all — true for Cloudflare Registrar, which
    requires its own nameservers. Those two are different states and need different copy: `self_serve:
    false` means "you will have to do this by hand", `locked: true` means "there is nothing to do and no
    setting to look for".

    `expected` is the pair to set, resolved from the **zone's own** nameservers first rather than a
    fleet-wide constant — a footprint-free domain gets a provider-assigned pair. `nameservers` is where
    the registry says the domain points right now, so a client can say "already done" instead of
    repeating an instruction.

    Requires `sites.view`, RLS-scoped. A registry that does not answer is a `503`, never a generic card:
    both mean "we do not know your registrar" and only one of them says so.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistrarGuide]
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
) -> Error | RegistrarGuide | None:
    """Where and how to change this domain's nameservers.

     *"Where do I actually go to change my nameservers?"* — the question a customer asks after being
    handed two hostnames. This answers it **without asking them which registrar they use**: the public
    registry already publishes the sponsoring registrar and its IANA id, so the answer is read from the
    same RDAP record the WHOIS card renders.

    `slug` is the instruction set to render — `godaddy`, `namecheap`, `porkbun`, `cloudflare`,
    `squarespace` or `generic`. ⛔ It is a **slug and never step text**: a client renders its own
    localized steps from it, because English instructions returned from an API cannot be translated for
    58 locales.

    ⭐ `generic` is a real answer, not a failure. There are roughly 2,500 accredited registrars and "set
    these two nameservers wherever you bought the domain" is correct at every one of them.

    `self_serve` says whether we can make the change **for** the customer with an API key they supply,
    and it is derived from which delegation adapters exist rather than stated per registrar. `locked`
    says the domain **cannot** be delegated elsewhere at all — true for Cloudflare Registrar, which
    requires its own nameservers. Those two are different states and need different copy: `self_serve:
    false` means "you will have to do this by hand", `locked: true` means "there is nothing to do and no
    setting to look for".

    `expected` is the pair to set, resolved from the **zone's own** nameservers first rather than a
    fleet-wide constant — a footprint-free domain gets a provider-assigned pair. `nameservers` is where
    the registry says the domain points right now, so a client can say "already done" instead of
    repeating an instruction.

    Requires `sites.view`, RLS-scoped. A registry that does not answer is a `503`, never a generic card:
    both mean "we do not know your registrar" and only one of them says so.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistrarGuide
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RegistrarGuide]:
    """Where and how to change this domain's nameservers.

     *"Where do I actually go to change my nameservers?"* — the question a customer asks after being
    handed two hostnames. This answers it **without asking them which registrar they use**: the public
    registry already publishes the sponsoring registrar and its IANA id, so the answer is read from the
    same RDAP record the WHOIS card renders.

    `slug` is the instruction set to render — `godaddy`, `namecheap`, `porkbun`, `cloudflare`,
    `squarespace` or `generic`. ⛔ It is a **slug and never step text**: a client renders its own
    localized steps from it, because English instructions returned from an API cannot be translated for
    58 locales.

    ⭐ `generic` is a real answer, not a failure. There are roughly 2,500 accredited registrars and "set
    these two nameservers wherever you bought the domain" is correct at every one of them.

    `self_serve` says whether we can make the change **for** the customer with an API key they supply,
    and it is derived from which delegation adapters exist rather than stated per registrar. `locked`
    says the domain **cannot** be delegated elsewhere at all — true for Cloudflare Registrar, which
    requires its own nameservers. Those two are different states and need different copy: `self_serve:
    false` means "you will have to do this by hand", `locked: true` means "there is nothing to do and no
    setting to look for".

    `expected` is the pair to set, resolved from the **zone's own** nameservers first rather than a
    fleet-wide constant — a footprint-free domain gets a provider-assigned pair. `nameservers` is where
    the registry says the domain points right now, so a client can say "already done" instead of
    repeating an instruction.

    Requires `sites.view`, RLS-scoped. A registry that does not answer is a `503`, never a generic card:
    both mean "we do not know your registrar" and only one of them says so.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistrarGuide]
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
) -> Error | RegistrarGuide | None:
    """Where and how to change this domain's nameservers.

     *"Where do I actually go to change my nameservers?"* — the question a customer asks after being
    handed two hostnames. This answers it **without asking them which registrar they use**: the public
    registry already publishes the sponsoring registrar and its IANA id, so the answer is read from the
    same RDAP record the WHOIS card renders.

    `slug` is the instruction set to render — `godaddy`, `namecheap`, `porkbun`, `cloudflare`,
    `squarespace` or `generic`. ⛔ It is a **slug and never step text**: a client renders its own
    localized steps from it, because English instructions returned from an API cannot be translated for
    58 locales.

    ⭐ `generic` is a real answer, not a failure. There are roughly 2,500 accredited registrars and "set
    these two nameservers wherever you bought the domain" is correct at every one of them.

    `self_serve` says whether we can make the change **for** the customer with an API key they supply,
    and it is derived from which delegation adapters exist rather than stated per registrar. `locked`
    says the domain **cannot** be delegated elsewhere at all — true for Cloudflare Registrar, which
    requires its own nameservers. Those two are different states and need different copy: `self_serve:
    false` means "you will have to do this by hand", `locked: true` means "there is nothing to do and no
    setting to look for".

    `expected` is the pair to set, resolved from the **zone's own** nameservers first rather than a
    fleet-wide constant — a footprint-free domain gets a provider-assigned pair. `nameservers` is where
    the registry says the domain points right now, so a client can say "already done" instead of
    repeating an instruction.

    Requires `sites.view`, RLS-scoped. A registry that does not answer is a `503`, never a generic card:
    both mean "we do not know your registrar" and only one of them says so.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistrarGuide
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
