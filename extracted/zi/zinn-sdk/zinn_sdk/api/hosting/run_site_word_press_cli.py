from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.run_site_word_press_cli_body import RunSiteWordPressCliBody
from ...models.site_word_press_cli_result import SiteWordPressCliResult
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: RunSiteWordPressCliBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/cli".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressCliResult | None:
    if response.status_code == 200:
        response_200 = SiteWordPressCliResult.from_dict(response.json())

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
) -> Response[Error | SiteWordPressCliResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RunSiteWordPressCliBody,
) -> Response[Error | SiteWordPressCliResult]:
    """Run one allow-listed WP-CLI command on the site.

     An audited WP-CLI console. Every invocation is recorded in the site's WordPress activity log with
    its argv and exit code — never its output.

    ⛔ **Allow-listed, never arbitrary.** An unrestricted passthrough is remote code execution as the
    site user: `wp eval` runs arbitrary PHP, `wp db query` runs arbitrary SQL, and `wp
    --require=/tmp/x.php` loads code the caller chose before WP-CLI decides what to do. Reads and
    idempotent cache operations run at once; a listed set of changes (plugin, theme, option, user,
    transient, cron…) runs only with `allow_write: true`, which the console sends after the customer
    confirms (P3-097). Both lists come from `listWordPressCliCommands`. A change sent without
    `allow_write` answers `422` saying it needs a confirm; anything on neither list answers `422` naming
    both lists.

    ⛔ `config get` and `config list` are **deliberately absent** — they read `wp-config.php`, whose
    constants include the database password and the authentication salts.

    ⛔ A **non-zero `exit_code` still answers `200`.** The console's product is what WP-CLI said, and
    mapping a bad argument onto a 4xx would put our error page over the diagnosis the customer asked
    for. A `422` means *we* refused the command, which is a different answer.

    ⛔ The command travels in the **body**, not the path, so it never reaches a proxy or edge access log
    — `option get` names options a plugin may have stored a credential in.

    ⛔ **Fleet only** — refused where `wp_cli` is `false`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteWordPressCliBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressCliResult]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RunSiteWordPressCliBody,
) -> Error | SiteWordPressCliResult | None:
    """Run one allow-listed WP-CLI command on the site.

     An audited WP-CLI console. Every invocation is recorded in the site's WordPress activity log with
    its argv and exit code — never its output.

    ⛔ **Allow-listed, never arbitrary.** An unrestricted passthrough is remote code execution as the
    site user: `wp eval` runs arbitrary PHP, `wp db query` runs arbitrary SQL, and `wp
    --require=/tmp/x.php` loads code the caller chose before WP-CLI decides what to do. Reads and
    idempotent cache operations run at once; a listed set of changes (plugin, theme, option, user,
    transient, cron…) runs only with `allow_write: true`, which the console sends after the customer
    confirms (P3-097). Both lists come from `listWordPressCliCommands`. A change sent without
    `allow_write` answers `422` saying it needs a confirm; anything on neither list answers `422` naming
    both lists.

    ⛔ `config get` and `config list` are **deliberately absent** — they read `wp-config.php`, whose
    constants include the database password and the authentication salts.

    ⛔ A **non-zero `exit_code` still answers `200`.** The console's product is what WP-CLI said, and
    mapping a bad argument onto a 4xx would put our error page over the diagnosis the customer asked
    for. A `422` means *we* refused the command, which is a different answer.

    ⛔ The command travels in the **body**, not the path, so it never reaches a proxy or edge access log
    — `option get` names options a plugin may have stored a credential in.

    ⛔ **Fleet only** — refused where `wp_cli` is `false`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteWordPressCliBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressCliResult
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RunSiteWordPressCliBody,
) -> Response[Error | SiteWordPressCliResult]:
    """Run one allow-listed WP-CLI command on the site.

     An audited WP-CLI console. Every invocation is recorded in the site's WordPress activity log with
    its argv and exit code — never its output.

    ⛔ **Allow-listed, never arbitrary.** An unrestricted passthrough is remote code execution as the
    site user: `wp eval` runs arbitrary PHP, `wp db query` runs arbitrary SQL, and `wp
    --require=/tmp/x.php` loads code the caller chose before WP-CLI decides what to do. Reads and
    idempotent cache operations run at once; a listed set of changes (plugin, theme, option, user,
    transient, cron…) runs only with `allow_write: true`, which the console sends after the customer
    confirms (P3-097). Both lists come from `listWordPressCliCommands`. A change sent without
    `allow_write` answers `422` saying it needs a confirm; anything on neither list answers `422` naming
    both lists.

    ⛔ `config get` and `config list` are **deliberately absent** — they read `wp-config.php`, whose
    constants include the database password and the authentication salts.

    ⛔ A **non-zero `exit_code` still answers `200`.** The console's product is what WP-CLI said, and
    mapping a bad argument onto a 4xx would put our error page over the diagnosis the customer asked
    for. A `422` means *we* refused the command, which is a different answer.

    ⛔ The command travels in the **body**, not the path, so it never reaches a proxy or edge access log
    — `option get` names options a plugin may have stored a credential in.

    ⛔ **Fleet only** — refused where `wp_cli` is `false`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteWordPressCliBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressCliResult]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RunSiteWordPressCliBody,
) -> Error | SiteWordPressCliResult | None:
    """Run one allow-listed WP-CLI command on the site.

     An audited WP-CLI console. Every invocation is recorded in the site's WordPress activity log with
    its argv and exit code — never its output.

    ⛔ **Allow-listed, never arbitrary.** An unrestricted passthrough is remote code execution as the
    site user: `wp eval` runs arbitrary PHP, `wp db query` runs arbitrary SQL, and `wp
    --require=/tmp/x.php` loads code the caller chose before WP-CLI decides what to do. Reads and
    idempotent cache operations run at once; a listed set of changes (plugin, theme, option, user,
    transient, cron…) runs only with `allow_write: true`, which the console sends after the customer
    confirms (P3-097). Both lists come from `listWordPressCliCommands`. A change sent without
    `allow_write` answers `422` saying it needs a confirm; anything on neither list answers `422` naming
    both lists.

    ⛔ `config get` and `config list` are **deliberately absent** — they read `wp-config.php`, whose
    constants include the database password and the authentication salts.

    ⛔ A **non-zero `exit_code` still answers `200`.** The console's product is what WP-CLI said, and
    mapping a bad argument onto a 4xx would put our error page over the diagnosis the customer asked
    for. A `422` means *we* refused the command, which is a different answer.

    ⛔ The command travels in the **body**, not the path, so it never reaches a proxy or edge access log
    — `option get` names options a plugin may have stored a credential in.

    ⛔ **Fleet only** — refused where `wp_cli` is `false`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteWordPressCliBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressCliResult
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
