from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.release_train_control import ReleaseTrainControl
from ...models.release_train_control_patch import ReleaseTrainControlPatch
from ...types import Response


def _get_kwargs(
    *,
    body: ReleaseTrainControlPatch,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/fleet/release-trains/control",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReleaseTrainControl | None:
    if response.status_code == 200:
        response_200 = ReleaseTrainControl.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | ReleaseTrainControl]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReleaseTrainControlPatch,
) -> Response[Error | ReleaseTrainControl]:
    """Change the release train's control — timing, soak, canary, on/off (staff).

     Owner decisions as a row (`timing`: `as_soon_as_ready` — the owner's ruling — or `quiet_window` with
    `window` in UTC). A canary on the never-first list (main-1, pbn-1) is refused with 409: that ruling
    is not a setting. Audited (`fleet.release_train.control_changed`). Requires staff + `fleet.manage`.

    Args:
        body (ReleaseTrainControlPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReleaseTrainControl]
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
    body: ReleaseTrainControlPatch,
) -> Error | ReleaseTrainControl | None:
    """Change the release train's control — timing, soak, canary, on/off (staff).

     Owner decisions as a row (`timing`: `as_soon_as_ready` — the owner's ruling — or `quiet_window` with
    `window` in UTC). A canary on the never-first list (main-1, pbn-1) is refused with 409: that ruling
    is not a setting. Audited (`fleet.release_train.control_changed`). Requires staff + `fleet.manage`.

    Args:
        body (ReleaseTrainControlPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReleaseTrainControl
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReleaseTrainControlPatch,
) -> Response[Error | ReleaseTrainControl]:
    """Change the release train's control — timing, soak, canary, on/off (staff).

     Owner decisions as a row (`timing`: `as_soon_as_ready` — the owner's ruling — or `quiet_window` with
    `window` in UTC). A canary on the never-first list (main-1, pbn-1) is refused with 409: that ruling
    is not a setting. Audited (`fleet.release_train.control_changed`). Requires staff + `fleet.manage`.

    Args:
        body (ReleaseTrainControlPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReleaseTrainControl]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReleaseTrainControlPatch,
) -> Error | ReleaseTrainControl | None:
    """Change the release train's control — timing, soak, canary, on/off (staff).

     Owner decisions as a row (`timing`: `as_soon_as_ready` — the owner's ruling — or `quiet_window` with
    `window` in UTC). A canary on the never-first list (main-1, pbn-1) is refused with 409: that ruling
    is not a setting. Audited (`fleet.release_train.control_changed`). Requires staff + `fleet.manage`.

    Args:
        body (ReleaseTrainControlPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReleaseTrainControl
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
