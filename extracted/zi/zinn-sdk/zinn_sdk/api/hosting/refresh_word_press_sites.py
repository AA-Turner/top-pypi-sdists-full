from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.refresh_word_press_sites_body import RefreshWordPressSitesBody
from ...models.refresh_word_press_sites_response_202 import RefreshWordPressSitesResponse202
from ...types import Response


def _get_kwargs(
    *,
    body: RefreshWordPressSitesBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/wordpress/refresh",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RefreshWordPressSitesResponse202 | None:
    if response.status_code == 202:
        response_202 = RefreshWordPressSitesResponse202.from_dict(response.json())

        return response_202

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RefreshWordPressSitesResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RefreshWordPressSitesBody,
) -> Response[Error | RefreshWordPressSitesResponse202]:
    """Collect a named handful of sites in the background.

     Starts collecting up to 25 sites' WordPress posture from their platforms and answers **202** at once
    with the `job_id`. ⛔ The collection runs in the background (P3-080: it used to run inside the
    request, ~10 s a site, and three sites were a 503): every site of the job is collected in parallel,
    bounded per box, and each site's row in `listWordPressSites` updates (`snapshot.collected_at`,
    `snapshot.collect_error_code`) as its collection finishes, so a client polls the list. A second call
    for the same set while the job is still running joins it rather than starting another. Capped at one
    page so one press cannot turn a screen into a rate-limit incident.

    ⛔ **One site never fails the call.** A site outside the caller's scope comes back `skipped`, never
    `404`, so this can never confirm whether a foreign site id exists; every other site is `queued`.
    `503` when the background job could not be started (nothing was queued; try again shortly).

    Requires `sites.view` **and** `sites.panel_access`.

    Args:
        body (RefreshWordPressSitesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RefreshWordPressSitesResponse202]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: RefreshWordPressSitesBody,
) -> Error | RefreshWordPressSitesResponse202 | None:
    """Collect a named handful of sites in the background.

     Starts collecting up to 25 sites' WordPress posture from their platforms and answers **202** at once
    with the `job_id`. ⛔ The collection runs in the background (P3-080: it used to run inside the
    request, ~10 s a site, and three sites were a 503): every site of the job is collected in parallel,
    bounded per box, and each site's row in `listWordPressSites` updates (`snapshot.collected_at`,
    `snapshot.collect_error_code`) as its collection finishes, so a client polls the list. A second call
    for the same set while the job is still running joins it rather than starting another. Capped at one
    page so one press cannot turn a screen into a rate-limit incident.

    ⛔ **One site never fails the call.** A site outside the caller's scope comes back `skipped`, never
    `404`, so this can never confirm whether a foreign site id exists; every other site is `queued`.
    `503` when the background job could not be started (nothing was queued; try again shortly).

    Requires `sites.view` **and** `sites.panel_access`.

    Args:
        body (RefreshWordPressSitesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RefreshWordPressSitesResponse202
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RefreshWordPressSitesBody,
) -> Response[Error | RefreshWordPressSitesResponse202]:
    """Collect a named handful of sites in the background.

     Starts collecting up to 25 sites' WordPress posture from their platforms and answers **202** at once
    with the `job_id`. ⛔ The collection runs in the background (P3-080: it used to run inside the
    request, ~10 s a site, and three sites were a 503): every site of the job is collected in parallel,
    bounded per box, and each site's row in `listWordPressSites` updates (`snapshot.collected_at`,
    `snapshot.collect_error_code`) as its collection finishes, so a client polls the list. A second call
    for the same set while the job is still running joins it rather than starting another. Capped at one
    page so one press cannot turn a screen into a rate-limit incident.

    ⛔ **One site never fails the call.** A site outside the caller's scope comes back `skipped`, never
    `404`, so this can never confirm whether a foreign site id exists; every other site is `queued`.
    `503` when the background job could not be started (nothing was queued; try again shortly).

    Requires `sites.view` **and** `sites.panel_access`.

    Args:
        body (RefreshWordPressSitesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RefreshWordPressSitesResponse202]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: RefreshWordPressSitesBody,
) -> Error | RefreshWordPressSitesResponse202 | None:
    """Collect a named handful of sites in the background.

     Starts collecting up to 25 sites' WordPress posture from their platforms and answers **202** at once
    with the `job_id`. ⛔ The collection runs in the background (P3-080: it used to run inside the
    request, ~10 s a site, and three sites were a 503): every site of the job is collected in parallel,
    bounded per box, and each site's row in `listWordPressSites` updates (`snapshot.collected_at`,
    `snapshot.collect_error_code`) as its collection finishes, so a client polls the list. A second call
    for the same set while the job is still running joins it rather than starting another. Capped at one
    page so one press cannot turn a screen into a rate-limit incident.

    ⛔ **One site never fails the call.** A site outside the caller's scope comes back `skipped`, never
    `404`, so this can never confirm whether a foreign site id exists; every other site is `queued`.
    `503` when the background job could not be started (nothing was queued; try again shortly).

    Requires `sites.view` **and** `sites.panel_access`.

    Args:
        body (RefreshWordPressSitesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RefreshWordPressSitesResponse202
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
