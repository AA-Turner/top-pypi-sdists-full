from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.trigger_box_job_body import TriggerBoxJobBody
from ...models.trigger_box_job_response_202 import TriggerBoxJobResponse202
from ...types import Response


def _get_kwargs(
    *,
    body: TriggerBoxJobBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ops/box-jobs/trigger",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TriggerBoxJobResponse202 | None:
    if response.status_code == 202:
        response_202 = TriggerBoxJobResponse202.from_dict(response.json())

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
) -> Response[Error | TriggerBoxJobResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TriggerBoxJobBody,
) -> Response[Error | TriggerBoxJobResponse202]:
    """Fire one of the platform's own scheduled box jobs now, on an event (CI only).

     A GitHub event hands work to a job that runs on the platform's own schedule instead of dispatching a
    GitHub workflow (docs/1017). Today one pair is accepted: `.github/workflows/i18n-register.yml` may
    fire `i18n-export` after a push that changed a UI catalogue source. GitHub Actions OIDC only: the
    token's `repository`, `ref` and `workflow_ref` claims must name this repository, its default branch
    and the workflow paired with `name`; any other job, or this job from any other workflow, is `404`. A
    fire during a running export is queued (at most one), never dropped. `503` means the schedule could
    not be reached and nothing was fired.

    Args:
        body (TriggerBoxJobBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TriggerBoxJobResponse202]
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
    body: TriggerBoxJobBody,
) -> Error | TriggerBoxJobResponse202 | None:
    """Fire one of the platform's own scheduled box jobs now, on an event (CI only).

     A GitHub event hands work to a job that runs on the platform's own schedule instead of dispatching a
    GitHub workflow (docs/1017). Today one pair is accepted: `.github/workflows/i18n-register.yml` may
    fire `i18n-export` after a push that changed a UI catalogue source. GitHub Actions OIDC only: the
    token's `repository`, `ref` and `workflow_ref` claims must name this repository, its default branch
    and the workflow paired with `name`; any other job, or this job from any other workflow, is `404`. A
    fire during a running export is queued (at most one), never dropped. `503` means the schedule could
    not be reached and nothing was fired.

    Args:
        body (TriggerBoxJobBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TriggerBoxJobResponse202
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TriggerBoxJobBody,
) -> Response[Error | TriggerBoxJobResponse202]:
    """Fire one of the platform's own scheduled box jobs now, on an event (CI only).

     A GitHub event hands work to a job that runs on the platform's own schedule instead of dispatching a
    GitHub workflow (docs/1017). Today one pair is accepted: `.github/workflows/i18n-register.yml` may
    fire `i18n-export` after a push that changed a UI catalogue source. GitHub Actions OIDC only: the
    token's `repository`, `ref` and `workflow_ref` claims must name this repository, its default branch
    and the workflow paired with `name`; any other job, or this job from any other workflow, is `404`. A
    fire during a running export is queued (at most one), never dropped. `503` means the schedule could
    not be reached and nothing was fired.

    Args:
        body (TriggerBoxJobBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TriggerBoxJobResponse202]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TriggerBoxJobBody,
) -> Error | TriggerBoxJobResponse202 | None:
    """Fire one of the platform's own scheduled box jobs now, on an event (CI only).

     A GitHub event hands work to a job that runs on the platform's own schedule instead of dispatching a
    GitHub workflow (docs/1017). Today one pair is accepted: `.github/workflows/i18n-register.yml` may
    fire `i18n-export` after a push that changed a UI catalogue source. GitHub Actions OIDC only: the
    token's `repository`, `ref` and `workflow_ref` claims must name this repository, its default branch
    and the workflow paired with `name`; any other job, or this job from any other workflow, is `404`. A
    fire during a running export is queued (at most one), never dropped. `503` means the schedule could
    not be reached and nothing was fired.

    Args:
        body (TriggerBoxJobBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TriggerBoxJobResponse202
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
