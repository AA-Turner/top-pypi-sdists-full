from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_word_press_reinstall_status import SiteWordPressReinstallStatus
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/wordpress/reinstall".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressReinstallStatus | None:
    if response.status_code == 200:
        response_200 = SiteWordPressReinstallStatus.from_dict(response.json())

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
) -> Response[Error | SiteWordPressReinstallStatus]:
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
) -> Response[Error | SiteWordPressReinstallStatus]:
    """The latest reinstall of the live WordPress core files, and how it ended.

     Answers the latest run of `reinstallSiteWordPress` so the card can say by itself that the reinstall
    is running, finished, or failed and why (P3-095), instead of "it has started, check later". `run` is
    `null` when this site was never reinstalled.

    `state` is `running`, `succeeded` or `failed`. Only a run the workflow engine reports as completed
    is `succeeded`: a timeout, a cancellation, a termination or a status we do not know are all
    `failed`, because each may have left WordPress not reinstalled. `reason` is the sentence the run
    recorded on its `wordpress.reinstall_failed` activity row, or `null`.

    `503` (`refusal.hosting.wordpressReinstallStatusUnavailable`) when the workflow engine cannot be
    asked, so a down engine never reads as "never reinstalled". Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressReinstallStatus]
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
) -> Error | SiteWordPressReinstallStatus | None:
    """The latest reinstall of the live WordPress core files, and how it ended.

     Answers the latest run of `reinstallSiteWordPress` so the card can say by itself that the reinstall
    is running, finished, or failed and why (P3-095), instead of "it has started, check later". `run` is
    `null` when this site was never reinstalled.

    `state` is `running`, `succeeded` or `failed`. Only a run the workflow engine reports as completed
    is `succeeded`: a timeout, a cancellation, a termination or a status we do not know are all
    `failed`, because each may have left WordPress not reinstalled. `reason` is the sentence the run
    recorded on its `wordpress.reinstall_failed` activity row, or `null`.

    `503` (`refusal.hosting.wordpressReinstallStatusUnavailable`) when the workflow engine cannot be
    asked, so a down engine never reads as "never reinstalled". Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressReinstallStatus
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressReinstallStatus]:
    """The latest reinstall of the live WordPress core files, and how it ended.

     Answers the latest run of `reinstallSiteWordPress` so the card can say by itself that the reinstall
    is running, finished, or failed and why (P3-095), instead of "it has started, check later". `run` is
    `null` when this site was never reinstalled.

    `state` is `running`, `succeeded` or `failed`. Only a run the workflow engine reports as completed
    is `succeeded`: a timeout, a cancellation, a termination or a status we do not know are all
    `failed`, because each may have left WordPress not reinstalled. `reason` is the sentence the run
    recorded on its `wordpress.reinstall_failed` activity row, or `null`.

    `503` (`refusal.hosting.wordpressReinstallStatusUnavailable`) when the workflow engine cannot be
    asked, so a down engine never reads as "never reinstalled". Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressReinstallStatus]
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
) -> Error | SiteWordPressReinstallStatus | None:
    """The latest reinstall of the live WordPress core files, and how it ended.

     Answers the latest run of `reinstallSiteWordPress` so the card can say by itself that the reinstall
    is running, finished, or failed and why (P3-095), instead of "it has started, check later". `run` is
    `null` when this site was never reinstalled.

    `state` is `running`, `succeeded` or `failed`. Only a run the workflow engine reports as completed
    is `succeeded`: a timeout, a cancellation, a termination or a status we do not know are all
    `failed`, because each may have left WordPress not reinstalled. `reason` is the sentence the run
    recorded on its `wordpress.reinstall_failed` activity row, or `null`.

    `503` (`refusal.hosting.wordpressReinstallStatusUnavailable`) when the workflow engine cannot be
    asked, so a down engine never reads as "never reinstalled". Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressReinstallStatus
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
