from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_nameserver_check import PublicNameserverCheck
from ...types import UNSET, Response


def _get_kwargs(
    *,
    domain: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["domain"] = domain

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/domains/nameserver-check",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublicNameserverCheck | None:
    if response.status_code == 200:
        response_200 = PublicNameserverCheck.from_dict(response.json())

        return response_200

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
) -> Response[Error | PublicNameserverCheck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
) -> Response[Error | PublicNameserverCheck]:
    """Which registrar holds a domain, what to enter, and whether it has taken effect.

     Everything a per-registrar instruction card needs, for **any** domain, with no account. It answers
    three questions in one request: who the registry says holds the name (so the right instruction card
    is shown), which nameservers to enter, and whether the change has landed yet.

    **`outcome` is four-valued and none of the four may be collapsed.** `delegated` — public DNS
    resolves the domain to our pair, the job is done. `propagating` — the registry has our pair on
    record and public DNS does not show it yet; the customer did everything right and there is nothing
    to do but wait. `not_delegated` — a real, positive reading that it points somewhere else, or
    nowhere. `unknown` — we could not find out.

    ⛔ A client must never render `unknown` as `not_delegated`, and must never render `propagating` as a
    failure. Both mistakes send somebody who succeeded back to redo work that was correct, which is the
    single most likely way to make this feature feel broken while it is working perfectly.

    `expected` is **derived per request** from the platform's own nameserver assignment, never written
    into card content. `observed` is what the domain points at right now — public DNS where it answered,
    the registry's record otherwise — and is empty when the reading was positive and there was nothing
    there.

    **Rate limited per caller and globally.** Answers are cached for sixty seconds only: this endpoint's
    whole population is somebody who has just changed their nameservers and is reloading to check, so a
    long cache would hide the very change it is asked about. There is deliberately no bulk input.

    Args:
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicNameserverCheck]
    """

    kwargs = _get_kwargs(
        domain=domain,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
) -> Error | PublicNameserverCheck | None:
    """Which registrar holds a domain, what to enter, and whether it has taken effect.

     Everything a per-registrar instruction card needs, for **any** domain, with no account. It answers
    three questions in one request: who the registry says holds the name (so the right instruction card
    is shown), which nameservers to enter, and whether the change has landed yet.

    **`outcome` is four-valued and none of the four may be collapsed.** `delegated` — public DNS
    resolves the domain to our pair, the job is done. `propagating` — the registry has our pair on
    record and public DNS does not show it yet; the customer did everything right and there is nothing
    to do but wait. `not_delegated` — a real, positive reading that it points somewhere else, or
    nowhere. `unknown` — we could not find out.

    ⛔ A client must never render `unknown` as `not_delegated`, and must never render `propagating` as a
    failure. Both mistakes send somebody who succeeded back to redo work that was correct, which is the
    single most likely way to make this feature feel broken while it is working perfectly.

    `expected` is **derived per request** from the platform's own nameserver assignment, never written
    into card content. `observed` is what the domain points at right now — public DNS where it answered,
    the registry's record otherwise — and is empty when the reading was positive and there was nothing
    there.

    **Rate limited per caller and globally.** Answers are cached for sixty seconds only: this endpoint's
    whole population is somebody who has just changed their nameservers and is reloading to check, so a
    long cache would hide the very change it is asked about. There is deliberately no bulk input.

    Args:
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicNameserverCheck
    """

    return sync_detailed(
        client=client,
        domain=domain,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
) -> Response[Error | PublicNameserverCheck]:
    """Which registrar holds a domain, what to enter, and whether it has taken effect.

     Everything a per-registrar instruction card needs, for **any** domain, with no account. It answers
    three questions in one request: who the registry says holds the name (so the right instruction card
    is shown), which nameservers to enter, and whether the change has landed yet.

    **`outcome` is four-valued and none of the four may be collapsed.** `delegated` — public DNS
    resolves the domain to our pair, the job is done. `propagating` — the registry has our pair on
    record and public DNS does not show it yet; the customer did everything right and there is nothing
    to do but wait. `not_delegated` — a real, positive reading that it points somewhere else, or
    nowhere. `unknown` — we could not find out.

    ⛔ A client must never render `unknown` as `not_delegated`, and must never render `propagating` as a
    failure. Both mistakes send somebody who succeeded back to redo work that was correct, which is the
    single most likely way to make this feature feel broken while it is working perfectly.

    `expected` is **derived per request** from the platform's own nameserver assignment, never written
    into card content. `observed` is what the domain points at right now — public DNS where it answered,
    the registry's record otherwise — and is empty when the reading was positive and there was nothing
    there.

    **Rate limited per caller and globally.** Answers are cached for sixty seconds only: this endpoint's
    whole population is somebody who has just changed their nameservers and is reloading to check, so a
    long cache would hide the very change it is asked about. There is deliberately no bulk input.

    Args:
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicNameserverCheck]
    """

    kwargs = _get_kwargs(
        domain=domain,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
) -> Error | PublicNameserverCheck | None:
    """Which registrar holds a domain, what to enter, and whether it has taken effect.

     Everything a per-registrar instruction card needs, for **any** domain, with no account. It answers
    three questions in one request: who the registry says holds the name (so the right instruction card
    is shown), which nameservers to enter, and whether the change has landed yet.

    **`outcome` is four-valued and none of the four may be collapsed.** `delegated` — public DNS
    resolves the domain to our pair, the job is done. `propagating` — the registry has our pair on
    record and public DNS does not show it yet; the customer did everything right and there is nothing
    to do but wait. `not_delegated` — a real, positive reading that it points somewhere else, or
    nowhere. `unknown` — we could not find out.

    ⛔ A client must never render `unknown` as `not_delegated`, and must never render `propagating` as a
    failure. Both mistakes send somebody who succeeded back to redo work that was correct, which is the
    single most likely way to make this feature feel broken while it is working perfectly.

    `expected` is **derived per request** from the platform's own nameserver assignment, never written
    into card content. `observed` is what the domain points at right now — public DNS where it answered,
    the registry's record otherwise — and is empty when the reading was positive and there was nothing
    there.

    **Rate limited per caller and globally.** Answers are cached for sixty seconds only: this endpoint's
    whole population is somebody who has just changed their nameservers and is reloading to check, so a
    long cache would hide the very change it is asked about. There is deliberately no bulk input.

    Args:
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicNameserverCheck
    """

    return (
        await asyncio_detailed(
            client=client,
            domain=domain,
        )
    ).parsed
