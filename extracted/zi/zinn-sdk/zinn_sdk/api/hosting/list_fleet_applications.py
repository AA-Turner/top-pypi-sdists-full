from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_fleet_applications_response_200 import ListFleetApplicationsResponse200
from ...models.stack_type import StackType
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    stack_type: StackType | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_stack_type: str | Unset = UNSET
    if not isinstance(stack_type, Unset):
        json_stack_type = stack_type.value

    params["stack_type"] = json_stack_type

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/hosting/fleet-applications",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListFleetApplicationsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListFleetApplicationsResponse200.from_dict(response.json())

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
) -> Response[Error | ListFleetApplicationsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    stack_type: StackType | Unset = UNSET,
) -> Response[Error | ListFleetApplicationsResponse200]:
    """List the applications we install ourselves on our own fleet.

     The own-fleet counterpart of `GET /v1/hosting/applications`, and deliberately a separate operation
    rather than a flag on it, because the two answer different questions from different authorities.
    That one reports what the **resold platform's** installer offers and is read live from the vendor.
    This one reports what **we** have written an installer for, which is a fact about this platform at
    this release — Nextcloud, ownCloud, the headless-CMS choice (docs/139) and the PHP applications of
    the `php_app` stack: Drupal, Joomla, Moodle, PrestaShop and the rest of the application range
    (docs/681).

    Authenticated but not tenant-scoped: like the locations and applications endpoints it is a statement
    about what this platform sells, and the create-site form needs it at the one moment no site exists
    to read it from.

    Args:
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

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListFleetApplicationsResponse200]
    """

    kwargs = _get_kwargs(
        stack_type=stack_type,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    stack_type: StackType | Unset = UNSET,
) -> Error | ListFleetApplicationsResponse200 | None:
    """List the applications we install ourselves on our own fleet.

     The own-fleet counterpart of `GET /v1/hosting/applications`, and deliberately a separate operation
    rather than a flag on it, because the two answer different questions from different authorities.
    That one reports what the **resold platform's** installer offers and is read live from the vendor.
    This one reports what **we** have written an installer for, which is a fact about this platform at
    this release — Nextcloud, ownCloud, the headless-CMS choice (docs/139) and the PHP applications of
    the `php_app` stack: Drupal, Joomla, Moodle, PrestaShop and the rest of the application range
    (docs/681).

    Authenticated but not tenant-scoped: like the locations and applications endpoints it is a statement
    about what this platform sells, and the create-site form needs it at the one moment no site exists
    to read it from.

    Args:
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

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListFleetApplicationsResponse200
    """

    return sync_detailed(
        client=client,
        stack_type=stack_type,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    stack_type: StackType | Unset = UNSET,
) -> Response[Error | ListFleetApplicationsResponse200]:
    """List the applications we install ourselves on our own fleet.

     The own-fleet counterpart of `GET /v1/hosting/applications`, and deliberately a separate operation
    rather than a flag on it, because the two answer different questions from different authorities.
    That one reports what the **resold platform's** installer offers and is read live from the vendor.
    This one reports what **we** have written an installer for, which is a fact about this platform at
    this release — Nextcloud, ownCloud, the headless-CMS choice (docs/139) and the PHP applications of
    the `php_app` stack: Drupal, Joomla, Moodle, PrestaShop and the rest of the application range
    (docs/681).

    Authenticated but not tenant-scoped: like the locations and applications endpoints it is a statement
    about what this platform sells, and the create-site form needs it at the one moment no site exists
    to read it from.

    Args:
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

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListFleetApplicationsResponse200]
    """

    kwargs = _get_kwargs(
        stack_type=stack_type,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    stack_type: StackType | Unset = UNSET,
) -> Error | ListFleetApplicationsResponse200 | None:
    """List the applications we install ourselves on our own fleet.

     The own-fleet counterpart of `GET /v1/hosting/applications`, and deliberately a separate operation
    rather than a flag on it, because the two answer different questions from different authorities.
    That one reports what the **resold platform's** installer offers and is read live from the vendor.
    This one reports what **we** have written an installer for, which is a fact about this platform at
    this release — Nextcloud, ownCloud, the headless-CMS choice (docs/139) and the PHP applications of
    the `php_app` stack: Drupal, Joomla, Moodle, PrestaShop and the rest of the application range
    (docs/681).

    Authenticated but not tenant-scoped: like the locations and applications endpoints it is a statement
    about what this platform sells, and the create-site form needs it at the one moment no site exists
    to read it from.

    Args:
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

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListFleetApplicationsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            stack_type=stack_type,
        )
    ).parsed
