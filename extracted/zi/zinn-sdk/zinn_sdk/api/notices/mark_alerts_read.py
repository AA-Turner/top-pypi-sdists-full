from http import HTTPStatus
from typing import Any, cast
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.alert_read_request import AlertReadRequest
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: AlertReadRequest,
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
        "url": "/v1/alerts/read",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AlertReadRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[Any | Error]:
    """The customer has seen these alerts.

     Clears the badge for these keys, for **this user only** — a colleague clearing the bell must not
    clear it for the rest of the team.

    ⚠️ **Read is not dismissed and not resolved.** An expired card that has been read is still expired,
    still listed and still red. Conflating the three would let a customer make a real problem *look*
    solved by opening a dropdown.

    Idempotent: the panel marks on open, and customers open it repeatedly.

    Args:
        org_id (UUID | Unset):
        body (AlertReadRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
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
    body: AlertReadRequest,
    org_id: UUID | Unset = UNSET,
) -> Any | Error | None:
    """The customer has seen these alerts.

     Clears the badge for these keys, for **this user only** — a colleague clearing the bell must not
    clear it for the rest of the team.

    ⚠️ **Read is not dismissed and not resolved.** An expired card that has been read is still expired,
    still listed and still red. Conflating the three would let a customer make a real problem *look*
    solved by opening a dropdown.

    Idempotent: the panel marks on open, and customers open it repeatedly.

    Args:
        org_id (UUID | Unset):
        body (AlertReadRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AlertReadRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[Any | Error]:
    """The customer has seen these alerts.

     Clears the badge for these keys, for **this user only** — a colleague clearing the bell must not
    clear it for the rest of the team.

    ⚠️ **Read is not dismissed and not resolved.** An expired card that has been read is still expired,
    still listed and still red. Conflating the three would let a customer make a real problem *look*
    solved by opening a dropdown.

    Idempotent: the panel marks on open, and customers open it repeatedly.

    Args:
        org_id (UUID | Unset):
        body (AlertReadRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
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
    body: AlertReadRequest,
    org_id: UUID | Unset = UNSET,
) -> Any | Error | None:
    """The customer has seen these alerts.

     Clears the badge for these keys, for **this user only** — a colleague clearing the bell must not
    clear it for the rest of the team.

    ⚠️ **Read is not dismissed and not resolved.** An expired card that has been read is still expired,
    still listed and still red. Conflating the three would let a customer make a real problem *look*
    solved by opening a dropdown.

    Idempotent: the panel marks on open, and customers open it repeatedly.

    Args:
        org_id (UUID | Unset):
        body (AlertReadRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
