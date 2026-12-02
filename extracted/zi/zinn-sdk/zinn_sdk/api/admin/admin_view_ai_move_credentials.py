from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_view_ai_move_credentials_response_200 import AdminViewAiMoveCredentialsResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    move_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ai-moves/{move_id}/credentials".format(
            move_id=quote(str(move_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminViewAiMoveCredentialsResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = AdminViewAiMoveCredentialsResponse200.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminViewAiMoveCredentialsResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminViewAiMoveCredentialsResponse200 | Error]:
    """View the access a customer gave for an AI Move (staff, audited).

     The one-click "view credentials". Audit-logged (`admin.ai_move.credentials_viewed`) before the
    secret is returned; `POST` and `Cache-Control: no-store` so it is never cached. `held: false` once
    the access has been deleted (cancel, or 7 days after done). Requires staff `extras.fulfil`.

    Args:
        move_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminViewAiMoveCredentialsResponse200 | Error]
    """

    kwargs = _get_kwargs(
        move_id=move_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminViewAiMoveCredentialsResponse200 | Error | None:
    """View the access a customer gave for an AI Move (staff, audited).

     The one-click "view credentials". Audit-logged (`admin.ai_move.credentials_viewed`) before the
    secret is returned; `POST` and `Cache-Control: no-store` so it is never cached. `held: false` once
    the access has been deleted (cancel, or 7 days after done). Requires staff `extras.fulfil`.

    Args:
        move_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminViewAiMoveCredentialsResponse200 | Error
    """

    return sync_detailed(
        move_id=move_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminViewAiMoveCredentialsResponse200 | Error]:
    """View the access a customer gave for an AI Move (staff, audited).

     The one-click "view credentials". Audit-logged (`admin.ai_move.credentials_viewed`) before the
    secret is returned; `POST` and `Cache-Control: no-store` so it is never cached. `held: false` once
    the access has been deleted (cancel, or 7 days after done). Requires staff `extras.fulfil`.

    Args:
        move_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminViewAiMoveCredentialsResponse200 | Error]
    """

    kwargs = _get_kwargs(
        move_id=move_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminViewAiMoveCredentialsResponse200 | Error | None:
    """View the access a customer gave for an AI Move (staff, audited).

     The one-click "view credentials". Audit-logged (`admin.ai_move.credentials_viewed`) before the
    secret is returned; `POST` and `Cache-Control: no-store` so it is never cached. `held: false` once
    the access has been deleted (cancel, or 7 days after done). Requires staff `extras.fulfil`.

    Args:
        move_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminViewAiMoveCredentialsResponse200 | Error
    """

    return (
        await asyncio_detailed(
            move_id=move_id,
            client=client,
        )
    ).parsed
