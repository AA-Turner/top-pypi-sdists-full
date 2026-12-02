from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.footprint_run_create import FootprintRunCreate
from ...models.footprint_run_started import FootprintRunStarted
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: FootprintRunCreate | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/footprint/runs",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FootprintRunStarted | None:
    if response.status_code == 202:
        response_202 = FootprintRunStarted.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | FootprintRunStarted]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: FootprintRunCreate | Unset = UNSET,
) -> Response[Error | FootprintRunStarted]:
    """Check now — start an on-demand footprint check.

     Starts a check of every site (`scope: account`, the default), of one site group's hosted sites
    (`scope: group`), of one site on its own (`scope: site`) or of a chosen set of the organisation's
    sites compared with each other (`scope: custom`). A site named in `domains` that the organisation
    neither hosts with us nor has added is refused with `422` and named. It counts against the month's
    on-demand checks; a check that could read none of its sites is not counted. If a check is already
    running for the organisation it is returned instead (`already_running: true`) and nothing is
    counted. The check runs in the background: poll `GET /v1/footprint/runs/{run_id}` until its `state`
    is `done`.

    Args:
        body (FootprintRunCreate | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FootprintRunStarted]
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
    body: FootprintRunCreate | Unset = UNSET,
) -> Error | FootprintRunStarted | None:
    """Check now — start an on-demand footprint check.

     Starts a check of every site (`scope: account`, the default), of one site group's hosted sites
    (`scope: group`), of one site on its own (`scope: site`) or of a chosen set of the organisation's
    sites compared with each other (`scope: custom`). A site named in `domains` that the organisation
    neither hosts with us nor has added is refused with `422` and named. It counts against the month's
    on-demand checks; a check that could read none of its sites is not counted. If a check is already
    running for the organisation it is returned instead (`already_running: true`) and nothing is
    counted. The check runs in the background: poll `GET /v1/footprint/runs/{run_id}` until its `state`
    is `done`.

    Args:
        body (FootprintRunCreate | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FootprintRunStarted
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: FootprintRunCreate | Unset = UNSET,
) -> Response[Error | FootprintRunStarted]:
    """Check now — start an on-demand footprint check.

     Starts a check of every site (`scope: account`, the default), of one site group's hosted sites
    (`scope: group`), of one site on its own (`scope: site`) or of a chosen set of the organisation's
    sites compared with each other (`scope: custom`). A site named in `domains` that the organisation
    neither hosts with us nor has added is refused with `422` and named. It counts against the month's
    on-demand checks; a check that could read none of its sites is not counted. If a check is already
    running for the organisation it is returned instead (`already_running: true`) and nothing is
    counted. The check runs in the background: poll `GET /v1/footprint/runs/{run_id}` until its `state`
    is `done`.

    Args:
        body (FootprintRunCreate | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FootprintRunStarted]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: FootprintRunCreate | Unset = UNSET,
) -> Error | FootprintRunStarted | None:
    """Check now — start an on-demand footprint check.

     Starts a check of every site (`scope: account`, the default), of one site group's hosted sites
    (`scope: group`), of one site on its own (`scope: site`) or of a chosen set of the organisation's
    sites compared with each other (`scope: custom`). A site named in `domains` that the organisation
    neither hosts with us nor has added is refused with `422` and named. It counts against the month's
    on-demand checks; a check that could read none of its sites is not counted. If a check is already
    running for the organisation it is returned instead (`already_running: true`) and nothing is
    counted. The check runs in the background: poll `GET /v1/footprint/runs/{run_id}` until its `state`
    is `done`.

    Args:
        body (FootprintRunCreate | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FootprintRunStarted
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
