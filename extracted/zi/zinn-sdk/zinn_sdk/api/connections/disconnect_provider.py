from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connection_provider import ConnectionProvider
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    provider: ConnectionProvider,
    connection_id: UUID,
    *,
    confirm: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["confirm"] = confirm

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/connections/{provider}/{connection_id}".format(
            provider=quote(str(provider), safe=""),
            connection_id=quote(str(connection_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    provider: ConnectionProvider,
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    confirm: bool | Unset = False,
) -> Response[Any | Error]:
    """Disconnect a provider account (lists what depends on it first; confirm to proceed).

     Removes the connection and its Vault secret. Two steps when anything depends on the account
    (P4-091): without `confirm=true` the call changes nothing and answers 409 `CONNECTION_IN_USE` with
    every dependant in `error.dependants`; show them, then repeat with `confirm=true`. On confirm, a
    mainstream site whose CDN runs on this account is left UNMANAGED (P6e-045): still served by that
    account, which we can no longer purge or change (its CDN reads `tier=off` with a non-null
    `unmanaged`); connecting the same account again re-links it once the new credential is seen to hold
    its zone. Edge-hosted and git-deployed sites lose the account they deploy through (the running copy
    keeps serving), and registrar domains mirrored from it leave the list. Refused with 409
    `CONNECTION_DISCONNECT_REFUSED`, even with `confirm=true`, while a footprint-free site runs its CDN
    on the account (move it to a Zinn® CDN first), while sites are served from this DNS account (switch
    them to Zinn® DNS first), or while a hosting panel uses the credential. Requires
    `connections.manage`.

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
        connection_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        confirm (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        provider=provider,
        connection_id=connection_id,
        confirm=confirm,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    provider: ConnectionProvider,
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    confirm: bool | Unset = False,
) -> Any | Error | None:
    """Disconnect a provider account (lists what depends on it first; confirm to proceed).

     Removes the connection and its Vault secret. Two steps when anything depends on the account
    (P4-091): without `confirm=true` the call changes nothing and answers 409 `CONNECTION_IN_USE` with
    every dependant in `error.dependants`; show them, then repeat with `confirm=true`. On confirm, a
    mainstream site whose CDN runs on this account is left UNMANAGED (P6e-045): still served by that
    account, which we can no longer purge or change (its CDN reads `tier=off` with a non-null
    `unmanaged`); connecting the same account again re-links it once the new credential is seen to hold
    its zone. Edge-hosted and git-deployed sites lose the account they deploy through (the running copy
    keeps serving), and registrar domains mirrored from it leave the list. Refused with 409
    `CONNECTION_DISCONNECT_REFUSED`, even with `confirm=true`, while a footprint-free site runs its CDN
    on the account (move it to a Zinn® CDN first), while sites are served from this DNS account (switch
    them to Zinn® DNS first), or while a hosting panel uses the credential. Requires
    `connections.manage`.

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
        connection_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        confirm (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        provider=provider,
        connection_id=connection_id,
        client=client,
        confirm=confirm,
    ).parsed


async def asyncio_detailed(
    provider: ConnectionProvider,
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    confirm: bool | Unset = False,
) -> Response[Any | Error]:
    """Disconnect a provider account (lists what depends on it first; confirm to proceed).

     Removes the connection and its Vault secret. Two steps when anything depends on the account
    (P4-091): without `confirm=true` the call changes nothing and answers 409 `CONNECTION_IN_USE` with
    every dependant in `error.dependants`; show them, then repeat with `confirm=true`. On confirm, a
    mainstream site whose CDN runs on this account is left UNMANAGED (P6e-045): still served by that
    account, which we can no longer purge or change (its CDN reads `tier=off` with a non-null
    `unmanaged`); connecting the same account again re-links it once the new credential is seen to hold
    its zone. Edge-hosted and git-deployed sites lose the account they deploy through (the running copy
    keeps serving), and registrar domains mirrored from it leave the list. Refused with 409
    `CONNECTION_DISCONNECT_REFUSED`, even with `confirm=true`, while a footprint-free site runs its CDN
    on the account (move it to a Zinn® CDN first), while sites are served from this DNS account (switch
    them to Zinn® DNS first), or while a hosting panel uses the credential. Requires
    `connections.manage`.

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
        connection_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        confirm (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        provider=provider,
        connection_id=connection_id,
        confirm=confirm,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    provider: ConnectionProvider,
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    confirm: bool | Unset = False,
) -> Any | Error | None:
    """Disconnect a provider account (lists what depends on it first; confirm to proceed).

     Removes the connection and its Vault secret. Two steps when anything depends on the account
    (P4-091): without `confirm=true` the call changes nothing and answers 409 `CONNECTION_IN_USE` with
    every dependant in `error.dependants`; show them, then repeat with `confirm=true`. On confirm, a
    mainstream site whose CDN runs on this account is left UNMANAGED (P6e-045): still served by that
    account, which we can no longer purge or change (its CDN reads `tier=off` with a non-null
    `unmanaged`); connecting the same account again re-links it once the new credential is seen to hold
    its zone. Edge-hosted and git-deployed sites lose the account they deploy through (the running copy
    keeps serving), and registrar domains mirrored from it leave the list. Refused with 409
    `CONNECTION_DISCONNECT_REFUSED`, even with `confirm=true`, while a footprint-free site runs its CDN
    on the account (move it to a Zinn® CDN first), while sites are served from this DNS account (switch
    them to Zinn® DNS first), or while a hosting panel uses the credential. Requires
    `connections.manage`.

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
        connection_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        confirm (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            provider=provider,
            connection_id=connection_id,
            client=client,
            confirm=confirm,
        )
    ).parsed
