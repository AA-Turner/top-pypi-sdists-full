from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.application_cli_run import ApplicationCliRun
from ...models.error import Error
from ...models.run_site_application_cli_body import RunSiteApplicationCliBody
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: RunSiteApplicationCliBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/application-cli".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ApplicationCliRun | Error | None:
    if response.status_code == 200:
        response_200 = ApplicationCliRun.from_dict(response.json())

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
) -> Response[ApplicationCliRun | Error]:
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
    body: RunSiteApplicationCliBody,
) -> Response[ApplicationCliRun | Error]:
    """Run one allow-listed command in the application's own console.

     Runs ONE line through the application's console as the site's account in its cage, from the site's
    document root, with a 300-second limit. The line passes an allow-list first: anything not on it, any
    shell syntax and any option that prints passwords or keys is refused with **422** and a translated
    refusal (`error.refusal.key` `refusal.appCli.*`) before a server is reached. A write
    (`maintenance:mode --on`, `files:scan`, `site:down`, ...) needs `allow_write: true`; without it the
    answer is 422 `needs_confirmation`.

    **200 even when the console exits non-zero**: what the tool printed is the answer. Each run is
    audit-logged as `site.application_cli_run` with the arguments and the exit code, never the output.
    **409** when the site is not serving; **503** when its server did not answer.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteApplicationCliBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApplicationCliRun | Error]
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
    body: RunSiteApplicationCliBody,
) -> ApplicationCliRun | Error | None:
    """Run one allow-listed command in the application's own console.

     Runs ONE line through the application's console as the site's account in its cage, from the site's
    document root, with a 300-second limit. The line passes an allow-list first: anything not on it, any
    shell syntax and any option that prints passwords or keys is refused with **422** and a translated
    refusal (`error.refusal.key` `refusal.appCli.*`) before a server is reached. A write
    (`maintenance:mode --on`, `files:scan`, `site:down`, ...) needs `allow_write: true`; without it the
    answer is 422 `needs_confirmation`.

    **200 even when the console exits non-zero**: what the tool printed is the answer. Each run is
    audit-logged as `site.application_cli_run` with the arguments and the exit code, never the output.
    **409** when the site is not serving; **503** when its server did not answer.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteApplicationCliBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApplicationCliRun | Error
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
    body: RunSiteApplicationCliBody,
) -> Response[ApplicationCliRun | Error]:
    """Run one allow-listed command in the application's own console.

     Runs ONE line through the application's console as the site's account in its cage, from the site's
    document root, with a 300-second limit. The line passes an allow-list first: anything not on it, any
    shell syntax and any option that prints passwords or keys is refused with **422** and a translated
    refusal (`error.refusal.key` `refusal.appCli.*`) before a server is reached. A write
    (`maintenance:mode --on`, `files:scan`, `site:down`, ...) needs `allow_write: true`; without it the
    answer is 422 `needs_confirmation`.

    **200 even when the console exits non-zero**: what the tool printed is the answer. Each run is
    audit-logged as `site.application_cli_run` with the arguments and the exit code, never the output.
    **409** when the site is not serving; **503** when its server did not answer.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteApplicationCliBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApplicationCliRun | Error]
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
    body: RunSiteApplicationCliBody,
) -> ApplicationCliRun | Error | None:
    """Run one allow-listed command in the application's own console.

     Runs ONE line through the application's console as the site's account in its cage, from the site's
    document root, with a 300-second limit. The line passes an allow-list first: anything not on it, any
    shell syntax and any option that prints passwords or keys is refused with **422** and a translated
    refusal (`error.refusal.key` `refusal.appCli.*`) before a server is reached. A write
    (`maintenance:mode --on`, `files:scan`, `site:down`, ...) needs `allow_write: true`; without it the
    answer is 422 `needs_confirmation`.

    **200 even when the console exits non-zero**: what the tool printed is the answer. Each run is
    audit-logged as `site.application_cli_run` with the arguments and the exit code, never the output.
    **409** when the site is not serving; **503** when its server did not answer.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteApplicationCliBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApplicationCliRun | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
