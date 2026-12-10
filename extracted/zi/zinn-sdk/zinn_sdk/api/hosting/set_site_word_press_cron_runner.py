from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_site_word_press_cron_runner_body import SetSiteWordPressCronRunnerBody
from ...models.site_word_press_cron_runner import SiteWordPressCronRunner
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SetSiteWordPressCronRunnerBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/wordpress/cron/runner".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | None | SiteWordPressCronRunner | None:
    if response.status_code == 200:

        def _parse_response_200(data: object) -> None | SiteWordPressCronRunner:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_0 = SiteWordPressCronRunner.from_dict(data)

                return response_200_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteWordPressCronRunner, data)

        response_200 = _parse_response_200(response.json())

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
) -> Response[Error | None | SiteWordPressCronRunner]:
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
    body: SetSiteWordPressCronRunnerBody,
) -> Response[Error | None | SiteWordPressCronRunner]:
    """Run this site's WordPress scheduled tasks from our servers, or give them back to WordPress.

     `{"zinn_runs": true}` keeps (or puts back) our crontab line that runs `wp-cron.php` every five
    minutes and switches WordPress's own request-driven scheduler off. `{"zinn_runs": false}` takes our
    line out (the customer's own crontab lines stay), switches WordPress's scheduler back on, and stops
    the platform sweep putting our line back for this site. The choice is saved per site; if the box
    refuses, the saved choice is put back and the call answers an error. The answer is what the box now
    reads (same shape as `runner` on `listSiteWordPressCronEvents`), never an echo of the request. Not
    locked on a trial. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteWordPressCronRunnerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | None | SiteWordPressCronRunner]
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
    body: SetSiteWordPressCronRunnerBody,
) -> Error | None | SiteWordPressCronRunner | None:
    """Run this site's WordPress scheduled tasks from our servers, or give them back to WordPress.

     `{"zinn_runs": true}` keeps (or puts back) our crontab line that runs `wp-cron.php` every five
    minutes and switches WordPress's own request-driven scheduler off. `{"zinn_runs": false}` takes our
    line out (the customer's own crontab lines stay), switches WordPress's scheduler back on, and stops
    the platform sweep putting our line back for this site. The choice is saved per site; if the box
    refuses, the saved choice is put back and the call answers an error. The answer is what the box now
    reads (same shape as `runner` on `listSiteWordPressCronEvents`), never an echo of the request. Not
    locked on a trial. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteWordPressCronRunnerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | None | SiteWordPressCronRunner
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
    body: SetSiteWordPressCronRunnerBody,
) -> Response[Error | None | SiteWordPressCronRunner]:
    """Run this site's WordPress scheduled tasks from our servers, or give them back to WordPress.

     `{"zinn_runs": true}` keeps (or puts back) our crontab line that runs `wp-cron.php` every five
    minutes and switches WordPress's own request-driven scheduler off. `{"zinn_runs": false}` takes our
    line out (the customer's own crontab lines stay), switches WordPress's scheduler back on, and stops
    the platform sweep putting our line back for this site. The choice is saved per site; if the box
    refuses, the saved choice is put back and the call answers an error. The answer is what the box now
    reads (same shape as `runner` on `listSiteWordPressCronEvents`), never an echo of the request. Not
    locked on a trial. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteWordPressCronRunnerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | None | SiteWordPressCronRunner]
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
    body: SetSiteWordPressCronRunnerBody,
) -> Error | None | SiteWordPressCronRunner | None:
    """Run this site's WordPress scheduled tasks from our servers, or give them back to WordPress.

     `{"zinn_runs": true}` keeps (or puts back) our crontab line that runs `wp-cron.php` every five
    minutes and switches WordPress's own request-driven scheduler off. `{"zinn_runs": false}` takes our
    line out (the customer's own crontab lines stay), switches WordPress's scheduler back on, and stops
    the platform sweep putting our line back for this site. The choice is saved per site; if the box
    refuses, the saved choice is put back and the call answers an error. The answer is what the box now
    reads (same shape as `runner` on `listSiteWordPressCronEvents`), never an echo of the request. Not
    locked on a trial. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteWordPressCronRunnerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | None | SiteWordPressCronRunner
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
