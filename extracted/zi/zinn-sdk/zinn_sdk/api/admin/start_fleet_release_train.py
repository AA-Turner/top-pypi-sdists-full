from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.release_train_run import ReleaseTrainRun
from ...models.start_fleet_release_train_body import StartFleetReleaseTrainBody
from ...types import Response


def _get_kwargs(
    *,
    body: StartFleetReleaseTrainBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/fleet/release-trains",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReleaseTrainRun | None:
    if response.status_code == 201:
        response_201 = ReleaseTrainRun.from_dict(response.json())

        return response_201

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
) -> Response[Error | ReleaseTrainRun]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartFleetReleaseTrainBody,
) -> Response[Error | ReleaseTrainRun]:
    """Start a release train for one component now (staff).

     The same door the release watch uses when a release becomes due, for a person. It rolls the
    reading's `latest` (for LiteSpeed: our verified, mirrored pin). **409** when a train is in flight, a
    STOPPED train has not been cleared, the control is switched off, or the reading is blind; **404**
    when the component has no installable release. Audited (`fleet.release_train.started`). Requires
    staff + `fleet.manage`.

    Args:
        body (StartFleetReleaseTrainBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReleaseTrainRun]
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
    body: StartFleetReleaseTrainBody,
) -> Error | ReleaseTrainRun | None:
    """Start a release train for one component now (staff).

     The same door the release watch uses when a release becomes due, for a person. It rolls the
    reading's `latest` (for LiteSpeed: our verified, mirrored pin). **409** when a train is in flight, a
    STOPPED train has not been cleared, the control is switched off, or the reading is blind; **404**
    when the component has no installable release. Audited (`fleet.release_train.started`). Requires
    staff + `fleet.manage`.

    Args:
        body (StartFleetReleaseTrainBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReleaseTrainRun
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartFleetReleaseTrainBody,
) -> Response[Error | ReleaseTrainRun]:
    """Start a release train for one component now (staff).

     The same door the release watch uses when a release becomes due, for a person. It rolls the
    reading's `latest` (for LiteSpeed: our verified, mirrored pin). **409** when a train is in flight, a
    STOPPED train has not been cleared, the control is switched off, or the reading is blind; **404**
    when the component has no installable release. Audited (`fleet.release_train.started`). Requires
    staff + `fleet.manage`.

    Args:
        body (StartFleetReleaseTrainBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReleaseTrainRun]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StartFleetReleaseTrainBody,
) -> Error | ReleaseTrainRun | None:
    """Start a release train for one component now (staff).

     The same door the release watch uses when a release becomes due, for a person. It rolls the
    reading's `latest` (for LiteSpeed: our verified, mirrored pin). **409** when a train is in flight, a
    STOPPED train has not been cleared, the control is switched off, or the reading is blind; **404**
    when the component has no installable release. Audited (`fleet.release_train.started`). Requires
    staff + `fleet.manage`.

    Args:
        body (StartFleetReleaseTrainBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReleaseTrainRun
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
