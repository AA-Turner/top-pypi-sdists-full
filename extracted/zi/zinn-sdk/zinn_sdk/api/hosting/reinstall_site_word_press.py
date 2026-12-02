from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/reinstall".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 202:
        response_202 = cast(Any, None)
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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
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
) -> Response[Any | Error]:
    """Reinstall the live WordPress on a site.

     ⛔ **Destructive.** Replaces WordPress itself on the **live** site. It has its own path and takes no
    body, so it cannot be reached by flipping a field on `reinstallSiteWordPressStaging` — the platform
    separates the two with one nullable string, and one careless passthrough would make the live site
    reachable from a request that looks like a staging refresh.

    The vendor's acknowledgement is checked separately from its result: this endpoint answers a success
    object rather than the result field every other vendor call uses, and an absent result is **not** a
    refusal — reading it as one would report a refused reinstall of a customer's live WordPress as
    completed.

    **Asynchronous.** Only the cheap refusals (capability, WordPress installed) run in the request; the
    pre-reinstall safety backup and the reinstall itself run in the `SiteWordPressReinstallWorkflow`
    (one per site, `hosting-provisioning` queue). In the request, a real site's backup outlived the
    request budget and every press answered `422` (BACKUPACCUM1114). The `wordpress.reinstall` activity
    row is written when the reinstall HAS happened, `wordpress.reinstall_failed` (with a reason) when it
    did not.

    `202` and no body. `404` for a site with no hosting package. `409`
    (`refusal.hosting.wordpressReinstallInFlight`) while a reinstall of this site is already running.
    `503` (`refusal.hosting.wordpressReinstallUnavailable`) when the workflow engine cannot be reached;
    nothing was started. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Reinstall the live WordPress on a site.

     ⛔ **Destructive.** Replaces WordPress itself on the **live** site. It has its own path and takes no
    body, so it cannot be reached by flipping a field on `reinstallSiteWordPressStaging` — the platform
    separates the two with one nullable string, and one careless passthrough would make the live site
    reachable from a request that looks like a staging refresh.

    The vendor's acknowledgement is checked separately from its result: this endpoint answers a success
    object rather than the result field every other vendor call uses, and an absent result is **not** a
    refusal — reading it as one would report a refused reinstall of a customer's live WordPress as
    completed.

    **Asynchronous.** Only the cheap refusals (capability, WordPress installed) run in the request; the
    pre-reinstall safety backup and the reinstall itself run in the `SiteWordPressReinstallWorkflow`
    (one per site, `hosting-provisioning` queue). In the request, a real site's backup outlived the
    request budget and every press answered `422` (BACKUPACCUM1114). The `wordpress.reinstall` activity
    row is written when the reinstall HAS happened, `wordpress.reinstall_failed` (with a reason) when it
    did not.

    `202` and no body. `404` for a site with no hosting package. `409`
    (`refusal.hosting.wordpressReinstallInFlight`) while a reinstall of this site is already running.
    `503` (`refusal.hosting.wordpressReinstallUnavailable`) when the workflow engine cannot be reached;
    nothing was started. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Reinstall the live WordPress on a site.

     ⛔ **Destructive.** Replaces WordPress itself on the **live** site. It has its own path and takes no
    body, so it cannot be reached by flipping a field on `reinstallSiteWordPressStaging` — the platform
    separates the two with one nullable string, and one careless passthrough would make the live site
    reachable from a request that looks like a staging refresh.

    The vendor's acknowledgement is checked separately from its result: this endpoint answers a success
    object rather than the result field every other vendor call uses, and an absent result is **not** a
    refusal — reading it as one would report a refused reinstall of a customer's live WordPress as
    completed.

    **Asynchronous.** Only the cheap refusals (capability, WordPress installed) run in the request; the
    pre-reinstall safety backup and the reinstall itself run in the `SiteWordPressReinstallWorkflow`
    (one per site, `hosting-provisioning` queue). In the request, a real site's backup outlived the
    request budget and every press answered `422` (BACKUPACCUM1114). The `wordpress.reinstall` activity
    row is written when the reinstall HAS happened, `wordpress.reinstall_failed` (with a reason) when it
    did not.

    `202` and no body. `404` for a site with no hosting package. `409`
    (`refusal.hosting.wordpressReinstallInFlight`) while a reinstall of this site is already running.
    `503` (`refusal.hosting.wordpressReinstallUnavailable`) when the workflow engine cannot be reached;
    nothing was started. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Reinstall the live WordPress on a site.

     ⛔ **Destructive.** Replaces WordPress itself on the **live** site. It has its own path and takes no
    body, so it cannot be reached by flipping a field on `reinstallSiteWordPressStaging` — the platform
    separates the two with one nullable string, and one careless passthrough would make the live site
    reachable from a request that looks like a staging refresh.

    The vendor's acknowledgement is checked separately from its result: this endpoint answers a success
    object rather than the result field every other vendor call uses, and an absent result is **not** a
    refusal — reading it as one would report a refused reinstall of a customer's live WordPress as
    completed.

    **Asynchronous.** Only the cheap refusals (capability, WordPress installed) run in the request; the
    pre-reinstall safety backup and the reinstall itself run in the `SiteWordPressReinstallWorkflow`
    (one per site, `hosting-provisioning` queue). In the request, a real site's backup outlived the
    request budget and every press answered `422` (BACKUPACCUM1114). The `wordpress.reinstall` activity
    row is written when the reinstall HAS happened, `wordpress.reinstall_failed` (with a reason) when it
    did not.

    `202` and no body. `404` for a site with no hosting package. `409`
    (`refusal.hosting.wordpressReinstallInFlight`) while a reinstall of this site is already running.
    `503` (`refusal.hosting.wordpressReinstallUnavailable`) when the workflow engine cannot be reached;
    nothing was started. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
