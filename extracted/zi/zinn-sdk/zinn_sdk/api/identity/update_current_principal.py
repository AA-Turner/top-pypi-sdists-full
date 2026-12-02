from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.principal import Principal
from ...models.update_current_principal_body import UpdateCurrentPrincipalBody
from ...types import Response


def _get_kwargs(
    *,
    body: UpdateCurrentPrincipalBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/me",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Principal | None:
    if response.status_code == 200:
        response_200 = Principal.from_dict(response.json())

        return response_200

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | Principal]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateCurrentPrincipalBody,
) -> Response[Error | Principal]:
    """Set this person's language and display currency.

     The write path that did not exist — twice, for the same reason, one product surface apart.

    `User.locale` has been read by the notification renderer since notifications were built, and until
    2026-07-30 exactly one code path in the whole platform ever wrote it — the public guest checkout.
    Anyone who signed up any other way received every email, notice and notification in English for the
    lifetime of their account, with no endpoint, no screen and no way to change it, while a fully built
    58-locale pipeline sat one field-read away.

    `User.currency` had the same shape until 2026-08-04 (#460). The dashboard's currency switcher wrote
    a cookie plus `localStorage` and made **no server call at all**, so a customer who chose GBP on
    their laptop saw USD on their phone, and USD again after clearing cookies.
    `Organization.default_currency` is not that field: it is the tenant's **billing** currency — what a
    converting trial is charged in — and it belongs to the org because an invoice is issued to an org,
    while what a person browses in belongs to the person.

    Requires only an authenticated user session: this is a person changing a fact about themselves, not
    an act on an organization, so it carries no permission key.

    Both fields are optional and independent — send the one that changed. Setting either marks it
    **chosen**, which is not cosmetic in either case. For language, an explicit choice outranks the
    `locale` claim the identity provider puts on every token. For currency, it outranks the geo/locale
    inference that runs on every request (docs/29 §3.1). Without that distinction the inference silently
    re-decides the value on the next request and the bug looks like "it does not save".

    `name` and `email` are deliberately NOT writable here. Both belong to Keycloak, and a second
    writable copy in the engine would drift from the identity the tokens are minted against.

    Args:
        body (UpdateCurrentPrincipalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Principal]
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
    body: UpdateCurrentPrincipalBody,
) -> Error | Principal | None:
    """Set this person's language and display currency.

     The write path that did not exist — twice, for the same reason, one product surface apart.

    `User.locale` has been read by the notification renderer since notifications were built, and until
    2026-07-30 exactly one code path in the whole platform ever wrote it — the public guest checkout.
    Anyone who signed up any other way received every email, notice and notification in English for the
    lifetime of their account, with no endpoint, no screen and no way to change it, while a fully built
    58-locale pipeline sat one field-read away.

    `User.currency` had the same shape until 2026-08-04 (#460). The dashboard's currency switcher wrote
    a cookie plus `localStorage` and made **no server call at all**, so a customer who chose GBP on
    their laptop saw USD on their phone, and USD again after clearing cookies.
    `Organization.default_currency` is not that field: it is the tenant's **billing** currency — what a
    converting trial is charged in — and it belongs to the org because an invoice is issued to an org,
    while what a person browses in belongs to the person.

    Requires only an authenticated user session: this is a person changing a fact about themselves, not
    an act on an organization, so it carries no permission key.

    Both fields are optional and independent — send the one that changed. Setting either marks it
    **chosen**, which is not cosmetic in either case. For language, an explicit choice outranks the
    `locale` claim the identity provider puts on every token. For currency, it outranks the geo/locale
    inference that runs on every request (docs/29 §3.1). Without that distinction the inference silently
    re-decides the value on the next request and the bug looks like "it does not save".

    `name` and `email` are deliberately NOT writable here. Both belong to Keycloak, and a second
    writable copy in the engine would drift from the identity the tokens are minted against.

    Args:
        body (UpdateCurrentPrincipalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Principal
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateCurrentPrincipalBody,
) -> Response[Error | Principal]:
    """Set this person's language and display currency.

     The write path that did not exist — twice, for the same reason, one product surface apart.

    `User.locale` has been read by the notification renderer since notifications were built, and until
    2026-07-30 exactly one code path in the whole platform ever wrote it — the public guest checkout.
    Anyone who signed up any other way received every email, notice and notification in English for the
    lifetime of their account, with no endpoint, no screen and no way to change it, while a fully built
    58-locale pipeline sat one field-read away.

    `User.currency` had the same shape until 2026-08-04 (#460). The dashboard's currency switcher wrote
    a cookie plus `localStorage` and made **no server call at all**, so a customer who chose GBP on
    their laptop saw USD on their phone, and USD again after clearing cookies.
    `Organization.default_currency` is not that field: it is the tenant's **billing** currency — what a
    converting trial is charged in — and it belongs to the org because an invoice is issued to an org,
    while what a person browses in belongs to the person.

    Requires only an authenticated user session: this is a person changing a fact about themselves, not
    an act on an organization, so it carries no permission key.

    Both fields are optional and independent — send the one that changed. Setting either marks it
    **chosen**, which is not cosmetic in either case. For language, an explicit choice outranks the
    `locale` claim the identity provider puts on every token. For currency, it outranks the geo/locale
    inference that runs on every request (docs/29 §3.1). Without that distinction the inference silently
    re-decides the value on the next request and the bug looks like "it does not save".

    `name` and `email` are deliberately NOT writable here. Both belong to Keycloak, and a second
    writable copy in the engine would drift from the identity the tokens are minted against.

    Args:
        body (UpdateCurrentPrincipalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Principal]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateCurrentPrincipalBody,
) -> Error | Principal | None:
    """Set this person's language and display currency.

     The write path that did not exist — twice, for the same reason, one product surface apart.

    `User.locale` has been read by the notification renderer since notifications were built, and until
    2026-07-30 exactly one code path in the whole platform ever wrote it — the public guest checkout.
    Anyone who signed up any other way received every email, notice and notification in English for the
    lifetime of their account, with no endpoint, no screen and no way to change it, while a fully built
    58-locale pipeline sat one field-read away.

    `User.currency` had the same shape until 2026-08-04 (#460). The dashboard's currency switcher wrote
    a cookie plus `localStorage` and made **no server call at all**, so a customer who chose GBP on
    their laptop saw USD on their phone, and USD again after clearing cookies.
    `Organization.default_currency` is not that field: it is the tenant's **billing** currency — what a
    converting trial is charged in — and it belongs to the org because an invoice is issued to an org,
    while what a person browses in belongs to the person.

    Requires only an authenticated user session: this is a person changing a fact about themselves, not
    an act on an organization, so it carries no permission key.

    Both fields are optional and independent — send the one that changed. Setting either marks it
    **chosen**, which is not cosmetic in either case. For language, an explicit choice outranks the
    `locale` claim the identity provider puts on every token. For currency, it outranks the geo/locale
    inference that runs on every request (docs/29 §3.1). Without that distinction the inference silently
    re-decides the value on the next request and the bug looks like "it does not save".

    `name` and `email` are deliberately NOT writable here. Both belong to Keycloak, and a second
    writable copy in the engine would drift from the identity the tokens are minted against.

    Args:
        body (UpdateCurrentPrincipalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Principal
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
