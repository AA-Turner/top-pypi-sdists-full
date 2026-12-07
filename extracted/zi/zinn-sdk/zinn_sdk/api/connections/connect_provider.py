from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connection import Connection
from ...models.connection_provider import ConnectionProvider
from ...models.error import Error
from ...models.token_validation import TokenValidation
from ...types import UNSET, Response, Unset


def _get_kwargs(
    provider: ConnectionProvider,
    *,
    body: Any,
    org_id: UUID | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/connections/{provider}".format(
            provider=quote(str(provider), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Connection | Error | TokenValidation | None:
    if response.status_code == 200:
        response_200 = TokenValidation.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = Connection.from_dict(response.json())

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
) -> Response[Connection | Error | TokenValidation]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    provider: ConnectionProvider,
    *,
    client: AuthenticatedClient | Client,
    body: Any,
    org_id: UUID | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Connection | Error | TokenValidation]:
    """Validate or store a provider access token.

     With `validate_only` the token is checked and nothing is stored, and the result is returned with 200
    **even when the token is invalid** — an invalid token is an answer the caller renders, not a request
    error. Without it the token is re-validated and then stored in Vault, returning 201; a token that
    fails validation is rejected with `TOKEN_INVALID` and never persisted. The token itself is never
    logged or echoed. Requires `connections.manage`.

    Args:
        provider (ConnectionProvider): A third-party account a customer can connect. Every value
            is the customer's OWN account at that provider: the account, its capacity and its invoice
            stay theirs.

            `bitbucket` is source control; `render`, `azure_swa` and `aws_amplify` are edge hosts a
            site can be deployed to on the customer's own account (`aws_amplify`, like `vercel`, is
            bring-your-own only). `cloudflare` and `github` each serve two uses with one token (cloud
            account or source control, plus their Pages edge host); `gitlab` serves source control and
            GitLab Pages; `netlify` and `vercel` are edge hosts only.

            The `registrar_*` values are a customer's own **domain registrar** account, and what they
            grant is deliberately narrow: we read the account's domains and we set a domain's
            nameservers. Nothing may transfer, renew, unlock, delete or re-contact a name; every other
            operation is refused. Connecting one lets the platform point a domain at a new site by
            itself when that site is deployed. Without it the domain screen still shows the exact
            nameservers to set, and the customer sets them at their registrar.

            `compute_digitalocean` is the customer's own cloud server account (bring-your-own cloud).
            Connecting it reads the account only (`GET /account`); nothing is created and nothing is
            billed. The token is stored in Vault, never in the database.

            The `dns_*` values are **bring-your-own DNS** providers. `dns_cloudflare` is distinct from
            `cloudflare` (and `cdn_cloudflare` from both): the same customer may bring one Cloudflare
            account for their CDN and a different one for DNS, and each is stored and used separately,
            so connecting the second never overwrites the first.

            The `cdn_*` values are **bring-your-own CDN** providers, driven from the panel (zones and
            purge). `cdn_akamai` advertises a smaller capability set, with no `cdn:zones`, because
            Akamai has no create-a-pull-zone call: it adopts a property the customer already built and
            drives purge.

            The `seo_*` values are **bring-your-own SEO data** providers. `seo_dataforseo` serves
            backlinks, keyword research, product data and rank tracking from one key.

            `streaming_gcore`, `waap_gcore` and `inference_gcore` are bring-your-own only.
            `inference_gcore` takes two fields, `api_token` and `project_id`: read each provider's
            form from `/v1/connections/providers` rather than assuming a single token field.

            This enum types the `{provider}` path segment of every operation on this surface.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (Any): Supply **either** `token` or `credentials`. ⛔ `token` is no longer required,
            because two of the six BYO DNS vendors have no single-token credential to put there:
            ClouDNS needs `auth_id` and `auth_password`, Azure needs five fields. Call
            `listConnectionProviders` for the exact field names a provider takes.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Connection | Error | TokenValidation]
    """

    kwargs = _get_kwargs(
        provider=provider,
        body=body,
        org_id=org_id,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    provider: ConnectionProvider,
    *,
    client: AuthenticatedClient | Client,
    body: Any,
    org_id: UUID | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Connection | Error | TokenValidation | None:
    """Validate or store a provider access token.

     With `validate_only` the token is checked and nothing is stored, and the result is returned with 200
    **even when the token is invalid** — an invalid token is an answer the caller renders, not a request
    error. Without it the token is re-validated and then stored in Vault, returning 201; a token that
    fails validation is rejected with `TOKEN_INVALID` and never persisted. The token itself is never
    logged or echoed. Requires `connections.manage`.

    Args:
        provider (ConnectionProvider): A third-party account a customer can connect. Every value
            is the customer's OWN account at that provider: the account, its capacity and its invoice
            stay theirs.

            `bitbucket` is source control; `render`, `azure_swa` and `aws_amplify` are edge hosts a
            site can be deployed to on the customer's own account (`aws_amplify`, like `vercel`, is
            bring-your-own only). `cloudflare` and `github` each serve two uses with one token (cloud
            account or source control, plus their Pages edge host); `gitlab` serves source control and
            GitLab Pages; `netlify` and `vercel` are edge hosts only.

            The `registrar_*` values are a customer's own **domain registrar** account, and what they
            grant is deliberately narrow: we read the account's domains and we set a domain's
            nameservers. Nothing may transfer, renew, unlock, delete or re-contact a name; every other
            operation is refused. Connecting one lets the platform point a domain at a new site by
            itself when that site is deployed. Without it the domain screen still shows the exact
            nameservers to set, and the customer sets them at their registrar.

            `compute_digitalocean` is the customer's own cloud server account (bring-your-own cloud).
            Connecting it reads the account only (`GET /account`); nothing is created and nothing is
            billed. The token is stored in Vault, never in the database.

            The `dns_*` values are **bring-your-own DNS** providers. `dns_cloudflare` is distinct from
            `cloudflare` (and `cdn_cloudflare` from both): the same customer may bring one Cloudflare
            account for their CDN and a different one for DNS, and each is stored and used separately,
            so connecting the second never overwrites the first.

            The `cdn_*` values are **bring-your-own CDN** providers, driven from the panel (zones and
            purge). `cdn_akamai` advertises a smaller capability set, with no `cdn:zones`, because
            Akamai has no create-a-pull-zone call: it adopts a property the customer already built and
            drives purge.

            The `seo_*` values are **bring-your-own SEO data** providers. `seo_dataforseo` serves
            backlinks, keyword research, product data and rank tracking from one key.

            `streaming_gcore`, `waap_gcore` and `inference_gcore` are bring-your-own only.
            `inference_gcore` takes two fields, `api_token` and `project_id`: read each provider's
            form from `/v1/connections/providers` rather than assuming a single token field.

            This enum types the `{provider}` path segment of every operation on this surface.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (Any): Supply **either** `token` or `credentials`. ⛔ `token` is no longer required,
            because two of the six BYO DNS vendors have no single-token credential to put there:
            ClouDNS needs `auth_id` and `auth_password`, Azure needs five fields. Call
            `listConnectionProviders` for the exact field names a provider takes.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Connection | Error | TokenValidation
    """

    return sync_detailed(
        provider=provider,
        client=client,
        body=body,
        org_id=org_id,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    provider: ConnectionProvider,
    *,
    client: AuthenticatedClient | Client,
    body: Any,
    org_id: UUID | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Connection | Error | TokenValidation]:
    """Validate or store a provider access token.

     With `validate_only` the token is checked and nothing is stored, and the result is returned with 200
    **even when the token is invalid** — an invalid token is an answer the caller renders, not a request
    error. Without it the token is re-validated and then stored in Vault, returning 201; a token that
    fails validation is rejected with `TOKEN_INVALID` and never persisted. The token itself is never
    logged or echoed. Requires `connections.manage`.

    Args:
        provider (ConnectionProvider): A third-party account a customer can connect. Every value
            is the customer's OWN account at that provider: the account, its capacity and its invoice
            stay theirs.

            `bitbucket` is source control; `render`, `azure_swa` and `aws_amplify` are edge hosts a
            site can be deployed to on the customer's own account (`aws_amplify`, like `vercel`, is
            bring-your-own only). `cloudflare` and `github` each serve two uses with one token (cloud
            account or source control, plus their Pages edge host); `gitlab` serves source control and
            GitLab Pages; `netlify` and `vercel` are edge hosts only.

            The `registrar_*` values are a customer's own **domain registrar** account, and what they
            grant is deliberately narrow: we read the account's domains and we set a domain's
            nameservers. Nothing may transfer, renew, unlock, delete or re-contact a name; every other
            operation is refused. Connecting one lets the platform point a domain at a new site by
            itself when that site is deployed. Without it the domain screen still shows the exact
            nameservers to set, and the customer sets them at their registrar.

            `compute_digitalocean` is the customer's own cloud server account (bring-your-own cloud).
            Connecting it reads the account only (`GET /account`); nothing is created and nothing is
            billed. The token is stored in Vault, never in the database.

            The `dns_*` values are **bring-your-own DNS** providers. `dns_cloudflare` is distinct from
            `cloudflare` (and `cdn_cloudflare` from both): the same customer may bring one Cloudflare
            account for their CDN and a different one for DNS, and each is stored and used separately,
            so connecting the second never overwrites the first.

            The `cdn_*` values are **bring-your-own CDN** providers, driven from the panel (zones and
            purge). `cdn_akamai` advertises a smaller capability set, with no `cdn:zones`, because
            Akamai has no create-a-pull-zone call: it adopts a property the customer already built and
            drives purge.

            The `seo_*` values are **bring-your-own SEO data** providers. `seo_dataforseo` serves
            backlinks, keyword research, product data and rank tracking from one key.

            `streaming_gcore`, `waap_gcore` and `inference_gcore` are bring-your-own only.
            `inference_gcore` takes two fields, `api_token` and `project_id`: read each provider's
            form from `/v1/connections/providers` rather than assuming a single token field.

            This enum types the `{provider}` path segment of every operation on this surface.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (Any): Supply **either** `token` or `credentials`. ⛔ `token` is no longer required,
            because two of the six BYO DNS vendors have no single-token credential to put there:
            ClouDNS needs `auth_id` and `auth_password`, Azure needs five fields. Call
            `listConnectionProviders` for the exact field names a provider takes.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Connection | Error | TokenValidation]
    """

    kwargs = _get_kwargs(
        provider=provider,
        body=body,
        org_id=org_id,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    provider: ConnectionProvider,
    *,
    client: AuthenticatedClient | Client,
    body: Any,
    org_id: UUID | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Connection | Error | TokenValidation | None:
    """Validate or store a provider access token.

     With `validate_only` the token is checked and nothing is stored, and the result is returned with 200
    **even when the token is invalid** — an invalid token is an answer the caller renders, not a request
    error. Without it the token is re-validated and then stored in Vault, returning 201; a token that
    fails validation is rejected with `TOKEN_INVALID` and never persisted. The token itself is never
    logged or echoed. Requires `connections.manage`.

    Args:
        provider (ConnectionProvider): A third-party account a customer can connect. Every value
            is the customer's OWN account at that provider: the account, its capacity and its invoice
            stay theirs.

            `bitbucket` is source control; `render`, `azure_swa` and `aws_amplify` are edge hosts a
            site can be deployed to on the customer's own account (`aws_amplify`, like `vercel`, is
            bring-your-own only). `cloudflare` and `github` each serve two uses with one token (cloud
            account or source control, plus their Pages edge host); `gitlab` serves source control and
            GitLab Pages; `netlify` and `vercel` are edge hosts only.

            The `registrar_*` values are a customer's own **domain registrar** account, and what they
            grant is deliberately narrow: we read the account's domains and we set a domain's
            nameservers. Nothing may transfer, renew, unlock, delete or re-contact a name; every other
            operation is refused. Connecting one lets the platform point a domain at a new site by
            itself when that site is deployed. Without it the domain screen still shows the exact
            nameservers to set, and the customer sets them at their registrar.

            `compute_digitalocean` is the customer's own cloud server account (bring-your-own cloud).
            Connecting it reads the account only (`GET /account`); nothing is created and nothing is
            billed. The token is stored in Vault, never in the database.

            The `dns_*` values are **bring-your-own DNS** providers. `dns_cloudflare` is distinct from
            `cloudflare` (and `cdn_cloudflare` from both): the same customer may bring one Cloudflare
            account for their CDN and a different one for DNS, and each is stored and used separately,
            so connecting the second never overwrites the first.

            The `cdn_*` values are **bring-your-own CDN** providers, driven from the panel (zones and
            purge). `cdn_akamai` advertises a smaller capability set, with no `cdn:zones`, because
            Akamai has no create-a-pull-zone call: it adopts a property the customer already built and
            drives purge.

            The `seo_*` values are **bring-your-own SEO data** providers. `seo_dataforseo` serves
            backlinks, keyword research, product data and rank tracking from one key.

            `streaming_gcore`, `waap_gcore` and `inference_gcore` are bring-your-own only.
            `inference_gcore` takes two fields, `api_token` and `project_id`: read each provider's
            form from `/v1/connections/providers` rather than assuming a single token field.

            This enum types the `{provider}` path segment of every operation on this surface.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (Any): Supply **either** `token` or `credentials`. ⛔ `token` is no longer required,
            because two of the six BYO DNS vendors have no single-token credential to put there:
            ClouDNS needs `auth_id` and `auth_password`, Azure needs five fields. Call
            `listConnectionProviders` for the exact field names a provider takes.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Connection | Error | TokenValidation
    """

    return (
        await asyncio_detailed(
            provider=provider,
            client=client,
            body=body,
            org_id=org_id,
            idempotency_key=idempotency_key,
        )
    ).parsed
