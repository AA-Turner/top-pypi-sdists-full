from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_autopilot_listing import SeoAutopilotListing
from ...models.skip_seo_autopilot_human_task_body import SkipSeoAutopilotHumanTaskBody
from ...types import Response


def _get_kwargs(
    task_id: UUID,
    *,
    body: SkipSeoAutopilotHumanTaskBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-autopilot/human-tasks/{task_id}/skip".format(
            task_id=quote(str(task_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoAutopilotListing | None:
    if response.status_code == 200:
        response_200 = SeoAutopilotListing.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoAutopilotListing]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    task_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SkipSeoAutopilotHumanTaskBody,
) -> Response[Error | SeoAutopilotListing]:
    """Skip a step with a reason; the listing folds under "Not for you".

     The customer's own open step closes as `skipped` and its listing becomes `skipped` with
    `skip_reason` `customer_<reason>`. `422` for an unknown reason, `409 task_closed` once the step is
    closed, `404` for another organisation's step or one our team holds. Audit-logged.

    Args:
        task_id (UUID):
        body (SkipSeoAutopilotHumanTaskBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotListing]
    """

    kwargs = _get_kwargs(
        task_id=task_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    task_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SkipSeoAutopilotHumanTaskBody,
) -> Error | SeoAutopilotListing | None:
    """Skip a step with a reason; the listing folds under "Not for you".

     The customer's own open step closes as `skipped` and its listing becomes `skipped` with
    `skip_reason` `customer_<reason>`. `422` for an unknown reason, `409 task_closed` once the step is
    closed, `404` for another organisation's step or one our team holds. Audit-logged.

    Args:
        task_id (UUID):
        body (SkipSeoAutopilotHumanTaskBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotListing
    """

    return sync_detailed(
        task_id=task_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    task_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SkipSeoAutopilotHumanTaskBody,
) -> Response[Error | SeoAutopilotListing]:
    """Skip a step with a reason; the listing folds under "Not for you".

     The customer's own open step closes as `skipped` and its listing becomes `skipped` with
    `skip_reason` `customer_<reason>`. `422` for an unknown reason, `409 task_closed` once the step is
    closed, `404` for another organisation's step or one our team holds. Audit-logged.

    Args:
        task_id (UUID):
        body (SkipSeoAutopilotHumanTaskBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotListing]
    """

    kwargs = _get_kwargs(
        task_id=task_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    task_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SkipSeoAutopilotHumanTaskBody,
) -> Error | SeoAutopilotListing | None:
    """Skip a step with a reason; the listing folds under "Not for you".

     The customer's own open step closes as `skipped` and its listing becomes `skipped` with
    `skip_reason` `customer_<reason>`. `422` for an unknown reason, `409 task_closed` once the step is
    closed, `404` for another organisation's step or one our team holds. Audit-logged.

    Args:
        task_id (UUID):
        body (SkipSeoAutopilotHumanTaskBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotListing
    """

    return (
        await asyncio_detailed(
            task_id=task_id,
            client=client,
            body=body,
        )
    ).parsed
