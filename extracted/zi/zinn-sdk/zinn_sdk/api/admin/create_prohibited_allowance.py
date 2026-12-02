from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.prohibited_allowance import ProhibitedAllowance
from ...models.prohibited_allowance_create import ProhibitedAllowanceCreate
from ...types import Response


def _get_kwargs(
    *,
    body: ProhibitedAllowanceCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/marketplace/prohibited-allowances",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ProhibitedAllowance | None:
    if response.status_code == 201:
        response_201 = ProhibitedAllowance.from_dict(response.json())

        return response_201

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
) -> Response[Error | ProhibitedAllowance]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ProhibitedAllowanceCreate,
) -> Response[Error | ProhibitedAllowance]:
    """Allow a word the policy would otherwise catch (staff).

     docs/10 §0a requirement 2 — the Scunthorpe override. It suppresses a match by **covering** it, so
    `fordescort` excuses the `escort` inside it without un-blocking a listing that merely mentions Ford
    elsewhere.

    Args:
        body (ProhibitedAllowanceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProhibitedAllowance]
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
    body: ProhibitedAllowanceCreate,
) -> Error | ProhibitedAllowance | None:
    """Allow a word the policy would otherwise catch (staff).

     docs/10 §0a requirement 2 — the Scunthorpe override. It suppresses a match by **covering** it, so
    `fordescort` excuses the `escort` inside it without un-blocking a listing that merely mentions Ford
    elsewhere.

    Args:
        body (ProhibitedAllowanceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProhibitedAllowance
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ProhibitedAllowanceCreate,
) -> Response[Error | ProhibitedAllowance]:
    """Allow a word the policy would otherwise catch (staff).

     docs/10 §0a requirement 2 — the Scunthorpe override. It suppresses a match by **covering** it, so
    `fordescort` excuses the `escort` inside it without un-blocking a listing that merely mentions Ford
    elsewhere.

    Args:
        body (ProhibitedAllowanceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProhibitedAllowance]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ProhibitedAllowanceCreate,
) -> Error | ProhibitedAllowance | None:
    """Allow a word the policy would otherwise catch (staff).

     docs/10 §0a requirement 2 — the Scunthorpe override. It suppresses a match by **covering** it, so
    `fordescort` excuses the `escort` inside it without un-blocking a listing that merely mentions Ford
    elsewhere.

    Args:
        body (ProhibitedAllowanceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProhibitedAllowance
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
