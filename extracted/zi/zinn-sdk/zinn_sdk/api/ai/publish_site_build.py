from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_build_envelope import SiteBuildEnvelope
from ...models.site_build_publish import SiteBuildPublish
from ...types import Response


def _get_kwargs(
    site_build_id: UUID,
    *,
    body: SiteBuildPublish,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ai/site-builds/{site_build_id}/publish".format(
            site_build_id=quote(str(site_build_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteBuildEnvelope | None:
    if response.status_code == 200:
        response_200 = SiteBuildEnvelope.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteBuildEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBuildPublish,
) -> Response[Error | SiteBuildEnvelope]:
    """Put an AI-built site live on one of the organization's sites.

     Deploys the draft's files to the named site's edge host — Cloudflare Pages, Netlify, GitHub Pages,
    GitLab Pages, Vercel or AWS Amplify — and optionally pushes them to the organization's git provider
    as well.

    Idempotent on the build: a retried publish republishes the same draft rather than stacking a second
    deployment, and produces neither a duplicate repository nor an empty commit.

    **A site on our own fleet is published through its own repository instead**, because a fleet
    document root accepts bytes from exactly one place: a git checkout over SSH. The customer's
    connected GitHub or GitLab repository is therefore a *prerequisite* there rather than the optional
    extra it is on an edge host — a site without one is refused with `fleet_needs_repo`, naming the
    missing connection.

    That path can also finish `held` rather than `published`, which no edge publish does. A fleet
    document root holding files we did not put there is left **untouched** and `hold_reason` says so:
    overwriting it would destroy the customer's own work silently. The generated files are safe in the
    repository and the customer chooses which version wins on the site's sync screen. A `held` response
    is a successful refusal — do not retry it automatically.

    A site that is neither on our fleet nor on a managed edge host is refused with that provider's own
    reason. A site on a resold package is refused because its vendor publishes it, not us.

    Requires `hosting.deploy.manage` — a separate and stronger authority than reading a draft, so
    somebody who may look at one cannot put it in front of the public. The target site is scoped by that
    same authority, so naming a site the caller may only view is a `404`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBuildPublish):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBuildEnvelope]
    """

    kwargs = _get_kwargs(
        site_build_id=site_build_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBuildPublish,
) -> Error | SiteBuildEnvelope | None:
    """Put an AI-built site live on one of the organization's sites.

     Deploys the draft's files to the named site's edge host — Cloudflare Pages, Netlify, GitHub Pages,
    GitLab Pages, Vercel or AWS Amplify — and optionally pushes them to the organization's git provider
    as well.

    Idempotent on the build: a retried publish republishes the same draft rather than stacking a second
    deployment, and produces neither a duplicate repository nor an empty commit.

    **A site on our own fleet is published through its own repository instead**, because a fleet
    document root accepts bytes from exactly one place: a git checkout over SSH. The customer's
    connected GitHub or GitLab repository is therefore a *prerequisite* there rather than the optional
    extra it is on an edge host — a site without one is refused with `fleet_needs_repo`, naming the
    missing connection.

    That path can also finish `held` rather than `published`, which no edge publish does. A fleet
    document root holding files we did not put there is left **untouched** and `hold_reason` says so:
    overwriting it would destroy the customer's own work silently. The generated files are safe in the
    repository and the customer chooses which version wins on the site's sync screen. A `held` response
    is a successful refusal — do not retry it automatically.

    A site that is neither on our fleet nor on a managed edge host is refused with that provider's own
    reason. A site on a resold package is refused because its vendor publishes it, not us.

    Requires `hosting.deploy.manage` — a separate and stronger authority than reading a draft, so
    somebody who may look at one cannot put it in front of the public. The target site is scoped by that
    same authority, so naming a site the caller may only view is a `404`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBuildPublish):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBuildEnvelope
    """

    return sync_detailed(
        site_build_id=site_build_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBuildPublish,
) -> Response[Error | SiteBuildEnvelope]:
    """Put an AI-built site live on one of the organization's sites.

     Deploys the draft's files to the named site's edge host — Cloudflare Pages, Netlify, GitHub Pages,
    GitLab Pages, Vercel or AWS Amplify — and optionally pushes them to the organization's git provider
    as well.

    Idempotent on the build: a retried publish republishes the same draft rather than stacking a second
    deployment, and produces neither a duplicate repository nor an empty commit.

    **A site on our own fleet is published through its own repository instead**, because a fleet
    document root accepts bytes from exactly one place: a git checkout over SSH. The customer's
    connected GitHub or GitLab repository is therefore a *prerequisite* there rather than the optional
    extra it is on an edge host — a site without one is refused with `fleet_needs_repo`, naming the
    missing connection.

    That path can also finish `held` rather than `published`, which no edge publish does. A fleet
    document root holding files we did not put there is left **untouched** and `hold_reason` says so:
    overwriting it would destroy the customer's own work silently. The generated files are safe in the
    repository and the customer chooses which version wins on the site's sync screen. A `held` response
    is a successful refusal — do not retry it automatically.

    A site that is neither on our fleet nor on a managed edge host is refused with that provider's own
    reason. A site on a resold package is refused because its vendor publishes it, not us.

    Requires `hosting.deploy.manage` — a separate and stronger authority than reading a draft, so
    somebody who may look at one cannot put it in front of the public. The target site is scoped by that
    same authority, so naming a site the caller may only view is a `404`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBuildPublish):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBuildEnvelope]
    """

    kwargs = _get_kwargs(
        site_build_id=site_build_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBuildPublish,
) -> Error | SiteBuildEnvelope | None:
    """Put an AI-built site live on one of the organization's sites.

     Deploys the draft's files to the named site's edge host — Cloudflare Pages, Netlify, GitHub Pages,
    GitLab Pages, Vercel or AWS Amplify — and optionally pushes them to the organization's git provider
    as well.

    Idempotent on the build: a retried publish republishes the same draft rather than stacking a second
    deployment, and produces neither a duplicate repository nor an empty commit.

    **A site on our own fleet is published through its own repository instead**, because a fleet
    document root accepts bytes from exactly one place: a git checkout over SSH. The customer's
    connected GitHub or GitLab repository is therefore a *prerequisite* there rather than the optional
    extra it is on an edge host — a site without one is refused with `fleet_needs_repo`, naming the
    missing connection.

    That path can also finish `held` rather than `published`, which no edge publish does. A fleet
    document root holding files we did not put there is left **untouched** and `hold_reason` says so:
    overwriting it would destroy the customer's own work silently. The generated files are safe in the
    repository and the customer chooses which version wins on the site's sync screen. A `held` response
    is a successful refusal — do not retry it automatically.

    A site that is neither on our fleet nor on a managed edge host is refused with that provider's own
    reason. A site on a resold package is refused because its vendor publishes it, not us.

    Requires `hosting.deploy.manage` — a separate and stronger authority than reading a draft, so
    somebody who may look at one cannot put it in front of the public. The target site is scoped by that
    same authority, so naming a site the caller may only view is a `404`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBuildPublish):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBuildEnvelope
    """

    return (
        await asyncio_detailed(
            site_build_id=site_build_id,
            client=client,
            body=body,
        )
    ).parsed
