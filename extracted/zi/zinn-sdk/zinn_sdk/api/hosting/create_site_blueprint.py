from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_blueprint import SiteBlueprint
from ...models.site_blueprint_create import SiteBlueprintCreate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: SiteBlueprintCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/site-blueprints",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteBlueprint | None:
    if response.status_code == 202:
        response_202 = SiteBlueprint.from_dict(response.json())

        return response_202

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteBlueprint]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteBlueprintCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteBlueprint]:
    """Capture a built site as a reusable blueprint.

     Starts a durable capture — a backup of the named site, plus a screenshot of its home page — and
    answers `202` with the new row in `capturing`. Poll the list.

    Two shapes. Omit `backup_id` and a **new backup is taken**, which spends one of the site's three
    per-rolling-day on-demand slots and is refused with a `429` naming when the next opens. Give
    `backup_id` and an **existing stored backup is adopted**: the blueprint is `ready` immediately and
    no allowance is spent, which is what a customer wants when this morning's site is broken and last
    night's is the template.

    The site must be `active` — a template of a half-built or failed site is not a thing anybody means
    to make — and its hosting must be able to produce a backup at all. Requires
    `sites.blueprint.manage`.

    Args:
        idempotency_key (UUID | Unset):
        body (SiteBlueprintCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBlueprint]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SiteBlueprintCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteBlueprint | None:
    """Capture a built site as a reusable blueprint.

     Starts a durable capture — a backup of the named site, plus a screenshot of its home page — and
    answers `202` with the new row in `capturing`. Poll the list.

    Two shapes. Omit `backup_id` and a **new backup is taken**, which spends one of the site's three
    per-rolling-day on-demand slots and is refused with a `429` naming when the next opens. Give
    `backup_id` and an **existing stored backup is adopted**: the blueprint is `ready` immediately and
    no allowance is spent, which is what a customer wants when this morning's site is broken and last
    night's is the template.

    The site must be `active` — a template of a half-built or failed site is not a thing anybody means
    to make — and its hosting must be able to produce a backup at all. Requires
    `sites.blueprint.manage`.

    Args:
        idempotency_key (UUID | Unset):
        body (SiteBlueprintCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBlueprint
    """

    return sync_detailed(
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteBlueprintCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteBlueprint]:
    """Capture a built site as a reusable blueprint.

     Starts a durable capture — a backup of the named site, plus a screenshot of its home page — and
    answers `202` with the new row in `capturing`. Poll the list.

    Two shapes. Omit `backup_id` and a **new backup is taken**, which spends one of the site's three
    per-rolling-day on-demand slots and is refused with a `429` naming when the next opens. Give
    `backup_id` and an **existing stored backup is adopted**: the blueprint is `ready` immediately and
    no allowance is spent, which is what a customer wants when this morning's site is broken and last
    night's is the template.

    The site must be `active` — a template of a half-built or failed site is not a thing anybody means
    to make — and its hosting must be able to produce a backup at all. Requires
    `sites.blueprint.manage`.

    Args:
        idempotency_key (UUID | Unset):
        body (SiteBlueprintCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBlueprint]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SiteBlueprintCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteBlueprint | None:
    """Capture a built site as a reusable blueprint.

     Starts a durable capture — a backup of the named site, plus a screenshot of its home page — and
    answers `202` with the new row in `capturing`. Poll the list.

    Two shapes. Omit `backup_id` and a **new backup is taken**, which spends one of the site's three
    per-rolling-day on-demand slots and is refused with a `429` naming when the next opens. Give
    `backup_id` and an **existing stored backup is adopted**: the blueprint is `ready` immediately and
    no allowance is spent, which is what a customer wants when this morning's site is broken and last
    night's is the template.

    The site must be `active` — a template of a half-built or failed site is not a thing anybody means
    to make — and its hosting must be able to produce a backup at all. Requires
    `sites.blueprint.manage`.

    Args:
        idempotency_key (UUID | Unset):
        body (SiteBlueprintCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBlueprint
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
