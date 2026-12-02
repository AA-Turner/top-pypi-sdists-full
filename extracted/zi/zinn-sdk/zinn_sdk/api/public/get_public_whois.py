from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_whois_answer import PublicWhoisAnswer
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
        "url": "/v1/public/domains/whois",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublicWhoisAnswer | None:
    if response.status_code == 200:
        response_200 = PublicWhoisAnswer.from_dict(response.json())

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
) -> Response[Error | PublicWhoisAnswer]:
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
) -> Response[Error | PublicWhoisAnswer]:
    """Free public WHOIS lookup for any domain.

     What the public registry says about a domain — registrar, registration and expiry dates, status
    codes, nameservers and DNSSEC — for **any** name, whether it is with us or not. No account, one
    domain per request. Read from RDAP (RFC 7482/7483), which the registries serve themselves and which
    needs no credential.

    **`state` is three-valued and that is load-bearing.** `registered` means the registry returned a
    record. `not_registered` means it answered `404` — there is no such registration. `unknown` means we
    could not find out: the extension publishes no RDAP service, the registry timed out, rate-limited
    us, or answered with something we could not read. ⛔ A client must never render `unknown` as
    `not_registered`: they send a visitor to opposite actions, and collapsing them is the defect that
    once offered `google.com` for sale with a valid checkout token.

    `registry` is `null` for both non-`registered` states. Inside it every field is nullable, and `null`
    means *the registry did not publish it* — never that the domain lacks it. A client rendering
    `transfer_locked: null` as "unlocked" would tell somebody to go and protect a domain that is already
    protected.

    No registrant, admin or technical contact is ever carried: post-GDPR most registries redact them,
    and republishing the ones that do not would be exporting personal data for no product reason.

    **Rate limited per caller and globally**, and answers are cached for 24 hours per domain. There is
    deliberately no bulk or CSV input — the bulk surface is the authenticated one, where the caller has
    an organisation.

    Args:
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicWhoisAnswer]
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
) -> Error | PublicWhoisAnswer | None:
    """Free public WHOIS lookup for any domain.

     What the public registry says about a domain — registrar, registration and expiry dates, status
    codes, nameservers and DNSSEC — for **any** name, whether it is with us or not. No account, one
    domain per request. Read from RDAP (RFC 7482/7483), which the registries serve themselves and which
    needs no credential.

    **`state` is three-valued and that is load-bearing.** `registered` means the registry returned a
    record. `not_registered` means it answered `404` — there is no such registration. `unknown` means we
    could not find out: the extension publishes no RDAP service, the registry timed out, rate-limited
    us, or answered with something we could not read. ⛔ A client must never render `unknown` as
    `not_registered`: they send a visitor to opposite actions, and collapsing them is the defect that
    once offered `google.com` for sale with a valid checkout token.

    `registry` is `null` for both non-`registered` states. Inside it every field is nullable, and `null`
    means *the registry did not publish it* — never that the domain lacks it. A client rendering
    `transfer_locked: null` as "unlocked" would tell somebody to go and protect a domain that is already
    protected.

    No registrant, admin or technical contact is ever carried: post-GDPR most registries redact them,
    and republishing the ones that do not would be exporting personal data for no product reason.

    **Rate limited per caller and globally**, and answers are cached for 24 hours per domain. There is
    deliberately no bulk or CSV input — the bulk surface is the authenticated one, where the caller has
    an organisation.

    Args:
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicWhoisAnswer
    """

    return sync_detailed(
        client=client,
        domain=domain,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
) -> Response[Error | PublicWhoisAnswer]:
    """Free public WHOIS lookup for any domain.

     What the public registry says about a domain — registrar, registration and expiry dates, status
    codes, nameservers and DNSSEC — for **any** name, whether it is with us or not. No account, one
    domain per request. Read from RDAP (RFC 7482/7483), which the registries serve themselves and which
    needs no credential.

    **`state` is three-valued and that is load-bearing.** `registered` means the registry returned a
    record. `not_registered` means it answered `404` — there is no such registration. `unknown` means we
    could not find out: the extension publishes no RDAP service, the registry timed out, rate-limited
    us, or answered with something we could not read. ⛔ A client must never render `unknown` as
    `not_registered`: they send a visitor to opposite actions, and collapsing them is the defect that
    once offered `google.com` for sale with a valid checkout token.

    `registry` is `null` for both non-`registered` states. Inside it every field is nullable, and `null`
    means *the registry did not publish it* — never that the domain lacks it. A client rendering
    `transfer_locked: null` as "unlocked" would tell somebody to go and protect a domain that is already
    protected.

    No registrant, admin or technical contact is ever carried: post-GDPR most registries redact them,
    and republishing the ones that do not would be exporting personal data for no product reason.

    **Rate limited per caller and globally**, and answers are cached for 24 hours per domain. There is
    deliberately no bulk or CSV input — the bulk surface is the authenticated one, where the caller has
    an organisation.

    Args:
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicWhoisAnswer]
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
) -> Error | PublicWhoisAnswer | None:
    """Free public WHOIS lookup for any domain.

     What the public registry says about a domain — registrar, registration and expiry dates, status
    codes, nameservers and DNSSEC — for **any** name, whether it is with us or not. No account, one
    domain per request. Read from RDAP (RFC 7482/7483), which the registries serve themselves and which
    needs no credential.

    **`state` is three-valued and that is load-bearing.** `registered` means the registry returned a
    record. `not_registered` means it answered `404` — there is no such registration. `unknown` means we
    could not find out: the extension publishes no RDAP service, the registry timed out, rate-limited
    us, or answered with something we could not read. ⛔ A client must never render `unknown` as
    `not_registered`: they send a visitor to opposite actions, and collapsing them is the defect that
    once offered `google.com` for sale with a valid checkout token.

    `registry` is `null` for both non-`registered` states. Inside it every field is nullable, and `null`
    means *the registry did not publish it* — never that the domain lacks it. A client rendering
    `transfer_locked: null` as "unlocked" would tell somebody to go and protect a domain that is already
    protected.

    No registrant, admin or technical contact is ever carried: post-GDPR most registries redact them,
    and republishing the ones that do not would be exporting personal data for no product reason.

    **Rate limited per caller and globally**, and answers are cached for 24 hours per domain. There is
    deliberately no bulk or CSV input — the bulk surface is the authenticated one, where the caller has
    an organisation.

    Args:
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicWhoisAnswer
    """

    return (
        await asyncio_detailed(
            client=client,
            domain=domain,
        )
    ).parsed
