from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    notice_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/notices/{notice_id}/dismiss".format(
            notice_id=quote(str(notice_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
    notice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Any | Error]:
    """The customer closed a notice.

     Per **user**, not per organization — a colleague dismissing a promotion must not remove it from
    everyone else's dashboard.

    Idempotent, and `204` whether or not the id resolved: "I have closed this" cannot fail from the
    customer's side, and answering differently for an id they are not in the audience for would confirm
    that a notice exists.

    Args:
        notice_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        notice_id=notice_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    notice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Any | Error | None:
    """The customer closed a notice.

     Per **user**, not per organization — a colleague dismissing a promotion must not remove it from
    everyone else's dashboard.

    Idempotent, and `204` whether or not the id resolved: "I have closed this" cannot fail from the
    customer's side, and answering differently for an id they are not in the audience for would confirm
    that a notice exists.

    Args:
        notice_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        notice_id=notice_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    notice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Any | Error]:
    """The customer closed a notice.

     Per **user**, not per organization — a colleague dismissing a promotion must not remove it from
    everyone else's dashboard.

    Idempotent, and `204` whether or not the id resolved: "I have closed this" cannot fail from the
    customer's side, and answering differently for an id they are not in the audience for would confirm
    that a notice exists.

    Args:
        notice_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        notice_id=notice_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    notice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Any | Error | None:
    """The customer closed a notice.

     Per **user**, not per organization — a colleague dismissing a promotion must not remove it from
    everyone else's dashboard.

    Idempotent, and `204` whether or not the id resolved: "I have closed this" cannot fail from the
    customer's side, and answering differently for an id they are not in the audience for would confirm
    that a notice exists.

    Args:
        notice_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            notice_id=notice_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
