from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.status_page import StatusPage
from ...models.status_page_input import StatusPageInput
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: StatusPageInput,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/uptime/status-pages",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | StatusPage | None:
    if response.status_code == 201:
        response_201 = StatusPage.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | StatusPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StatusPageInput,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | StatusPage]:
    """Create a public status page for the organisation's uptime monitors.

     `slug` is optional (one is made from the title). Colours are refused, not adjusted, when text would
    be hard to read (contrast under 4.5:1, brand under 3:1 on the background). Needs `uptime.manage`. A
    caller in more than one organisation who selects none (`X-Zinn-Org` or `?org_id=`) gets `422` and
    nothing is created.

    Args:
        org_id (UUID | Unset):
        body (StatusPageInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusPage]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: StatusPageInput,
    org_id: UUID | Unset = UNSET,
) -> Error | StatusPage | None:
    """Create a public status page for the organisation's uptime monitors.

     `slug` is optional (one is made from the title). Colours are refused, not adjusted, when text would
    be hard to read (contrast under 4.5:1, brand under 3:1 on the background). Needs `uptime.manage`. A
    caller in more than one organisation who selects none (`X-Zinn-Org` or `?org_id=`) gets `422` and
    nothing is created.

    Args:
        org_id (UUID | Unset):
        body (StatusPageInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusPage
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StatusPageInput,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | StatusPage]:
    """Create a public status page for the organisation's uptime monitors.

     `slug` is optional (one is made from the title). Colours are refused, not adjusted, when text would
    be hard to read (contrast under 4.5:1, brand under 3:1 on the background). Needs `uptime.manage`. A
    caller in more than one organisation who selects none (`X-Zinn-Org` or `?org_id=`) gets `422` and
    nothing is created.

    Args:
        org_id (UUID | Unset):
        body (StatusPageInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusPage]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StatusPageInput,
    org_id: UUID | Unset = UNSET,
) -> Error | StatusPage | None:
    """Create a public status page for the organisation's uptime monitors.

     `slug` is optional (one is made from the title). Colours are refused, not adjusted, when text would
    be hard to read (contrast under 4.5:1, brand under 3:1 on the background). Needs `uptime.manage`. A
    caller in more than one organisation who selects none (`X-Zinn-Org` or `?org_id=`) gets `422` and
    nothing is created.

    Args:
        org_id (UUID | Unset):
        body (StatusPageInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusPage
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
