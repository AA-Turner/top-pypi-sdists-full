from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_blueprint_page import SiteBlueprintPage
from ...models.stack_type import StackType
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    stack_type: StackType | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    ordering: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_stack_type: str | Unset = UNSET
    if not isinstance(stack_type, Unset):
        json_stack_type = stack_type.value

    params["stack_type"] = json_stack_type

    params["cursor"] = cursor

    params["limit"] = limit

    params["ordering"] = ordering

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/site-blueprints",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteBlueprintPage | None:
    if response.status_code == 200:
        response_200 = SiteBlueprintPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteBlueprintPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    stack_type: StackType | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    ordering: str | Unset = UNSET,
) -> Response[Error | SiteBlueprintPage]:
    """List your site blueprints.

     The management screen's data. A cheap database read, polled while a capture is in flight, so it
    never calls object storage — `has_screenshot` reports whether a picture exists and each tile asks
    for its own short-lived URL. Filter by `stack_type` to get exactly the blueprints that can be
    deployed onto a site of that stack; that is the same field the engine refuses a mismatch on, so a
    picker built on it cannot drift from the guard. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        stack_type (StackType | Unset): The application stack a site runs (docs/04 §1).

            `nextcloud`, `owncloud`, `headless_cms` and `php_app` are **own-fleet only** (docs/139,
            docs/564): we install them ourselves from each project's own distribution, and the tuning
            that makes them work — PHP extensions through CloudLinux's selector, a per-account ini,
            LVE caps, a crontab, a Redis ACL user — has no equivalent on a resold package. A site on
            one of those stacks whose placement is not our fleet is refused rather than provisioned as
            an empty account.

            `php_app` and `one_click` are the two halves of "application hosting" and are not
            interchangeable. `one_click` installs from a resold platform's own catalogue and can only
            be built on a resold deploy target; `php_app` installs from the application project's own
            release onto the Zinn® fleet, tuned per application, and can only be built there. The
            applications each offers are read from different endpoints — `/v1/hosting/applications`
            for the first, `/v1/hosting/fleet-applications` for the second.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        ordering (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBlueprintPage]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        stack_type=stack_type,
        cursor=cursor,
        limit=limit,
        ordering=ordering,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    stack_type: StackType | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    ordering: str | Unset = UNSET,
) -> Error | SiteBlueprintPage | None:
    """List your site blueprints.

     The management screen's data. A cheap database read, polled while a capture is in flight, so it
    never calls object storage — `has_screenshot` reports whether a picture exists and each tile asks
    for its own short-lived URL. Filter by `stack_type` to get exactly the blueprints that can be
    deployed onto a site of that stack; that is the same field the engine refuses a mismatch on, so a
    picker built on it cannot drift from the guard. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        stack_type (StackType | Unset): The application stack a site runs (docs/04 §1).

            `nextcloud`, `owncloud`, `headless_cms` and `php_app` are **own-fleet only** (docs/139,
            docs/564): we install them ourselves from each project's own distribution, and the tuning
            that makes them work — PHP extensions through CloudLinux's selector, a per-account ini,
            LVE caps, a crontab, a Redis ACL user — has no equivalent on a resold package. A site on
            one of those stacks whose placement is not our fleet is refused rather than provisioned as
            an empty account.

            `php_app` and `one_click` are the two halves of "application hosting" and are not
            interchangeable. `one_click` installs from a resold platform's own catalogue and can only
            be built on a resold deploy target; `php_app` installs from the application project's own
            release onto the Zinn® fleet, tuned per application, and can only be built there. The
            applications each offers are read from different endpoints — `/v1/hosting/applications`
            for the first, `/v1/hosting/fleet-applications` for the second.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        ordering (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBlueprintPage
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        stack_type=stack_type,
        cursor=cursor,
        limit=limit,
        ordering=ordering,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    stack_type: StackType | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    ordering: str | Unset = UNSET,
) -> Response[Error | SiteBlueprintPage]:
    """List your site blueprints.

     The management screen's data. A cheap database read, polled while a capture is in flight, so it
    never calls object storage — `has_screenshot` reports whether a picture exists and each tile asks
    for its own short-lived URL. Filter by `stack_type` to get exactly the blueprints that can be
    deployed onto a site of that stack; that is the same field the engine refuses a mismatch on, so a
    picker built on it cannot drift from the guard. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        stack_type (StackType | Unset): The application stack a site runs (docs/04 §1).

            `nextcloud`, `owncloud`, `headless_cms` and `php_app` are **own-fleet only** (docs/139,
            docs/564): we install them ourselves from each project's own distribution, and the tuning
            that makes them work — PHP extensions through CloudLinux's selector, a per-account ini,
            LVE caps, a crontab, a Redis ACL user — has no equivalent on a resold package. A site on
            one of those stacks whose placement is not our fleet is refused rather than provisioned as
            an empty account.

            `php_app` and `one_click` are the two halves of "application hosting" and are not
            interchangeable. `one_click` installs from a resold platform's own catalogue and can only
            be built on a resold deploy target; `php_app` installs from the application project's own
            release onto the Zinn® fleet, tuned per application, and can only be built there. The
            applications each offers are read from different endpoints — `/v1/hosting/applications`
            for the first, `/v1/hosting/fleet-applications` for the second.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        ordering (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBlueprintPage]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        stack_type=stack_type,
        cursor=cursor,
        limit=limit,
        ordering=ordering,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    stack_type: StackType | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    ordering: str | Unset = UNSET,
) -> Error | SiteBlueprintPage | None:
    """List your site blueprints.

     The management screen's data. A cheap database read, polled while a capture is in flight, so it
    never calls object storage — `has_screenshot` reports whether a picture exists and each tile asks
    for its own short-lived URL. Filter by `stack_type` to get exactly the blueprints that can be
    deployed onto a site of that stack; that is the same field the engine refuses a mismatch on, so a
    picker built on it cannot drift from the guard. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        stack_type (StackType | Unset): The application stack a site runs (docs/04 §1).

            `nextcloud`, `owncloud`, `headless_cms` and `php_app` are **own-fleet only** (docs/139,
            docs/564): we install them ourselves from each project's own distribution, and the tuning
            that makes them work — PHP extensions through CloudLinux's selector, a per-account ini,
            LVE caps, a crontab, a Redis ACL user — has no equivalent on a resold package. A site on
            one of those stacks whose placement is not our fleet is refused rather than provisioned as
            an empty account.

            `php_app` and `one_click` are the two halves of "application hosting" and are not
            interchangeable. `one_click` installs from a resold platform's own catalogue and can only
            be built on a resold deploy target; `php_app` installs from the application project's own
            release onto the Zinn® fleet, tuned per application, and can only be built there. The
            applications each offers are read from different endpoints — `/v1/hosting/applications`
            for the first, `/v1/hosting/fleet-applications` for the second.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        ordering (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBlueprintPage
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            stack_type=stack_type,
            cursor=cursor,
            limit=limit,
            ordering=ordering,
        )
    ).parsed
