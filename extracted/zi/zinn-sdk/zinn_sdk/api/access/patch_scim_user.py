from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.patch_scim_user_json_body import PatchScimUserJsonBody
from ...models.scim_error import ScimError
from ...models.scim_user import ScimUser
from ...types import Response


def _get_kwargs(
    user_id: str,
    *,
    body: PatchScimUserJsonBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/scim/v2/Users/{user_id}".format(
            user_id=quote(str(user_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/scim+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ScimError | ScimUser | None:
    if response.status_code == 200:
        response_200 = ScimUser.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = ScimError.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = ScimError.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = ScimError.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ScimError | ScimUser]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    user_id: str,
    *,
    client: AuthenticatedClient,
    body: PatchScimUserJsonBody,
) -> Response[Error | ScimError | ScimUser]:
    """Switch a person off or on, or change their names (SCIM PatchOp).

     `active: false` removes the person from the org with the full offboarding cascade (membership, their
    own API keys, site grants, sessions; audit `member.removed`, actor `system:scim`) and, while
    inactive, the SSO join refuses them. `active: true` makes them a `read_only` member again. The org's
    last owner is never removed (400 `mutability`). Accepts `"True"`/`"False"` strings as Entra ID sends
    them.

    Args:
        user_id (str):
        body (PatchScimUserJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ScimError | ScimUser]
    """

    kwargs = _get_kwargs(
        user_id=user_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    user_id: str,
    *,
    client: AuthenticatedClient,
    body: PatchScimUserJsonBody,
) -> Error | ScimError | ScimUser | None:
    """Switch a person off or on, or change their names (SCIM PatchOp).

     `active: false` removes the person from the org with the full offboarding cascade (membership, their
    own API keys, site grants, sessions; audit `member.removed`, actor `system:scim`) and, while
    inactive, the SSO join refuses them. `active: true` makes them a `read_only` member again. The org's
    last owner is never removed (400 `mutability`). Accepts `"True"`/`"False"` strings as Entra ID sends
    them.

    Args:
        user_id (str):
        body (PatchScimUserJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ScimError | ScimUser
    """

    return sync_detailed(
        user_id=user_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    user_id: str,
    *,
    client: AuthenticatedClient,
    body: PatchScimUserJsonBody,
) -> Response[Error | ScimError | ScimUser]:
    """Switch a person off or on, or change their names (SCIM PatchOp).

     `active: false` removes the person from the org with the full offboarding cascade (membership, their
    own API keys, site grants, sessions; audit `member.removed`, actor `system:scim`) and, while
    inactive, the SSO join refuses them. `active: true` makes them a `read_only` member again. The org's
    last owner is never removed (400 `mutability`). Accepts `"True"`/`"False"` strings as Entra ID sends
    them.

    Args:
        user_id (str):
        body (PatchScimUserJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ScimError | ScimUser]
    """

    kwargs = _get_kwargs(
        user_id=user_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    user_id: str,
    *,
    client: AuthenticatedClient,
    body: PatchScimUserJsonBody,
) -> Error | ScimError | ScimUser | None:
    """Switch a person off or on, or change their names (SCIM PatchOp).

     `active: false` removes the person from the org with the full offboarding cascade (membership, their
    own API keys, site grants, sessions; audit `member.removed`, actor `system:scim`) and, while
    inactive, the SSO join refuses them. `active: true` makes them a `read_only` member again. The org's
    last owner is never removed (400 `mutability`). Accepts `"True"`/`"False"` strings as Entra ID sends
    them.

    Args:
        user_id (str):
        body (PatchScimUserJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ScimError | ScimUser
    """

    return (
        await asyncio_detailed(
            user_id=user_id,
            client=client,
            body=body,
        )
    ).parsed
