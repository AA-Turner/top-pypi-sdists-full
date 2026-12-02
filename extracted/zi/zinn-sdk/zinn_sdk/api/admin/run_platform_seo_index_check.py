from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.platform_seo_index_run import PlatformSeoIndexRun
from ...models.run_platform_seo_index_check_body import RunPlatformSeoIndexCheckBody
from ...types import Response


def _get_kwargs(
    *,
    body: RunPlatformSeoIndexCheckBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/seo/index/run",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PlatformSeoIndexRun | None:
    if response.status_code == 202:
        response_202 = PlatformSeoIndexRun.from_dict(response.json())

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
) -> Response[Error | PlatformSeoIndexRun]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RunPlatformSeoIndexCheckBody,
) -> Response[Error | PlatformSeoIndexRun]:
    """Queue a fresh index check on one of our own prefixes.

     **Staff only** (`platform.seo.manage`). Queues a check of **exactly one** target and answers `202`
    at once; `target` is required and a missing one is a 422.
    The check runs in a Temporal workflow (`PlatformSeoIndexRunWorkflow`), never inside the request: the
    provider's cheap queued mode polls for up to two minutes, and a request that waited for it was
    killed by the worker timeout with the task already billed and nothing stored (D25093). Re-read `GET
    /v1/admin/seo/index` until the target's `checked_at` moves; a second call while a check for the same
    target is running starts nothing and answers `already_running: true`.

    There is deliberately no "check everything" mode. An earlier version accepted an empty body meaning
    *all 58 locales* and looped inside the request; on production the worker was killed by its own
    timeout after 21 checks had already been billed, and none were stored. The console loops instead,
    one call per locale, so each request is short and each result is saved on its own.

    **Consumes provider allowance on every call.** A `target` that is not one of our monitored prefixes
    is rejected with 422 rather than queried: this is deliberately not a general-purpose "run a billed
    search query for any string" endpoint.

    Returns 503 when the provider is unreachable, unconfigured, or the balance is exhausted; previously
    stored readings are left untouched in every case.

    Args:
        body (RunPlatformSeoIndexCheckBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformSeoIndexRun]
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
    body: RunPlatformSeoIndexCheckBody,
) -> Error | PlatformSeoIndexRun | None:
    """Queue a fresh index check on one of our own prefixes.

     **Staff only** (`platform.seo.manage`). Queues a check of **exactly one** target and answers `202`
    at once; `target` is required and a missing one is a 422.
    The check runs in a Temporal workflow (`PlatformSeoIndexRunWorkflow`), never inside the request: the
    provider's cheap queued mode polls for up to two minutes, and a request that waited for it was
    killed by the worker timeout with the task already billed and nothing stored (D25093). Re-read `GET
    /v1/admin/seo/index` until the target's `checked_at` moves; a second call while a check for the same
    target is running starts nothing and answers `already_running: true`.

    There is deliberately no "check everything" mode. An earlier version accepted an empty body meaning
    *all 58 locales* and looped inside the request; on production the worker was killed by its own
    timeout after 21 checks had already been billed, and none were stored. The console loops instead,
    one call per locale, so each request is short and each result is saved on its own.

    **Consumes provider allowance on every call.** A `target` that is not one of our monitored prefixes
    is rejected with 422 rather than queried: this is deliberately not a general-purpose "run a billed
    search query for any string" endpoint.

    Returns 503 when the provider is unreachable, unconfigured, or the balance is exhausted; previously
    stored readings are left untouched in every case.

    Args:
        body (RunPlatformSeoIndexCheckBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformSeoIndexRun
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RunPlatformSeoIndexCheckBody,
) -> Response[Error | PlatformSeoIndexRun]:
    """Queue a fresh index check on one of our own prefixes.

     **Staff only** (`platform.seo.manage`). Queues a check of **exactly one** target and answers `202`
    at once; `target` is required and a missing one is a 422.
    The check runs in a Temporal workflow (`PlatformSeoIndexRunWorkflow`), never inside the request: the
    provider's cheap queued mode polls for up to two minutes, and a request that waited for it was
    killed by the worker timeout with the task already billed and nothing stored (D25093). Re-read `GET
    /v1/admin/seo/index` until the target's `checked_at` moves; a second call while a check for the same
    target is running starts nothing and answers `already_running: true`.

    There is deliberately no "check everything" mode. An earlier version accepted an empty body meaning
    *all 58 locales* and looped inside the request; on production the worker was killed by its own
    timeout after 21 checks had already been billed, and none were stored. The console loops instead,
    one call per locale, so each request is short and each result is saved on its own.

    **Consumes provider allowance on every call.** A `target` that is not one of our monitored prefixes
    is rejected with 422 rather than queried: this is deliberately not a general-purpose "run a billed
    search query for any string" endpoint.

    Returns 503 when the provider is unreachable, unconfigured, or the balance is exhausted; previously
    stored readings are left untouched in every case.

    Args:
        body (RunPlatformSeoIndexCheckBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformSeoIndexRun]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: RunPlatformSeoIndexCheckBody,
) -> Error | PlatformSeoIndexRun | None:
    """Queue a fresh index check on one of our own prefixes.

     **Staff only** (`platform.seo.manage`). Queues a check of **exactly one** target and answers `202`
    at once; `target` is required and a missing one is a 422.
    The check runs in a Temporal workflow (`PlatformSeoIndexRunWorkflow`), never inside the request: the
    provider's cheap queued mode polls for up to two minutes, and a request that waited for it was
    killed by the worker timeout with the task already billed and nothing stored (D25093). Re-read `GET
    /v1/admin/seo/index` until the target's `checked_at` moves; a second call while a check for the same
    target is running starts nothing and answers `already_running: true`.

    There is deliberately no "check everything" mode. An earlier version accepted an empty body meaning
    *all 58 locales* and looped inside the request; on production the worker was killed by its own
    timeout after 21 checks had already been billed, and none were stored. The console loops instead,
    one call per locale, so each request is short and each result is saved on its own.

    **Consumes provider allowance on every call.** A `target` that is not one of our monitored prefixes
    is rejected with 422 rather than queried: this is deliberately not a general-purpose "run a billed
    search query for any string" endpoint.

    Returns 503 when the provider is unreachable, unconfigured, or the balance is exhausted; previously
    stored readings are left untouched in every case.

    Args:
        body (RunPlatformSeoIndexCheckBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformSeoIndexRun
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
