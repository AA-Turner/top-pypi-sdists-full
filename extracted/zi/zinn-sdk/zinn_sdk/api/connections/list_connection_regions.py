from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connection_provider import ConnectionProvider
from ...models.connection_regions import ConnectionRegions
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    provider: ConnectionProvider,
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/connections/{provider}/{connection_id}/regions".format(
            provider=quote(str(provider), safe=""),
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectionRegions | Error | None:
    if response.status_code == 200:
        response_200 = ConnectionRegions.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ConnectionRegions | Error]:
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
) -> Response[ConnectionRegions | Error]:
    """List the regions a connected cloud server account can build in.

     ANS-052. For a connected **cloud server** account (`compute_digitalocean`), the regions that account
    can build a server in right now, each with how many server sizes it offers there, read live from the
    provider with the stored credential. A read only: nothing is created and nothing is spent. Region
    names are our own "City, CC" labels. `422` for a provider that is not a cloud server account; `503`
    when the provider could not be read (never an empty list standing in for "could not check").
    Requires `connections.manage`.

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

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectionRegions | Error]
    """

    kwargs = _get_kwargs(
        provider=provider,
        connection_id=connection_id,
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
) -> ConnectionRegions | Error | None:
    """List the regions a connected cloud server account can build in.

     ANS-052. For a connected **cloud server** account (`compute_digitalocean`), the regions that account
    can build a server in right now, each with how many server sizes it offers there, read live from the
    provider with the stored credential. A read only: nothing is created and nothing is spent. Region
    names are our own "City, CC" labels. `422` for a provider that is not a cloud server account; `503`
    when the provider could not be read (never an empty list standing in for "could not check").
    Requires `connections.manage`.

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

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectionRegions | Error
    """

    return sync_detailed(
        provider=provider,
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    provider: ConnectionProvider,
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ConnectionRegions | Error]:
    """List the regions a connected cloud server account can build in.

     ANS-052. For a connected **cloud server** account (`compute_digitalocean`), the regions that account
    can build a server in right now, each with how many server sizes it offers there, read live from the
    provider with the stored credential. A read only: nothing is created and nothing is spent. Region
    names are our own "City, CC" labels. `422` for a provider that is not a cloud server account; `503`
    when the provider could not be read (never an empty list standing in for "could not check").
    Requires `connections.manage`.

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

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectionRegions | Error]
    """

    kwargs = _get_kwargs(
        provider=provider,
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    provider: ConnectionProvider,
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ConnectionRegions | Error | None:
    """List the regions a connected cloud server account can build in.

     ANS-052. For a connected **cloud server** account (`compute_digitalocean`), the regions that account
    can build a server in right now, each with how many server sizes it offers there, read live from the
    provider with the stored credential. A read only: nothing is created and nothing is spent. Region
    names are our own "City, CC" labels. `422` for a provider that is not a cloud server account; `503`
    when the provider could not be read (never an empty list standing in for "could not check").
    Requires `connections.manage`.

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

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectionRegions | Error
    """

    return (
        await asyncio_detailed(
            provider=provider,
            connection_id=connection_id,
            client=client,
        )
    ).parsed
