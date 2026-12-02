from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.status_component_list import StatusComponentList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/status/components",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StatusComponentList | None:
    if response.status_code == 200:
        response_200 = StatusComponentList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StatusComponentList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StatusComponentList]:
    """The public status board's components (staff).

     docs/121. The rows the public page shows, so the console renders its checkboxes from the platform
    rather than from a third hand-maintained copy in TypeScript.

    ⛔ §2.6 — an `Upstream` row is a **capability** ("Email delivery", "Hosting infrastructure"), never a
    supplier. The board named our hosting supplier in production until #2137; no response from this
    endpoint may name one again.

    Requires `platform.status.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusComponentList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | StatusComponentList | None:
    """The public status board's components (staff).

     docs/121. The rows the public page shows, so the console renders its checkboxes from the platform
    rather than from a third hand-maintained copy in TypeScript.

    ⛔ §2.6 — an `Upstream` row is a **capability** ("Email delivery", "Hosting infrastructure"), never a
    supplier. The board named our hosting supplier in production until #2137; no response from this
    endpoint may name one again.

    Requires `platform.status.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusComponentList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StatusComponentList]:
    """The public status board's components (staff).

     docs/121. The rows the public page shows, so the console renders its checkboxes from the platform
    rather than from a third hand-maintained copy in TypeScript.

    ⛔ §2.6 — an `Upstream` row is a **capability** ("Email delivery", "Hosting infrastructure"), never a
    supplier. The board named our hosting supplier in production until #2137; no response from this
    endpoint may name one again.

    Requires `platform.status.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusComponentList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | StatusComponentList | None:
    """The public status board's components (staff).

     docs/121. The rows the public page shows, so the console renders its checkboxes from the platform
    rather than from a third hand-maintained copy in TypeScript.

    ⛔ §2.6 — an `Upstream` row is a **capability** ("Email delivery", "Hosting infrastructure"), never a
    supplier. The board named our hosting supplier in production until #2137; no response from this
    endpoint may name one again.

    Requires `platform.status.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusComponentList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
