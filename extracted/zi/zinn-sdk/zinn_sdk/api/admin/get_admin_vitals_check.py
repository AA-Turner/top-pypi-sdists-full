from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.vitals_check import VitalsCheck
from ...types import Response


def _get_kwargs(
    check_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/vitals/checks/{check_id}".format(
            check_id=quote(str(check_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | VitalsCheck | None:
    if response.status_code == 200:
        response_200 = VitalsCheck.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | VitalsCheck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    check_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | VitalsCheck]:
    """Poll a staff page check.

     Returns the check's current `status` and, once `done`, the measurement inline as `result`.

    **Scoped to staff checks only.** A staff permission is not a reason to hand back a customer's row
    through a surface built for something else, so this resolves only checks that were started here — a
    customer's check id is a `404`.

    Args:
        check_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VitalsCheck]
    """

    kwargs = _get_kwargs(
        check_id=check_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    check_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | VitalsCheck | None:
    """Poll a staff page check.

     Returns the check's current `status` and, once `done`, the measurement inline as `result`.

    **Scoped to staff checks only.** A staff permission is not a reason to hand back a customer's row
    through a surface built for something else, so this resolves only checks that were started here — a
    customer's check id is a `404`.

    Args:
        check_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VitalsCheck
    """

    return sync_detailed(
        check_id=check_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    check_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | VitalsCheck]:
    """Poll a staff page check.

     Returns the check's current `status` and, once `done`, the measurement inline as `result`.

    **Scoped to staff checks only.** A staff permission is not a reason to hand back a customer's row
    through a surface built for something else, so this resolves only checks that were started here — a
    customer's check id is a `404`.

    Args:
        check_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VitalsCheck]
    """

    kwargs = _get_kwargs(
        check_id=check_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    check_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | VitalsCheck | None:
    """Poll a staff page check.

     Returns the check's current `status` and, once `done`, the measurement inline as `result`.

    **Scoped to staff checks only.** A staff permission is not a reason to hand back a customer's row
    through a surface built for something else, so this resolves only checks that were started here — a
    customer's check id is a `404`.

    Args:
        check_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VitalsCheck
    """

    return (
        await asyncio_detailed(
            check_id=check_id,
            client=client,
        )
    ).parsed
