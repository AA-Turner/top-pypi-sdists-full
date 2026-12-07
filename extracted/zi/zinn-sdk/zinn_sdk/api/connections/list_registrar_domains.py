from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connection_provider import ConnectionProvider
from ...models.error import Error
from ...models.registrar_domain_list import RegistrarDomainList
from ...models.registrar_domain_state import RegistrarDomainState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    provider: ConnectionProvider | Unset = UNSET,
    limit: int | Unset = 500,
    offset: int | Unset = 0,
    state: RegistrarDomainState | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_provider: str | Unset = UNSET
    if not isinstance(provider, Unset):
        json_provider = provider.value

    params["provider"] = json_provider

    params["limit"] = limit

    params["offset"] = offset

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/registrar-domains",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RegistrarDomainList | None:
    if response.status_code == 200:
        response_200 = RegistrarDomainList.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RegistrarDomainList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    provider: ConnectionProvider | Unset = UNSET,
    limit: int | Unset = 500,
    offset: int | Unset = 0,
    state: RegistrarDomainState | Unset = UNSET,
) -> Response[Error | RegistrarDomainList]:
    """The domains in the organization's linked registrar accounts.

     Everything we can see in the registrar accounts (GoDaddy, Namecheap, Porkbun, Name.com, Gandi,
    Spaceship, NameSilo, Hostinger or OVHcloud) the customer has connected, with what we last observed
    about each name and what — if anything — they need to do about it.

    ⛔ **These are not `Domain` resources and the two must not be conflated.** A `Domain` is a name the
    platform is responsible for: we sell it, we renew it, a workflow drives every transition. A row here
    is a name registered somewhere we did not sell it, whose renewal and ownership are entirely the
    customer's — we may read it and we may point it at a site, and that is the whole surface.
    `matched_domain_id` is the one place they meet, set when a `Domain` for the same name exists in the
    same organization.

    ⛔ `nameservers` is `null` when we have never read the delegation — **never** `[]`, which would say
    the domain is delegated nowhere. Two of the three registrars' account listings do not carry
    nameservers at all, so `null` is the ordinary state of a freshly imported row.

    ⛔ `state` is **our** verdict (*is there anything to tell you?*) and `registrar_status` is the
    **vendor's** own word, carried through verbatim and unmapped. They answer different questions and a
    client must not render one as the other: three registrars use three vocabularies, and deciding what
    `AWAITING_VERIFICATION` "really" means is not a decision this API takes on a screen whose job is to
    show the customer what their registrar says.

    `accounts` is served beside the domains because a connected account holding **zero** domains is a
    state the screen must render — a Porkbun key scoped to no domain, or an account genuinely empty —
    and a domain list alone cannot express it.

    ⛔ `total` is the count **before** the page limit and is not decoration: a list that silently stops
    is the same shape as a complete one, and the customer's conclusion from it ("these are all my
    domains") is exactly the wrong one. Requires `sites.view` — seeing which domains you hold is not
    managing a credential.

    Every domain is listed: a page holds up to `limit` rows and `offset` pages through the rest, so a
    client fetches until it has `total` rows (REGXFER r3, owner 2026-12-04). Each row carries
    `available_actions` (derived from the registrar adapter) and `transfer_savings` (a published renewal
    price where the registrar publishes one, never an invented figure); `free_transfer` is the live free
    transfer-in offer as it stands for the caller's own organization.

    Args:
        provider (ConnectionProvider | Unset): A third-party account a customer can connect. Every
            value is the customer's OWN account at that provider: the account, its capacity and its
            invoice stay theirs.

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
        limit (int | Unset):  Default: 500.
        offset (int | Unset):  Default: 0.
        state (RegistrarDomainState | Unset): **Our** verdict about a linked domain — deliberately
            not the registrar's status, which is carried separately and unmapped.

            `unknown` is a real state and must never be rendered as `ok`: "we looked and all is well"
            and "we could not look" are different facts and only the first is reassuring. A freshly
            imported domain is `unknown` until it has been read in detail, because two of the three
            registrars' account listings carry neither the expiry nor the delegation.

            `gone` means the account stopped listing it — sold, transferred away, or the API key's
            scope narrowed. The row is kept rather than deleted, so a domain that comes back returns
            rather than reappearing as a stranger.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistrarDomainList]
    """

    kwargs = _get_kwargs(
        provider=provider,
        limit=limit,
        offset=offset,
        state=state,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    provider: ConnectionProvider | Unset = UNSET,
    limit: int | Unset = 500,
    offset: int | Unset = 0,
    state: RegistrarDomainState | Unset = UNSET,
) -> Error | RegistrarDomainList | None:
    """The domains in the organization's linked registrar accounts.

     Everything we can see in the registrar accounts (GoDaddy, Namecheap, Porkbun, Name.com, Gandi,
    Spaceship, NameSilo, Hostinger or OVHcloud) the customer has connected, with what we last observed
    about each name and what — if anything — they need to do about it.

    ⛔ **These are not `Domain` resources and the two must not be conflated.** A `Domain` is a name the
    platform is responsible for: we sell it, we renew it, a workflow drives every transition. A row here
    is a name registered somewhere we did not sell it, whose renewal and ownership are entirely the
    customer's — we may read it and we may point it at a site, and that is the whole surface.
    `matched_domain_id` is the one place they meet, set when a `Domain` for the same name exists in the
    same organization.

    ⛔ `nameservers` is `null` when we have never read the delegation — **never** `[]`, which would say
    the domain is delegated nowhere. Two of the three registrars' account listings do not carry
    nameservers at all, so `null` is the ordinary state of a freshly imported row.

    ⛔ `state` is **our** verdict (*is there anything to tell you?*) and `registrar_status` is the
    **vendor's** own word, carried through verbatim and unmapped. They answer different questions and a
    client must not render one as the other: three registrars use three vocabularies, and deciding what
    `AWAITING_VERIFICATION` "really" means is not a decision this API takes on a screen whose job is to
    show the customer what their registrar says.

    `accounts` is served beside the domains because a connected account holding **zero** domains is a
    state the screen must render — a Porkbun key scoped to no domain, or an account genuinely empty —
    and a domain list alone cannot express it.

    ⛔ `total` is the count **before** the page limit and is not decoration: a list that silently stops
    is the same shape as a complete one, and the customer's conclusion from it ("these are all my
    domains") is exactly the wrong one. Requires `sites.view` — seeing which domains you hold is not
    managing a credential.

    Every domain is listed: a page holds up to `limit` rows and `offset` pages through the rest, so a
    client fetches until it has `total` rows (REGXFER r3, owner 2026-12-04). Each row carries
    `available_actions` (derived from the registrar adapter) and `transfer_savings` (a published renewal
    price where the registrar publishes one, never an invented figure); `free_transfer` is the live free
    transfer-in offer as it stands for the caller's own organization.

    Args:
        provider (ConnectionProvider | Unset): A third-party account a customer can connect. Every
            value is the customer's OWN account at that provider: the account, its capacity and its
            invoice stay theirs.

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
        limit (int | Unset):  Default: 500.
        offset (int | Unset):  Default: 0.
        state (RegistrarDomainState | Unset): **Our** verdict about a linked domain — deliberately
            not the registrar's status, which is carried separately and unmapped.

            `unknown` is a real state and must never be rendered as `ok`: "we looked and all is well"
            and "we could not look" are different facts and only the first is reassuring. A freshly
            imported domain is `unknown` until it has been read in detail, because two of the three
            registrars' account listings carry neither the expiry nor the delegation.

            `gone` means the account stopped listing it — sold, transferred away, or the API key's
            scope narrowed. The row is kept rather than deleted, so a domain that comes back returns
            rather than reappearing as a stranger.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistrarDomainList
    """

    return sync_detailed(
        client=client,
        provider=provider,
        limit=limit,
        offset=offset,
        state=state,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    provider: ConnectionProvider | Unset = UNSET,
    limit: int | Unset = 500,
    offset: int | Unset = 0,
    state: RegistrarDomainState | Unset = UNSET,
) -> Response[Error | RegistrarDomainList]:
    """The domains in the organization's linked registrar accounts.

     Everything we can see in the registrar accounts (GoDaddy, Namecheap, Porkbun, Name.com, Gandi,
    Spaceship, NameSilo, Hostinger or OVHcloud) the customer has connected, with what we last observed
    about each name and what — if anything — they need to do about it.

    ⛔ **These are not `Domain` resources and the two must not be conflated.** A `Domain` is a name the
    platform is responsible for: we sell it, we renew it, a workflow drives every transition. A row here
    is a name registered somewhere we did not sell it, whose renewal and ownership are entirely the
    customer's — we may read it and we may point it at a site, and that is the whole surface.
    `matched_domain_id` is the one place they meet, set when a `Domain` for the same name exists in the
    same organization.

    ⛔ `nameservers` is `null` when we have never read the delegation — **never** `[]`, which would say
    the domain is delegated nowhere. Two of the three registrars' account listings do not carry
    nameservers at all, so `null` is the ordinary state of a freshly imported row.

    ⛔ `state` is **our** verdict (*is there anything to tell you?*) and `registrar_status` is the
    **vendor's** own word, carried through verbatim and unmapped. They answer different questions and a
    client must not render one as the other: three registrars use three vocabularies, and deciding what
    `AWAITING_VERIFICATION` "really" means is not a decision this API takes on a screen whose job is to
    show the customer what their registrar says.

    `accounts` is served beside the domains because a connected account holding **zero** domains is a
    state the screen must render — a Porkbun key scoped to no domain, or an account genuinely empty —
    and a domain list alone cannot express it.

    ⛔ `total` is the count **before** the page limit and is not decoration: a list that silently stops
    is the same shape as a complete one, and the customer's conclusion from it ("these are all my
    domains") is exactly the wrong one. Requires `sites.view` — seeing which domains you hold is not
    managing a credential.

    Every domain is listed: a page holds up to `limit` rows and `offset` pages through the rest, so a
    client fetches until it has `total` rows (REGXFER r3, owner 2026-12-04). Each row carries
    `available_actions` (derived from the registrar adapter) and `transfer_savings` (a published renewal
    price where the registrar publishes one, never an invented figure); `free_transfer` is the live free
    transfer-in offer as it stands for the caller's own organization.

    Args:
        provider (ConnectionProvider | Unset): A third-party account a customer can connect. Every
            value is the customer's OWN account at that provider: the account, its capacity and its
            invoice stay theirs.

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
        limit (int | Unset):  Default: 500.
        offset (int | Unset):  Default: 0.
        state (RegistrarDomainState | Unset): **Our** verdict about a linked domain — deliberately
            not the registrar's status, which is carried separately and unmapped.

            `unknown` is a real state and must never be rendered as `ok`: "we looked and all is well"
            and "we could not look" are different facts and only the first is reassuring. A freshly
            imported domain is `unknown` until it has been read in detail, because two of the three
            registrars' account listings carry neither the expiry nor the delegation.

            `gone` means the account stopped listing it — sold, transferred away, or the API key's
            scope narrowed. The row is kept rather than deleted, so a domain that comes back returns
            rather than reappearing as a stranger.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistrarDomainList]
    """

    kwargs = _get_kwargs(
        provider=provider,
        limit=limit,
        offset=offset,
        state=state,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    provider: ConnectionProvider | Unset = UNSET,
    limit: int | Unset = 500,
    offset: int | Unset = 0,
    state: RegistrarDomainState | Unset = UNSET,
) -> Error | RegistrarDomainList | None:
    """The domains in the organization's linked registrar accounts.

     Everything we can see in the registrar accounts (GoDaddy, Namecheap, Porkbun, Name.com, Gandi,
    Spaceship, NameSilo, Hostinger or OVHcloud) the customer has connected, with what we last observed
    about each name and what — if anything — they need to do about it.

    ⛔ **These are not `Domain` resources and the two must not be conflated.** A `Domain` is a name the
    platform is responsible for: we sell it, we renew it, a workflow drives every transition. A row here
    is a name registered somewhere we did not sell it, whose renewal and ownership are entirely the
    customer's — we may read it and we may point it at a site, and that is the whole surface.
    `matched_domain_id` is the one place they meet, set when a `Domain` for the same name exists in the
    same organization.

    ⛔ `nameservers` is `null` when we have never read the delegation — **never** `[]`, which would say
    the domain is delegated nowhere. Two of the three registrars' account listings do not carry
    nameservers at all, so `null` is the ordinary state of a freshly imported row.

    ⛔ `state` is **our** verdict (*is there anything to tell you?*) and `registrar_status` is the
    **vendor's** own word, carried through verbatim and unmapped. They answer different questions and a
    client must not render one as the other: three registrars use three vocabularies, and deciding what
    `AWAITING_VERIFICATION` "really" means is not a decision this API takes on a screen whose job is to
    show the customer what their registrar says.

    `accounts` is served beside the domains because a connected account holding **zero** domains is a
    state the screen must render — a Porkbun key scoped to no domain, or an account genuinely empty —
    and a domain list alone cannot express it.

    ⛔ `total` is the count **before** the page limit and is not decoration: a list that silently stops
    is the same shape as a complete one, and the customer's conclusion from it ("these are all my
    domains") is exactly the wrong one. Requires `sites.view` — seeing which domains you hold is not
    managing a credential.

    Every domain is listed: a page holds up to `limit` rows and `offset` pages through the rest, so a
    client fetches until it has `total` rows (REGXFER r3, owner 2026-12-04). Each row carries
    `available_actions` (derived from the registrar adapter) and `transfer_savings` (a published renewal
    price where the registrar publishes one, never an invented figure); `free_transfer` is the live free
    transfer-in offer as it stands for the caller's own organization.

    Args:
        provider (ConnectionProvider | Unset): A third-party account a customer can connect. Every
            value is the customer's OWN account at that provider: the account, its capacity and its
            invoice stay theirs.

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
        limit (int | Unset):  Default: 500.
        offset (int | Unset):  Default: 0.
        state (RegistrarDomainState | Unset): **Our** verdict about a linked domain — deliberately
            not the registrar's status, which is carried separately and unmapped.

            `unknown` is a real state and must never be rendered as `ok`: "we looked and all is well"
            and "we could not look" are different facts and only the first is reassuring. A freshly
            imported domain is `unknown` until it has been read in detail, because two of the three
            registrars' account listings carry neither the expiry nor the delegation.

            `gone` means the account stopped listing it — sold, transferred away, or the API key's
            scope narrowed. The row is kept rather than deleted, so a domain that comes back returns
            rather than reappearing as a stranger.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistrarDomainList
    """

    return (
        await asyncio_detailed(
            client=client,
            provider=provider,
            limit=limit,
            offset=offset,
            state=state,
        )
    ).parsed
