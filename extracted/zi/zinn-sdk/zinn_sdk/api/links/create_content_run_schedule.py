from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.content_run_schedule import ContentRunSchedule
from ...models.content_run_schedule_write import ContentRunScheduleWrite
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ContentRunScheduleWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/content/run-schedules",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContentRunSchedule | Error | None:
    if response.status_code == 201:
        response_201 = ContentRunSchedule.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContentRunSchedule | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContentRunScheduleWrite,
) -> Response[ContentRunSchedule | Error]:
    """Post to these sites every N hours.

     Creates a cadence. The first run happens one interval from now, not immediately — a customer setting
    up a daily schedule at 4pm expects one tomorrow, not one before they have finished reading the form.
    Gated on `links.edit`.

    The cadence is served by a durable workflow on the worker, not by a job that calls this API back, so
    a scheduled run behaves identically to one started by hand. Minimum interval is one hour: anything
    finer on a private network is a footprint.

    Args:
        body (ContentRunScheduleWrite): Create or update a cadence. On create, `brief` and
            `site_ids` are required; on update every field is optional.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentRunSchedule | Error]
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
    body: ContentRunScheduleWrite,
) -> ContentRunSchedule | Error | None:
    """Post to these sites every N hours.

     Creates a cadence. The first run happens one interval from now, not immediately — a customer setting
    up a daily schedule at 4pm expects one tomorrow, not one before they have finished reading the form.
    Gated on `links.edit`.

    The cadence is served by a durable workflow on the worker, not by a job that calls this API back, so
    a scheduled run behaves identically to one started by hand. Minimum interval is one hour: anything
    finer on a private network is a footprint.

    Args:
        body (ContentRunScheduleWrite): Create or update a cadence. On create, `brief` and
            `site_ids` are required; on update every field is optional.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentRunSchedule | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContentRunScheduleWrite,
) -> Response[ContentRunSchedule | Error]:
    """Post to these sites every N hours.

     Creates a cadence. The first run happens one interval from now, not immediately — a customer setting
    up a daily schedule at 4pm expects one tomorrow, not one before they have finished reading the form.
    Gated on `links.edit`.

    The cadence is served by a durable workflow on the worker, not by a job that calls this API back, so
    a scheduled run behaves identically to one started by hand. Minimum interval is one hour: anything
    finer on a private network is a footprint.

    Args:
        body (ContentRunScheduleWrite): Create or update a cadence. On create, `brief` and
            `site_ids` are required; on update every field is optional.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentRunSchedule | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ContentRunScheduleWrite,
) -> ContentRunSchedule | Error | None:
    """Post to these sites every N hours.

     Creates a cadence. The first run happens one interval from now, not immediately — a customer setting
    up a daily schedule at 4pm expects one tomorrow, not one before they have finished reading the form.
    Gated on `links.edit`.

    The cadence is served by a durable workflow on the worker, not by a job that calls this API back, so
    a scheduled run behaves identically to one started by hand. Minimum interval is one hour: anything
    finer on a private network is a footprint.

    Args:
        body (ContentRunScheduleWrite): Create or update a cadence. On create, `brief` and
            `site_ids` are required; on update every field is optional.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentRunSchedule | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
